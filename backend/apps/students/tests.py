import datetime
import io
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from academics.services import create_academic_year, create_class_grade, add_grade_to_academic_year, create_section
from students.models import Student, StudentEnrolment, StudentDocument
from students.services import (
    create_student_with_enrolment,
    update_student,
    change_student_status,
    create_student_enrolment,
    upload_student_document
)

User = get_user_model()


class StudentModelAndServiceTests(TestCase):
    def setUp(self):
        self.year2026 = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )
        self.year2027 = create_academic_year(
            name="2027–2028",
            start_date=datetime.date(2027, 6, 1),
            end_date=datetime.date(2028, 4, 30),
            is_active=False
        )
        self.grade10 = create_class_grade(name="Class 10")
        self.grade11 = create_class_grade(name="Class 11")
        self.class10_2026 = add_grade_to_academic_year(academic_year=self.year2026, class_grade=self.grade10)
        self.class11_2027 = add_grade_to_academic_year(academic_year=self.year2027, class_grade=self.grade11)
        self.sec_a_2026 = create_section(academic_class=self.class10_2026, name="A")
        self.sec_a_2027 = create_section(academic_class=self.class11_2027, name="A")

    def test_student_creation_and_case_insensitive_admission_number(self):
        """Verify student creation, trimming, uppercase normalization, and CI uniqueness."""
        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'adm-2026-001',
                'first_name': 'Aarav',
                'last_name': 'Patel',
                'date_of_birth': datetime.date(2010, 5, 15),
                'gender': Student.GenderChoices.MALE
            }
        )
        self.assertEqual(student.admission_number, 'ADM-2026-001')
        self.assertEqual(student.full_name, 'Aarav Patel')

        # Duplicate admission number in uppercase or mixed-case must fail
        with self.assertRaises(ValidationError):
            create_student_with_enrolment(
                student_data={
                    'admission_number': 'ADM-2026-001',
                    'first_name': 'Another',
                    'last_name': 'Student',
                    'date_of_birth': datetime.date(2010, 8, 20),
                    'gender': Student.GenderChoices.FEMALE
                }
            )

    def test_enrolment_consistency_and_duplicate_prevention(self):
        """Verify class/year/section consistency checks and duplicate prevention in same year."""
        student, enrolment = create_student_with_enrolment(
            student_data={
                'admission_number': 'ADM-002',
                'first_name': 'Diya',
                'last_name': 'Sharma',
                'date_of_birth': datetime.date(2011, 2, 10),
                'gender': Student.GenderChoices.FEMALE
            },
            enrolment_data={
                'academic_year': self.year2026,
                'academic_class': self.class10_2026,
                'section': self.sec_a_2026,
                'roll_number': '101'
            }
        )
        self.assertIsNotNone(enrolment)
        self.assertEqual(enrolment.roll_number, '101')

        # 1. Attempting duplicate enrolment in same academic year must fail
        with self.assertRaises(ValidationError):
            create_student_enrolment(
                student=student,
                academic_year=self.year2026,
                academic_class=self.class10_2026,
                section=self.sec_a_2026,
                roll_number='102'
            )

        # 2. Inconsistent academic class and year must fail validation
        with self.assertRaises(ValidationError):
            create_student_enrolment(
                student=student,
                academic_year=self.year2026,
                academic_class=self.class11_2027,  # Belongs to 2027, not 2026!
                section=self.sec_a_2027
            )

        # 3. Enrolment in a DIFFERENT academic year (preserving history) must succeed
        enrolment_2027 = create_student_enrolment(
            student=student,
            academic_year=self.year2027,
            academic_class=self.class11_2027,
            section=self.sec_a_2027,
            roll_number='201'
        )
        self.assertEqual(student.enrolments.count(), 2)
        self.assertEqual(enrolment_2027.academic_year.name, '2027–2028')

    def test_student_deletion_protection(self):
        """Verify student with active or historical enrolments cannot be deleted destructively."""
        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'ADM-003',
                'first_name': 'Kavya',
                'last_name': 'Shah',
                'date_of_birth': datetime.date(2010, 11, 25),
                'gender': Student.GenderChoices.FEMALE
            },
            enrolment_data={
                'academic_year': self.year2026,
                'academic_class': self.class10_2026,
                'section': self.sec_a_2026
            }
        )
        with self.assertRaises(ProtectedError):
            student.delete()

    def test_student_status_lifecycle_and_updates(self):
        """Verify student status transitions and profile updates."""
        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'ADM-004',
                'first_name': 'Rohan',
                'last_name': 'Mehta',
                'date_of_birth': datetime.date(2010, 1, 1),
                'gender': Student.GenderChoices.MALE
            }
        )
        self.assertEqual(student.status, Student.StatusChoices.ACTIVE)

        # Update profile
        updated = update_student(
            student.id,
            city="Ahmedabad",
            state="Gujarat",
            mobile_number="+91 9876543210"
        )
        self.assertEqual(updated.city, "Ahmedabad")
        self.assertEqual(updated.mobile_number, "+91 9876543210")

        # Deactivate student
        deactivated = change_student_status(student.id, Student.StatusChoices.INACTIVE)
        self.assertEqual(deactivated.status, Student.StatusChoices.INACTIVE)

        # Enrolling a deactivated student must raise ValidationError
        with self.assertRaises(ValidationError):
            create_student_enrolment(
                student=deactivated,
                academic_year=self.year2026,
                academic_class=self.class10_2026,
                section=self.sec_a_2026
            )

    def test_document_upload_validation(self):
        """Verify document upload size and extension safety enforcement."""
        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'ADM-005',
                'first_name': 'Ananya',
                'last_name': 'Iyer',
                'date_of_birth': datetime.date(2011, 4, 18),
                'gender': Student.GenderChoices.FEMALE
            }
        )

        valid_pdf = SimpleUploadedFile("birth_certificate.pdf", b"%PDF-1.4 test document content", content_type="application/pdf")
        doc = upload_student_document(
            student=student,
            file=valid_pdf,
            document_type=StudentDocument.DocumentTypeChoices.BIRTH_CERTIFICATE,
            title="Official Birth Certificate"
        )
        self.assertEqual(doc.original_filename, "birth_certificate.pdf")
        self.assertTrue(doc.file_size > 0)

        # Disallowed extension (e.g. .exe) must fail
        invalid_file = SimpleUploadedFile("malicious.exe", b"executable content", content_type="application/x-msdownload")
        with self.assertRaises(ValidationError):
            upload_student_document(
                student=student,
                file=invalid_file,
                document_type=StudentDocument.DocumentTypeChoices.OTHER,
                title="Invalid File"
            )


class StudentAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_group = Group.objects.create(name='School Admin')
        self.school_admin = User.objects.create_user(
            username='school_admin_test',
            password='Password123!'
        )
        self.school_admin.groups.add(self.admin_group)

        self.regular_user = User.objects.create_user(
            username='regular_staff',
            password='Password123!'
        )

        # Academic hierarchy
        self.year = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )
        self.grade = create_class_grade(name="Class 5")
        self.ac_class = add_grade_to_academic_year(academic_year=self.year, class_grade=self.grade)
        self.section = create_section(academic_class=self.ac_class, name="A")

    def test_unauthenticated_and_regular_user_denied_write(self):
        """Verify unauthorized users cannot create or modify students."""
        payload = {
            'admission_number': 'ADM-API-001',
            'first_name': 'Test',
            'last_name': 'Student',
            'date_of_birth': '2012-05-10',
            'gender': 'MALE'
        }
        # 1. Unauthenticated request -> 403
        res1 = self.client.post('/api/v1/students/', payload)
        self.assertEqual(res1.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Regular user -> 403
        self.client.force_authenticate(user=self.regular_user)
        res2 = self.client.post('/api/v1/students/', payload)
        self.assertEqual(res2.status_code, status.HTTP_403_FORBIDDEN)

    def test_school_admin_full_student_crud_and_enrolment_api(self):
        """Verify School Admin can create student with initial enrolment and search."""
        self.client.force_authenticate(user=self.school_admin)

        # 1. Create Student with initial enrolment
        create_res = self.client.post('/api/v1/students/', {
            'admission_number': 'adm-2026-999',
            'first_name': 'Priya',
            'last_name': 'Deshmukh',
            'date_of_birth': '2011-09-12',
            'gender': 'FEMALE',
            'blood_group': 'B+',
            'city': 'Mumbai',
            'enrolment': {
                'academic_year': str(self.year.id),
                'academic_class': str(self.ac_class.id),
                'section': str(self.section.id),
                'roll_number': '15'
            }
        }, format='json')
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        student_id = create_res.data['id']
        self.assertEqual(create_res.data['admission_number'], 'ADM-2026-999')
        self.assertIsNotNone(create_res.data['current_enrolment'])
        self.assertEqual(create_res.data['current_enrolment']['roll_number'], '15')

        # 2. List with search
        list_res = self.client.get('/api/v1/students/?search=Priya')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        results = list_res.data.get('results', list_res.data) if isinstance(list_res.data, dict) else list_res.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['admission_number'], 'ADM-2026-999')

        # 3. Retrieve Detail
        detail_res = self.client.get(f'/api/v1/students/{student_id}/')
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(detail_res.data['enrolments']), 1)

        # 4. Partial update
        patch_res = self.client.patch(f'/api/v1/students/{student_id}/', {
            'emergency_contact_name': 'Sunita Deshmukh',
            'emergency_contact_number': '+91 9988776655'
        })
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['emergency_contact_name'], 'Sunita Deshmukh')

        # 5. Change status
        status_res = self.client.post(f'/api/v1/students/{student_id}/change-status/', {
            'status': 'INACTIVE'
        })
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data['status'], 'INACTIVE')

        # 6. Delete protection
        del_res = self.client.delete(f'/api/v1/students/{student_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Cannot delete student', del_res.data['detail'])

    def test_document_upload_and_secure_download_api(self):
        """Verify uploading and streaming document with authorized access."""
        self.client.force_authenticate(user=self.school_admin)

        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'ADM-DOC-001',
                'first_name': 'Vikram',
                'last_name': 'Rathore',
                'date_of_birth': datetime.date(2010, 6, 20),
                'gender': Student.GenderChoices.MALE
            }
        )

        dummy_file = SimpleUploadedFile("marksheet.pdf", b"%PDF-1.4 sample content", content_type="application/pdf")

        # 1. Upload Document
        upload_res = self.client.post(
            f'/api/v1/students/{student.id}/documents/',
            {
                'file': dummy_file,
                'document_type': 'PREVIOUS_MARKSHEET',
                'title': 'Grade 4 Marksheet'
            },
            format='multipart'
        )
        self.assertEqual(upload_res.status_code, status.HTTP_201_CREATED)
        doc_id = upload_res.data['id']

        # 2. Secure download
        download_res = self.client.get(f'/api/v1/students/{student.id}/documents/{doc_id}/download/')
        self.assertEqual(download_res.status_code, status.HTTP_200_OK)
        self.assertEqual(download_res['content-type'], 'application/pdf')

        # 3. Unauthenticated download fails with 403
        anon_client = APIClient()
        anon_res = anon_client.get(f'/api/v1/students/{student.id}/documents/{doc_id}/download/')
        self.assertEqual(anon_res.status_code, status.HTTP_403_FORBIDDEN)


class StudentEnhancementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school_admin_group = Group.objects.create(name='School Admin')
        self.school_admin = User.objects.create_user(
            username='admin_enhancer',
            password='Password123!'
        )
        self.school_admin.groups.add(self.school_admin_group)

        self.year2026 = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )
        self.year2027 = create_academic_year(
            name="2027–2028",
            start_date=datetime.date(2027, 6, 1),
            end_date=datetime.date(2028, 4, 30),
            is_active=False
        )
        self.grade8 = create_class_grade(name="Grade 8")
        self.class8_2026 = add_grade_to_academic_year(academic_year=self.year2026, class_grade=self.grade8)
        self.sec_a = create_section(academic_class=self.class8_2026, name="A")
        self.sec_b = create_section(academic_class=self.class8_2026, name="B")

    def test_auto_sequential_admission_number_generation(self):
        """Verify automatic sequential numbering format {PREFIX}{YEAR}{SEQUENCE} and independent yearly counters."""
        from students.services import generate_next_admission_number

        # First in 2026
        num1 = generate_next_admission_number(self.year2026)
        self.assertEqual(num1, "STU20260001")

        # Second in 2026
        num2 = generate_next_admission_number(self.year2026)
        self.assertEqual(num2, "STU20260002")

        # First in 2027 (resets to 0001 for new year)
        num_2027 = generate_next_admission_number(self.year2027)
        self.assertEqual(num_2027, "STU20270001")

    def test_auto_admission_number_preserves_existing_records_without_collision(self):
        """Verify that pre-existing manual/historical student records do not cause sequence collision."""
        from students.services import generate_next_admission_number

        # Create pre-existing student with STU20260005
        Student.objects.create(
            admission_number="STU20260005",
            first_name="Pre",
            last_name="Existing",
            date_of_birth=datetime.date(2012, 1, 1),
            gender=Student.GenderChoices.MALE
        )

        # Sequence should detect the existing STU20260005 and generate 0006
        next_num = generate_next_admission_number(self.year2026)
        self.assertEqual(next_num, "STU20260006")

    def test_student_creation_api_auto_admission_number(self):
        """Verify student creation endpoint automatically assigns sequence when admission_number is omitted."""
        self.client.force_authenticate(user=self.school_admin)

        payload = {
            'first_name': 'Kavya',
            'last_name': 'Iyer',
            'date_of_birth': '2013-04-12',
            'gender': 'FEMALE',
            'enrolment': {
                'academic_year': str(self.year2026.id),
                'academic_class': str(self.class8_2026.id),
                'section': str(self.sec_a.id)
            }
        }
        res = self.client.post('/api/v1/students/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data['admission_number'].startswith("STU2026"))
        self.assertEqual(res.data['first_name'], 'Kavya')

    def test_bulk_roll_number_assignment_preserves_existing(self):
        """Verify bulk roll number assignment sorts properly, never overwrites, and assigns max + 1 to new students."""
        self.client.force_authenticate(user=self.school_admin)

        # Create 3 students in Section A
        s1 = Student.objects.create(
            admission_number="STU20260101",
            first_name="Chirag",
            last_name="Dave",
            date_of_birth=datetime.date(2012, 1, 1),
            gender=Student.GenderChoices.MALE
        )
        s2 = Student.objects.create(
            admission_number="STU20260102",
            first_name="Aarav",
            last_name="Patel",
            date_of_birth=datetime.date(2012, 1, 1),
            gender=Student.GenderChoices.MALE
        )
        s3 = Student.objects.create(
            admission_number="STU20260103",
            first_name="Bhavesh",
            last_name="Shah",
            date_of_birth=datetime.date(2012, 1, 1),
            gender=Student.GenderChoices.MALE
        )

        e1 = StudentEnrolment.objects.create(
            student=s1, academic_year=self.year2026, academic_class=self.class8_2026, section=self.sec_a, roll_number=""
        )
        e2 = StudentEnrolment.objects.create(
            student=s2, academic_year=self.year2026, academic_class=self.class8_2026, section=self.sec_a, roll_number=""
        )
        e3 = StudentEnrolment.objects.create(
            student=s3, academic_year=self.year2026, academic_class=self.class8_2026, section=self.sec_a, roll_number=""
        )

        # Check status before assignment
        status_res = self.client.get(
            f'/api/v1/students/roll-numbers/status/?academic_year={self.year2026.id}&academic_class={self.class8_2026.id}&section={self.sec_a.id}'
        )
        self.assertEqual(status_res.status_code, status.HTTP_200_OK)
        self.assertEqual(status_res.data['total_enrolled'], 3)
        self.assertEqual(status_res.data['awaiting_assignment_count'], 3)

        # Assign Roll Numbers (default sort by first name: Aarav=1, Bhavesh=2, Chirag=3)
        assign_res = self.client.post('/api/v1/students/roll-numbers/assign/', {
            'academic_year': str(self.year2026.id),
            'academic_class': str(self.class8_2026.id),
            'section': str(self.sec_a.id)
        }, format='json')
        self.assertEqual(assign_res.status_code, status.HTTP_200_OK)
        self.assertEqual(assign_res.data['assigned_count'], 3)

        e1.refresh_from_db()
        e2.refresh_from_db()
        e3.refresh_from_db()

        self.assertEqual(e2.roll_number, "1") # Aarav
        self.assertEqual(e3.roll_number, "2") # Bhavesh
        self.assertEqual(e1.roll_number, "3") # Chirag

        # Now add a new student after initial assignment
        s4 = Student.objects.create(
            admission_number="STU20260104",
            first_name="Aakash",
            last_name="Mehta",
            date_of_birth=datetime.date(2012, 1, 1),
            gender=Student.GenderChoices.MALE
        )
        e4 = StudentEnrolment.objects.create(
            student=s4, academic_year=self.year2026, academic_class=self.class8_2026, section=self.sec_a, roll_number=""
        )

        # Re-run assignment: Aarav must NOT lose #1; Aakash should receive 4 (highest + 1)
        reassign_res = self.client.post('/api/v1/students/roll-numbers/assign/', {
            'academic_year': str(self.year2026.id),
            'academic_class': str(self.class8_2026.id),
            'section': str(self.sec_a.id)
        }, format='json')
        self.assertEqual(reassign_res.status_code, status.HTTP_200_OK)
        self.assertEqual(reassign_res.data['assigned_count'], 1)

        e2.refresh_from_db()
        e4.refresh_from_db()
        self.assertEqual(e2.roll_number, "1")
        self.assertEqual(e4.roll_number, "4")

    def test_certificate_preview_and_generation_api(self):
        """Verify previewing and generating a formal certificate PDF linked to the student dossier."""
        self.client.force_authenticate(user=self.school_admin)

        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'STU20260555',
                'first_name': 'Meera',
                'last_name': 'Nambiar',
                'date_of_birth': datetime.date(2011, 7, 19),
                'gender': Student.GenderChoices.FEMALE
            },
            enrolment_data={
                'academic_year': self.year2026,
                'academic_class': self.class8_2026,
                'section': self.sec_a,
            }
        )

        # 1. Preview certificate
        preview_res = self.client.post(f'/api/v1/students/{student.id}/certificates/preview/', {
            'certificate_type': 'BONAFIDE_CERTIFICATE',
            'additional_data': {}
        }, format='json')
        self.assertEqual(preview_res.status_code, status.HTTP_200_OK)
        self.assertIn('Meera Nambiar', preview_res.data['body_content'])
        self.assertIn('STU20260555', preview_res.data['body_content'])

        # 2. Generate certificate PDF
        gen_res = self.client.post(f'/api/v1/students/{student.id}/certificates/generate/', {
            'certificate_type': 'BONAFIDE_CERTIFICATE',
            'additional_data': {}
        }, format='json')
        self.assertEqual(gen_res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(gen_res.data['is_generated'])
        self.assertEqual(gen_res.data['certificate_type'], 'BONAFIDE_CERTIFICATE')
        doc_id = gen_res.data['id']

        # 3. Download the generated certificate
        download_res = self.client.get(f'/api/v1/students/{student.id}/documents/{doc_id}/download/')
        self.assertEqual(download_res.status_code, status.HTTP_200_OK)
        self.assertEqual(download_res['content-type'], 'application/pdf')
        # Content starts with PDF signature %PDF
        content = b"".join(download_res.streaming_content)
        self.assertTrue(content.startswith(b"%PDF"))

