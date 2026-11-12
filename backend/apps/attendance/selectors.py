import datetime
from django.db.models import Count, Q
from django.utils import timezone

from .models import (
    StudentAttendance,
    StaffAttendance,
)
from .services import is_school_working_day


def get_student_attendance_sheet(*, academic_year_id, section_id, attendance_date):
    """
    Retrieve attendance sheet for a section on a given date.
    Returns enrolled students with their recorded or default attendance.
    """
    from academics.models import Section
    from students.models import StudentEnrolment

    if isinstance(attendance_date, str):
        attendance_date = datetime.date.fromisoformat(attendance_date)

    section = Section.objects.select_related('academic_class', 'academic_class__class_grade').get(id=section_id)

    # 1. Fetch active students in section
    enrolments = StudentEnrolment.objects.filter(
        academic_year_id=academic_year_id,
        section=section,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    ).select_related('student').order_by('roll_number', 'student__last_name', 'student__first_name')

    # 2. Fetch recorded attendance
    attendances = {
        att.student_id: att
        for att in StudentAttendance.objects.filter(
            section=section,
            date=attendance_date
        ).select_related('created_by', 'updated_by')
    }

    is_submitted = len(attendances) > 0
    is_working = is_school_working_day(attendance_date)

    from holidays.selectors import get_active_holiday_for_date
    active_holiday = get_active_holiday_for_date(attendance_date)
    is_holiday = active_holiday is not None
    holiday_name = active_holiday.name if active_holiday else None

    students_sheet = []
    for enr in enrolments:
        student = enr.student
        rec = attendances.get(student.id)
        students_sheet.append({
            "student_id": str(student.id),
            "admission_number": student.admission_number,
            "full_name": student.full_name,
            "roll_number": enr.roll_number,
            "attendance_id": str(rec.id) if rec else None,
            "status": rec.status if rec else StudentAttendance.StatusChoices.PRESENT,
            "remarks": rec.remarks if rec else "",
            "is_recorded": rec is not None,
            "updated_at": rec.updated_at if rec else None,
            "updated_by": rec.updated_by.get_full_name() or rec.updated_by.username if rec and rec.updated_by else None,
        })

    return {
        "date": attendance_date,
        "is_working_day": is_working,
        "is_holiday": is_holiday,
        "holiday_name": holiday_name,
        "weekday_name": attendance_date.strftime("%A"),
        "academic_year_id": str(academic_year_id),
        "class_id": str(section.academic_class.id),
        "class_name": section.academic_class.class_grade.name,
        "section_id": str(section.id),
        "section_name": section.name,
        "session_status": "SUBMITTED" if is_submitted else "NOT_MARKED",
        "total_enrolled": len(enrolments),
        "present_count": sum(1 for s in students_sheet if s["status"] == StudentAttendance.StatusChoices.PRESENT and s["is_recorded"]),
        "absent_count": sum(1 for s in students_sheet if s["status"] == StudentAttendance.StatusChoices.ABSENT and s["is_recorded"]),
        "students": students_sheet,
    }


def get_staff_attendance_sheet(*, attendance_date, department_id=None):
    """
    Retrieve attendance sheet for active staff on a given date.
    Returns staff members with recorded or default attendance.
    """
    from staff.models import Staff

    if isinstance(attendance_date, str):
        attendance_date = datetime.date.fromisoformat(attendance_date)

    staff_qs = Staff.objects.filter(
        employment_status=Staff.EmploymentStatus.ACTIVE
    ).select_related('category', 'department', 'designation').order_by('full_name')

    if department_id:
        staff_qs = staff_qs.filter(department_id=department_id)

    attendances = {
        att.staff_id: att
        for att in StaffAttendance.objects.filter(
            date=attendance_date
        ).select_related('created_by', 'updated_by')
    }

    is_submitted = len(attendances) > 0
    is_working = is_school_working_day(attendance_date)

    from holidays.selectors import get_active_holiday_for_date
    active_holiday = get_active_holiday_for_date(attendance_date)
    is_holiday = active_holiday is not None
    holiday_name = active_holiday.name if active_holiday else None

    staff_sheet = []
    for member in staff_qs:
        rec = attendances.get(member.id)
        staff_sheet.append({
            "staff_id": str(member.id),
            "employee_id": member.employee_id,
            "full_name": member.full_name,
            "category_name": member.category.name if member.category else "",
            "department_name": member.department.name if member.department else "",
            "designation_name": member.designation.name if member.designation else "",
            "attendance_id": str(rec.id) if rec else None,
            "status": rec.status if rec else StaffAttendance.StatusChoices.PRESENT,
            "remarks": rec.remarks if rec else "",
            "is_recorded": rec is not None,
            "updated_at": rec.updated_at if rec else None,
            "updated_by": rec.updated_by.get_full_name() or rec.updated_by.username if rec and rec.updated_by else None,
        })

    return {
        "date": attendance_date,
        "is_working_day": is_working,
        "is_holiday": is_holiday,
        "holiday_name": holiday_name,
        "weekday_name": attendance_date.strftime("%A"),
        "session_status": "SUBMITTED" if is_submitted else "NOT_MARKED",
        "total_active_staff": len(staff_qs),
        "present_count": sum(1 for s in staff_sheet if s["status"] == StaffAttendance.StatusChoices.PRESENT and s["is_recorded"]),
        "absent_count": sum(1 for s in staff_sheet if s["status"] == StaffAttendance.StatusChoices.ABSENT and s["is_recorded"]),
        "half_day_count": sum(1 for s in staff_sheet if s["status"] == StaffAttendance.StatusChoices.HALF_DAY and s["is_recorded"]),
        "on_leave_count": sum(1 for s in staff_sheet if s["status"] == StaffAttendance.StatusChoices.ON_LEAVE and s["is_recorded"]),
        "staff": staff_sheet,
    }


def get_student_daily_summary(*, academic_year_id, date, class_id=None, section_id=None):
    """
    Summary of student attendance for a specific date across all sections or a filtered subset.
    """
    from academics.models import Section
    from students.models import StudentEnrolment

    if isinstance(date, str):
        date = datetime.date.fromisoformat(date)

    sections_qs = Section.objects.filter(
        academic_class__academic_year_id=academic_year_id
    ).select_related('academic_class', 'academic_class__class_grade').order_by('academic_class__class_grade__name', 'name')

    if class_id:
        sections_qs = sections_qs.filter(academic_class_id=class_id)
    if section_id:
        sections_qs = sections_qs.filter(id=section_id)

    # Group enrolments count by section
    enrolment_counts = {
        item['section_id']: item['count']
        for item in StudentEnrolment.objects.filter(
            academic_year_id=academic_year_id,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        ).values('section_id').annotate(count=Count('id'))
    }

    # Group attendance counts by section
    att_qs = StudentAttendance.objects.filter(
        academic_year_id=academic_year_id,
        date=date
    )
    if class_id:
        att_qs = att_qs.filter(academic_class_id=class_id)
    if section_id:
        att_qs = att_qs.filter(section_id=section_id)

    present_counts = {
        item['section_id']: item['count']
        for item in att_qs.filter(status=StudentAttendance.StatusChoices.PRESENT).values('section_id').annotate(count=Count('id'))
    }
    absent_counts = {
        item['section_id']: item['count']
        for item in att_qs.filter(status=StudentAttendance.StatusChoices.ABSENT).values('section_id').annotate(count=Count('id'))
    }

    section_summaries = []
    total_enrolled = 0
    total_present = 0
    total_absent = 0
    total_not_marked_students = 0
    sections_submitted = 0
    sections_total = sections_qs.count()

    for sec in sections_qs:
        enrolled = enrolment_counts.get(sec.id, 0)
        present = present_counts.get(sec.id, 0)
        absent = absent_counts.get(sec.id, 0)
        marked_total = present + absent
        is_sub = marked_total > 0

        if is_sub:
            sections_submitted += 1
            not_marked = 0
        else:
            not_marked = enrolled

        total_enrolled += enrolled
        total_present += present
        total_absent += absent
        total_not_marked_students += not_marked

        pct = round((present / marked_total) * 100, 1) if marked_total > 0 else None

        section_summaries.append({
            "section_id": str(sec.id),
            "section_name": sec.name,
            "class_id": str(sec.academic_class.id),
            "class_name": sec.academic_class.class_grade.name,
            "status": "SUBMITTED" if is_sub else "NOT_MARKED",
            "enrolled_count": enrolled,
            "present_count": present,
            "absent_count": absent,
            "attendance_percentage": pct,
        })

    overall_marked = total_present + total_absent
    overall_pct = round((total_present / overall_marked) * 100, 1) if overall_marked > 0 else None

    from holidays.selectors import get_active_holiday_for_date
    active_holiday = get_active_holiday_for_date(date)

    return {
        "date": date,
        "is_working_day": is_school_working_day(date),
        "is_holiday": active_holiday is not None,
        "holiday_name": active_holiday.name if active_holiday else None,
        "total_enrolled": total_enrolled,
        "total_present": total_present,
        "total_absent": total_absent,
        "total_not_marked": total_not_marked_students,
        "overall_percentage": overall_pct,
        "sections_total": sections_total,
        "sections_submitted": sections_submitted,
        "sections": section_summaries,
    }


def get_student_history_report(
    *,
    academic_year_id=None,
    class_id=None,
    section_id=None,
    student_id=None,
    start_date=None,
    end_date=None
):
    """
    Generate student attendance statistics over a date range.
    Calculates percentage based strictly on submitted attendance dates.
    """
    from students.models import Student, StudentEnrolment

    qs = StudentAttendance.objects.all().select_related(
        'student',
        'academic_class',
        'academic_class__class_grade',
        'section'
    )

    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if class_id:
        qs = qs.filter(academic_class_id=class_id)
    if section_id:
        qs = qs.filter(section_id=section_id)
    if student_id:
        qs = qs.filter(student_id=student_id)
    if start_date:
        qs = qs.filter(date__gte=start_date)
    if end_date:
        qs = qs.filter(date__lte=end_date)

    # Aggregate by student
    student_stats = {}
    for att in qs.order_by('date'):
        sid = att.student_id
        if sid not in student_stats:
            student_stats[sid] = {
                "student_id": str(sid),
                "admission_number": att.student.admission_number,
                "full_name": att.student.full_name,
                "class_name": att.academic_class.class_grade.name,
                "section_name": att.section.name,
                "total_recorded_days": 0,
                "present_count": 0,
                "absent_count": 0,
                "records": []
            }
        stat = student_stats[sid]
        stat["total_recorded_days"] += 1
        if att.status == StudentAttendance.StatusChoices.PRESENT:
            stat["present_count"] += 1
        elif att.status == StudentAttendance.StatusChoices.ABSENT:
            stat["absent_count"] += 1

        stat["records"].append({
            "date": att.date,
            "status": att.status,
            "remarks": att.remarks,
        })

    results = []
    for stat in student_stats.values():
        rec_days = stat["total_recorded_days"]
        pct = round((stat["present_count"] / rec_days) * 100, 1) if rec_days > 0 else None
        stat["attendance_percentage"] = pct
        results.append(stat)

    return sorted(results, key=lambda x: (x["class_name"], x["section_name"], x["full_name"]))


def get_staff_daily_summary(*, date, department_id=None):
    """
    Summary of staff attendance for a specific date.
    """
    from staff.models import Staff

    if isinstance(date, str):
        date = datetime.date.fromisoformat(date)

    staff_qs = Staff.objects.filter(employment_status=Staff.EmploymentStatus.ACTIVE)
    if department_id:
        staff_qs = staff_qs.filter(department_id=department_id)

    total_active = staff_qs.count()

    att_qs = StaffAttendance.objects.filter(date=date)
    if department_id:
        att_qs = att_qs.filter(staff__department_id=department_id)

    counts = {
        item['status']: item['count']
        for item in att_qs.values('status').annotate(count=Count('id'))
    }

    present = counts.get(StaffAttendance.StatusChoices.PRESENT, 0)
    absent = counts.get(StaffAttendance.StatusChoices.ABSENT, 0)
    half_day = counts.get(StaffAttendance.StatusChoices.HALF_DAY, 0)
    on_leave = counts.get(StaffAttendance.StatusChoices.ON_LEAVE, 0)
    total_marked = present + absent + half_day + on_leave
    not_marked = max(0, total_active - total_marked)

    pct = round(((present + 0.5 * half_day) / total_marked) * 100, 1) if total_marked > 0 else None

    from holidays.selectors import get_active_holiday_for_date
    active_holiday = get_active_holiday_for_date(date)

    return {
        "date": date,
        "is_working_day": is_school_working_day(date),
        "is_holiday": active_holiday is not None,
        "holiday_name": active_holiday.name if active_holiday else None,
        "total_active_staff": total_active,
        "total_marked": total_marked,
        "present_count": present,
        "absent_count": absent,
        "half_day_count": half_day,
        "on_leave_count": on_leave,
        "not_marked_count": not_marked,
        "attendance_percentage": pct,
        "session_status": "SUBMITTED" if total_marked > 0 else "NOT_MARKED",
    }


def get_staff_history_report(
    *,
    staff_id=None,
    department_id=None,
    start_date=None,
    end_date=None
):
    """
    Generate staff attendance statistics over a date range.
    """
    from staff.models import Staff

    qs = StaffAttendance.objects.all().select_related(
        'staff',
        'staff__department',
        'staff__designation',
        'staff__category'
    )

    if staff_id:
        qs = qs.filter(staff_id=staff_id)
    if department_id:
        qs = qs.filter(staff__department_id=department_id)
    if start_date:
        qs = qs.filter(date__gte=start_date)
    if end_date:
        qs = qs.filter(date__lte=end_date)

    staff_stats = {}
    for att in qs.order_by('date'):
        sid = att.staff_id
        if sid not in staff_stats:
            staff_stats[sid] = {
                "staff_id": str(sid),
                "employee_id": att.staff.employee_id,
                "full_name": att.staff.full_name,
                "department_name": att.staff.department.name if att.staff.department else "",
                "designation_name": att.staff.designation.name if att.staff.designation else "",
                "total_recorded_days": 0,
                "present_count": 0,
                "absent_count": 0,
                "half_day_count": 0,
                "on_leave_count": 0,
                "records": []
            }
        stat = staff_stats[sid]
        stat["total_recorded_days"] += 1
        if att.status == StaffAttendance.StatusChoices.PRESENT:
            stat["present_count"] += 1
        elif att.status == StaffAttendance.StatusChoices.ABSENT:
            stat["absent_count"] += 1
        elif att.status == StaffAttendance.StatusChoices.HALF_DAY:
            stat["half_day_count"] += 1
        elif att.status == StaffAttendance.StatusChoices.ON_LEAVE:
            stat["on_leave_count"] += 1

        stat["records"].append({
            "date": att.date,
            "status": att.status,
            "remarks": att.remarks,
        })

    results = []
    for stat in staff_stats.values():
        rec_days = stat["total_recorded_days"]
        effective_present = stat["present_count"] + (0.5 * stat["half_day_count"])
        pct = round((effective_present / rec_days) * 100, 1) if rec_days > 0 else None
        stat["attendance_percentage"] = pct
        results.append(stat)

    return sorted(results, key=lambda x: (x["department_name"], x["full_name"]))

