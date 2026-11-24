import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActivityLog, ModuleChoices, ActionChoices
from alumni.models import PassingOutBatch, AlumniProfile
from parents.models import Family, Guardian
from staff.models import StaffCategory, Designation, Staff, ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment
from notices.models import (
    Notice,
    NoticeAttachment,
    NoticeRole,
    NoticeStatus,
    AttachmentFileType,
)
from notices.selectors import effective_status, notices_for_user, get_body_preview
from notices.services import (
    create_notice,
    update_notice,
    delete_notice,
    add_notice_attachment,
    delete_notice_attachment,
)

User = get_user_model()


class NoticeModuleTests(TestCase):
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
            roll_number="1",
            enrolment_date=datetime.date(2025, 4, 1),
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )

        # Alumni student (Class 10 graduate, Left)
        self.alumni_student = Student.objects.create(
            admission_number="ADM-002",
            first_name="Rohan",
            last_name="Verma",
            date_of_birth=datetime.date(2008, 1, 15),
            gender=Student.GenderChoices.MALE,
            user=self.alumni_user,
            status=Student.StatusChoices.LEFT
        )
        self.batch = PassingOutBatch.objects.create(
            name="Class 10 - Class of 2024",
            graduating_academic_year=self.ay,
            graduating_class=self.class_10,
            created_by=self.admin_user
        )
        self.alumni_profile = AlumniProfile.objects.create(
            student=self.alumni_student,
            batch=self.batch,
            promoted_by=self.admin_user
        )

    # =========================================================================
    # 1. Effective Status & Validation Tests
    # =========================================================================

    def test_effective_status_computation(self):
        now = timezone.now()
        one_day = datetime.timedelta(days=1)

        # 1. Draft
        n_draft = Notice.objects.create(
            title="Draft Notice",
            body_markdown="Draft body",
            target_roles=[NoticeRole.ALL],
            publish_at=now - one_day,
            status=NoticeStatus.DRAFT,
            author=self.admin_user
        )
        self.assertEqual(effective_status(n_draft, now), NoticeStatus.DRAFT)

        # 2. Scheduled (publish_at > now)
        n_sched = Notice.objects.create(
            title="Scheduled Notice",
            body_markdown="Future notice",
            target_roles=[NoticeRole.STUDENT],
            publish_at=now + one_day,
            status=NoticeStatus.SCHEDULED,
            author=self.admin_user
        )
        self.assertEqual(effective_status(n_sched, now), NoticeStatus.SCHEDULED)

        # 3. Published (publish_at <= now, expire_at null or future)
        n_pub = Notice.objects.create(
            title="Published Notice",
            body_markdown="Current notice",
            target_roles=[NoticeRole.ALL],
            publish_at=now - one_day,
            expire_at=now + one_day,
            status=NoticeStatus.PUBLISHED,
            author=self.admin_user
        )
        self.assertEqual(effective_status(n_pub, now), NoticeStatus.PUBLISHED)

        # 4. Expired (expire_at <= now)
        n_exp = Notice.objects.create(
            title="Expired Notice",
            body_markdown="Past notice",
            target_roles=[NoticeRole.ALL],
            publish_at=now - datetime.timedelta(days=10),
            expire_at=now - one_day,
            status=NoticeStatus.EXPIRED,
            author=self.admin_user
        )
        self.assertEqual(effective_status(n_exp, now), NoticeStatus.EXPIRED)

    def test_validation_rules(self):
        now = timezone.now()
        yesterday = now - datetime.timedelta(days=1)

        # Expire before publish rejected
        with self.assertRaises(Exception):
            create_notice(
                title="Bad Dates",
                body_markdown="Text",
                target_roles=[NoticeRole.ALL],
                publish_at=now,
                expire_at=yesterday,
                user=self.admin_user
            )

        # ALL forbids target_classes
        with self.assertRaises(Exception):
            create_notice(
                title="Bad ALL",
                body_markdown="Text",
                target_roles=[NoticeRole.ALL],
                target_classes=[self.class_9],
                publish_at=now,
                user=self.admin_user
            )

        # STAFF forbids target_classes
        with self.assertRaises(Exception):
            create_notice(
                title="Bad Staff",
                body_markdown="Text",
                target_roles=[NoticeRole.STAFF],
                target_classes=[self.class_9],
                publish_at=now,
                user=self.admin_user
            )

        # ALUMNI forbids target_classes
        with self.assertRaises(Exception):
            create_notice(
                title="Bad Alumni",
                body_markdown="Text",
                target_roles=[NoticeRole.ALUMNI],
                target_classes=[self.class_9],
                publish_at=now,
                user=self.admin_user
            )

    # =========================================================================
    # 2. Teacher Scope Validation
    # =========================================================================

    def test_teacher_scope_enforcement(self):
        now = timezone.now()

        # Teacher cannot target ALL, STAFF, or ALUMNI
        with self.assertRaises(Exception):
            create_notice(
                title="Teacher All",
                body_markdown="Text",
                target_roles=[NoticeRole.ALL],
                publish_at=now,
                user=self.teacher_user
            )

        with self.assertRaises(Exception):
            create_notice(
                title="Teacher Staff",
                body_markdown="Text",
                target_roles=[NoticeRole.STAFF],
                publish_at=now,
                user=self.teacher_user
            )

        # Teacher cannot publish without classes
        with self.assertRaises(Exception):
            create_notice(
                title="Teacher Empty Classes",
                body_markdown="Text",
                target_roles=[NoticeRole.STUDENT],
                target_classes=[],
                publish_at=now,
                user=self.teacher_user
            )

        # Teacher cannot publish to unassigned class (Class 10)
        with self.assertRaises(Exception):
            create_notice(
                title="Teacher Unassigned Class",
                body_markdown="Text",
                target_roles=[NoticeRole.STUDENT],
                target_classes=[self.class_10],
                publish_at=now,
                user=self.teacher_user
            )

        # Teacher can successfully publish to own assigned class (Class 9)
        n = create_notice(
            title="Class 9 Math Homework",
            body_markdown="Complete exercises 1 to 5.",
            target_roles=[NoticeRole.STUDENT, NoticeRole.PARENT],
            target_classes=[self.class_9],
            publish_at=now,
            user=self.teacher_user
        )
        self.assertEqual(n.status, NoticeStatus.PUBLISHED)
        self.assertEqual(list(n.target_classes.all()), [self.class_9])

    # =========================================================================
    # 3. Create, Edit, Delete Lifecycle & Activity Logs
    # =========================================================================

    def test_create_and_edit_notice_lifecycle(self):
        now = timezone.now()

        # 1. Create notice as draft
        n = create_notice(
            title="Annual Sports Day 2026",
            body_markdown="## Schedule of Events\nRunning races start at 9 AM.",
            target_roles=[NoticeRole.STUDENT, NoticeRole.PARENT],
            target_classes=[self.class_9],
            publish_at=now,
            save_as_draft=True,
            user=self.admin_user
        )
        self.assertEqual(n.status, NoticeStatus.DRAFT)
        self.assertFalse(n.is_edited)

        # Verify activity log
        log_create = ActivityLog.objects.filter(module=ModuleChoices.NOTICES, action=ActionChoices.NOTICE_CREATED).first()
        self.assertIsNotNone(log_create)
        self.assertIn("Saved notice draft", log_create.description)

        # 2. Edit notice: publish it and update body
        updated = update_notice(
            notice=n,
            title="Annual Sports Day 2026 - Final",
            body_markdown="## Updated Schedule\nRunning races start at 8:30 AM.",
            save_as_draft=False,
            user=self.admin_user
        )
        self.assertEqual(updated.status, NoticeStatus.PUBLISHED)
        self.assertTrue(updated.is_edited)
        self.assertEqual(updated.last_edited_by, self.admin_user)
        self.assertIsNotNone(updated.edited_at)

        # Verify activity log notice.edited
        log_edit = ActivityLog.objects.filter(module=ModuleChoices.NOTICES, action=ActionChoices.NOTICE_EDITED).first()
        self.assertIsNotNone(log_edit)
        self.assertIn("title", log_edit.changes)
        self.assertIn("body_markdown", log_edit.changes)

    def test_delete_notice_and_attachments(self):
        now = timezone.now()
        notice = create_notice(
            title="Picnic Announcement",
            body_markdown="Picnic details.",
            target_roles=[NoticeRole.STUDENT],
            publish_at=now,
            user=self.admin_user
        )

        dummy_file = SimpleUploadedFile("schedule.pdf", b"%PDF-1.4 dummy", content_type="application/pdf")
        att = add_notice_attachment(notice=notice, file=dummy_file, user=self.admin_user)
        self.assertEqual(notice.attachments.count(), 1)

        # Delete notice
        notice_id = str(notice.id)
        delete_notice(notice=notice, user=self.admin_user)

        # Row deleted
        self.assertFalse(Notice.objects.filter(id=notice_id).exists())
        self.assertFalse(NoticeAttachment.objects.filter(id=att.id).exists())

        # Verify Activity Log notice.deleted written with §4 metadata
        log_del = ActivityLog.objects.filter(module=ModuleChoices.NOTICES, action=ActionChoices.NOTICE_DELETED).first()
        self.assertIsNotNone(log_del)
        self.assertEqual(log_del.metadata['notice_title'], "Picnic Announcement")
        self.assertEqual(log_del.metadata['attachment_count'], 1)
        self.assertIn("Picnic details", log_del.metadata['body_preview'])

    def test_attachment_validation_and_limits(self):
        now = timezone.now()
        notice = create_notice(
            title="Attachment Test Notice",
            body_markdown="Testing attachments",
            target_roles=[NoticeRole.ALL],
            publish_at=now,
            user=self.admin_user
        )

        # Max 5 attachments
        for i in range(5):
            f = SimpleUploadedFile(f"file_{i}.jpg", b"\xff\xd8\xff dummy", content_type="image/jpeg")
            add_notice_attachment(notice=notice, file=f, user=self.admin_user)

        self.assertEqual(notice.attachments.count(), 5)

        # 6th attachment rejected
        with self.assertRaises(Exception):
            f6 = SimpleUploadedFile("file_6.png", b"\x89PNG dummy", content_type="image/png")
            add_notice_attachment(notice=notice, file=f6, user=self.admin_user)

        # Disallowed extension rejected (.exe)
        with self.assertRaises(Exception):
            bad_f = SimpleUploadedFile("virus.exe", b"binary", content_type="application/octet-stream")
            add_notice_attachment(notice=notice, file=bad_f, user=self.admin_user)

    # =========================================================================
    # 4. Portal Feed Targeting Tests (§3 & §7)
    # =========================================================================

    def test_portal_feed_targeting_by_role(self):
        now = timezone.now()
        yesterday = now - datetime.timedelta(days=1)
        tomorrow = now + datetime.timedelta(days=1)

        # 1. General Notice for ALL (no class filter)
        n_all = create_notice(
            title="School Closed for Holiday",
            body_markdown="All students, staff, and alumni please note.",
            target_roles=[NoticeRole.ALL],
            publish_at=yesterday,
            user=self.admin_user
        )

        # 2. Class 9 Student Notice
        n_class_9 = create_notice(
            title="Class 9 Science Project",
            body_markdown="Class 9 project submission date.",
            target_roles=[NoticeRole.STUDENT],
            target_classes=[self.class_9],
            publish_at=yesterday,
            user=self.admin_user
        )

        # 3. Class 10 Student Notice (Aarav is in Class 9, so he shouldn't see this)
        n_class_10 = create_notice(
            title="Class 10 Board Exam Routine",
            body_markdown="Routine for Class 10.",
            target_roles=[NoticeRole.STUDENT],
            target_classes=[self.class_10],
            publish_at=yesterday,
            user=self.admin_user
        )

        # 4. Alumni Only Notice
        n_alumni = create_notice(
            title="Annual Alumni Homecoming 2026",
            body_markdown="Welcome back alumni!",
            target_roles=[NoticeRole.ALUMNI],
            publish_at=yesterday,
            user=self.admin_user
        )

        # 5. Staff Only Notice
        n_staff = create_notice(
            title="Staff Meeting on Friday",
            body_markdown="Staff meeting in boardroom.",
            target_roles=[NoticeRole.STAFF],
            publish_at=yesterday,
            user=self.admin_user
        )

        # 6. Future Scheduled Notice (nobody should see this on portal)
        n_scheduled = create_notice(
            title="Future Notice",
            body_markdown="Future",
            target_roles=[NoticeRole.ALL],
            publish_at=tomorrow,
            user=self.admin_user
        )

        # 7. Expired Notice (nobody should see this on portal)
        n_expired = create_notice(
            title="Expired Notice",
            body_markdown="Expired",
            target_roles=[NoticeRole.ALL],
            publish_at=yesterday - datetime.timedelta(days=5),
            expire_at=yesterday,
            user=self.admin_user
        )

        # --- A. Student feed (Aarav, Class 9) ---
        student_notices = list(notices_for_user(self.student_user, now))
        self.assertIn(n_all, student_notices)
        self.assertIn(n_class_9, student_notices)
        self.assertNotIn(n_class_10, student_notices)
        self.assertNotIn(n_alumni, student_notices)
        self.assertNotIn(n_staff, student_notices)
        self.assertNotIn(n_scheduled, student_notices)
        self.assertNotIn(n_expired, student_notices)

        # --- B. Parent feed (Sharma Family child in Class 9) ---
        parent_notices = list(notices_for_user(self.parent_user, now))
        self.assertIn(n_all, parent_notices)
        self.assertNotIn(n_alumni, parent_notices)
        self.assertNotIn(n_staff, parent_notices)

        # --- C. Teacher feed (John Teacher assigned to Class 9) ---
        teacher_notices = list(notices_for_user(self.teacher_user, now))
        self.assertIn(n_all, teacher_notices)
        self.assertNotIn(n_alumni, teacher_notices)

        # --- D. Staff feed (Clerk) ---
        staff_notices = list(notices_for_user(self.staff_user, now))
        self.assertIn(n_all, staff_notices)
        self.assertIn(n_staff, staff_notices)
        self.assertNotIn(n_class_9, staff_notices)
        self.assertNotIn(n_alumni, staff_notices)

        # --- E. Alumni feed (Rohan Verma) ---
        alumni_notices = list(notices_for_user(self.alumni_user, now))
        self.assertIn(n_all, alumni_notices)
        self.assertIn(n_alumni, alumni_notices)
        self.assertNotIn(n_class_9, alumni_notices)
        self.assertNotIn(n_staff, alumni_notices)

    # =========================================================================
    # 5. REST API Endpoints & Permissions Matrix
    # =========================================================================

    def test_management_api_crud_and_rbac(self):
        now = timezone.now()

        # 1. Unauthenticated request rejected (401 / 403)
        res_unauth = self.client.get('/api/v1/notices/')
        self.assertIn(res_unauth.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])

        # 2. Student forbidden on management endpoint (403)
        self.client.force_authenticate(user=self.student_user)
        res_stu = self.client.get('/api/v1/notices/')
        self.assertEqual(res_stu.status_code, status.HTTP_403_FORBIDDEN)

        # 3. School Admin can create notice
        self.client.force_authenticate(user=self.admin_user)
        res_create = self.client.post('/api/v1/notices/', {
            'title': 'School Reopening Date',
            'body_markdown': '# Notice\nClasses resume on Monday.',
            'target_roles': ['ALL'],
            'publish_at': now.isoformat(),
        }, format='json')
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        notice_id = res_create.data['id']

        # 4. Principal can view detail and edit
        self.client.force_authenticate(user=self.principal_user)
        res_detail = self.client.get(f'/api/v1/notices/{notice_id}/')
        self.assertEqual(res_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(res_detail.data['title'], 'School Reopening Date')

        res_patch = self.client.patch(f'/api/v1/notices/{notice_id}/', {
            'title': 'School Reopening Date - Confirmed'
        }, format='json')
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.data['title'], 'School Reopening Date - Confirmed')

        # 5. Teacher cannot edit admin notice (403 or 404 object permission)
        self.client.force_authenticate(user=self.teacher_user)
        res_tch_edit = self.client.patch(f'/api/v1/notices/{notice_id}/', {
            'title': 'Hacked by Teacher'
        }, format='json')
        self.assertIn(res_tch_edit.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

    def test_portal_api_and_read_isolation(self):
        now = timezone.now()
        yesterday = now - datetime.timedelta(days=1)

        # Notice for Class 10 only
        n10 = create_notice(
            title="Class 10 Exclusive",
            body_markdown="Class 10 only text",
            target_roles=[NoticeRole.STUDENT],
            target_classes=[self.class_10],
            publish_at=yesterday,
            user=self.admin_user
        )

        # Notice for Class 9
        n9 = create_notice(
            title="Class 9 General",
            body_markdown="Class 9 only text",
            target_roles=[NoticeRole.STUDENT],
            target_classes=[self.class_9],
            publish_at=yesterday,
            user=self.admin_user
        )

        # Student user (in Class 9) accesses portal feed
        self.client.force_authenticate(user=self.student_user)
        res_feed = self.client.get('/api/v1/portal/notices/')
        self.assertEqual(res_feed.status_code, status.HTTP_200_OK)
        titles = [item['title'] for item in res_feed.data['results']]
        self.assertIn("Class 9 General", titles)
        self.assertNotIn("Class 10 Exclusive", titles)

        # Fetching non-targeted notice detail returns 404 (§7)
        res_404 = self.client.get(f'/api/v1/portal/notices/{n10.id}/')
        self.assertEqual(res_404.status_code, status.HTTP_404_NOT_FOUND)

        # Fetching accessible notice detail returns 200 with markdown
        res_200 = self.client.get(f'/api/v1/portal/notices/{n9.id}/')
        self.assertEqual(res_200.status_code, status.HTTP_200_OK)
        self.assertEqual(res_200.data['body_markdown'], "Class 9 only text")

        # Confirm NO read tracking endpoints exist (§7 & §13)
        res_read = self.client.post(f'/api/v1/portal/notices/{n9.id}/read/')
        self.assertEqual(res_read.status_code, status.HTTP_404_NOT_FOUND)

        res_read_all = self.client.post('/api/v1/portal/notices/read-all/')
        self.assertEqual(res_read_all.status_code, status.HTTP_404_NOT_FOUND)

        res_unread_count = self.client.get('/api/v1/portal/notices/unread-count/')
        self.assertEqual(res_unread_count.status_code, status.HTTP_404_NOT_FOUND)
