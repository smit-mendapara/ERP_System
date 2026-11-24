import uuid
from django.conf import settings
from django.db import models


def alumni_photo_upload_path(instance, filename):
    """Generate safe unique storage path for alumni profile photo override."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'jpg'
    return f"alumni/photos/{instance.id}_{uuid.uuid4().hex[:8]}.{ext}"


class PassingOutBatch(models.Model):
    """
    Cohort / batch definition for graduating/leaving students (e.g. 'Class 12 — 2026').
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True, help_text="Unique batch name (e.g. 'Class 12 — 2026').")
    graduating_academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='alumni_batches',
        help_text="Academic year in which this cohort passed out."
    )
    graduating_class = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='alumni_batches',
        help_text="Class offering when the batch completed."
    )
    is_active = models.BooleanField(default=True, help_text="Indicates whether this batch is currently active.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_alumni_batches',
        help_text="Administrator who created this batch record."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Passing-Out Batch"
        verbose_name_plural = "Passing-Out Batches"
        ordering = ['-graduating_academic_year__start_date', 'name']

    def __str__(self):
        status = "Active" if self.is_active else "Inactive"
        return f"{self.name} [{status}]"


class AlumniProfile(models.Model):
    """
    Formal alumni profile record linked one-to-one to an existing Student.
    Only students who have status = 'LEFT' may be promoted to Alumni.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.OneToOneField(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='alumni_profile',
        help_text="Associated student record."
    )
    batch = models.ForeignKey(
        PassingOutBatch,
        on_delete=models.PROTECT,
        related_name='alumni_profiles',
        help_text="The passing-out cohort to which this alumnus belongs."
    )

    # Contact & Location details (Self-editable)
    contact_mobile = models.CharField(max_length=32, blank=True, null=True, help_text="Alumni mobile phone number.")
    contact_email = models.EmailField(blank=True, null=True, help_text="Alumni primary email address.")
    current_address = models.TextField(blank=True, null=True, help_text="Current residential address.")
    current_city = models.CharField(max_length=100, blank=True, null=True, help_text="Current city of residence.")
    current_country = models.CharField(max_length=100, blank=True, null=True, help_text="Current country of residence.")

    # Higher Education (Self-editable)
    higher_education_institution = models.CharField(max_length=200, blank=True, null=True, help_text="University or college name.")
    higher_education_degree = models.CharField(max_length=100, blank=True, null=True, help_text="Degree (e.g. B.Tech, B.Sc, MBBS).")
    higher_education_field = models.CharField(max_length=100, blank=True, null=True, help_text="Major / field of study.")
    higher_education_year = models.PositiveIntegerField(blank=True, null=True, help_text="Graduation year.")

    # Career & Professional details (Self-editable)
    occupation_title = models.CharField(max_length=150, blank=True, null=True, help_text="Current job title / designation.")
    occupation_organisation = models.CharField(max_length=150, blank=True, null=True, help_text="Current employer / organization.")
    linkedin_url = models.URLField(blank=True, null=True, help_text="LinkedIn profile URL.")
    personal_website = models.URLField(blank=True, null=True, help_text="Personal website or portfolio URL.")

    # Biography & Achievements (Self-editable)
    bio = models.TextField(blank=True, null=True, help_text="Brief professional bio or personal summary.")
    achievements = models.TextField(blank=True, null=True, help_text="Notable achievements, awards, or publications.")
    photo_override = models.ImageField(
        upload_to=alumni_photo_upload_path,
        blank=True,
        null=True,
        help_text="Optional updated photo overriding the original student photo."
    )

    # Privacy & Flags
    hide_from_directory = models.BooleanField(
        default=False,
        help_text="If True, hides this profile from the batchmate directory."
    )
    do_not_contact = models.BooleanField(
        default=False,
        help_text="Administrative DNC / deceased flag. If True, indicates institutional communication should be suppressed."
    )

    # Promotion audit metadata
    promoted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='promoted_alumni',
        help_text="Administrator who promoted this student to alumni."
    )
    promoted_at = models.DateTimeField(auto_now_add=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Alumni Profile"
        verbose_name_plural = "Alumni Profiles"
        ordering = ['-promoted_at']
        indexes = [
            models.Index(fields=['batch', 'hide_from_directory']),
            models.Index(fields=['current_city']),
            models.Index(fields=['current_country']),
        ]

    def __str__(self):
        return f"{self.student.first_name} {self.student.last_name} ({self.batch.name})"

    @property
    def display_photo(self):
        """Returns photo_override if present, else original student photo."""
        if self.photo_override:
            return self.photo_override
        return self.student.photo

