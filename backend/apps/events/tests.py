import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActivityLog, ModuleChoices, ActionChoices
from alumni.models import PassingOutBatch, AlumniProfile
from holidays.models import Holiday, HolidayCategory
from parents.models import Family, Guardian
from staff.models import StaffCategory, Designation, Staff, ClassTeacherAssignment
from students.models import Student, StudentEnrolment
from notices.models import Notice, NoticeRole, NoticeStatus
from notices.selectors import notices_for_user

from events.models import (
    Event,
    EventAttachment,
    EventCategory,
    EventStatus,
    AudienceRole,
    AttachmentFileType,
)
from events.aggregator import calendar_registry, calendar_items_for_user
from events.services import (
    create_event,
    update_event,
    cancel_event,
    delete_event,
    add_event_attachment,
    delete_event_attachment,
)

User = get_user_model()


class EventModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # 1. Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.principal_group, _ = Group.objects.get_or_create(name='Principal')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.staff_group, _ = Group.objects.get_or_create(name='Staff')
        self.student_group, _ = Group.objects.get_or_create(name='Student')
        self.parent_group, _ = Group.objects.get_or_create(name='Parent')

        # 2. Users
        self.admin_user = User.objects.create_user(username='admin_user', password='password123', first_name='Admin')
        self.admin_user.groups.add(self.admin_group)

        self.principal_user = User.objects.create_user(username='principal_user', password='password123', first_name='Principal')
        self.principal_user.groups.add(self.principal_group)

        self.teacher_user = User.objects.create_user(username='teacher_user', password='password123', first_name='Teacher')
        self.teacher_user.groups.add(self.teacher_group)

        self.other_teacher_user = User.objects.create_user(username='other_teacher', password='password123', first_name='OtherTeacher')
        self.other_teacher_user.groups.add(self.teacher_group)

        self.staff_user = User.objects.create_user(username='staff_user', password='password123', first_name='StaffMember')
        self.staff_user.groups.add(self.staff_group)

        self.student_user = User.objects.create_user(username='student_user', password='password123', first_name='Student')
        self.student_user.groups.add(self.student_group)

        self.alumni_user = User.objects.create_user(username='alumni_user', password='password123', first_name='Alumnus')
        self.alumni_user.groups.add(self.student_group)

        self.parent_user = User.objects.create_user(username='parent_user', password='password123', first_name='Parent')
        self.parent_user.groups.add(self.parent_group)

        # 3. Academics
        self.ay = AcademicYear.objects.create(
            name="2025-2026",
            start_date=datetime.date(2025, 4, 1),
            end_date=datetime.date(2026, 3, 31),
            is_active=True
        )
        self.grade_9 = ClassGrade.objects.create(name="Class 9", display_order=9)
        self.grade_10 = ClassGrade.objects.create(name="Class 10", display_order=10)

        self.class_9 = AcademicClass.objects.create(academic_year=self.ay, class_grade=self.grade_9)
        self.class_10 = AcademicClass.objects.create(academic_year=self.ay, class_grade=self.grade_10)

        self.sec_9a = Section.objects.create(academic_class=self.class_9, name="A")
        self.sec_10a = Section.objects.create(academic_class=self.class_10, name="A")

        # 4. Staff profiles
        self.teaching_cat = StaffCategory.objects.create(name="Teaching", code="TEACHING", is_teaching=True)
        self.non_teaching_cat = StaffCategory.objects.create(name="Administrative", code="ADMIN", is_teaching=False)
        self.desig_teacher = Designation.objects.create(name="PGT Mathematics")
        self.desig_clerk = Designation.objects.create(name="Accountant")

        self.staff_teacher = Staff.objects.create(
            employee_id="TCH-001",
            full_name="John Teacher",
            user=self.teacher_user,
            category=self.teaching_cat,
            designation=self.desig_teacher,
            joining_date=datetime.date(2023, 1, 1),
            mobile_number="9876543210",
            employment_status=Staff.EmploymentStatus.ACTIVE
        )

        self.staff_other_teacher = Staff.objects.create(
            employee_id="TCH-002",
            full_name="Other Teacher",
            user=self.other_teacher_user,
            category=self.teaching_cat,
            designation=self.desig_teacher,
            joining_date=datetime.date(2023, 1, 1),
            mobile_number="9876543211",
            employment_status=Staff.EmploymentStatus.ACTIVE
        )

        self.staff_non_teaching = Staff.objects.create(
            employee_id="STF-001",
            full_name="Clerk Staff",
            user=self.staff_user,
            category=self.non_teaching_cat,
            designation=self.desig_clerk,
            joining_date=datetime.date(2023, 1, 1),
            mobile_number="9876543212",
            employment_status=Staff.EmploymentStatus.ACTIVE
        )

        # Teacher assignment: John Teacher assigned to Class 9 (via Section 9A)
        self.cta = ClassTeacherAssignment.objects.create(
            academic_year=self.ay,
            section=self.sec_9a,
            teacher=self.staff_teacher
        )

        # 5. Student & Parent setup
        self.family = Family.objects.create(family_label="Sharma Family")
        self.guardian = Guardian.objects.create(
            family=self.family,
            full_name="Parent Sharma",
            mobile_number="9876511111",
            user=self.parent_user
        )
        self.family.primary_guardian = self.guardian
        self.family.save()

        # Current student in Class 9
        self.student = Student.objects.create(
            admission_number="ADM-001",
            first_name="Aarav",
            last_name="Sharma",
            date_of_birth=datetime.date(2010, 5, 10),
            gender=Student.GenderChoices.MALE,
            family=self.family,
            user=self.student_user,
            status=Student.StatusChoices.ACTIVE
        )
        self.enrolment = StudentEnrolment.objects.create(
            student=self.student,
            academic_year=self.ay,
            academic_class=self.class_9,
            section=self.sec_9a,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )

        # Alumni student setup
        self.alumni_student = Student.objects.create(
            admission_number="ADM-000-ALUM",
            first_name="Rohan",
            last_name="Verma",
            date_of_birth=datetime.date(2005, 1, 1),
            gender=Student.GenderChoices.MALE,
            user=self.alumni_user,
            status=Student.StatusChoices.LEFT
        )
        self.batch_2024 = PassingOutBatch.objects.create(
            name="Batch of 2024",
            graduating_academic_year=self.ay,
            graduating_class=self.class_10,
            created_by=self.admin_user,
        )
        self.alumni_profile = AlumniProfile.objects.create(
            student=self.alumni_student,
            batch=self.batch_2024,
            promoted_by=self.admin_user,
        )

        # 6. Holiday setup
        self.holiday_cat = HolidayCategory.objects.create(name="National Holiday", code="NATIONAL")
        self.holiday = Holiday.objects.create(
            name="Independence Day",
            category=self.holiday_cat,
            academic_year=self.ay,
            start_date=datetime.date(2025, 8, 15),
            end_date=datetime.date(2025, 8, 15),
            is_active=True
        )

        self.now = timezone.now()

    def test_create_draft_and_published_and_effective_status(self):
        """Test event creation as draft and published, and read-time status."""
        start = self.now + datetime.timedelta(days=2)
        end = start + datetime.timedelta(hours=3)

        # 1. Draft event
        draft_event = create_event(
            title="Draft Sports Meet",
            category=EventCategory.SPORTS,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            save_as_draft=True,
            user=self.admin_user,
        )
        self.assertEqual(draft_event.status, EventStatus.DRAFT)
        self.assertEqual(draft_event.effective_status, EventStatus.DRAFT)
        # Verify draft creation is NOT logged to ActivityLog per spec
        self.assertFalse(ActivityLog.objects.filter(entity_id=str(draft_event.id)).exists())

        # 2. Published event
        pub_event = create_event(
            title="Annual Science Exhibition",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT, AudienceRole.PARENT],
            save_as_draft=False,
            user=self.admin_user,
        )
        self.assertEqual(pub_event.status, EventStatus.PUBLISHED)
        self.assertEqual(pub_event.effective_status, EventStatus.PUBLISHED)
        # Verify published event is logged
        log_entry = ActivityLog.objects.filter(
            entity_id=str(pub_event.id),
            action=ActionChoices.EVENT_PUBLISHED
        ).first()
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.module, ModuleChoices.EVENTS)

    def test_validation_rules_and_teacher_scope(self):
        """Test date validation, targeting rules, and teacher scoping restrictions."""
        start = self.now + datetime.timedelta(days=1)
        end = start - datetime.timedelta(hours=1)

        # 1. End date before start date
        with self.assertRaises(ValidationError):
            create_event(
                title="Invalid Date Event",
                category=EventCategory.ACADEMIC,
                start_at=start,
                end_at=end,
                audience_roles=[AudienceRole.STUDENT],
                user=self.admin_user,
            )

        # 2. ALL in roles with non-empty classes
        valid_end = start + datetime.timedelta(hours=2)
        with self.assertRaises(ValidationError):
            create_event(
                title="Invalid All with Classes",
                category=EventCategory.ACADEMIC,
                start_at=start,
                end_at=valid_end,
                audience_roles=[AudienceRole.ALL],
                audience_classes=[self.class_9],
                user=self.admin_user,
            )

        # 3. STAFF or ALUMNI with non-empty classes
        with self.assertRaises(ValidationError):
            create_event(
                title="Staff with Classes",
                category=EventCategory.MEETING,
                start_at=start,
                end_at=valid_end,
                audience_roles=[AudienceRole.STAFF],
                audience_classes=[self.class_9],
                user=self.admin_user,
            )

        # 4. Teacher scope: unallowed category (e.g. CULTURAL)
        with self.assertRaises(ValidationError):
            create_event(
                title="Teacher Cultural Event",
                category=EventCategory.CULTURAL,
                start_at=start,
                end_at=valid_end,
                audience_roles=[AudienceRole.STUDENT],
                audience_classes=[self.class_9],
                user=self.teacher_user,
            )

        # 5. Teacher scope: unallowed role (e.g. STAFF)
        with self.assertRaises(ValidationError):
            create_event(
                title="Teacher Staff Meeting",
                category=EventCategory.OTHER,
                start_at=start,
                end_at=valid_end,
                audience_roles=[AudienceRole.STAFF],
                audience_classes=[self.class_9],
                user=self.teacher_user,
            )

        # 6. Teacher scope: unassigned class (Class 10)
        with self.assertRaises(ValidationError):
            create_event(
                title="Teacher Class 10 Event",
                category=EventCategory.ACADEMIC,
                start_at=start,
                end_at=valid_end,
                audience_roles=[AudienceRole.STUDENT],
                audience_classes=[self.class_10],
                user=self.teacher_user,
            )

        # 7. Teacher scope: empty classes
        with self.assertRaises(ValidationError):
            create_event(
                title="Teacher Empty Classes",
                category=EventCategory.ACADEMIC,
                start_at=start,
                end_at=valid_end,
                audience_roles=[AudienceRole.STUDENT],
                audience_classes=[],
                user=self.teacher_user,
            )

        # 8. Teacher scope: valid assigned Class 9 + ACADEMIC + STUDENT -> succeeds
        teacher_event = create_event(
            title="Math Remedial Class",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=valid_end,
            audience_roles=[AudienceRole.STUDENT],
            audience_classes=[self.class_9],
            user=self.teacher_user,
        )
        self.assertEqual(teacher_event.title, "Math Remedial Class")
        self.assertEqual(teacher_event.author, self.teacher_user)

    def test_edit_event_lifecycle_and_diff_logging(self):
        """Test editing event, tracking edited_at, and recording ActivityLog with diffs."""
        start = self.now + datetime.timedelta(days=3)
        end = start + datetime.timedelta(hours=2)

        event = create_event(
            title="Initial Title",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            save_as_draft=False,
            user=self.admin_user,
        )
        self.assertIsNone(event.edited_at)

        # Update event
        updated = update_event(
            event=event,
            data={'title': "Revised Title", 'location': "Auditorium"},
            user=self.admin_user,
        )
        self.assertEqual(updated.title, "Revised Title")
        self.assertEqual(updated.location, "Auditorium")
        self.assertIsNotNone(updated.edited_at)
        self.assertEqual(updated.last_edited_by, self.admin_user)

        # Check ActivityLog
        log_entry = ActivityLog.objects.filter(
            entity_id=str(event.id),
            action=ActionChoices.EVENT_EDITED
        ).first()
        self.assertIsNotNone(log_entry)
        self.assertIn("Revised Title", log_entry.description)

        # Transition Draft -> Published
        draft = create_event(
            title="Draft Exam",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            save_as_draft=True,
            user=self.admin_user,
        )
        pub_draft = update_event(
            event=draft,
            data={'save_as_draft': False},
            user=self.admin_user,
        )
        self.assertEqual(pub_draft.status, EventStatus.PUBLISHED)
        pub_log = ActivityLog.objects.filter(
            entity_id=str(draft.id),
            action=ActionChoices.EVENT_PUBLISHED
        ).first()
        self.assertIsNotNone(pub_log)

    def test_cancel_event_lifecycle(self):
        """Test event cancellation requiring reason, idempotency, and activity logging."""
        start = self.now + datetime.timedelta(days=4)
        end = start + datetime.timedelta(hours=2)

        event = create_event(
            title="Rainy Day Sports",
            category=EventCategory.SPORTS,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            user=self.admin_user,
        )

        # Missing reason raises error
        with self.assertRaises(ValidationError):
            cancel_event(event=event, cancel_reason="", user=self.admin_user)

        # Valid cancellation
        cancelled = cancel_event(
            event=event,
            cancel_reason="Cancelled due to heavy rainfall",
            user=self.admin_user,
        )
        self.assertEqual(cancelled.status, EventStatus.CANCELLED)
        self.assertEqual(cancelled.cancel_reason, "Cancelled due to heavy rainfall")
        self.assertIsNotNone(cancelled.cancelled_at)
        self.assertEqual(cancelled.cancelled_by, self.admin_user)

        # ActivityLog verification
        log_entry = ActivityLog.objects.filter(
            entity_id=str(event.id),
            action=ActionChoices.EVENT_CANCELLED
        ).first()
        self.assertIsNotNone(log_entry)
        self.assertIn("heavy rainfall", log_entry.description)

        # Idempotency: calling cancel again does not fail
        same = cancel_event(event=event, cancel_reason="Other reason", user=self.admin_user)
        self.assertEqual(same.cancel_reason, "Cancelled due to heavy rainfall")

    def test_delete_event_with_attachments_and_pre_delete_logging(self):
        """Test hard delete: ActivityLog pre-deletion, unlinking storage files, and DB cleanup."""
        start = self.now + datetime.timedelta(days=5)
        end = start + datetime.timedelta(hours=2)

        event = create_event(
            title="Event To Delete",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            user=self.admin_user,
        )

        # Add attachment
        dummy_file = SimpleUploadedFile("agenda.pdf", b"%PDF-1.4 dummy content", content_type="application/pdf")
        att = add_event_attachment(event=event, file=dummy_file, user=self.admin_user)
        self.assertTrue(att.file.storage.exists(att.file.name))

        event_id = str(event.id)
        file_path = att.file.name

        # Delete event
        delete_event(event=event, user=self.admin_user)

        # Verify ActivityLog was recorded BEFORE deletion with required metadata
        log_entry = ActivityLog.objects.filter(
            entity_id=event_id,
            action=ActionChoices.EVENT_DELETED
        ).first()
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.metadata['title'], "Event To Delete")
        self.assertEqual(log_entry.metadata['attachment_count'], 1)

        # Storage file unlinked
        self.assertFalse(att.file.storage.exists(file_path))

        # DB rows gone
        self.assertFalse(Event.objects.filter(id=event_id).exists())
        self.assertFalse(EventAttachment.objects.filter(id=att.id).exists())

    def test_attachment_limits_and_validation(self):
        """Test attachment size limit, allowed extensions, and max count (5)."""
        start = self.now + datetime.timedelta(days=6)
        end = start + datetime.timedelta(hours=2)

        event = create_event(
            title="Attachment Event",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            user=self.admin_user,
        )

        # 1. Invalid extension
        exe_file = SimpleUploadedFile("virus.exe", b"executable", content_type="application/x-msdownload")
        with self.assertRaises(ValidationError):
            add_event_attachment(event=event, file=exe_file, user=self.admin_user)

        # 2. Oversized file (> 5 MB)
        big_file = SimpleUploadedFile("huge.pdf", b"a" * (5 * 1024 * 1024 + 10), content_type="application/pdf")
        with self.assertRaises(ValidationError):
            add_event_attachment(event=event, file=big_file, user=self.admin_user)

        # 3. Add 5 valid attachments
        for i in range(5):
            valid_file = SimpleUploadedFile(f"file_{i}.png", b"image data", content_type="image/png")
            add_event_attachment(event=event, file=valid_file, user=self.admin_user)

        # 4. 6th attachment exceeds limit
        sixth_file = SimpleUploadedFile("file_6.png", b"image data", content_type="image/png")
        with self.assertRaises(ValidationError):
            add_event_attachment(event=event, file=sixth_file, user=self.admin_user)

    def test_calendar_aggregator_and_extensibility(self):
        """Test calendar aggregator: merge event + holiday, exclude draft, include cancelled, sort, and mock source."""
        dt_from = timezone.make_aware(datetime.datetime(2025, 8, 1, 0, 0, 0))
        dt_to = timezone.make_aware(datetime.datetime(2025, 8, 31, 23, 59, 59))

        # 1. Published event in August
        pub_event = create_event(
            title="August Orientation",
            category=EventCategory.ACADEMIC,
            start_at=timezone.make_aware(datetime.datetime(2025, 8, 10, 10, 0, 0)),
            end_at=timezone.make_aware(datetime.datetime(2025, 8, 10, 12, 0, 0)),
            audience_roles=[AudienceRole.ALL],
            user=self.admin_user,
        )

        # 2. Cancelled event in August
        canc_event = create_event(
            title="August Trek",
            category=EventCategory.SPORTS,
            start_at=timezone.make_aware(datetime.datetime(2025, 8, 20, 8, 0, 0)),
            end_at=timezone.make_aware(datetime.datetime(2025, 8, 20, 17, 0, 0)),
            audience_roles=[AudienceRole.ALL],
            user=self.admin_user,
        )
        cancel_event(event=canc_event, cancel_reason="Bad weather", user=self.admin_user)

        # 3. Draft event in August (must be excluded)
        create_event(
            title="Secret August Meeting",
            category=EventCategory.MEETING,
            start_at=timezone.make_aware(datetime.datetime(2025, 8, 5, 9, 0, 0)),
            end_at=timezone.make_aware(datetime.datetime(2025, 8, 5, 10, 0, 0)),
            audience_roles=[AudienceRole.ALL],
            save_as_draft=True,
            user=self.admin_user,
        )

        # Fetch calendar items for student
        items = calendar_items_for_user(self.student_user, dt_from, dt_to)

        # Should contain: Orientation (event), Independence Day (holiday), Trek (cancelled event)
        titles = [i['title'] for i in items]
        self.assertIn("August Orientation", titles)
        self.assertIn("Independence Day", titles)
        self.assertIn("August Trek", titles)
        self.assertNotIn("Secret August Meeting", titles)

        # Check sorted by start_at asc
        start_ats = [i['start_at'] for i in items]
        self.assertEqual(start_ats, sorted(start_ats))

        # Check item shape
        hol_item = next(i for i in items if i['source'] == 'holiday')
        self.assertEqual(hol_item['category'], 'HOLIDAY')
        self.assertTrue(hol_item['is_all_day'])
        self.assertEqual(hol_item['detail_url'], "")

        canc_item = next(i for i in items if i['title'] == 'August Trek')
        self.assertEqual(canc_item['status'], EventStatus.CANCELLED)

        # Range > 366 days raises error
        with self.assertRaises(ValidationError):
            calendar_items_for_user(
                self.student_user,
                dt_from,
                dt_from + datetime.timedelta(days=367)
            )

        # Extensibility test: register mock source (e.g. Examination source)
        def mock_exam_source(user, d_from, d_to):
            return [{
                "id": "exam:mock-1",
                "source": "examination",
                "title": "Midterm Examination",
                "start_at": timezone.make_aware(datetime.datetime(2025, 8, 25, 9, 0, 0)).isoformat(),
                "end_at": timezone.make_aware(datetime.datetime(2025, 8, 25, 12, 0, 0)).isoformat(),
                "is_all_day": False,
                "category": "ACADEMIC",
                "location": "Exam Hall A",
                "status": "PUBLISHED",
                "detail_url": "/exams/1",
            }]

        calendar_registry.register(mock_exam_source)
        try:
            extended_items = calendar_items_for_user(self.student_user, dt_from, dt_to)
            ext_titles = [i['title'] for i in extended_items]
            self.assertIn("Midterm Examination", ext_titles)
        finally:
            calendar_registry.unregister(mock_exam_source)

    def test_portal_targeting_and_read_isolation(self):
        """Test portal visibility: role + class targeting and 404 for non-targeted users."""
        start = self.now + datetime.timedelta(days=1)
        end = start + datetime.timedelta(hours=2)

        # Class 9 specific event
        c9_event = create_event(
            title="Class 9 Science Fair",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT, AudienceRole.PARENT],
            audience_classes=[self.class_9],
            user=self.admin_user,
        )

        # Class 10 specific event
        c10_event = create_event(
            title="Class 10 Board Prep",
            category=EventCategory.ACADEMIC,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.STUDENT],
            audience_classes=[self.class_10],
            user=self.admin_user,
        )

        # Alumni specific event
        alumni_event = create_event(
            title="Alumni Reunion 2026",
            category=EventCategory.CULTURAL,
            start_at=start,
            end_at=end,
            audience_roles=[AudienceRole.ALUMNI],
            user=self.admin_user,
        )

        # 1. Student in Class 9 queries portal
        self.client.force_authenticate(user=self.student_user)
        res_list = self.client.get('/api/v1/portal/events/')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        ids = [item['id'] for item in res_list.data['results']]
        self.assertIn(str(c9_event.id), ids)
        self.assertNotIn(str(c10_event.id), ids)
        self.assertNotIn(str(alumni_event.id), ids)

        # Detail of targeted event succeeds
        res_c9 = self.client.get(f'/api/v1/portal/events/{c9_event.id}/')
        self.assertEqual(res_c9.status_code, status.HTTP_200_OK)

        # Detail of non-targeted Class 10 event returns 404
        res_c10 = self.client.get(f'/api/v1/portal/events/{c10_event.id}/')
        self.assertEqual(res_c10.status_code, status.HTTP_404_NOT_FOUND)

        # 2. Alumni queries portal
        self.client.force_authenticate(user=self.alumni_user)
        res_alum = self.client.get('/api/v1/portal/events/')
        alum_ids = [item['id'] for item in res_alum.data['results']]
        self.assertIn(str(alumni_event.id), alum_ids)
        self.assertNotIn(str(c9_event.id), alum_ids)

        # 3. Parent queries portal (child is in Class 9)
        self.client.force_authenticate(user=self.parent_user)
        res_parent = self.client.get('/api/v1/portal/events/')
        parent_ids = [item['id'] for item in res_parent.data['results']]
        self.assertIn(str(c9_event.id), parent_ids)
        self.assertNotIn(str(c10_event.id), parent_ids)

    def test_permission_matrix(self):
        """Test RBAC across School Admin, Principal, Teacher, Student, Parent, Staff."""
        start = self.now + datetime.timedelta(days=2)
        end = start + datetime.timedelta(hours=2)

        # 1. Admin creates event
        self.client.force_authenticate(user=self.admin_user)
        res_admin = self.client.post('/api/v1/events/', {
            'title': "Admin Event",
            'category': "ACADEMIC",
            'start_at': start.isoformat(),
            'end_at': end.isoformat(),
            'audience_roles': ["ALL"],
        }, format='json')
        self.assertEqual(res_admin.status_code, status.HTTP_201_CREATED)
        admin_event_id = res_admin.data['id']

        # 2. Principal edits admin's event
        self.client.force_authenticate(user=self.principal_user)
        res_princ = self.client.patch(f'/api/v1/events/{admin_event_id}/', {
            'location': "Main Hall"
        }, format='json')
        self.assertEqual(res_princ.status_code, status.HTTP_200_OK)

        # 3. Teacher creates event in own assigned class
        self.client.force_authenticate(user=self.teacher_user)
        res_tch = self.client.post('/api/v1/events/', {
            'title': "Teacher Class 9 Review",
            'category': "ACADEMIC",
            'start_at': start.isoformat(),
            'end_at': end.isoformat(),
            'audience_roles': ["STUDENT"],
            'audience_classes': [str(self.class_9.id)],
        }, format='json')
        self.assertEqual(res_tch.status_code, status.HTTP_201_CREATED)
        tch_event_id = res_tch.data['id']

        # 4. Teacher tries to edit Admin's event -> 404 or 403
        res_tch_edit_admin = self.client.patch(f'/api/v1/events/{admin_event_id}/', {
            'title': "Hacked Title"
        }, format='json')
        self.assertIn(res_tch_edit_admin.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

        # 5. Teacher management list only shows own event
        res_tch_list = self.client.get('/api/v1/events/')
        self.assertEqual(res_tch_list.status_code, status.HTTP_200_OK)
        tch_list_ids = [item['id'] for item in res_tch_list.data['results']]
        self.assertIn(tch_event_id, tch_list_ids)
        self.assertNotIn(admin_event_id, tch_list_ids)

        # 6. Student cannot access management endpoint -> 403
        self.client.force_authenticate(user=self.student_user)
        res_stud = self.client.get('/api/v1/events/')
        self.assertEqual(res_stud.status_code, status.HTTP_403_FORBIDDEN)

        res_stud_post = self.client.post('/api/v1/events/', {
            'title': "Student Prank Event",
            'category': "ACADEMIC",
            'start_at': start.isoformat(),
            'end_at': end.isoformat(),
            'audience_roles': ["ALL"],
        }, format='json')
        self.assertEqual(res_stud_post.status_code, status.HTTP_403_FORBIDDEN)

        # 7. Student can access calendar aggregator
        res_stud_cal = self.client.get(f'/api/v1/calendar/?from={start.isoformat()}&to={end.isoformat()}')
        self.assertEqual(res_stud_cal.status_code, status.HTTP_200_OK)

    def test_shared_targeting_notice_board_compatibility(self):
        """Verifies that Notice Board targeting selector extraction to core.targeting works cleanly."""
        notice = Notice.objects.create(
            title="School Closed Tomorrow",
            body_markdown="All classes cancelled.",
            target_roles=[NoticeRole.STUDENT],
            publish_at=self.now - datetime.timedelta(hours=1),
            status=NoticeStatus.PUBLISHED,
            author=self.admin_user,
        )
        notice.target_classes.add(self.class_9)

        # Student in Class 9 should see notice
        student_notices = notices_for_user(self.student_user, self.now)
        self.assertIn(notice, student_notices)

        # Alumni should NOT see notice
        alumni_notices = notices_for_user(self.alumni_user, self.now)
        self.assertNotIn(notice, alumni_notices)
