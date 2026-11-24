import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


def student_photo_upload_path(instance, filename):
    """Generate safe unique storage path for student photo."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'jpg'
    return f"students/photos/{instance.id}_{uuid.uuid4().hex[:8]}.{ext}"


def student_document_upload_path(instance, filename):
    """Generate safe unique storage path for student confidential documents."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'bin'
    return f"students/documents/{instance.student.id}/{uuid.uuid4().hex[:12]}.{ext}"


class Student(models.Model):
    """
    Permanent student identity record.
    Decoupled from academic-year-specific placements (represented in StudentEnrolment).
    """
    class GenderChoices(models.TextChoices):
        MALE = 'MALE', 'Male'
        FEMALE = 'FEMALE', 'Female'
        OTHER = 'OTHER', 'Other'
        NOT_SPECIFIED = 'NOT_SPECIFIED', 'Not Specified'

    class BloodGroupChoices(models.TextChoices):
        A_POS = 'A+', 'A+'
        A_NEG = 'A-', 'A-'
        B_POS = 'B+', 'B+'
        B_NEG = 'B-', 'B-'
        AB_POS = 'AB+', 'AB+'
        AB_NEG = 'AB-', 'AB-'
        O_POS = 'O+', 'O+'
        O_NEG = 'O-', 'O-'
        UNKNOWN = 'UNKNOWN', 'Unknown'

    class StatusChoices(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        INACTIVE = 'INACTIVE', 'Inactive'
        GRADUATED = 'GRADUATED', 'Graduated'
        LEFT = 'LEFT', 'Left'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='student_profile',
        help_text="Optional linked login user account for student portal access."
    )
    admission_number = models.CharField(
        max_length=64,
        unique=True,
        help_text="Unique institutional admission or registration identifier."
    )
    first_name = models.CharField(max_length=128, help_text="Student given name.")
    middle_name = models.CharField(max_length=128, blank=True, default="", help_text="Optional middle name.")
    last_name = models.CharField(max_length=128, help_text="Student surname / family name.")
    date_of_birth = models.DateField(help_text="Date of birth.")
    gender = models.CharField(
        max_length=16,
        choices=GenderChoices.choices,
        default=GenderChoices.NOT_SPECIFIED,
        help_text="Biological or self-identified gender."
    )
    blood_group = models.CharField(
        max_length=8,
        choices=BloodGroupChoices.choices,
        default=BloodGroupChoices.UNKNOWN,
        blank=True,
        help_text="Medical blood group."
    )
    photo = models.ImageField(
        upload_to=student_photo_upload_path,
        blank=True,
        null=True,
        help_text="Passport-size student avatar / photograph."
    )
    email = models.EmailField(blank=True, default="", help_text="Optional student or contact email address.")
    mobile_number = models.CharField(max_length=32, blank=True, default="", help_text="Primary contact phone number.")

    # Family Association
    family = models.ForeignKey(
        'parents.Family',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='students',
        help_text="Family unit to which this student belongs."
    )

    # Address Details
    address_line1 = models.CharField(max_length=255, blank=True, default="", help_text="Street address / house number.")
    address_line2 = models.CharField(max_length=255, blank=True, default="", help_text="Apartment, suite, or unit.")
    city = models.CharField(max_length=128, blank=True, default="", help_text="City / Town.")
    state = models.CharField(max_length=128, blank=True, default="", help_text="State / Province / Region.")
    postal_code = models.CharField(max_length=32, blank=True, default="", help_text="ZIP / Postal code.")

    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=128, blank=True, default="", help_text="Emergency contact person name.")
    emergency_contact_number = models.CharField(max_length=32, blank=True, default="", help_text="Emergency telephone number.")

    status = models.CharField(
        max_length=16,
        choices=StatusChoices.choices,
        default=StatusChoices.ACTIVE,
        help_text="Overall student lifecycle status."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'students'
        verbose_name = "Student"
        verbose_name_plural = "Students"
        ordering = ['last_name', 'first_name']
        constraints = [
            models.UniqueConstraint(
                Lower('admission_number'),
                name='unique_student_admission_number_ci'
            )
        ]

    def clean(self):
        super().clean()
        if self.admission_number:
            self.admission_number = self.admission_number.strip().upper()
            qs = Student.objects.filter(admission_number__iexact=self.admission_number)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"admission_number": f"A student with admission number '{self.admission_number}' already exists."})

        if self.first_name:
            self.first_name = self.first_name.strip()
        if self.last_name:
            self.last_name = self.last_name.strip()
        if self.middle_name:
            self.middle_name = self.middle_name.strip()

    def save(self, *args, **kwargs):
        if self.admission_number:
            self.admission_number = self.admission_number.strip().upper()
        if self.first_name:
            self.first_name = self.first_name.strip()
        if self.last_name:
            self.last_name = self.last_name.strip()
        if self.middle_name:
            self.middle_name = self.middle_name.strip()
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p).strip()

    @property
    def current_enrolment(self):
        """Return currently active enrolment, or most recent placement."""
        enrolments = list(self.enrolments.all())
        active = next((e for e in enrolments if e.status == StudentEnrolment.EnrolmentStatus.ACTIVE), None)
        return active or (enrolments[0] if enrolments else None)

    def __str__(self):
        return f"{self.full_name} ({self.admission_number})"


class StudentEnrolment(models.Model):
    """
    Represents a student's placement/enrolment in an Academic Class and Section
    for a specific Academic Year. Preserves academic history year-over-year.
    """
    class EnrolmentStatus(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        PROMOTED = 'PROMOTED', 'Promoted'
        DETAINED = 'DETAINED', 'Detained'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn'
        COMPLETED = 'COMPLETED', 'Completed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="enrolments",
        help_text="Enrolled student."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name="student_enrolments",
        help_text="Academic year session of enrolment."
    )
    academic_class = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name="student_enrolments",
        help_text="Offered academic class."
    )
    section = models.ForeignKey(
        'academics.Section',
        on_delete=models.PROTECT,
        related_name="student_enrolments",
        help_text="Assigned section cohort."
    )
    roll_number = models.CharField(
        max_length=32,
        blank=True,
        default="",
        help_text="Class roll number / seat position."
    )
    enrolment_date = models.DateField(default=timezone.now, help_text="Date enrolment became effective.")
    status = models.CharField(
        max_length=16,
        choices=EnrolmentStatus.choices,
        default=EnrolmentStatus.ACTIVE,
        help_text="Current state of this academic year enrolment."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'students'
        verbose_name = "Student Enrolment"
        verbose_name_plural = "Student Enrolments"
        ordering = ['-academic_year__start_date', 'academic_class', 'section', 'roll_number']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'academic_year'],
                name='unique_student_enrolment_per_academic_year'
            )
        ]

    def clean(self):
        super().clean()
        # 1. Validate AcademicClass belongs to selected AcademicYear
        if hasattr(self, 'academic_class') and hasattr(self, 'academic_year'):
            if self.academic_class.academic_year_id != self.academic_year_id:
                raise ValidationError({
                    "academic_class": "The selected class does not belong to the selected academic year."
                })

        # 2. Validate Section belongs to selected AcademicClass
        if hasattr(self, 'section') and hasattr(self, 'academic_class'):
            if self.section.academic_class_id != self.academic_class_id:
                raise ValidationError({
                    "section": "The selected section does not belong to the selected academic class."
                })

        # 3. Prevent duplicate active enrolment in the same year
        if hasattr(self, 'student') and hasattr(self, 'academic_year'):
            existing = StudentEnrolment.objects.filter(
                student=self.student,
                academic_year=self.academic_year
            )
            if self.pk:
                existing = existing.exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError({
                    "academic_year": f"Student '{self.student.full_name}' already has an enrolment record for academic year '{self.academic_year.name}'."
                })

        # 4. Optional roll number uniqueness within section
        if self.roll_number and hasattr(self, 'section'):
            clean_roll = self.roll_number.strip()
            if clean_roll:
                roll_conflict = StudentEnrolment.objects.filter(
                    section=self.section,
                    roll_number__iexact=clean_roll
                )
                if self.pk:
                    roll_conflict = roll_conflict.exclude(pk=self.pk)
                if roll_conflict.exists():
                    raise ValidationError({
                        "roll_number": f"Roll number '{clean_roll}' is already assigned in Section {self.section.name}."
                    })

    def save(self, *args, **kwargs):
        if self.roll_number:
            self.roll_number = self.roll_number.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.full_name} - {self.academic_class.class_grade.name} [{self.section.name}] ({self.academic_year.name})"


class StudentDocument(models.Model):
    """
    Confidential student document storage (e.g. Birth Certificate, Transfer Certificate).
    Files are stored in secure subfolders with randomized filenames.
    """
    class DocumentTypeChoices(models.TextChoices):
        BIRTH_CERTIFICATE = 'BIRTH_CERTIFICATE', 'Birth Certificate'
        TRANSFER_CERTIFICATE = 'TRANSFER_CERTIFICATE', 'Transfer Certificate'
        BONAFIDE_CERTIFICATE = 'BONAFIDE_CERTIFICATE', 'Bonafide Certificate'
        CONDUCT_CERTIFICATE = 'CONDUCT_CERTIFICATE', 'Conduct Certificate'
        PREVIOUS_MARKSHEET = 'PREVIOUS_MARKSHEET', 'Previous Marksheet / Report Card'
        ADDRESS_PROOF = 'ADDRESS_PROOF', 'Address Proof'
        ID_PROOF = 'ID_PROOF', 'Government ID Proof'
        MEDICAL_RECORD = 'MEDICAL_RECORD', 'Medical Record'
        OTHER = 'OTHER', 'Other Document'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="documents",
        help_text="Student this document belongs to."
    )
    document_type = models.CharField(
        max_length=64,
        choices=DocumentTypeChoices.choices,
        default=DocumentTypeChoices.OTHER,
        help_text="Classification of the document."
    )
    title = models.CharField(max_length=150, help_text="Human-readable title for the document.")
    file = models.FileField(
        upload_to=student_document_upload_path,
        help_text="Stored document binary file."
    )
    original_filename = models.CharField(max_length=255, help_text="Original upload filename.")
    file_size = models.PositiveIntegerField(default=0, help_text="File size in bytes.")
    mime_type = models.CharField(max_length=100, blank=True, default="", help_text="MIME content type.")
    description = models.TextField(blank=True, default="", help_text="Optional notes or description.")
    is_generated = models.BooleanField(
        default=False,
        help_text="Flag indicating whether this document was generated from a certificate template."
    )
    certificate_type = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Certificate type if generated."
    )
    template_version = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Template version used during certificate generation."
    )
    generation_metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Metadata, placeholder inputs, and generation audit logs."
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Staff or admin user who performed the upload or generation."
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'students'
        verbose_name = "Student Document"
        verbose_name_plural = "Student Documents"
        ordering = ['-uploaded_at']

    def __str__(self):
        gen_badge = " [Generated]" if self.is_generated else ""
        return f"{self.title}{gen_badge} - {self.student.full_name} ({self.get_document_type_display()})"


class AcademicYearAdmissionSequence(models.Model):
    """
    Dedicated concurrency-safe sequence generator for student admission numbers.
    Each academic year maintains its independent counter starting at 0001.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.OneToOneField(
        'academics.AcademicYear',
        on_delete=models.CASCADE,
        related_name="admission_sequence",
        help_text="Academic year session this sequence applies to."
    )
    last_sequence = models.PositiveIntegerField(
        default=0,
        help_text="Highest sequence allocated for this academic year."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'students'
        verbose_name = "Academic Year Admission Sequence"
        verbose_name_plural = "Academic Year Admission Sequences"

    def __str__(self):
        return f"Seq: {self.last_sequence} for {self.academic_year.name}"

