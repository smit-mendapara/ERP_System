import os
import uuid
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from .models import Student, StudentEnrolment, StudentDocument, AcademicYearAdmissionSequence
from .pdf_generator import render_certificate_pdf
from school_settings.services import (
    get_or_create_admission_config,
    get_or_create_roll_number_config,
    get_or_create_school_profile
)
from school_settings.selectors import get_active_certificate_template
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes

ALLOWED_DOCUMENT_EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png', '.webp', '.doc', '.docx'}
MAX_DOCUMENT_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_PHOTO_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_PHOTO_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


@transaction.atomic
def generate_next_admission_number(academic_year):
    """
    Generate the next sequential admission number for a given AcademicYear.
    Format: {PREFIX}{YEAR}{SEQUENCE} (e.g. STU20260001).
    Guarantees concurrency safety using select_for_update() on AcademicYearAdmissionSequence.
    Scans existing records to avoid collisions with historical data.
    """
    if not academic_year:
        raise ValidationError({"academic_year": "An academic year is required to generate an admission number."})

    config = get_or_create_admission_config()
    prefix = (config.prefix or "STU").strip().upper()
    seq_len = config.sequence_length or 4
    year_str = str(academic_year.start_date.year)
    base_prefix = f"{prefix}{year_str}"

    seq_record, _ = AcademicYearAdmissionSequence.objects.select_for_update().get_or_create(
        academic_year=academic_year
    )

    if seq_record.last_sequence == 0:
        # Check existing student records to prevent collision with pre-existing numbers
        matching_admissions = Student.objects.filter(
            admission_number__istartswith=base_prefix
        ).values_list('admission_number', flat=True)

        highest = 0
        for adm in matching_admissions:
            tail = adm[len(base_prefix):]
            if tail.isdigit():
                val = int(tail)
                if val > highest:
                    highest = val
        current_seq = highest
    else:
        current_seq = seq_record.last_sequence

    # Increment until an unassigned number is guaranteed
    while True:
        current_seq += 1
        seq_str = str(current_seq).zfill(seq_len)
        candidate = f"{base_prefix}{seq_str}"
        if not Student.objects.filter(admission_number__iexact=candidate).exists():
            break

    seq_record.last_sequence = current_seq
    seq_record.save(update_fields=['last_sequence', 'updated_at'])
    return candidate


@transaction.atomic
def create_student_with_enrolment(*, student_data, enrolment_data=None, family_data=None):
    """
    Atomically create a new student, their family & guardians (Option A or Option B),
    and their initial academic year enrolment.
    Generates admission number automatically if not provided.
    If any operation fails, the entire transaction is rolled back.
    """
    from parents.models import Family, Guardian, StudentGuardian
    from parents.services import create_family_with_guardians

    family = None
    guardian_relationships_to_create = []

    if family_data:
        workflow = family_data.get('workflow', 'NEW')  # 'NEW' or 'EXISTING'
        if workflow == 'NEW':
            guardians_list = family_data.get('guardians', [])
            if not guardians_list:
                raise ValidationError({"guardians": "At least one guardian is required when creating a new family."})

            primary_idx = int(family_data.get('primary_guardian_index', 0))
            family_label = family_data.get('family_label', '')

            family = create_family_with_guardians(
                family_label=family_label,
                guardians_data=guardians_list,
                primary_guardian_index=primary_idx
            )
            # Match each created guardian with its relationship_type in exact input order
            family_members = getattr(family, '_created_guardians', None) or list(family.guardians.order_by('created_at'))
            for idx, g in enumerate(family_members):
                rel_type = (
                    guardians_list[idx].get('relationship_type', StudentGuardian.RelationshipChoices.OTHER)
                    if idx < len(guardians_list) else StudentGuardian.RelationshipChoices.OTHER
                )
                guardian_relationships_to_create.append((g, rel_type))

        elif workflow == 'EXISTING':
            family_id = family_data.get('family_id')
            if not family_id:
                raise ValidationError({"family_id": "An existing family must be selected."})
            family = Family.objects.select_for_update().get(id=family_id)

            selected_guardians = family_data.get('selected_guardians', [])
            if not selected_guardians:
                raise ValidationError({"selected_guardians": "Select at least one guardian for the student."})

            for item in selected_guardians:
                g_id = item.get('guardian_id')
                rel_type = item.get('relationship_type', StudentGuardian.RelationshipChoices.OTHER)
                guardian = Guardian.objects.get(id=g_id, family=family)
                guardian_relationships_to_create.append((guardian, rel_type))

        student_data['family'] = family

    if not student_data.get('admission_number'):
        if enrolment_data and 'academic_year' in enrolment_data and enrolment_data['academic_year']:
            student_data['admission_number'] = generate_next_admission_number(enrolment_data['academic_year'])
        else:
            raise ValidationError({
                "academic_year": "Academic Year is required in initial enrolment to automatically generate an admission number."
            })

    student = Student(**student_data)
    student.full_clean()
    student.save()

    # Create StudentGuardian relationships
    for guardian, rel_type in guardian_relationships_to_create:
        StudentGuardian.objects.create(
            student=student,
            guardian=guardian,
            relationship_type=rel_type
        )

    enrolment = None
    if enrolment_data:
        enrolment = StudentEnrolment(
            student=student,
            academic_year=enrolment_data['academic_year'],
            academic_class=enrolment_data['academic_class'],
            section=enrolment_data['section'],
            roll_number=enrolment_data.get('roll_number', '').strip(),
            enrolment_date=enrolment_data.get('enrolment_date', timezone.now().date()),
            status=enrolment_data.get('status', StudentEnrolment.EnrolmentStatus.ACTIVE)
        )
        enrolment.full_clean()
        enrolment.save()

    log_activity(
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        entity_type='Student',
        entity_id=str(student.id),
        entity_display=f"{student.first_name} {student.last_name} ({student.admission_number})",
        description=f"Enrolled new student {student.first_name} {student.last_name} with admission number {student.admission_number}.",
        metadata={
            'admission_number': student.admission_number,
            'academic_year': str(enrolment.academic_year) if enrolment else None,
            'academic_class': str(enrolment.academic_class) if enrolment else None,
            'section': str(enrolment.section) if enrolment else None,
        }
    )

    return student, enrolment



@transaction.atomic
def update_student(student_id, **fields):
    """Update personal and contact details on a student."""
    student = Student.objects.select_for_update().get(id=student_id)

    # Allowed update fields
    allowed_fields = {
        'first_name', 'middle_name', 'last_name', 'date_of_birth',
        'gender', 'blood_group', 'email', 'mobile_number',
        'address_line1', 'address_line2', 'city', 'state', 'postal_code',
        'emergency_contact_name', 'emergency_contact_number', 'status'
    }

    # Snapshot old state
    old_state = {k: getattr(student, k) for k in allowed_fields if hasattr(student, k)}

    for key, value in fields.items():
        if key in allowed_fields:
            setattr(student, key, value)

    student.full_clean()
    student.save()

    changes = compute_field_changes(old_state, student, allowed_fields)
    if changes:
        log_activity(
            action=ActionChoices.UPDATE,
            module=ModuleChoices.STUDENTS,
            entity_type='Student',
            entity_id=str(student.id),
            entity_display=f"{student.first_name} {student.last_name} ({student.admission_number})",
            description=f"Updated profile for student {student.first_name} {student.last_name}.",
            changes=changes
        )

    return student


@transaction.atomic
def change_student_status(student_id, new_status):
    """Explicitly change student status (ACTIVE, INACTIVE, GRADUATED)."""
    if new_status not in Student.StatusChoices.values:
        raise ValidationError({"status": f"Invalid status '{new_status}'."})

    student = Student.objects.select_for_update().get(id=student_id)
    old_status = student.status

    if old_status != new_status:
        student.status = new_status
        student.save(update_fields=['status', 'updated_at'])

        log_activity(
            action=ActionChoices.STATUS_CHANGE,
            module=ModuleChoices.STUDENTS,
            entity_type='Student',
            entity_id=str(student.id),
            entity_display=f"{student.first_name} {student.last_name} ({student.admission_number})",
            description=f"Changed status of student {student.first_name} {student.last_name} from {old_status} to {new_status}.",
            changes={'status': {'old': old_status, 'new': new_status}}
        )

    return student


@transaction.atomic
def create_student_enrolment(
    *,
    student,
    academic_year,
    academic_class,
    section,
    roll_number="",
    enrolment_date=None,
    status=StudentEnrolment.EnrolmentStatus.ACTIVE
):
    """
    Create an academic year enrolment for a student.
    Enforces that student is not already enrolled in this academic year.
    """
    if student.status == Student.StatusChoices.INACTIVE:
        raise ValidationError("Cannot create an enrolment for a deactivated student. Please reactivate the student first.")

    enrolment = StudentEnrolment(
        student=student,
        academic_year=academic_year,
        academic_class=academic_class,
        section=section,
        roll_number=roll_number.strip(),
        enrolment_date=enrolment_date or timezone.now().date(),
        status=status
    )
    enrolment.full_clean()
    enrolment.save()
    return enrolment


@transaction.atomic
def update_student_enrolment(enrolment_id, **fields):
    """Update roll number or status of an existing enrolment."""
    enrolment = StudentEnrolment.objects.select_for_update().get(id=enrolment_id)

    if 'roll_number' in fields:
        enrolment.roll_number = fields['roll_number'].strip()
    if 'status' in fields:
        enrolment.status = fields['status']
    if 'enrolment_date' in fields:
        enrolment.enrolment_date = fields['enrolment_date']

    enrolment.full_clean()
    enrolment.save()
    return enrolment


@transaction.atomic
def update_student_photo(student_id, photo_file):
    """Validate and update student photograph."""
    student = Student.objects.select_for_update().get(id=student_id)

    if photo_file:
        ext = os.path.splitext(photo_file.name)[1].lower()
        if ext not in ALLOWED_PHOTO_EXTENSIONS:
            raise ValidationError({"photo": f"Invalid image format. Allowed: {', '.join(ALLOWED_PHOTO_EXTENSIONS)}"})
        if photo_file.size > MAX_PHOTO_SIZE_BYTES:
            raise ValidationError({"photo": f"Image file size exceeds maximum limit of 2MB ({photo_file.size} bytes)."})

        # Delete previous photo from disk if present
        if student.photo:
            student.photo.delete(save=False)

        student.photo = photo_file
        student.save(update_fields=['photo', 'updated_at'])

    return student


@transaction.atomic
def upload_student_document(
    *,
    student,
    file,
    document_type,
    title,
    description="",
    user=None
):
    """
    Securely store a confidential student document after validating extension and file size.
    """
    if not file:
        raise ValidationError({"file": "No document file was provided."})

    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError({
            "file": f"Disallowed file extension '{ext}'. Permitted extensions: {', '.join(sorted(ALLOWED_DOCUMENT_EXTENSIONS))}."
        })

    if file.size > MAX_DOCUMENT_SIZE_BYTES:
        raise ValidationError({
            "file": f"File size ({round(file.size / (1024 * 1024), 2)} MB) exceeds maximum permitted limit of 5 MB."
        })

    clean_title = title.strip() or os.path.splitext(file.name)[0]

    document = StudentDocument(
        student=student,
        document_type=document_type,
        title=clean_title,
        file=file,
        original_filename=file.name,
        file_size=file.size,
        mime_type=getattr(file, 'content_type', '') or '',
        description=description.strip() if description else "",
        uploaded_by=user if user and user.is_authenticated else None
    )
    document.full_clean()
    document.save()

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        entity_type='StudentDocument',
        entity_id=str(document.id),
        entity_display=f"{clean_title} ({student.admission_number})",
        description=f"Uploaded document '{clean_title}' for student {student.first_name} {student.last_name}.",
        metadata={'document_type': document_type, 'file_size': file.size}
    )

    return document


@transaction.atomic
def delete_student_document(document_id, user=None):
    """Delete a document record and remove the file from storage."""
    document = StudentDocument.objects.select_for_update().select_related('student').get(id=document_id)
    student = document.student
    doc_title = document.title
    if document.file:
        document.file.delete(save=False)
    document.delete()

    log_activity(
        actor=user,
        action=ActionChoices.DELETE,
        module=ModuleChoices.STUDENTS,
        entity_type='StudentDocument',
        entity_id=str(document_id),
        entity_display=f"{doc_title} ({student.admission_number})",
        description=f"Deleted document '{doc_title}' of student {student.first_name} {student.last_name}."
    )


@transaction.atomic
def assign_bulk_roll_numbers(*, academic_year, academic_class, section):
    """
    Assign sequential roll numbers to eligible actively enrolled students in a specific section.
    Rules:
    - Never overwrites or changes existing assigned roll numbers.
    - Uses RollNumberConfig (sort by first_name or last_name).
    - Deterministic tie-breaking using admission_number.
    - Starts new numbers at MAX(existing_assigned_numeric_roll) + 1.
    - Transactional and concurrency safe.
    """
    config = get_or_create_roll_number_config()
    sort_by = config.sort_by

    # Lock and fetch all active enrolments in target cohort
    enrolments = list(
        StudentEnrolment.objects.select_for_update().select_related('student').filter(
            academic_year=academic_year,
            academic_class=academic_class,
            section=section,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )
    )

    if not enrolments:
        return {
            'total_enrolled': 0,
            'already_assigned_count': 0,
            'assigned_count': 0,
            'assignments': []
        }

    # Find highest numeric roll number already assigned
    existing_nums = []
    unassigned = []
    already_assigned = []

    for e in enrolments:
        roll = (e.roll_number or "").strip()
        if roll:
            already_assigned.append(e)
            if roll.isdigit():
                existing_nums.append(int(roll))
        else:
            unassigned.append(e)

    max_roll = max(existing_nums) if existing_nums else 0

    if not unassigned:
        return {
            'total_enrolled': len(enrolments),
            'already_assigned_count': len(already_assigned),
            'assigned_count': 0,
            'assignments': []
        }

    # Sort unassigned students according to school setting
    if sort_by == 'LAST_NAME':
        unassigned.sort(key=lambda e: (
            e.student.last_name.lower().strip(),
            e.student.first_name.lower().strip(),
            e.student.admission_number.lower().strip()
        ))
    else:  # FIRST_NAME
        unassigned.sort(key=lambda e: (
            e.student.first_name.lower().strip(),
            e.student.last_name.lower().strip(),
            e.student.admission_number.lower().strip()
        ))

    assignments = []
    for e in unassigned:
        max_roll += 1
        new_roll_str = str(max_roll)
        e.roll_number = new_roll_str
        e.save(update_fields=['roll_number', 'updated_at'])
        assignments.append({
            'enrolment_id': str(e.id),
            'student_id': str(e.student_id),
            'student_name': e.student.full_name,
            'admission_number': e.student.admission_number,
            'roll_number': new_roll_str
        })

    if assignments:
        class_name = academic_class.class_grade.name if hasattr(academic_class, 'class_grade') else str(academic_class)
        log_activity(
            action=ActionChoices.ASSIGN,
            module=ModuleChoices.STUDENTS,
            entity_type='StudentEnrolment',
            entity_display=f"{class_name} - {section.name}",
            description=f"Assigned bulk roll numbers to {len(assignments)} students in {class_name} - {section.name}.",
            metadata={
                'academic_year': str(academic_year),
                'academic_class': str(academic_class),
                'section': str(section),
                'assigned_count': len(assignments)
            }
        )

    return {
        'total_enrolled': len(enrolments),
        'already_assigned_count': len(already_assigned),
        'assigned_count': len(assignments),
        'assignments': assignments
    }


@transaction.atomic
def generate_student_certificate(
    *,
    student,
    certificate_type,
    additional_data=None,
    issuer_user=None
):
    """
    Generate an official PDF certificate for a student using the active template.
    Saves and links the result as a confidential StudentDocument.
    """
    additional_data = additional_data or {}
    template = get_active_certificate_template(certificate_type)
    if not template:
        raise ValidationError(f"No active certificate template found for type '{certificate_type}'.")

    # Resolve active or latest enrolment
    active_enrolment = student.enrolments.filter(
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    ).select_related('academic_year', 'academic_class__class_grade', 'section').first()

    if not active_enrolment:
        active_enrolment = student.enrolments.select_related(
            'academic_year', 'academic_class__class_grade', 'section'
        ).first()

    school_profile = get_or_create_school_profile()
    today_str = timezone.now().strftime('%Y-%m-%d')

    placeholder_values = {
        'student_name': student.full_name,
        'admission_number': student.admission_number,
        'date_of_birth': student.date_of_birth.strftime('%Y-%m-%d') if student.date_of_birth else 'N/A',
        'gender': student.get_gender_display(),
        'class_name': active_enrolment.academic_class.class_grade.name if active_enrolment else 'N/A',
        'section_name': active_enrolment.section.name if active_enrolment else 'N/A',
        'roll_number': active_enrolment.roll_number if (active_enrolment and active_enrolment.roll_number) else 'N/A',
        'academic_year': active_enrolment.academic_year.name if active_enrolment else 'N/A',
        'school_name': school_profile.name if school_profile else 'School ERP',
        'school_address': school_profile.address if school_profile else '',
        'school_contact': school_profile.contact_number if school_profile else '',
        'school_email': school_profile.email if school_profile else '',
        'issue_date': today_str,
        'reason_for_leaving': additional_data.get('reason_for_leaving', 'Completed Course of Study'),
        'conduct_remarks': additional_data.get('conduct_remarks', 'Good'),
        'date_of_leaving': additional_data.get('date_of_leaving', today_str),
        'dues_cleared': additional_data.get('dues_cleared', 'Yes, all institutional dues cleared'),
    }

    # Render PDF bytes
    pdf_bytes = render_certificate_pdf(
        school_profile=school_profile,
        template=template,
        placeholder_values=placeholder_values,
        issue_date_str=today_str
    )

    cert_filename = f"{certificate_type.lower()}_{student.admission_number}_{uuid.uuid4().hex[:6]}.pdf"
    human_title = f"{template.get_certificate_type_display()} - {student.full_name}"

    document = StudentDocument(
        student=student,
        document_type=certificate_type,
        title=human_title,
        original_filename=f"{template.get_certificate_type_display()}_{student.admission_number}.pdf",
        file_size=len(pdf_bytes),
        mime_type='application/pdf',
        description=f"Generated from template '{template.title}' (v{template.version}) on {today_str}.",
        is_generated=True,
        certificate_type=certificate_type,
        template_version=template.version,
        generation_metadata={
            'template_id': str(template.id),
            'template_title': template.title,
            'template_version': template.version,
            'additional_data': additional_data,
            'placeholder_values': placeholder_values,
            'generated_at': timezone.now().isoformat(),
            'generated_by': issuer_user.username if (issuer_user and issuer_user.is_authenticated) else 'system'
        },
        uploaded_by=issuer_user if (issuer_user and issuer_user.is_authenticated) else None
    )

    document.file.save(cert_filename, ContentFile(pdf_bytes), save=False)
    document.full_clean()
    document.save()

    log_activity(
        actor=issuer_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        entity_type='StudentCertificate',
        entity_id=str(document.id),
        entity_display=human_title,
        description=f"Generated {template.title} for student {student.first_name} {student.last_name}.",
        metadata={'certificate_type': certificate_type, 'document_id': str(document.id)}
    )

    return document


