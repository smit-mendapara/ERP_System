import datetime
from django.db.models import Q, F
from django.utils import timezone

from academics.models import AcademicYear
from staff.models import Staff
from .models import (
    LeaveType,
    StaffLeaveAllocation,
    LeaveApplication,
    LeaveLedgerEntry,
)
from .services import get_staff_leave_balance


def list_leave_types(*, is_active=None):
    """List leave types with optional active status filtering."""
    qs = LeaveType.objects.all().order_by('name')
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def get_leave_type_by_id(leave_type_id):
    """Retrieve single leave type by UUID."""
    return LeaveType.objects.get(id=leave_type_id)


def list_staff_allocations(*, staff_id=None, academic_year_id=None, leave_type_id=None):
    """List staff leave allocations with filters."""
    qs = StaffLeaveAllocation.objects.select_related(
        'staff', 'leave_type', 'academic_year', 'created_by', 'updated_by'
    ).order_by('academic_year', 'staff__full_name', 'leave_type__name')

    if staff_id:
        qs = qs.filter(staff_id=staff_id)
    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if leave_type_id:
        qs = qs.filter(leave_type_id=leave_type_id)

    return qs


def list_leave_applications(
    *,
    staff_id=None,
    academic_year_id=None,
    leave_type_id=None,
    status=None,
    start_date=None,
    end_date=None,
    month=None,
    search=None
):
    """
    List leave applications with comprehensive filters, search, and ordering.
    """
    qs = LeaveApplication.objects.select_related(
        'staff', 'staff__department', 'staff__designation',
        'leave_type', 'academic_year', 'decided_by', 'cancellation_decided_by'
    ).order_by('-submitted_at')

    if staff_id:
        qs = qs.filter(staff_id=staff_id)
    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if leave_type_id:
        qs = qs.filter(leave_type_id=leave_type_id)
    if status:
        qs = qs.filter(status=status)
    if start_date:
        qs = qs.filter(end_date__gte=start_date)
    if end_date:
        qs = qs.filter(start_date__lte=end_date)
    if month:
        try:
            m = int(month)
            if 1 <= m <= 12:
                qs = qs.filter(
                    Q(start_date__month=m) |
                    Q(end_date__month=m) |
                    Q(
                        start_date__month__lte=m,
                        end_date__month__gte=m,
                        start_date__year=F('end_date__year')
                    ) |
                    Q(
                        start_date__year__lt=F('end_date__year'),
                        start_date__month__lte=m
                    ) |
                    Q(
                        start_date__year__lt=F('end_date__year'),
                        end_date__month__gte=m
                    )
                )
        except (ValueError, TypeError):
            pass
    if search:
        search = search.strip()
        qs = qs.filter(
            Q(staff__full_name__icontains=search) |
            Q(staff__employee_id__icontains=search) |
            Q(reason__icontains=search) |
            Q(leave_type__name__icontains=search)
        )

    return qs


def get_leave_application_by_id(application_id):
    """Retrieve single leave application with related models."""
    return LeaveApplication.objects.select_related(
        'staff', 'staff__department', 'staff__designation',
        'leave_type', 'academic_year', 'decided_by', 'cancellation_decided_by'
    ).get(id=application_id)


def get_staff_leave_balances_summary(staff, academic_year):
    """
    Get balances across all active leave types for a staff member in an academic year.
    """
    leave_types = LeaveType.objects.filter(is_active=True).order_by('name')
    summaries = []
    for lt in leave_types:
        bal = get_staff_leave_balance(staff, lt, academic_year)
        summaries.append(bal)
    return summaries


def get_leave_dashboard_metrics(academic_year):
    """
    Get key performance indicators for the School Admin leave dashboard:
    - Pending applications count
    - Approved this month count
    - Staff currently on leave today
    - Cancellation requests pending
    """
    today = timezone.localdate()
    month_start = today.replace(day=1)

    pending_count = LeaveApplication.objects.filter(
        academic_year=academic_year,
        status=LeaveApplication.Status.PENDING
    ).count()

    cancel_requested_count = LeaveApplication.objects.filter(
        academic_year=academic_year,
        status=LeaveApplication.Status.CANCEL_REQUESTED
    ).count()

    approved_this_month = LeaveApplication.objects.filter(
        academic_year=academic_year,
        status=LeaveApplication.Status.APPROVED,
        decided_at__date__gte=month_start
    ).count()

    on_leave_today_count = LeaveApplication.objects.filter(
        academic_year=academic_year,
        status=LeaveApplication.Status.APPROVED,
        start_date__lte=today,
        end_date__gte=today
    ).count()

    return {
        "pending_applications": pending_count,
        "cancel_requested_applications": cancel_requested_count,
        "approved_this_month": approved_this_month,
        "on_leave_today": on_leave_today_count,
    }

