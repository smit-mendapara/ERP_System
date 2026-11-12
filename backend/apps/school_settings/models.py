import uuid
from django.core.exceptions import ValidationError
from django.db import models


def validate_image_file_extension_and_size(file):
    """Validate uploaded image size (max 2MB) and extensions."""
    max_size_mb = 2
    if file.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"Image file size cannot exceed {max_size_mb} MB.")

    valid_extensions = ('.png', '.jpg', '.jpeg', '.webp')
    name = file.name.lower()
    if not any(name.endswith(ext) for ext in valid_extensions):
        raise ValidationError("Only .png, .jpg, .jpeg, and .webp images are supported.")


def school_logo_path(instance, filename):
    """Deterministic path for school logo."""
    ext = filename.split('.')[-1].lower()
    return f"school/logo.{ext}"


class SchoolProfile(models.Model):
    """
    Singleton model representing the single educational institution.
    Enforces a single-row constraint in the database.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, help_text="Full legal name of the school.")
    logo = models.ImageField(
        upload_to=school_logo_path,
        null=True,
        blank=True,
        validators=[validate_image_file_extension_and_size],
        help_text="Official school logo image."
    )
    address = models.TextField(help_text="Physical mailing and campus address.")
    contact_number = models.CharField(max_length=32, help_text="Primary telephone / contact number.")
    email = models.EmailField(help_text="Official contact email address.")
    website = models.URLField(max_length=255, blank=True, help_text="Official school website URL.")
    description = models.TextField(blank=True, help_text="Brief description or mission statement.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'school_settings'
        verbose_name = "School Profile"
        verbose_name_plural = "School Profile"

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if not self.pk or not SchoolProfile.objects.filter(pk=self.pk).exists():
            if SchoolProfile.objects.exists():
                raise ValidationError("Only one school profile can exist in the system.")

    def save(self, *args, **kwargs):
        """Prevent creation of multiple school profiles."""
        if not self.pk or not SchoolProfile.objects.filter(pk=self.pk).exists():
            if SchoolProfile.objects.exists():
                raise ValidationError("Only one school profile can exist in the system.")
        super().save(*args, **kwargs)


class WorkingDay(models.Model):
    """
    Weekly working days configuration (Monday through Sunday).
    """
    DAYS_OF_WEEK = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    day = models.IntegerField(choices=DAYS_OF_WEEK, unique=True, help_text="Day of the week (0=Monday, 6=Sunday).")
    is_working_day = models.BooleanField(default=True, help_text="Flag indicating if the day is an active school working day.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'school_settings'
        verbose_name = "Working Day"
        verbose_name_plural = "Working Days"
        ordering = ['day']

    def __str__(self):
        status = "Working" if self.is_working_day else "Non-Working"
        return f"{self.get_day_display()}: {status}"


class AdmissionNumberConfig(models.Model):
    """
    Singleton configuration for automated sequential admission number generation.
    Format: {prefix}{year}{sequence} (e.g. STU20260001).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    prefix = models.CharField(
        max_length=16,
        default="STU",
        help_text="Admission number prefix (e.g. 'STU' or 'DPS')."
    )
    sequence_length = models.PositiveIntegerField(
        default=4,
        help_text="Total digits for zero-padding the sequence (e.g. 4 for '0001')."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'school_settings'
        verbose_name = "Admission Number Configuration"
        verbose_name_plural = "Admission Number Configuration"

    def clean(self):
        super().clean()
        if not self.pk or not AdmissionNumberConfig.objects.filter(pk=self.pk).exists():
            if AdmissionNumberConfig.objects.exists():
                raise ValidationError("Only one Admission Number Configuration can exist in the system.")

        clean_prefix = (self.prefix or "").strip().upper()
        if not clean_prefix:
            raise ValidationError({"prefix": "Prefix cannot be blank."})
        if not clean_prefix.isalnum():
            raise ValidationError({"prefix": "Prefix must be alphanumeric."})
        self.prefix = clean_prefix

        if self.sequence_length < 3 or self.sequence_length > 8:
            raise ValidationError({"sequence_length": "Sequence length must be between 3 and 8 digits."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Format: {self.prefix}{{YEAR}}{'0' * self.sequence_length}"


class RollNumberConfig(models.Model):
    """
    Singleton configuration for bulk roll number assignment sorting preference.
    """
    class SortByChoices(models.TextChoices):
        FIRST_NAME = 'FIRST_NAME', 'First Name (A–Z)'
        LAST_NAME = 'LAST_NAME', 'Last Name (A–Z)'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sort_by = models.CharField(
        max_length=16,
        choices=SortByChoices.choices,
        default=SortByChoices.FIRST_NAME,
        help_text="Alphabetical criteria used when auto-assigning student roll numbers."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'school_settings'
        verbose_name = "Roll Number Configuration"
        verbose_name_plural = "Roll Number Configuration"

    def clean(self):
        super().clean()
        if not self.pk or not RollNumberConfig.objects.filter(pk=self.pk).exists():
            if RollNumberConfig.objects.exists():
                raise ValidationError("Only one Roll Number Configuration can exist in the system.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Roll Number Sort: {self.get_sort_by_display()}"


class EmployeeIDConfig(models.Model):
    """
    Singleton configuration for automated sequential employee ID generation.
    Format: {prefix}{year}{sequence} (e.g. EMP20260001).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    prefix = models.CharField(
        max_length=16,
        default="EMP",
        help_text="Employee ID prefix (e.g. 'EMP' or 'DPS-EMP')."
    )
    sequence_length = models.PositiveIntegerField(
        default=4,
        help_text="Total digits for zero-padding the sequence (e.g. 4 for '0001')."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'school_settings'
        verbose_name = "Employee ID Configuration"
        verbose_name_plural = "Employee ID Configuration"

    def clean(self):
        super().clean()
        if not self.pk or not EmployeeIDConfig.objects.filter(pk=self.pk).exists():
            if EmployeeIDConfig.objects.exists():
                raise ValidationError("Only one Employee ID Configuration can exist in the system.")

        clean_prefix = (self.prefix or "").strip().upper()
        if not clean_prefix:
            raise ValidationError({"prefix": "Prefix cannot be blank."})
        if not clean_prefix.isalnum():
            raise ValidationError({"prefix": "Prefix must be alphanumeric."})
        self.prefix = clean_prefix

        if self.sequence_length < 3 or self.sequence_length > 8:
            raise ValidationError({"sequence_length": "Sequence length must be between 3 and 8 digits."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Format: {self.prefix}{{YEAR}}{'0' * self.sequence_length}"


SUPPORTED_CERTIFICATE_PLACEHOLDERS = {
    'student_name': 'Full name of student',
    'admission_number': 'Admission number of student',
    'date_of_birth': 'Date of birth (formatted YYYY-MM-DD)',
    'gender': 'Gender display value',
    'class_name': 'Academic Class name',
    'section_name': 'Section name',
    'roll_number': 'Assigned roll number or N/A',
    'academic_year': 'Academic Year interval (e.g. 2026-2027)',
    'school_name': 'Official School Name',
    'school_address': 'School Address',
    'school_contact': 'School Phone Number',
    'school_email': 'School Email Address',
    'issue_date': 'Certificate issue date',
    'reason_for_leaving': 'Reason for leaving (Transfer Certificate)',
    'conduct_remarks': 'Conduct / Character assessment',
    'date_of_leaving': 'Date student left institution',
    'dues_cleared': 'Confirmation of cleared financial/academic dues',
}


def validate_template_placeholders(text):
    """
    Inspects string for {{ placeholder }} tokens and raises ValidationError if an unknown tag is found.
    """
    import re
    if not text:
        return
    matches = re.findall(r'\{\{\s*([a-zA-Z0-9_]+)\s*\}\}', text)
    invalid_tokens = [m for m in matches if m not in SUPPORTED_CERTIFICATE_PLACEHOLDERS]
    if invalid_tokens:
        raise ValidationError(
            f"Unsupported placeholders found: {', '.join(f'{{{{ {t} }}}}' for t in invalid_tokens)}. "
            f"Allowed placeholders: {', '.join(f'{{{{ {k} }}}}' for k in sorted(SUPPORTED_CERTIFICATE_PLACEHOLDERS.keys()))}."
        )


class CertificateTemplate(models.Model):
    """
    Certificate templates managed under School Settings.
    Supports Transfer, Bonafide, and Conduct certificate types with versioning.
    """
    class CertificateTypeChoices(models.TextChoices):
        TRANSFER_CERTIFICATE = 'TRANSFER_CERTIFICATE', 'Transfer Certificate'
        BONAFIDE_CERTIFICATE = 'BONAFIDE_CERTIFICATE', 'Bonafide Certificate'
        CONDUCT_CERTIFICATE = 'CONDUCT_CERTIFICATE', 'Conduct Certificate'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    certificate_type = models.CharField(
        max_length=64,
        choices=CertificateTypeChoices.choices,
        help_text="Classification of certificate."
    )
    title = models.CharField(max_length=150, help_text="Template title/label.")
    version = models.PositiveIntegerField(default=1, help_text="Template version number.")
    heading = models.CharField(max_length=200, default="CERTIFICATE OF ATTESTATION")
    subheading = models.CharField(max_length=200, blank=True, default="")
    body_content = models.TextField(help_text="Main certificate prose with {{ placeholders }}.")
    footer_content = models.TextField(blank=True, default="", help_text="Optional footer text / notes.")
    signature_title = models.CharField(max_length=100, default="Principal / Headmaster")
    include_school_logo = models.BooleanField(default=True, help_text="Whether to include school logo in header.")
    is_active = models.BooleanField(default=True, help_text="Only one active template allowed per certificate type.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'school_settings'
        verbose_name = "Certificate Template"
        verbose_name_plural = "Certificate Templates"
        ordering = ['certificate_type', '-version']

    def clean(self):
        super().clean()
        for field_name in ['heading', 'subheading', 'body_content', 'footer_content']:
            val = getattr(self, field_name, '')
            try:
                validate_template_placeholders(val)
            except ValidationError as e:
                raise ValidationError({field_name: e.message})

    def save(self, *args, **kwargs):
        self.clean()
        if self.is_active:
            # Atomically deactivate any other active template of the same type
            CertificateTemplate.objects.filter(
                certificate_type=self.certificate_type,
                is_active=True
            ).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    def __str__(self):
        status = "Active" if self.is_active else "Archived"
        return f"{self.title} (v{self.version}) - {self.get_certificate_type_display()} [{status}]"
