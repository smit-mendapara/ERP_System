from rest_framework import permissions


def is_school_admin_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return (
        user.is_superuser
        or user.groups.filter(name__in=['School Admin', 'Admin']).exists()
        or getattr(user, 'is_school_admin', False)
    )


def is_principal_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.groups.filter(name='Principal').exists()


def is_teacher_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.groups.filter(name='Teacher').exists():
        return True
    staff = getattr(user, 'staff_profile', None)
    if staff and staff.category and getattr(staff.category, 'is_teaching', False):
        return True
    return False


class IsSchoolAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_school_admin_user(request.user)


class IsPrincipal(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_principal_user(request.user)


class IsSchoolAdminOrPrincipal(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_school_admin_user(request.user) or is_principal_user(request.user)


class IsEventPublisher(permissions.BasePermission):
    """
    Allows full management access to School Admin and Principal.
    Allows Teachers to create and manage their own authored events.
    Denies access to all other roles.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return (
            is_school_admin_user(user)
            or is_principal_user(user)
            or is_teacher_user(user)
        )

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if is_school_admin_user(user) or is_principal_user(user):
            return True
        if is_teacher_user(user):
            return obj.author == user
        return False
