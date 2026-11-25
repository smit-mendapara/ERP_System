import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class EventCategory(models.TextChoices):
    ACADEMIC = 'ACADEMIC', 'Academic'
    CULTURAL = 'CULTURAL', 'Cultural'
    SPORTS = 'SPORTS', 'Sports'
    MEETING = 'MEETING', 'Meeting'
    PTM = 'PTM', 'Parent-Teacher Meeting'
    HOLIDAY = 'HOLIDAY', 'Holiday'
    OTHER = 'OTHER', 'Other'


class EventStatus(models.TextChoices):
    DRAFT = 'DRAFT', 'Draft'
    PUBLISHED = 'PUBLISHED', 'Published'
    CANCELLED = 'CANCELLED', 'Cancelled'


class AudienceRole(models.TextChoices):
    ALL = 'ALL', 'All'
    STUDENT = 'STUDENT', 'Student'
    PARENT = 'PARENT', 'Parent'
    TEACHER = 'TEACHER', 'Teacher'
    STAFF = 'STAFF', 'Staff'
    ALUMNI = 'ALUMNI', 'Alumni'


def event_attachment_upload_path(instance, filename):
    """Generate safe unique storage path for event attachment."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'bin'
    event_id = instance.event_id or 'temp'
    return f"events/{event_id}/{uuid.uuid4().hex[:12]}.{ext}"


class Event(models.Model):
    """
    Event entity authored by School Admin, Principal, or Teachers.
    Supports audience targeting across roles and classes, multi-day scheduling,
    status tracking, and cancellation with reason.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, help_text="Headline or title of the event.")
    description_markdown = models.TextField(
        blank=True,
        default="",
        help_text="Markdown formatted detailed description of the event."
    )
    category = models.CharField(
        max_length=20,
        choices=EventCategory.choices,
        help_text="Classification category of the event."
    )
    start_at = models.DateTimeField(db_index=True, help_text="Event start timestamp.")
    end_at = models.DateTimeField(db_index=True, help_text="Event end timestamp.")
    is_all_day = models.BooleanField(
        default=False,
        help_text="Indicates an all-day event spanning one or more calendar days."
    )
    location = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text="Physical venue, room, or online link."
    )
    audience_roles = models.JSONField(
        default=list,
        help_text="List of target audience roles from AudienceRole (e.g. ['STUDENT', 'PARENT'])."
    )
    audience_classes = models.ManyToManyField(
        'academics.AcademicClass',
        blank=True,
        related_name='events',
        help_text="Optional class-specific targeting (only permitted for Student, Parent, Teacher)."
    )
    status = models.CharField(
        max_length=20,
        choices=EventStatus.choices,
        default=EventStatus.DRAFT,
        db_index=True,
        help_text="Stored event status: DRAFT, PUBLISHED, or CANCELLED."
    )
    cancel_reason = models.TextField(
        blank=True,
        default="",
        help_text="Mandatory explanation when the event is cancelled."
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when cancellation occurred."
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='cancelled_events',
        help_text="User who cancelled the event."
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='authored_events',
        help_text="User who originally authored this event."
    )
    edited_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of the most recent modification."
    )
    last_edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='edited_events',
        help_text="User who last updated this event."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'events'
        verbose_name = "Event"
        verbose_name_plural = "Events"
        ordering = ['start_at', 'title']

    def __str__(self):
        return f"{self.title} [{self.category}] ({self.status})"

    @property
    def is_edited(self) -> bool:
        return self.edited_at is not None

    @property
    def is_cancelled(self) -> bool:
        return self.status == EventStatus.CANCELLED

    @property
    def effective_status(self) -> str:
        """Effective status: DRAFT if stored=DRAFT; CANCELLED if stored=CANCELLED; else PUBLISHED."""
        return self.status

    def clean(self):
        super().clean()
        if self.end_at and self.start_at and self.end_at < self.start_at:
            raise ValidationError({"end_at": "End date/time cannot be before start date/time."})

        if not self.audience_roles:
            raise ValidationError({"audience_roles": "At least one audience role must be selected."})

        valid_roles = set(AudienceRole.values)
        invalid_roles = set(self.audience_roles) - valid_roles
        if invalid_roles:
            raise ValidationError({"audience_roles": f"Invalid audience role(s): {', '.join(invalid_roles)}"})

        if self.status == EventStatus.CANCELLED and not (self.cancel_reason or '').strip():
            raise ValidationError({"cancel_reason": "Cancellation reason is required when cancelling an event."})

        # M2M validation for audience_classes when already persisted
        if self.pk:
            classes_exist = self.audience_classes.exists()
            if classes_exist:
                if AudienceRole.ALL in self.audience_roles:
                    raise ValidationError({"audience_classes": "Target classes must be empty when ALL roles are targeted."})
                if AudienceRole.STAFF in self.audience_roles or AudienceRole.ALUMNI in self.audience_roles:
                    raise ValidationError({"audience_classes": "Target classes must be empty when targeting Staff or Alumni."})
                allowed_class_roles = {AudienceRole.STUDENT, AudienceRole.PARENT, AudienceRole.TEACHER}
                if not set(self.audience_roles).intersection(allowed_class_roles):
                    raise ValidationError({"audience_classes": "Target classes can only be specified when Student, Parent, or Teacher is targeted."})


class AttachmentFileType(models.TextChoices):
    IMAGE = 'IMAGE', 'Image'
    PDF = 'PDF', 'PDF'


class EventAttachment(models.Model):
    """
    Supporting image or PDF attachment for an event.
    Cascade deleted on event hard deletion, with storage files unlinked.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='attachments'
    )
    file = models.FileField(upload_to=event_attachment_upload_path)
    file_type = models.CharField(max_length=10, choices=AttachmentFileType.choices)
    original_filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'events'
        verbose_name = "Event Attachment"
        verbose_name_plural = "Event Attachments"
        ordering = ['order', 'uploaded_at']

    def __str__(self):
        return f"{self.original_filename} ({self.file_type})"
