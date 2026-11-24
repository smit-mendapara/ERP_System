import os
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def admission_document_upload_path(instance, filename):
    """Generate safe, unique storage path for admission applicant documents."""
    ext = os.path.splitext(filename)[1].lower() if '.' in filename else '.bin'
    app_id = str(instance.application_id) if instance.application_id else 'unlinked'
    return f"admissions/documents/{app_id}/{uuid.uuid4().hex[:12]}{ext}"


class AdmissionEnquiry(models.Model):
    """
    Prospective student enquiry record.
    Tracks parent contacts, interested academic year & grade, and follow-ups.
    """
    class SourceChoices(models.TextChoices):
        WALK_IN = 'WALK_IN', 'Walk-in'
        PHONE = 'PHONE', 'Phone Call'
        WEBSITE = 'WEBSITE', 'Website Form'
        REFERRAL = 'REFERRAL', 'Referral'
        OTHER = 'OTHER', 'Other'

    class StatusChoices(models.TextChoices):
        NEW = 'NEW', 'New'
        CONTACTED = 'CONTACTED', 'Contacted'
        FOLLOW_UP_REQUIRED = 'FOLLOW_UP_REQUIRED', 'Follow-up Required'
        APPLICATION_SUBMITTED = 'APPLICATION_SUBMITTED', 'Application Submitted'
        CLOSED = 'CLOSED', 'Closed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enquiry_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Unique sequential enquiry identifier (e.g. ENQ20260001)."
    )
    student_name = models.CharField(max_length=255, help_text="Prospective student full name.")
    parent_name = models.CharField(max_length=255, help_text="Contact parent / guardian name.")
    contact_number = models.CharField(max_length=32, help_text="Primary telephone / mobile number.")
    email = models.EmailField(blank=True, default="", help_text="Contact email address.")
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='admission_enquiries',
        help_text="Target academic year session."
    )
    requested_class = models.ForeignKey(
        'academics.ClassGrade',
        on_delete=models.PROTECT,
        related_name='admission_enquiries',
        help_text="Target grade / class for admission."
    )
    enquiry_source = models.CharField(
        max_length=32,
        choices=SourceChoices.choices,
        default=SourceChoices.WALK_IN,
        help_text="Source channel through which enquiry was received."
    )
    enquiry_date = models.DateField(default=timezone.localdate, help_text="Date enquiry was recorded.")
    remarks = models.TextField(blank=True, default="", help_text="Administrative notes and discussion summary.")
    follow_up_date = models.DateField(null=True, blank=True, help_text="Optional scheduled follow-up date.")
    status = models.CharField(
        max_length=32,
        choices=StatusChoices.choices,
        default=StatusChoices.NEW,
        help_text="Current status of the enquiry."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_admission_enquiries'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_admission_enquiries'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Admission Enquiry"
        verbose_name_plural = "Admission Enquiries"
        ordering = ['-enquiry_date', '-created_at']

    def __str__(self):
        return f"{self.enquiry_number} - {self.student_name} ({self.requested_class.name})"


class AdmissionApplication(models.Model):
    """
    Formal admission application submitted directly or converted from an enquiry.
    Tracks applicant info, parents, verification, assessments, and decision lifecycle.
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

    class CategoryChoices(models.TextChoices):
        GENERAL = 'GENERAL', 'General'
        RTE = 'RTE', 'Right to Education (RTE)'
        MANAGEMENT = 'MANAGEMENT', 'Management Quota'
        SIBLING = 'SIBLING', 'Sibling Preference'
        STAFF_CHILD = 'STAFF_CHILD', 'Staff Ward'
        OTHER = 'OTHER', 'Other'

    class StatusChoices(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        DOCUMENTS_PENDING = 'DOCUMENTS_PENDING', 'Documents Pending'
        VERIFIED = 'VERIFIED', 'Verified'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        REJECTED = 'REJECTED', 'Rejected'
        WAITLISTED = 'WAITLISTED', 'Waitlisted'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn'
        ADMITTED = 'ADMITTED', 'Admitted'

    class GuardianRelationChoices(models.TextChoices):
        FATHER = 'FATHER', 'Father'
        MOTHER = 'MOTHER', 'Mother'
        LEGAL_GUARDIAN = 'LEGAL_GUARDIAN', 'Legal Guardian'
        OTHER = 'OTHER', 'Other'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Unique sequential application identifier (e.g. APP20260001)."
    )
    enquiry = models.ForeignKey(
        AdmissionEnquiry,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='applications',
        help_text="Originating enquiry if converted."
    )

    # Applicant details
    first_name = models.CharField(max_length=128, help_text="Applicant given name.")
    middle_name = models.CharField(max_length=128, blank=True, default="", help_text="Applicant middle name.")
    last_name = models.CharField(max_length=128, help_text="Applicant family name.")
    date_of_birth = models.DateField(help_text="Applicant date of birth.")
    gender = models.CharField(
        max_length=16,
        choices=GenderChoices.choices,
        default=GenderChoices.NOT_SPECIFIED,
        help_text="Gender."
    )
    blood_group = models.CharField(
        max_length=8,
        choices=BloodGroupChoices.choices,
        default=BloodGroupChoices.UNKNOWN,
        blank=True,
        help_text="Blood group."
    )
    email = models.EmailField(blank=True, default="", help_text="Applicant email.")
    mobile_number = models.CharField(max_length=32, blank=True, default="", help_text="Applicant contact phone.")

    # Address
    address_line1 = models.CharField(max_length=255, blank=True, default="", help_text="Residential street address.")
    address_line2 = models.CharField(max_length=255, blank=True, default="", help_text="Apartment, suite, unit.")
    city = models.CharField(max_length=128, blank=True, default="", help_text="City / Town.")
    state = models.CharField(max_length=128, blank=True, default="", help_text="State / Province.")
    postal_code = models.CharField(max_length=32, blank=True, default="", help_text="Postal / ZIP code.")

    # Previous Schooling
    previous_school = models.CharField(max_length=255, blank=True, default="", help_text="Last school attended.")
    previous_class = models.CharField(max_length=128, blank=True, default="", help_text="Highest grade/class completed.")

    # Primary Parent / Guardian
    primary_guardian_name = models.CharField(max_length=255, help_text="Primary guardian full legal name.")
    primary_guardian_relation = models.CharField(
        max_length=32,
        choices=GuardianRelationChoices.choices,
        default=GuardianRelationChoices.FATHER,
        help_text="Relationship to applicant."
    )
    primary_guardian_phone = models.CharField(max_length=32, help_text="Primary guardian mobile number.")
    primary_guardian_email = models.EmailField(blank=True, default="", help_text="Primary guardian email address.")
    primary_guardian_occupation = models.CharField(max_length=128, blank=True, default="", help_text="Occupation.")

    # Secondary Parent / Guardian (optional)
    secondary_guardian_name = models.CharField(max_length=255, blank=True, default="", help_text="Secondary guardian name.")
    secondary_guardian_relation = models.CharField(max_length=32, blank=True, default="", help_text="Relationship to applicant.")
    secondary_guardian_phone = models.CharField(max_length=32, blank=True, default="", help_text="Secondary guardian phone.")
    secondary_guardian_email = models.EmailField(blank=True, default="", help_text="Secondary guardian email.")
    secondary_guardian_occupation = models.CharField(max_length=128, blank=True, default="", help_text="Occupation.")

    # Target Placement
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='admission_applications',
        help_text="Target academic year for admission."
    )
    requested_class = models.ForeignKey(
        'academics.ClassGrade',
        on_delete=models.PROTECT,
        related_name='admission_applications',
        help_text="Target class grade."
    )
    application_date = models.DateField(default=timezone.localdate, help_text="Submission date.")
    admission_category = models.CharField(
        max_length=64,
        choices=CategoryChoices.choices,
        default=CategoryChoices.GENERAL,
        help_text="Admission quota / category."
    )

    # Status & Decisions
    status = models.CharField(
        max_length=32,
        choices=StatusChoices.choices,
        default=StatusChoices.DRAFT,
        help_text="Lifecycle workflow status."
    )
    rejection_reason = models.TextField(blank=True, default="", help_text="Reason recorded upon rejection.")
    internal_remarks = models.TextField(blank=True, default="", help_text="Confidential notes by admission staff.")

    # Capacity override
    capacity_overridden = models.BooleanField(default=False, help_text="Flag indicating admission exceeded class capacity.")
    capacity_override_reason = models.TextField(blank=True, default="", help_text="Admin rationale for capacity override.")

    # Converted Student & Enrolment link
    student = models.OneToOneField(
        'students.Student',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='admission_application',
        help_text="Converted student profile upon admission confirmation."
    )
    confirmed_enrolment = models.ForeignKey(
        'students.StudentEnrolment',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='admission_applications',
        help_text="Created initial enrolment."
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_admission_applications'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_admission_applications'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Admission Application"
        verbose_name_plural = "Admission Applications"
        ordering = ['-application_date', '-created_at']

    @property
    def applicant_full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p)

    def __str__(self):
        return f"{self.application_number} - {self.applicant_full_name} ({self.requested_class.name})"


class AdmissionDocument(models.Model):
    """
    Supporting documentation uploaded for an admission application.
    Enforces per-document verification states and remarks.
    """
    class DocumentType(models.TextChoices):
        BIRTH_CERTIFICATE = 'BIRTH_CERTIFICATE', 'Birth Certificate'
        PREVIOUS_MARKSHEET = 'PREVIOUS_MARKSHEET', 'Previous Marksheet / Report Card'
        TRANSFER_CERTIFICATE = 'TRANSFER_CERTIFICATE', 'Transfer Certificate (TC)'
        ADDRESS_PROOF = 'ADDRESS_PROOF', 'Address Proof'
        PHOTO = 'PHOTO', 'Applicant Photograph'
        AADHAAR = 'AADHAAR', 'Aadhaar / National ID'
        OTHER = 'OTHER', 'Other Supporting Document'

    class VerificationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Verification'
        VERIFIED = 'VERIFIED', 'Verified'
        REJECTED = 'REJECTED', 'Rejected'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        AdmissionApplication,
        on_delete=models.CASCADE,
        related_name='documents',
        help_text="Parent admission application."
    )
    document_type = models.CharField(
        max_length=64,
        choices=DocumentType.choices,
        default=DocumentType.BIRTH_CERTIFICATE,
        help_text="Standard document category."
    )
    title = models.CharField(max_length=255, help_text="Human-readable title or description.")
    file = models.FileField(
        upload_to=admission_document_upload_path,
        help_text="Uploaded document binary (PDF, PNG, JPG)."
    )
    file_size = models.PositiveIntegerField(default=0, help_text="File size in bytes.")
    mime_type = models.CharField(max_length=128, blank=True, default="", help_text="MIME content type.")
    verification_status = models.CharField(
        max_length=16,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        help_text="Document verification status."
    )
    verification_remarks = models.TextField(blank=True, default="", help_text="Reason for rejection or verification notes.")
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='verified_admission_documents'
    )
    verified_at = models.DateTimeField(null=True, blank=True, help_text="Verification timestamp.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Admission Document"
        verbose_name_plural = "Admission Documents"
        ordering = ['created_at']

    def __str__(self):
        return f"{self.title} [{self.get_verification_status_display()}] - {self.application.application_number}"


class AdmissionAssessment(models.Model):
    """
    Optional entrance evaluation, interview, or interaction session.
    """
    class AssessmentType(models.TextChoices):
        ENTRANCE_TEST = 'ENTRANCE_TEST', 'Entrance Examination'
        INTERVIEW = 'INTERVIEW', 'Student / Parent Interview'
        INTERACTION = 'INTERACTION', 'Informal Interaction'
        OTHER = 'OTHER', 'Other Assessment'

    class OutcomeChoices(models.TextChoices):
        PENDING = 'PENDING', 'Pending Evaluation'
        PASSED = 'PASSED', 'Passed'
        FAILED = 'FAILED', 'Failed'
        RECOMMENDED = 'RECOMMENDED', 'Recommended for Admission'
        NOT_RECOMMENDED = 'NOT_RECOMMENDED', 'Not Recommended'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        AdmissionApplication,
        on_delete=models.CASCADE,
        related_name='assessments',
        help_text="Parent admission application."
    )
    assessment_type = models.CharField(
        max_length=32,
        choices=AssessmentType.choices,
        default=AssessmentType.ENTRANCE_TEST,
        help_text="Assessment format."
    )
    title = models.CharField(max_length=255, help_text="Assessment title (e.g. 'Class 6 Math & English Entrance').")
    scheduled_date = models.DateField(help_text="Date scheduled.")
    scheduled_time = models.TimeField(null=True, blank=True, help_text="Time scheduled.")
    max_marks = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Total maximum score.")
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Applicant score.")
    qualitative_result = models.CharField(max_length=128, blank=True, default="", help_text="Grade or qualitative summary (e.g. 'Excellent').")
    outcome = models.CharField(
        max_length=32,
        choices=OutcomeChoices.choices,
        default=OutcomeChoices.PENDING,
        help_text="Assessment recommendation outcome."
    )
    remarks = models.TextField(blank=True, default="", help_text="Detailed examiner feedback.")
    conducted_by = models.CharField(max_length=255, blank=True, default="", help_text="Staff member or interviewer name.")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='recorded_admission_assessments'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Admission Assessment"
        verbose_name_plural = "Admission Assessments"
        ordering = ['scheduled_date', 'scheduled_time']

    def __str__(self):
        return f"{self.title} ({self.get_assessment_type_display()}) - {self.application.application_number}"


class ClassCapacity(models.Model):
    """
    Configurable intake capacity for an academic class in a specific academic year.
    Used for warning school admins when target capacity is reached or exceeded.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='class_capacities',
        help_text="Academic year."
    )
    class_grade = models.ForeignKey(
        'academics.ClassGrade',
        on_delete=models.PROTECT,
        related_name='class_capacities',
        help_text="Class grade level."
    )
    max_capacity = models.PositiveIntegerField(
        default=40,
        help_text="Maximum sanctioned enrolment capacity for this class in this academic year."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Class Capacity"
        verbose_name_plural = "Class Capacities"
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year', 'class_grade'],
                name='unique_class_capacity_per_year_and_grade'
            )
        ]

    def __str__(self):
        return f"{self.class_grade.name} ({self.academic_year.name}): Max {self.max_capacity}"


class AdmissionSequence(models.Model):
    """
    Concurrency-safe sequence counter for generating unique enquiry and application numbers.
    Format: ENQ{YEAR}{0001} or APP{YEAR}{0001}.
    """
    class SequenceType(models.TextChoices):
        ENQUIRY = 'ENQUIRY', 'Enquiry Sequence'
        APPLICATION = 'APPLICATION', 'Application Sequence'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    year = models.PositiveIntegerField(help_text="Calendar year.")
    sequence_type = models.CharField(
        max_length=32,
        choices=SequenceType.choices,
        help_text="Type of sequence counter."
    )
    last_sequence = models.PositiveIntegerField(default=0, help_text="Highest sequence allocated for this year.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Admission Sequence"
        verbose_name_plural = "Admission Sequences"
        constraints = [
            models.UniqueConstraint(
                fields=['year', 'sequence_type'],
                name='unique_admission_sequence_per_year_and_type'
            )
        ]

    def __str__(self):
        return f"{self.sequence_type} - {self.year}: Last {self.last_sequence}"


class StudentInvitation(models.Model):
    """
    Single-use, cryptographically secure invitation token for admitted student portal onboarding.
    Stores only the SHA-256 hash of the token. Expires in 24 hours.
    """
    class InvitationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        EXPIRED = 'EXPIRED', 'Expired'
        REVOKED = 'REVOKED', 'Revoked'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='admission_invitations',
        help_text="Student for whom this invitation was issued."
    )
    application = models.ForeignKey(
        AdmissionApplication,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='student_invitations',
        help_text="Originating admission application."
    )
    token_hash = models.CharField(
        max_length=128,
        unique=True,
        db_index=True,
        help_text="SHA-256 hash of the secure invitation token."
    )
    status = models.CharField(
        max_length=16,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        help_text="Current invitation status."
    )
    expires_at = models.DateTimeField(help_text="Expiry time (24 hours from generation).")
    accepted_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp of acceptance.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='issued_student_invitations'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'admissions'
        verbose_name = "Student Invitation"
        verbose_name_plural = "Student Invitations"
        ordering = ['-created_at']

    @property
    def effective_status(self):
        """Dynamic resolution of status accounting for wall-clock expiry."""
        if self.status == self.InvitationStatus.PENDING and timezone.now() > self.expires_at:
            return self.InvitationStatus.EXPIRED
        return self.status

    def is_valid(self):
        return self.status == self.InvitationStatus.PENDING and timezone.now() <= self.expires_at

    def __str__(self):
        return f"Student Invitation for {self.student.full_name} [{self.effective_status}]"
