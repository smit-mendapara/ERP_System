import datetime
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from academics.models import AcademicYear
from attendance.models import StaffAttendance, StaffAttendanceCorrection
from attendance.services import is_school_working_day
from holidays.selectors import get_active_holiday_for_date
from staff.models import Staff
from .models import (
    LeaveType,
    StaffLeaveAllocation,
    LeaveApplication,
    LeaveLedgerEntry,
)
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity


class AttendanceConflictError(Exception):
    """Raised when attendance records exist for leave dates and admin confirmation is required."""
    def __init__(self, message, conflict_info):
        super().__init__(message)
        self.message = message
        self.conflict_info = conflict_info


def ensure_default_leave_types():
    """Seed standard configurable leave types if they don't already exist."""
    defaults = [
        {
            "name": "Casual Leave",
            "code": "CASUAL",
            "description": "Short-notice personal and recreational leave.",
            "is_paid": True,
            "annual_quota": Decimal('12.0'),
            "is_carry_forward_enabled": False,
            "max_carry_forward_days": Decimal('0.0'),
            "is_half_day_allowed": True,
            "is_document_required": False,
        },
        {
            "name": "Sick Leave",
            "code": "SICK",
            "description": "Leave for medical recovery and medical appointments.",
            "is_paid": True,
            "annual_quota": Decimal('10.0'),
            "is_carry_forward_enabled": False,
            "max_carry_forward_days": Decimal('0.0'),
            "is_half_day_allowed": True,
            "is_document_required": False,
        },
        {
            "name": "Earned Leave",
            "code": "EARNED",
            "description": "Annual accrued privilege leave eligible for carry-forward.",
            "is_paid": True,
            "annual_quota": Decimal('15.0'),
            "is_carry_forward_enabled": True,
            "max_carry_forward_days": Decimal('10.0'),
            "is_half_day_allowed": True,
            "is_document_required": False,
        },
        {
            "name": "Maternity Leave",
            "code": "MATERNITY",
            "description": "Statutory maternity leave for female staff members.",
            "is_paid": True,
            "annual_quota": Decimal('180.0'),
            "is_carry_forward_enabled": False,
            "max_carry_forward_days": Decimal('0.0'),
            "is_half_day_allowed": False,
            "is_document_required": True,
        },
        {
            "name": "Emergency Leave",
            "code": "EMERGENCY",
            "description": "Compassionate and urgent situational emergency leave.",
            "is_paid": True,
            "annual_quota": Decimal('5.0'),
            "is_carry_forward_enabled": False,
            "max_carry_forward_days": Decimal('0.0'),
            "is_half_day_allowed": True,
            "is_document_required": False,
        },
        {
            "name": "Unpaid Leave",
            "code": "UNPAID",
            "description": "Leave without pay (Loss of Pay) when quota is exhausted or unexcused.",
            "is_paid": False,
            "annual_quota": Decimal('0.0'),
            "is_carry_forward_enabled": False,
            "max_carry_forward_days": Decimal('0.0'),
            "is_half_day_allowed": True,
            "is_document_required": False,
        },
    ]

    for item in defaults:
        LeaveType.objects.get_or_create(
            code=item["code"],
            defaults=item
        )


def calculate_chargeable_leave_days(start_date, end_date, *, is_half_day=False):
    """
    Calculate chargeable leave days between start_date and end_date.
    Excludes weekly non-working days (WorkingDay settings) and active school holidays (Holiday Master).
    Half-day counts as 0.5 day (allowed only for single-day range).
    """
    if end_date < start_date:
        raise ValidationError({"end_date": "End date cannot be earlier than start date."})

    if is_half_day and start_date != end_date:
        raise ValidationError({"is_half_day": "Half-day leave must be applied for a single day."})

    working_days = []
    excluded_days = []

    curr = start_date
    while curr <= end_date:
        # Check Holiday first
        holiday = get_active_holiday_for_date(curr)
        if holiday:
            excluded_days.append({
                "date": str(curr),
                "reason": f"Declared Holiday: {holiday.name}"
            })
        elif not is_school_working_day(curr):
            weekday_name = curr.strftime("%A")
            excluded_days.append({
                "date": str(curr),
                "reason": f"Weekly Non-Working Day: {weekday_name}"
            })
        else:
            working_days.append(curr)

        curr += datetime.timedelta(days=1)

    if not working_days:
        chargeable = Decimal('0.0')
    elif is_half_day:
        chargeable = Decimal('0.5')
    else:
        chargeable = Decimal(str(len(working_days)))

    return {
        "chargeable_days": chargeable,
        "working_days_count": len(working_days),
        "total_days_in_range": (end_date - start_date).days + 1,
        "working_dates": [str(d) for d in working_days],
        "excluded_dates": excluded_days,
    }


def get_or_create_staff_allocation(staff, leave_type, academic_year, *, user=None):
    """
    Retrieve or initialize the StaffLeaveAllocation for a staff member, leave type, and academic year.
    Initializes from LeaveType.annual_quota if no explicit record exists yet.
    """
    alloc, created = StaffLeaveAllocation.objects.get_or_create(
        staff=staff,
        leave_type=leave_type,
        academic_year=academic_year,
        defaults={
            "allocated_days": leave_type.annual_quota,
            "carried_forward_days": Decimal('0.0'),
            "created_by": user,
            "updated_by": user,
        }
    )
    if created and leave_type.annual_quota > Decimal('0.0'):
        LeaveLedgerEntry.objects.create(
            staff=staff,
            leave_type=leave_type,
            academic_year=academic_year,
            entry_type=LeaveLedgerEntry.EntryType.ALLOCATION,
            days=leave_type.annual_quota,
            notes=f"Initial automatic annual allocation for {academic_year.name}.",
            created_by=user
        )
    return alloc


def get_staff_leave_balance(staff, leave_type, academic_year):
    """
    Calculate leave balance for a staff member, leave type, and academic year:
    - Allocated days
    - Carried forward days
    - Approved used days
    - Pending requested days
    - Remaining balance
    """
    alloc = StaffLeaveAllocation.objects.filter(
        staff=staff,
        leave_type=leave_type,
        academic_year=academic_year
    ).first()

    allocated = alloc.allocated_days if alloc else (leave_type.annual_quota if leave_type.is_paid else Decimal('0.0'))
    carried_forward = alloc.carried_forward_days if alloc else Decimal('0.0')
    total_credited = allocated + carried_forward

    # Sum approved days from ledger debits
    approved_sum = Decimal('0.0')
    ledger_debits = LeaveLedgerEntry.objects.filter(
        staff=staff,
        leave_type=leave_type,
        academic_year=academic_year,
        entry_type__in=[LeaveLedgerEntry.EntryType.DEBIT, LeaveLedgerEntry.EntryType.CREDIT_REVERSAL]
    )
    for entry in ledger_debits:
        # Debits are negative, reversals positive
        approved_sum += (-entry.days)

    # Pending applications
    pending_apps = LeaveApplication.objects.filter(
        staff=staff,
        leave_type=leave_type,
        academic_year=academic_year,
        status=LeaveApplication.Status.PENDING
    )
    pending_sum = sum((app.applied_days for app in pending_apps), Decimal('0.0'))

    remaining = total_credited - approved_sum if leave_type.is_paid else Decimal('0.0')

    return {
        "staff_id": str(staff.id),
        "leave_type_id": str(leave_type.id),
        "leave_type_name": leave_type.name,
        "leave_type_code": leave_type.code,
        "is_paid": leave_type.is_paid,
        "academic_year_id": str(academic_year.id),
        "academic_year_name": academic_year.name,
        "allocated_days": allocated,
        "carried_forward_days": carried_forward,
        "total_credited_days": total_credited,
        "approved_days": approved_sum,
        "pending_days": pending_sum,
        "remaining_balance": remaining,
    }


def check_application_overlaps(staff, start_date, end_date, *, is_half_day=False, half_day_period="", exclude_app_id=None):
    """
    Ensure staff has no overlapping pending, approved, or cancel-requested leave applications.
    Handles half-day overlaps: distinct morning vs afternoon half-days on the same date are permitted.
    """
    overlapping = LeaveApplication.objects.filter(
        staff=staff,
        status__in=[
            LeaveApplication.Status.PENDING,
            LeaveApplication.Status.APPROVED,
            LeaveApplication.Status.CANCEL_REQUESTED,
        ],
        start_date__lte=end_date,
        end_date__gte=start_date
    )
    if exclude_app_id:
        overlapping = overlapping.exclude(id=exclude_app_id)

    for app in overlapping:
        # Check if both are single-day half-day on the exact same date with different periods
        if (
            is_half_day and app.is_half_day
            and start_date == end_date == app.start_date == app.end_date
            and half_day_period and app.half_day_period
            and half_day_period != app.half_day_period
        ):
            # One is morning, one is afternoon on the same date - allowed!
            continue

        raise ValidationError({
            "overlap": f"Overlaps with an existing {app.get_status_display().lower()} application ({app.leave_type.name}: {app.start_date} to {app.end_date})."
        })


def check_attendance_conflicts_for_leave(staff, working_dates):
    """
    Check if any existing staff attendance records exist for the dates where leave will take effect.
    Returns list of conflicting dates and existing statuses.
    """
    if not working_dates:
        return {"has_conflicts": False, "conflicts": []}

    existing = StaffAttendance.objects.filter(
        staff=staff,
        date__in=working_dates
    ).select_related('staff')

    conflicts = []
    for att in existing:
        conflicts.append({
            "attendance_id": str(att.id),
            "date": str(att.date),
            "current_status": att.status,
            "status_display": att.get_status_display(),
            "remarks": att.remarks,
        })

    return {
        "has_conflicts": len(conflicts) > 0,
        "conflict_count": len(conflicts),
        "conflicts": conflicts
    }


@transaction.atomic
def create_leave_application(
    *,
    staff,
    leave_type,
    academic_year,
    start_date,
    end_date,
    reason,
    is_half_day=False,
    half_day_period="",
    past_date_explanation="",
    document=None,
    document_name="",
    user=None,
):
    """
    Create a new LeaveApplication after comprehensive validation.
    """
    # 1. Staff Profile & Linked User Validation
    if not staff.user or not staff.user.is_active:
        raise ValidationError("Only staff members with an active linked user account can submit leave applications.")

    if staff.employment_status != Staff.EmploymentStatus.ACTIVE:
        raise ValidationError(f"Cannot submit leave application for staff with employment status '{staff.get_employment_status_display()}'.")

    # 2. Date Validation
    if end_date < start_date:
        raise ValidationError({"end_date": "End date cannot be earlier than start date."})

    today = timezone.localdate()
    if start_date < today and not (past_date_explanation or "").strip():
        raise ValidationError({"past_date_explanation": "An explanation is mandatory for leave applications including past dates."})

    # 3. Half-day validation
    if is_half_day:
        if not leave_type.is_half_day_allowed:
            raise ValidationError({"is_half_day": f"Half-day leave is not permitted for {leave_type.name}."})
        if start_date != end_date:
            raise ValidationError({"is_half_day": "Half-day leave can only be applied for a single day."})
        if not half_day_period:
            raise ValidationError({"half_day_period": "Please select Morning or Afternoon half-day period."})

    # 4. Document requirement validation
    if leave_type.is_document_required and not document:
        raise ValidationError({"document": f"A supporting document is mandatory for {leave_type.name}."})

    # 5. Overlap Prevention
    check_application_overlaps(
        staff,
        start_date,
        end_date,
        is_half_day=is_half_day,
        half_day_period=half_day_period
    )

    # 6. Calculate Chargeable Days
    calc = calculate_chargeable_leave_days(start_date, end_date, is_half_day=is_half_day)
    applied_days = calc["chargeable_days"]

    if applied_days <= Decimal('0.0'):
        raise ValidationError({
            "dates": "The selected date range contains only non-working days / declared school holidays. No chargeable leave days."
        })

    # 7. Balance check (for paid leave)
    if leave_type.is_paid:
        balance_info = get_staff_leave_balance(staff, leave_type, academic_year)
        remaining = balance_info["remaining_balance"]
        if applied_days > remaining:
            raise ValidationError({
                "balance": f"Insufficient leave balance. You have {remaining} day(s) remaining for {leave_type.name}, but requested {applied_days} day(s)."
            })

    # Create application
    app = LeaveApplication(
        staff=staff,
        leave_type=leave_type,
        academic_year=academic_year,
        start_date=start_date,
        end_date=end_date,
        is_half_day=is_half_day,
        half_day_period=half_day_period if is_half_day else "",
        reason=reason.strip(),
        past_date_explanation=past_date_explanation.strip() if start_date < today else "",
        document=document,
        document_name=document_name or (document.name if document else ""),
        applied_days=applied_days,
        status=LeaveApplication.Status.PENDING,
        submitted_at=timezone.now()
    )
    app.save()

    log_activity(
        actor=staff.user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LEAVES,
        entity_type='LeaveApplication',
        entity_id=str(app.id),
        entity_display=f"{staff.full_name} - {leave_type.name} ({app.applied_days}d)",
        description=f"Staff member {staff.full_name} submitted leave application for {app.applied_days} day(s) of {leave_type.name} ({start_date} to {end_date}).",
        metadata={
            'days': float(app.applied_days),
            'start_date': str(start_date),
            'end_date': str(end_date),
            'is_half_day': is_half_day
        }
    )

    return app


@transaction.atomic
def approve_leave_application(
    application_id,
    *,
    decided_by,
    remarks="",
    confirm_attendance_conflicts=False,
    allow_negative_balance=False,
    override_reason=""
):
    """
    Approve a pending leave application.
    Re-validates leave balance, updates ledger with DEBIT transaction, and syncs StaffAttendance to ON_LEAVE.
    """
    application = LeaveApplication.objects.select_for_update().get(id=application_id)

    if application.status != LeaveApplication.Status.PENDING:
        raise ValidationError(f"Cannot approve leave application with current status '{application.get_status_display()}'.")

    # Re-calculate chargeable days & working dates
    calc = calculate_chargeable_leave_days(
        application.start_date,
        application.end_date,
        is_half_day=application.is_half_day
    )
    working_dates = [datetime.date.fromisoformat(d) for d in calc["working_dates"]]
    chargeable_days = calc["chargeable_days"]

    # Re-validate balance for paid leave
    if application.leave_type.is_paid:
        balance_info = get_staff_leave_balance(application.staff, application.leave_type, application.academic_year)
        remaining = balance_info["remaining_balance"]
        if chargeable_days > remaining and not allow_negative_balance:
            raise ValidationError(
                f"Insufficient balance at approval time. Available: {remaining} day(s), required: {chargeable_days} day(s). "
                "School Admin authorization with override reason required to allow negative balance."
            )

    # Check attendance conflicts
    conflicts_info = check_attendance_conflicts_for_leave(application.staff, working_dates)
    if conflicts_info["has_conflicts"] and not confirm_attendance_conflicts:
        raise AttendanceConflictError(
            f"Attendance records already exist for {conflicts_info['conflict_count']} date(s) in this leave period. "
            "Admin confirmation is required to update them to 'On Leave'.",
            conflict_info=conflicts_info
        )

    # Sync attendance records for eligible working dates
    for w_date in working_dates:
        att = StaffAttendance.objects.filter(staff=application.staff, date=w_date).first()
        if att:
            if att.status != StaffAttendance.StatusChoices.ON_LEAVE:
                prev_status = att.status
                att.status = StaffAttendance.StatusChoices.ON_LEAVE
                att.remarks = f"Status updated to On Leave via approved Leave #{str(application.id)[:8]} ({application.leave_type.name})."
                att.updated_by = decided_by
                att.save(update_fields=['status', 'remarks', 'updated_by', 'updated_at'])

                StaffAttendanceCorrection.objects.create(
                    attendance=att,
                    previous_status=prev_status,
                    new_status=StaffAttendance.StatusChoices.ON_LEAVE,
                    reason=f"Approved leave application #{str(application.id)[:8]} ({application.leave_type.name})",
                    changed_by=decided_by
                )
        else:
            StaffAttendance.objects.create(
                staff=application.staff,
                date=w_date,
                status=StaffAttendance.StatusChoices.ON_LEAVE,
                remarks=f"Approved Leave: {application.leave_type.name} (App #{str(application.id)[:8]})",
                created_by=decided_by,
                updated_by=decided_by
            )

    # Record Ledger DEBIT entry (for paid leave)
    if application.leave_type.is_paid:
        LeaveLedgerEntry.objects.create(
            staff=application.staff,
            leave_type=application.leave_type,
            academic_year=application.academic_year,
            application=application,
            entry_type=LeaveLedgerEntry.EntryType.DEBIT,
            days=(-chargeable_days),
            notes=f"Approved leave application #{str(application.id)[:8]} ({remarks})".strip(),
            created_by=decided_by
        )

    # Update application status
    application.applied_days = chargeable_days
    application.status = LeaveApplication.Status.APPROVED
    application.decided_at = timezone.now()
    application.decided_by = decided_by
    application.decision_remarks = remarks.strip()
    application.save()

    log_activity(
        actor=decided_by,
        action=ActionChoices.APPROVE,
        module=ModuleChoices.LEAVES,
        entity_type='LeaveApplication',
        entity_id=str(application.id),
        entity_display=f"{application.staff.full_name} - {application.leave_type.name} ({application.applied_days}d)",
        description=f"Approved leave application for {application.staff.full_name} ({application.applied_days} day(s) of {application.leave_type.name}).",
        changes={'status': {'old': 'Pending', 'new': 'Approved'}},
        metadata={'remarks': remarks}
    )

    return application


@transaction.atomic
def reject_leave_application(application_id, *, decided_by, remarks=""):
    """
    Reject a pending leave application.
    Does not consume leave balance and does not modify attendance.
    """
    application = LeaveApplication.objects.select_for_update().get(id=application_id)

    if application.status != LeaveApplication.Status.PENDING:
        raise ValidationError(f"Cannot reject leave application with current status '{application.get_status_display()}'.")

    application.status = LeaveApplication.Status.REJECTED
    application.decided_at = timezone.now()
    application.decided_by = decided_by
    application.decision_remarks = remarks.strip()
    application.save()

    log_activity(
        actor=decided_by,
        action=ActionChoices.REJECT,
        module=ModuleChoices.LEAVES,
        entity_type='LeaveApplication',
        entity_id=str(application.id),
        entity_display=f"{application.staff.full_name} - {application.leave_type.name}",
        description=f"Rejected leave application for {application.staff.full_name}. Remarks: {remarks}.",
        changes={'status': {'old': 'Pending', 'new': 'Rejected'}},
        metadata={'remarks': remarks}
    )

    return application


@transaction.atomic
def request_leave_cancellation(application_id, *, reason, requested_by):
    """
    Staff member requests cancellation of leave.
    If PENDING: cancelled immediately.
    If APPROVED: changes status to CANCEL_REQUESTED awaiting School Admin approval.
    """
    application = LeaveApplication.objects.select_for_update().get(id=application_id)

    if application.status == LeaveApplication.Status.PENDING:
        application.status = LeaveApplication.Status.CANCELLED
        application.cancellation_reason = reason.strip()
        application.cancellation_requested_at = timezone.now()
        application.cancellation_decided_at = timezone.now()
        application.cancellation_decided_by = requested_by
        application.cancellation_remarks = "Self-cancelled while pending."
        application.save()

        log_activity(
            actor=requested_by,
            action=ActionChoices.CANCEL,
            module=ModuleChoices.LEAVES,
            entity_type='LeaveApplication',
            entity_id=str(application.id),
            entity_display=f"{application.staff.full_name} - {application.leave_type.name}",
            description=f"Self-cancelled pending leave application for {application.staff.full_name}.",
            changes={'status': {'old': 'Pending', 'new': 'Cancelled'}}
        )

        return application

    if application.status == LeaveApplication.Status.APPROVED:
        application.status = LeaveApplication.Status.CANCEL_REQUESTED
        application.cancellation_reason = reason.strip()
        application.cancellation_requested_at = timezone.now()
        application.save()

        log_activity(
            actor=requested_by,
            action=ActionChoices.CANCEL,
            module=ModuleChoices.LEAVES,
            entity_type='LeaveApplication',
            entity_id=str(application.id),
            entity_display=f"{application.staff.full_name} - {application.leave_type.name}",
            description=f"Requested cancellation of approved leave for {application.staff.full_name}. Reason: {reason}.",
            changes={'status': {'old': 'Approved', 'new': 'Cancellation Requested'}},
            metadata={'reason': reason}
        )

        return application

    raise ValidationError(f"Cannot request cancellation for application with status '{application.get_status_display()}'.")


@transaction.atomic
def decide_leave_cancellation(application_id, *, is_approved, decided_by, remarks=""):
    """
    School Admin approves or rejects a cancellation request.
    If approved:
    - Reverses the ledger debit by creating a CREDIT_REVERSAL.
    - Resolves related attendance records: past records log a correction; future records are cleared/reverted.
    """
    application = LeaveApplication.objects.select_for_update().get(id=application_id)

    if application.status != LeaveApplication.Status.CANCEL_REQUESTED:
        raise ValidationError(f"Application is not in 'Cancellation Requested' status (current: {application.get_status_display()}).")

    if not is_approved:
        # Revert back to APPROVED
        application.status = LeaveApplication.Status.APPROVED
        application.cancellation_decided_at = timezone.now()
        application.cancellation_decided_by = decided_by
        application.cancellation_remarks = f"Cancellation request rejected: {remarks}".strip()
        application.save()

        log_activity(
            actor=decided_by,
            action=ActionChoices.REJECT,
            module=ModuleChoices.LEAVES,
            entity_type='LeaveApplication',
            entity_id=str(application.id),
            entity_display=f"{application.staff.full_name} - {application.leave_type.name}",
            description=f"Rejected cancellation request for {application.staff.full_name}.",
            changes={'status': {'old': 'Cancellation Requested', 'new': 'Approved'}},
            metadata={'remarks': remarks}
        )

        return application

    # Approved Cancellation
    # 1. Reverse balance ledger entry if paid
    if application.leave_type.is_paid:
        LeaveLedgerEntry.objects.create(
            staff=application.staff,
            leave_type=application.leave_type,
            academic_year=application.academic_year,
            application=application,
            entry_type=LeaveLedgerEntry.EntryType.CREDIT_REVERSAL,
            days=application.applied_days,
            notes=f"Reversal credit upon leave cancellation #{str(application.id)[:8]} ({remarks})".strip(),
            created_by=decided_by
        )

    # 2. Revert Attendance for affected working dates
    calc = calculate_chargeable_leave_days(
        application.start_date,
        application.end_date,
        is_half_day=application.is_half_day
    )
    working_dates = [datetime.date.fromisoformat(d) for d in calc["working_dates"]]
    today = timezone.localdate()

    for w_date in working_dates:
        att = StaffAttendance.objects.filter(staff=application.staff, date=w_date).first()
        if att and att.status == StaffAttendance.StatusChoices.ON_LEAVE:
            prev_status = att.status
            if w_date >= today:
                # Future or current date: safely delete unsubmitted attendance
                att.delete()
            else:
                # Past date: preserve record, update status with an audit correction
                att.status = StaffAttendance.StatusChoices.ABSENT
                att.remarks = f"Status reverted from On Leave to Absent following leave cancellation #{str(application.id)[:8]}."
                att.updated_by = decided_by
                att.save(update_fields=['status', 'remarks', 'updated_by', 'updated_at'])

                StaffAttendanceCorrection.objects.create(
                    attendance=att,
                    previous_status=prev_status,
                    new_status=StaffAttendance.StatusChoices.ABSENT,
                    reason=f"Leave cancellation approved for application #{str(application.id)[:8]}",
                    changed_by=decided_by
                )

    application.status = LeaveApplication.Status.CANCELLED
    application.cancellation_decided_at = timezone.now()
    application.cancellation_decided_by = decided_by
    application.cancellation_remarks = remarks.strip()
    application.save()

    log_activity(
        actor=decided_by,
        action=ActionChoices.APPROVE,
        module=ModuleChoices.LEAVES,
        entity_type='LeaveApplication',
        entity_id=str(application.id),
        entity_display=f"{application.staff.full_name} - {application.leave_type.name}",
        description=f"Approved cancellation of leave for {application.staff.full_name}.",
        changes={'status': {'old': 'Cancellation Requested', 'new': 'Cancelled'}},
        metadata={'remarks': remarks}
    )

    return application

