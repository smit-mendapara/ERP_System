from rest_framework.permissions import BasePermission, SAFE_METHODS
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment


def is_school_admin(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return bool(
        user.is_superuser
        or user.groups.filter(name__in=['School Admin', 'Admin']).exists()
    )


def is_principal(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.groups.filter(name='Principal').exists()


def is_accountant(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.groups.filter(name='Accountant').exists()


def is_parent_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return getattr(user, 'guardian_profile', None) is not None


def is_student_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    student = getattr(user, 'student_profile', None)
    return bool(student is not None or user.groups.filter(name='Student').exists())


def is_alumni_user(user) -> bool:
    student = getattr(user, 'student_profile', None)
    if student and getattr(student, 'alumni_profile', None) is not None:
        return True
    return False


def is_teacher_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return False
    if user.groups.filter(name='Teacher').exists():
        return True
    return (
        ClassTeacherAssignment.objects.filter(teacher=staff).exists()
        or SubjectTeacherAssignment.objects.filter(teacher=staff).exists()
    )


class IsExamAdminOrReadPrincipal(BasePermission):
    """
    School Admin: full read/write.
    Principal: read-only (SAFE_METHODS).
    Everyone else: 403.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if is_school_admin(user):
            return True
        if is_principal(user) and request.method in SAFE_METHODS:
            return True
        return False


class IsExamAdminOnly(BasePermission):
    """Strictly School Admin only."""
    def has_permission(self, request, view):
        return is_school_admin(request.user)


class IsExamViewer(BasePermission):
    """School Admin or Principal read access (for reports, previews, status)."""
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return is_school_admin(user) or is_principal(user)


class IsTeacherPortal(BasePermission):
    """Teachers (with staff_profile) only."""
    def has_permission(self, request, view):
        return is_teacher_user(request.user)


class IsResultPortalUser(BasePermission):
    """
    Parent/Guardian OR non-alumni Student only.
    Alumni, Accountant, etc. are denied.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if is_parent_user(user):
            return True
        if is_student_user(user) and not is_alumni_user(user):
            return True
        return False
