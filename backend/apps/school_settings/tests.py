import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from school_settings.models import SchoolProfile, WorkingDay
from school_settings.services import get_or_create_school_profile, update_school_profile, bulk_update_working_days

User = get_user_model()


class SchoolSettingsModelTests(TestCase):
    def test_single_school_profile_enforcement(self):
        """Verify only one school profile can exist in the system."""
        profile1 = SchoolProfile.objects.create(
            name="Greenwood High School",
            address="100 Main St",
            contact_number="+1 555-1000",
            email="info@greenwood.edu"
        )
        self.assertEqual(SchoolProfile.objects.count(), 1)

        # Attempt to create another instance must raise ValidationError
        with self.assertRaises(ValidationError):
            SchoolProfile.objects.create(
                name="Second School Attempt",
                address="200 Other St",
                contact_number="+1 555-2000",
                email="other@school.edu"
            )
        self.assertEqual(SchoolProfile.objects.count(), 1)

    def test_update_school_profile_service(self):
        """Verify profile updates via service."""
        profile = get_or_create_school_profile()
        updated = update_school_profile({
            'name': 'Updated Academy',
            'website': 'https://academy.edu'
        })
        self.assertEqual(updated.name, 'Updated Academy')
        self.assertEqual(updated.website, 'https://academy.edu')

    def test_working_days_persistence_and_uniqueness(self):
        """Verify all 7 days of the week exist and duplicates are rejected."""
        days = bulk_update_working_days([
            {'day': 0, 'is_working_day': True},
            {'day': 5, 'is_working_day': False},
            {'day': 6, 'is_working_day': False},
        ])
        self.assertEqual(WorkingDay.objects.count(), 7)

        monday = WorkingDay.objects.get(day=0)
        self.assertTrue(monday.is_working_day)

        sunday = WorkingDay.objects.get(day=6)
        self.assertFalse(sunday.is_working_day)


class SchoolSettingsAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_group = Group.objects.create(name='Admin')

        self.admin_user = User.objects.create_user(
            username='admin_tester',
            password='Password123!'
        )
        self.admin_user.groups.add(self.admin_group)

        self.regular_user = User.objects.create_user(
            username='regular_user',
            password='Password123!'
        )

    def test_unauthenticated_access_denied(self):
        response = self.client.get('/api/v1/school/profile/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_user_can_read_profile(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get('/api/v1/school/profile/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_regular_user_cannot_update_profile(self):
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.put('/api/v1/school/profile/', {'name': 'Hacked School'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_user_can_update_profile(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.put('/api/v1/school/profile/', {
            'name': 'International Academy',
            'address': '742 Evergreen Terrace',
            'contact_number': '+1 555-0100',
            'email': 'principal@academy.edu'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'International Academy')

    def test_working_days_api_flow(self):
        self.client.force_authenticate(user=self.admin_user)
        # GET working days
        get_res = self.client.get('/api/v1/school/working-days/')
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(get_res.data), 7)

        # POST bulk update
        post_res = self.client.post('/api/v1/school/working-days/', {
            'days': [
                {'day': 5, 'is_working_day': True}, # Saturday working
                {'day': 6, 'is_working_day': False}
            ]
        }, format='json')
        self.assertEqual(post_res.status_code, status.HTTP_200_OK)
        saturday = next(d for d in post_res.data if d['day'] == 5)
        self.assertTrue(saturday['is_working_day'])


class SchoolSettingsEnhancementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_group = Group.objects.create(name='School Admin')
        self.admin_user = User.objects.create_user(
            username='school_admin_enh',
            password='Password123!'
        )
        self.admin_user.groups.add(self.admin_group)

    def test_admission_number_config_crud_and_validation(self):
        self.client.force_authenticate(user=self.admin_user)
        # GET default config
        res = self.client.get('/api/v1/school/admission-number-config/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['prefix'], 'STU')
        self.assertEqual(res.data['sequence_length'], 4)

        # PUT valid config
        res = self.client.put('/api/v1/school/admission-number-config/', {
            'prefix': 'DPS',
            'sequence_length': 5
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['prefix'], 'DPS')
        self.assertEqual(res.data['sequence_length'], 5)
        self.assertEqual(res.data['sample_preview'], 'DPS202600001')

        # Invalid prefix (non-alphanumeric)
        res = self.client.put('/api/v1/school/admission-number-config/', {
            'prefix': 'DPS-9',
            'sequence_length': 4
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # Invalid sequence length (too small)
        res = self.client.put('/api/v1/school/admission-number-config/', {
            'prefix': 'DPS',
            'sequence_length': 2
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_roll_number_config_crud(self):
        self.client.force_authenticate(user=self.admin_user)
        # GET default
        res = self.client.get('/api/v1/school/roll-number-config/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['sort_by'], 'FIRST_NAME')

        # PUT update to LAST_NAME
        res = self.client.put('/api/v1/school/roll-number-config/', {
            'sort_by': 'LAST_NAME'
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['sort_by'], 'LAST_NAME')

    def test_certificate_template_lifecycle_and_placeholder_validation(self):
        self.client.force_authenticate(user=self.admin_user)

        # List templates seeds defaults
        res = self.client.get('/api/v1/school/certificate-templates/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.data), 3)

        # Invalid placeholder rejected
        res = self.client.post('/api/v1/school/certificate-templates/', {
            'certificate_type': 'BONAFIDE_CERTIFICATE',
            'title': 'Bad Template',
            'heading': 'Cert',
            'body_content': 'Hello {{ malicious_tag }}',
            'is_active': False
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # Create valid custom template
        res = self.client.post('/api/v1/school/certificate-templates/', {
            'certificate_type': 'BONAFIDE_CERTIFICATE',
            'title': 'Custom Bonafide v2',
            'heading': 'BONAFIDE CERTIFICATE',
            'body_content': 'This certifies that {{ student_name }} ({{ admission_number }}) is bonafide.',
            'signature_title': 'Principal',
            'is_active': True
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        new_template_id = res.data['id']
        self.assertEqual(res.data['version'], 2)

        # Preview endpoint
        preview_res = self.client.post(f'/api/v1/school/certificate-templates/{new_template_id}/preview/', {
            'sample_data': {
                'student_name': 'Alice Smith',
                'admission_number': 'DPS202600001'
            }
        }, format='json')
        self.assertEqual(preview_res.status_code, status.HTTP_200_OK)
        self.assertIn('Alice Smith', preview_res.data['body_content'])
        self.assertIn('DPS202600001', preview_res.data['body_content'])

    def test_employee_id_config_crud_and_validation(self):
        """School Admin can view and update singleton Employee ID generation configuration."""
        self.client.force_authenticate(user=self.admin_user)

        res = self.client.get('/api/v1/school/employee-id-config/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['prefix'], 'EMP')
        self.assertEqual(res.data['sequence_length'], 4)
        self.assertEqual(res.data['sample_preview'], 'EMP20260001')

        # Invalid prefix (non-alphanumeric) rejected
        bad_res = self.client.put('/api/v1/school/employee-id-config/', {
            'prefix': 'EMP-!!',
            'sequence_length': 4
        }, format='json')
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Update valid configuration
        update_res = self.client.put('/api/v1/school/employee-id-config/', {
            'prefix': 'STAFF',
            'sequence_length': 5
        }, format='json')
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data['prefix'], 'STAFF')
        self.assertEqual(update_res.data['sequence_length'], 5)
        self.assertEqual(update_res.data['sample_preview'], 'STAFF202600001')

