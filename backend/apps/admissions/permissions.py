from rest_framework.permissions import BasePermission


class IsSchoolAdmin(BasePermission):
    """
    Allows access strictly to authenticated users belonging to
    the 'School Admin' or legacy 'Admin' Django Group.
    Super Admin users are restricted to Django Admin (/admin/) and
    denied access to the React ERP application APIs.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False

        if getattr(request.user, 'is_superuser', False):
            return False

        return request.user.groups.filter(name__in=['School Admin', 'Admin']).exists()
