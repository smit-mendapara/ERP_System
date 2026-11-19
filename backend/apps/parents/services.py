from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from students.models import Student
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes
from .models import Family, Guardian, FamilyGuardian, StudentGuardian


def create_guardian(
    *,
    full_name: str,
    mobile_number: str,
    email: str = "",
    occupation: str = "",
    address: str = "",
    family: Family = None,
    is_active: bool = True
) -> Guardian:
    """
    Create a standalone or family-attached Guardian profile.
    No User account is automatically generated.
    """
    clean_name = full_name.strip()
    clean_mobile = mobile_number.strip()
    clean_email = email.strip().lower() if email else ""

    if not clean_name:
        raise ValidationError({'full_name': "Full name cannot be blank."})
    if not clean_mobile:
        raise ValidationError({'mobile_number': "Mobile number cannot be blank."})

    guardian = Guardian(
        family=family,
        full_name=clean_name,
        mobile_number=clean_mobile,
        email=clean_email,
        occupation=occupation.strip() if occupation else "",
        address=address.strip() if address else "",
        is_active=is_active
    )
    guardian.full_clean()
    guardian.save()

    # Log standalone guardian creations (family creations will log the whole family unit)
    if not family:
        log_activity(
            action=ActionChoices.CREATE,
            module=ModuleChoices.PARENTS,
            entity_type='Guardian',
            entity_id=str(guardian.id),
            entity_display=f"{guardian.full_name} ({guardian.mobile_number})",
            description=f"Created guardian profile for {guardian.full_name}."
        )

    return guardian


def update_guardian(
    guardian_id,
    *,
    full_name: str = None,
    mobile_number: str = None,
    email: str = None,
    occupation: str = None,
    address: str = None,
    is_active: bool = None
) -> Guardian:
    """
    Update an existing Guardian profile.
    """
    guardian = get_object_or_404(Guardian, id=guardian_id)
    fields_to_track = ['full_name', 'mobile_number', 'email', 'occupation', 'address', 'is_active']
    old_state = {f: getattr(guardian, f) for f in fields_to_track}

    if full_name is not None:
        clean_name = full_name.strip()
        if not clean_name:
            raise ValidationError({'full_name': "Full name cannot be blank."})
        guardian.full_name = clean_name

    if mobile_number is not None:
        clean_mobile = mobile_number.strip()
        if not clean_mobile:
            raise ValidationError({'mobile_number': "Mobile number cannot be blank."})
        guardian.mobile_number = clean_mobile

    if email is not None:
        guardian.email = email.strip().lower() if email else ""

    if occupation is not None:
        guardian.occupation = occupation.strip()

    if address is not None:
        guardian.address = address.strip()

    if is_active is not None:
        guardian.is_active = is_active

    guardian.full_clean()
    guardian.save()

    changes = compute_field_changes(old_state, guardian, fields_to_track)
    if changes:
        log_activity(
            action=ActionChoices.UPDATE,
            module=ModuleChoices.PARENTS,
            entity_type='Guardian',
            entity_id=str(guardian.id),
            entity_display=f"{guardian.full_name} ({guardian.mobile_number})",
            description=f"Updated profile for guardian {guardian.full_name}.",
            changes=changes
        )

    return guardian


def toggle_guardian_status(guardian_id, is_active: bool = None) -> Guardian:
    """Toggle guardian active/inactive status."""
    guardian = get_object_or_404(Guardian, id=guardian_id)
    if is_active is None:
        guardian.is_active = not guardian.is_active
    else:
        guardian.is_active = is_active
    guardian.save(update_fields=['is_active', 'updated_at'])
    return guardian


def toggle_family_status(family_id, is_active: bool = None) -> Family:
    """Toggle family unit active/inactive status."""
    family = get_object_or_404(Family, id=family_id)
    if is_active is None:
        family.is_active = not family.is_active
    else:
        family.is_active = is_active
    family.save(update_fields=['is_active', 'updated_at'])
    return family


@transaction.atomic
def create_family_with_guardians(
    *,
    family_label: str = "",
    guardians_data: list[dict],
    primary_guardian_index: int = 0
) -> Family:
    """
    Atomically create a new Family unit with one or more Guardian members.
    Enforces that at least one guardian exists and exactly one is marked primary.
    """
    if not guardians_data:
        raise ValidationError({'guardians': "A family must have at least one guardian."})

    if primary_guardian_index < 0 or primary_guardian_index >= len(guardians_data):
        primary_guardian_index = 0

    family = Family(
        family_label=family_label.strip() if family_label else "",
        is_active=True
    )
    family.save()

    created_guardians = []
    primary_guardian_obj = None

    for idx, g_info in enumerate(guardians_data):
        guardian = create_guardian(
            family=family,
            full_name=g_info.get('full_name', ''),
            mobile_number=g_info.get('mobile_number', ''),
            email=g_info.get('email', ''),
            occupation=g_info.get('occupation', ''),
            address=g_info.get('address', ''),
            is_active=g_info.get('is_active', True)
        )
        created_guardians.append(guardian)

        is_primary = (idx == primary_guardian_index) or g_info.get('is_primary', False)
        if idx == primary_guardian_index:
            is_primary = True

        FamilyGuardian.objects.create(
            family=family,
            guardian=guardian,
            is_primary=is_primary
        )

        if is_primary:
            primary_guardian_obj = guardian

    # Fallback to first guardian if no primary marked
    if not primary_guardian_obj and created_guardians:
        primary_guardian_obj = created_guardians[0]
        FamilyGuardian.objects.filter(family=family, guardian=primary_guardian_obj).update(is_primary=True)

    family.primary_guardian = primary_guardian_obj
    family.save(update_fields=['primary_guardian', 'updated_at'])
    family._created_guardians = created_guardians

    log_activity(
        action=ActionChoices.CREATE,
        module=ModuleChoices.PARENTS,
        entity_type='Family',
        entity_id=str(family.id),
        entity_display=family.family_label or f"Family {family.id}",
        description=f"Created new family unit '{family.family_label or family.id}' with {len(created_guardians)} guardian(s).",
        metadata={
            'primary_guardian': str(primary_guardian_obj.full_name) if primary_guardian_obj else None,
            'guardians_count': len(created_guardians)
        }
    )

    return family


@transaction.atomic
def change_family_primary_guardian(*, family_id, new_primary_guardian_id) -> Family:
    """
    Atomically reassign the single primary guardian of a family.
    Demotes the incumbent primary without altering any student-specific relationship types.
    """
    family = get_object_or_404(Family, id=family_id)
    new_primary = get_object_or_404(Guardian, id=new_primary_guardian_id)
    old_primary = family.primary_guardian

    # Ensure guardian belongs to this family
    membership = FamilyGuardian.objects.filter(family=family, guardian=new_primary).first()
    if not membership:
        raise ValidationError({
            'guardian_id': f"Guardian '{new_primary.full_name}' is not a member of family '{family}'."
        })

    # Clear current primary
    FamilyGuardian.objects.filter(family=family, is_primary=True).update(is_primary=False)

    # Set new primary
    membership.is_primary = True
    membership.save(update_fields=['is_primary', 'updated_at'])

    family.primary_guardian = new_primary
    family.save(update_fields=['primary_guardian', 'updated_at'])

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.PARENTS,
        entity_type='Family',
        entity_id=str(family.id),
        entity_display=family.family_label or f"Family {family.id}",
        description=f"Changed primary guardian of family '{family.family_label or family.id}' to {new_primary.full_name}.",
        changes={
            'primary_guardian': {
                'old': old_primary.full_name if old_primary else None,
                'new': new_primary.full_name
            }
        }
    )

    return family


@transaction.atomic
def add_guardian_to_family(
    *,
    family_id,
    guardian_data: dict,
    is_primary: bool = False
) -> tuple[Guardian, FamilyGuardian]:
    """
    Add an additional guardian member to an existing family.
    """
    family = get_object_or_404(Family, id=family_id)

    guardian = create_guardian(
        family=family,
        full_name=guardian_data.get('full_name', ''),
        mobile_number=guardian_data.get('mobile_number', ''),
        email=guardian_data.get('email', ''),
        occupation=guardian_data.get('occupation', ''),
        address=guardian_data.get('address', ''),
        is_active=guardian_data.get('is_active', True)
    )

    if is_primary:
        # Demote existing primary
        FamilyGuardian.objects.filter(family=family, is_primary=True).update(is_primary=False)
        family.primary_guardian = guardian
        family.save(update_fields=['primary_guardian', 'updated_at'])

    membership = FamilyGuardian.objects.create(
        family=family,
        guardian=guardian,
        is_primary=is_primary
    )
    return guardian, membership


@transaction.atomic
def remove_guardian_from_family(*, family_id, guardian_id):
    """
    Remove a guardian from a family.
    Enforces that a primary guardian cannot be removed without another primary being designated first.
    """
    family = get_object_or_404(Family, id=family_id)
    guardian = get_object_or_404(Guardian, id=guardian_id, family=family)

    membership = FamilyGuardian.objects.filter(family=family, guardian=guardian).first()
    if not membership:
        raise ValidationError({'guardian': "Guardian is not a member of this family."})

    total_guardians = FamilyGuardian.objects.filter(family=family).count()
    if total_guardians <= 1:
        raise ValidationError({'guardian': "Cannot remove the only guardian of a family. A family must have at least one guardian."})

    if membership.is_primary or family.primary_guardian_id == guardian.id:
        raise ValidationError({
            'guardian': "Cannot remove the primary guardian. Designate another primary guardian first before removing this guardian."
        })

    # Delete student relationships for this guardian
    StudentGuardian.objects.filter(guardian=guardian).delete()

    # Remove membership and guardian
    membership.delete()
    guardian.delete()
    return True


@transaction.atomic
def link_student_to_family_and_guardians(
    *,
    student_id,
    family_id,
    guardian_relationships: list[dict]
):
    """
    Link a student to a family and create student-specific relationships with chosen guardians.
    Guardian relationships format: [{'guardian_id': uuid, 'relationship_type': 'FATHER'}]
    """
    student = get_object_or_404(Student, id=student_id)
    family = get_object_or_404(Family, id=family_id)

    student.family = family
    student.save(update_fields=['family', 'updated_at'])

    for rel in guardian_relationships:
        g_id = rel.get('guardian_id')
        r_type = rel.get('relationship_type', StudentGuardian.RelationshipChoices.OTHER)
        guardian = get_object_or_404(Guardian, id=g_id, family=family)

        StudentGuardian.objects.update_or_create(
            student=student,
            guardian=guardian,
            defaults={'relationship_type': r_type}
        )

    log_activity(
        action=ActionChoices.ASSIGN,
        module=ModuleChoices.PARENTS,
        entity_type='Student',
        entity_id=str(student.id),
        entity_display=f"{student.first_name} {student.last_name}",
        description=f"Linked student {student.first_name} {student.last_name} to family '{family.family_label or family.id}' with {len(guardian_relationships)} guardian relation(s)."
    )

    return student


@transaction.atomic
def update_student_guardian_relationship(
    *,
    student_id,
    guardian_id,
    relationship_type: str
) -> StudentGuardian:
    """Update a specific student-guardian relationship type."""
    valid_choices = [c[0] for c in StudentGuardian.RelationshipChoices.choices]
    if relationship_type not in valid_choices:
        raise ValidationError({'relationship_type': f"Invalid relationship type. Allowed: {', '.join(valid_choices)}"})

    rel = get_object_or_404(StudentGuardian, student_id=student_id, guardian_id=guardian_id)
    old_rel = rel.relationship_type
    rel.relationship_type = relationship_type
    rel.save(update_fields=['relationship_type', 'updated_at'])

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.PARENTS,
        entity_type='StudentGuardian',
        entity_id=str(rel.id),
        entity_display=f"{rel.student.full_name} - {rel.guardian.full_name}",
        description=f"Updated relationship between student {rel.student.full_name} and guardian {rel.guardian.full_name} to {relationship_type}.",
        changes={'relationship_type': {'old': old_rel, 'new': relationship_type}}
    )

    return rel


@transaction.atomic
def delete_student_guardian_relationship(*, student_id, guardian_id):
    """Unlink a specific guardian from a student while retaining both records and family membership."""
    rel = get_object_or_404(StudentGuardian, student_id=student_id, guardian_id=guardian_id)
    student_name = rel.student.full_name
    guardian_name = rel.guardian.full_name
    rel_id = str(rel.id)
    rel.delete()

    log_activity(
        action=ActionChoices.DELETE,
        module=ModuleChoices.PARENTS,
        entity_type='StudentGuardian',
        entity_id=rel_id,
        entity_display=f"{student_name} - {guardian_name}",
        description=f"Removed relationship link between student {student_name} and guardian {guardian_name}."
    )

    return True
