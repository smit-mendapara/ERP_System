import uuid
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError
from django.test import TestCase, RequestFactory
from rest_framework import status
from rest_framework.test import APIClient
from accounts.models import SchoolAdmin
from accounts.admin import SchoolAdminAdmin, SchoolAdminCreationForm
from accounts.permissions import (
    IsSuperAdmin,
    IsSchoolAdmin,
    IsSchoolAdminOrSuperAdmin,
    IsAuthenticatedApplicationUser
)

User = get_user_model()


class CustomUserModelTests(TestCase):
    """
    Test suite for the Custom User model and its integration with Django's
    built-in authentication, group, and permission mechanisms.
    """

    def test_user_creation_with_uuid(self):
        """Verify normal user creation and automatic UUID assignment."""
        user = User.objects.create_user(
            username='teacher_john',
            email='john@school.edu',
            password='SecurePassword123!',
            first_name='John',
            last_name='Doe'
        )
        self.assertIsInstance(user.id, uuid.UUID)
        self.assertEqual(user.username, 'teacher_john')
        self.assertEqual(user.email, 'john@school.edu')
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(str(user), 'teacher_john')

    def test_username_uniqueness(self):
        """Verify that duplicate usernames cannot be created."""
        User.objects.create_user(
            username='unique_user',
            password='Password123!'
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username='unique_user',
                password='AnotherPassword123!'
            )

    def test_password_hashing_and_verification(self):
        """Verify that password is automatically hashed and check_password works."""
        raw_password = 'ComplexSecretPassword99$'
        user = User.objects.create_user(
            username='user_security',
            password=raw_password
        )
        self.assertNotEqual(user.password, raw_password)
        self.assertTrue(user.password.startswith('pbkdf2_') or user.password.startswith('argon2'))
        self.assertTrue(user.check_password(raw_password))
        self.assertFalse(user.check_password('WrongPassword'))

    def test_create_superuser(self):
        """Verify superuser creation through the standard UserManager."""
        superuser = User.objects.create_superuser(
            username='super_admin',
            email='admin@school.edu',
            password='AdminPassword123!'
        )
        self.assertIsInstance(superuser.id, uuid.UUID)
        self.assertTrue(superuser.is_staff)
        self.assertTrue(superuser.is_superuser)
        self.assertTrue(superuser.is_active)

    def test_user_belongs_to_multiple_groups(self):
        """Verify that a user can be assigned to multiple Django Groups (roles)."""
        user = User.objects.create_user(
            username='multirole_user',
            password='Password123!'
        )
        admin_group = Group.objects.create(name='School Admin')
        teacher_group = Group.objects.create(name='Teacher')

        user.groups.add(admin_group, teacher_group)

        self.assertEqual(user.groups.count(), 2)
        group_names = set(user.groups.values_list('name', flat=True))
        self.assertEqual(group_names, {'School Admin', 'Teacher'})

    def test_permission_integration(self):
        """Verify standard Django permission checking via user and group."""
        user = User.objects.create_user(
            username='perm_user',
            password='Password123!'
        )
        content_type = ContentType.objects.get_for_model(User)
        permission = Permission.objects.create(
            codename='can_manage_students',
            name='Can Manage Students',
            content_type=content_type
        )

        self.assertFalse(user.has_perm('accounts.can_manage_students'))

        user.user_permissions.add(permission)
        user = User.objects.get(id=user.id)
        self.assertTrue(user.has_perm('accounts.can_manage_students'))

        user2 = User.objects.create_user(
            username='group_perm_user',
            password='Password123!'
        )
        role_group = Group.objects.create(name='Academic Staff')
        role_group.permissions.add(permission)
        user2.groups.add(role_group)

        user2 = User.objects.get(id=user2.id)
        self.assertTrue(user2.has_perm('accounts.can_manage_students'))


class DjangoAdminSchoolAdminWorkflowTests(TestCase):
    """
    Test suite for the dedicated Super Admin workflow in Django Admin.
    """

    def setUp(self):
        self.site = AdminSite()
        self.admin = SchoolAdminAdmin(SchoolAdmin, self.site)
        self.factory = RequestFactory()

        self.superuser = User.objects.create_superuser(
            username='django_superuser',
            email='superuser@school.edu',
            password='SuperPassword123!'
        )
        self.staff_user = User.objects.create_user(
            username='ordinary_staff',
            password='Password123!',
            is_staff=True,
            is_superuser=False
        )
        self.regular_user = User.objects.create_user(
            username='ordinary_user',
            password='Password123!',
            is_staff=False,
            is_superuser=False
        )

    def test_school_admin_creation_form_assigns_group_and_strips_staff_flags(self):
        """Verify SchoolAdminCreationForm automatically sets School Admin group, is_staff=False, is_superuser=False."""
        form_data = {
            'username': 'new_school_admin',
            'email': 'principal@school.edu',
            'first_name': 'Principal',
            'last_name': 'Skinner',
            'password1': 'ValidPassword123!',
            'password2': 'ValidPassword123!',
        }
        form = SchoolAdminCreationForm(data=form_data)
        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()
        self.assertEqual(user.username, 'new_school_admin')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)
        self.assertTrue(user.groups.filter(name='School Admin').exists())

    def test_only_superuser_has_access_to_school_admin_workflow(self):
        """Verify ordinary staff and regular users are denied access to SchoolAdminAdmin."""
        req_super = self.factory.get('/admin/accounts/schooladmin/')
        req_super.user = self.superuser
        self.assertTrue(self.admin.has_module_permission(req_super))
        self.assertTrue(self.admin.has_add_permission(req_super))

        req_staff = self.factory.get('/admin/accounts/schooladmin/')
        req_staff.user = self.staff_user
        self.assertFalse(self.admin.has_module_permission(req_staff))
        self.assertFalse(self.admin.has_add_permission(req_staff))

        req_regular = self.factory.get('/admin/accounts/schooladmin/')
        req_regular.user = self.regular_user
        self.assertFalse(self.admin.has_module_permission(req_regular))
        self.assertFalse(self.admin.has_add_permission(req_regular))


class AuthenticationAPITests(TestCase):
    """
    Test suite for the React authentication APIs under /api/v1/auth/.
    """

    def setUp(self):
        self.client = APIClient()
        self.school_admin_group, _ = Group.objects.get_or_create(name='School Admin')

        self.school_admin = User.objects.create_user(
            username='school_admin_user',
            email='admin@school.edu',
            first_name='Sarah',
            last_name='Connor',
            password='SecurePassword123!'
        )
        self.school_admin.groups.add(self.school_admin_group)

        self.superuser = User.objects.create_superuser(
            username='super_admin_user',
            email='root@school.edu',
            password='RootPassword123!'
        )

        self.inactive_user = User.objects.create_user(
            username='inactive_user',
            password='Password123!',
            is_active=False
        )

    def test_csrf_initialization_endpoint(self):
        """Verify GET /api/v1/auth/csrf/ sets and returns CSRF cookie."""
        res = self.client.get('/api/v1/auth/csrf/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('csrfToken', res.data)
        self.assertIn('csrftoken', res.cookies)

    def test_school_admin_successful_login(self):
        """Verify School Admin logs in successfully and receives user details with roles."""
        res = self.client.post('/api/v1/auth/login/', {
            'username': 'school_admin_user',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['username'], 'school_admin_user')
        self.assertIn('School Admin', res.data['roles'])
        self.assertIn('sessionid', self.client.cookies)

    def test_superuser_login_rejected_from_react_api(self):
        """CRITICAL: Verify Django superusers are explicitly rejected from the React API."""
        res = self.client.post('/api/v1/auth/login/', {
            'username': 'super_admin_user',
            'password': 'RootPassword123!'
        })
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('Super Admin accounts are restricted to the Django Admin panel', res.data['detail'])
        self.assertNotIn('sessionid', self.client.cookies)

    def test_invalid_credentials_rejected(self):
        """Verify invalid username/password fails with 401."""
        res = self.client.post('/api/v1/auth/login/', {
            'username': 'school_admin_user',
            'password': 'WrongPassword123!'
        })
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res.data['detail'], 'Invalid username or password.')

    def test_inactive_user_rejected(self):
        """Verify inactive accounts fail with 403."""
        res = self.client.post('/api/v1/auth/login/', {
            'username': 'inactive_user',
            'password': 'Password123!'
        })
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_current_user_me_endpoint(self):
        """Verify GET /api/v1/auth/me/ returns authenticated user's profile and roles."""
        self.client.force_authenticate(user=self.school_admin)
        res = self.client.get('/api/v1/auth/me/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['username'], 'school_admin_user')
        self.assertEqual(res.data['roles'], ['School Admin'])
        self.assertEqual(res.data['full_name'], 'Sarah Connor')

    def test_logout_terminates_session(self):
        """Verify POST /api/v1/auth/logout/ terminates the session."""
        self.client.login(username='school_admin_user', password='SecurePassword123!')
        logout_res = self.client.post('/api/v1/auth/logout/')
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        # After logout, accessing protected me endpoint should fail
        me_res = self.client.get('/api/v1/auth/me/')
        self.assertEqual(me_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_password_change_flow(self):
        """Verify authenticated user can change password with validation."""
        self.client.force_authenticate(user=self.school_admin)

        # Mismatch confirmation
        res_mismatch = self.client.post('/api/v1/auth/password-change/', {
            'old_password': 'SecurePassword123!',
            'new_password': 'BrandNewPassword99!',
            'confirm_password': 'MismatchPassword!'
        })
        self.assertEqual(res_mismatch.status_code, status.HTTP_400_BAD_REQUEST)

        # Successful change
        res_success = self.client.post('/api/v1/auth/password-change/', {
            'old_password': 'SecurePassword123!',
            'new_password': 'BrandNewPassword99!',
            'confirm_password': 'BrandNewPassword99!'
        })
        self.assertEqual(res_success.status_code, status.HTTP_200_OK)

        # Verify old password no longer works
        self.school_admin.refresh_from_db()
        self.assertTrue(self.school_admin.check_password('BrandNewPassword99!'))
        self.assertFalse(self.school_admin.check_password('SecurePassword123!'))


class PermissionArchitectureTests(TestCase):
    """
    Test suite verifying that:
    1. is_staff=True alone does not grant School Admin permissions.
    2. School Admin can access administrative APIs.
    3. Regular users cannot modify school settings or academics.
    """

    def setUp(self):
        self.school_admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.school_admin = User.objects.create_user(
            username='admin_role_user',
            password='Password123!'
        )
        self.school_admin.groups.add(self.school_admin_group)

        self.staff_only = User.objects.create_user(
            username='staff_only_user',
            password='Password123!',
            is_staff=True,
            is_superuser=False
        )
        self.regular_user = User.objects.create_user(
            username='student_user',
            password='Password123!'
        )

        self.factory = RequestFactory()

    def test_is_staff_alone_does_not_grant_school_admin(self):
        """Verify is_staff=True alone fails IsSchoolAdmin permission."""
        perm = IsSchoolAdmin()
        req_staff = self.factory.get('/test/')
        req_staff.user = self.staff_only
        self.assertFalse(perm.has_permission(req_staff, None))

        req_admin = self.factory.get('/test/')
        req_admin.user = self.school_admin
        self.assertTrue(perm.has_permission(req_admin, None))

    def test_school_admin_can_access_school_settings(self):
        """Verify School Admin can update school settings via APIClient."""
        client = APIClient()
        client.force_authenticate(user=self.school_admin)
        res = client.put('/api/v1/school/profile/', {
            'name': 'Updated via School Admin',
            'address': 'Campus 1',
            'contact_number': '12345',
            'email': 'admin@school.edu'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_regular_and_staff_only_cannot_modify_school_settings(self):
        """Verify ordinary users and staff-only users cannot update school profile."""
        client = APIClient()
        client.force_authenticate(user=self.regular_user)
        res1 = client.put('/api/v1/school/profile/', {'name': 'Hacked'})
        self.assertEqual(res1.status_code, status.HTTP_403_FORBIDDEN)

        client.force_authenticate(user=self.staff_only)
        res2 = client.put('/api/v1/school/profile/', {'name': 'Hacked 2'})
        self.assertEqual(res2.status_code, status.HTTP_403_FORBIDDEN)
