from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSchoolAdmin(BasePermission):
    """
    Grants access only to School Admin users.
    Used for sensitive operations: configuring borrowing rules, designating Librarians.
    """
    message = "School Administrator privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin']).exists()


class IsLibrarianOrSchoolAdmin(BasePermission):
    """
    Grants access to School Admins or designated Librarians.
    """
    message = "Librarian or School Administrator privileges required."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin', 'Librarian']).exists()


class IsLibrarianOrReadOnly(BasePermission):
    """
    Allows safe read operations (GET, HEAD, OPTIONS) to all authenticated application users
    (e.g. browsing the book catalogue), but restricts write operations to Librarians and Admins.
    """
    message = "Librarian privileges required to modify library records."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if request.method in SAFE_METHODS:
            return True
        if user.is_superuser:
            return True
        return user.groups.filter(name__in=['School Admin', 'Admin', 'Librarian']).exists()


class IsLibraryBorrower(BasePermission):
    """
    Enforces that a borrower user can only access their own records.
    """
    message = "You are only permitted to access your own library records."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.groups.filter(name__in=['School Admin', 'Admin', 'Librarian']).exists() or user.is_superuser:
            return True

        # Check if obj is a loan, reservation, fine, or notification
        if hasattr(obj, 'student') and obj.student and obj.student.user_id == user.id:
            return True
        if hasattr(obj, 'staff') and obj.staff and obj.staff.user_id == user.id:
            return True
        if hasattr(obj, 'user_id') and obj.user_id == user.id:
            return True
        return False
