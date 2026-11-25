import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicClass, AcademicYear, ClassGrade, Section, Subject
from activity_logs.models import ActionChoices, ActivityLog, ModuleChoices
from alumni.models import AlumniProfile, PassingOutBatch
from attendance.models import StudentAttendance
from exams.models import Exam, ExamSubjectSchedule, ExamType, StudentMark
from fees.models import FeeHead, FeeStructure, Invoice
from parents.models import Family, Guardian
from staff.models import (
    ClassTeacherAssignment,
    Department,
    Designation,
    Staff,
    StaffCategory,
    SubjectTeacherAssignment,
)
from students.models import Student, StudentEnrolment

User = get_user_model()


class DashboardAndReportsModuleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.principal_group, _ = Group.objects.get_or_create(name='Principal')
        self.accountant_group, _ = Group.objects.get_or_create(name='Accountant')
        self.librarian_group, _ = Group.objects.get_or_create(name='Librarian')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.student_group, _ = Group.objects.get_or_create(name='Student')
        self.guardian_group, _ = Group.objects.get_or_create(name='Guardian')

        self.admin_user = User.objects.create_user(username='rep_admin', password='pw')
        self.admin_user.groups.add(self.admin_group)

        self.principal_user = User.objects.create_user(username='rep_principal', password='pw')
        self.principal_user.groups.add(self.principal_group)

        self.accountant_user = User.objects.create_user(username='rep_accountant', password='pw')
        self.accountant_user.groups.add(self.accountant_group)

        self.librarian_user = User.objects.create_user(username='rep_librarian', password='pw')
        self.librarian_user.groups.add(self.librarian_group)

    def test_empty_school_dashboards_and_cache_isolation(self):
        # Empty school: every role returns 200 with sensible empty values and no crash
        for u, expected_role in [
            (self.admin_user, 'admin'),
            (self.principal_user, 'principal'),
            (self.accountant_user, 'accountant'),
            (self.librarian_user, 'librarian'),
        ]:
            self.client.force_authenticate(u)
            resp = self.client.get('/api/v1/dashboard/')
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual(resp.data['role'], expected_role)
            self.assertIn('widgets', resp.data)

        # Cache hit within TTL: second call returns identical generated_at timestamp
        self.client.force_authenticate(self.admin_user)
        r1 = self.client.get('/api/v1/dashboard/')
        r2 = self.client.get('/api/v1/dashboard/')
        self.assertEqual(r1.data['generated_at'], r2.data['generated_at'])

        # Dashboard views are NOT logged
        self.assertFalse(ActivityLog.objects.filter(module=ModuleChoices.REPORTS).exists())

        # Librarian has no reports access
        self.client.force_authenticate(self.librarian_user)
        self.assertEqual(self.client.get('/api/v1/reports/').status_code, status.HTTP_403_FORBIDDEN)

    def test_cross_module_reports_permissions_redaction_and_exports(self):
        ay = AcademicYear.objects.create(
            name='2026-2027',
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True,
        )
        grade = ClassGrade.objects.create(name='Class 8', display_order=8)
        ac = AcademicClass.objects.create(academic_year=ay, class_grade=grade)
        sec_a = Section.objects.create(academic_class=ac, name='A')
        sub = Subject.objects.create(name='Math', code='M8')

        cat = StaffCategory.objects.create(name='Teaching', code='TCH', is_teaching=True)
        dept = Department.objects.create(name='Academics', code='ACAD')
        desig = Designation.objects.create(name='Teacher', code='TCH1', department=dept)
        teacher_user = User.objects.create_user(username='rep_teacher', password='pw')
        teacher_user.groups.add(self.teacher_group)
        teacher_staff = Staff.objects.create(
            user=teacher_user, employee_id='EMP-R1', full_name='Rita Teacher',
            joining_date=datetime.date(2020, 1, 1), employment_status=Staff.EmploymentStatus.ACTIVE,
            category=cat, department=dept, designation=desig, email='rt@test.com', mobile_number='1111111111',
        )
        ClassTeacherAssignment.objects.create(academic_year=ay, section=sec_a, teacher=teacher_staff)

        fam = Family.objects.create(family_label='Gupta Family')
        parent_user = User.objects.create_user(username='rep_parent', password='pw')
        parent_user.groups.add(self.guardian_group)
        guardian = Guardian.objects.create(
            user=parent_user, family=fam, full_name='Raj Gupta', mobile_number='9888888881', email='rg@test.com'
        )
        stu1_user = User.objects.create_user(username='rep_stu1', password='pw')
        stu1_user.groups.add(self.student_group)
        stu1 = Student.objects.create(
            user=stu1_user, family=fam, admission_number='REP-001',
            first_name='Aryan', last_name='Gupta', date_of_birth=datetime.date(2014, 1, 1),
        )
        stu2 = Student.objects.create(
            family=fam, admission_number='REP-002',
            first_name='Meera', last_name='Gupta', date_of_birth=datetime.date(2015, 1, 1),
        )
        StudentEnrolment.objects.create(student=stu1, academic_year=ay, academic_class=ac, section=sec_a, roll_number='1')
        StudentEnrolment.objects.create(student=stu2, academic_year=ay, academic_class=ac, section=sec_a, roll_number='2')

        # Attendance (Aryan 50%, below 75%)
        StudentAttendance.objects.create(
            student=stu1, academic_year=ay, academic_class=ac, section=sec_a,
            date=datetime.date(2026, 5, 1), status=StudentAttendance.StatusChoices.PRESENT,
        )
        StudentAttendance.objects.create(
            student=stu1, academic_year=ay, academic_class=ac, section=sec_a,
            date=datetime.date(2026, 5, 2), status=StudentAttendance.StatusChoices.ABSENT,
        )

        # Fee invoice (Aryan 10000 paise unpaid)
        fs = FeeStructure.objects.create(academic_year=ay, class_obj=ac, version=1, is_active=True, created_by=self.admin_user)
        Invoice.objects.create(
            student=stu1, academic_year=ay, fee_structure_version=fs, instalment_sequence=1,
            due_date=datetime.date(2026, 5, 10), total_paise=10000,
        )

        # Exam + failing mark for Aryan
        et = ExamType.objects.create(code='rep-ut', name='Unit Test')
        exam = Exam.objects.create(
            academic_year=ay, exam_type=et, name='UT 1',
            start_date=datetime.date(2026, 6, 1), end_date=datetime.date(2026, 6, 5), created_by=self.admin_user,
        )
        ExamSubjectSchedule.objects.create(
            exam=exam, class_obj=ac, subject=sub, theory_max_marks=100, theory_pass_marks=33, exam_date=datetime.date(2026, 6, 1),
        )
        StudentMark.objects.create(
            exam=exam, student=stu1, subject=sub, class_obj=ac, theory_marks_obtained=20, entered_by=teacher_user,
        )
        StudentMark.objects.create(
            exam=exam, student=stu2, subject=sub, class_obj=ac, theory_marks_obtained=80, entered_by=teacher_user,
        )

        # Parent dashboard shows 2 children
        self.client.force_authenticate(parent_user)
        p_dash = self.client.get('/api/v1/dashboard/')
        self.assertEqual(p_dash.status_code, status.HTTP_200_OK)
        self.assertEqual(len(p_dash.data['children']), 2)

        # Student 360: Admin full, Accountant redacted, Student own only
        self.client.force_authenticate(self.admin_user)
        s360_admin = self.client.get(f'/api/v1/reports/student-360/?student_id={stu1.id}')
        self.assertEqual(s360_admin.status_code, status.HTTP_200_OK)
        self.assertIn('attendance_summary', s360_admin.data)
        self.assertIn('fee_ledger', s360_admin.data)

        self.client.force_authenticate(self.accountant_user)
        s360_acc = self.client.get(f'/api/v1/reports/student-360/?student_id={stu1.id}')
        self.assertEqual(s360_acc.status_code, status.HTTP_200_OK)
        self.assertEqual(s360_acc.data.get('redacted_for_role'), 'accountant')
        self.assertNotIn('attendance_summary', s360_acc.data)
        self.assertNotIn('exam_results', s360_acc.data)

        self.client.force_authenticate(stu1_user)
        self.assertEqual(self.client.get(f'/api/v1/reports/student-360/?student_id={stu1.id}').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(f'/api/v1/reports/student-360/?student_id={stu2.id}').status_code, status.HTTP_403_FORBIDDEN)

        # Class 360 & Annual Review
        self.client.force_authenticate(self.principal_user)
        self.assertEqual(self.client.get(f'/api/v1/reports/class-360/?class_id={ac.id}').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(f'/api/v1/reports/annual-review/?academic_year={ay.id}').status_code, status.HTTP_200_OK)

        # Attendance-Fees Correlation
        afc = self.client.get('/api/v1/reports/attendance-fees-correlation/?attendance_threshold_pct=75')
        self.assertEqual(afc.status_code, status.HTTP_200_OK)
        self.assertEqual(afc.data['count'], 1)
        self.assertEqual(afc.data['rows'][0]['admission_number'], 'REP-001')

        # Performance-Fees Correlation (Sensitive): Admin ONLY, Principal/Accountant 403, CSV has no names
        self.assertEqual(self.client.get('/api/v1/reports/performance-fees-correlation/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.accountant_user)
        self.assertEqual(self.client.get('/api/v1/reports/performance-fees-correlation/').status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.admin_user)
        pfc = self.client.get(f'/api/v1/reports/performance-fees-correlation/?exam_id={exam.id}')
        self.assertEqual(pfc.status_code, status.HTTP_200_OK)
        self.assertTrue(pfc.data['sensitive'])
        self.assertEqual(pfc.data['summary']['count'], 1)

        pfc_csv = self.client.get(f'/api/v1/reports/performance-fees-correlation/export/?exam_id={exam.id}&format=csv')
        self.assertEqual(pfc_csv.status_code, status.HTTP_200_OK)
        csv_body = pfc_csv.content.decode('utf-8')
        self.assertIn('admission_number', csv_body)
        self.assertNotIn('Aryan', csv_body)

        # Teacher activity summary (Teacher sees own only)
        self.client.force_authenticate(teacher_user)
        tas = self.client.get('/api/v1/reports/teacher-activity-summary/')
        self.assertEqual(tas.status_code, status.HTTP_200_OK)
        self.assertEqual(len(tas.data['rows']), 1)

        # Parent summary + PDF export + activity log check
        self.client.force_authenticate(parent_user)
        ps = self.client.get('/api/v1/reports/parent-summary/')
        self.assertEqual(ps.status_code, status.HTTP_200_OK)
        self.assertEqual(ps.data['children_count'], 2)

        pdf_resp = self.client.get('/api/v1/reports/parent-summary/export/?format=pdf')
        self.assertEqual(pdf_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')

        self.assertTrue(
            ActivityLog.objects.filter(module=ModuleChoices.REPORTS, action=ActionChoices.REPORT_EXPORTED).count() >= 2
        )
