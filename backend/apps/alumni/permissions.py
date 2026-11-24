from rest_framework.permissions import BasePermission


class IsSchoolAdmin(BasePermission):
    """
    Grants access only to active School Admin accounts.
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
    Grants access to either School Admin or Principal.
    """
    message = "School Admin or Principal privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()


class IsAlumniUser(BasePermission):
    """
    Grants access to logged-in student user who has an active AlumniProfile.
    """
    message = "Registered Alumni profile required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        student = getattr(user, 'student_profile', None)
        if not student:
            return False
        return hasattr(student, 'alumni_profile') and student.alumni_profile is not None
