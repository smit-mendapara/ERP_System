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
from attendance.models import StudentAttendance
from attendance.services import record_student_attendance_bulk
from holidays.models import Holiday, HolidayCategory
from holidays.services import (
    ensure_default_holiday_categories,
    create_holiday,
    update_holiday,
    copy_holidays_preview,
    copy_holidays_confirm,
    check_attendance_conflicts_for_dates,
)

User = get_user_model()


class HolidayModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')

        # Users
        self.admin_user = User.objects.create_user(
            username='admin_user',
            email='admin@school.com',
            password='Password123!'
        )
        self.admin_user.groups.add(self.admin_group)

        self.teacher_user = User.objects.create_user(
            username='teacher_user',
            email='teacher@school.com',
            password='Password123!'
        )
        self.teacher_user.groups.add(self.teacher_group)

        # Academic Years
        today = timezone.localdate()
        self.year_2025 = AcademicYear.objects.create(
            name="2025-2026",
            start_date=datetime.date(2025, 4, 1),
            end_date=datetime.date(2026, 3, 31),
            is_active=False
        )
        self.year_2026 = AcademicYear.objects.create(
            name="2026-2027",
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True
        )

        # Seed categories
        ensure_default_holiday_categories()
        self.national_cat = HolidayCategory.objects.get(code="NATIONAL")
        self.festival_cat = HolidayCategory.objects.get(code="FESTIVAL")
        self.school_cat = HolidayCategory.objects.get(code="SCHOOL")

        # Academic Class & Section for Section Attendance testing
        self.grade1 = ClassGrade.objects.create(name="Grade 1", display_order=1)
        self.academic_class = AcademicClass.objects.create(
            academic_year=self.year_2026,
            class_grade=self.grade1
        )
        self.section_a = Section.objects.create(
            academic_class=self.academic_class,
            name="A"
        )

        # Teaching Staff & Class Teacher Assignment
        self.staff_cat = StaffCategory.objects.create(name="Teacher", code="TCH", is_teaching=True)
        self.dept = Department.objects.create(name="Academics", code="ACAD")
        self.desig = Designation.objects.create(name="Primary Teacher", code="PR-TCH", department=self.dept)

        self.staff1 = Staff.objects.create(
            employee_id="EMP20260001",
            full_name="Alice Teacher",
            category=self.staff_cat,
            department=self.dept,
            designation=self.desig,
            joining_date=datetime.date(2026, 1, 1),
            employment_status=Staff.EmploymentStatus.ACTIVE,
            mobile_number="1234567890",
            email="teacher@school.com",
            user=self.teacher_user
        )
        self.class_teacher_assignment = ClassTeacherAssignment.objects.create(
            academic_year=self.year_2026,
            section=self.section_a,
            teacher=self.staff1
        )

        # Enrolled Student
        self.student1 = Student.objects.create(
            admission_number="STU20260001",
            first_name="Tommy",
            last_name="Tester",
            date_of_birth=datetime.date(2018, 5, 5),
            gender=Student.GenderChoices.MALE
        )
        self.enrolment1 = StudentEnrolment.objects.create(
            student=self.student1,
            academic_year=self.year_2026,
            academic_class=self.academic_class,
            section=self.section_a,
            roll_number="1",
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )

        # Configure Mon-Fri working days
        for day_num in range(7):
            WorkingDay.objects.update_or_create(
                day=day_num,
                defaults={'is_working_day': day_num < 5}
            )

    def test_holiday_categories_seed_and_management(self):
        """Test default category seeding, creation, and deactivation."""
        self.assertEqual(HolidayCategory.objects.count(), 5)
        self.assertTrue(HolidayCategory.objects.filter(code="NATIONAL").exists())

        self.client.force_authenticate(user=self.admin_user)
        # Create category
        res = self.client.post("/api/v1/holidays/categories/", {
            "name": "State Holiday",
            "code": "STATE",
            "description": "State gazetted observances"
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        cat_id = res.data["id"]

        # Toggle active
        toggle_res = self.client.post(f"/api/v1/holidays/categories/{cat_id}/toggle-active/")
        self.assertEqual(toggle_res.status_code, status.HTTP_200_OK)
        self.assertFalse(toggle_res.data["is_active"])

    def test_holiday_creation_single_and_multi_day(self):
        """Test single-day and multi-day holiday creation with duration calculations."""
        # Single day
        h1 = create_holiday(
            name="Independence Day",
            category_id=self.national_cat.id,
            academic_year_id=self.year_2026.id,
            start_date=datetime.date(2026, 8, 15),
            end_date=datetime.date(2026, 8, 15),
            user=self.admin_user
        )
        self.assertEqual(h1.duration_days, 1)
        self.assertFalse(h1.is_multi_day)

        # Multi day
        h2 = create_holiday(
            name="Diwali Break",
            category_id=self.festival_cat.id,
            academic_year_id=self.year_2026.id,
            start_date=datetime.date(2026, 11, 1),
            end_date=datetime.date(2026, 11, 5),
            user=self.admin_user
        )
        self.assertEqual(h2.duration_days, 5)
        self.assertTrue(h2.is_multi_day)

    def test_holiday_invalid_date_range_rejected(self):
        """End date earlier than start date must raise validation error."""
        with self.assertRaises(Exception):
            create_holiday(
                name="Invalid Dates",
                category_id=self.national_cat.id,
                academic_year_id=self.year_2026.id,
                start_date=datetime.date(2026, 8, 20),
                end_date=datetime.date(2026, 8, 10),
                user=self.admin_user
            )

    def test_holiday_overlap_validation_rejected(self):
        """Accidental overlapping holidays in the same academic year must be rejected."""
        create_holiday(
            name="Autumn Break",
            category_id=self.school_cat.id,
            academic_year_id=self.year_2026.id,
            start_date=datetime.date(2026, 10, 10),
            end_date=datetime.date(2026, 10, 15),
            user=self.admin_user
        )

        with self.assertRaises(Exception):
            create_holiday(
                name="Overlapping Festival",
                category_id=self.festival_cat.id,
                academic_year_id=self.year_2026.id,
                start_date=datetime.date(2026, 10, 12),
                end_date=datetime.date(2026, 10, 18),
                user=self.admin_user
            )

    def test_cross_academic_year_holiday_segmentation(self):
        """A holiday spanning across two academic years is cleanly segmented into each affected year."""
        # Year 2025 ends on 2026-03-31; Year 2026 starts on 2026-04-01
        res = create_holiday(
            name="Spring Transition Break",
            category_id=self.school_cat.id,
            academic_year_id=self.year_2025.id,
            start_date=datetime.date(2026, 3, 28),
            end_date=datetime.date(2026, 4, 3),
            user=self.admin_user
        )
        self.assertIsInstance(res, list)
        self.assertEqual(len(res), 2)
        # Segment 1 in 2025-2026
        self.assertEqual(res[0].academic_year, self.year_2025)
        self.assertEqual(res[0].start_date, datetime.date(2026, 3, 28))
        self.assertEqual(res[0].end_date, datetime.date(2026, 3, 31))
        # Segment 2 in 2026-2027
        self.assertEqual(res[1].academic_year, self.year_2026)
        self.assertEqual(res[1].start_date, datetime.date(2026, 4, 1))
        self.assertEqual(res[1].end_date, datetime.date(2026, 4, 3))

    def test_copy_holidays_preview_and_confirm(self):
        """Test the copy holidays workflow with date shift, preview, and confirmation."""
        # Create holidays in 2025-2026
        create_holiday(
            name="Republic Day 2026",
            category_id=self.national_cat.id,
            academic_year_id=self.year_2025.id,
            start_date=datetime.date(2026, 1, 26),
            end_date=datetime.date(2026, 1, 26),
            user=self.admin_user
        )

        preview = copy_holidays_preview(
            source_year_id=self.year_2025.id,
            destination_year_id=self.year_2026.id
        )
        self.assertEqual(preview["total_source_holidays"], 1)
        item = preview["holidays"][0]
        # Year shifted by +1 year: 2026-01-26 -> 2027-01-26 (which falls in 2026-2027 academic year)
        self.assertEqual(item["proposed_start_date"], "2027-01-26")
        self.assertTrue(item["is_within_dest_year"])
        self.assertFalse(item["has_overlap_conflict"])

        # Confirm copy
        confirm_res = copy_holidays_confirm(
            destination_year_id=self.year_2026.id,
            selected_holidays=[{
                "name": item["name"],
                "category_id": item["category_id"],
                "start_date": item["proposed_start_date"],
                "end_date": item["proposed_end_date"],
                "description": item["description"]
            }],
            user=self.admin_user
        )
        self.assertEqual(confirm_res["copied_count"], 1)

        # Verify record exists in destination year without affecting source
        dest_h = Holiday.objects.filter(academic_year=self.year_2026, start_date="2027-01-26")
        self.assertTrue(dest_h.exists())
        self.assertEqual(Holiday.objects.filter(academic_year=self.year_2025).count(), 1)

    def test_attendance_blocked_on_holiday_for_class_teacher(self):
        """Class Teachers are strictly blocked from recording attendance on active holidays."""
        holiday_date = datetime.date(2026, 8, 15) # Wednesday/working day
        create_holiday(
            name="Independence Day",
            category_id=self.national_cat.id,
            academic_year_id=self.year_2026.id,
            start_date=holiday_date,
            end_date=holiday_date,
            user=self.admin_user
        )

        self.client.force_authenticate(user=self.teacher_user)
        # Attempt without override
        res = self.client.post("/api/v1/attendance/students/bulk/", {
            "academic_year": str(self.year_2026.id),
            "academic_class": str(self.academic_class.id),
            "section": str(self.section_a.id),
            "date": str(holiday_date),
            "records": [{"student": str(self.student1.id), "status": "PRESENT"}]
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("holiday", res.data)

        # Attempt WITH override -> Class Teacher is STILL blocked!
        res_override = self.client.post("/api/v1/attendance/students/bulk/", {
            "academic_year": str(self.year_2026.id),
            "academic_class": str(self.academic_class.id),
            "section": str(self.section_a.id),
            "date": str(holiday_date),
            "is_override": True,
            "override_reason": "Teacher attempt to bypass",
            "records": [{"student": str(self.student1.id), "status": "PRESENT"}]
        }, format='json')
        self.assertEqual(res_override.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("holiday", res_override.data)

    def test_attendance_holiday_override_by_school_admin(self):
        """Only School Admin can override a holiday restriction with a mandatory reason."""
        holiday_date = datetime.date(2026, 8, 15)
        create_holiday(
            name="Independence Day",
            category_id=self.national_cat.id,
            academic_year_id=self.year_2026.id,
            start_date=holiday_date,
            end_date=holiday_date,
            user=self.admin_user
        )

        self.client.force_authenticate(user=self.admin_user)
        # 1. Without override -> rejected with holiday warning
        res1 = self.client.post("/api/v1/attendance/students/bulk/", {
            "academic_year": str(self.year_2026.id),
            "academic_class": str(self.academic_class.id),
            "section": str(self.section_a.id),
            "date": str(holiday_date),
            "records": [{"student": str(self.student1.id), "status": "PRESENT"}]
        }, format='json')
        self.assertEqual(res1.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(res1.data.get("holiday"))

        # 2. With override and mandatory reason -> succeeds
        res2 = self.client.post("/api/v1/attendance/students/bulk/", {
            "academic_year": str(self.year_2026.id),
            "academic_class": str(self.academic_class.id),
            "section": str(self.section_a.id),
            "date": str(holiday_date),
            "is_override": True,
            "override_reason": "Flag hoisting and parade attendance",
            "records": [{"student": str(self.student1.id), "status": "PRESENT"}]
        }, format='json')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.data["present_count"], 1)

    def test_attendance_conflicts_reporting_when_holiday_created_later(self):
        """Preserves existing attendance and reports conflicts when a holiday is added on an existing attendance date."""
        target_date = datetime.date(2026, 6, 10)
        # Record attendance first
        record_student_attendance_bulk(
            academic_year_id=self.year_2026.id,
            academic_class_id=self.academic_class.id,
            section_id=self.section_a.id,
            attendance_date=target_date,
            records=[{"student": str(self.student1.id), "status": "PRESENT"}],
            user=self.admin_user
        )

        self.client.force_authenticate(user=self.admin_user)
        # Attempt to create holiday without confirming attendance conflict
        res = self.client.post("/api/v1/holidays/", {
            "name": "Sudden Local Holiday",
            "category": str(self.school_cat.id),
            "academic_year": str(self.year_2026.id),
            "start_date": str(target_date),
            "end_date": str(target_date),
            "confirm_attendance_conflict": False
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(res.data.get("attendance_conflict"))
        self.assertEqual(res.data["conflict_info"]["student_attendance_count"], 1)

        # Confirm and save: existing attendance records are preserved intact!
        res_confirmed = self.client.post("/api/v1/holidays/", {
            "name": "Sudden Local Holiday",
            "category": str(self.school_cat.id),
            "academic_year": str(self.year_2026.id),
            "start_date": str(target_date),
            "end_date": str(target_date),
            "confirm_attendance_conflict": True
        })
        self.assertEqual(res_confirmed.status_code, status.HTTP_201_CREATED)
        # Verify attendance record was NOT deleted
        self.assertEqual(StudentAttendance.objects.filter(date=target_date).count(), 1)

    def test_teacher_read_only_holiday_access(self):
        """Teachers have read-only access to holidays and categories, but cannot mutate them."""
        self.client.force_authenticate(user=self.teacher_user)

        # GET is allowed
        res_list = self.client.get("/api/v1/holidays/")
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)

        res_cat = self.client.get("/api/v1/holidays/categories/")
        self.assertEqual(res_cat.status_code, status.HTTP_200_OK)

        # POST is forbidden
        res_create = self.client.post("/api/v1/holidays/", {
            "name": "Unauthorized Holiday",
            "category": str(self.school_cat.id),
            "academic_year": str(self.year_2026.id),
            "start_date": "2026-09-01",
            "end_date": "2026-09-01"
        })
        self.assertEqual(res_create.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_holidays_by_month(self):
        """Holidays can be filtered by calendar month."""
        self.client.force_authenticate(user=self.admin_user)

        # Create August holiday
        Holiday.objects.create(
            name="Independence Day",
            category=self.national_cat,
            academic_year=self.year_2026,
            start_date=datetime.date(2026, 8, 15),
            end_date=datetime.date(2026, 8, 15)
        )

        # Create October holiday
        Holiday.objects.create(
            name="Gandhi Jayanti",
            category=self.national_cat,
            academic_year=self.year_2026,
            start_date=datetime.date(2026, 10, 2),
            end_date=datetime.date(2026, 10, 2)
        )

        # Filter by August (8)
        res_aug = self.client.get(f"/api/v1/holidays/?academic_year={self.year_2026.id}&month=8")
        self.assertEqual(res_aug.status_code, status.HTTP_200_OK)
        aug_names = [h["name"] for h in res_aug.data["results"]]
        self.assertIn("Independence Day", aug_names)
        self.assertNotIn("Gandhi Jayanti", aug_names)

        # Filter by October (10)
        res_oct = self.client.get(f"/api/v1/holidays/?academic_year={self.year_2026.id}&month=10")
        self.assertEqual(res_oct.status_code, status.HTTP_200_OK)
        oct_names = [h["name"] for h in res_oct.data["results"]]
        self.assertIn("Gandhi Jayanti", oct_names)
        self.assertNotIn("Independence Day", oct_names)

        # Filter by May (5) -> empty
        res_may = self.client.get(f"/api/v1/holidays/?academic_year={self.year_2026.id}&month=5")
        self.assertEqual(res_may.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_may.data["results"]), 0)


