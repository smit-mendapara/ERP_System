from django.core.management import call_command
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.apps import apps

User = get_user_model()

class SeedDemoDataCommandTestCase(TestCase):
    def test_seed_demo_data_runs_and_passes_validations(self):
        Student = apps.get_model('students', 'Student')
        Staff = apps.get_model('staff', 'Staff')
        Family = apps.get_model('parents', 'Family')
        Guardian = apps.get_model('parents', 'Guardian')

        # Run seed command with standard targets
        call_command(
            'seed_demo_data',
            students=300,
            staff=50,
            seed=42,
            reset=True,
            no_input=True
        )

        # 1. Total students and staff
        self.assertEqual(Student.objects.count(), 300)
        self.assertEqual(Staff.objects.count(), 50)

        # 2. Strict unique names
        names = list(Student.objects.values_list('first_name', 'last_name'))
        self.assertEqual(len(set(names)), 300)

        # 3. Guardian mobiles unique
        mobiles = list(Guardian.objects.values_list('mobile_number', flat=True))
        self.assertEqual(len(set(mobiles)), len(mobiles))

        # 4. Family inheritance
        for fam in Family.objects.prefetch_related('primary_guardian', 'students'):
            fam_surname = fam.primary_guardian.full_name.split()[-1] if fam.primary_guardian else None
            for child in fam.students.all():
                self.assertEqual(child.last_name, fam_surname)

        # 5. Core logins created
        self.assertTrue(User.objects.filter(username='admin').exists())
        self.assertTrue(User.objects.filter(username='principal').exists())
        self.assertTrue(User.objects.filter(username='accountant').exists())
        self.assertTrue(User.objects.filter(username='librarian').exists())

        # 6. Idempotency test (running again without reset)
        call_command('seed_demo_data', students=300, staff=50)
        self.assertEqual(Student.objects.count(), 300)
        self.assertEqual(Staff.objects.count(), 50)
