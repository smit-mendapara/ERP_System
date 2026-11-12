from rest_framework.permissions import BasePermission
from accounts.permissions import IsSchoolAdmin


class IsSchoolAdminOrClassTeacher(BasePermission):
    """
    Grants access to:
    1. School Admin (full access across all classes and sections).
    2. Class Teacher (restricted strictly to their assigned section).
    Excludes Super Admin (reserved for Django admin) and unauthorized users.
    """
    message = "You do not have permission to manage attendance for this section."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active or user.is_superuser:
            return False

        # School Admin has full access
        if user.groups.filter(name__in=['School Admin', 'Admin']).exists():
            return True

        # Check if user is linked to a staff record
        staff = getattr(user, 'staff_profile', None) or getattr(user, 'staff', None)
        if staff:
            from staff.models import ClassTeacherAssignment
            # If the view specifies a section_id via query_params or request.data
            section_id = (
                request.query_params.get('section') or
                request.query_params.get('section_id') or
                (request.data.get('section') if hasattr(request, 'data') and isinstance(request.data, dict) else None)
            )
            if section_id:
                return ClassTeacherAssignment.objects.filter(
                    section_id=section_id,
                    teacher=staff
                ).exists()

            # For general listing, check if they are a class teacher for at least one section
            return ClassTeacherAssignment.objects.filter(teacher=staff).exists()

        return False

