import datetime
import hashlib
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section, Subject, ClassSubject
from academics.services import (
    create_academic_year,
    create_class_grade,
    add_grade_to_academic_year,
    create_section,
    create_subject,
    allocate_subject_to_class
)
from school_settings.models import EmployeeIDConfig
from school_settings.services import get_or_create_employee_id_config, update_employee_id_config
from staff.models import (
    StaffCategory,
    Department,
    Designation,
    EmployeeIDSequence,
    Staff,
    StaffInvitation,
    ClassTeacherAssignment,
    SubjectTeacherAssignment
)
from staff.services import (
    ensure_default_staff_data,
    generate_next_employee_id,
    create_staff_member,
    update_staff_member,
    create_staff_invitation,
    regenerate_staff_invitation,
    revoke_staff_invitation,
    validate_invitation_token,
    accept_staff_invitation,
    assign_class_teacher,
    assign_subject_teacher
)

User = get_user_model()


class StaffSetupMixin:
    """Helper mixin to set up baseline academic, staff, and auth objects for tests."""
    def setUpStaffInfrastructure(self):
        ensure_default_staff_data()

        # Auth Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.staff_group, _ = Group.objects.get_or_create(name='Staff')

        # School Admin user
        self.school_admin_user = User.objects.create_user(
            username='schooladmin_test',
            password='TestPassword123!',
            email='admin@school.test',
            is_staff=False,
            is_superuser=False
        )
        self.school_admin_user.groups.add(self.admin_group)

        # Regular user
        self.regular_user = User.objects.create_user(
            username='regular_user_test',
            password='TestPassword123!',
            email='user@school.test',
            is_staff=False,
            is_superuser=False
        )

        # Super Admin
        self.super_admin_user = User.objects.create_superuser(
            username='superadmin_test',
            password='TestPassword123!',
            email='super@school.test'
        )

        # Categories
        self.cat_teaching = StaffCategory.objects.get(code='TEACHER')
        self.cat_non_teaching = StaffCategory.objects.get(code='ACCOUNTANT')

        # Departments
        self.dept_acad = Department.objects.get(code='ACAD')
        self.dept_fin = Department.objects.get(code='FIN')

        # Designations
        self.desig_teacher = Designation.objects.get(name='Teacher')
        self.desig_accountant = Designation.objects.get(name='Accountant')

        # Academics
        self.year = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )
        self.grade_10 = create_class_grade(name="Class 10")
        self.class_10 = add_grade_to_academic_year(academic_year=self.year, class_grade=self.grade_10)
        self.section_a = create_section(academic_class=self.class_10, name="A")
        self.section_b = create_section(academic_class=self.class_10, name="B")

        self.subject_math = create_subject(name="Mathematics", code="MATH101")
        self.subject_eng = create_subject(name="English", code="ENG101")
        self.class_subject_math = allocate_subject_to_class(
            academic_class=self.class_10,
            subject=self.subject_math,
            subject_type=ClassSubject.SubjectType.CORE
        )
        self.class_subject_eng = allocate_subject_to_class(
            academic_class=self.class_10,
            subject=self.subject_eng,
            subject_type=ClassSubject.SubjectType.CORE
        )


class StaffCategoryDepartmentDesignationTests(TestCase, StaffSetupMixin):
    def setUp(self):
        self.setUpStaffInfrastructure()

    def test_configurable_categories_and_teaching_flag(self):
        """School Admin can create categories with teaching vs non-teaching classification."""
        cat = StaffCategory.objects.create(
            name="Lab Assistant",
            code="LAB_AST",
            is_teaching=False,
            description="Assists science laboratory practicals."
        )
        self.assertEqual(cat.name, "Lab Assistant")
        self.assertFalse(cat.is_teaching)

        # Duplicate case-insensitive name rejected
        with self.assertRaises(ValidationError):
            dup = StaffCategory(name="lab assistant", code="LAB_AST2", is_teaching=False)
            dup.full_clean()

    def test_safe_deactivation_and_deletion_protection(self):
        """Prevent deletion of categories, departments, and designations with attached staff."""
        staff, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Prof. John Doe',
                'category': self.cat_teaching,
                'department': self.dept_acad,
                'designation': self.desig_teacher,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9999900001'
            }
        )

        # Attempt to delete referenced category fails
        with self.assertRaises(ValidationError):
            self.cat_teaching.delete()

        # Attempt to delete referenced department fails
        with self.assertRaises(ValidationError):
            self.dept_acad.delete()

        # Attempt to delete referenced designation fails
        with self.assertRaises(ValidationError):
            self.desig_teacher.delete()

        # Safe deactivation is allowed
        self.cat_teaching.is_active = False
        self.cat_teaching.save()
        self.assertFalse(StaffCategory.objects.get(id=self.cat_teaching.id).is_active)


class EmployeeIDGenerationTests(TestCase, StaffSetupMixin):
    def setUp(self):
        self.setUpStaffInfrastructure()

    def test_employee_id_automatic_sequential_generation(self):
        """Employee IDs are generated automatically using {PREFIX}{YEAR}{SEQUENCE}."""
        config = get_or_create_employee_id_config()
        self.assertEqual(config.prefix, "EMP")
        self.assertEqual(config.sequence_length, 4)

        id1 = generate_next_employee_id(year=2026)
        id2 = generate_next_employee_id(year=2026)
        id3 = generate_next_employee_id(year=2026)

        self.assertEqual(id1, "EMP20260001")
        self.assertEqual(id2, "EMP20260002")
        self.assertEqual(id3, "EMP20260003")

    def test_employee_id_config_change_affects_future_ids(self):
        """Changing prefix and sequence length produces updated format for subsequent IDs."""
        update_employee_id_config(prefix="DPS", sequence_length=5)
        new_id = generate_next_employee_id(year=2026)
        self.assertEqual(new_id, "DPS202600001")

    def test_employee_id_permanent_preservation_no_reuse(self):
        """IDs are permanently preserved and not reused even if staff record is deactivated."""
        staff, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Alice Smith',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500001'
            }
        )
        first_id = staff.employee_id
        self.assertTrue(first_id.startswith("EMP2026"))

        # Deactivate staff
        staff.is_active = False
        staff.employment_status = Staff.EmploymentStatus.TERMINATED
        staff.save()

        # Next staff member gets subsequent ID, not first_id
        staff2, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Bob Jones',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500002'
            }
        )
        self.assertNotEqual(staff2.employee_id, first_id)


class StaffInvitationWorkflowTests(TestCase, StaffSetupMixin):
    def setUp(self):
        self.setUpStaffInfrastructure()

    def test_invitation_creation_and_secure_hashing(self):
        """Staff creation generates single-use token; raw token is not stored in DB."""
        staff, invitation, raw_token = create_staff_member(
            staff_data={
                'full_name': 'David Miller',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500003'
            }
        )
        self.assertEqual(invitation.status, StaffInvitation.InvitationStatus.PENDING)
        self.assertTrue(invitation.is_valid())

        # Verify only SHA-256 hash is stored
        expected_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()
        self.assertEqual(invitation.token_hash, expected_hash)
        self.assertNotEqual(invitation.token_hash, raw_token)

    def test_invitation_expiry_after_24_hours(self):
        """Invitation expires after 24 hours."""
        staff, invitation, raw_token = create_staff_member(
            staff_data={
                'full_name': 'Emily Watson',
                'category': self.cat_non_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500004'
            }
        )
        # Advance clock by 25 hours
        expired_time = timezone.now() - datetime.timedelta(hours=25)
        StaffInvitation.objects.filter(id=invitation.id).update(expires_at=expired_time)

        invitation.refresh_from_db()
        self.assertEqual(invitation.effective_status, StaffInvitation.InvitationStatus.EXPIRED)
        self.assertFalse(invitation.is_valid())

        with self.assertRaises(ValidationError):
            validate_invitation_token(raw_token)

    def test_invitation_acceptance_and_user_linking(self):
        """Staff member accepts invitation, creating User account with designated non-privileged group."""
        staff, invitation, raw_token = create_staff_member(
            staff_data={
                'full_name': 'Fiona Gallagher',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500005',
                'email': 'fiona@school.test'
            }
        )

        user, updated_staff = accept_staff_invitation(
            raw_token=raw_token,
            username='fiona_teacher',
            password='ValidPassword987!'
        )

        self.assertEqual(user.username, 'fiona_teacher')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.groups.filter(name='Teacher').exists())
        self.assertFalse(user.groups.filter(name='School Admin').exists())

        # Check Staff linked
        self.assertEqual(updated_staff.user, user)
        self.assertTrue(updated_staff.has_account)

        # Check invitation marked Accepted
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, StaffInvitation.InvitationStatus.ACCEPTED)

        # Prevents reuse
        with self.assertRaises(ValidationError):
            accept_staff_invitation(
                raw_token=raw_token,
                username='fiona_again',
                password='ValidPassword987!'
            )

    def test_invitation_revocation_and_regeneration(self):
        """Regenerating invitation revokes previous token and issues fresh 24h token."""
        staff, inv1, raw_token1 = create_staff_member(
            staff_data={
                'full_name': 'George Clark',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500006'
            }
        )

        # Regenerate
        inv2, raw_token2 = regenerate_staff_invitation(staff)
        inv1.refresh_from_db()

        self.assertEqual(inv1.status, StaffInvitation.InvitationStatus.REVOKED)
        self.assertEqual(inv2.status, StaffInvitation.InvitationStatus.PENDING)
        self.assertNotEqual(raw_token1, raw_token2)

        # Old token cannot be validated or accepted
        with self.assertRaises(ValidationError):
            validate_invitation_token(raw_token1)

        # New token succeeds
        valid_inv = validate_invitation_token(raw_token2)
        self.assertEqual(valid_inv.id, inv2.id)

    def test_staff_assigned_library_department_and_librarian_designation_activates_librarian_on_acceptance(self):
        """Staff with Department=Library and Designation=Librarian automatically gets Librarian group upon user onboarding."""
        dept_lib = Department.objects.get(code='LIB')
        desig_lib = Designation.objects.get(code='LIB')

        staff, invitation, raw_token = create_staff_member(
            staff_data={
                'full_name': 'Eleanor Vance',
                'category': self.cat_non_teaching,
                'department': dept_lib,
                'designation': desig_lib,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500099',
                'email': 'eleanor@school.test'
            }
        )

        self.assertEqual(invitation.role_group_name, 'Librarian')

        user, updated_staff = accept_staff_invitation(
            raw_token=raw_token,
            username='eleanor_librarian',
            password='ValidPassword987!'
        )

        self.assertTrue(user.groups.filter(name='Librarian').exists())

    def test_existing_staff_updated_to_library_and_librarian_activates_librarian_role(self):
        """Updating existing staff to Department=Library and Designation=Librarian automatically assigns Librarian group."""
        staff, invitation, raw_token = create_staff_member(
            staff_data={
                'full_name': 'Henry Higgins',
                'category': self.cat_non_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500098',
                'email': 'henry@school.test'
            }
        )

        user, updated_staff = accept_staff_invitation(
            raw_token=raw_token,
            username='henry_assistant',
            password='ValidPassword987!'
        )
        self.assertFalse(user.groups.filter(name='Librarian').exists())

        # Now update department to Library and designation to Librarian
        dept_lib = Department.objects.get(code='LIB')
        desig_lib = Designation.objects.get(code='LIB')

        update_staff_member(
            staff_instance=updated_staff,
            staff_data={
                'department': dept_lib,
                'designation': desig_lib
            }
        )

        user.refresh_from_db()
        self.assertTrue(user.groups.filter(name='Librarian').exists())

    def test_prevent_privilege_escalation(self):
        """Invitation role cannot be manipulated to grant School Admin or Superuser."""
        staff, inv, raw_token = create_staff_member(
            staff_data={
                'full_name': 'Hacker Staff',
                'category': self.cat_non_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500007'
            }
        )
        # Attempt to set privileged group on invitation directly
        StaffInvitation.objects.filter(id=inv.id).update(role_group_name='School Admin')

        user, _ = accept_staff_invitation(
            raw_token=raw_token,
            username='hacker_user',
            password='ValidPassword987!'
        )
        # Acceptance enforces demotion from School Admin
        self.assertFalse(user.groups.filter(name='School Admin').exists())
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)


class TeacherAssignmentTests(TestCase, StaffSetupMixin):
    def setUp(self):
        self.setUpStaffInfrastructure()

        self.teacher1, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Mr. Isaac Newton',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500008'
            }
        )
        self.teacher2, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Dr. Albert Einstein',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500009'
            }
        )
        self.accountant, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Mr. Non Teaching',
                'category': self.cat_non_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500010'
            }
        )

    def test_class_teacher_assignment_and_single_teacher_per_section_rule(self):
        """Assign class teacher to section; enforces at most one class teacher per section per year."""
        assign1 = assign_class_teacher(
            academic_year=self.year,
            section=self.section_a,
            teacher=self.teacher1
        )
        self.assertEqual(assign1.teacher, self.teacher1)
        self.assertEqual(assign1.section, self.section_a)

        # Reassigning Section A to Teacher 2 updates the assignment (maintains exactly 1 class teacher)
        assign2 = assign_class_teacher(
            academic_year=self.year,
            section=self.section_a,
            teacher=self.teacher2
        )
        self.assertEqual(assign2.teacher, self.teacher2)
        self.assertEqual(ClassTeacherAssignment.objects.filter(section=self.section_a).count(), 1)

    def test_non_teaching_staff_rejected_from_teacher_assignments(self):
        """Non-teaching staff members cannot receive class teacher or subject assignments."""
        with self.assertRaises(ValidationError):
            assign_class_teacher(
                academic_year=self.year,
                section=self.section_a,
                teacher=self.accountant
            )

        with self.assertRaises(ValidationError):
            assign_subject_teacher(
                academic_year=self.year,
                academic_class=self.class_10,
                section=self.section_a,
                subject=self.subject_math,
                teacher=self.accountant
            )

    def test_subject_teacher_multiple_sections_and_distinct_teachers(self):
        """
        A teacher may teach multiple subjects and multiple sections.
        The same subject may have different teachers in different sections.
        """
        # Teacher 1 teaches Math in Section A
        assign_math_a = assign_subject_teacher(
            academic_year=self.year,
            academic_class=self.class_10,
            section=self.section_a,
            subject=self.subject_math,
            teacher=self.teacher1
        )
        # Teacher 1 also teaches Math in Section B
        assign_math_b = assign_subject_teacher(
            academic_year=self.year,
            academic_class=self.class_10,
            section=self.section_b,
            subject=self.subject_math,
            teacher=self.teacher1
        )
        # Teacher 1 also teaches English in Section A
        assign_eng_a = assign_subject_teacher(
            academic_year=self.year,
            academic_class=self.class_10,
            section=self.section_a,
            subject=self.subject_eng,
            teacher=self.teacher1
        )

        self.assertEqual(SubjectTeacherAssignment.objects.filter(teacher=self.teacher1).count(), 3)

        # Section B English taught by Teacher 2
        assign_eng_b = assign_subject_teacher(
            academic_year=self.year,
            academic_class=self.class_10,
            section=self.section_b,
            subject=self.subject_eng,
            teacher=self.teacher2
        )
        self.assertEqual(assign_eng_b.teacher, self.teacher2)

    def test_invalid_combinations_rejected(self):
        """Assigning subject not offered in class is rejected."""
        unallocated_subject = create_subject(name="French", code="FRN101")

        with self.assertRaises(ValidationError):
            assign_subject_teacher(
                academic_year=self.year,
                academic_class=self.class_10,
                section=self.section_a,
                subject=unallocated_subject,
                teacher=self.teacher1
            )


class StaffAPITests(TestCase, StaffSetupMixin):
    def setUp(self):
        self.setUpStaffInfrastructure()
        self.client = APIClient()

    def test_school_admin_can_create_staff_and_receive_invitation_link(self):
        """School Admin creates staff profile via API and receives generated invitation link."""
        self.client.force_authenticate(user=self.school_admin_user)

        payload = {
            'full_name': 'Prof. Marie Curie',
            'category': str(self.cat_teaching.id),
            'department': str(self.dept_acad.id),
            'designation': str(self.desig_teacher.id),
            'gender': 'FEMALE',
            'joining_date': '2026-06-01',
            'employment_type': 'PERMANENT',
            'employment_status': 'ACTIVE',
            'mobile_number': '+91 9876543211',
            'email': 'marie@school.test',
            'qualification': 'PhD Physics & Chemistry',
            'experience': '10 years'
        }

        response = self.client.post('/api/v1/staff/members/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('employee_id', response.data)
        self.assertTrue(response.data['employee_id'].startswith('EMP2026'))
        self.assertIn('invitation', response.data)
        self.assertIn('token', response.data['invitation'])
        self.assertIn('link', response.data['invitation'])

    def test_unauthenticated_and_regular_user_denied_management_api(self):
        """Unauthenticated clients and regular users are denied management access."""
        # Unauthenticated
        response = self.client.post('/api/v1/staff/members/', {'full_name': 'Denied'}, format='json')
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])

        # Regular non-admin user
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post('/api/v1/staff/members/', {'full_name': 'Denied'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_public_invitation_flow_api(self):
        """Public validation and acceptance API workflow."""
        staff, invitation, raw_token = create_staff_member(
            staff_data={
                'full_name': 'Public Setup Staff',
                'category': self.cat_teaching,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500011',
                'email': 'public@school.test'
            }
        )

        # 1. Public validate endpoint
        validate_res = self.client.get(f'/api/v1/staff/invitations/validate/?token={raw_token}')
        self.assertEqual(validate_res.status_code, status.HTTP_200_OK)
        self.assertTrue(validate_res.data['valid'])
        self.assertEqual(validate_res.data['staff_name'], 'Public Setup Staff')

        # 2. Public accept endpoint
        accept_payload = {
            'token': raw_token,
            'username': 'public_teacher_user',
            'password': 'ValidPass123!@#',
            'confirm_password': 'ValidPass123!@#'
        }
        accept_res = self.client.post('/api/v1/staff/invitations/accept/', accept_payload, format='json')
        self.assertEqual(accept_res.status_code, status.HTTP_200_OK)
        self.assertTrue(accept_res.data['success'])

        # 3. Staff now has user linked
        staff.refresh_from_db()
        self.assertIsNotNone(staff.user)
        self.assertEqual(staff.user.username, 'public_teacher_user')

    def test_staff_search_and_filtering_api(self):
        """Staff listing supports name/ID search and category/department filtering."""
        self.client.force_authenticate(user=self.school_admin_user)

        s1, _, _ = create_staff_member(
            staff_data={
                'full_name': 'Sarah Connor',
                'category': self.cat_teaching,
                'department': self.dept_acad,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500012'
            }
        )
        s2, _, _ = create_staff_member(
            staff_data={
                'full_name': 'John Connor',
                'category': self.cat_non_teaching,
                'department': self.dept_fin,
                'joining_date': datetime.date(2026, 6, 1),
                'mobile_number': '+91 9876500013'
            }
        )

        # Search by name
        res_search = self.client.get('/api/v1/staff/members/?search=Sarah')
        self.assertEqual(res_search.status_code, status.HTTP_200_OK)
        results = res_search.data.get('results', res_search.data)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['full_name'], 'Sarah Connor')

        # Filter by department
        res_filter = self.client.get(f'/api/v1/staff/members/?department={self.dept_fin.id}')
        self.assertEqual(res_filter.status_code, status.HTTP_200_OK)
        results_fin = res_filter.data.get('results', res_filter.data)
        self.assertEqual(len(results_fin), 1)
        self.assertEqual(results_fin[0]['full_name'], 'John Connor')

