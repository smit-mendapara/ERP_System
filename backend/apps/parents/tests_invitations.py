import datetime
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from parents.models import Family, Guardian, GuardianInvitation
from parents.services import (
    create_guardian_invitation,
    accept_guardian_invitation,
    revoke_guardian_invitation,
)
from students.models import Student

User = get_user_model()


class GuardianAndStudentOnboardingInvitationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.admin_user = User.objects.create_user(username='admin_inv', password='password123')
        self.admin_user.groups.add(self.admin_group)

        self.ay = AcademicYear.objects.create(
            name='2026-2027',
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True,
        )
        self.grade = ClassGrade.objects.create(name='Class 5', display_order=5)
        self.ac = AcademicClass.objects.create(academic_year=self.ay, class_grade=self.grade)
        self.sec = Section.objects.create(academic_class=self.ac, name='A')

    def test_guardian_invitation_full_lifecycle(self):
        family = Family.objects.create(family_label='Patel Family')
        guardian = Guardian.objects.create(
            family=family,
            full_name='Rajesh Patel',
            mobile_number='9876543210',
            email='rajesh@example.com',
        )
        family.primary_guardian = guardian
        family.save()

        self.client.force_authenticate(user=self.admin_user)

        # 1. Generate link
        res_gen = self.client.post(
            f'/api/v1/guardians/invitations/guardian/{guardian.id}/',
            {'action': 'generate'},
            format='json',
        )
        self.assertEqual(res_gen.status_code, status.HTTP_201_CREATED)
        raw_token = res_gen.data['raw_token']
        self.assertTrue(res_gen.data['invite_link'].startswith('/guardian-invite/'))

        # 2. Public validate
        self.client.force_authenticate(user=None)
        res_val = self.client.get(f'/api/v1/guardians/invitations/validate/{raw_token}/')
        self.assertEqual(res_val.status_code, status.HTTP_200_OK)
        self.assertTrue(res_val.data['valid'])
        self.assertEqual(res_val.data['guardian_name'], 'Rajesh Patel')

        # 3. Public accept
        res_acc = self.client.post(
            '/api/v1/guardians/invitations/accept/',
            {'token': raw_token, 'username': 'rajesh.patel', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(res_acc.status_code, status.HTTP_201_CREATED)

        guardian.refresh_from_db()
        self.assertIsNotNone(guardian.user)
        self.assertEqual(guardian.user.username, 'rajesh.patel')
        self.assertFalse(guardian.user.is_staff)
        self.assertFalse(guardian.user.is_superuser)
        self.assertTrue(guardian.user.groups.filter(name='Guardian').exists())

        # 4. Token cannot be reused
        res_reuse = self.client.get(f'/api/v1/guardians/invitations/validate/{raw_token}/')
        self.assertEqual(res_reuse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_student_onboarding_generates_both_links_and_reuses_existing_guardian(self):
        self.client.force_authenticate(user=self.admin_user)

        # 1. Admit first child with NEW family -> generates BOTH student_invitation & guardian_invitation
        payload_1 = {
            'first_name': 'Aarav',
            'last_name': 'Mehta',
            'date_of_birth': '2015-06-15',
            'gender': 'MALE',
            'enrolment': {
                'academic_year': str(self.ay.id),
                'academic_class': str(self.ac.id),
                'section': str(self.sec.id),
            },
            'family_data': {
                'workflow': 'NEW',
                'family_label': 'Mehta Household',
                'primary_guardian_index': 0,
                'guardians': [
                    {
                        'full_name': 'Suresh Mehta',
                        'mobile_number': '9998887771',
                        'email': 'suresh@example.com',
                        'relationship_type': 'FATHER',
                    }
                ],
            },
        }
        res1 = self.client.post('/api/v1/students/', payload_1, format='json')
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(res1.data.get('student_invitation'))
        self.assertIsNotNone(res1.data.get('guardian_invitation'))
        self.assertTrue(res1.data['student_invitation']['link'].startswith('/student-invite/'))
        self.assertTrue(res1.data['guardian_invitation']['link'].startswith('/guardian-invite/'))

        # 2. Guardian accepts their invite
        g_token = res1.data['guardian_invitation']['token']
        accept_guardian_invitation(raw_token=g_token, username='mehta.parent', password='StrongPassword123!')

        # 3. Admit sibling into EXISTING family -> generates student_invitation, does NOT generate new guardian_invitation
        family_id = res1.data['family_id']
        guardian_id = res1.data['guardian_invitation']['guardian_id']
        payload_2 = {
            'first_name': 'Diya',
            'last_name': 'Mehta',
            'date_of_birth': '2017-08-20',
            'gender': 'FEMALE',
            'enrolment': {
                'academic_year': str(self.ay.id),
                'academic_class': str(self.ac.id),
                'section': str(self.sec.id),
            },
            'family_data': {
                'workflow': 'EXISTING',
                'family_id': family_id,
                'selected_guardians': [
                    {'guardian_id': guardian_id, 'relationship_type': 'FATHER'}
                ],
            },
        }
        res2 = self.client.post('/api/v1/students/', payload_2, format='json')
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(res2.data.get('student_invitation'))
        self.assertIsNone(res2.data.get('guardian_invitation'))
        self.assertTrue(res2.data['guardian_account_status']['has_account'])
        self.assertEqual(res2.data['guardian_account_status']['username'], 'mehta.parent')

        # 4. Parent logs in and /auth/me/ returns BOTH children in portal_children
        parent_user = User.objects.get(username='mehta.parent')
        self.client.force_authenticate(user=parent_user)
        me_res = self.client.get('/api/v1/auth/me/')
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertTrue(me_res.data['is_guardian'])
        child_names = [c['full_name'] for c in me_res.data['portal_children']]
        self.assertEqual(len(child_names), 2)
        self.assertIn('Aarav Mehta', child_names)
        self.assertIn('Diya Mehta', child_names)
