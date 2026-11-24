import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class CertificateType(models.Model):
    """
    Configurable certificate type definitions (e.g. TC, Bonafide, Character, etc.).
    """
    class SideEffectChoices(models.TextChoices):
        NONE = 'NONE', 'None'
        STUDENT_LEFT = 'STUDENT_LEFT', 'Mark Student as Left'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=32, unique=True, help_text="Unique slug code (e.g. TC, BONAFIDE).")
    display_name = models.CharField(max_length=128, help_text="Human-readable title.")
    validity_days = models.PositiveIntegerField(null=True, blank=True, help_text="Validity lifespan in days; null = no expiry.")
    max_per_student_lifetime = models.BooleanField(
        default=False,
        help_text="If True, only one non-cancelled certificate of this type can exist for a student."
    )
    allow_reissue_after_expiry = models.BooleanField(
        default=False,
        help_text="If True, an expired certificate of this type may be re-issued."
    )
    allow_bulk_issue = models.BooleanField(
        default=False,
        help_text="If True, permits bulk generation across classes or sections."
    )
    status_side_effect = models.CharField(
        max_length=32,
        choices=SideEffectChoices.choices,
        default=SideEffectChoices.NONE,
        help_text="Automated side-effect on student lifecycle status when issued."
    )
    requires_inputs = models.JSONField(
        default=list,
        blank=True,
        help_text="List of required custom input field keys (e.g. ['leaving_date', 'reason_for_leaving'])."
    )
    is_active = models.BooleanField(default=True, help_text="Active status.")
    sequence_prefix = models.CharField(max_length=16, default="CERT", help_text="Prefix used in sequential numbering (e.g. TC).")
    sequence_padding = models.PositiveIntegerField(default=4, help_text="Digit padding for sequential numbering (e.g. 4 -> 0001).")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Certificate Type"
        verbose_name_plural = "Certificate Types"
        ordering = ['code']

    def __str__(self):
        return f"{self.display_name} ({self.code})"


class CertificateTemplate(models.Model):
    """
    Template container for a specific CertificateType.
    Multiple versions of the template can exist over time.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    certificate_type = models.ForeignKey(
        CertificateType,
        on_delete=models.PROTECT,
        related_name='templates',
        help_text="Associated certificate type."
    )
    name = models.CharField(max_length=150, help_text="Template descriptor / title.")
    is_active = models.BooleanField(default=True, help_text="Only one template may be active per certificate type.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Certificate Template"
        verbose_name_plural = "Certificate Templates"
        ordering = ['certificate_type', '-created_at']

    def __str__(self):
        status = "Active" if self.is_active else "Inactive"
        return f"{self.name} - {self.certificate_type.code} [{status}]"

    def save(self, *args, **kwargs):
        if self.is_active:
            CertificateTemplate.objects.filter(
                certificate_type=self.certificate_type,
                is_active=True
            ).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    @property
    def latest_version(self):
        return self.versions.order_by('-version_number').first()


class CertificateTemplateVersion(models.Model):
    """
    Immutable versioned HTML template containing Jinja2 placeholders.
    Once a certificate is issued using a version, that version's html_content is permanently locked.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template = models.ForeignKey(
        CertificateTemplate,
        on_delete=models.CASCADE,
        related_name='versions'
    )
    version_number = models.PositiveIntegerField(help_text="Sequential version number.")
    html_content = models.TextField(help_text="Full HTML document with Jinja2 placeholders.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_certificate_templates'
    )
    note = models.CharField(max_length=255, blank=True, default="", help_text="Optional version change note.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Certificate Template Version"
        verbose_name_plural = "Certificate Template Versions"
        ordering = ['template', '-version_number']
        constraints = [
            models.UniqueConstraint(fields=['template', 'version_number'], name='unique_template_version')
        ]

    def __str__(self):
        return f"{self.template.name} (v{self.version_number})"


class CertificateNumberSequence(models.Model):
    """
    Gap-free sequential counter per (certificate_type, academic_year).
    Row locked with select_for_update() on assignment.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    certificate_type = models.ForeignKey(CertificateType, on_delete=models.PROTECT, related_name='number_sequences')
    academic_year = models.ForeignKey('academics.AcademicYear', on_delete=models.PROTECT, related_name='certificate_sequences')
    last_value = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Certificate Number Sequence"
        verbose_name_plural = "Certificate Number Sequences"
        constraints = [
            models.UniqueConstraint(fields=['certificate_type', 'academic_year'], name='unique_type_year_sequence')
        ]

    def __str__(self):
        return f"{self.certificate_type.code} - {self.academic_year.name}: {self.last_value}"


class Certificate(models.Model):
    """
    Permanent, immutable issued certificate record.
    Preserves exact rendered HTML and data snapshots.
    PDFs are dynamically compiled on-demand from rendered_html.
    """
    class StatusChoices(models.TextChoices):
        ISSUED = 'ISSUED', 'Issued'
        CANCELLED = 'CANCELLED', 'Cancelled'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey('students.Student', on_delete=models.PROTECT, related_name='certificates')
    certificate_type = models.ForeignKey(CertificateType, on_delete=models.PROTECT, related_name='certificates')
    template_version = models.ForeignKey(CertificateTemplateVersion, on_delete=models.PROTECT, related_name='certificates')
    academic_year = models.ForeignKey('academics.AcademicYear', on_delete=models.PROTECT, related_name='certificates')

    number = models.CharField(max_length=64, unique=True, db_index=True, help_text="Institutional certificate number, e.g. TC/2026-27/0001.")
    sequence_value = models.PositiveIntegerField(help_text="Sequence integer allocated in this academic year.")
    status = models.CharField(max_length=16, choices=StatusChoices.choices, default=StatusChoices.ISSUED)
    verification_code = models.CharField(max_length=32, unique=True, db_index=True, help_text="Short random alphanumeric code for public verification.")

    rendered_html = models.TextField(help_text="Frozen HTML snapshot with all placeholders rendered.")
    student_snapshot = models.JSONField(default=dict, help_text="Frozen student profile data at issue.")
    enrolment_snapshot = models.JSONField(default=dict, help_text="Frozen class/section/roll data at issue.")
    custom_snapshot = models.JSONField(default=dict, help_text="Frozen custom input key-values at issue.")

    valid_until = models.DateField(null=True, blank=True, help_text="Expiration date; null = permanent validity.")
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='issued_certificates')
    issued_at = models.DateTimeField(auto_now_add=True)

    reissue_of = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='reissues')

    cancelled_reason = models.TextField(blank=True, default="")
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='cancelled_certificates')
    cancelled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Certificate"
        verbose_name_plural = "Certificates"
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['student', 'certificate_type', 'status']),
            models.Index(fields=['verification_code']),
            models.Index(fields=['number']),
        ]

    def __str__(self):
        return f"{self.number} - {self.certificate_type.code} ({self.student.first_name} {self.student.last_name})"

    @property
    def is_expired(self):
        if not self.valid_until:
            return False
        return self.valid_until < timezone.now().date()


class CertificateRequest(models.Model):
    """
    Self-service portal request submitted by Student or Parent.
    Reviewed by School Admin or Principal.
    """
    class RequesterRoleChoices(models.TextChoices):
        STUDENT = 'STUDENT', 'Student'
        PARENT = 'PARENT', 'Parent'

    class StatusChoices(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey('students.Student', on_delete=models.PROTECT, related_name='certificate_requests')
    certificate_type = models.ForeignKey(CertificateType, on_delete=models.PROTECT, related_name='requests')
    requested_by_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='submitted_certificate_requests')
    requested_by_role = models.CharField(max_length=16, choices=RequesterRoleChoices.choices)
    input_values = models.JSONField(default=dict, blank=True, help_text="Key-values supplied by requester for type's required inputs.")

    status = models.CharField(max_length=16, choices=StatusChoices.choices, default=StatusChoices.PENDING)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='reviewed_certificate_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default="", help_text="Mandatory rejection rationale.")

    issued_certificate = models.ForeignKey(
        Certificate,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='origin_request',
        help_text="Certificate issued upon request approval."
    )
    viewed_by_requester = models.BooleanField(default=False, help_text="Track whether student/parent has seen latest status change.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Certificate Request"
        verbose_name_plural = "Certificate Requests"
        ordering = ['-created_at']

    def __str__(self):
        return f"Request {self.certificate_type.code} for {self.student.first_name} ({self.get_status_display()})"
