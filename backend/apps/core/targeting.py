import re
from typing import Optional, Set
from django.db.models import Q, QuerySet
from django.utils import timezone

from academics.models import AcademicYear, AcademicClass
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import StudentEnrolment


def get_body_preview(body_markdown: str, max_chars: int = 200) -> str:
    """Strip markdown markers and return plain-text preview up to max_chars."""
    if not body_markdown:
        return ""
    text = body_markdown
    text = re.sub(r'```[\s\S]*?```', '', text)  # Code blocks
    text = re.sub(r'`[^`]*`', '', text)        # Inline code
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)  # Images
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)  # Links -> text
    text = re.sub(r'[*_~#>-]', ' ', text)       # Markdown formatting chars
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) > max_chars:
        return text[:max_chars].rstrip() + "..."
    return text


def get_current_academic_year() -> Optional[AcademicYear]:
    """Retrieve currently active academic year, falling back to latest by start_date."""
    year = AcademicYear.objects.filter(is_active=True).first()
    if not year:
        year = AcademicYear.objects.order_by('-start_date').first()
    return year


def get_teacher_assigned_classes(user, academic_year=None) -> QuerySet:
    """
    Returns AcademicClass offerings where the teacher has either a ClassTeacherAssignment
    or a SubjectTeacherAssignment for the specified (or current) academic year.
    """
    if academic_year is None:
        academic_year = get_current_academic_year()

    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return AcademicClass.objects.none()

    cta_class_ids = ClassTeacherAssignment.objects.filter(
        teacher=staff,
        academic_year=academic_year
    ).values_list('section__academic_class_id', flat=True)

    sta_class_ids = SubjectTeacherAssignment.objects.filter(
        teacher=staff,
        academic_year=academic_year
    ).values_list('academic_class_id', flat=True)

    combined_class_ids = set(cta_class_ids).union(set(sta_class_ids))
    return AcademicClass.objects.filter(id__in=combined_class_ids)


def get_user_roles(user) -> Set[str]:
    """
    Determines user's role identities across Student, Alumni, Parent, Teacher, Staff.
    """
    roles: Set[str] = set()
    if not user or not user.is_authenticated or not user.is_active:
        return roles

    if (
        user.is_superuser
        or user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()
        or getattr(user, 'is_school_admin', False)
    ):
        roles.add('ADMIN')

    student = getattr(user, 'student_profile', None)
    if student or user.groups.filter(name='Student').exists():
        is_alumni = False
        if student and hasattr(student, 'alumni_profile') and student.alumni_profile is not None:
            is_alumni = True
        elif user.groups.filter(name='Alumni').exists():
            is_alumni = True

        if is_alumni:
            roles.add('ALUMNI')
        else:
            roles.add('STUDENT')

    guardian = getattr(user, 'guardian_profile', None)
    if guardian or user.groups.filter(name__in=['Parent', 'Guardian']).exists():
        roles.add('PARENT')

    staff = getattr(user, 'staff_profile', None)
    if staff:
        if staff.category and getattr(staff.category, 'is_teaching', False):
            roles.add('TEACHER')
        else:
            roles.add('STAFF')
    elif user.groups.filter(name='Teacher').exists():
        roles.add('TEACHER')
    elif user.groups.filter(name='Staff').exists():
        roles.add('STAFF')

    return roles


def visible_to_user(
    queryset: QuerySet,
    user,
    now=None,
    role_field: str = 'target_roles',
    class_field: str = 'target_classes'
) -> QuerySet:
    """
    Shared authoritative targeting resolution selector.
    Filters the provided queryset based on audience_roles/target_roles and audience_classes/target_classes
    matching the user's role(s) and assigned/enrolled class(es).
    """
    if now is None:
        now = timezone.now()

    if not user or not user.is_authenticated or not user.is_active:
        return queryset.none()

    # School Admin, Principal, and Superusers have schoolwide visibility
    if (
        user.is_superuser
        or user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()
        or getattr(user, 'is_school_admin', False)
    ):
        return queryset

    current_year = get_current_academic_year()
    role_queries = []

    # Authors always see their own items
    if hasattr(queryset.model, 'author'):
        role_queries.append(Q(author=user))

    # 1. Student / Alumni
    student = getattr(user, 'student_profile', None)
    if student or user.groups.filter(name='Student').exists():
        is_alumni = False
        if student and hasattr(student, 'alumni_profile') and student.alumni_profile is not None:
            is_alumni = True
        elif user.groups.filter(name='Alumni').exists():
            is_alumni = True

        if is_alumni:
            role_queries.append(
                Q(**{f"{role_field}__contains": ['ALUMNI']}) |
                Q(**{f"{role_field}__contains": ['ALL']})
            )
        else:
            student_class_id = None
            if student and current_year:
                enr = StudentEnrolment.objects.filter(
                    student=student,
                    academic_year=current_year,
                    status=StudentEnrolment.EnrolmentStatus.ACTIVE
                ).first()
                if enr:
                    student_class_id = enr.academic_class_id

            student_role_q = (
                Q(**{f"{role_field}__contains": ['STUDENT']}) |
                Q(**{f"{role_field}__contains": ['ALL']})
            )
            if student_class_id:
                class_q = Q(**{f"{class_field}__isnull": True}) | Q(**{class_field: student_class_id})
            else:
                class_q = Q(**{f"{class_field}__isnull": True})
            role_queries.append(student_role_q & class_q)

    # 2. Parent / Guardian
    guardian = getattr(user, 'guardian_profile', None)
    if guardian or user.groups.filter(name__in=['Parent', 'Guardian']).exists():
        child_class_ids = set()
        if guardian and guardian.family and current_year:
            children = guardian.family.students.all()
            if children.exists():
                child_class_ids = set(
                    StudentEnrolment.objects.filter(
                        student__in=children,
                        academic_year=current_year,
                        status=StudentEnrolment.EnrolmentStatus.ACTIVE
                    ).values_list('academic_class_id', flat=True)
                )

        parent_role_q = (
            Q(**{f"{role_field}__contains": ['PARENT']}) |
            Q(**{f"{role_field}__contains": ['ALL']})
        )
        if child_class_ids:
            class_q = Q(**{f"{class_field}__isnull": True}) | Q(**{f"{class_field}__in": child_class_ids})
        else:
            class_q = Q(**{f"{class_field}__isnull": True})
        role_queries.append(parent_role_q & class_q)

    # 3. Staff / Teacher
    staff = getattr(user, 'staff_profile', None)
    is_teacher = False
    if staff:
        if staff.category and getattr(staff.category, 'is_teaching', False):
            is_teacher = True
    elif user.groups.filter(name='Teacher').exists():
        is_teacher = True

    if is_teacher:
        assigned_class_ids = set(get_teacher_assigned_classes(user, current_year).values_list('id', flat=True))
        teacher_role_q = (
            Q(**{f"{role_field}__contains": ['TEACHER']}) |
            Q(**{f"{role_field}__contains": ['ALL']})
        )
        if assigned_class_ids:
            class_q = Q(**{f"{class_field}__isnull": True}) | Q(**{f"{class_field}__in": assigned_class_ids})
        else:
            class_q = Q(**{f"{class_field}__isnull": True})
        role_queries.append(teacher_role_q & class_q)
    elif staff or user.groups.filter(name='Staff').exists():
        role_queries.append(
            (
                Q(**{f"{role_field}__contains": ['STAFF']}) |
                Q(**{f"{role_field}__contains": ['ALL']})
            ) &
            Q(**{f"{class_field}__isnull": True})
        )

    if not role_queries:
        return queryset.none()

    combined_filter = role_queries[0]
    for q in role_queries[1:]:
        combined_filter |= q

    return queryset.filter(combined_filter).distinct()
