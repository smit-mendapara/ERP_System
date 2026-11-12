import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from school_settings.models import WorkingDay
from staff.models import StaffCategory, Department, Designation, Staff, ClassTeacherAssignment
from students.models import Student, StudentEnrolment
from attendance.models import (
    StudentAttendance,
    StudentAttendanceCorrection,
    StaffAttendance,
    StaffAttendanceCorrection,
)
from attendance.services import (
    record_student_attendance_bulk,
    correct_student_attendance,
    record_staff_attendance_bulk,
    correct_staff_attendance,
)
from attendance.selectors import (
    get_student_attendance_sheet,
    get_student_daily_summary,
    get_student_history_report,
    get_staff_attendance_sheet,
    get_staff_daily_summary,
    get_staff_history_report,
)

User = get_user_model()


class AttendanceModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')

        # School Admin User
        self.admin_user = User.objects.create_user(
            username='schooladmin',
            email='admin@school.com',
            password='Password123!'
        )
        self.admin_user.groups.add(self.admin_group)

        # Teacher 1 (Class Teacher for Section A)
        self.teacher_user = User.objects.create_user(
            username='teacher1',
            email='teacher1@school.com',
            password='Password123!'
        )
        self.teacher_user.groups.add(self.teacher_group)

        # Teacher 2 (Not assigned to Section A)
        self.other_teacher_user = User.objects.create_user(
            username='teacher2',
            email='teacher2@school.com',
            password='Password123!'
        )
        self.other_teacher_user.groups.add(self.teacher_group)

        # Academic Setup
        today = timezone.localdate()
        self.academic_year = AcademicYear.objects.create(
            name="2026-2027",
            start_date=today - datetime.timedelta(days=60),
            end_date=today + datetime.timedelta(days=300),
            is_active=True
        )
        self.grade1 = ClassGrade.objects.create(name="Grade 1", display_order=1)
        self.academic_class = AcademicClass.objects.create(
            academic_year=self.academic_year,
            class_grade=self.grade1
        )
        self.section_a = Section.objects.create(
            academic_class=self.academic_class,
            name="A"
        )
        self.section_b = Section.objects.create(
            academic_class=self.academic_class,
            name="B"
        )

        # Staff Category, Department, Designation
        self.teaching_cat = StaffCategory.objects.create(name="Teacher", code="TCH", is_teaching=True)
        self.dept = Department.objects.create(name="Academics", code="ACAD")
        self.desig = Designation.objects.create(name="Primary Teacher", code="PR-TCH", department=self.dept)

        # Staff Profile for Teacher 1
        self.staff1 = Staff.objects.create(
            employee_id="EMP20260001",
            full_name="Alice Smith",
            category=self.teaching_cat,
            department=self.dept,
            designation=self.desig,
            joining_date=today - datetime.timedelta(days=100),
            employment_status=Staff.EmploymentStatus.ACTIVE,
            mobile_number="1234567890",
            email="teacher1@school.com",
            user=self.teacher_user
        )

        # Staff Profile for Teacher 2
        self.staff2 = Staff.objects.create(
            employee_id="EMP20260002",
            full_name="Bob Jones",
            category=self.teaching_cat,
            department=self.dept,
            designation=self.desig,
            joining_date=today - datetime.timedelta(days=100),
            employment_status=Staff.EmploymentStatus.ACTIVE,
            mobile_number="1234567891",
            email="teacher2@school.com",
            user=self.other_teacher_user
        )

        # Assign Teacher 1 as Class Teacher for Section A
        self.class_teacher_assignment = ClassTeacherAssignment.objects.create(
            academic_year=self.academic_year,
            section=self.section_a,
            teacher=self.staff1
        )

        # Students and Enrolments
        self.student1 = Student.objects.create(
            admission_number="STU20260001",
            first_name="Charlie",
            last_name="Brown",
            date_of_birth=datetime.date(2018, 1, 1),
            gender=Student.GenderChoices.MALE
        )
        self.student2 = Student.objects.create(
            admission_number="STU20260002",
            first_name="Diana",
            last_name="Prince",
            date_of_birth=datetime.date(2018, 2, 2),
            gender=Student.GenderChoices.FEMALE
        )

        self.enrolment1 = StudentEnrolment.objects.create(
            student=self.student1,
            academic_year=self.academic_year,
            academic_class=self.academic_class,
            section=self.section_a,
            roll_number="1",
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )
        self.enrolment2 = StudentEnrolment.objects.create(
            student=self.student2,
            academic_year=self.academic_year,
            academic_class=self.academic_class,
            section=self.section_a,
            roll_number="2",
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )

        # Ensure Mon-Fri are working days, Sun is non-working
        for day_num in range(7):
            WorkingDay.objects.update_or_create(
                day=day_num,
                defaults={'is_working_day': day_num < 5}
            )

    def _get_past_working_date(self):
        """Helper to find a recent Monday-Friday date."""
        today = timezone.localdate()
        d = today - datetime.timedelta(days=1)
        while d.weekday() >= 5: # Sat or Sun
            d -= datetime.timedelta(days=1)
        return d

    def _get_past_non_working_date(self):
        """Helper to find a recent Sunday date."""
        today = timezone.localdate()
        d = today - datetime.timedelta(days=1)
        while d.weekday() != 6: # Sunday
            d -= datetime.timedelta(days=1)
        return d

    def test_student_attendance_bulk_record_and_sheet(self):
        """Test bulk submitting student attendance and retrieving sheet with correct counts."""
        target_date = self._get_past_working_date()
        records = [
            {"student": str(self.student1.id), "status": StudentAttendance.StatusChoices.PRESENT, "remarks": ""},
            {"student": str(self.student2.id), "status": StudentAttendance.StatusChoices.ABSENT, "remarks": "Sick"},
        ]

        result = record_student_attendance_bulk(
            academic_year_id=self.academic_year.id,
            academic_class_id=self.academic_class.id,
            section_id=self.section_a.id,
            attendance_date=target_date,
            records=records,
            user=self.admin_user
        )

        self.assertEqual(result["total_submitted"], 2)
        self.assertEqual(result["present_count"], 1)
        self.assertEqual(result["absent_count"], 1)

        sheet = get_student_attendance_sheet(
            academic_year_id=self.academic_year.id,
            section_id=self.section_a.id,
            attendance_date=target_date
        )
        self.assertEqual(sheet["session_status"], "SUBMITTED")
        self.assertEqual(sheet["total_enrolled"], 2)
        self.assertEqual(sheet["present_count"], 1)
        self.assertEqual(sheet["absent_count"], 1)

    def test_student_attendance_future_date_rejected(self):
        """Test that future-date attendance marking is strictly blocked."""
        future_date = timezone.localdate() + datetime.timedelta(days=2)
        records = [
            {"student": str(self.student1.id), "status": StudentAttendance.StatusChoices.PRESENT}
        ]

        with self.assertRaises(Exception):
            record_student_attendance_bulk(
                academic_year_id=self.academic_year.id,
                academic_class_id=self.academic_class.id,
                section_id=self.section_a.id,
                attendance_date=future_date,
                records=records,
                user=self.admin_user
            )

    def test_student_attendance_working_day_restriction_and_override(self):
        """Test that non-working days block attendance unless explicitly overridden with reason."""
        sunday_date = self._get_past_non_working_date()
        records = [
            {"student": str(self.student1.id), "status": StudentAttendance.StatusChoices.PRESENT}
        ]

        # 1. Without override -> must fail
        with self.assertRaises(Exception):
            record_student_attendance_bulk(
                academic_year_id=self.academic_year.id,
                academic_class_id=self.academic_class.id,
                section_id=self.section_a.id,
                attendance_date=sunday_date,
                records=records,
                user=self.admin_user,
                is_override=False
            )

        # 2. With override but blank reason -> must fail
        with self.assertRaises(Exception):
            record_student_attendance_bulk(
                academic_year_id=self.academic_year.id,
                academic_class_id=self.academic_class.id,
                section_id=self.section_a.id,
                attendance_date=sunday_date,
                records=records,
                user=self.admin_user,
                is_override=True,
                override_reason="   "
            )

        # 3. With override and reason -> succeeds
        result = record_student_attendance_bulk(
            academic_year_id=self.academic_year.id,
            academic_class_id=self.academic_class.id,
            section_id=self.section_a.id,
            attendance_date=sunday_date,
            records=records,
            user=self.admin_user,
            is_override=True,
            override_reason="Weekend remedial session"
        )
        self.assertEqual(result["total_submitted"], 1)
        att = StudentAttendance.objects.get(student=self.student1, date=sunday_date)
        self.assertTrue(att.is_override)
        self.assertEqual(att.override_reason, "Weekend remedial session")

    def test_student_attendance_correction_audit_trail(self):
        """Test that updating existing attendance generates an audit correction log."""
        target_date = self._get_past_working_date()
        record_student_attendance_bulk(
            academic_year_id=self.academic_year.id,
            academic_class_id=self.academic_class.id,
            section_id=self.section_a.id,
            attendance_date=target_date,
            records=[{"student": str(self.student1.id), "status": StudentAttendance.StatusChoices.PRESENT}],
            user=self.admin_user
        )

        att = StudentAttendance.objects.get(student=self.student1, date=target_date)
        self.assertEqual(att.status, StudentAttendance.StatusChoices.PRESENT)

        # Correct to ABSENT
        corrected = correct_student_attendance(
            attendance_id=att.id,
            new_status=StudentAttendance.StatusChoices.ABSENT,
            reason="Parent notified fever",
            user=self.admin_user
        )
        self.assertEqual(corrected.status, StudentAttendance.StatusChoices.ABSENT)

        corrections = StudentAttendanceCorrection.objects.filter(attendance=att)
        self.assertEqual(corrections.count(), 1)
        c = corrections.first()
        self.assertEqual(c.previous_status, StudentAttendance.StatusChoices.PRESENT)
        self.assertEqual(c.new_status, StudentAttendance.StatusChoices.ABSENT)
        self.assertEqual(c.reason, "Parent notified fever")
        self.assertEqual(c.changed_by, self.admin_user)

    def test_class_teacher_permission_scoping(self):
        """Test that Class Teacher can manage their section but is denied access to other sections."""
        target_date = self._get_past_working_date()
        self.client.force_authenticate(user=self.teacher_user)

        # 1. Teacher 1 accesses Section A (assigned) -> 200 OK
        res_a = self.client.get(
            f"/api/v1/attendance/students/sheet/?academic_year={self.academic_year.id}&section={self.section_a.id}&date={target_date}"
        )
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)

        # 2. Teacher 1 tries to access Section B (not assigned) -> 403 Forbidden
        res_b = self.client.get(
            f"/api/v1/attendance/students/sheet/?academic_year={self.academic_year.id}&section={self.section_b.id}&date={target_date}"
        )
        self.assertEqual(res_b.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Teacher 2 (not class teacher of Section A) tries to access Section A -> 403 Forbidden
        self.client.force_authenticate(user=self.other_teacher_user)
        res_other = self.client.get(
            f"/api/v1/attendance/students/sheet/?academic_year={self.academic_year.id}&section={self.section_a.id}&date={target_date}"
        )
        self.assertEqual(res_other.status_code, status.HTTP_403_FORBIDDEN)

        # 4. School Admin accesses any section -> 200 OK
        self.client.force_authenticate(user=self.admin_user)
        res_admin = self.client.get(
            f"/api/v1/attendance/students/sheet/?academic_year={self.academic_year.id}&section={self.section_b.id}&date={target_date}"
        )
        self.assertEqual(res_admin.status_code, status.HTTP_200_OK)

    def test_student_attendance_percentage_calculation(self):
        """Test that attendance percentage uses only submitted days and handles unmarked days properly."""
        today = timezone.localdate()
        d1 = today - datetime.timedelta(days=10)
        d2 = today - datetime.timedelta(days=9)
        d3 = today - datetime.timedelta(days=8)

        # Day 1: Present
        StudentAttendance.objects.create(
            student=self.student1,
            academic_year=self.academic_year,
            academic_class=self.academic_class,
            section=self.section_a,
            date=d1,
            status=StudentAttendance.StatusChoices.PRESENT,
            created_by=self.admin_user
        )
        # Day 2: Present
        StudentAttendance.objects.create(
            student=self.student1,
            academic_year=self.academic_year,
            academic_class=self.academic_class,
            section=self.section_a,
            date=d2,
            status=StudentAttendance.StatusChoices.PRESENT,
            created_by=self.admin_user
        )
        # Day 3: Absent
        StudentAttendance.objects.create(
            student=self.student1,
            academic_year=self.academic_year,
            academic_class=self.academic_class,
            section=self.section_a,
            date=d3,
            status=StudentAttendance.StatusChoices.ABSENT,
            created_by=self.admin_user
        )

        report = get_student_history_report(
            academic_year_id=self.academic_year.id,
            section_id=self.section_a.id,
            student_id=self.student1.id
        )
        self.assertEqual(len(report), 1)
        stat = report[0]
        self.assertEqual(stat["total_recorded_days"], 3)
        self.assertEqual(stat["present_count"], 2)
        self.assertEqual(stat["absent_count"], 1)
        self.assertEqual(stat["attendance_percentage"], 66.7)

    def test_staff_attendance_bulk_and_correction(self):
        """Test staff attendance marking, half day calculation, and corrections."""
        target_date = self._get_past_working_date()
        records = [
            {"staff": str(self.staff1.id), "status": StaffAttendance.StatusChoices.PRESENT},
            {"staff": str(self.staff2.id), "status": StaffAttendance.StatusChoices.HALF_DAY},
        ]

        result = record_staff_attendance_bulk(
            attendance_date=target_date,
            records=records,
            user=self.admin_user
        )
        self.assertEqual(result["total_submitted"], 2)
        self.assertEqual(result["present_count"], 1)
        self.assertEqual(result["half_day_count"], 1)

        sheet = get_staff_attendance_sheet(attendance_date=target_date)
        self.assertEqual(sheet["session_status"], "SUBMITTED")

        # Correct staff 2 to ON_LEAVE
        att2 = StaffAttendance.objects.get(staff=self.staff2, date=target_date)
        correct_staff_attendance(
            attendance_id=att2.id,
            new_status=StaffAttendance.StatusChoices.ON_LEAVE,
            reason="Approved personal leave",
            user=self.admin_user
        )

        c = StaffAttendanceCorrection.objects.filter(attendance=att2).first()
        self.assertIsNotNone(c)
        self.assertEqual(c.previous_status, StaffAttendance.StatusChoices.HALF_DAY)
        self.assertEqual(c.new_status, StaffAttendance.StatusChoices.ON_LEAVE)

    def test_staff_attendance_non_admin_denied(self):
        """Verify teachers and non-admins are strictly forbidden from staff attendance endpoints."""
        self.client.force_authenticate(user=self.teacher_user)
        target_date = self._get_past_working_date()

        res = self.client.get(f"/api/v1/attendance/staff/sheet/?date={target_date}")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        res_bulk = self.client.post("/api/v1/attendance/staff/bulk/", data={
            "date": str(target_date),
            "records": [{"staff": str(self.staff1.id), "status": "PRESENT"}]
        }, format='json')
        self.assertEqual(res_bulk.status_code, status.HTTP_403_FORBIDDEN)

    def test_csv_export_endpoints(self):
        """Test downloadable CSV exports for students and staff."""
        self.client.force_authenticate(user=self.admin_user)
        target_date = self._get_past_working_date()

        # Student CSV
        res_stu = self.client.get(f"/api/v1/attendance/students/export-csv/?academic_year={self.academic_year.id}")
        self.assertEqual(res_stu.status_code, status.HTTP_200_OK)
        self.assertEqual(res_stu['Content-Type'], 'text/csv')
        self.assertIn("Admission Number", res_stu.content.decode('utf-8'))

        # Staff CSV
        res_staff = self.client.get("/api/v1/attendance/staff/export-csv/")
        self.assertEqual(res_staff.status_code, status.HTTP_200_OK)
        self.assertEqual(res_staff['Content-Type'], 'text/csv')
        self.assertIn("Employee ID", res_staff.content.decode('utf-8'))

