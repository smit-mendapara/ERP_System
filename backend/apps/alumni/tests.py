import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActivityLog, ModuleChoices
from certificates.default_templates import ensure_seeded_certificate_types
from certificates.models import CertificateType, Certificate
from students.models import Student, StudentEnrolment
from alumni.models import PassingOutBatch, AlumniProfile
from alumni.services import (
    create_batch,
    update_batch,
    delete_batch,
    promote_student_to_alumni,
    bulk_promote_students,
    unpromote_alumni,
)

User = get_user_model()


class AlumniModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.principal_group, _ = Group.objects.get_or_create(name='Principal')
        self.student_group, _ = Group.objects.get_or_create(name='Student')

        # Users
        self.admin_user = User.objects.create_user(username='school_admin', password='password123')
        self.admin_user.groups.add(self.admin_group)

        self.principal_user = User.objects.create_user(username='school_principal', password='password123')
        self.principal_user.groups.add(self.principal_group)

        self.alumni_user1 = User.objects.create_user(username='alumni_user_1', password='password123')
        self.alumni_user1.groups.add(self.student_group)

        self.alumni_user2 = User.objects.create_user(username='alumni_user_2', password='password123')
        self.alumni_user2.groups.add(self.student_group)

        self.regular_student_user = User.objects.create_user(username='regular_student', password='password123')
        self.regular_student_user.groups.add(self.student_group)

        # Academic Setup
        self.ay = AcademicYear.objects.create(
            name="2025-2026",
            start_date=datetime.date(2025, 4, 1),
            end_date=datetime.date(2026, 3, 31),
            is_active=True
        )
        self.class_grade = ClassGrade.objects.create(name="Class 12")
        self.ac_class = AcademicClass.objects.create(
            academic_year=self.ay,
            class_grade=self.class_grade
        )
        self.section = Section.objects.create(academic_class=self.ac_class, name="A")

        # Students
        # Student 1 (Left - Alumni 1)
        self.student1 = Student.objects.create(
            first_name="Rohan",
            last_name="Verma",
            admission_number="ADM2021001",
            date_of_birth=datetime.date(2008, 2, 10),
            gender=Student.GenderChoices.MALE,
            status=Student.StatusChoices.LEFT,
            user=self.alumni_user1,
            mobile_number="9876500001",
            email="rohan@example.com",
            address_line1="123 Park Street, Mumbai"
        )
        StudentEnrolment.objects.create(
            student=self.student1,
            academic_class=self.ac_class,
            section=self.section,
            academic_year=self.ay,
            roll_number="1"
        )

        # Student 2 (Left - Alumni 2)
        self.student2 = Student.objects.create(
            first_name="Pooja",
            last_name="Mehta",
            admission_number="ADM2021002",
            date_of_birth=datetime.date(2008, 6, 15),
            gender=Student.GenderChoices.FEMALE,
            status=Student.StatusChoices.LEFT,
            user=self.alumni_user2,
            mobile_number="9876500002",
            email="pooja@example.com"
        )

        # Student 3 (Left - Unpromoted)
        self.student3 = Student.objects.create(
            first_name="Amit",
            last_name="Patel",
            admission_number="ADM2021003",
            date_of_birth=datetime.date(2008, 9, 21),
            gender=Student.GenderChoices.MALE,
            status=Student.StatusChoices.LEFT
        )

        # Student 4 (Active - Cannot be promoted)
        self.student4 = Student.objects.create(
            first_name="Karan",
            last_name="Singh",
            admission_number="ADM2021004",
            date_of_birth=datetime.date(2009, 1, 1),
            gender=Student.GenderChoices.MALE,
            status=Student.StatusChoices.ACTIVE,
            user=self.regular_student_user
        )

        # Batch
        self.batch = PassingOutBatch.objects.create(
            name="Class of 2026",
            graduating_academic_year=self.ay,
            graduating_class=self.ac_class,
            is_active=True,
            created_by=self.admin_user
        )

    # 1. Batch Management Tests
    def test_batch_crud_and_validation(self):
        self.client.force_authenticate(user=self.admin_user)

        # Create
        res = self.client.post('/api/v1/alumni/batches/', {
            'name': 'Class of 2027',
            'graduating_academic_year': str(self.ay.id),
            'graduating_class': str(self.ac_class.id),
            'is_active': True
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        batch2_id = res.data['id']

        # Rename
        res_update = self.client.patch(f'/api/v1/alumni/batches/{batch2_id}/', {
            'name': 'Class of 2027 - Updated'
        })
        self.assertEqual(res_update.status_code, status.HTTP_200_OK)
        self.assertEqual(res_update.data['name'], 'Class of 2027 - Updated')

        # Deactivate
        res_deact = self.client.patch(f'/api/v1/alumni/batches/{batch2_id}/', {
            'is_active': False
        })
        self.assertEqual(res_deact.status_code, status.HTTP_200_OK)
        self.assertFalse(res_deact.data['is_active'])

        # Delete batch with 0 alumni profiles succeeds
        res_del = self.client.delete(f'/api/v1/alumni/batches/{batch2_id}/')
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)

        # Batch with alumni cannot be deleted
        promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)
        res_del_fail = self.client.delete(f'/api/v1/alumni/batches/{self.batch.id}/')
        self.assertEqual(res_del_fail.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Cannot delete batch", str(res_del_fail.data))

    # 2. Single Promotion Tests
    def test_single_promotion_happy_path(self):
        self.client.force_authenticate(user=self.admin_user)
        res = self.client.post('/api/v1/alumni/promote/', {
            'student_id': str(self.student1.id),
            'batch_id': str(self.batch.id)
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['admission_number'], self.student1.admission_number)
        self.assertEqual(res.data['contact_email'], "rohan@example.com")
        self.assertEqual(res.data['contact_mobile'], "9876500001")
        self.assertEqual(res.data['batch_name'], "Class of 2026")
        self.assertIsNotNone(res.data['promoted_at'])

        # Verified activity log
        log = ActivityLog.objects.filter(module=ModuleChoices.ALUMNI, entity_id=str(res.data['id'])).first()
        self.assertIsNotNone(log)
        self.assertIn("Promoted student", log.description)

    def test_single_promotion_rejections(self):
        self.client.force_authenticate(user=self.admin_user)

        # Reject student with status != LEFT
        res = self.client.post('/api/v1/alumni/promote/', {
            'student_id': str(self.student4.id),
            'batch_id': str(self.batch.id)
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Only students with status 'Left' may be promoted", str(res.data))

        # Reject duplicate promotion
        promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)
        res_dup = self.client.post('/api/v1/alumni/promote/', {
            'student_id': str(self.student1.id),
            'batch_id': str(self.batch.id)
        })
        self.assertEqual(res_dup.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already registered as an alumni", str(res_dup.data))

    # 3. Bulk Promotion Tests
    def test_bulk_promotion(self):
        self.client.force_authenticate(user=self.admin_user)

        # Mix: student1 (Left), student2 (Left), student4 (Active - should fail)
        res = self.client.post('/api/v1/alumni/bulk-promote/', {
            'batch_id': str(self.batch.id),
            'student_ids': [str(self.student1.id), str(self.student2.id), str(self.student4.id)]
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['total'], 3)
        self.assertEqual(res.data['promoted_count'], 2)
        self.assertEqual(res.data['failed_count'], 1)

        statuses = {r['student_id']: r['status'] for r in res.data['results']}
        self.assertEqual(statuses[str(self.student1.id)], 'SUCCESS')
        self.assertEqual(statuses[str(self.student2.id)], 'SUCCESS')
        self.assertEqual(statuses[str(self.student4.id)], 'FAILED')

    # 4. Eligible Students Lookup
    def test_eligible_students_lookup(self):
        self.client.force_authenticate(user=self.admin_user)
        # Initially student1, student2, student3 are Left and unpromoted
        res = self.client.get('/api/v1/alumni/eligible-students/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        ids = [s['id'] for s in res.data]
        self.assertIn(str(self.student1.id), ids)
        self.assertIn(str(self.student2.id), ids)
        self.assertIn(str(self.student3.id), ids)
        self.assertNotIn(str(self.student4.id), ids)  # Student 4 is ACTIVE

        # Promote student1, then re-check
        promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)
        res2 = self.client.get('/api/v1/alumni/eligible-students/')
        ids2 = [s['id'] for s in res2.data]
        self.assertNotIn(str(self.student1.id), ids2)  # Now excluded

    # 5. Un-promote Workflow Tests
    def test_unpromote_workflow(self):
        self.client.force_authenticate(user=self.admin_user)
        profile = promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)
        profile_id = str(profile.id)

        res = self.client.delete(f'/api/v1/alumni/{profile_id}/')
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

        # AlumniProfile is hard deleted
        self.assertFalse(AlumniProfile.objects.filter(id=profile_id).exists())

        # Student remains Left
        self.student1.refresh_from_db()
        self.assertEqual(self.student1.status, Student.StatusChoices.LEFT)

        # Activity log is recorded
        log = ActivityLog.objects.filter(module=ModuleChoices.ALUMNI, entity_id=profile_id).first()
        self.assertIsNotNone(log)
        self.assertIn("Un-promoted alumni", log.description)

    # 6. Admin Register & Detail with Certificates Integration
    def test_admin_register_and_certificates_detail(self):
        profile = promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)
        profile.current_city = "Pune"
        profile.current_country = "India"
        profile.occupation_organisation = "Acme Corp"
        profile.higher_education_institution = "IIT Bombay"
        profile.save()

        # Create a certificate for student1
        ensure_seeded_certificate_types()
        tc_type = CertificateType.objects.get(code='TC')
        from certificates.models import CertificateTemplate, CertificateTemplateVersion
        tmpl = CertificateTemplate.objects.filter(certificate_type=tc_type).first()
        if not tmpl:
            tmpl = CertificateTemplate.objects.create(
                name="TC Template",
                certificate_type=tc_type
            )
        ver = tmpl.versions.first()
        if not ver:
            ver = CertificateTemplateVersion.objects.create(
                template=tmpl,
                version_number=1,
                html_content='<p>TC</p>',
                created_by=self.admin_user
            )
        Certificate.objects.create(
            certificate_type=tc_type,
            student=self.student1,
            academic_year=self.ay,
            template_version=ver,
            number="TC-2026-0001",
            sequence_value=1,
            issued_by=self.admin_user,
            rendered_html='<p>TC</p>',
            verification_code='TC12345678'
        )

        self.client.force_authenticate(user=self.admin_user)

        # Register listing with filters
        res = self.client.get('/api/v1/alumni/', {'city': 'Pune', 'institution': 'IIT'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Should match
        results = res.data.get('results', res.data)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['student_name'], "Rohan Verma")

        # Detail view includes certificates
        res_detail = self.client.get(f'/api/v1/alumni/{profile.id}/')
        self.assertEqual(res_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_detail.data['certificates']), 1)
        self.assertEqual(res_detail.data['certificates'][0]['number'], "TC-2026-0001")

        # CSV Export
        res_csv = self.client.get('/api/v1/alumni/export-csv/')
        self.assertEqual(res_csv.status_code, status.HTTP_200_OK)
        self.assertEqual(res_csv['Content-Type'], 'text/csv; charset=utf-8')
        content = res_csv.content.decode('utf-8')
        self.assertIn("Rohan Verma", content)
        self.assertIn("Pune", content)

    # 7. Admin Edit Profile Tests
    def test_admin_edit_profile(self):
        self.client.force_authenticate(user=self.admin_user)
        profile = promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)

        res = self.client.patch(f'/api/v1/alumni/{profile.id}/', {
            'current_city': 'Bengaluru',
            'current_country': 'India',
            'occupation_title': 'Software Engineer',
            'occupation_organisation': 'Google',
            'do_not_contact': True,
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['current_city'], 'Bengaluru')
        self.assertEqual(res.data['occupation_title'], 'Software Engineer')
        self.assertTrue(res.data['do_not_contact'])

    # 8. Portal Self-Service & Privacy Tests
    def test_portal_self_service_and_locked_fields(self):
        profile = promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)

        # Login as student 1 (alumnus)
        self.client.force_authenticate(user=self.alumni_user1)

        # Status endpoint
        res_status = self.client.get('/api/v1/alumni/portal/status/')
        self.assertEqual(res_status.status_code, status.HTTP_200_OK)
        self.assertTrue(res_status.data['is_alumni'])
        self.assertEqual(res_status.data['batch_name'], "Class of 2026")

        # View own profile
        res_me = self.client.get('/api/v1/alumni/portal/me/')
        self.assertEqual(res_me.status_code, status.HTTP_200_OK)
        self.assertEqual(res_me.data['student_name'], "Rohan Verma")

        # Update allowed fields
        res_patch = self.client.patch('/api/v1/alumni/portal/me/', {
            'current_city': 'Seattle',
            'current_country': 'USA',
            'bio': 'Learning and building.',
            'hide_from_directory': True
        })
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.data['current_city'], 'Seattle')
        self.assertTrue(res_patch.data['hide_from_directory'])

        # Attempt to edit locked fields must fail with ValidationError
        res_locked = self.client.patch('/api/v1/alumni/portal/me/', {
            'do_not_contact': False,
            'batch': str(self.batch.id)
        })
        self.assertEqual(res_locked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("locked", str(res_locked.data))

    # 9. Batchmates Directory & Directory Visibility Tests
    def test_batchmates_directory_visibility(self):
        prof1 = promote_student_to_alumni(student=self.student1, batch=self.batch, user=self.admin_user)
        prof2 = promote_student_to_alumni(student=self.student2, batch=self.batch, user=self.admin_user)

        prof2.current_city = "Mumbai"
        prof2.occupation_title = "Data Scientist"
        prof2.save()

        # Login as alumni 1
        self.client.force_authenticate(user=self.alumni_user1)

        res = self.client.get('/api/v1/alumni/portal/batchmates/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data if isinstance(res.data, list) else res.data.get('results', [])
        self.assertEqual(len(data), 1)  # Only prof2, excluding self
        self.assertEqual(data[0]['full_name'], "Pooja Mehta")
        self.assertEqual(data[0]['current_city'], "Mumbai")
        # Ensure empty fields are omitted in response representation
        self.assertNotIn('linkedin_url', data[0])

        # If prof2 hides from directory
        prof2.hide_from_directory = True
        prof2.save()

        res2 = self.client.get('/api/v1/alumni/portal/batchmates/')
        data2 = res2.data if isinstance(res2.data, list) else res2.data.get('results', [])
        self.assertEqual(len(data2), 0)

    # 10. Role & Permissions Matrix Tests
    def test_permissions_matrix(self):
        # 10.1 Principal has Read-Only permissions
        self.client.force_authenticate(user=self.principal_user)

        # Read batches - OK
        res = self.client.get('/api/v1/alumni/batches/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Read alumni list - OK
        res = self.client.get('/api/v1/alumni/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Read reports - OK
        res = self.client.get('/api/v1/alumni/reports/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Create batch - Forbidden
        res = self.client.post('/api/v1/alumni/batches/', {'name': 'New Batch', 'graduating_academic_year': str(self.ay.id)})
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Promote student - Forbidden
        res = self.client.post('/api/v1/alumni/promote/', {'student_id': str(self.student1.id), 'batch_id': str(self.batch.id)})
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # 10.2 Non-alumni regular student - Forbidden from portal alumni endpoints
        self.client.force_authenticate(user=self.regular_student_user)
        res = self.client.get('/api/v1/alumni/portal/me/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        res = self.client.get('/api/v1/alumni/portal/batchmates/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # 10.3 Anonymous User - Unauthenticated
        self.client.force_authenticate(user=None)
        res = self.client.get('/api/v1/alumni/')
        self.assertIn(res.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])
        res = self.client.get('/api/v1/alumni/portal/me/')
        self.assertIn(res.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])
