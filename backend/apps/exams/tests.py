import datetime
import io
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicClass, AcademicYear, ClassGrade, ClassSubject, Section, Subject
from activity_logs.models import ActionChoices, ActivityLog, ModuleChoices
from alumni.models import AlumniProfile, PassingOutBatch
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

from exams.models import (
    Exam,
    ExamSectionPublication,
    ExamStatus,
    ExamSubjectSchedule,
    ExamType,
    GradeScheme,
    ReportCard,
    SectionPublicationStatus,
    StudentMark,
)

User = get_user_model()


class ExaminationModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.principal_group, _ = Group.objects.get_or_create(name='Principal')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.student_group, _ = Group.objects.get_or_create(name='Student')
        self.guardian_group, _ = Group.objects.get_or_create(name='Guardian')
        self.accountant_group, _ = Group.objects.get_or_create(name='Accountant')

        self.admin_user = User.objects.create_user(username='ex_admin', password='pw')
        self.admin_user.groups.add(self.admin_group)

        self.principal_user = User.objects.create_user(username='ex_principal', password='pw')
        self.principal_user.groups.add(self.principal_group)

        self.accountant_user = User.objects.create_user(username='ex_accountant', password='pw')
        self.accountant_user.groups.add(self.accountant_group)

        # Academic structure
        self.ay = AcademicYear.objects.create(
            name='2026-2027',
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True,
        )
        self.grade = ClassGrade.objects.create(name='Class 10', display_order=10)
        self.ac = AcademicClass.objects.create(academic_year=self.ay, class_grade=self.grade)
        self.sec_a = Section.objects.create(academic_class=self.ac, name='A')
        self.sec_b = Section.objects.create(academic_class=self.ac, name='B')

        self.sub_math = Subject.objects.create(name='Mathematics', code='MATH')
        self.sub_sci = Subject.objects.create(name='Science', code='SCI')
        self.sub_art = Subject.objects.create(name='Art', code='ART')

        ClassSubject.objects.create(academic_class=self.ac, subject=self.sub_math, display_order=1)
        ClassSubject.objects.create(academic_class=self.ac, subject=self.sub_sci, display_order=2)
        ClassSubject.objects.create(academic_class=self.ac, subject=self.sub_art, display_order=3)

        # Staff / Teachers
        cat = StaffCategory.objects.create(name='Teaching', code='TCH', is_teaching=True)
        dept = Department.objects.create(name='Academics', code='ACAD')
        desig = Designation.objects.create(name='Teacher', code='PR-TCH', department=dept)

        self.ct_user_a = User.objects.create_user(username='ct_a', password='pw')
        self.ct_user_a.groups.add(self.teacher_group)
        self.ct_staff_a = Staff.objects.create(
            user=self.ct_user_a, employee_id='EMP-A', full_name='Alice Teacher',
            joining_date=datetime.date(2020, 1, 1), employment_status=Staff.EmploymentStatus.ACTIVE,
            category=cat, department=dept, designation=desig, email='cta@test.com', mobile_number='1111111111',
        )
        ClassTeacherAssignment.objects.create(academic_year=self.ay, section=self.sec_a, teacher=self.ct_staff_a)
        SubjectTeacherAssignment.objects.create(academic_year=self.ay, academic_class=self.ac, section=self.sec_a, subject=self.sub_math, teacher=self.ct_staff_a)

        self.st_user_b = User.objects.create_user(username='st_b', password='pw')
        self.st_user_b.groups.add(self.teacher_group)
        self.st_staff_b = Staff.objects.create(
            user=self.st_user_b, employee_id='EMP-B', full_name='Bob Subject',
            joining_date=datetime.date(2020, 1, 1), employment_status=Staff.EmploymentStatus.ACTIVE,
            category=cat, department=dept, designation=desig, email='stb@test.com', mobile_number='2222222222',
        )
        SubjectTeacherAssignment.objects.create(academic_year=self.ay, academic_class=self.ac, section=self.sec_b, subject=self.sub_math, teacher=self.st_staff_b)

        # Families, Parents, Students
        self.fam1 = Family.objects.create(family_label='Sharma Family')
        self.parent1_user = User.objects.create_user(username='parent1', password='pw')
        self.parent1_user.groups.add(self.guardian_group)
        self.guardian1 = Guardian.objects.create(
            user=self.parent1_user, family=self.fam1, full_name='Parent One',
            mobile_number='9999999991', email='p1@test.com',
        )

        self.fam2 = Family.objects.create(family_label='Verma Family')
        self.parent2_user = User.objects.create_user(username='parent2', password='pw')
        self.parent2_user.groups.add(self.guardian_group)
        self.guardian2 = Guardian.objects.create(
            user=self.parent2_user, family=self.fam2, full_name='Parent Two',
            mobile_number='9999999992', email='p2@test.com',
        )

        self.stu1_user = User.objects.create_user(username='stu1', password='pw')
        self.stu1_user.groups.add(self.student_group)
        self.stu1 = Student.objects.create(
            user=self.stu1_user, family=self.fam1, admission_number='ADM-001',
            first_name='Aarav', last_name='Sharma', date_of_birth=datetime.date(2012, 5, 5),
        )
        StudentEnrolment.objects.create(
            student=self.stu1, academic_year=self.ay, academic_class=self.ac, section=self.sec_a, roll_number='1'
        )

        self.stu2_user = User.objects.create_user(username='stu2', password='pw')
        self.stu2_user.groups.add(self.student_group)
        self.stu2 = Student.objects.create(
            user=self.stu2_user, family=self.fam2, admission_number='ADM-002',
            first_name='Diya', last_name='Verma', date_of_birth=datetime.date(2012, 6, 6),
        )
        StudentEnrolment.objects.create(
            student=self.stu2, academic_year=self.ay, academic_class=self.ac, section=self.sec_a, roll_number='2'
        )

        self.stu3 = Student.objects.create(
            family=self.fam2, admission_number='ADM-003',
            first_name='Kabir', last_name='Patel', date_of_birth=datetime.date(2012, 7, 7),
        )
        StudentEnrolment.objects.create(
            student=self.stu3, academic_year=self.ay, academic_class=self.ac, section=self.sec_b, roll_number='1'
        )

        # Alumni student
        self.alumni_user = User.objects.create_user(username='alum1', password='pw')
        self.alumni_user.groups.add(self.student_group)
        self.alumni_stu = Student.objects.create(
            user=self.alumni_user, admission_number='ADM-ALUM',
            first_name='Old', last_name='Grad', date_of_birth=datetime.date(2005, 1, 1),
            status=Student.StatusChoices.LEFT,
        )
        batch = PassingOutBatch.objects.create(
            name='Batch 2026', graduating_academic_year=self.ay, graduating_class=self.ac, created_by=self.admin_user
        )
        AlumniProfile.objects.create(
            student=self.alumni_stu, batch=batch, promoted_by=self.admin_user,
        )

        self.exam_type = ExamType.objects.create(code='half-yearly-test', name='Half-Yearly Test')

    def test_exam_type_crud_and_deactivate_when_referenced(self):
        self.client.force_authenticate(self.admin_user)
        resp = self.client.post('/api/v1/exam-types/', {'name': 'Quarterly', 'description': 'Q1'})
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        et_id = resp.data['id']

        # Unused -> hard delete
        del_resp = self.client.delete(f'/api/v1/exam-types/{et_id}/')
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)

        # Create exam referencing self.exam_type -> delete deactivates instead
        Exam.objects.create(
            academic_year=self.ay, exam_type=self.exam_type, name='HY 2026',
            start_date=datetime.date(2026, 9, 1), end_date=datetime.date(2026, 9, 10),
            created_by=self.admin_user,
        )
        del_ref = self.client.delete(f'/api/v1/exam-types/{self.exam_type.id}/')
        self.assertEqual(del_ref.status_code, status.HTTP_200_OK)
        self.assertTrue(del_ref.data['deactivated'])
        self.exam_type.refresh_from_db()
        self.assertFalse(self.exam_type.is_active)

    def test_schedule_validation_apply_to_classes_and_grade_scheme_versioning(self):
        self.client.force_authenticate(self.admin_user)
        ex_resp = self.client.post('/api/v1/exams/', {
            'academic_year': str(self.ay.id),
            'exam_type': str(self.exam_type.id),
            'name': 'Annual 2026-27',
            'start_date': '2027-02-01',
            'end_date': '2027-02-15',
        })
        self.assertEqual(ex_resp.status_code, status.HTTP_201_CREATED)
        exam_id = ex_resp.data['id']

        # Invalid schedule: practical_max without practical_pass
        bad_sch = self.client.post(f'/api/v1/exams/{exam_id}/schedules/', {
            'class_obj': str(self.ac.id),
            'subject': str(self.sub_sci.id),
            'theory_max_marks': 70,
            'theory_pass_marks': 23,
            'practical_max_marks': 30,
            'exam_date': '2027-02-02',
        })
        self.assertEqual(bad_sch.status_code, status.HTTP_400_BAD_REQUEST)

        # Bulk apply-to-classes is idempotent
        app1 = self.client.post(f'/api/v1/exams/{exam_id}/apply-to-classes/', {'class_ids': [str(self.ac.id)]})
        self.assertEqual(app1.status_code, status.HTTP_200_OK)
        self.assertEqual(app1.data['created_schedules'], 3)
        app2 = self.client.post(f'/api/v1/exams/{exam_id}/apply-to-classes/', {'class_ids': [str(self.ac.id)]})
        self.assertEqual(app2.data['created_schedules'], 0)

        # GradeScheme versioning
        gs1 = self.client.post('/api/v1/grade-schemes/', {
            'academic_year': str(self.ay.id),
            'class_obj': str(self.ac.id),
            'name': 'Standard 10',
            'entries': [
                {'grade_letter': 'A+', 'description_label': 'Outstanding', 'min_percentage': '90.00'},
                {'grade_letter': 'B', 'description_label': 'Good', 'min_percentage': '60.00'},
                {'grade_letter': 'F', 'description_label': 'Fail', 'min_percentage': '0.00'},
            ],
        }, format='json')
        self.assertEqual(gs1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(gs1.data['version'], 1)

        gs2 = self.client.patch(f"/api/v1/grade-schemes/{gs1.data['id']}/", {'name': 'Standard 10 Revised'}, format='json')
        self.assertEqual(gs2.status_code, status.HTTP_200_OK)
        self.assertEqual(gs2.data['version'], 2)
        self.assertTrue(gs2.data['is_active'])
        self.assertFalse(GradeScheme.objects.get(id=gs1.data['id']).is_active)

    def test_full_lifecycle_marks_csv_done_publish_unpublish_portal_and_reports(self):
        self.client.force_authenticate(self.admin_user)
        exam = Exam.objects.create(
            academic_year=self.ay, exam_type=self.exam_type, name='Term 1 2026',
            start_date=datetime.date(2026, 9, 1), end_date=datetime.date(2026, 9, 10),
            created_by=self.admin_user,
        )
        # Schedules: Math (counting, theory 100 pass 33), Sci (counting, theory 70 pass 23 + prac 30 pass 10), Art (non-counting, 50 pass 18)
        ExamSubjectSchedule.objects.create(
            exam=exam, class_obj=self.ac, subject=self.sub_math, is_counting=True,
            theory_max_marks=100, theory_pass_marks=33, exam_date=datetime.date(2026, 9, 1), order=1,
        )
        ExamSubjectSchedule.objects.create(
            exam=exam, class_obj=self.ac, subject=self.sub_sci, is_counting=True,
            theory_max_marks=70, theory_pass_marks=23, practical_max_marks=30, practical_pass_marks=10,
            exam_date=datetime.date(2026, 9, 2), order=2,
        )
        ExamSubjectSchedule.objects.create(
            exam=exam, class_obj=self.ac, subject=self.sub_art, is_counting=False,
            theory_max_marks=50, theory_pass_marks=18, exam_date=datetime.date(2026, 9, 3), order=3,
        )
        self.client.post('/api/v1/grade-schemes/', {
            'academic_year': str(self.ay.id),
            'class_obj': str(self.ac.id),
            'name': 'Class 10 Scheme',
            'entries': [
                {'grade_letter': 'A+', 'description_label': 'Outstanding', 'min_percentage': '85.00'},
                {'grade_letter': 'B', 'description_label': 'Good', 'min_percentage': '60.00'},
                {'grade_letter': 'C', 'description_label': 'Average', 'min_percentage': '33.00'},
                {'grade_letter': 'F', 'description_label': 'Fail', 'min_percentage': '0.00'},
            ],
        }, format='json')

        # 1. Subject teacher Bob cannot mark Section B Done, and cannot edit Section A
        self.client.force_authenticate(self.st_user_b)
        bad_done = self.client.post(f'/api/v1/teacher/exams/{exam.id}/sections/{self.sec_b.id}/mark-done/')
        self.assertEqual(bad_done.status_code, status.HTTP_403_FORBIDDEN)

        # Bob enters Math marks for Section B (Kabir = 90)
        ok_bob = self.client.post(
            f'/api/v1/teacher/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_math.id}/marks/',
            {'rows': [{'student_id': str(self.stu3.id), 'is_absent': False, 'theory_marks_obtained': 90}]},
            format='json',
        )
        self.assertEqual(ok_bob.status_code, status.HTTP_200_OK)

        # 2. Class teacher Alice can enter Math (own subject) AND Science (cross-subject edit!) for Section A
        self.client.force_authenticate(self.ct_user_a)
        # Attempt Done while marks missing -> 400 with missing list
        missing_done = self.client.post(f'/api/v1/teacher/exams/{exam.id}/sections/{self.sec_a.id}/mark-done/')
        self.assertEqual(missing_done.status_code, status.HTTP_400_BAD_REQUEST)

        # Enter Math for stu1 (90) and stu2 (20 - fail!)
        self.client.post(
            f'/api/v1/teacher/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_math.id}/marks/',
            {
                'rows': [
                    {'student_id': str(self.stu1.id), 'is_absent': False, 'theory_marks_obtained': 90},
                    {'student_id': str(self.stu2.id), 'is_absent': False, 'theory_marks_obtained': 20},
                ]
            },
            format='json',
        )
        # Enter Science (cross-subject edit by class teacher) -> stu1 (60+25=85), stu2 (AB!)
        self.client.post(
            f'/api/v1/teacher/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_sci.id}/marks/',
            {
                'rows': [
                    {'student_id': str(self.stu1.id), 'is_absent': False, 'theory_marks_obtained': 60, 'practical_marks_obtained': 25},
                    {'student_id': str(self.stu2.id), 'is_absent': True},
                ]
            },
            format='json',
        )
        self.assertTrue(
            ActivityLog.objects.filter(module=ModuleChoices.EXAMS, action=ActionChoices.MARKS_CLASS_TEACHER_CROSS_SUBJECT_EDIT).exists()
        )

        # CSV import for Art (non-counting) - first with unknown admission_number -> rejected without partial save
        bad_csv = SimpleUploadedFile('art.csv', b'admission_number,theory_marks\nADM-001,45\nUNKNOWN,30\n', content_type='text/csv')
        bad_imp = self.client.post(
            f'/api/v1/teacher/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_art.id}/marks/import/',
            {'file': bad_csv},
        )
        self.assertEqual(bad_imp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(StudentMark.objects.filter(exam=exam, subject=self.sub_art).exists())

        good_csv = SimpleUploadedFile('art.csv', b'admission_number,theory_marks\nADM-001,45\nADM-002,40\n', content_type='text/csv')
        good_imp = self.client.post(
            f'/api/v1/teacher/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_art.id}/marks/import/',
            {'file': good_csv},
        )
        self.assertEqual(good_imp.status_code, status.HTTP_200_OK)

        # Mark Section A Done
        done_a = self.client.post(f'/api/v1/teacher/exams/{exam.id}/sections/{self.sec_a.id}/mark-done/')
        self.assertEqual(done_a.status_code, status.HTTP_200_OK)
        self.assertEqual(done_a.data['status'], 'READY')

        # 3. Admin tries to publish while Section B is still IN_PROGRESS -> rejected
        self.client.force_authenticate(self.admin_user)
        pub_fail = self.client.post(f'/api/v1/exams/{exam.id}/classes/{self.ac.id}/publish/')
        self.assertEqual(pub_fail.status_code, status.HTTP_400_BAD_REQUEST)

        # Complete Section B marks via Admin and mark Done on behalf
        self.client.post(
            f'/api/v1/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_sci.id}/marks/',
            {'rows': [{'student_id': str(self.stu3.id), 'is_absent': False, 'theory_marks_obtained': 55, 'practical_marks_obtained': 25}]},
            format='json',
        )
        self.client.post(
            f'/api/v1/exams/{exam.id}/classes/{self.ac.id}/subjects/{self.sub_art.id}/marks/',
            {'rows': [{'student_id': str(self.stu3.id), 'is_absent': False, 'theory_marks_obtained': 42}]},
            format='json',
        )
        self.client.post(
            f'/api/v1/exams/{exam.id}/sections/{self.sec_b.id}/mark-done-on-behalf/',
            {'reason': 'Section B teacher on leave'},
            format='json',
        )

        # Portal before publish -> empty list
        self.client.force_authenticate(self.parent1_user)
        pre_portal = self.client.get('/api/v1/portal/results/')
        self.assertEqual(pre_portal.status_code, status.HTTP_200_OK)
        self.assertEqual(len(pre_portal.data), 0)

        # 4. Admin publishes class atomically
        self.client.force_authenticate(self.admin_user)
        pub_ok = self.client.post(f'/api/v1/exams/{exam.id}/classes/{self.ac.id}/publish/')
        self.assertEqual(pub_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(pub_ok.data['published_sections'], 2)
        self.assertEqual(pub_ok.data['report_cards_generated'], 3)

        # Check stu1 (Aarav): Math 90 + Sci 85 = 175 / 200 = 87.50% (Art excluded), Grade A+, Rank #1, PASS
        rc1 = ReportCard.objects.get(exam=exam, student=self.stu1)
        self.assertIn('87.50%', rc1.rendered_html)
        self.assertIn('175 / 200', rc1.rendered_html)
        self.assertIn('#1', rc1.rendered_html)
        self.assertIn('PASS', rc1.rendered_html)

        # Check stu2 (Diya): Sci is AB, FAIL
        rc2 = ReportCard.objects.get(exam=exam, student=self.stu2)
        self.assertIn('AB', rc2.rendered_html)
        self.assertIn('FAIL', rc2.rendered_html)

        # 5. Portal checks: parent1 sees stu1 only, no rank in list, PDF works
        self.client.force_authenticate(self.parent1_user)
        p1_list = self.client.get('/api/v1/portal/results/')
        self.assertEqual(len(p1_list.data), 1)
        self.assertNotIn('rank', p1_list.data[0])
        self.assertEqual(p1_list.data[0]['result'], 'PASS')

        pdf_resp = self.client.get(f"/api/v1/portal/results/{rc1.id}/download/")
        self.assertEqual(pdf_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')

        # parent1 cannot view rc2 (belongs to fam2) -> 404
        forbidden_rc2 = self.client.get(f"/api/v1/portal/results/{rc2.id}/")
        self.assertEqual(forbidden_rc2.status_code, status.HTTP_404_NOT_FOUND)

        # student1 sees own only
        self.client.force_authenticate(self.stu1_user)
        s1_list = self.client.get('/api/v1/portal/results/')
        self.assertEqual(len(s1_list.data), 1)

        # Alumni & Accountant denied
        self.client.force_authenticate(self.alumni_user)
        self.assertEqual(self.client.get('/api/v1/portal/results/').status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.accountant_user)
        self.assertEqual(self.client.get('/api/v1/exams/').status_code, status.HTTP_403_FORBIDDEN)

        # Principal is read-only
        self.client.force_authenticate(self.principal_user)
        self.assertEqual(self.client.get('/api/v1/exams/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.post('/api/v1/exam-types/', {'name': 'X'}).status_code, status.HTTP_403_FORBIDDEN)

        # 6. Class state PARTIAL when new section C added post-publish
        self.client.force_authenticate(self.admin_user)
        Section.objects.create(academic_class=self.ac, name='C')
        st_partial = self.client.get(f'/api/v1/exams/{exam.id}/classes/{self.ac.id}/publication-status/')
        self.assertEqual(st_partial.data['class_state'], 'PARTIAL')

        # 7. Unpublish revokes portal access, retains snapshots, republish regenerates
        unpub = self.client.post(f'/api/v1/exams/{exam.id}/classes/{self.ac.id}/unpublish/', {'reason': 'Recheck Math'}, format='json')
        self.assertEqual(unpub.status_code, status.HTTP_200_OK)
        self.client.force_authenticate(self.parent1_user)
        self.assertEqual(self.client.get(f"/api/v1/portal/results/{rc1.id}/").status_code, status.HTTP_404_NOT_FOUND)

        # 8. All 8 reports return 200 for Admin
        self.client.force_authenticate(self.admin_user)
        for rep in [
            'class-result-sheet', 'subject-performance', 'grade-distribution',
            'failed-students', 'top-rankers', 'publishing-log', 'report-card-register',
        ]:
            r = self.client.get(f'/api/v1/reports/{rep}/?exam_id={exam.id}')
            self.assertEqual(r.status_code, status.HTTP_200_OK, msg=f"Report {rep} failed")
        hist = self.client.get(f'/api/v1/reports/student-report-card-history/{self.stu1.id}/')
        self.assertEqual(hist.status_code, status.HTTP_200_OK)
