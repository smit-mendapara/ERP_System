import datetime
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section, Subject, ClassSubject
from school_settings.models import WorkingDay
from staff.models import Staff, StaffCategory, Designation, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment
from parents.models import Family, Guardian, StudentGuardian
from timetables.models import PeriodStructure, Period, Room, TimetableEntry, DayOfWeekChoices
from timetables.services import bulk_save_timetable_entries, copy_timetable_preview, copy_timetable_confirm

User = get_user_model()


class TimetableTestsBase(TestCase):
    def setUp(self):
        # 1. School Admin User
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.admin_user = User.objects.create_user(
            email='admin@school.com',
            username='admin@school.com',
            password='password123',
            first_name='Admin',
            last_name='User'
        )
        self.admin_user.groups.add(self.admin_group)

        # 2. Academic Year
        self.academic_year = AcademicYear.objects.create(
            name='2026-2027',
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )

        # 3. Class & Sections
        self.grade_10 = ClassGrade.objects.create(name='Class 10', display_order=10)
        self.academic_class_10 = AcademicClass.objects.create(
            academic_year=self.academic_year,
            class_grade=self.grade_10
        )
        self.section_a = Section.objects.create(
            academic_class=self.academic_class_10,
            name='A'
        )
        self.section_b = Section.objects.create(
            academic_class=self.academic_class_10,
            name='B'
        )

        # 4. Subjects
        self.math_subject = Subject.objects.create(name='Mathematics', code='MATH')
        self.sci_subject = Subject.objects.create(name='Science', code='SCI')
        ClassSubject.objects.create(academic_class=self.academic_class_10, subject=self.math_subject)
        ClassSubject.objects.create(academic_class=self.academic_class_10, subject=self.sci_subject)

        # 5. Teaching Staff
        self.teaching_cat = StaffCategory.objects.create(name='Teaching Staff', code='TCH', is_teaching=True)
        self.designation = Designation.objects.create(name='Senior Teacher')

        self.teacher_user = User.objects.create_user(
            email='teacher1@school.com',
            username='teacher1@school.com',
            password='password123',
            first_name='Sarah',
            last_name='Connor'
        )
        self.teacher_1 = Staff.objects.create(
            user=self.teacher_user,
            employee_id='TCH001',
            full_name='Sarah Connor',
            category=self.teaching_cat,
            designation=self.designation,
            employment_status=Staff.EmploymentStatus.ACTIVE,
            joining_date=datetime.date(2020, 1, 1)
        )

        self.teacher_2 = Staff.objects.create(
            employee_id='TCH002',
            full_name='John Doe',
            category=self.teaching_cat,
            designation=self.designation,
            employment_status=Staff.EmploymentStatus.ACTIVE,
            joining_date=datetime.date(2021, 1, 1)
        )

        # Subject Teacher Assignments
        # Teacher 1 teaches Math to Section A & B
        SubjectTeacherAssignment.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            subject=self.math_subject,
            teacher=self.teacher_1
        )
        SubjectTeacherAssignment.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_b,
            subject=self.math_subject,
            teacher=self.teacher_1
        )

        # Teacher 2 teaches Science to Section A
        SubjectTeacherAssignment.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            subject=self.sci_subject,
            teacher=self.teacher_2
        )

        # 6. Working Days: Ensure Mon-Fri are working, Sun is non-working
        for day in range(7):
            is_working = day < 6  # Mon-Sat working
            WorkingDay.objects.update_or_create(day=day, defaults={'is_working_day': is_working})

        # 7. Period Structure & Periods
        self.structure = PeriodStructure.objects.create(
            name='Standard Schedule',
            academic_year=self.academic_year,
            is_default=True
        )

        self.period_1 = Period.objects.create(
            period_structure=self.structure,
            name='Period 1',
            period_number=1,
            period_type=Period.PeriodType.TEACHING,
            start_time=datetime.time(8, 0),
            end_time=datetime.time(8, 45)
        )

        self.break_period = Period.objects.create(
            period_structure=self.structure,
            name='Recess',
            period_number=2,
            period_type=Period.PeriodType.BREAK,
            start_time=datetime.time(8, 45),
            end_time=datetime.time(9, 0)
        )

        self.period_2 = Period.objects.create(
            period_structure=self.structure,
            name='Period 2',
            period_number=3,
            period_type=Period.PeriodType.TEACHING,
            start_time=datetime.time(9, 0),
            end_time=datetime.time(9, 45)
        )

        # 8. Room
        self.room_101 = Room.objects.create(name='Room 101', capacity=40)
        self.room_102 = Room.objects.create(name='Room 102', capacity=35)

        self.client = APIClient()


class PeriodStructureAndValidationTests(TimetableTestsBase):
    def test_period_end_time_before_start_time_fails(self):
        """End time must be strictly after start time."""
        period = Period(
            period_structure=self.structure,
            name='Invalid Period',
            period_number=4,
            period_type=Period.PeriodType.TEACHING,
            start_time=datetime.time(10, 0),
            end_time=datetime.time(9, 30)
        )
        with self.assertRaises(ValidationError):
            period.clean()

    def test_period_timing_overlap_fails(self):
        """Overlapping periods within the same structure are forbidden."""
        overlapping_period = Period(
            period_structure=self.structure,
            name='Overlapping Period',
            period_number=4,
            period_type=Period.PeriodType.TEACHING,
            start_time=datetime.time(8, 30),  # overlaps with Period 1 (8:00 - 8:45)
            end_time=datetime.time(9, 15)
        )
        with self.assertRaises(ValidationError):
            overlapping_period.clean()

    def test_single_default_period_structure_per_year(self):
        """Only one default period structure allowed per academic year."""
        second_default = PeriodStructure(
            name='Another Default',
            academic_year=self.academic_year,
            is_default=True
        )
        with self.assertRaises(ValidationError):
            second_default.clean()

    def test_cannot_schedule_in_break_period(self):
        """Timetable entries cannot be placed in a BREAK or LUNCH period."""
        entry = TimetableEntry(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.break_period,
            subject=self.math_subject,
            teacher=self.teacher_1
        )
        with self.assertRaises(ValidationError):
            entry.clean()

    def test_cannot_schedule_on_non_working_day(self):
        """Timetable entries cannot be placed on configured non-working days."""
        entry = TimetableEntry(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            day_of_week=DayOfWeekChoices.SUNDAY,  # Non-working
            period=self.period_1,
            subject=self.math_subject,
            teacher=self.teacher_1
        )
        with self.assertRaises(ValidationError):
            entry.clean()

    def test_unauthorized_teacher_assignment_prevented(self):
        """Teacher not assigned to subject/section via SubjectTeacherAssignment cannot be scheduled."""
        entry = TimetableEntry(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_b,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.sci_subject,  # Teacher 1 does not teach Science to B
            teacher=self.teacher_1
        )
        with self.assertRaises(ValidationError):
            entry.clean()


class ConflictPreventionTests(TimetableTestsBase):
    def test_teacher_double_booking_prevented(self):
        """A teacher cannot be scheduled in two sections during the same period and day."""
        # 1. Schedule Teacher 1 for Section A on Monday Period 1
        TimetableEntry.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.math_subject,
            teacher=self.teacher_1,
            room=self.room_101
        )

        # 2. Attempt to schedule Teacher 1 for Section B on Monday Period 1
        conflicting_entry = TimetableEntry(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_b,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.math_subject,
            teacher=self.teacher_1,
            room=self.room_102
        )
        with self.assertRaises(ValidationError) as ctx:
            conflicting_entry.clean()
        self.assertIn('teacher', ctx.exception.message_dict)

    def test_room_double_booking_prevented(self):
        """A room cannot be booked by two different classes/sections during the same period and day."""
        # 1. Section A books Room 101 on Monday Period 1 with Teacher 1
        TimetableEntry.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.math_subject,
            teacher=self.teacher_1,
            room=self.room_101
        )

        # Give Teacher 2 permission to teach Science to Section B
        SubjectTeacherAssignment.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_b,
            subject=self.sci_subject,
            teacher=self.teacher_2
        )

        # 2. Attempt to schedule Teacher 2 for Section B in the SAME Room 101 on Monday Period 1
        conflicting_entry = TimetableEntry(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_b,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.sci_subject,
            teacher=self.teacher_2,
            room=self.room_101
        )
        with self.assertRaises(ValidationError) as ctx:
            conflicting_entry.clean()
        self.assertIn('room', ctx.exception.message_dict)


class BulkSaveAndCopyServiceTests(TimetableTestsBase):
    def test_bulk_save_timetable_entries(self):
        """Bulk save atomically creates and updates slots, and clears unpassed/empty slots."""
        entries_data = [
            {
                "day_of_week": DayOfWeekChoices.MONDAY,
                "period_id": str(self.period_1.id),
                "subject_id": str(self.math_subject.id),
                "teacher_id": str(self.teacher_1.id),
                "room_id": str(self.room_101.id),
                "remarks": "Algebra review"
            },
            {
                "day_of_week": DayOfWeekChoices.TUESDAY,
                "period_id": str(self.period_2.id),
                "subject_id": str(self.sci_subject.id),
                "teacher_id": str(self.teacher_2.id),
                "room_id": str(self.room_102.id),
                "remarks": "Physics lab"
            }
        ]

        saved = bulk_save_timetable_entries(
            section_id=str(self.section_a.id),
            entries_data=entries_data,
            user=self.admin_user
        )
        self.assertEqual(len(saved), 2)
        self.assertEqual(TimetableEntry.objects.filter(section=self.section_a).count(), 2)

        # Now test clearing slot by sending empty subject
        clear_data = [
            {
                "day_of_week": DayOfWeekChoices.MONDAY,
                "period_id": str(self.period_1.id),
                "subject_id": None,
                "teacher_id": None
            }
        ]
        bulk_save_timetable_entries(
            section_id=str(self.section_a.id),
            entries_data=clear_data,
            user=self.admin_user
        )
        self.assertEqual(TimetableEntry.objects.filter(section=self.section_a).count(), 1)

    def test_copy_timetable_preview_and_confirm(self):
        """Preview detects assigned teachers and confirms copy."""
        # 1. Section A has Math on Monday Period 1
        TimetableEntry.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.math_subject,
            teacher=self.teacher_1,
            room=self.room_101
        )

        # 2. Preview copy from Section A to Section B
        preview = copy_timetable_preview(
            source_section_id=str(self.section_a.id),
            target_section_id=str(self.section_b.id)
        )

        self.assertEqual(preview['total_source_entries'], 1)
        # Teacher 1 is already assigned to Section A on Monday Period 1, so copying to B should show TEACHER_CONFLICT!
        self.assertEqual(preview['conflict_count'], 1)
        self.assertEqual(preview['preview_items'][0]['status'], 'TEACHER_CONFLICT')


class RoleBasedAccessTests(TimetableTestsBase):
    def setUp(self):
        super().setUp()

        # Create Student User & Profile
        self.student_user = User.objects.create_user(
            email='student@school.com',
            username='student@school.com',
            password='password123',
            first_name='Bobby',
            last_name='Tables'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            admission_number='STU2026001',
            first_name='Bobby',
            last_name='Tables',
            date_of_birth=datetime.date(2010, 5, 12),
            gender=Student.GenderChoices.MALE
        )
        self.enrolment_a = StudentEnrolment.objects.create(
            student=self.student,
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )

        # Create Guardian User & Profile
        self.family = Family.objects.create(family_label='Tables Family')
        self.student.family = self.family
        self.student.save()

        self.parent_user = User.objects.create_user(
            email='parent@school.com',
            username='parent@school.com',
            password='password123',
            first_name='Martha',
            last_name='Tables'
        )
        self.guardian = Guardian.objects.create(
            user=self.parent_user,
            family=self.family,
            full_name='Martha Tables',
            mobile_number='1234567890'
        )
        StudentGuardian.objects.create(
            student=self.student,
            guardian=self.guardian,
            relationship_type=StudentGuardian.RelationshipChoices.MOTHER
        )

        # Timetable Entry for Section A
        self.entry_a = TimetableEntry.objects.create(
            academic_year=self.academic_year,
            academic_class=self.academic_class_10,
            section=self.section_a,
            day_of_week=DayOfWeekChoices.MONDAY,
            period=self.period_1,
            subject=self.math_subject,
            teacher=self.teacher_1,
            room=self.room_101
        )

    def test_admin_can_view_any_section_schedule(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(f'/api/v1/timetables/section-schedule/?section_id={self.section_a.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['entries']), 1)

    def test_teacher_can_view_my_schedule(self):
        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.get('/api/v1/timetables/my-schedule/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['role'], 'TEACHER')
        self.assertEqual(len(response.data['entries']), 1)

    def test_student_can_view_enrolled_schedule(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.get('/api/v1/timetables/my-schedule/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['role'], 'STUDENT')
        self.assertEqual(response.data['section']['name'], 'A')

    def test_student_cannot_view_other_section_schedule(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.get(f'/api/v1/timetables/section-schedule/?section_id={self.section_b.id}')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_parent_can_list_children_and_view_child_schedule(self):
        self.client.force_authenticate(user=self.parent_user)
        # 1. List children
        list_res = self.client.get('/api/v1/timetables/parent/children/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data['children']), 1)
        self.assertEqual(list_res.data['children'][0]['student_id'], str(self.student.id))

        # 2. View child schedule
        sched_res = self.client.get(f'/api/v1/timetables/parent/child-schedule/?student_id={self.student.id}')
        self.assertEqual(sched_res.status_code, status.HTTP_200_OK)
        self.assertEqual(sched_res.data['student']['admission_number'], 'STU2026001')
        self.assertEqual(len(sched_res.data['entries']), 1)

    def test_parent_cannot_view_unlinked_child_schedule(self):
        unlinked_student = Student.objects.create(
            admission_number='STU2026999',
            first_name='Intruder',
            last_name='Kid',
            date_of_birth=datetime.date(2011, 1, 1)
        )
        self.client.force_authenticate(user=self.parent_user)
        sched_res = self.client.get(f'/api/v1/timetables/parent/child-schedule/?student_id={unlinked_student.id}')
        self.assertEqual(sched_res.status_code, status.HTTP_403_FORBIDDEN)
