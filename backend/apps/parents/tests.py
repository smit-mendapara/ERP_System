import datetime
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from academics.services import create_academic_year, create_class_grade, add_grade_to_academic_year, create_section
from students.models import Student
from students.services import create_student_with_enrolment
from parents.models import Family, Guardian, FamilyGuardian, StudentGuardian
from parents.services import (
    create_family_with_guardians,
    change_family_primary_guardian,
    add_guardian_to_family,
    remove_guardian_from_family,
    update_guardian,
    toggle_guardian_status,
    toggle_family_status,
    link_student_to_family_and_guardians,
    update_student_guardian_relationship,
    delete_student_guardian_relationship
)
from parents.selectors import search_families_for_admission, list_families

User = get_user_model()


class FamilyAndGuardianModelTests(TestCase):
    def setUp(self):
        self.year = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )
        self.grade = create_class_grade(name="Grade 5")
        self.academic_class = add_grade_to_academic_year(academic_year=self.year, class_grade=self.grade)
        self.section = create_section(academic_class=self.academic_class, name="A")

    def test_family_creation_with_single_and_multiple_guardians(self):
        """Test family creation with single and multiple guardians, ensuring exactly one primary."""
        # Single guardian
        family1 = create_family_with_guardians(
            family_label="Agrawal Household",
            guardians_data=[
                {
                    'full_name': 'Ramesh Kumar Agrawal',
                    'mobile_number': '+91 9876543210',
                    'email': 'ramesh@example.com',
                    'occupation': 'Business'
                }
            ]
        )
        self.assertEqual(family1.guardians.count(), 1)
        self.assertEqual(family1.primary_guardian.full_name, 'Ramesh Kumar Agrawal')
        self.assertEqual(family1.display_name, 'Ramesh Kumar Agrawal')
        self.assertTrue(FamilyGuardian.objects.get(family=family1, guardian=family1.primary_guardian).is_primary)

        # Multiple guardians
        family2 = create_family_with_guardians(
            family_label="Sharma Family",
            guardians_data=[
                {
                    'full_name': 'Rajesh Sharma',
                    'mobile_number': '9876543211',
                    'occupation': 'Architect'
                },
                {
                    'full_name': 'Sunita Sharma',
                    'mobile_number': '9876543212',
                    'occupation': 'Doctor'
                }
            ],
            primary_guardian_index=1  # Sunita primary
        )
        self.assertEqual(family2.guardians.count(), 2)
        self.assertEqual(family2.primary_guardian.full_name, 'Sunita Sharma')
        self.assertEqual(family2.display_name, 'Sunita Sharma')

    def test_primary_guardian_change(self):
        """Changing primary guardian must update display dynamically and maintain exactly one primary."""
        family = create_family_with_guardians(
            family_label="Patel Household",
            guardians_data=[
                {'full_name': 'Jatin Patel', 'mobile_number': '9800000001'},
                {'full_name': 'Bhavna Patel', 'mobile_number': '9800000002'}
            ],
            primary_guardian_index=0
        )
        self.assertEqual(family.display_name, 'Jatin Patel')

        bhavna = family.guardians.get(full_name='Bhavna Patel')
        change_family_primary_guardian(family_id=family.id, new_primary_guardian_id=bhavna.id)
        family.refresh_from_db()

        self.assertEqual(family.primary_guardian, bhavna)
        self.assertEqual(family.display_name, 'Bhavna Patel')
        self.assertEqual(FamilyGuardian.objects.filter(family=family, is_primary=True).count(), 1)

    def test_primary_guardian_removal_prevention(self):
        """Cannot remove primary guardian while leaving the family without another primary."""
        family = create_family_with_guardians(
            family_label="Mehta Household",
            guardians_data=[
                {'full_name': 'Kirit Mehta', 'mobile_number': '9800000011'},
                {'full_name': 'Rita Mehta', 'mobile_number': '9800000012'}
            ],
            primary_guardian_index=0
        )
        kirit = family.guardians.get(full_name='Kirit Mehta')

        with self.assertRaises(ValidationError):
            remove_guardian_from_family(family_id=family.id, guardian_id=kirit.id)

    def test_multiple_students_in_one_family_and_single_family_per_student(self):
        """Siblings belong to the same family; every student belongs to exactly one family."""
        family = create_family_with_guardians(
            family_label="Verma Household",
            guardians_data=[
                {'full_name': 'Sanjay Verma', 'mobile_number': '9811111111'}
            ]
        )

        student1, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'STU20260010',
                'first_name': 'Aarav',
                'last_name': 'Verma',
                'date_of_birth': datetime.date(2014, 2, 10),
                'gender': Student.GenderChoices.MALE,
                'family': family
            },
            enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section}
        )

        student2, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'STU20260011',
                'first_name': 'Ananya',
                'last_name': 'Verma',
                'date_of_birth': datetime.date(2016, 5, 14),
                'gender': Student.GenderChoices.FEMALE,
                'family': family
            },
            enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section}
        )

        self.assertEqual(student1.family, family)
        self.assertEqual(student2.family, family)
        self.assertEqual(family.students.count(), 2)

    def test_student_specific_relationships_and_foreign_guardian_rejection(self):
        """Guardians hold child-specific relationship types; foreign guardians are rejected."""
        family = create_family_with_guardians(
            family_label="Gupta Household",
            guardians_data=[
                {'full_name': 'Manoj Gupta', 'mobile_number': '9822222221'},
                {'full_name': 'Seema Gupta', 'mobile_number': '9822222222'}
            ]
        )
        manoj = family.guardians.get(full_name='Manoj Gupta')
        seema = family.guardians.get(full_name='Seema Gupta')

        student, _ = create_student_with_enrolment(
            student_data={
                'admission_number': 'STU20260012',
                'first_name': 'Rohan',
                'last_name': 'Gupta',
                'date_of_birth': datetime.date(2013, 7, 20),
                'gender': Student.GenderChoices.MALE,
                'family': family
            },
            enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section}
        )

        # Link Manoj as Father, Seema as Mother
        rel1 = StudentGuardian.objects.create(
            student=student,
            guardian=manoj,
            relationship_type=StudentGuardian.RelationshipChoices.FATHER
        )
        rel2 = StudentGuardian.objects.create(
            student=student,
            guardian=seema,
            relationship_type=StudentGuardian.RelationshipChoices.MOTHER
        )
        self.assertEqual(student.guardian_relationships.count(), 2)
        self.assertEqual(rel1.relationship_type, 'FATHER')
        self.assertEqual(rel2.relationship_type, 'MOTHER')

        # Duplicate relationship must raise IntegrityError
        from django.db import transaction
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                StudentGuardian.objects.create(
                    student=student,
                    guardian=manoj,
                    relationship_type=StudentGuardian.RelationshipChoices.OTHER
                )

        # Foreign guardian belonging to another family must be rejected by clean()
        other_family = create_family_with_guardians(
            family_label="Stranger Household",
            guardians_data=[{'full_name': 'Stranger Parent', 'mobile_number': '9833333333'}]
        )
        stranger = other_family.guardians.first()
        bad_rel = StudentGuardian(student=student, guardian=stranger, relationship_type='OTHER')
        with self.assertRaises(ValidationError):
            bad_rel.clean()


class FamilySearchAndAdmissionTests(TestCase):
    def setUp(self):
        self.year = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=True
        )
        self.grade = create_class_grade(name="Grade 7")
        self.academic_class = add_grade_to_academic_year(academic_year=self.year, class_grade=self.grade)
        self.section = create_section(academic_class=self.academic_class, name="A")

        self.family = create_family_with_guardians(
            family_label="Kapadia Residence",
            guardians_data=[
                {
                    'full_name': 'Nitin Kapadia',
                    'mobile_number': '+91 9898989898',
                    'email': 'nitin@kapadia.com',
                    'occupation': 'Merchant'
                },
                {
                    'full_name': 'Varsha Kapadia',
                    'mobile_number': '+91 9797979797',
                    'email': 'varsha@kapadia.com',
                    'occupation': 'Educator'
                }
            ],
            primary_guardian_index=0
        )

    def test_search_family_by_multiple_attributes(self):
        """Family search must match primary guardian, other guardian, mobile, and family label."""
        # By primary guardian name
        res1 = search_families_for_admission("Nitin")
        self.assertEqual(len(res1), 1)
        self.assertEqual(res1[0].primary_guardian.full_name, "Nitin Kapadia")

        # By other guardian name
        res2 = search_families_for_admission("Varsha")
        self.assertEqual(len(res2), 1)

        # By mobile number
        res3 = search_families_for_admission("9898989898")
        self.assertEqual(len(res3), 1)

        # By family label
        res4 = search_families_for_admission("Kapadia Residence")
        self.assertEqual(len(res4), 1)

    def test_admission_workflow_option_a_new_family(self):
        """Option A: Admission creates Student, Family, Guardians, FamilyGuardians, and relationships atomically."""
        student, enrolment = create_student_with_enrolment(
            student_data={
                'first_name': 'Dev',
                'last_name': 'Desai',
                'date_of_birth': datetime.date(2015, 3, 10),
                'gender': Student.GenderChoices.MALE
            },
            enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section},
            family_data={
                'workflow': 'NEW',
                'family_label': 'Desai Household',
                'primary_guardian_index': 0,
                'guardians': [
                    {
                        'full_name': 'Haresh Desai',
                        'mobile_number': '9844444441',
                        'email': 'haresh@desai.com',
                        'occupation': 'Dentist',
                        'relationship_type': 'FATHER'
                    },
                    {
                        'full_name': 'Geeta Desai',
                        'mobile_number': '9844444442',
                        'relationship_type': 'MOTHER'
                    }
                ]
            }
        )
        self.assertIsNotNone(student.family)
        self.assertEqual(student.family.display_name, 'Haresh Desai')
        self.assertEqual(student.family.guardians.count(), 2)
        self.assertEqual(student.guardian_relationships.count(), 2)
        rel_father = student.guardian_relationships.get(guardian__full_name='Haresh Desai')
        self.assertEqual(rel_father.relationship_type, 'FATHER')

    def test_admission_workflow_option_b_existing_family_sibling(self):
        """Option B: Sibling admission reuses existing family without duplicating guardians or altering primary."""
        # Admit first sibling
        student1, _ = create_student_with_enrolment(
            student_data={
                'first_name': 'Kavya',
                'last_name': 'Kapadia',
                'date_of_birth': datetime.date(2014, 8, 12),
                'gender': Student.GenderChoices.FEMALE
            },
            enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section},
            family_data={
                'workflow': 'EXISTING',
                'family_id': self.family.id,
                'selected_guardians': [
                    {'guardian_id': self.family.primary_guardian.id, 'relationship_type': 'FATHER'}
                ]
            }
        )

        # Admit second sibling
        nitin = self.family.guardians.get(full_name='Nitin Kapadia')
        varsha = self.family.guardians.get(full_name='Varsha Kapadia')

        student2, _ = create_student_with_enrolment(
            student_data={
                'first_name': 'Krish',
                'last_name': 'Kapadia',
                'date_of_birth': datetime.date(2016, 11, 24),
                'gender': Student.GenderChoices.MALE
            },
            enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section},
            family_data={
                'workflow': 'EXISTING',
                'family_id': self.family.id,
                'selected_guardians': [
                    {'guardian_id': nitin.id, 'relationship_type': 'FATHER'},
                    {'guardian_id': varsha.id, 'relationship_type': 'MOTHER'}
                ]
            }
        )

        self.assertEqual(student1.family, self.family)
        self.assertEqual(student2.family, self.family)
        self.assertEqual(self.family.students.count(), 2)
        # Guardians count in family remains exactly 2 (NO DUPLICATION)
        self.assertEqual(self.family.guardians.count(), 2)
        # Primary guardian remains Nitin
        self.assertEqual(self.family.primary_guardian, nitin)

    def test_atomic_rollback_on_failed_admission(self):
        """If admission fails validation, no orphan families or guardians are created."""
        initial_family_count = Family.objects.count()
        initial_guardian_count = Guardian.objects.count()

        with self.assertRaises(ValidationError):
            create_student_with_enrolment(
                student_data={
                    'first_name': '',  # invalid blank first name
                    'last_name': 'Failed',
                    'date_of_birth': datetime.date(2015, 1, 1),
                    'gender': Student.GenderChoices.MALE
                },
                enrolment_data={'academic_year': self.year, 'academic_class': self.academic_class, 'section': self.section},
                family_data={
                    'workflow': 'NEW',
                    'family_label': 'Rollback Family',
                    'guardians': [
                        {'full_name': 'Ghost Parent', 'mobile_number': '9000000000'}
                    ]
                }
            )

        self.assertEqual(Family.objects.count(), initial_family_count)
        self.assertEqual(Guardian.objects.count(), initial_guardian_count)


class FamilyAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_group = Group.objects.create(name='School Admin')
        self.admin_user = User.objects.create_user(username='school_admin', password='Password123!')
        self.admin_user.groups.add(self.admin_group)

        self.regular_user = User.objects.create_user(username='regular_staff', password='Password123!', is_staff=True)

        self.family = create_family_with_guardians(
            family_label="Joshi Household",
            guardians_data=[
                {'full_name': 'Pravin Joshi', 'mobile_number': '9855555551', 'occupation': 'Accountant'},
                {'full_name': 'Meena Joshi', 'mobile_number': '9855555552', 'occupation': 'Homemaker'}
            ],
            primary_guardian_index=0
        )

    def test_authorization_enforcement(self):
        """Unauthenticated and regular users (even is_staff) cannot access family APIs."""
        # Unauthenticated
        res = self.client.get('/api/v1/guardians/families/')
        self.assertIn(res.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])

        # Authenticated non-School Admin
        self.client.force_authenticate(user=self.regular_user)
        res = self.client.get('/api/v1/guardians/families/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_family_listing_displays_primary_guardian_name(self):
        """Family listing displays primary guardian name as main title, not surname or label."""
        self.client.force_authenticate(user=self.admin_user)
        res = self.client.get('/api/v1/guardians/families/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get('results', res.data)
        family_item = next(f for f in results if f['id'] == str(self.family.id))

        self.assertEqual(family_item['display_name'], 'Pravin Joshi')
        self.assertEqual(family_item['primary_guardian_name'], 'Pravin Joshi')
        self.assertEqual(family_item['family_label'], 'Joshi Household')
        self.assertIn('Meena Joshi', family_item['other_guardian_names'])

    def test_change_primary_guardian_api(self):
        """School Admin can change primary guardian via API."""
        self.client.force_authenticate(user=self.admin_user)
        meena = self.family.guardians.get(full_name='Meena Joshi')

        res = self.client.post(f'/api/v1/guardians/families/{self.family.id}/change-primary/', {
            'guardian_id': str(meena.id)
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['display_name'], 'Meena Joshi')

    def test_add_and_remove_guardian_api(self):
        """School Admin can add guardian to family and remove non-primary guardian."""
        self.client.force_authenticate(user=self.admin_user)

        # Add Uncle
        res = self.client.post(f'/api/v1/guardians/families/{self.family.id}/add-guardian/', {
            'full_name': 'Kishore Joshi',
            'mobile_number': '9855555553',
            'occupation': 'Chemist'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        new_guardian_id = res.data['id']

        # Remove Uncle
        del_res = self.client.delete(f'/api/v1/guardians/families/{self.family.id}/guardians/{new_guardian_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_admission_search_endpoint(self):
        """Search endpoint returns rich family summaries for Option B sibling selection."""
        self.client.force_authenticate(user=self.admin_user)
        res = self.client.get('/api/v1/guardians/families/search-admission/?q=Pravin')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.data), 1)
        match = res.data[0]
        self.assertEqual(match['primary_guardian_name'], 'Pravin Joshi')
        self.assertIn('guardians', match)
        self.assertEqual(len(match['guardians']), 2)
