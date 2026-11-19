from rest_framework.permissions import BasePermission


class IsStrictSchoolAdmin(BasePermission):
    """
    Grants access EXCLUSIVELY to active users in the 'School Admin' (or legacy 'Admin') Django Group.
    Strictly denies:
    - Super Admins (is_superuser=True), who are restricted to Django Admin (/admin/)
    - Principals
    - Teachers
    - Other staff members
    - Parents
    - Students
    - Unauthenticated or inactive users
    """
    message = "Activity Logs are confidential and accessible exclusively to School Administrators."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False

        # Super Admin accounts are restricted to Django Admin (/admin/) and denied React ERP audit logs
        if user.is_superuser:
            return False

        # Strictly verify membership in the 'School Admin' or legacy 'Admin' Group
        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()
