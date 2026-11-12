from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSuperAdmin(BasePermission):
    """
    Grants access only to Django Super Admin (is_superuser=True).
    Note: Super Admin is strictly reserved for Django Admin and backend ops.
    """
    message = "Super Admin privileges required."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_superuser)


class IsSchoolAdmin(BasePermission):
    """
    Grants access to active School Admin accounts (belonging to 'School Admin' group).
    Excludes superusers (who belong to Django Admin) and unprivileged staff.
    """
    message = "School Admin privileges required to access this resource."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        # School Admin is identified strictly by the 'School Admin' Group (or legacy 'Admin')
        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()


class IsSchoolAdminOrSuperAdmin(BasePermission):
    """
    Grants access to either a School Admin (application) or Super Admin (system oversight).
    Used for core administrative operations (e.g. School Settings, Academic Year activation).
    is_staff=True alone NEVER grants access.
    """
    message = "School Administrator privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()


class IsSchoolAdminOrReadOnly(BasePermission):
    """
    Allows safe read operations (GET, HEAD, OPTIONS) to authenticated application users,
    but restricts state-mutating actions (POST, PUT, PATCH, DELETE) to School Admins
    (or Super Admin for backend management).
    """
    message = "Administrative modification privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if request.method in SAFE_METHODS:
            return True
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()


class IsAuthenticatedApplicationUser(BasePermission):
    """
    Grants access to any authenticated, active application user (School Admin, Teacher, Student, Parent, etc.).
    Explicitly excludes Super Admin accounts from using application user APIs.
    """
    message = "Authenticated application user access required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        # Superuser accounts must use Django Admin, not application APIs
        if user.is_superuser:
            return False
        return True
