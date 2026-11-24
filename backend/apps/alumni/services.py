from django.db import transaction
from rest_framework.exceptions import ValidationError

from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from students.models import Student
from .models import PassingOutBatch, AlumniProfile


LOCKED_SELF_EDIT_FIELDS = {'student', 'student_id', 'batch', 'batch_id', 'promoted_at', 'promoted_by', 'do_not_contact'}

SELF_EDITABLE_FIELDS = {
    'contact_mobile',
    'contact_email',
    'current_address',
    'current_city',
    'current_country',
    'higher_education_institution',
    'higher_education_degree',
    'higher_education_field',
    'higher_education_year',
    'occupation_title',
    'occupation_organisation',
    'linkedin_url',
    'personal_website',
    'bio',
    'achievements',
    'photo_override',
    'hide_from_directory',
}


def create_batch(*, name: str, graduating_academic_year, graduating_class, user) -> PassingOutBatch:
    """Create a new passing-out batch."""
    clean_name = name.strip()
    if PassingOutBatch.objects.filter(name__iexact=clean_name).exists():
        raise ValidationError(f"A batch with name '{clean_name}' already exists.")

    batch = PassingOutBatch.objects.create(
        name=clean_name,
        graduating_academic_year=graduating_academic_year,
        graduating_class=graduating_class,
        is_active=True,
        created_by=user
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ALUMNI,
        description=f"Created passing-out batch '{batch.name}'.",
        entity_type="PassingOutBatch",
        entity_id=str(batch.id)
    )
    return batch


def update_batch(batch: PassingOutBatch, user, **fields) -> PassingOutBatch:
    """Update batch details (rename, deactivate)."""
    changes = []
    if 'name' in fields and fields['name']:
        new_name = fields['name'].strip()
        if new_name.lower() != batch.name.lower() and PassingOutBatch.objects.filter(name__iexact=new_name).exists():
            raise ValidationError(f"A batch with name '{new_name}' already exists.")
        if new_name != batch.name:
            changes.append(f"name from '{batch.name}' to '{new_name}'")
            batch.name = new_name

    if 'is_active' in fields and fields['is_active'] is not None:
        if fields['is_active'] != batch.is_active:
            status_str = "active" if fields['is_active'] else "inactive"
            changes.append(f"status to {status_str}")
            batch.is_active = fields['is_active']

    if 'graduating_academic_year' in fields and fields['graduating_academic_year']:
        batch.graduating_academic_year = fields['graduating_academic_year']
        changes.append("graduating academic year")

    if 'graduating_class' in fields and fields['graduating_class']:
        batch.graduating_class = fields['graduating_class']
        changes.append("graduating class")

    if changes:
        batch.save()
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ALUMNI,
            description=f"Updated batch '{batch.name}': {', '.join(changes)}.",
            entity_type="PassingOutBatch",
            entity_id=str(batch.id)
        )
    return batch


def delete_batch(batch: PassingOutBatch, user):
    """Hard delete a batch if no alumni profiles reference it."""
    if batch.alumni_profiles.exists():
        raise ValidationError(f"Cannot delete batch '{batch.name}' because it contains registered alumni profiles. Deactivate it instead.")

    batch_name = batch.name
    batch_id = str(batch.id)
    batch.delete()

    log_activity(
        actor=user,
        action=ActionChoices.DELETE,
        module=ModuleChoices.ALUMNI,
        description=f"Deleted passing-out batch '{batch_name}'.",
        entity_type="PassingOutBatch",
        entity_id=batch_id
    )


def promote_student_to_alumni(*, student: Student, batch: PassingOutBatch, user) -> AlumniProfile:
    """
    Promote a student with status = 'LEFT' to an AlumniProfile in the designated batch.
    """
    if student.status != Student.StatusChoices.LEFT:
        raise ValidationError(f"Student '{student.first_name} {student.last_name}' status is '{student.status}'. Only students with status 'Left' may be promoted to alumni.")

    if hasattr(student, 'alumni_profile') and student.alumni_profile is not None:
        raise ValidationError(f"Student '{student.first_name} {student.last_name}' is already registered as an alumni in batch '{student.alumni_profile.batch.name}'.")

    if not batch.is_active:
        raise ValidationError(f"Batch '{batch.name}' is currently inactive.")

    profile = AlumniProfile.objects.create(
        student=student,
        batch=batch,
        contact_mobile=student.mobile_number or None,
        contact_email=student.email or None,
        current_address=student.address_line1 or None,
        promoted_by=user
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ALUMNI,
        description=f"Promoted student {student.first_name} {student.last_name} ({student.admission_number}) to alumni batch '{batch.name}'.",
        entity_type="AlumniProfile",
        entity_id=str(profile.id)
    )
    return profile


def bulk_promote_students(*, batch: PassingOutBatch, student_ids: list[str], user) -> dict:
    """
    Bulk promote students to alumni cohort.
    Each student processed in its own atomic transaction.
    """
    if not batch.is_active:
        raise ValidationError(f"Batch '{batch.name}' is currently inactive.")

    students = list(Student.objects.filter(id__in=student_ids).order_by('first_name', 'last_name'))
    results = []
    success_count = 0
    fail_count = 0

    for stu in students:
        try:
            with transaction.atomic():
                prof = promote_student_to_alumni(student=stu, batch=batch, user=user)
                results.append({
                    'student_id': str(stu.id),
                    'student_name': f"{stu.first_name} {stu.last_name}".strip(),
                    'admission_number': stu.admission_number,
                    'status': 'SUCCESS',
                    'alumni_id': str(prof.id),
                })
                success_count += 1
        except Exception as e:
            results.append({
                'student_id': str(stu.id),
                'student_name': f"{stu.first_name} {stu.last_name}".strip(),
                'admission_number': stu.admission_number,
                'status': 'FAILED',
                'error': str(e),
            })
            fail_count += 1

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ALUMNI,
        description=f"Bulk promoted {success_count} students to alumni batch '{batch.name}' ({fail_count} failed).",
        entity_type="PassingOutBatch",
        entity_id=str(batch.id)
    )

    return {
        'total': len(students),
        'promoted_count': success_count,
        'failed_count': fail_count,
        'results': results,
    }


def unpromote_alumni(profile: AlumniProfile, user):
    """
    Hard delete the AlumniProfile. The Student stays status = 'Left'.
    """
    student = profile.student
    batch = profile.batch
    profile_id = str(profile.id)

    profile.delete()

    log_activity(
        actor=user,
        action=ActionChoices.DELETE,
        module=ModuleChoices.ALUMNI,
        description=f"Un-promoted alumni {student.first_name} {student.last_name} ({student.admission_number}) from batch '{batch.name}'.",
        entity_type="AlumniProfile",
        entity_id=profile_id
    )


def update_alumni_profile_by_admin(profile: AlumniProfile, user, validated_data: dict) -> AlumniProfile:
    """Admin edit of alumni profile."""
    # Ensure immutable fields are not changed
    validated_data.pop('student', None)
    validated_data.pop('promoted_at', None)
    validated_data.pop('promoted_by', None)

    changed_fields = []
    for key, val in validated_data.items():
        if hasattr(profile, key):
            old_val = getattr(profile, key)
            if old_val != val:
                setattr(profile, key, val)
                changed_fields.append(key)

    if changed_fields:
        profile.save()
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ALUMNI,
            description=f"Admin updated alumni profile of {profile.student.first_name} {profile.student.last_name}: {', '.join(changed_fields)}.",
            entity_type="AlumniProfile",
            entity_id=str(profile.id)
        )
    return profile


def update_alumni_profile_by_self(profile: AlumniProfile, user, validated_data: dict) -> AlumniProfile:
    """Self-edit of alumni profile by logged-in alumnus."""
    # Reject locked fields
    attempted_locked = set(validated_data.keys()).intersection(LOCKED_SELF_EDIT_FIELDS)
    if attempted_locked:
        raise ValidationError(f"The following fields are locked and cannot be edited by alumni: {', '.join(sorted(attempted_locked))}.")

    changed_fields = []
    for key, val in validated_data.items():
        if key in SELF_EDITABLE_FIELDS and hasattr(profile, key):
            old_val = getattr(profile, key)
            if old_val != val:
                setattr(profile, key, val)
                changed_fields.append(key)

    if changed_fields:
        profile.save()
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ALUMNI,
            description=f"Alumnus {profile.student.first_name} {profile.student.last_name} self-edited profile: {', '.join(changed_fields)}.",
            entity_type="AlumniProfile",
            entity_id=str(profile.id)
        )
    return profile
