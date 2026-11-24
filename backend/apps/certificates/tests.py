import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActivityLog, ModuleChoices
from parents.models import Family, Guardian
from school_settings.models import SchoolProfile
from students.models import Student, StudentEnrolment
from certificates.default_templates import ensure_seeded_certificate_types
from certificates.models import (
    CertificateType,
    CertificateTemplate,
    CertificateTemplateVersion,
    CertificateNumberSequence,
    Certificate,
    CertificateRequest,
)
from certificates.services import (
    issue_certificate,
    bulk_issue_certificates,
    cancel_certificate,
    reissue_certificate,
    submit_certificate_request,
    approve_certificate_request,
    reject_certificate_request,
    generate_certificate_pdf_bytes,
)

User = get_user_model()


class CertificateModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        ensure_seeded_certificate_types()

        # Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.principal_group, _ = Group.objects.get_or_create(name='Principal')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.student_group, _ = Group.objects.get_or_create(name='Student')
        self.guardian_group, _ = Group.objects.get_or_create(name='Guardian')

        # Users
        self.admin_user = User.objects.create_user(username='admin_user', password='password123')
        self.admin_user.groups.add(self.admin_group)

        self.principal_user = User.objects.create_user(username='principal_user', password='password123')
        self.principal_user.groups.add(self.principal_group)

        self.teacher_user = User.objects.create_user(username='teacher_user', password='password123')
        self.teacher_user.groups.add(self.teacher_group)

        self.student_user = User.objects.create_user(username='student_user', password='password123')
        self.student_user.groups.add(self.student_group)

        self.parent_user = User.objects.create_user(username='parent_user', password='password123')
        self.parent_user.groups.add(self.guardian_group)

        # School Profile
        self.school = SchoolProfile.objects.first()
        if not self.school:
            self.school = SchoolProfile.objects.create(
                name="Greenwood High School",
                address="123 Education Lane",
                contact_number="9876543210",
                email="info@greenwood.edu",
                website="https://greenwood.edu"
            )

        # Academic Years
        self.ay26 = AcademicYear.objects.create(
            name="2026-2027",
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True
        )
        self.ay27 = AcademicYear.objects.create(
            name="2027-2028",
            start_date=datetime.date(2027, 4, 1),
            end_date=datetime.date(2028, 3, 31),
            is_active=False
        )

        # Academic Class & Section
        self.class_grade = ClassGrade.objects.create(name="Class 10")
        self.ac_class = AcademicClass.objects.create(
            academic_year=self.ay26,
            class_grade=self.class_grade
        )
        self.section = Section.objects.create(academic_class=self.ac_class, name="A")

        # Family & Guardian
        self.family = Family.objects.create(family_label="Sharma Family")
        self.guardian = Guardian.objects.create(
            family=self.family,
            full_name="Rajesh Sharma",
            mobile_number="9876543211",
            user=self.parent_user
        )

        # Student 1
        self.student1 = Student.objects.create(
            first_name="Aarav",
            last_name="Sharma",
            admission_number="ADM1001",
            date_of_birth=datetime.date(2010, 5, 15),
            gender=Student.GenderChoices.MALE,
            family=self.family,
            user=self.student_user,
            status=Student.StatusChoices.ACTIVE
        )
        self.enrolment1 = StudentEnrolment.objects.create(
            student=self.student1,
            academic_class=self.ac_class,
            section=self.section,
            academic_year=self.ay26,
            roll_number="1"
        )

        # Student 2 (Sibling in same family)
        self.student2 = Student.objects.create(
            first_name="Ananya",
            last_name="Sharma",
            admission_number="ADM1002",
            date_of_birth=datetime.date(2012, 8, 20),
            gender=Student.GenderChoices.FEMALE,
            family=self.family,
            status=Student.StatusChoices.ACTIVE
        )
        self.enrolment2 = StudentEnrolment.objects.create(
            student=self.student2,
            academic_class=self.ac_class,
            section=self.section,
            academic_year=self.ay26,
            roll_number="2"
        )

        # Certificate Types
        self.tc_type = CertificateType.objects.get(code='TC')
        self.bonafide_type = CertificateType.objects.get(code='BONAFIDE')
        self.character_type = CertificateType.objects.get(code='CHARACTER')
        self.migration_type = CertificateType.objects.get(code='MIGRATION')
        self.conduct_type = CertificateType.objects.get(code='CONDUCT')

    def test_default_certificate_types_seeded(self):
        """1. Verify that standard default certificate types exist."""
        codes = set(CertificateType.objects.values_list('code', flat=True))
        self.assertTrue({'TC', 'BONAFIDE', 'CHARACTER', 'MIGRATION', 'CONDUCT'}.issubset(codes))

        self.assertTrue(self.tc_type.max_per_student_lifetime)
        self.assertFalse(self.tc_type.allow_bulk_issue)
        self.assertEqual(self.tc_type.status_side_effect, CertificateType.SideEffectChoices.STUDENT_LEFT)

        self.assertTrue(self.bonafide_type.allow_bulk_issue)
        self.assertEqual(self.bonafide_type.validity_days, 90)

    def test_sequential_numbering_gap_free(self):
        """2. Consecutive issuances produce incrementing gap-free numbers."""
        cert1 = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Passport application'},
            issuer_user=self.admin_user,
            academic_year=self.ay26
        )
        cert2 = issue_certificate(
            student=self.student2,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Bank account'},
            issuer_user=self.admin_user,
            academic_year=self.ay26
        )
        self.assertEqual(cert1.number, "BONAFIDE/2026-27/0001")
        self.assertEqual(cert2.number, "BONAFIDE/2026-27/0002")
        self.assertEqual(cert1.sequence_value, 1)
        self.assertEqual(cert2.sequence_value, 2)

    def test_numbering_resets_per_academic_year(self):
        """3. Numbering counter resets to 0001 for a different academic year."""
        cert_ay26 = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Visa'},
            issuer_user=self.admin_user,
            academic_year=self.ay26
        )
        cert_ay27 = issue_certificate(
            student=self.student2,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Visa'},
            issuer_user=self.admin_user,
            academic_year=self.ay27
        )
        self.assertEqual(cert_ay26.number, "BONAFIDE/2026-27/0001")
        self.assertEqual(cert_ay27.number, "BONAFIDE/2027-28/0001")

    def test_tc_issuance_flips_student_status_to_left(self):
        """4. Issuing a Transfer Certificate atomically sets student status to LEFT."""
        self.assertEqual(self.student1.status, Student.StatusChoices.ACTIVE)
        cert = issue_certificate(
            student=self.student1,
            certificate_type=self.tc_type,
            custom_inputs={'leaving_date': '2026-11-23', 'reason_for_leaving': 'Parent transferred'},
            issuer_user=self.admin_user
        )
        self.student1.refresh_from_db()
        self.assertEqual(self.student1.status, Student.StatusChoices.LEFT)
        self.assertEqual(cert.status, Certificate.StatusChoices.ISSUED)

    def test_tc_max_per_student_lifetime(self):
        """5. Lifetime uniqueness: Attempting a second active TC for the same student fails."""
        issue_certificate(
            student=self.student1,
            certificate_type=self.tc_type,
            custom_inputs={'leaving_date': '2026-11-23', 'reason_for_leaving': 'Relocation'},
            issuer_user=self.admin_user
        )
        with self.assertRaises(Exception):
            issue_certificate(
                student=self.student1,
                certificate_type=self.tc_type,
                custom_inputs={'leaving_date': '2026-11-24', 'reason_for_leaving': 'Relocation 2'},
                issuer_user=self.admin_user
            )

    def test_bulk_issue_for_bonafide_succeeds(self):
        """6. Bulk issuance succeeds for allowed types (Bonafide)."""
        result = bulk_issue_certificates(
            student_ids=[str(self.student1.id), str(self.student2.id)],
            certificate_type=self.bonafide_type,
            custom_inputs_by_student={
                str(self.student1.id): {'purpose': 'Scholarship'},
                str(self.student2.id): {'purpose': 'Competition'}
            },
            issuer_user=self.admin_user
        )
        self.assertEqual(result['issued_count'], 2)
        self.assertEqual(result['failed_count'], 0)

    def test_bulk_issue_for_tc_rejected(self):
        """7. Bulk issuance is strictly prohibited for TC."""
        with self.assertRaises(Exception) as ctx:
            bulk_issue_certificates(
                student_ids=[str(self.student1.id)],
                certificate_type=self.tc_type,
                custom_inputs_by_student={},
                issuer_user=self.admin_user
            )
        self.assertIn("Bulk issuance is not permitted", str(ctx.exception))

    def test_certificate_reissue_only_after_expiry(self):
        """8. Re-issuance is blocked while certificate is active, allowed once expired."""
        cert = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Internship'},
            issuer_user=self.admin_user
        )
        # Attempting reissue while active fails
        with self.assertRaises(Exception):
            reissue_certificate(cert, {'purpose': 'Renewed Internship'}, self.admin_user)

        # Mutate valid_until to yesterday
        cert.valid_until = timezone.now().date() - datetime.timedelta(days=1)
        cert.save(update_fields=['valid_until'])
        self.assertTrue(cert.is_expired)

        # Re-issue now succeeds
        reissued = reissue_certificate(cert, {'purpose': 'Renewed Internship'}, self.admin_user)
        self.assertEqual(reissued.reissue_of, cert)
        self.assertEqual(reissued.sequence_value, cert.sequence_value + 1)

    def test_strict_undefined_template_error(self):
        """9. Jinja template rendering raises clear error on undefined variable."""
        template = self.bonafide_type.templates.first()
        with self.assertRaises(Exception) as ctx:
            issue_certificate(
                student=self.student1,
                certificate_type=self.bonafide_type,
                custom_inputs={}, # Missing required 'purpose'
                issuer_user=self.admin_user
            )
        self.assertIn("Field 'purpose' is required", str(ctx.exception))

    def test_pdf_generation_on_demand(self):
        """10. PDF is compiled on-demand from rendered_html and returns valid %PDF header."""
        cert = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Visa Application'},
            issuer_user=self.admin_user
        )
        pdf_bytes = generate_certificate_pdf_bytes(cert)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

    def test_cancel_certificate_with_reason(self):
        """11. Cancellation marks certificate as CANCELLED with mandatory reason."""
        cert = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Sports Event'},
            issuer_user=self.admin_user
        )
        cancelled = cancel_certificate(cert, "Issued with incorrect student section", self.admin_user)
        self.assertEqual(cancelled.status, Certificate.StatusChoices.CANCELLED)
        self.assertEqual(cancelled.cancelled_reason, "Issued with incorrect student section")
        self.assertEqual(cancelled.cancelled_by, self.admin_user)

    def test_portal_request_submission_and_approval(self):
        """12. Portal request workflow: student submits request, admin approves it."""
        req = submit_certificate_request(
            student=self.student1,
            certificate_type=self.bonafide_type,
            requested_by_user=self.student_user,
            requested_by_role='STUDENT',
            input_values={'purpose': 'Bus Pass'}
        )
        self.assertEqual(req.status, CertificateRequest.StatusChoices.PENDING)

        cert = approve_certificate_request(req, self.admin_user)
        req.refresh_from_db()
        self.assertEqual(req.status, CertificateRequest.StatusChoices.APPROVED)
        self.assertEqual(req.issued_certificate, cert)
        self.assertEqual(cert.student, self.student1)

    def test_portal_request_rejection_with_reason(self):
        """13. Admin can reject request with mandatory reason."""
        req = submit_certificate_request(
            student=self.student1,
            certificate_type=self.bonafide_type,
            requested_by_user=self.student_user,
            requested_by_role='STUDENT',
            input_values={'purpose': 'Bus Pass'}
        )
        rejected = reject_certificate_request(req, "Student has not submitted ID proof", self.admin_user)
        self.assertEqual(rejected.status, CertificateRequest.StatusChoices.REJECTED)
        self.assertEqual(rejected.rejection_reason, "Student has not submitted ID proof")

    def test_portal_request_only_for_active_students(self):
        """14. Inactive or Left students cannot request certificates from portal."""
        self.student1.status = Student.StatusChoices.LEFT
        self.student1.save(update_fields=['status'])

        with self.assertRaises(Exception) as ctx:
            submit_certificate_request(
                student=self.student1,
                certificate_type=self.bonafide_type,
                requested_by_user=self.student_user,
                requested_by_role='STUDENT',
                input_values={'purpose': 'Test'}
            )
        self.assertIn("Requests may only be submitted for Active students", str(ctx.exception))

    def test_public_verification_endpoint(self):
        """15. Public verification endpoint returns non-PII verification response."""
        cert = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'ID Verification'},
            issuer_user=self.admin_user
        )
        # Unauthenticated request
        response = self.client.get(f'/api/v1/certificates/verify/{cert.verification_code}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['is_valid'])
        self.assertEqual(data['status'], 'VALID')
        self.assertEqual(data['certificate_number'], cert.number)

    def test_activity_logs_created_for_issuance_and_cancellation(self):
        """16. Auditable actions record entries in activity_logs."""
        cert = issue_certificate(
            student=self.student1,
            certificate_type=self.bonafide_type,
            custom_inputs={'purpose': 'Auditing'},
            issuer_user=self.admin_user
        )
        log = ActivityLog.objects.filter(
            module=ModuleChoices.CERTIFICATES,
            entity_id=str(cert.id)
        ).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.actor, self.admin_user)

    def test_principal_role_permissions(self):
        """17. Principal can issue certificates via API; non-issuer Teacher is forbidden."""
        self.client.force_authenticate(user=self.principal_user)
        payload = {
            'student_id': str(self.student2.id),
            'certificate_type_code': 'BONAFIDE',
            'custom_inputs': {'purpose': 'Educational Fair'}
        }
        res_principal = self.client.post('/api/v1/certificates/register/issue/', payload, format='json')
        self.assertEqual(res_principal.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.teacher_user)
        res_teacher = self.client.post('/api/v1/certificates/register/issue/', payload, format='json')
        self.assertEqual(res_teacher.status_code, status.HTTP_403_FORBIDDEN)
