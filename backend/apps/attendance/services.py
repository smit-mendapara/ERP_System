import datetime
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import (
    StudentAttendance,
    StudentAttendanceCorrection,
    StaffAttendance,
    StaffAttendanceCorrection,
)
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity


def is_school_working_day(target_date):
    """
    Check if a given calendar date is configured as an active school working day.
    A date is a working day if:
    1. It is not an active declared holiday.
    2. Its day of week is configured as a working day in WorkingDay settings.
    """
    from holidays.selectors import get_active_holiday_for_date
    if get_active_holiday_for_date(target_date) is not None:
        return False

    from school_settings.models import WorkingDay

    weekday_num = target_date.weekday()
    working_day_obj = WorkingDay.objects.filter(day=weekday_num).first()
    if working_day_obj is not None:
        return working_day_obj.is_working_day

    # Default fallback: Mon-Fri working, Sat-Sun non-working
    return weekday_num < 5


def validate_attendance_date(target_date, *, user=None, is_override=False, override_reason=""):
    """
    Validate that target date is not in the future and conforms to holiday & working-day policies.
    Enforces that:
    - Active holidays block attendance by default.
    - Only School Admin can override a holiday restriction (with a mandatory reason).
    - Class Teachers CANNOT bypass holiday restrictions.
    - Weekly non-working days require override and reason.
    """
    today = timezone.localdate()
    if target_date > today:
        raise ValidationError({"date": "Cannot mark attendance for a future date."})

    # 1. Check for Active Declared Holiday
    from holidays.selectors import get_active_holiday_for_date
    active_holiday = get_active_holiday_for_date(target_date)
    if active_holiday is not None:
        is_admin = False
        if user and user.is_authenticated and user.groups.filter(name__in=['School Admin', 'Admin']).exists():
            is_admin = True

        if not is_admin:
            raise ValidationError({
                "holiday": True,
                "holiday_name": active_holiday.name,
                "detail": f"{target_date} is a declared school holiday ({active_holiday.name}). Attendance cannot be recorded by teachers."
            })

        if not is_override:
            raise ValidationError({
                "holiday": True,
                "holiday_name": active_holiday.name,
                "detail": f"{target_date} is a declared school holiday ({active_holiday.name}). An administrative override and justification reason are required to record attendance."
            })

        if not (override_reason or "").strip():
            raise ValidationError({"override_reason": "An override reason must be provided when recording attendance on a holiday."})

        return  # Administrative holiday override granted

    # 2. Check for Weekly Non-Working Day
    is_working = is_school_working_day(target_date)
    if not is_working:
        if not is_override:
            day_name = target_date.strftime("%A")
            raise ValidationError({
                "non_working_day": True,
                "detail": f"{day_name} ({target_date}) is configured as a non-working day. An explicit override and justification reason are required to record attendance."
            })
        if not (override_reason or "").strip():
            raise ValidationError({"override_reason": "An override reason must be provided when recording attendance on a non-working day."})


@transaction.atomic
def record_student_attendance_bulk(
    *,
    academic_year_id,
    academic_class_id,
    section_id,
    attendance_date,
    records,
    user,
    is_override=False,
    override_reason=""
):
    """
    Bulk submit or correct student attendance for an entire section cohort.
    Atomically creates new records or updates existing ones with audit corrections.
    """
    from academics.models import AcademicYear, AcademicClass, Section
    from students.models import Student, StudentEnrolment

    if isinstance(attendance_date, str):
        attendance_date = datetime.date.fromisoformat(attendance_date)

    validate_attendance_date(attendance_date, user=user, is_override=is_override, override_reason=override_reason)

    try:
        academic_year = AcademicYear.objects.get(id=academic_year_id)
        academic_class = AcademicClass.objects.get(id=academic_class_id)
        section = Section.objects.get(id=section_id)
    except (AcademicYear.DoesNotExist, AcademicClass.DoesNotExist, Section.DoesNotExist) as e:
        raise ValidationError(f"Invalid academic structure reference: {str(e)}")

    if section.academic_class_id != academic_class.id:
        raise ValidationError({"section": "Section does not belong to the selected class."})
    if academic_class.academic_year_id != academic_year.id:
        raise ValidationError({"academic_class": "Class does not belong to the selected academic year."})

    # Fetch active student enrolments for this section and academic year
    active_enrolments = StudentEnrolment.objects.filter(
        academic_year=academic_year,
        academic_class=academic_class,
        section=section,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    ).select_related('student')

    active_student_ids = set(active_enrolments.values_list('student_id', flat=True))

    if not records:
        raise ValidationError({"records": "No attendance records provided."})

    # Map existing attendance for this section and date
    existing_records = {
        att.student_id: att
        for att in StudentAttendance.objects.filter(
            section=section,
            date=attendance_date
        )
    }

    processed_records = []
    corrections_to_create = []

    for item in records:
        student_id = item.get('student') or item.get('student_id')
        if not student_id:
            raise ValidationError({"records": "Each record must have a student ID."})

        # Ensure student is actively enrolled
        try:
            import uuid
            student_uuid = uuid.UUID(str(student_id))
        except (ValueError, TypeError):
            raise ValidationError({"records": f"Invalid student UUID: {student_id}"})

        if student_uuid not in active_student_ids:
            raise ValidationError({"records": f"Student {student_id} is not actively enrolled in section {section.name} for this academic year."})

        status = item.get('status', StudentAttendance.StatusChoices.PRESENT)
        if status not in [StudentAttendance.StatusChoices.PRESENT, StudentAttendance.StatusChoices.ABSENT]:
            raise ValidationError({"status": f"Invalid student attendance status '{status}'. Must be PRESENT or ABSENT."})

        remarks = (item.get('remarks') or "").strip()

        if student_uuid in existing_records:
            existing = existing_records[student_uuid]
            if existing.status != status:
                # Log correction
                corrections_to_create.append(
                    StudentAttendanceCorrection(
                        attendance=existing,
                        previous_status=existing.status,
                        new_status=status,
                        reason=remarks or "Bulk update correction",
                        changed_by=user
                    )
                )
                existing.status = status
            existing.remarks = remarks
            existing.updated_by = user
            existing.is_override = is_override
            existing.override_reason = override_reason if is_override else ""
            existing.academic_year = academic_year
            existing.academic_class = academic_class
            existing.full_clean()
            existing.save()
            processed_records.append(existing)
        else:
            new_record = StudentAttendance(
                student_id=student_uuid,
                academic_year=academic_year,
                academic_class=academic_class,
                section=section,
                date=attendance_date,
                status=status,
                remarks=remarks,
                is_override=is_override,
                override_reason=override_reason if is_override else "",
                created_by=user,
                updated_by=user
            )
            new_record.full_clean()
            new_record.save()
            processed_records.append(new_record)

    if corrections_to_create:
        StudentAttendanceCorrection.objects.bulk_create(corrections_to_create)

    res = {
        "date": attendance_date,
        "section_id": section.id,
        "section_name": section.name,
        "class_name": academic_class.class_grade.name,
        "total_submitted": len(processed_records),
        "present_count": sum(1 for r in processed_records if r.status == StudentAttendance.StatusChoices.PRESENT),
        "absent_count": sum(1 for r in processed_records if r.status == StudentAttendance.StatusChoices.ABSENT),
    }

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ATTENDANCE,
        entity_type='StudentAttendance',
        entity_display=f"{academic_class.class_grade.name} - {section.name} ({attendance_date})",
        description=f"Recorded attendance for {len(processed_records)} students in {academic_class.class_grade.name} - {section.name} on {attendance_date}.",
        metadata={
            'date': str(attendance_date),
            'section_id': str(section.id),
            'present_count': res['present_count'],
            'absent_count': res['absent_count'],
            'is_override': is_override,
            'override_reason': override_reason if is_override else ""
        }
    )

    return res


@transaction.atomic
def correct_student_attendance(*, attendance_id, new_status, reason, user):
    """
    Manually correct an individual student's attendance record with audit logging.
    """
    if new_status not in [StudentAttendance.StatusChoices.PRESENT, StudentAttendance.StatusChoices.ABSENT]:
        raise ValidationError({"new_status": "Status must be PRESENT or ABSENT."})

    try:
        attendance = StudentAttendance.objects.select_for_update().select_related('student').get(id=attendance_id)
    except StudentAttendance.DoesNotExist:
        raise ValidationError("Attendance record not found.")

    if attendance.status != new_status:
        old_status = attendance.status
        StudentAttendanceCorrection.objects.create(
            attendance=attendance,
            previous_status=old_status,
            new_status=new_status,
            reason=(reason or "").strip(),
            changed_by=user
        )
        attendance.status = new_status
        attendance.updated_by = user
        attendance.full_clean()
        attendance.save()

        student_name = attendance.student.full_name
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ATTENDANCE,
            entity_type='StudentAttendanceCorrection',
            entity_id=str(attendance.id),
            entity_display=f"{student_name} ({attendance.date})",
            description=f"Corrected attendance for student {student_name} on {attendance.date}: {old_status} -> {new_status}. Reason: {reason}.",
            changes={'status': {'old': old_status, 'new': new_status}},
            metadata={'reason': (reason or "").strip(), 'date': str(attendance.date)}
        )

    return attendance


@transaction.atomic
def record_staff_attendance_bulk(
    *,
    attendance_date,
    records,
    user,
    is_override=False,
    override_reason=""
):
    """
    Bulk submit or correct attendance for active staff members.
    Atomically updates existing records or creates new ones with audit logging.
    """
    from staff.models import Staff

    if isinstance(attendance_date, str):
        attendance_date = datetime.date.fromisoformat(attendance_date)

    validate_attendance_date(attendance_date, user=user, is_override=is_override, override_reason=override_reason)

    if not records:
        raise ValidationError({"records": "No staff attendance records provided."})

    # Fetch active staff members
    active_staff_qs = Staff.objects.filter(employment_status=Staff.EmploymentStatus.ACTIVE)
    active_staff_ids = set(active_staff_qs.values_list('id', flat=True))

    existing_records = {
        att.staff_id: att
        for att in StaffAttendance.objects.filter(date=attendance_date)
    }

    processed_records = []
    corrections_to_create = []

    valid_statuses = [
        StaffAttendance.StatusChoices.PRESENT,
        StaffAttendance.StatusChoices.ABSENT,
        StaffAttendance.StatusChoices.HALF_DAY,
        StaffAttendance.StatusChoices.ON_LEAVE,
    ]

    for item in records:
        staff_id = item.get('staff') or item.get('staff_id')
        if not staff_id:
            raise ValidationError({"records": "Each record must have a staff ID."})

        import uuid
        try:
            staff_uuid = uuid.UUID(str(staff_id))
        except (ValueError, TypeError):
            raise ValidationError({"records": f"Invalid staff UUID: {staff_id}"})

        if staff_uuid not in active_staff_ids:
            raise ValidationError({"records": f"Staff member {staff_id} is not an active employee."})

        status = item.get('status', StaffAttendance.StatusChoices.PRESENT)
        if status not in valid_statuses:
            raise ValidationError({"status": f"Invalid staff attendance status '{status}'."})

        remarks = (item.get('remarks') or "").strip()

        if staff_uuid in existing_records:
            existing = existing_records[staff_uuid]
            if existing.status != status:
                corrections_to_create.append(
                    StaffAttendanceCorrection(
                        attendance=existing,
                        previous_status=existing.status,
                        new_status=status,
                        reason=remarks or "Bulk update correction",
                        changed_by=user
                    )
                )
                existing.status = status
            existing.remarks = remarks
            existing.updated_by = user
            existing.is_override = is_override
            existing.override_reason = override_reason if is_override else ""
            existing.full_clean()
            existing.save()
            processed_records.append(existing)
        else:
            new_record = StaffAttendance(
                staff_id=staff_uuid,
                date=attendance_date,
                status=status,
                remarks=remarks,
                is_override=is_override,
                override_reason=override_reason if is_override else "",
                created_by=user,
                updated_by=user
            )
            new_record.full_clean()
            new_record.save()
            processed_records.append(new_record)

    if corrections_to_create:
        StaffAttendanceCorrection.objects.bulk_create(corrections_to_create)

    res = {
        "date": attendance_date,
        "total_submitted": len(processed_records),
        "present_count": sum(1 for r in processed_records if r.status == StaffAttendance.StatusChoices.PRESENT),
        "absent_count": sum(1 for r in processed_records if r.status == StaffAttendance.StatusChoices.ABSENT),
        "half_day_count": sum(1 for r in processed_records if r.status == StaffAttendance.StatusChoices.HALF_DAY),
        "on_leave_count": sum(1 for r in processed_records if r.status == StaffAttendance.StatusChoices.ON_LEAVE),
    }

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ATTENDANCE,
        entity_type='StaffAttendance',
        entity_display=f"Staff Attendance ({attendance_date})",
        description=f"Recorded attendance for {len(processed_records)} staff members on {attendance_date}.",
        metadata={
            'date': str(attendance_date),
            'present_count': res['present_count'],
            'absent_count': res['absent_count'],
            'half_day_count': res['half_day_count'],
            'on_leave_count': res['on_leave_count'],
            'is_override': is_override,
            'override_reason': override_reason if is_override else ""
        }
    )

    return res


@transaction.atomic
def correct_staff_attendance(*, attendance_id, new_status, reason, user):
    """
    Manually correct an individual staff member's attendance record with audit logging.
    """
    valid_statuses = [
        StaffAttendance.StatusChoices.PRESENT,
        StaffAttendance.StatusChoices.ABSENT,
        StaffAttendance.StatusChoices.HALF_DAY,
        StaffAttendance.StatusChoices.ON_LEAVE,
    ]
    if new_status not in valid_statuses:
        raise ValidationError({"new_status": f"Invalid status '{new_status}'."})

    try:
        attendance = StaffAttendance.objects.select_for_update().select_related('staff').get(id=attendance_id)
    except StaffAttendance.DoesNotExist:
        raise ValidationError("Staff attendance record not found.")

    if attendance.status != new_status:
        old_status = attendance.status
        StaffAttendanceCorrection.objects.create(
            attendance=attendance,
            previous_status=old_status,
            new_status=new_status,
            reason=(reason or "").strip(),
            changed_by=user
        )
        attendance.status = new_status
        attendance.updated_by = user
        attendance.full_clean()
        attendance.save()

        staff_name = attendance.staff.full_name
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.ATTENDANCE,
            entity_type='StaffAttendanceCorrection',
            entity_id=str(attendance.id),
            entity_display=f"{staff_name} ({attendance.date})",
            description=f"Corrected attendance for staff member {staff_name} on {attendance.date}: {old_status} -> {new_status}. Reason: {reason}.",
            changes={'status': {'old': old_status, 'new': new_status}},
            metadata={'reason': (reason or "").strip(), 'date': str(attendance.date)}
        )

    return attendance

