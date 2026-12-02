"""
Step 6: Attendance for students (~27,000 rows) and staff (~2,000 rows).
Rules:
- ~90% attendance rate
- Last 90 school days for students
- Last 40 days for staff
- Skip Sundays + seeded holidays
- Last 30 days slightly lower attendance (95% -> 88%)
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()

def seed_attendance(context, staff_ctx, student_ctx, stdout):
    stdout.write("Seeding attendance records for students and staff...")
    ay_curr = context['ay_curr']
    all_students = student_ctx['all_students']
    all_staff = staff_ctx['staff_objects']
    principal_user = User.objects.get(username="principal")

    Holiday = apps.get_model('holidays', 'Holiday')
    StudentAttendance = apps.get_model('attendance', 'StudentAttendance')
    StaffAttendance = apps.get_model('attendance', 'StaffAttendance')
    StudentEnrolment = apps.get_model('students', 'StudentEnrolment')

    # Load holidays for current year
    holidays = list(Holiday.objects.filter(academic_year=ay_curr))
    holiday_dates = set()
    for h in holidays:
        curr_d = h.start_date
        while curr_d <= h.end_date:
            holiday_dates.add(curr_d)
            curr_d += datetime.timedelta(days=1)

    # Calculate last 90 school days ending at 2026-11-20
    end_date = datetime.date(2026, 11, 20)
    school_days = []
    d = end_date
    while len(school_days) < 90 and d >= ay_curr.start_date:
        # Skip Sundays (weekday 6) and holidays
        if d.weekday() != 6 and d not in holiday_dates:
            school_days.append(d)
        d -= datetime.timedelta(days=1)

    school_days.sort() # chronological order
    stdout.write(f"  Generated {len(school_days)} valid school days between {school_days[0]} and {school_days[-1]}.")

    # Map student -> enrolment
    enrolment_map = {
        enr.student_id: enr
        for enr in StudentEnrolment.objects.filter(academic_year=ay_curr).select_related('academic_class', 'section')
    }

    # Student Attendance Generation
    # Realism rule: ~90% present rate; last 30 days slightly lower (95% -> 88%)
    student_attendance_rows = []
    total_days = len(school_days)

    rng = staff_ctx['staff_objects'][0].id # seed proxy

    for day_idx, s_date in enumerate(school_days):
        # Determine attendance target for this day
        if day_idx < total_days - 30:
            present_threshold = 95 # 95% present
        else:
            present_threshold = 88 # 88% present

        for stu in all_students:
            enr = enrolment_map.get(stu.id)
            if not enr:
                continue

            # Deterministic hash for (student_id, date)
            h_val = (stu.id.int + s_date.toordinal() * 37) % 100
            status = 'PRESENT' if h_val < present_threshold else 'ABSENT'

            student_attendance_rows.append(StudentAttendance(
                student=stu,
                academic_year=ay_curr,
                academic_class=enr.academic_class,
                section=enr.section,
                date=s_date,
                status=status,
                remarks="" if status == 'PRESENT' else "Absent without leave",
                is_override=False,
                created_by=principal_user
            ))

    stdout.write(f"  Bulk inserting {len(student_attendance_rows)} student attendance records...")
    with transaction.atomic():
        StudentAttendance.objects.bulk_create(student_attendance_rows, batch_size=2000)

    # Staff Attendance Generation (50 staff x 40 days = 2000 rows)
    staff_days = school_days[-40:]
    staff_attendance_rows = []

    for s_date in staff_days:
        for st in all_staff:
            h_val = (st.id.int + s_date.toordinal() * 19) % 100
            if h_val < 92:
                status = 'PRESENT'
            elif h_val < 96:
                status = 'ON_LEAVE'
            elif h_val < 98:
                status = 'HALF_DAY'
            else:
                status = 'ABSENT'

            staff_attendance_rows.append(StaffAttendance(
                staff=st,
                date=s_date,
                status=status,
                remarks="" if status == 'PRESENT' else status.replace('_', ' ').title(),
                is_override=False,
                created_by=principal_user
            ))

    stdout.write(f"  Bulk inserting {len(staff_attendance_rows)} staff attendance records...")
    with transaction.atomic():
        StaffAttendance.objects.bulk_create(staff_attendance_rows, batch_size=2000)

    stdout.write("Attendance seeding complete.")
