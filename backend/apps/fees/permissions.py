from rest_framework.permissions import BasePermission, SAFE_METHODS


def is_school_admin(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return bool(
        user.is_superuser
        or user.groups.filter(name__in=['School Admin', 'Admin']).exists()
    )


def is_principal(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.groups.filter(name='Principal').exists()


def is_accountant(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.groups.filter(name='Accountant').exists()


def is_parent_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    # Strictly require guardian_profile and disallow pure student users
    guardian = getattr(user, 'guardian_profile', None)
    return bool(guardian is not None)


def is_student_user(user) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    student = getattr(user, 'student_profile', None)
    return bool(student is not None or user.groups.filter(name='Student').exists())


class IsFeeViewer(BasePermission):
    """
    Allows read access to School Admin, Principal, and Accountant.
    Explicitly denies Students, Teachers, Parents, Alumni.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if is_student_user(user):
            return False
        return is_school_admin(user) or is_principal(user) or is_accountant(user)


class IsFeeStructureManager(BasePermission):
    """
    Read for Admin/Principal/Accountant; Write strictly for School Admin.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if request.method in SAFE_METHODS:
            return is_school_admin(user) or is_principal(user) or is_accountant(user)
        return is_school_admin(user)


class IsAdminOrAccountant(BasePermission):
    """
    For Accountant-permitted mutations: manual payments, ledger generation, late fees.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return is_school_admin(user) or is_accountant(user)


class IsFeeAdminOnly(BasePermission):
    """
    Strictly School Admin only: waivers, concessions, invoice cancellation, overrides.
    """
    def has_permission(self, request, view):
        return is_school_admin(request.user)


class IsReceiptViewer(BasePermission):
    """
    Receipts are downloadable by School Admin, Principal, Accountant, or owning Parent.
    Students are explicitly denied (403).
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if is_school_admin(user) or is_principal(user) or is_accountant(user):
            return True
        if is_parent_user(user) and not is_student_user(user):
            return True
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if is_school_admin(user) or is_principal(user) or is_accountant(user):
            return True
        if is_parent_user(user):
            guardian = getattr(user, 'guardian_profile', None)
            if guardian and guardian.family_id:
                return obj.payment.student.family_id == guardian.family_id
        return False


class IsParentPortalOnly(BasePermission):
    """
    Strictly Parent/Guardian only for /api/v1/portal/fees/*.
    Students receive 403 Forbidden.
    """
    message = "Fee portal is restricted to Parent/Guardian accounts only."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if is_student_user(user) and not is_parent_user(user):
            return False
        return is_parent_user(user)
