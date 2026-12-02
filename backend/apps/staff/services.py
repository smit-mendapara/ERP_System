import datetime
import hashlib
import secrets
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from school_settings.services import get_or_create_employee_id_config
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes
from .models import (
    StaffCategory,
    Department,
    Designation,
    EmployeeIDSequence,
    Staff,
    StaffInvitation,
    ClassTeacherAssignment,
    SubjectTeacherAssignment
)


def ensure_default_staff_data():
    """Ensure baseline staff categories, departments, and designations exist."""
    # 1. Staff Categories
    categories = [
        {
            'name': 'Teacher',
            'code': 'TEACHER',
            'is_teaching': True,
            'description': 'Classroom teachers, subject educators, and instructional staff.'
        },
        {
            'name': 'Principal',
            'code': 'PRINCIPAL',
            'is_teaching': True,
            'description': 'School Head / Principal.'
        },
        {
            'name': 'Accountant',
            'code': 'ACCOUNTANT',
            'is_teaching': False,
            'description': 'Financial management, tuition collection, and bookkeeping.'
        },
        {
            'name': 'Librarian',
            'code': 'LIBRARIAN',
            'is_teaching': False,
            'description': 'Library catalogue management, reading materials, and resource circulation.'
        },
        {
            'name': 'Receptionist',
            'code': 'RECEPTIONIST',
            'is_teaching': False,
            'description': 'Front desk communications, visitor reception, and telephone inquiries.'
        },
        {
            'name': 'Support Staff',
            'code': 'SUPPORT_STAFF',
            'is_teaching': False,
            'description': 'Campus facilities, security, janitorial, and maintenance personnel.'
        },
    ]
    for cat_data in categories:
        StaffCategory.objects.get_or_create(
            name=cat_data['name'],
            defaults={
                'code': cat_data['code'],
                'is_teaching': cat_data['is_teaching'],
                'description': cat_data['description'],
                'is_active': True
            }
        )

    # 2. Departments
    departments = [
        {'name': 'Academics', 'code': 'ACAD', 'description': 'Curriculum instruction and academic delivery.'},
        {'name': 'Administration', 'code': 'ADMIN', 'description': 'Institutional operations, HR, and registrar offices.'},
        {'name': 'Sports & Physical Education', 'code': 'SPORTS', 'description': 'Athletics, sports training, and wellness.'},
        {'name': 'Library', 'code': 'LIB', 'description': 'School library and digital learning resources.'},
        {'name': 'Accounts & Finance', 'code': 'FIN', 'description': 'Bursary, student billing, and accounting.'},
    ]
    created_depts = {}
    for dept_data in departments:
        dept, _ = Department.objects.get_or_create(
            name=dept_data['name'],
            defaults={
                'code': dept_data['code'],
                'description': dept_data['description'],
                'is_active': True
            }
        )
        created_depts[dept.code] = dept

    # 3. Designations
    designations = [
        {'name': 'Senior Teacher', 'code': 'SR_TCH', 'dept_code': 'ACAD'},
        {'name': 'Teacher', 'code': 'TCH', 'dept_code': 'ACAD'},
        {'name': 'Head of Department', 'code': 'HOD', 'dept_code': 'ACAD'},
        {'name': 'Principal', 'code': 'PRN', 'dept_code': 'ADMIN'},
        {'name': 'Accountant', 'code': 'ACC', 'dept_code': 'FIN'},
        {'name': 'Librarian', 'code': 'LIB', 'dept_code': 'LIB'},
        {'name': 'Receptionist', 'code': 'REC', 'dept_code': 'ADMIN'},
        {'name': 'Office Assistant', 'code': 'AST', 'dept_code': 'ADMIN'},
    ]
    for desig_data in designations:
        dept = created_depts.get(desig_data.get('dept_code'))
        Designation.objects.get_or_create(
            name=desig_data['name'],
            defaults={
                'code': desig_data['code'],
                'department': dept,
                'is_active': True
            }
        )


@transaction.atomic
def generate_next_employee_id(year=None):
    """
    Generate the next sequential Employee ID for the school.
    Format: {PREFIX}{YEAR}{SEQUENCE} (e.g. EMP20260001).
    Guarantees concurrency safety using select_for_update() on EmployeeIDSequence.
    Scans existing records to avoid collisions with historical data.
    """
    if not year:
        year = timezone.now().year

    config = get_or_create_employee_id_config()
    prefix = (config.prefix or "EMP").strip().upper()
    seq_len = config.sequence_length or 4
    base_prefix = f"{prefix}{year}"

    seq_record, _ = EmployeeIDSequence.objects.select_for_update().get_or_create(
        year=year
    )

    if seq_record.last_sequence == 0:
        matching_ids = Staff.objects.filter(
            employee_id__istartswith=base_prefix
        ).values_list('employee_id', flat=True)

        highest = 0
        for emp_id in matching_ids:
            tail = emp_id[len(base_prefix):]
            if tail.isdigit():
                val = int(tail)
                if val > highest:
                    highest = val
        current_seq = highest
    else:
        current_seq = seq_record.last_sequence

    while True:
        current_seq += 1
        seq_str = str(current_seq).zfill(seq_len)
        candidate = f"{base_prefix}{seq_str}"
        if not Staff.objects.filter(employee_id__iexact=candidate).exists():
            break

    seq_record.last_sequence = current_seq
    seq_record.save(update_fields=['last_sequence', 'updated_at'])
    return candidate


@transaction.atomic
def create_staff_invitation(staff_instance, role_name=None):
    """
    Generate a cryptographically secure, single-use invitation token with 24h expiry.
    Revokes any existing pending invitations.
    Stores only the SHA-256 hash of the token.
    Returns (invitation_instance, raw_token).
    """
    # Revoke any prior pending invitations for this staff member
    staff_instance.invitations.filter(
        status=StaffInvitation.InvitationStatus.PENDING
    ).update(
        status=StaffInvitation.InvitationStatus.REVOKED,
        updated_at=timezone.now()
    )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()

    if not role_name:
        is_library_dept = bool(
            staff_instance.department and (
                'library' in staff_instance.department.name.strip().lower() or
                staff_instance.department.code.strip().upper() in ('LIB', 'LIBRARY', 'LIBRARY_DEPT')
            )
        )
        is_librarian_desig = bool(
            staff_instance.designation and (
                'librarian' in staff_instance.designation.name.strip().lower() or
                staff_instance.designation.code.strip().upper() in ('LIB', 'LIBRARIAN')
            )
        )
        if is_library_dept and is_librarian_desig:
            role_name = "Librarian"
        else:
            role_name = "Teacher" if staff_instance.is_teaching else "Staff"

    # Strictly protect against privilege escalation
    if role_name in ['School Admin', 'Admin', 'Super Admin']:
        role_name = "Staff"

    expires_at = timezone.now() + datetime.timedelta(hours=24)

    invitation = StaffInvitation.objects.create(
        staff=staff_instance,
        token_hash=token_hash,
        role_group_name=role_name,
        status=StaffInvitation.InvitationStatus.PENDING,
        expires_at=expires_at
    )

    log_activity(
        action=ActionChoices.CREATE,
        module=ModuleChoices.STAFF,
        entity_type='StaffInvitation',
        entity_id=str(invitation.id),
        entity_display=f"{staff_instance.full_name} ({role_name})",
        description=f"Generated portal invitation for staff member {staff_instance.full_name} (Role: {role_name}).",
        metadata={'role': role_name, 'staff_id': str(staff_instance.id)}
    )

    return invitation, raw_token


@transaction.atomic
def regenerate_staff_invitation(staff_instance, role_name=None):
    """Regenerate a new 24h invitation token for a staff member."""
    if staff_instance.user is not None:
        raise ValidationError("This staff member already has an active login account.")
    res = create_staff_invitation(staff_instance, role_name=role_name)
    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.STAFF,
        entity_type='StaffInvitation',
        entity_display=staff_instance.full_name,
        description=f"Regenerated portal invitation for staff member {staff_instance.full_name}."
    )
    return res


@transaction.atomic
def revoke_staff_invitation(staff_instance):
    """Revoke all pending invitations for a staff member."""
    updated = staff_instance.invitations.filter(
        status=StaffInvitation.InvitationStatus.PENDING
    ).update(
        status=StaffInvitation.InvitationStatus.REVOKED,
        updated_at=timezone.now()
    )
    log_activity(
        action=ActionChoices.DELETE,
        module=ModuleChoices.STAFF,
        entity_type='StaffInvitation',
        entity_display=staff_instance.full_name,
        description=f"Revoked portal invitations for staff member {staff_instance.full_name}."
    )
    return updated


def validate_invitation_token(raw_token):
    """
    Verify a raw invitation token.
    Returns the invitation instance if valid; raises ValidationError otherwise.
    Never exposes internal details to untrusted callers.
    """
    clean_token = (raw_token or "").strip()
    if not clean_token:
        raise ValidationError("An invitation token is required.")

    token_hash = hashlib.sha256(clean_token.encode('utf-8')).hexdigest()
    invitation = StaffInvitation.objects.filter(token_hash=token_hash).select_related('staff').first()

    if not invitation:
        raise ValidationError("Invalid or expired invitation link.")

    if not invitation.is_valid():
        raise ValidationError("Invalid or expired invitation link.")

    if invitation.staff.user is not None and invitation.staff.user.has_usable_password():
        raise ValidationError("An account has already been registered for this staff profile.")

    return invitation


@transaction.atomic
def accept_staff_invitation(*, raw_token, username, password):
    """
    Accept an invitation: validate token, create User, link to Staff, and assign designated group.
    """
    invitation = validate_invitation_token(raw_token)
    staff = invitation.staff

    clean_username = (username or "").strip()
    if not clean_username:
        raise ValidationError({"username": "Username is required."})

    User = get_user_model()
    # Validate password requirements using Django auth validators
    validate_password(password)

    # Ensure role is strictly non-privileged
    is_library_dept = bool(
        staff.department and (
            'library' in staff.department.name.strip().lower() or
            staff.department.code.strip().upper() in ('LIB', 'LIBRARY', 'LIBRARY_DEPT')
        )
    )
    is_librarian_desig = bool(
        staff.designation and (
            'librarian' in staff.designation.name.strip().lower() or
            staff.designation.code.strip().upper() in ('LIB', 'LIBRARIAN')
        )
    )

    if is_library_dept and is_librarian_desig:
        target_role = "Librarian"
    else:
        target_role = invitation.role_group_name or ("Teacher" if staff.is_teaching else "Staff")
        if target_role in ['School Admin', 'Admin', 'Super Admin']:
            target_role = "Teacher" if staff.is_teaching else "Staff"

    # Check if staff already has an auto-provisioned user account without usable password
    if staff.user is not None:
        user = staff.user
        if User.objects.filter(username__iexact=clean_username).exclude(pk=user.pk).exists():
            raise ValidationError({"username": f"The username '{clean_username}' is already taken."})
        user.username = clean_username
        user.set_password(password)
        user.save()
    else:
        if User.objects.filter(username__iexact=clean_username).exists():
            raise ValidationError({"username": f"The username '{clean_username}' is already taken."})

        user = User.objects.create_user(
            username=clean_username,
            password=password,
            email=staff.email or "",
            first_name=staff.full_name.split()[0] if staff.full_name else "",
            last_name=" ".join(staff.full_name.split()[1:]) if staff.full_name and len(staff.full_name.split()) > 1 else "",
            is_staff=False,
            is_superuser=False
        )

        staff.user = user
        staff.save(update_fields=['user', 'updated_at'])

    group, _ = Group.objects.get_or_create(name=target_role)
    user.groups.add(group)

    if is_library_dept and is_librarian_desig:
        lib_group, _ = Group.objects.get_or_create(name='Librarian')
        user.groups.add(lib_group)

    invitation.status = StaffInvitation.InvitationStatus.ACCEPTED
    invitation.accepted_at = timezone.now()
    invitation.save(update_fields=['status', 'accepted_at', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.ACTIVATE,
        module=ModuleChoices.STAFF,
        entity_type='Staff',
        entity_id=str(staff.id),
        entity_display=f"{staff.full_name} ({user.username})",
        description=f"Staff member {staff.full_name} accepted portal invitation and created account '{user.username}'.",
        metadata={'role': target_role}
    )

    return user, staff


@transaction.atomic
def create_staff_member(*, staff_data, photo=None):
    """
    Create a new staff member profile and generate their initial invitation token.
    Employee ID is generated automatically.
    Returns (staff, invitation, raw_token).
    """
    ensure_default_staff_data()

    # Employee ID generation is strictly automated
    year = None
    if 'joining_date' in staff_data and staff_data['joining_date']:
        try:
            year = staff_data['joining_date'].year
        except AttributeError:
            pass

    employee_id = generate_next_employee_id(year=year)
    staff_data['employee_id'] = employee_id

    staff = Staff(**staff_data)
    if photo:
        staff.photo = photo

    staff.full_clean()
    staff.save()

    log_activity(
        action=ActionChoices.CREATE,
        module=ModuleChoices.STAFF,
        entity_type='Staff',
        entity_id=str(staff.id),
        entity_display=f"{staff.full_name} ({staff.employee_id})",
        description=f"Created staff profile for {staff.full_name} with employee ID {staff.employee_id}."
    )

    invitation, raw_token = create_staff_invitation(staff)
    return staff, invitation, raw_token


@transaction.atomic
def update_staff_member(*, staff_instance, staff_data, photo=None):
    """
    Update staff member attributes.
    Employee ID is permanently immutable.
    """
    # Exclude employee_id and user from direct modifications
    staff_data.pop('employee_id', None)
    staff_data.pop('user', None)

    track_fields = list(staff_data.keys())
    old_state = {f: getattr(staff_instance, f) for f in track_fields if hasattr(staff_instance, f)}

    for field, val in staff_data.items():
        setattr(staff_instance, field, val)

    if photo:
        staff_instance.photo = photo

    staff_instance.full_clean()
    staff_instance.save()

    changes = compute_field_changes(old_state, staff_instance, track_fields)
    if changes:
        log_activity(
            action=ActionChoices.UPDATE,
            module=ModuleChoices.STAFF,
            entity_type='Staff',
            entity_id=str(staff_instance.id),
            entity_display=f"{staff_instance.full_name} ({staff_instance.employee_id})",
            description=f"Updated profile for staff member {staff_instance.full_name}.",
            changes=changes
        )

    return staff_instance


@transaction.atomic
def assign_class_teacher(*, academic_year, section, teacher):
    """
    Assign a teacher as Class Teacher for a section in a given academic year.
    At most one class teacher per section per academic year is enforced.
    Only teaching staff can receive assignments.
    """
    if not teacher.category.is_teaching:
        raise ValidationError({"teacher": "Only teaching staff can receive class teacher assignments."})

    if teacher.employment_status != Staff.EmploymentStatus.ACTIVE:
        raise ValidationError({"teacher": "Only active staff members can be assigned as class teacher."})

    # Check existing assignment for this section
    assignment = ClassTeacherAssignment.objects.filter(section=section).first()
    if assignment:
        assignment.academic_year = academic_year
        assignment.teacher = teacher
        assignment.full_clean()
        assignment.save()
    else:
        assignment = ClassTeacherAssignment(
            academic_year=academic_year,
            section=section,
            teacher=teacher
        )
        assignment.full_clean()
        assignment.save()

    ac_name = section.academic_class.class_grade.name if hasattr(section.academic_class, 'class_grade') else str(section.academic_class)
    log_activity(
        action=ActionChoices.ASSIGN,
        module=ModuleChoices.STAFF,
        entity_type='ClassTeacherAssignment',
        entity_id=str(assignment.id),
        entity_display=f"{ac_name} - {section.name}: {teacher.full_name}",
        description=f"Assigned {teacher.full_name} as Class Teacher for {ac_name} - {section.name} ({academic_year.name})."
    )

    return assignment


@transaction.atomic
def assign_subject_teacher(*, academic_year, academic_class, section, subject, teacher):
    """
    Assign a teacher to teach a subject in a specific section.
    Enforces that subject is part of class offering and section belongs to class.
    Only teaching staff can receive assignments.
    """
    if not teacher.category.is_teaching:
        raise ValidationError({"teacher": "Only teaching staff can receive subject teacher assignments."})

    if teacher.employment_status != Staff.EmploymentStatus.ACTIVE:
        raise ValidationError({"teacher": "Only active staff members can be assigned as subject teacher."})

    assignment = SubjectTeacherAssignment.objects.filter(
        section=section,
        subject=subject
    ).first()

    if assignment:
        assignment.academic_year = academic_year
        assignment.academic_class = academic_class
        assignment.teacher = teacher
        assignment.full_clean()
        assignment.save()
    else:
        assignment = SubjectTeacherAssignment(
            academic_year=academic_year,
            academic_class=academic_class,
            section=section,
            subject=subject,
            teacher=teacher
        )
        assignment.full_clean()
        assignment.save()

    ac_name = academic_class.class_grade.name if hasattr(academic_class, 'class_grade') else str(academic_class)
    log_activity(
        action=ActionChoices.ASSIGN,
        module=ModuleChoices.STAFF,
        entity_type='SubjectTeacherAssignment',
        entity_id=str(assignment.id),
        entity_display=f"{section.name} - {subject.name}: {teacher.full_name}",
        description=f"Assigned {teacher.full_name} to teach {subject.name} in {ac_name} - {section.name}."
    )

    return assignment

