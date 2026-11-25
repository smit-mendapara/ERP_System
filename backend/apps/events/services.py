import os
from typing import List, Optional, Any
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from core.targeting import (
    get_body_preview,
    get_current_academic_year,
    get_teacher_assigned_classes,
)
from .models import (
    Event,
    EventAttachment,
    EventCategory,
    EventStatus,
    AudienceRole,
    AttachmentFileType,
)
from .permissions import (
    is_school_admin_user,
    is_principal_user,
    is_teacher_user,
)

MAX_ATTACHMENTS_PER_EVENT = 5
MAX_ATTACHMENT_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.pdf'}


def validate_event_targeting_and_scope(
    *,
    user,
    category: str,
    audience_roles: List[str],
    audience_classes: Optional[List[Any]] = None,
    start_at=None,
    end_at=None,
):
    """
    Validates event targeting, role-class relationships, date order,
    and teacher scoping rules.
    """
    if start_at and end_at and end_at < start_at:
        raise ValidationError({"end_at": "End date/time cannot be before start date/time."})

    if not audience_roles:
        raise ValidationError({"audience_roles": "At least one audience role must be selected."})

    valid_roles = set(AudienceRole.values)
    invalid_roles = set(audience_roles) - valid_roles
    if invalid_roles:
        raise ValidationError({"audience_roles": f"Invalid audience role(s): {', '.join(sorted(invalid_roles))}"})

    has_all = AudienceRole.ALL in audience_roles
    has_staff = AudienceRole.STAFF in audience_roles
    has_alumni = AudienceRole.ALUMNI in audience_roles
    class_count = len(audience_classes) if audience_classes else 0

    # If audience_roles contains ALL, audience_classes must be empty
    if has_all and class_count > 0:
        raise ValidationError({"audience_classes": "Target classes must be empty when 'ALL' roles are targeted."})

    # If audience_roles contains STAFF or ALUMNI, audience_classes must be empty
    if (has_staff or has_alumni) and class_count > 0:
        raise ValidationError({"audience_classes": "Target classes must be empty when targeting Staff or Alumni."})

    # classes non-empty => roles include one of STUDENT/PARENT/TEACHER
    allowed_class_roles = {AudienceRole.STUDENT, AudienceRole.PARENT, AudienceRole.TEACHER}
    if class_count > 0 and not any(r in allowed_class_roles for r in audience_roles):
        raise ValidationError({"audience_classes": "Target classes can only be specified when Student, Parent, or Teacher is targeted."})

    # Teacher scope rules:
    # roles subset {STUDENT,PARENT,TEACHER}, classes non-empty subset of teacher assignments, category in {ACADEMIC,PTM,OTHER}
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and is_teacher_user(user):
        allowed_teacher_categories = {EventCategory.ACADEMIC, EventCategory.PTM, EventCategory.OTHER}
        if category not in allowed_teacher_categories:
            raise ValidationError({
                "category": f"Teachers may only publish events under categories: {', '.join(sorted(allowed_teacher_categories))}."
            })

        forbidden_roles = set(audience_roles) - allowed_class_roles
        if forbidden_roles:
            raise ValidationError({
                "audience_roles": f"Teachers may only target Student, Parent, or Teacher. Forbidden roles: {', '.join(sorted(forbidden_roles))}."
            })

        if class_count == 0:
            raise ValidationError({"audience_classes": "Teachers must target at least one assigned class."})

        current_year = get_current_academic_year()
        assigned_class_ids = set(str(c.id) for c in get_teacher_assigned_classes(user, current_year))
        requested_class_ids = set(str(c.id) if hasattr(c, 'id') else str(c) for c in (audience_classes or []))
        out_of_scope = requested_class_ids - assigned_class_ids
        if out_of_scope:
            raise ValidationError({
                "audience_classes": "Teachers can only publish events to their own assigned classes."
            })


@transaction.atomic
def create_event(
    *,
    title: str,
    description_markdown: str = "",
    category: str,
    start_at,
    end_at,
    is_all_day: bool = False,
    location: str = "",
    audience_roles: List[str],
    audience_classes: Optional[List[Any]] = None,
    save_as_draft: bool = False,
    user,
) -> Event:
    """
    Creates a new Event with validation, teacher scoping, and ActivityLog recording.
    Draft creation is not logged per spec.
    """
    validate_event_targeting_and_scope(
        user=user,
        category=category,
        audience_roles=audience_roles,
        audience_classes=audience_classes,
        start_at=start_at,
        end_at=end_at,
    )

    initial_status = EventStatus.DRAFT if save_as_draft else EventStatus.PUBLISHED

    event = Event.objects.create(
        title=title.strip(),
        description_markdown=description_markdown or "",
        category=category,
        start_at=start_at,
        end_at=end_at,
        is_all_day=is_all_day,
        location=location.strip() if location else "",
        audience_roles=audience_roles,
        status=initial_status,
        author=user,
    )

    if audience_classes:
        event.audience_classes.set(audience_classes)

    # Activity Log: only log event.published when created directly as published (draft creation is NOT logged)
    if initial_status == EventStatus.PUBLISHED:
        class_names = list(event.audience_classes.values_list('class_grade__name', flat=True))
        log_activity(
            actor=user,
            action=ActionChoices.EVENT_PUBLISHED,
            module=ModuleChoices.EVENTS,
            entity_type='Event',
            entity_id=str(event.id),
            entity_display=event.title,
            description=f"Published event '{event.title}'.",
            metadata={
                'title': event.title,
                'category': event.category,
                'start_at': event.start_at.isoformat(),
                'end_at': event.end_at.isoformat(),
                'is_all_day': event.is_all_day,
                'location': event.location,
                'audience_roles': event.audience_roles,
                'audience_class_names': class_names,
            }
        )

    return event


@transaction.atomic
def update_event(
    *,
    event: Event,
    data: dict,
    user,
    attachments_changed: bool = False,
) -> Event:
    """
    Updates an Event, sets edited_at and last_edited_by, and records ActivityLog.
    Logs event.published if transitioning from DRAFT -> PUBLISHED.
    Otherwise logs event.edited with diff summary.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and event.author_id != user.id:
        raise ValidationError("Teachers may only edit their own authored events.")

    target_category = data.get('category', event.category)
    target_roles = data.get('audience_roles', event.audience_roles)
    target_start_at = data.get('start_at', event.start_at)
    target_end_at = data.get('end_at', event.end_at)
    target_classes = data.get('audience_classes')
    if target_classes is None:
        target_classes = list(event.audience_classes.all())

    validate_event_targeting_and_scope(
        user=user,
        category=target_category,
        audience_roles=target_roles,
        audience_classes=target_classes,
        start_at=target_start_at,
        end_at=target_end_at,
    )

    now = timezone.now()
    diff = []
    was_draft = (event.status == EventStatus.DRAFT)
    save_as_draft = data.get('save_as_draft')

    # Detect field changes
    if 'title' in data and data['title'] != event.title:
        diff.append(f"title: '{event.title}' -> '{data['title']}'")
        event.title = data['title'].strip()

    if 'description_markdown' in data and data['description_markdown'] != event.description_markdown:
        diff.append("description changed")
        event.description_markdown = data['description_markdown'] or ""

    if 'category' in data and data['category'] != event.category:
        diff.append(f"category: {event.category} -> {data['category']}")
        event.category = data['category']

    if 'start_at' in data and data['start_at'] != event.start_at:
        diff.append(f"start_at: {event.start_at} -> {data['start_at']}")
        event.start_at = data['start_at']

    if 'end_at' in data and data['end_at'] != event.end_at:
        diff.append(f"end_at: {event.end_at} -> {data['end_at']}")
        event.end_at = data['end_at']

    if 'is_all_day' in data and data['is_all_day'] != event.is_all_day:
        diff.append(f"is_all_day: {event.is_all_day} -> {data['is_all_day']}")
        event.is_all_day = data['is_all_day']

    if 'location' in data and data['location'] != event.location:
        diff.append(f"location: '{event.location}' -> '{data['location']}'")
        event.location = data['location'].strip() if data['location'] else ""

    if 'audience_roles' in data and data['audience_roles'] != event.audience_roles:
        diff.append(f"audience_roles: {event.audience_roles} -> {data['audience_roles']}")
        event.audience_roles = data['audience_roles']

    # Status transition handling
    becoming_published = False
    if was_draft and save_as_draft is False:
        event.status = EventStatus.PUBLISHED
        becoming_published = True
    elif save_as_draft is True:
        event.status = EventStatus.DRAFT

    event.edited_at = now
    event.last_edited_by = user
    event.save()

    if 'audience_classes' in data:
        old_class_names = set(event.audience_classes.values_list('class_grade__name', flat=True))
        event.audience_classes.set(data['audience_classes'])
        new_class_names = set(event.audience_classes.values_list('class_grade__name', flat=True))
        if old_class_names != new_class_names:
            diff.append("audience_classes changed")

    if attachments_changed:
        diff.append("attachments changed")

    # Logging
    if becoming_published:
        class_names = list(event.audience_classes.values_list('class_grade__name', flat=True))
        log_activity(
            actor=user,
            action=ActionChoices.EVENT_PUBLISHED,
            module=ModuleChoices.EVENTS,
            entity_type='Event',
            entity_id=str(event.id),
            entity_display=event.title,
            description=f"Published event '{event.title}' from draft.",
            metadata={
                'title': event.title,
                'category': event.category,
                'start_at': event.start_at.isoformat(),
                'end_at': event.end_at.isoformat(),
                'audience_roles': event.audience_roles,
                'audience_class_names': class_names,
            }
        )
    elif diff:
        log_activity(
            actor=user,
            action=ActionChoices.EVENT_EDITED,
            module=ModuleChoices.EVENTS,
            entity_type='Event',
            entity_id=str(event.id),
            entity_display=event.title,
            description=f"Edited event '{event.title}': {'; '.join(diff)}.",
            metadata={
                'title': event.title,
                'diff': diff,
                'edited_at': event.edited_at.isoformat(),
            }
        )

    return event


@transaction.atomic
def cancel_event(
    *,
    event: Event,
    cancel_reason: str,
    user,
) -> Event:
    """
    Cancels an event. Stays on calendar greyed + Cancelled tag.
    Idempotent: if already CANCELLED, returns event.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and event.author_id != user.id:
        raise ValidationError("Teachers may only cancel their own authored events.")

    if event.status == EventStatus.CANCELLED:
        return event

    reason = (cancel_reason or "").strip()
    if not reason:
        raise ValidationError({"cancel_reason": "Cancellation reason is required."})

    now = timezone.now()
    event.status = EventStatus.CANCELLED
    event.cancel_reason = reason
    event.cancelled_at = now
    event.cancelled_by = user
    event.save()

    log_activity(
        actor=user,
        action=ActionChoices.EVENT_CANCELLED,
        module=ModuleChoices.EVENTS,
        entity_type='Event',
        entity_id=str(event.id),
        entity_display=event.title,
        description=f"Cancelled event '{event.title}'. Reason: {reason}.",
        metadata={
            'title': event.title,
            'cancel_reason': reason,
            'cancelled_at': now.isoformat(),
            'cancelled_by_id': str(user.id),
        }
    )

    return event


@transaction.atomic
def delete_event(*, event: Event, user):
    """
    Hard delete of an event and its attachments:
    1. Writes ActivityLog BEFORE row deletion with all required metadata.
    2. Deletes physical storage files of all attachments.
    3. Deletes Event row from database.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and event.author_id != user.id:
        raise ValidationError("Teachers may only delete their own authored events.")

    author_name = event.author.get_full_name() or event.author.username
    class_names = list(event.audience_classes.values_list('class_grade__name', flat=True))
    attachments = list(event.attachments.all())
    body_preview = get_body_preview(event.description_markdown or "", max_chars=200)

    # 1. Activity Log written BEFORE row delete
    log_activity(
        actor=user,
        action=ActionChoices.EVENT_DELETED,
        module=ModuleChoices.EVENTS,
        entity_type='Event',
        entity_id=str(event.id),
        entity_display=event.title,
        description=f"Permanently deleted event '{event.title}' (was {event.status}).",
        metadata={
            'title': event.title,
            'author_name': author_name,
            'category': event.category,
            'start_at': event.start_at.isoformat() if event.start_at else None,
            'end_at': event.end_at.isoformat() if event.end_at else None,
            'location': event.location or "",
            'audience_roles': event.audience_roles,
            'audience_class_names': class_names,
            'status_at_deletion': event.status,
            'attachment_count': len(attachments),
            'description_preview': body_preview,
        }
    )

    # 2. Delete attachment files from storage
    for att in attachments:
        if att.file:
            att.file.delete(save=False)

    # 3. Hard delete database row
    event.delete()


@transaction.atomic
def add_event_attachment(*, event: Event, file, user, order: int = 0) -> EventAttachment:
    """
    Uploads and links an attachment to an event.
    Max 5 files, max 5MB each, extensions jpg, jpeg, png, webp, pdf.
    Attachment operations are not logged as separate log entries.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and event.author_id != user.id:
        raise ValidationError("Teachers may only modify attachments for their own authored events.")

    current_count = event.attachments.count()
    if current_count >= MAX_ATTACHMENTS_PER_EVENT:
        raise ValidationError(f"Maximum of {MAX_ATTACHMENTS_PER_EVENT} attachments allowed per event.")

    if file.size > MAX_ATTACHMENT_SIZE_BYTES:
        raise ValidationError("Attachment file size exceeds the 5 MB limit.")

    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"File type '{ext}' is not permitted. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}.")

    file_type = AttachmentFileType.PDF if ext == '.pdf' else AttachmentFileType.IMAGE

    return EventAttachment.objects.create(
        event=event,
        file=file,
        file_type=file_type,
        original_filename=file.name,
        order=order,
    )


@transaction.atomic
def delete_event_attachment(*, attachment: EventAttachment, user):
    """
    Unlinks storage file and removes EventAttachment row.
    """
    is_admin = is_school_admin_user(user) or is_principal_user(user)
    if not is_admin and attachment.event.author_id != user.id:
        raise ValidationError("Teachers may only modify attachments for their own authored events.")

    if attachment.file:
        attachment.file.delete(save=False)
    attachment.delete()
