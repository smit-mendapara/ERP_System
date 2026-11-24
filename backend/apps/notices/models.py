import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class NoticeRole(models.TextChoices):
    ALL = 'ALL', 'All'
    STUDENT = 'STUDENT', 'Student'
    PARENT = 'PARENT', 'Parent'
    TEACHER = 'TEACHER', 'Teacher'
    STAFF = 'STAFF', 'Staff'
    ALUMNI = 'ALUMNI', 'Alumni'


class NoticeStatus(models.TextChoices):
    DRAFT = 'DRAFT', 'Draft'
    SCHEDULED = 'SCHEDULED', 'Scheduled'
    PUBLISHED = 'PUBLISHED', 'Published'
    EXPIRED = 'EXPIRED', 'Expired'


def notice_attachment_upload_path(instance, filename):
    """Generate safe unique storage path for notice attachment."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'bin'
    notice_id = instance.notice_id or 'temp'
    return f"notices/{notice_id}/{uuid.uuid4().hex[:12]}.{ext}"


class Notice(models.Model):
    """
    Official notice / announcement broadcast with audience targeting (roles + classes).
    Authoritative status is dynamically computed at read time via effective_status.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, help_text="Headline or title of the notice.")
    body_markdown = models.TextField(help_text="Markdown formatted announcement content.")
    target_roles = models.JSONField(
        default=list,
        help_text="List of target audience roles from NoticeRole (e.g. ['STUDENT', 'PARENT'])."
    )
    target_classes = models.ManyToManyField(
        'academics.AcademicClass',
        blank=True,
        related_name='notices',
        help_text="Optional class-specific targeting (only permitted for Student, Parent, Teacher)."
    )
    publish_at = models.DateTimeField(help_text="Scheduled or direct publication timestamp.")
    expire_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Optional expiry timestamp. Null means the notice never expires."
    )
    status = models.CharField(
        max_length=20,
        choices=NoticeStatus.choices,
        default=NoticeStatus.DRAFT,
        help_text="Stored status snapshot for admin filtering. Effective status is computed at read time."
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='authored_notices',
        help_text="User who originally authored this notice."
    )
    edited_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of the most recent post-publish alteration."
    )
    last_edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='edited_notices',
        help_text="User who last updated this notice."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'notices'
        verbose_name = "Notice"
        verbose_name_plural = "Notices"
        ordering = ['-publish_at']

    def __str__(self):
        return f"{self.title} [{self.effective_status}]"

    @property
    def is_edited(self) -> bool:
        return self.edited_at is not None

    @property
    def effective_status(self) -> str:
        """Convenience property for current wall-clock effective status."""
        return self.get_effective_status(timezone.now())

    def get_effective_status(self, now=None) -> str:
        """Authoritative read-time status computation per spec §5."""
        if now is None:
            now = timezone.now()
        if self.status == NoticeStatus.DRAFT:
            return NoticeStatus.DRAFT
        if self.publish_at > now:
            return NoticeStatus.SCHEDULED
        if self.expire_at is not None and self.expire_at <= now:
            return NoticeStatus.EXPIRED
        return NoticeStatus.PUBLISHED

    def clean(self):
        super().clean()
        if self.expire_at and self.publish_at and self.publish_at > self.expire_at:
            raise ValidationError({"expire_at": "Expiry date must be on or after publication date."})

        if not self.target_roles:
            raise ValidationError({"target_roles": "At least one target role must be selected."})

        valid_roles = set(NoticeRole.values)
        invalid_roles = set(self.target_roles) - valid_roles
        if invalid_roles:
            raise ValidationError({"target_roles": f"Invalid role(s): {', '.join(invalid_roles)}"})

        if NoticeRole.ALL in self.target_roles and len(self.target_roles) > 1:
            # ALL covers all roles
            pass


class AttachmentFileType(models.TextChoices):
    IMAGE = 'IMAGE', 'Image'
    PDF = 'PDF', 'PDF'


class NoticeAttachment(models.Model):
    """
    Supporting image or PDF attachment for a notice.
    Cascade deleted on notice hard deletion, with storage files unlinked.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    notice = models.ForeignKey(
        Notice,
        on_delete=models.CASCADE,
        related_name='attachments'
    )
    file = models.FileField(upload_to=notice_attachment_upload_path)
    file_type = models.CharField(max_length=10, choices=AttachmentFileType.choices)
    original_filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'notices'
        verbose_name = "Notice Attachment"
        verbose_name_plural = "Notice Attachments"
        ordering = ['order', 'uploaded_at']

    def __str__(self):
        return f"{self.original_filename} ({self.file_type}) - Notice: {self.notice_id}"
