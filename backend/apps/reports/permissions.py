from rest_framework.permissions import BasePermission
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment


def is_school_admin(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return bool(user.is_superuser or user.groups.filter(name__in=['School Admin', 'Admin']).exists())


def is_principal(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and user.groups.filter(name='Principal').exists())


def is_accountant(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and user.groups.filter(name='Accountant').exists())


def is_librarian(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and user.groups.filter(name='Librarian').exists())


def is_teacher_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return False
    return bool(
        user.groups.filter(name='Teacher').exists()
        or ClassTeacherAssignment.objects.filter(teacher=staff).exists()
        or SubjectTeacherAssignment.objects.filter(teacher=staff).exists()
    )


def is_parent_user(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and getattr(user, 'guardian_profile', None) is not None)


def is_student_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return bool(getattr(user, 'student_profile', None) is not None or user.groups.filter(name='Student').exists())


def is_alumni_user(user) -> bool:
    student = getattr(user, 'student_profile', None)
    return bool(student is not None and getattr(student, 'alumni_profile', None) is not None)


def resolve_dashboard_role(user) -> str:
    """Determine primary dashboard role server-side."""
    if is_school_admin(user):
        return 'admin'
    if is_principal(user):
        return 'principal'
    if is_accountant(user):
        return 'accountant'
    if is_librarian(user):
        return 'librarian'
    if is_teacher_user(user):
        return 'teacher'
    if is_alumni_user(user):
        return 'alumni_portal'
    if is_parent_user(user):
        return 'parent_portal'
    if is_student_user(user):
        return 'student_portal'
    return 'unknown'


class IsDashboardUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_active)


class IsReportsIndexUser(BasePermission):
    """All roles except Librarian and Alumni (who have no reports)."""
    def has_permission(self, request, view):
        role = resolve_dashboard_role(request.user)
        return role in {'admin', 'principal', 'accountant', 'teacher', 'parent_portal', 'student_portal'}
