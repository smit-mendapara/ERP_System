import datetime
import hashlib
import os
import secrets
import uuid
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes
from parents.models import Family, Guardian, StudentGuardian
from students.models import Student, StudentEnrolment
from students.services import create_student_with_enrolment
from .models import (
    AdmissionEnquiry,
    AdmissionApplication,
    AdmissionDocument,
    AdmissionAssessment,
    ClassCapacity,
    AdmissionSequence,
    StudentInvitation,
)

ALLOWED_DOCUMENT_EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png', '.webp', '.doc', '.docx'}
MAX_DOCUMENT_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


# ==============================================================================
# 1. Sequential Number Generators
# ==============================================================================

@transaction.atomic
def generate_next_enquiry_number(year=None) -> str:
    """
    Generate unique, concurrency-safe enquiry number: ENQ{YEAR}{0001}.
    """
    if not year:
        year = timezone.now().year

    seq_record, _ = AdmissionSequence.objects.select_for_update().get_or_create(
        year=year,
        sequence_type=AdmissionSequence.SequenceType.ENQUIRY,
        defaults={'last_sequence': 0}
    )

    prefix = f"ENQ{year}"
    seq = seq_record.last_sequence

    while True:
        seq += 1
        candidate = f"{prefix}{str(seq).zfill(4)}"
        if not AdmissionEnquiry.objects.filter(enquiry_number__iexact=candidate).exists():
            break

    seq_record.last_sequence = seq
    seq_record.save(update_fields=['last_sequence', 'updated_at'])
    return candidate


@transaction.atomic
def generate_next_application_number(year=None) -> str:
    """
    Generate unique, concurrency-safe application number: APP{YEAR}{0001}.
    """
    if not year:
        year = timezone.now().year

    seq_record, _ = AdmissionSequence.objects.select_for_update().get_or_create(
        year=year,
        sequence_type=AdmissionSequence.SequenceType.APPLICATION,
        defaults={'last_sequence': 0}
    )

    prefix = f"APP{year}"
    seq = seq_record.last_sequence

    while True:
        seq += 1
        candidate = f"{prefix}{str(seq).zfill(4)}"
        if not AdmissionApplication.objects.filter(application_number__iexact=candidate).exists():
            break

    seq_record.last_sequence = seq
    seq_record.save(update_fields=['last_sequence', 'updated_at'])
    return candidate


# ==============================================================================
# 2. Admission Enquiry Services
# ==============================================================================

@transaction.atomic
def create_admission_enquiry(
    *,
    student_name,
    parent_name,
    contact_number,
    academic_year=None,
    requested_class=None,
    academic_year_id=None,
    requested_class_id=None,
    email="",
    enquiry_source=AdmissionEnquiry.SourceChoices.WALK_IN,
    enquiry_date=None,
    remarks="",
    follow_up_date=None,
    user=None,
) -> AdmissionEnquiry:
    """
    Create a new prospective student enquiry.
    """
    if not student_name or not student_name.strip():
        raise ValidationError({"student_name": "Student name is required."})
    if not parent_name or not parent_name.strip():
        raise ValidationError({"parent_name": "Parent / guardian name is required."})
    if not contact_number or not contact_number.strip():
        raise ValidationError({"contact_number": "Contact telephone number is required."})

    # Resolve academic_year if passed as ID or model instance
    target_year = academic_year or academic_year_id
    if isinstance(target_year, (str, uuid.UUID)):
        from academics.models import AcademicYear
        target_year = AcademicYear.objects.get(id=target_year)
    elif target_year is None:
        raise ValidationError({"academic_year": "Academic year is required."})

    # Resolve requested_class if passed as ID or model instance
    target_class = requested_class or requested_class_id
    if isinstance(target_class, (str, uuid.UUID)):
        from academics.models import ClassGrade
        target_class = ClassGrade.objects.get(id=target_class)
    elif target_class is None:
        raise ValidationError({"requested_class": "Requested class is required."})

    if not enquiry_date:
        enquiry_date = timezone.localdate()

    year_val = target_year.start_date.year if target_year else timezone.now().year
    enquiry_number = generate_next_enquiry_number(year=year_val)

    enquiry = AdmissionEnquiry.objects.create(
        enquiry_number=enquiry_number,
        student_name=student_name.strip(),
        parent_name=parent_name.strip(),
        contact_number=contact_number.strip(),
        email=(email or "").strip().lower(),
        academic_year=target_year,
        requested_class=target_class,
        enquiry_source=enquiry_source,
        enquiry_date=enquiry_date,
        remarks=(remarks or "").strip(),
        follow_up_date=follow_up_date,
        status=AdmissionEnquiry.StatusChoices.NEW,
        created_by=user,
        updated_by=user,
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionEnquiry',
        entity_id=str(enquiry.id),
        entity_display=f"{enquiry.enquiry_number} - {enquiry.student_name}",
        description=f"Created admission enquiry {enquiry.enquiry_number} for prospective student '{enquiry.student_name}'."
    )

    return enquiry


@transaction.atomic
def update_admission_enquiry(
    enquiry_id,
    *,
    user=None,
    **kwargs
) -> AdmissionEnquiry:
    """
    Update an admission enquiry's details, status, or follow-up notes.
    """
    enquiry = AdmissionEnquiry.objects.select_for_update().get(id=enquiry_id)

    if 'academic_year_id' in kwargs and 'academic_year' not in kwargs:
        kwargs['academic_year'] = kwargs.pop('academic_year_id')
    if 'requested_class_id' in kwargs and 'requested_class' not in kwargs:
        kwargs['requested_class'] = kwargs.pop('requested_class_id')

    if isinstance(kwargs.get('academic_year'), (str, uuid.UUID)):
        from academics.models import AcademicYear
        kwargs['academic_year'] = AcademicYear.objects.get(id=kwargs['academic_year'])

    if isinstance(kwargs.get('requested_class'), (str, uuid.UUID)):
        from academics.models import ClassGrade
        kwargs['requested_class'] = ClassGrade.objects.get(id=kwargs['requested_class'])

    allowed_fields = [
        'student_name', 'parent_name', 'contact_number', 'email',
        'academic_year', 'requested_class', 'enquiry_source',
        'enquiry_date', 'remarks', 'follow_up_date', 'status'
    ]

    changes = {}
    for field in allowed_fields:
        if field in kwargs:
            val = kwargs[field]
            old_val = getattr(enquiry, field)
            if old_val != val:
                changes[field] = {'old': str(old_val), 'new': str(val)}
                setattr(enquiry, field, val)

    enquiry.updated_by = user
    enquiry.full_clean()
    enquiry.save()

    if changes:
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionEnquiry',
            entity_id=str(enquiry.id),
            entity_display=f"{enquiry.enquiry_number} - {enquiry.student_name}",
            description=f"Updated admission enquiry {enquiry.enquiry_number}.",
            changes=changes
        )

    return enquiry


@transaction.atomic
def convert_enquiry_to_application(enquiry_id, *, user=None) -> AdmissionApplication:
    """
    Convert an enquiry into an initial Draft admission application without re-entering details.
    """
    enquiry = AdmissionEnquiry.objects.select_for_update().get(id=enquiry_id)

    # Split student name into given and family names
    name_parts = enquiry.student_name.strip().split()
    first_name = name_parts[0] if name_parts else "Student"
    last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else "Unknown"

    year_val = enquiry.academic_year.start_date.year if enquiry.academic_year else timezone.now().year
    app_number = generate_next_application_number(year=year_val)

    # Default arbitrary DOB (approx 6-10 years ago based on grade or fallback)
    approx_dob = datetime.date(timezone.localdate().year - 6, 1, 1)

    application = AdmissionApplication.objects.create(
        application_number=app_number,
        enquiry=enquiry,
        first_name=first_name,
        last_name=last_name,
        date_of_birth=approx_dob,
        email=enquiry.email,
        mobile_number=enquiry.contact_number,
        primary_guardian_name=enquiry.parent_name,
        primary_guardian_phone=enquiry.contact_number,
        primary_guardian_email=enquiry.email,
        academic_year=enquiry.academic_year,
        requested_class=enquiry.requested_class,
        status=AdmissionApplication.StatusChoices.DRAFT,
        internal_remarks=f"Converted from Enquiry {enquiry.enquiry_number}. {enquiry.remarks}".strip(),
        created_by=user,
        updated_by=user,
    )

    # Update enquiry status to APPLICATION_SUBMITTED
    enquiry.status = AdmissionEnquiry.StatusChoices.APPLICATION_SUBMITTED
    enquiry.updated_by = user
    enquiry.save(update_fields=['status', 'updated_by', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionApplication',
        entity_id=str(application.id),
        entity_display=f"{application.application_number} - {application.applicant_full_name}",
        description=f"Converted enquiry {enquiry.enquiry_number} to application {application.application_number}.",
        metadata={'enquiry_id': str(enquiry.id), 'application_number': application.application_number}
    )

    return application


# ==============================================================================
# 3. Admission Application Lifecycle Services
# ==============================================================================

@transaction.atomic
def create_admission_application(
    *,
    first_name,
    last_name,
    date_of_birth,
    academic_year=None,
    requested_class=None,
    academic_year_id=None,
    requested_class_id=None,
    primary_guardian_name,
    primary_guardian_phone,
    middle_name="",
    gender=AdmissionApplication.GenderChoices.NOT_SPECIFIED,
    blood_group=AdmissionApplication.BloodGroupChoices.UNKNOWN,
    email="",
    mobile_number="",
    address_line1="",
    address_line2="",
    city="",
    state="",
    postal_code="",
    previous_school="",
    previous_class="",
    primary_guardian_relation=AdmissionApplication.GuardianRelationChoices.FATHER,
    primary_guardian_email="",
    primary_guardian_occupation="",
    secondary_guardian_name="",
    secondary_guardian_relation="",
    secondary_guardian_phone="",
    secondary_guardian_email="",
    secondary_guardian_occupation="",
    admission_category=AdmissionApplication.CategoryChoices.GENERAL,
    application_date=None,
    enquiry=None,
    enquiry_id=None,
    internal_remarks="",
    user=None,
) -> AdmissionApplication:
    """
    Create a new direct or enquiry-linked AdmissionApplication.
    Validates duplicates for identical applicant name, DOB, and target academic year.
    """
    if not first_name or not first_name.strip():
        raise ValidationError({"first_name": "First name is required."})
    if not last_name or not last_name.strip():
        raise ValidationError({"last_name": "Last name is required."})
    if not date_of_birth:
        raise ValidationError({"date_of_birth": "Date of birth is required."})
    if not primary_guardian_name or not primary_guardian_name.strip():
        raise ValidationError({"primary_guardian_name": "Primary guardian name is required."})
    if not primary_guardian_phone or not primary_guardian_phone.strip():
        raise ValidationError({"primary_guardian_phone": "Primary guardian contact number is required."})

    # Resolve academic_year if passed as ID or model instance
    target_year = academic_year or academic_year_id
    if isinstance(target_year, (str, uuid.UUID)):
        from academics.models import AcademicYear
        target_year = AcademicYear.objects.get(id=target_year)
    elif target_year is None:
        raise ValidationError({"academic_year": "Academic year is required."})

    # Resolve requested_class if passed as ID or model instance
    target_class = requested_class or requested_class_id
    if isinstance(target_class, (str, uuid.UUID)):
        from academics.models import ClassGrade
        target_class = ClassGrade.objects.get(id=target_class)
    elif target_class is None:
        raise ValidationError({"requested_class": "Requested class is required."})

    # Resolve enquiry if passed as ID or model instance
    target_enquiry = enquiry or enquiry_id
    if isinstance(target_enquiry, (str, uuid.UUID)):
        target_enquiry = AdmissionEnquiry.objects.get(id=target_enquiry)

    # Check for active duplicate application in identical academic year
    active_dup = AdmissionApplication.objects.filter(
        first_name__iexact=first_name.strip(),
        last_name__iexact=last_name.strip(),
        date_of_birth=date_of_birth,
        academic_year=target_year,
    ).exclude(status__in=[AdmissionApplication.StatusChoices.REJECTED, AdmissionApplication.StatusChoices.WITHDRAWN]).first()

    if active_dup:
        raise ValidationError({
            "duplicate": f"An active application ({active_dup.application_number}) already exists for this applicant in {target_year.name}."
        })

    year_val = target_year.start_date.year if target_year else timezone.now().year
    app_number = generate_next_application_number(year=year_val)

    if not application_date:
        application_date = timezone.localdate()

    app = AdmissionApplication.objects.create(
        application_number=app_number,
        enquiry=target_enquiry,
        first_name=first_name.strip(),
        middle_name=(middle_name or "").strip(),
        last_name=last_name.strip(),
        date_of_birth=date_of_birth,
        gender=gender,
        blood_group=blood_group or AdmissionApplication.BloodGroupChoices.UNKNOWN,
        email=(email or "").strip().lower(),
        mobile_number=(mobile_number or "").strip(),
        address_line1=(address_line1 or "").strip(),
        address_line2=(address_line2 or "").strip(),
        city=(city or "").strip(),
        state=(state or "").strip(),
        postal_code=(postal_code or "").strip(),
        previous_school=(previous_school or "").strip(),
        previous_class=(previous_class or "").strip(),
        primary_guardian_name=primary_guardian_name.strip(),
        primary_guardian_relation=primary_guardian_relation,
        primary_guardian_phone=primary_guardian_phone.strip(),
        primary_guardian_email=(primary_guardian_email or "").strip().lower(),
        primary_guardian_occupation=(primary_guardian_occupation or "").strip(),
        secondary_guardian_name=(secondary_guardian_name or "").strip(),
        secondary_guardian_relation=(secondary_guardian_relation or "").strip(),
        secondary_guardian_phone=(secondary_guardian_phone or "").strip(),
        secondary_guardian_email=(secondary_guardian_email or "").strip().lower(),
        secondary_guardian_occupation=(secondary_guardian_occupation or "").strip(),
        academic_year=target_year,
        requested_class=target_class,
        application_date=application_date,
        admission_category=admission_category,
        status=AdmissionApplication.StatusChoices.DRAFT,
        internal_remarks=(internal_remarks or "").strip(),
        created_by=user,
        updated_by=user,
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionApplication',
        entity_id=str(app.id),
        entity_display=f"{app.application_number} - {app.applicant_full_name}",
        description=f"Created admission application {app.application_number} for applicant '{app.applicant_full_name}'."
    )

    return app


@transaction.atomic
def update_admission_application(application_id, *, user=None, **kwargs) -> AdmissionApplication:
    """
    Update admission application demographic or academic preferences.
    """
    app = AdmissionApplication.objects.select_for_update().get(id=application_id)

    if app.status == AdmissionApplication.StatusChoices.ADMITTED:
        raise ValidationError("Cannot modify an application that has already been admitted and converted.")

    if 'academic_year_id' in kwargs and 'academic_year' not in kwargs:
        kwargs['academic_year'] = kwargs.pop('academic_year_id')
    if 'requested_class_id' in kwargs and 'requested_class' not in kwargs:
        kwargs['requested_class'] = kwargs.pop('requested_class_id')
    if 'enquiry_id' in kwargs and 'enquiry' not in kwargs:
        kwargs['enquiry'] = kwargs.pop('enquiry_id')

    if isinstance(kwargs.get('academic_year'), (str, uuid.UUID)):
        from academics.models import AcademicYear
        kwargs['academic_year'] = AcademicYear.objects.get(id=kwargs['academic_year'])

    if isinstance(kwargs.get('requested_class'), (str, uuid.UUID)):
        from academics.models import ClassGrade
        kwargs['requested_class'] = ClassGrade.objects.get(id=kwargs['requested_class'])

    if isinstance(kwargs.get('enquiry'), (str, uuid.UUID)):
        kwargs['enquiry'] = AdmissionEnquiry.objects.get(id=kwargs['enquiry'])

    changes = {}
    for field, val in kwargs.items():
        if hasattr(app, field):
            old_val = getattr(app, field)
            if old_val != val:
                changes[field] = {'old': str(old_val), 'new': str(val)}
                setattr(app, field, val)

    app.updated_by = user
    app.full_clean()
    app.save()

    if changes:
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionApplication',
            entity_id=str(app.id),
            entity_display=f"{app.application_number} - {app.applicant_full_name}",
            description=f"Updated details for application {app.application_number}.",
            changes=changes
        )

    return app


@transaction.atomic
def submit_admission_application(application_id, *, user=None) -> AdmissionApplication:
    """
    Transition application from DRAFT to SUBMITTED.
    """
    app = AdmissionApplication.objects.select_for_update().get(id=application_id)
    if app.status != AdmissionApplication.StatusChoices.DRAFT:
        raise ValidationError(f"Only DRAFT applications can be submitted. Current status: '{app.status}'.")

    app.status = AdmissionApplication.StatusChoices.SUBMITTED
    app.updated_by = user
    app.save(update_fields=['status', 'updated_by', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionApplication',
        entity_id=str(app.id),
        entity_display=f"{app.application_number} - {app.applicant_full_name}",
        description=f"Submitted application {app.application_number} for review."
    )
    return app


@transaction.atomic
def review_admission_application(application_id, *, target_status, remarks="", user=None) -> AdmissionApplication:
    """
    Review workflow transitions:
    Permitted: UNDER_REVIEW, DOCUMENTS_PENDING, VERIFIED.
    """
    valid_review_statuses = [
        AdmissionApplication.StatusChoices.UNDER_REVIEW,
        AdmissionApplication.StatusChoices.DOCUMENTS_PENDING,
        AdmissionApplication.StatusChoices.VERIFIED,
    ]
    if target_status not in valid_review_statuses:
        raise ValidationError({"status": f"Invalid review target status '{target_status}'."})

    app = AdmissionApplication.objects.select_for_update().get(id=application_id)
    if app.status in [AdmissionApplication.StatusChoices.ADMITTED, AdmissionApplication.StatusChoices.WITHDRAWN]:
        raise ValidationError(f"Cannot review an application with status '{app.status}'.")

    old_status = app.status
    app.status = target_status
    if remarks:
        app.internal_remarks = f"{app.internal_remarks}\n[{timezone.now().strftime('%Y-%m-%d %H:%M')}] {remarks}".strip()
    app.updated_by = user
    app.save(update_fields=['status', 'internal_remarks', 'updated_by', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionApplication',
        entity_id=str(app.id),
        entity_display=f"{app.application_number} - {app.applicant_full_name}",
        description=f"Application {app.application_number} review status updated: {old_status} -> {target_status}.",
        changes={'status': {'old': old_status, 'new': target_status}},
        metadata={'remarks': remarks}
    )
    return app


@transaction.atomic
def decide_admission_application(
    application_id,
    *,
    decision,
    rejection_reason="",
    remarks="",
    user=None
) -> AdmissionApplication:
    """
    Formal admission decision: ACCEPTED, REJECTED, WAITLISTED, or WITHDRAWN.
    Requires rejection_reason when REJECTED.
    """
    valid_decisions = [
        AdmissionApplication.StatusChoices.ACCEPTED,
        AdmissionApplication.StatusChoices.REJECTED,
        AdmissionApplication.StatusChoices.WAITLISTED,
        AdmissionApplication.StatusChoices.WITHDRAWN,
    ]
    if decision not in valid_decisions:
        raise ValidationError({"decision": f"Invalid admission decision '{decision}'."})

    if decision == AdmissionApplication.StatusChoices.REJECTED and not (rejection_reason or "").strip():
        raise ValidationError({"rejection_reason": "A rejection reason is mandatory when rejecting an application."})

    app = AdmissionApplication.objects.select_for_update().get(id=application_id)
    if app.status == AdmissionApplication.StatusChoices.ADMITTED:
        raise ValidationError("Cannot change decision for an already admitted and converted student.")

    old_status = app.status
    app.status = decision
    if decision == AdmissionApplication.StatusChoices.REJECTED:
        app.rejection_reason = rejection_reason.strip()

    if remarks:
        app.internal_remarks = f"{app.internal_remarks}\n[{timezone.now().strftime('%Y-%m-%d %H:%M')}] Decision {decision}: {remarks}".strip()

    app.updated_by = user
    app.save(update_fields=['status', 'rejection_reason', 'internal_remarks', 'updated_by', 'updated_at'])

    action_choice = ActionChoices.APPROVE if decision == AdmissionApplication.StatusChoices.ACCEPTED else (
        ActionChoices.REJECT if decision == AdmissionApplication.StatusChoices.REJECTED else ActionChoices.STATUS_CHANGE
    )

    log_activity(
        actor=user,
        action=action_choice,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionApplication',
        entity_id=str(app.id),
        entity_display=f"{app.application_number} - {app.applicant_full_name}",
        description=f"Admission decision for application {app.application_number}: {decision} (previous: {old_status}).",
        changes={'status': {'old': old_status, 'new': decision}},
        metadata={'rejection_reason': rejection_reason, 'remarks': remarks}
    )
    return app


# ==============================================================================
# 4. Admission Document Verification Services
# ==============================================================================

@transaction.atomic
def upload_admission_document(
    application_id,
    *,
    file,
    document_type,
    title,
    user=None
) -> AdmissionDocument:
    """
    Upload and register a supporting document for an application.
    Validates file extensions and maximum 5MB limit.
    """
    app = AdmissionApplication.objects.get(id=application_id)

    # Validate file extension
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError({
            "file": f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_DOCUMENT_EXTENSIONS))}."
        })

    # Validate file size
    if file.size > MAX_DOCUMENT_SIZE_BYTES:
        raise ValidationError({"file": "File size exceeds 5MB limit."})

    doc = AdmissionDocument.objects.create(
        application=app,
        document_type=document_type,
        title=(title or file.name).strip(),
        file=file,
        file_size=file.size,
        mime_type=getattr(file, 'content_type', '') or '',
        verification_status=AdmissionDocument.VerificationStatus.PENDING,
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionDocument',
        entity_id=str(doc.id),
        entity_display=f"{doc.title} ({app.application_number})",
        description=f"Uploaded document '{doc.title}' for application {app.application_number}."
    )

    return doc


@transaction.atomic
def verify_admission_document(
    document_id,
    *,
    verification_status,
    verification_remarks="",
    user=None
) -> AdmissionDocument:
    """
    Verify or reject an applicant's uploaded document.
    """
    if verification_status not in [AdmissionDocument.VerificationStatus.VERIFIED, AdmissionDocument.VerificationStatus.REJECTED]:
        raise ValidationError({"verification_status": "Status must be VERIFIED or REJECTED."})

    if verification_status == AdmissionDocument.VerificationStatus.REJECTED and not (verification_remarks or "").strip():
        raise ValidationError({"verification_remarks": "Remarks are mandatory when rejecting a document."})

    doc = AdmissionDocument.objects.select_for_update().select_related('application').get(id=document_id)
    doc.verification_status = verification_status
    doc.verification_remarks = (verification_remarks or "").strip()
    doc.verified_by = user
    doc.verified_at = timezone.now()
    doc.save(update_fields=['verification_status', 'verification_remarks', 'verified_by', 'verified_at', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.APPROVE if verification_status == AdmissionDocument.VerificationStatus.VERIFIED else ActionChoices.REJECT,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionDocument',
        entity_id=str(doc.id),
        entity_display=f"{doc.title} ({doc.application.application_number})",
        description=f"Document '{doc.title}' marked as {verification_status} for application {doc.application.application_number}.",
        metadata={'remarks': verification_remarks}
    )

    return doc


# ==============================================================================
# 5. Admission Assessment Services
# ==============================================================================

@transaction.atomic
def schedule_admission_assessment(
    application_id,
    *,
    assessment_type,
    title,
    scheduled_date,
    scheduled_time=None,
    max_marks=None,
    conducted_by="",
    remarks="",
    user=None
) -> AdmissionAssessment:
    """
    Schedule an entrance examination or interview for an applicant.
    """
    app = AdmissionApplication.objects.get(id=application_id)

    assessment = AdmissionAssessment.objects.create(
        application=app,
        assessment_type=assessment_type,
        title=title.strip(),
        scheduled_date=scheduled_date,
        scheduled_time=scheduled_time,
        max_marks=max_marks,
        conducted_by=(conducted_by or "").strip(),
        remarks=(remarks or "").strip(),
        outcome=AdmissionAssessment.OutcomeChoices.PENDING,
        recorded_by=user,
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionAssessment',
        entity_id=str(assessment.id),
        entity_display=f"{assessment.title} ({app.application_number})",
        description=f"Scheduled assessment '{assessment.title}' on {scheduled_date} for application {app.application_number}."
    )

    return assessment


@transaction.atomic
def record_admission_assessment_result(
    assessment_id,
    *,
    outcome,
    marks_obtained=None,
    qualitative_result="",
    remarks="",
    user=None
) -> AdmissionAssessment:
    """
    Record evaluation results, score, and outcome for an assessment.
    """
    assessment = AdmissionAssessment.objects.select_for_update().select_related('application').get(id=assessment_id)

    if marks_obtained is not None and assessment.max_marks is not None:
        if Decimal(str(marks_obtained)) > Decimal(str(assessment.max_marks)):
            raise ValidationError({"marks_obtained": f"Marks obtained cannot exceed max marks ({assessment.max_marks})."})

    assessment.outcome = outcome
    assessment.marks_obtained = marks_obtained
    assessment.qualitative_result = (qualitative_result or "").strip()
    if remarks:
        assessment.remarks = f"{assessment.remarks}\n[{timezone.now().strftime('%Y-%m-%d %H:%M')}] {remarks}".strip()
    assessment.recorded_by = user
    assessment.save()

    log_activity(
        actor=user,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionAssessment',
        entity_id=str(assessment.id),
        entity_display=f"{assessment.title} ({assessment.application.application_number})",
        description=f"Recorded assessment outcome '{outcome}' for {assessment.application.application_number}.",
        metadata={'outcome': outcome, 'marks_obtained': str(marks_obtained) if marks_obtained is not None else None}
    )

    return assessment


# ==============================================================================
# 6. Class Capacity Management
# ==============================================================================

def get_class_capacity_status(academic_year_id, class_grade_id) -> dict:
    """
    Calculate sanctioned capacity, current active enrolments, and available intake seats.
    """
    year = AcademicYear.objects.get(id=academic_year_id)
    grade = ClassGrade.objects.get(id=class_grade_id)

    capacity_obj = ClassCapacity.objects.filter(academic_year=year, class_grade=grade).first()
    max_capacity = capacity_obj.max_capacity if capacity_obj else 40

    current_enrolments = StudentEnrolment.objects.filter(
        academic_year=year,
        academic_class__class_grade=grade,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    ).count()

    available_seats = max(0, max_capacity - current_enrolments)
    is_full = current_enrolments >= max_capacity

    return {
        "academic_year_id": str(year.id),
        "academic_year_name": year.name,
        "class_grade_id": str(grade.id),
        "class_grade_name": grade.name,
        "max_capacity": max_capacity,
        "current_enrolments": current_enrolments,
        "available_seats": available_seats,
        "is_full": is_full,
    }


@transaction.atomic
def set_class_capacity(*, academic_year_id, class_grade_id, max_capacity, user=None) -> ClassCapacity:
    """
    Set or update max intake capacity for a class in a specific academic year.
    """
    if int(max_capacity) < 1:
        raise ValidationError({"max_capacity": "Capacity must be at least 1."})

    year = AcademicYear.objects.get(id=academic_year_id)
    grade = ClassGrade.objects.get(id=class_grade_id)

    cap, created = ClassCapacity.objects.select_for_update().get_or_create(
        academic_year=year,
        class_grade=grade,
        defaults={'max_capacity': max_capacity}
    )
    if not created:
        cap.max_capacity = max_capacity
        cap.save(update_fields=['max_capacity', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.UPDATE if not created else ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='ClassCapacity',
        entity_id=str(cap.id),
        entity_display=f"{grade.name} ({year.name})",
        description=f"Set class capacity for {grade.name} in {year.name} to {max_capacity} students."
    )

    return cap


# ==============================================================================
# 7. Admission Confirmation & Student/Family/Enrolment Conversion
# ==============================================================================

@transaction.atomic
def confirm_admission_and_convert_student(
    application_id,
    *,
    section_id,
    family_workflow="NEW",  # "NEW" or "EXISTING"
    existing_family_id=None,
    family_label="",
    capacity_override=False,
    capacity_override_reason="",
    user=None,
) -> dict:
    """
    Atomically confirm admission and execute student conversion:
    1. Validates status (must be ACCEPTED or WAITLISTED; cannot be already ADMITTED).
    2. Capacity check: warns/blocks if full unless authorized override reason is provided.
    3. Resolves Family and Guardian relationships (existing sibling family or new family).
    4. Calls create_student_with_enrolment to generate admission number, student, and enrolment.
    5. Links Student and Enrolment to Application, sets status to ADMITTED.
    6. Automatically issues initial secure StudentInvitation (24h validity).
    7. Emits composite ActivityLog entry.
    All operations are encapsulated in a single database transaction.
    """
    app = AdmissionApplication.objects.select_for_update().get(id=application_id)

    if app.status == AdmissionApplication.StatusChoices.ADMITTED:
        raise ValidationError("This application has already been admitted and converted to an active student.")

    if app.status not in [AdmissionApplication.StatusChoices.ACCEPTED, AdmissionApplication.StatusChoices.WAITLISTED]:
        raise ValidationError(f"Only ACCEPTED or WAITLISTED applications can be confirmed for admission. Current status: '{app.status}'.")

    # 1. Validate Target Section and Cohort Compatibility
    section = Section.objects.select_related('academic_class', 'academic_class__academic_year', 'academic_class__class_grade').get(id=section_id)
    if section.academic_class.academic_year_id != app.academic_year_id:
        raise ValidationError({"section": "Selected section does not belong to the target academic year of this application."})

    if section.academic_class.class_grade_id != app.requested_class_id:
        raise ValidationError({"section": f"Selected section ({section.name}) belongs to class '{section.academic_class.class_grade.name}', but application requested '{app.requested_class.name}'."})

    # 2. Class Intake Capacity Evaluation
    capacity_status = get_class_capacity_status(app.academic_year_id, app.requested_class_id)
    if capacity_status['is_full']:
        if not capacity_override or not (capacity_override_reason or "").strip():
            raise ValidationError({
                "capacity": f"Class '{app.requested_class.name}' has reached its maximum intake capacity ({capacity_status['current_enrolments']}/{capacity_status['max_capacity']}). A mandatory capacity override reason is required to proceed."
            })
        app.capacity_overridden = True
        app.capacity_override_reason = capacity_override_reason.strip()

    # 3. Assemble Family and Guardian Payload
    if family_workflow == "EXISTING":
        if not existing_family_id:
            raise ValidationError({"family": "An existing family must be selected for sibling admission."})
        existing_family = Family.objects.get(id=existing_family_id)

        # Primary guardian from existing family or from application
        primary_g = existing_family.primary_guardian
        guardians_payload = [
            {
                'guardian_id': str(primary_g.id),
                'relationship_type': app.primary_guardian_relation or StudentGuardian.RelationshipChoices.FATHER,
            }
        ]
        family_payload = {
            'workflow': 'EXISTING',
            'family_id': str(existing_family.id),
            'selected_guardians': guardians_payload,
        }
    else:
        # Create brand-new family and guardian
        primary_g_data = {
            'full_name': app.primary_guardian_name,
            'relationship_type': app.primary_guardian_relation or StudentGuardian.RelationshipType.FATHER,
            'mobile_number': app.primary_guardian_phone,
            'email': app.primary_guardian_email or '',
            'occupation': app.primary_guardian_occupation or '',
            'is_emergency_contact': True,
            'is_authorized_pickup': True,
        }
        guardians_list = [primary_g_data]

        # Optional secondary guardian
        if app.secondary_guardian_name:
            guardians_list.append({
                'full_name': app.secondary_guardian_name,
                'relationship_type': app.secondary_guardian_relation or StudentGuardian.RelationshipType.MOTHER,
                'mobile_number': app.secondary_guardian_phone or '',
                'email': app.secondary_guardian_email or '',
                'occupation': app.secondary_guardian_occupation or '',
                'is_emergency_contact': False,
                'is_authorized_pickup': True,
            })

        family_payload = {
            'workflow': 'NEW',
            'family_label': (family_label or f"{app.last_name} Household").strip(),
            'primary_guardian_index': 0,
            'guardians': guardians_list,
        }

    # 4. Student Demographic Payload
    student_payload = {
        'first_name': app.first_name,
        'middle_name': app.middle_name,
        'last_name': app.last_name,
        'date_of_birth': app.date_of_birth,
        'gender': app.gender,
        'blood_group': app.blood_group,
        'email': app.email,
        'mobile_number': app.mobile_number,
        'address_line1': app.address_line1,
        'address_line2': app.address_line2,
        'city': app.city,
        'state': app.state,
        'postal_code': app.postal_code,
        'emergency_contact_name': app.primary_guardian_name,
        'emergency_contact_number': app.primary_guardian_phone,
        'status': Student.StatusChoices.ACTIVE,
    }

    enrolment_payload = {
        'academic_year': app.academic_year,
        'academic_class': section.academic_class,
        'section': section,
        'enrolment_date': timezone.localdate(),
    }

    # 5. Atomic Student Creation via existing student service
    student, enrolment = create_student_with_enrolment(
        student_data=student_payload,
        enrolment_data=enrolment_payload,
        family_data=family_payload
    )

    # 6. Update Application reference & Status
    app.student = student
    app.confirmed_enrolment = enrolment
    app.status = AdmissionApplication.StatusChoices.ADMITTED
    app.updated_by = user
    app.save(update_fields=['student', 'confirmed_enrolment', 'status', 'capacity_overridden', 'capacity_override_reason', 'updated_by', 'updated_at'])

    # 7. Generate Single-Use Student Account Invitation
    invitation, raw_token = create_student_invitation(student=student, application=app, user=user)

    # 8. Immutable Activity Log
    override_note = f" (Capacity Overridden: {app.capacity_override_reason})" if app.capacity_overridden else ""
    log_activity(
        actor=user,
        action=ActionChoices.APPROVE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='AdmissionApplication',
        entity_id=str(app.id),
        entity_display=f"{app.application_number} -> {student.admission_number}",
        description=f"Confirmed admission for application {app.application_number}. Converted to student {student.full_name} ({student.admission_number}) enrolled in {section.academic_class.class_grade.name}-{section.name}{override_note}.",
        metadata={
            'student_id': str(student.id),
            'admission_number': student.admission_number,
            'enrolment_id': str(enrolment.id),
            'section_id': str(section.id),
            'capacity_overridden': app.capacity_overridden,
        }
    )

    return {
        "student": student,
        "enrolment": enrolment,
        "application": app,
        "invitation": invitation,
        "raw_token": raw_token,
    }


# ==============================================================================
# 8. Student Account Invitation Services
# ==============================================================================

@transaction.atomic
def create_student_invitation(student, application=None, user=None):
    """
    Generate cryptographically secure single-use invitation token with 24h expiry for a student.
    Revokes any prior pending invitations for this student.
    Stores only the SHA-256 hash.
    Returns (invitation_instance, raw_token).
    """
    student.admission_invitations.filter(
        status=StudentInvitation.InvitationStatus.PENDING
    ).update(
        status=StudentInvitation.InvitationStatus.REVOKED,
        updated_at=timezone.now()
    )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()
    expires_at = timezone.now() + datetime.timedelta(hours=24)

    invitation = StudentInvitation.objects.create(
        student=student,
        application=application,
        token_hash=token_hash,
        status=StudentInvitation.InvitationStatus.PENDING,
        expires_at=expires_at,
        created_by=user,
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='StudentInvitation',
        entity_id=str(invitation.id),
        entity_display=f"{student.full_name} ({student.admission_number})",
        description=f"Generated portal invitation for student {student.full_name} ({student.admission_number}).",
        metadata={'student_id': str(student.id)}
    )

    return invitation, raw_token


@transaction.atomic
def regenerate_student_invitation(student_id, *, user=None):
    """
    Regenerate a new 24h invitation token for a student profile.
    """
    student = Student.objects.get(id=student_id)
    if student.user is not None:
        raise ValidationError("This student already has an active portal user account.")

    invitation, raw_token = create_student_invitation(student=student, user=user)

    log_activity(
        actor=user,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='StudentInvitation',
        entity_display=f"{student.full_name} ({student.admission_number})",
        description=f"Regenerated portal invitation for student {student.full_name}."
    )
    return invitation, raw_token


@transaction.atomic
def revoke_student_invitation(student_id, *, user=None) -> int:
    """
    Revoke all pending invitations for a student.
    """
    student = Student.objects.get(id=student_id)
    count = student.admission_invitations.filter(
        status=StudentInvitation.InvitationStatus.PENDING
    ).update(
        status=StudentInvitation.InvitationStatus.REVOKED,
        updated_at=timezone.now()
    )

    log_activity(
        actor=user,
        action=ActionChoices.DELETE,
        module=ModuleChoices.ADMISSIONS,
        entity_type='StudentInvitation',
        entity_display=f"{student.full_name} ({student.admission_number})",
        description=f"Revoked portal invitations for student {student.full_name}."
    )
    return count


def validate_student_invitation_token(raw_token: str) -> StudentInvitation:
    """
    Verify raw invitation token against hashed database record.
    Checks validity, expiry, and ensures student does not already have an account.
    """
    clean_token = (raw_token or "").strip()
    if not clean_token:
        raise ValidationError("An invitation token is required.")

    token_hash = hashlib.sha256(clean_token.encode('utf-8')).hexdigest()
    invitation = StudentInvitation.objects.filter(token_hash=token_hash).select_related('student').first()

    if not invitation or not invitation.is_valid():
        raise ValidationError("Invalid or expired student invitation link.")

    if invitation.student.user is not None:
        raise ValidationError("An active account has already been registered for this student.")

    return invitation


@transaction.atomic
def accept_student_invitation(*, raw_token, username, password):
    """
    Public onboarding endpoint:
    Validates token hash, validates username and password, creates User under 'Student' group,
    links user to student.user, and marks invitation ACCEPTED.
    """
    invitation = validate_student_invitation_token(raw_token)
    student = invitation.student

    clean_username = (username or "").strip()
    if not clean_username:
        raise ValidationError({"username": "Username is required."})

    User = get_user_model()
    if User.objects.filter(username__iexact=clean_username).exists():
        raise ValidationError({"username": f"The username '{clean_username}' is already taken."})

    # Validate password requirements
    validate_password(password)

    user = User.objects.create_user(
        username=clean_username,
        password=password,
        email=student.email or "",
        first_name=student.first_name,
        last_name=student.last_name,
        is_staff=False,
        is_superuser=False
    )

    # Strictly assign non-privileged 'Student' role
    group, _ = Group.objects.get_or_create(name='Student')
    user.groups.add(group)

    student.user = user
    student.save(update_fields=['user', 'updated_at'])

    invitation.status = StudentInvitation.InvitationStatus.ACCEPTED
    invitation.accepted_at = timezone.now()
    invitation.save(update_fields=['status', 'accepted_at', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.ACTIVATE,
        module=ModuleChoices.AUTH,
        entity_type='User',
        entity_id=str(user.id),
        entity_display=clean_username,
        description=f"Student account '{clean_username}' registered and activated via portal invitation.",
        metadata={'student_id': str(student.id), 'admission_number': student.admission_number}
    )

    return user
