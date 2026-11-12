import datetime
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear
from attendance.models import StaffAttendance, StaffAttendanceCorrection
from holidays.models import Holiday, HolidayCategory
from holidays.services import ensure_default_holiday_categories
from school_settings.models import WorkingDay
from staff.models import StaffCategory, Department, Designation, Staff
from leaves.models import (
    LeaveType,
    StaffLeaveAllocation,
    LeaveApplication,
    LeaveLedgerEntry,
)
from leaves.services import (
    ensure_default_leave_types,
    calculate_chargeable_leave_days,
    get_or_create_staff_allocation,
    get_staff_leave_balance,
    create_leave_application,
    approve_leave_application,
    reject_leave_application,
    request_leave_cancellation,
    decide_leave_cancellation,
    AttendanceConflictError,
)

User = get_user_model()


class StaffLeaveManagementTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')

        # School Admin user
        self.admin_user = User.objects.create_user(
            username='admin_user',
            email='admin@school.com',
            password='Password123!'
        )
        self.admin_user.groups.add(self.admin_group)

        # Teacher 1 user & staff profile
        self.teacher_user = User.objects.create_user(
            username='teacher_alice',
            email='alice@school.com',
            password='Password123!'
        )
        self.teacher_user.groups.add(self.teacher_group)

        # Teacher 2 user & staff profile
        self.teacher_user2 = User.objects.create_user(
            username='teacher_bob',
            email='bob@school.com',
            password='Password123!'
        )
        self.teacher_user2.groups.add(self.teacher_group)

        # Staff master records
        self.staff_cat = StaffCategory.objects.create(name="Teaching Staff", code="TCH-STF", is_teaching=True)
        self.dept = Department.objects.create(name="Science", code="SCI")
        self.desig = Designation.objects.create(name="Senior Teacher", code="SR-TCH", department=self.dept)

        self.staff1 = Staff.objects.create(
            employee_id="EMP20260001",
            full_name="Alice Smith",
            category=self.staff_cat,
            department=self.dept,
            designation=self.desig,
            joining_date=datetime.date(2026, 1, 1),
            employment_status=Staff.EmploymentStatus.ACTIVE,
            mobile_number="1234567890",
            email="alice@school.com",
            user=self.teacher_user
        )

        self.staff2 = Staff.objects.create(
            employee_id="EMP20260002",
            full_name="Bob Jones",
            category=self.staff_cat,
            department=self.dept,
            designation=self.desig,
            joining_date=datetime.date(2026, 1, 1),
            employment_status=Staff.EmploymentStatus.ACTIVE,
            mobile_number="0987654321",
            email="bob@school.com",
            user=self.teacher_user2
        )

        # Academic Year (2026-04-01 to 2027-03-31)
        self.academic_year = AcademicYear.objects.create(
            name="2026-2027",
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True
        )

        # Ensure Working Days: Mon(0) to Fri(4) working, Sat(5) & Sun(6) non-working
        for day in range(7):
            WorkingDay.objects.update_or_create(
                day=day,
                defaults={"is_working_day": day < 5}
            )

        # Ensure Holiday Categories and Leave Types
        ensure_default_holiday_categories()
        ensure_default_leave_types()

        self.casual_leave = LeaveType.objects.get(code="CASUAL")
        self.sick_leave = LeaveType.objects.get(code="SICK")
        self.earned_leave = LeaveType.objects.get(code="EARNED")
        self.unpaid_leave = LeaveType.objects.get(code="UNPAID")

    def test_default_leave_types_seeded_correctly(self):
        """Default leave types are seeded with appropriate initial policies."""
        types = LeaveType.objects.all()
        codes = set(types.values_list('code', flat=True))
        expected_codes = {'CASUAL', 'SICK', 'EARNED', 'MATERNITY', 'EMERGENCY', 'UNPAID'}
        self.assertTrue(expected_codes.issubset(codes))

        self.assertTrue(self.casual_leave.is_paid)
        self.assertEqual(self.casual_leave.annual_quota, Decimal('12.0'))
        self.assertTrue(self.casual_leave.is_half_day_allowed)
        self.assertFalse(self.unpaid_leave.is_paid)

    def test_leave_day_calculation_excluding_weekends_and_holidays(self):
        """Calculates chargeable leave days excluding non-working days and declared school holidays."""
        # 2026-04-06 (Mon) to 2026-04-12 (Sun) is 7 calendar days:
        # Mon-Fri: 5 working days. Sat-Sun: 2 weekend days.
        # Now declare 2026-04-08 (Wednesday) as a school holiday:
        national_cat = HolidayCategory.objects.get(code="NATIONAL")
        Holiday.objects.create(
            name="Midweek Festival",
            category=national_cat,
            academic_year=self.academic_year,
            start_date=datetime.date(2026, 4, 8),
            end_date=datetime.date(2026, 4, 8)
        )

        calc = calculate_chargeable_leave_days(
            datetime.date(2026, 4, 6),
            datetime.date(2026, 4, 12),
            is_half_day=False
        )

        # 5 working days - 1 holiday = 4 chargeable days
        self.assertEqual(calc["chargeable_days"], Decimal('4.0'))
        self.assertEqual(calc["working_days_count"], 4)
        self.assertEqual(calc["total_days_in_range"], 7)
        self.assertEqual(len(calc["excluded_dates"]), 3)  # Wednesday holiday + Saturday + Sunday

    def test_half_day_calculation(self):
        """Half-day leave calculation yields 0.5 days for single working day."""
        # 2026-04-06 is a Monday (working day)
        calc = calculate_chargeable_leave_days(
            datetime.date(2026, 4, 6),
            datetime.date(2026, 4, 6),
            is_half_day=True
        )
        self.assertEqual(calc["chargeable_days"], Decimal('0.5'))

        # Half-day on weekend yields 0
        calc_weekend = calculate_chargeable_leave_days(
            datetime.date(2026, 4, 11),  # Saturday
            datetime.date(2026, 4, 11),
            is_half_day=True
        )
        self.assertEqual(calc_weekend["chargeable_days"], Decimal('0.0'))

    def test_staff_leave_allocation_and_balance_tracking(self):
        """Leave allocations and auditable ledger accurately track balances."""
        # Configure initial allocation of 12 Casual Leave days
        alloc = get_or_create_staff_allocation(
            self.staff1,
            self.casual_leave,
            self.academic_year,
            user=self.admin_user
        )
        self.assertEqual(alloc.allocated_days, Decimal('12.0'))

        bal = get_staff_leave_balance(self.staff1, self.casual_leave, self.academic_year)
        self.assertEqual(bal["allocated_days"], Decimal('12.0'))
        self.assertEqual(bal["approved_days"], Decimal('0.0'))
        self.assertEqual(bal["remaining_balance"], Decimal('12.0'))

    def test_create_leave_application_validations(self):
        """Validates staff profile requirements, date rules, and past-date justifications."""
        # Setup initial allocation
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)

        # Past date without explanation fails
        with self.assertRaises(ValidationError):
            create_leave_application(
                staff=self.staff1,
                leave_type=self.casual_leave,
                academic_year=self.academic_year,
                start_date=datetime.date(2026, 4, 6),
                end_date=datetime.date(2026, 4, 7),
                reason="Personal work",
                past_date_explanation="",
                user=self.teacher_user
            )

        # Future date application succeeds
        today = timezone.localdate()
        future_start = today + datetime.timedelta(days=10)
        # Find next working day
        while future_start.weekday() >= 5:
            future_start += datetime.timedelta(days=1)
        future_end = future_start + datetime.timedelta(days=1)
        while future_end.weekday() >= 5:
            future_end += datetime.timedelta(days=1)

        app = create_leave_application(
            staff=self.staff1,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=future_start,
            end_date=future_end,
            reason="Upcoming personal event",
            user=self.teacher_user
        )
        self.assertEqual(app.status, LeaveApplication.Status.PENDING)
        self.assertTrue(app.applied_days > Decimal('0.0'))

    def test_application_overlap_prevention(self):
        """Prevents overlapping pending/approved leave applications for the same staff member."""
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)
        today = timezone.localdate()
        d1 = today + datetime.timedelta(days=15)
        while d1.weekday() >= 5:
            d1 += datetime.timedelta(days=1)
        d2 = d1 + datetime.timedelta(days=2)

        # First application
        create_leave_application(
            staff=self.staff1,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=d1,
            end_date=d2,
            reason="Trip",
            user=self.teacher_user
        )

        # Second application overlapping d1-d2 fails
        with self.assertRaises(ValidationError):
            create_leave_application(
                staff=self.staff1,
                leave_type=self.sick_leave,
                academic_year=self.academic_year,
                start_date=d1,
                end_date=d1,
                reason="Sick",
                user=self.teacher_user
            )

    def test_approve_application_updates_ledger_and_attendance(self):
        """School Admin approval consumes leave balance and records ON_LEAVE staff attendance."""
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)
        today = timezone.localdate()
        future_date = today + datetime.timedelta(days=20)
        while future_date.weekday() >= 5:
            future_date += datetime.timedelta(days=1)

        app = create_leave_application(
            staff=self.staff1,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=future_date,
            end_date=future_date,
            reason="Wedding attendance",
            user=self.teacher_user
        )

        # Approve
        approved_app = approve_leave_application(
            app.id,
            decided_by=self.admin_user,
            remarks="Approved by Admin"
        )
        self.assertEqual(approved_app.status, LeaveApplication.Status.APPROVED)

        # Verify ledger debit entry exists
        debit_entry = LeaveLedgerEntry.objects.filter(
            application=app,
            entry_type=LeaveLedgerEntry.EntryType.DEBIT
        ).first()
        self.assertIsNotNone(debit_entry)
        self.assertEqual(debit_entry.days, -Decimal('1.0'))

        # Verify balance updated
        bal = get_staff_leave_balance(self.staff1, self.casual_leave, self.academic_year)
        self.assertEqual(bal["approved_days"], Decimal('1.0'))
        self.assertEqual(bal["remaining_balance"], Decimal('11.0'))

        # Verify StaffAttendance marked ON_LEAVE
        att = StaffAttendance.objects.filter(staff=self.staff1, date=future_date).first()
        self.assertIsNotNone(att)
        self.assertEqual(att.status, StaffAttendance.StatusChoices.ON_LEAVE)

    def test_attendance_conflict_detection_and_resolution(self):
        """Detects existing attendance, requires admin confirmation, and updates with audit correction."""
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)
        # Choose a past working date within academic year (2026-11-10 is Tuesday)
        target_date = datetime.date(2026, 11, 10)

        # Pre-create an attendance record as PRESENT
        StaffAttendance.objects.create(
            staff=self.staff1,
            date=target_date,
            status=StaffAttendance.StatusChoices.PRESENT,
            created_by=self.admin_user
        )

        app = create_leave_application(
            staff=self.staff1,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=target_date,
            end_date=target_date,
            reason="Personal emergency",
            past_date_explanation="Family emergency occurred suddenly on Tuesday.",
            user=self.teacher_user
        )

        # Approval without confirmation fails with AttendanceConflictError
        with self.assertRaises(AttendanceConflictError):
            approve_leave_application(
                app.id,
                decided_by=self.admin_user,
                remarks="Approving",
                confirm_attendance_conflicts=False
            )

        # Approval WITH confirmation succeeds
        approved_app = approve_leave_application(
            app.id,
            decided_by=self.admin_user,
            remarks="Conflict resolved",
            confirm_attendance_conflicts=True
        )
        self.assertEqual(approved_app.status, LeaveApplication.Status.APPROVED)

        # Attendance updated to ON_LEAVE
        att = StaffAttendance.objects.get(staff=self.staff1, date=target_date)
        self.assertEqual(att.status, StaffAttendance.StatusChoices.ON_LEAVE)

        # Audit correction record created
        correction = StaffAttendanceCorrection.objects.filter(attendance=att).first()
        self.assertIsNotNone(correction)
        self.assertEqual(correction.previous_status, StaffAttendance.StatusChoices.PRESENT)
        self.assertEqual(correction.new_status, StaffAttendance.StatusChoices.ON_LEAVE)

    def test_leave_cancellation_workflow(self):
        """Cancelling approved leave reverses ledger debit and safely updates attendance."""
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)
        today = timezone.localdate()
        future_date = today + datetime.timedelta(days=30)
        while future_date.weekday() >= 5:
            future_date += datetime.timedelta(days=1)

        app = create_leave_application(
            staff=self.staff1,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=future_date,
            end_date=future_date,
            reason="Planned leave",
            user=self.teacher_user
        )
        approve_leave_application(app.id, decided_by=self.admin_user)

        # Staff requests cancellation
        cancel_req = request_leave_cancellation(
            app.id,
            reason="Event cancelled, will report to work.",
            requested_by=self.teacher_user
        )
        self.assertEqual(cancel_req.status, LeaveApplication.Status.CANCEL_REQUESTED)

        # Admin approves cancellation
        cancelled_app = decide_leave_cancellation(
            app.id,
            is_approved=True,
            decided_by=self.admin_user,
            remarks="Cancellation confirmed"
        )
        self.assertEqual(cancelled_app.status, LeaveApplication.Status.CANCELLED)

        # Verify reversal credit ledger entry created
        reversal = LeaveLedgerEntry.objects.filter(
            application=app,
            entry_type=LeaveLedgerEntry.EntryType.CREDIT_REVERSAL
        ).first()
        self.assertIsNotNone(reversal)
        self.assertEqual(reversal.days, Decimal('1.0'))

        # Balance fully restored to 12.0
        bal = get_staff_leave_balance(self.staff1, self.casual_leave, self.academic_year)
        self.assertEqual(bal["approved_days"], Decimal('0.0'))
        self.assertEqual(bal["remaining_balance"], Decimal('12.0'))

    def test_permission_separation_staff_vs_admin(self):
        """Staff can view only their own records; School Admin can manage all applications."""
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)
        get_or_create_staff_allocation(self.staff2, self.casual_leave, self.academic_year)

        today = timezone.localdate()
        future_date = today + datetime.timedelta(days=35)
        while future_date.weekday() >= 5:
            future_date += datetime.timedelta(days=1)

        app1 = create_leave_application(
            staff=self.staff1,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=future_date,
            end_date=future_date,
            reason="Alice's Leave",
            user=self.teacher_user
        )

        app2 = create_leave_application(
            staff=self.staff2,
            leave_type=self.casual_leave,
            academic_year=self.academic_year,
            start_date=future_date,
            end_date=future_date,
            reason="Bob's Leave",
            user=self.teacher_user2
        )

        # Alice logs in: can see only app1, not app2
        self.client.force_authenticate(user=self.teacher_user)
        res_alice = self.client.get("/api/v1/leaves/applications/")
        self.assertEqual(res_alice.status_code, status.HTTP_200_OK)
        alice_ids = [a["id"] for a in res_alice.data["results"]]
        self.assertIn(str(app1.id), alice_ids)
        self.assertNotIn(str(app2.id), alice_ids)

        # Alice cannot approve app1
        res_approve = self.client.post(f"/api/v1/leaves/applications/{app1.id}/approve/", {})
        self.assertEqual(res_approve.status_code, status.HTTP_403_FORBIDDEN)

        # School Admin logs in: can see both app1 and app2, and can approve
        self.client.force_authenticate(user=self.admin_user)
        res_admin = self.client.get("/api/v1/leaves/applications/")
        self.assertEqual(res_admin.status_code, status.HTTP_200_OK)
        admin_ids = [a["id"] for a in res_admin.data["results"]]
        self.assertIn(str(app1.id), admin_ids)
        self.assertIn(str(app2.id), admin_ids)

    def test_unpaid_leave_does_not_consume_paid_balance(self):
        """Unpaid leave application is tracked without debiting the paid leave allocation."""
        get_or_create_staff_allocation(self.staff1, self.casual_leave, self.academic_year)
        today = timezone.localdate()
        future_date = today + datetime.timedelta(days=40)
        while future_date.weekday() >= 5:
            future_date += datetime.timedelta(days=1)

        app_unpaid = create_leave_application(
            staff=self.staff1,
            leave_type=self.unpaid_leave,
            academic_year=self.academic_year,
            start_date=future_date,
            end_date=future_date,
            reason="Leave without pay",
            user=self.teacher_user
        )
        approve_leave_application(app_unpaid.id, decided_by=self.admin_user)

        # Paid leave balance remains completely intact at 12.0
        bal = get_staff_leave_balance(self.staff1, self.casual_leave, self.academic_year)
        self.assertEqual(bal["approved_days"], Decimal('0.0'))
        self.assertEqual(bal["remaining_balance"], Decimal('12.0'))

        # Attendance marked ON_LEAVE
        att = StaffAttendance.objects.filter(staff=self.staff1, date=future_date).first()
        self.assertIsNotNone(att)
        self.assertEqual(att.status, StaffAttendance.StatusChoices.ON_LEAVE)

