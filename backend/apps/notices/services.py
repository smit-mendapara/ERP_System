import os
from typing import List, Optional, Any
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes
from .models import (
    Notice,
    NoticeAttachment,
    NoticeRole,
    NoticeStatus,
    AttachmentFileType,
)
from .permissions import is_school_admin_user, is_principal_user, is_teacher_user
from .selectors import effective_status, get_body_preview, get_teacher_assigned_classes

MAX_ATTACHMENTS_PER_NOTICE = 5
MAX_ATTACHMENT_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.pdf'}


def validate_notice_targeting_and_scope(
    *,
    user,
    target_roles: List[str],
    target_classes: Optional[List[Any]] = None,
    publish_at=None,
    expire_at=None,
):
    """
    Enforces specification rules (§2 & §9) on targeting, roles, classes, and teacher scope.
    """
    if not target_roles:
        raise ValidationError({"target_roles": "At least one target role must be selected."})

    valid_roles = set(NoticeRole.values)
    invalid_roles = set(target_roles) - valid_roles
    if invalid_roles:
        raise ValidationError({"target_roles": f"Invalid role(s): {', '.join(sorted(invalid_roles))}"})

    if expire_at and publish_at and publish_at > expire_at:
        raise ValidationError({"expire_at": "Expiry date must be on or after publication date."})

    has_all = NoticeRole.ALL in target_roles
    has_staff = NoticeRole.STAFF in target_roles
    has_alumni = NoticeRole.ALUMNI in target_roles
    class_count = len(target_classes) if target_classes else 0

    # If target_roles contains ALL, target_classes must be empty
    if has_all and class_count > 0:
        raise ValidationError({"target_classes": "When targeting 'ALL', target classes must be empty."})

    # If target_roles contains STAFF or ALUMNI, target_classes must be empty
    if (has_staff or has_alumni) and class_count > 0:
        raise ValidationError({"target_classes": "Target classes are not applicable when targeting Staff or Alumni."})

    # target_classes may be non-empty only when target_roles contains at least one of STUDENT, PARENT, TEACHER
    allowed_class_roles = {NoticeRole.STUDENT, NoticeRole.PARENT, NoticeRole.TEACHER}
    if class_count > 0 and not any(r in allowed_class_roles for r in target_roles):
        raise ValidationError({"target_classes": "Target classes can only be selected when targeting Student, Parent, or Teacher."})

    # Teacher scope rules (§9)
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and is_teacher_user(user):
        forbidden_roles = set(target_roles) - allowed_class_roles
        if forbidden_roles:
            raise ValidationError({
                "target_roles": f"Teachers may only target Student, Parent, or Teacher. Forbidden roles: {', '.join(sorted(forbidden_roles))}."
            })
        if class_count == 0:
            raise ValidationError({"target_classes": "Teachers must target at least one assigned class."})

        assigned_class_ids = set(str(c.id) for c in get_teacher_assigned_classes(user))
        requested_class_ids = set(str(c.id) if hasattr(c, 'id') else str(c) for c in (target_classes or []))
        out_of_scope = requested_class_ids - assigned_class_ids
        if out_of_scope:
            raise ValidationError({
                "target_classes": "Teachers can only publish notices to their own assigned classes."
            })


@transaction.atomic
def create_notice(
    *,
    title: str,
    body_markdown: str,
    target_roles: List[str],
    target_classes: Optional[List[Any]] = None,
    publish_at,
    expire_at=None,
    save_as_draft: bool = False,
    user,
) -> Notice:
    """
    Creates a new Notice with validation, automatic status resolution, and ActivityLog recording.
    """
    validate_notice_targeting_and_scope(
        user=user,
        target_roles=target_roles,
        target_classes=target_classes,
        publish_at=publish_at,
        expire_at=expire_at,
    )

    now = timezone.now()
    if save_as_draft:
        initial_status = NoticeStatus.DRAFT
    elif publish_at > now:
        initial_status = NoticeStatus.SCHEDULED
    else:
        initial_status = NoticeStatus.PUBLISHED

    notice = Notice.objects.create(
        title=title.strip(),
        body_markdown=body_markdown,
        target_roles=target_roles,
        publish_at=publish_at,
        expire_at=expire_at,
        status=initial_status,
        author=user,
    )

    if target_classes:
        notice.target_classes.set(target_classes)

    # Activity Logging (§10)
    if initial_status == NoticeStatus.DRAFT:
        action_name = ActionChoices.NOTICE_CREATED
        desc = f"Saved notice draft '{notice.title}'."
    elif initial_status == NoticeStatus.SCHEDULED:
        action_name = ActionChoices.NOTICE_SCHEDULED
        desc = f"Scheduled notice '{notice.title}' for {publish_at.strftime('%Y-%m-%d %H:%M:%S')}."
    else:
        action_name = ActionChoices.NOTICE_PUBLISHED
        desc = f"Published notice '{notice.title}'."

    log_activity(
        actor=user,
        action=action_name,
        module=ModuleChoices.NOTICES,
        entity_type='Notice',
        entity_id=str(notice.id),
        entity_display=notice.title,
        description=desc,
        metadata={
            'title': notice.title,
            'target_roles': notice.target_roles,
            'target_classes_count': notice.target_classes.count(),
            'publish_at': notice.publish_at.isoformat() if notice.publish_at else None,
            'expire_at': notice.expire_at.isoformat() if notice.expire_at else None,
            'status': initial_status,
        }
    )

    return notice


@transaction.atomic
def update_notice(
    *,
    notice: Notice,
    user,
    title: Optional[str] = None,
    body_markdown: Optional[str] = None,
    target_roles: Optional[List[str]] = None,
    target_classes: Optional[List[Any]] = None,
    publish_at=None,
    expire_at=None,
    save_as_draft: Optional[bool] = None,
) -> Notice:
    """
    Updates an existing Notice. Sets edited_at and last_edited_by, recomputes status,
    and logs notice.edited with field-level diffs.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and notice.author_id != user.id:
        raise ValidationError("Teachers may only edit their own authored notices.")

    effective_roles = target_roles if target_roles is not None else notice.target_roles
    effective_classes = target_classes if target_classes is not None else list(notice.target_classes.all())
    effective_publish_at = publish_at if publish_at is not None else notice.publish_at
    effective_expire_at = expire_at if expire_at is not None else notice.expire_at

    validate_notice_targeting_and_scope(
        user=user,
        target_roles=effective_roles,
        target_classes=effective_classes,
        publish_at=effective_publish_at,
        expire_at=effective_expire_at,
    )

    now = timezone.now()
    changes = {}

    if title is not None and title.strip() != notice.title:
        changes['title'] = {'old': notice.title, 'new': title.strip()}
        notice.title = title.strip()

    if body_markdown is not None and body_markdown != notice.body_markdown:
        changes['body_markdown'] = {'old': get_body_preview(notice.body_markdown, 60), 'new': get_body_preview(body_markdown, 60)}
        notice.body_markdown = body_markdown

    if target_roles is not None and target_roles != notice.target_roles:
        changes['target_roles'] = {'old': notice.target_roles, 'new': target_roles}
        notice.target_roles = target_roles

    if publish_at is not None and publish_at != notice.publish_at:
        changes['publish_at'] = {
            'old': notice.publish_at.isoformat() if notice.publish_at else None,
            'new': publish_at.isoformat() if publish_at else None
        }
        notice.publish_at = publish_at

    if expire_at is not None and expire_at != notice.expire_at:
        changes['expire_at'] = {
            'old': notice.expire_at.isoformat() if notice.expire_at else None,
            'new': expire_at.isoformat() if expire_at else None
        }
        notice.expire_at = expire_at

    # Status recomputation
    old_status = notice.status
    if save_as_draft is True:
        notice.status = NoticeStatus.DRAFT
    elif save_as_draft is False or notice.status != NoticeStatus.DRAFT:
        if notice.publish_at > now:
            notice.status = NoticeStatus.SCHEDULED
        else:
            notice.status = NoticeStatus.PUBLISHED

    if old_status != notice.status:
        changes['status'] = {'old': old_status, 'new': notice.status}

    # Mark as edited
    notice.edited_at = now
    notice.last_edited_by = user
    notice.save()

    if target_classes is not None:
        old_class_names = list(notice.target_classes.values_list('class_grade__name', flat=True))
        notice.target_classes.set(target_classes)
        new_class_names = list(notice.target_classes.values_list('class_grade__name', flat=True))
        if old_class_names != new_class_names:
            changes['target_classes'] = {'old': old_class_names, 'new': new_class_names}

    log_activity(
        actor=user,
        action=ActionChoices.NOTICE_EDITED,
        module=ModuleChoices.NOTICES,
        entity_type='Notice',
        entity_id=str(notice.id),
        entity_display=notice.title,
        description=f"Edited notice '{notice.title}'.",
        changes=changes,
        metadata={'is_edited': True, 'edited_at': notice.edited_at.isoformat()}
    )

    return notice


@transaction.atomic
def delete_notice(*, notice: Notice, user) -> None:
    """
    Hard deletes a notice regardless of status.
    Sequence:
    1. Writes ActivityLog notice.deleted BEFORE deleting the row with §4 metadata.
    2. Deletes each attachment storage file via file.delete(save=False).
    3. Deletes Notice row (attachments cascade).
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and notice.author_id != user.id:
        raise ValidationError("Teachers may only delete their own authored notices.")

    now = timezone.now()
    class_names = list(notice.target_classes.values_list('class_grade__name', flat=True))
    author_name = notice.author.get_full_name() or notice.author.username
    status_at_deletion = effective_status(notice, now)
    body_preview = get_body_preview(notice.body_markdown, 200)
    attachments = list(notice.attachments.all())

    # 1. Activity Log written BEFORE row deletion (§4)
    log_activity(
        actor=user,
        action=ActionChoices.NOTICE_DELETED,
        module=ModuleChoices.NOTICES,
        entity_type='Notice',
        entity_id=str(notice.id),
        entity_display=notice.title,
        description=f"Permanently deleted notice '{notice.title}' (was {status_at_deletion}).",
        metadata={
            'notice_title': notice.title,
            'author_name': author_name,
            'target_roles': notice.target_roles,
            'target_class_names': class_names,
            'status_at_deletion': status_at_deletion,
            'publish_at': notice.publish_at.isoformat() if notice.publish_at else None,
            'expire_at': notice.expire_at.isoformat() if notice.expire_at else None,
            'attachment_count': len(attachments),
            'body_preview': body_preview,
        }
    )

    # 2. Delete each attachment's storage file
    for att in attachments:
        if att.file:
            att.file.delete(save=False)

    # 3. Delete the Notice row (cascade deletes NoticeAttachment rows)
    notice.delete()


@transaction.atomic
def add_notice_attachment(*, notice: Notice, file, user, order: int = 0) -> NoticeAttachment:
    """
    Validates and stores an attachment for a notice.
    Enforces max 5 attachments, max 5 MB per file, and allowed extensions.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and notice.author_id != user.id:
        raise ValidationError("Teachers may only manage attachments for their own notices.")

    # Max 5 attachments
    current_count = notice.attachments.count()
    if current_count >= MAX_ATTACHMENTS_PER_NOTICE:
        raise ValidationError(f"A notice cannot have more than {MAX_ATTACHMENTS_PER_NOTICE} attachments.")

    # Max 5 MB
    if file.size > MAX_ATTACHMENT_SIZE_BYTES:
        raise ValidationError(f"File size exceeds maximum limit of 5 MB ({file.size / (1024 * 1024):.1f} MB provided).")

    # Extension check
    orig_name = file.name
    _, ext = os.path.splitext(orig_name.lower())
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"Unsupported file format '{ext}'. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}.")

    file_type = AttachmentFileType.PDF if ext == '.pdf' else AttachmentFileType.IMAGE

    attachment = NoticeAttachment.objects.create(
        notice=notice,
        file=file,
        file_type=file_type,
        original_filename=orig_name,
        order=order or current_count,
    )

    log_activity(
        actor=user,
        action=ActionChoices.NOTICE_ATTACHMENT_ADDED,
        module=ModuleChoices.NOTICES,
        entity_type='NoticeAttachment',
        entity_id=str(attachment.id),
        entity_display=orig_name,
        description=f"Added attachment '{orig_name}' to notice '{notice.title}'.",
        metadata={
            'notice_id': str(notice.id),
            'filename': orig_name,
            'file_type': file_type,
            'size_bytes': file.size,
        }
    )

    return attachment


@transaction.atomic
def delete_notice_attachment(*, attachment: NoticeAttachment, user) -> None:
    """
    Removes a notice attachment file and record with ActivityLog entry.
    """
    notice = attachment.notice
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and notice.author_id != user.id:
        raise ValidationError("Teachers may only manage attachments for their own notices.")

    orig_name = attachment.original_filename
    attachment_id = str(attachment.id)

    log_activity(
        actor=user,
        action=ActionChoices.NOTICE_ATTACHMENT_REMOVED,
        module=ModuleChoices.NOTICES,
        entity_type='NoticeAttachment',
        entity_id=attachment_id,
        entity_display=orig_name,
        description=f"Removed attachment '{orig_name}' from notice '{notice.title}'.",
        metadata={
            'notice_id': str(notice.id),
            'filename': orig_name,
        }
    )

    if attachment.file:
        attachment.file.delete(save=False)
    attachment.delete()
