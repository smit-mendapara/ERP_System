from rest_framework.permissions import BasePermission


class IsSchoolAdmin(BasePermission):
    """
    Allows access strictly to authenticated users belonging to
    the 'School Admin' or legacy 'Admin' Django Group.
    Super Admin users are restricted to Django Admin (/admin/) and
    denied access to the React ERP application APIs.
    """
    message = "Promotion Management is accessible exclusively to School Administrators."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False

        if getattr(user, 'is_superuser', False):
            return False

        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()
