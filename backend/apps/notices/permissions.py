from rest_framework.permissions import BasePermission


def is_school_admin_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name__in=['School Admin', 'Admin']).exists()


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
    if staff and staff.is_active and staff.category and getattr(staff.category, 'is_teaching', False):
        return True
    return False


class IsSchoolAdmin(BasePermission):
    message = "School Admin privileges required."

    def has_permission(self, request, view):
        return is_school_admin_user(request.user)


class IsPrincipal(BasePermission):
    message = "Principal privileges required."

    def has_permission(self, request, view):
        return is_principal_user(request.user)


class IsSchoolAdminOrPrincipal(BasePermission):
    message = "School Admin or Principal privileges required."

    def has_permission(self, request, view):
        return is_school_admin_user(request.user) or is_principal_user(request.user)


class IsNoticePublisher(BasePermission):
    """
    Grants access to Admin, Principal, or Teacher to access the management endpoints.
    Enforces object-level scoping for Teachers (only own authored notices).
    """
    message = "Notice publisher privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return is_school_admin_user(user) or is_principal_user(user) or is_teacher_user(user)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if is_school_admin_user(user) or is_principal_user(user):
            return True
        if is_teacher_user(user):
            # Notice or NoticeAttachment
            notice = obj if hasattr(obj, 'author') else getattr(obj, 'notice', None)
            return notice and notice.author_id == user.id
        return False
