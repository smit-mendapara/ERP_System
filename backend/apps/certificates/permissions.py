from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSchoolAdmin(BasePermission):
    """
    Grants access to active School Admins.
    """
    message = "School Admin privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()


class IsPrincipal(BasePermission):
    """
    Grants access to Principal role.
    """
    message = "Principal privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return user.groups.filter(name='Principal').exists()


class IsSchoolAdminOrPrincipal(BasePermission):
    """
    Grants certificate management and issue privileges to School Admin or Principal.
    """
    message = "School Admin or Principal privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()


class IsPortalRequester(BasePermission):
    """
    Grants access to authenticated Student or Parent users for portal operations.
    """
    message = "Active Student or Parent user account required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        is_student = hasattr(user, 'student_profile') and user.student_profile is not None
        is_guardian = hasattr(user, 'guardian_profile') and user.guardian_profile is not None
        return is_student or is_guardian
