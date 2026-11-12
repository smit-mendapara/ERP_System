import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db.utils import IntegrityError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from academics.models import AcademicYear, AcademicTerm, ClassGrade, AcademicClass, Section, Subject, ClassSubject
from academics.services import (
    activate_academic_year,
    create_academic_year,
    create_academic_term,
    create_class_grade,
    add_grade_to_academic_year,
    create_section,
    create_subject,
    allocate_subject_to_class
)

User = get_user_model()


class AcademicsModelTests(TestCase):
    def setUp(self):
        self.year = create_academic_year(
            name="2026–2027",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2027, 4, 30),
            is_active=False
        )

    def test_academic_year_end_date_must_be_after_start_date(self):
        """Verify invalid date ranges are rejected."""
        with self.assertRaises(ValidationError):
            create_academic_year(
                name="Invalid Year",
                start_date=datetime.date(2026, 6, 1),
                end_date=datetime.date(2026, 5, 1)
            )

    def test_single_active_academic_year_atomic_activation(self):
        """Verify that activating a year atomically deactivates any existing active year."""
        year1 = self.year
        year2 = create_academic_year(
            name="2027–2028",
            start_date=datetime.date(2027, 6, 1),
            end_date=datetime.date(2028, 4, 30),
            is_active=False
        )

        activate_academic_year(year1.id)
        year1.refresh_from_db()
        self.assertTrue(year1.is_active)
        self.assertEqual(AcademicYear.objects.filter(is_active=True).count(), 1)

        # Activate second year
        activate_academic_year(year2.id)
        year1.refresh_from_db()
        year2.refresh_from_db()
        self.assertFalse(year1.is_active)
        self.assertTrue(year2.is_active)
        self.assertEqual(AcademicYear.objects.filter(is_active=True).count(), 1)

    def test_academic_term_validation_within_parent_year(self):
        """Verify term dates must fall within the parent academic year."""
        # Term outside academic year range
        with self.assertRaises(ValidationError):
            create_academic_term(
                academic_year=self.year,
                name="Invalid Term",
                start_date=datetime.date(2026, 4, 1), # Before year start date (June 1)
                end_date=datetime.date(2026, 10, 31)
            )

    def test_academic_term_overlap_prevention(self):
        """Verify overlapping terms in the same academic year are rejected."""
        create_academic_term(
            academic_year=self.year,
            name="Term 1",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2026, 10, 31)
        )

        # Overlapping term
        with self.assertRaises(ValidationError):
            create_academic_term(
                academic_year=self.year,
                name="Term 2 Overlap",
                start_date=datetime.date(2026, 10, 15), # Overlaps with Term 1
                end_date=datetime.date(2027, 2, 28)
            )

    def test_class_grade_creation_requires_only_name(self):
        """Verify class/grade can be created with only name (no academic level field)."""
        grade = create_class_grade(name="Class 5")
        self.assertEqual(grade.name, "Class 5")
        self.assertTrue(grade.is_active)
        self.assertGreater(grade.display_order, 0)

        # Duplicate class grade name prevented
        with self.assertRaises(ValidationError):
            create_class_grade(name="Class 5")

    def test_academic_class_and_section_hierarchy(self):
        """Verify AcademicClass links grade to year, and sections belong to AcademicClass."""
        grade = create_class_grade(name="UKG")
        academic_class = add_grade_to_academic_year(
            academic_year=self.year,
            class_grade=grade
        )
        self.assertEqual(academic_class.class_grade.name, "UKG")
        self.assertEqual(academic_class.academic_year.name, "2026–2027")

        # Duplicate academic class in same year rejected
        with self.assertRaises(ValidationError):
            add_grade_to_academic_year(
                academic_year=self.year,
                class_grade=grade
            )

        # Create sections
        sec_a = create_section(academic_class=academic_class, name="A")
        sec_b = create_section(academic_class=academic_class, name="B")
        self.assertEqual(academic_class.sections.count(), 2)

        # Duplicate section name in same class rejected
        with self.assertRaises(ValidationError):
            create_section(academic_class=academic_class, name="A")

    def test_subject_creation_and_case_insensitive_uniqueness(self):
        """Verify subject catalogue creation and case-insensitive constraints."""
        sub1 = create_subject(name="Mathematics", code="MATH", description="Core math syllabus")
        self.assertEqual(sub1.code, "MATH")

        # Duplicate code in lowercase must be rejected
        with self.assertRaises(ValidationError):
            create_subject(name="Applied Mathematics", code="math")

        # Duplicate name in lowercase must be rejected
        with self.assertRaises(ValidationError):
            create_subject(name="mathematics", code="MTH2")

    def test_class_subject_allocation_and_duplicate_prevention(self):
        """Verify allocating subjects to academic classes and Core/Elective types."""
        grade = create_class_grade(name="Class 8")
        ac_class = add_grade_to_academic_year(academic_year=self.year, class_grade=grade)
        math = create_subject(name="Mathematics", code="MATH")
        art = create_subject(name="Fine Arts", code="ART")

        # Allocate Math as CORE
        alloc1 = allocate_subject_to_class(
            academic_class=ac_class,
            subject=math,
            subject_type=ClassSubject.SubjectType.CORE
        )
        self.assertEqual(alloc1.subject_type, ClassSubject.SubjectType.CORE)

        # Duplicate allocation in same academic class rejected
        with self.assertRaises(ValidationError):
            allocate_subject_to_class(
                academic_class=ac_class,
                subject=math
            )

        # Allocate Art as ELECTIVE
        alloc2 = allocate_subject_to_class(
            academic_class=ac_class,
            subject=art,
            subject_type=ClassSubject.SubjectType.ELECTIVE
        )
        self.assertEqual(alloc2.subject_type, ClassSubject.SubjectType.ELECTIVE)
        self.assertEqual(ac_class.class_subjects.count(), 2)

    def test_subject_deletion_protection(self):
        """Verify allocated subjects cannot be deleted destructively."""
        from django.db.models import ProtectedError
        grade = create_class_grade(name="Class 9")
        ac_class = add_grade_to_academic_year(academic_year=self.year, class_grade=grade)
        science = create_subject(name="Science", code="SCI")
        allocate_subject_to_class(academic_class=ac_class, subject=science)

        # Direct deletion of referenced subject must raise ProtectedError
        with self.assertRaises(ProtectedError):
            science.delete()


class AcademicsAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_group = Group.objects.create(name='Admin')

        self.admin_user = User.objects.create_user(
            username='admin_api_user',
            password='Password123!'
        )
        self.admin_user.groups.add(self.admin_group)

        self.regular_user = User.objects.create_user(
            username='regular_api_user',
            password='Password123!'
        )

    def test_unauthenticated_access_denied(self):
        res = self.client.get('/api/v1/academics/academic-years/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_academic_year_crud_and_activation(self):
        self.client.force_authenticate(user=self.admin_user)

        # Create academic year
        create_res = self.client.post('/api/v1/academics/academic-years/', {
            'name': '2026–2027',
            'start_date': '2026-06-01',
            'end_date': '2027-04-30',
            'is_active': False
        })
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        year_id = create_res.data['id']

        # Activate academic year via explicit endpoint
        activate_res = self.client.post(f'/api/v1/academics/academic-years/{year_id}/activate/')
        self.assertEqual(activate_res.status_code, status.HTTP_200_OK)
        self.assertTrue(activate_res.data['is_active'])

    def test_class_grade_and_section_api_flow(self):
        self.client.force_authenticate(user=self.admin_user)

        # 1. Create Academic Year
        y_res = self.client.post('/api/v1/academics/academic-years/', {
            'name': '2026–2027',
            'start_date': '2026-06-01',
            'end_date': '2027-04-30',
            'is_active': True
        })
        year_id = y_res.data['id']

        # 2. Create reusable ClassGrade with ONLY name
        g_res = self.client.post('/api/v1/academics/class-grades/', {
            'name': 'Class 10'
        })
        self.assertEqual(g_res.status_code, status.HTTP_201_CREATED)
        grade_id = g_res.data['id']

        # 3. Add Grade to Academic Year -> AcademicClass
        ac_res = self.client.post('/api/v1/academics/academic-classes/', {
            'academic_year': year_id,
            'class_grade': grade_id
        })
        self.assertEqual(ac_res.status_code, status.HTTP_201_CREATED)
        academic_class_id = ac_res.data['id']

        # 4. Create Sections under AcademicClass
        s_res = self.client.post('/api/v1/academics/sections/', {
            'academic_class': academic_class_id,
            'name': 'A'
        })
        self.assertEqual(s_res.status_code, status.HTTP_201_CREATED)

        # 5. List Sections filtered by academic_class
        list_res = self.client.get(f'/api/v1/academics/sections/?academic_class={academic_class_id}')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        # Results may be in pagination or list
        results = list_res.data.get('results', list_res.data) if isinstance(list_res.data, dict) else list_res.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['name'], 'A')

    def test_subject_api_crud_search_and_toggle(self):
        """Verify full Subject catalogue CRUD, search and toggle via API."""
        self.client.force_authenticate(user=self.admin_user)

        # 1. Create Subject
        create_res = self.client.post('/api/v1/academics/subjects/', {
            'name': 'Physics',
            'code': 'phy101',
            'description': 'Introductory Physics'
        })
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data['code'], 'PHY101')
        subject_id = create_res.data['id']

        # 2. Search Subject by code/name
        search_res = self.client.get('/api/v1/academics/subjects/?search=phy')
        self.assertEqual(search_res.status_code, status.HTTP_200_OK)
        results = search_res.data.get('results', search_res.data) if isinstance(search_res.data, dict) else search_res.data
        self.assertEqual(len(results), 1)

        # 3. Toggle Active
        toggle_res = self.client.post(f'/api/v1/academics/subjects/{subject_id}/toggle-active/')
        self.assertEqual(toggle_res.status_code, status.HTTP_200_OK)
        self.assertFalse(toggle_res.data['is_active'])

        # 4. Update Subject
        patch_res = self.client.patch(f'/api/v1/academics/subjects/{subject_id}/', {
            'description': 'Advanced Physics'
        })
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['description'], 'Advanced Physics')

    def test_class_subject_api_flow(self):
        """Verify allocating subjects to academic class via API and protection on delete."""
        self.client.force_authenticate(user=self.admin_user)

        # 1. Setup Year and Grade
        y_res = self.client.post('/api/v1/academics/academic-years/', {
            'name': '2026–2027',
            'start_date': '2026-06-01',
            'end_date': '2027-04-30',
            'is_active': True
        })
        year_id = y_res.data['id']
        g_res = self.client.post('/api/v1/academics/class-grades/', {'name': 'Class 10'})
        grade_id = g_res.data['id']
        ac_res = self.client.post('/api/v1/academics/academic-classes/', {
            'academic_year': year_id,
            'class_grade': grade_id
        })
        academic_class_id = ac_res.data['id']

        # 2. Setup Subjects
        s1 = self.client.post('/api/v1/academics/subjects/', {'name': 'Chemistry', 'code': 'CHEM'})
        s2 = self.client.post('/api/v1/academics/subjects/', {'name': 'Music', 'code': 'MUS'})
        chem_id = s1.data['id']
        music_id = s2.data['id']

        # 3. Allocate Chemistry as CORE
        alloc1 = self.client.post('/api/v1/academics/class-subjects/', {
            'academic_class': academic_class_id,
            'subject': chem_id,
            'subject_type': 'CORE',
            'display_order': 1
        })
        self.assertEqual(alloc1.status_code, status.HTTP_201_CREATED)

        # 4. Allocate Music as ELECTIVE
        alloc2 = self.client.post('/api/v1/academics/class-subjects/', {
            'academic_class': academic_class_id,
            'subject': music_id,
            'subject_type': 'ELECTIVE',
            'display_order': 2
        })
        self.assertEqual(alloc2.status_code, status.HTTP_201_CREATED)

        # 5. Duplicate allocation rejected with 400
        dup = self.client.post('/api/v1/academics/class-subjects/', {
            'academic_class': academic_class_id,
            'subject': chem_id,
            'subject_type': 'CORE'
        })
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # 6. Filter class-subjects by class and year
        filter_res = self.client.get(f'/api/v1/academics/class-subjects/?academic_class={academic_class_id}&subject_type=CORE')
        self.assertEqual(filter_res.status_code, status.HTTP_200_OK)
        results = filter_res.data.get('results', filter_res.data) if isinstance(filter_res.data, dict) else filter_res.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['subject_name'], 'Chemistry')

        # 7. Attempting to delete allocated Chemistry subject fails with 400 ProtectedError
        del_sub = self.client.delete(f'/api/v1/academics/subjects/{chem_id}/')
        self.assertEqual(del_sub.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('allocated to one or more academic classes', del_sub.data['detail'])

    def test_subject_api_permissions(self):
        """Verify unauthenticated and regular users cannot modify subjects."""
        # Unauthenticated POST fails
        res_unauth = self.client.post('/api/v1/academics/subjects/', {'name': 'Biology', 'code': 'BIO'})
        self.assertEqual(res_unauth.status_code, status.HTTP_403_FORBIDDEN)

        # Regular user POST fails
        self.client.force_authenticate(user=self.regular_user)
        res_reg = self.client.post('/api/v1/academics/subjects/', {'name': 'Biology', 'code': 'BIO'})
        self.assertEqual(res_reg.status_code, status.HTTP_403_FORBIDDEN)
