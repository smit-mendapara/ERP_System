"""
Single Django management command `python manage.py seed_demo_data`
Builds a complete, realistic, India-specific dataset across every completed module.
Fixes duplicate student/parent names via hardcoded regional pools, family-first architecture,
and strict global uniqueness enforcement.
"""
import random
import time
from django.core.management.base import BaseCommand, CommandError
from django.apps import apps
from django.db import connection

from .seed_modules.generator_utils import UniqueGenerator
from .seed_modules.wipe import wipe_demo_data
from .seed_modules.academics_builder import seed_settings_and_academics
from .seed_modules.staff_builder import seed_staff_and_timetables
from .seed_modules.student_family_builder import seed_students_and_families
from .seed_modules.fees_builder import seed_fees
from .seed_modules.attendance_builder import seed_attendance
from .seed_modules.library_builder import seed_library
from .seed_modules.certificates_alumni_builder import seed_certificates_and_alumni
from .seed_modules.notices_events_builder import seed_notices_and_events
from .seed_modules.exams_builder import seed_exams_and_results
from .seed_modules.credentials_printer import ensure_core_admin_logins, print_credentials_summary
from .seed_modules.validators import run_seed_validations


class Command(BaseCommand):
    help = "Seeds a complete, realistic, India-specific demo dataset across all ERP modules."

    def add_arguments(self, parser):
        parser.add_argument(
            '--students',
            type=int,
            default=300,
            help="Total student population to seed (default: 300)"
        )
        parser.add_argument(
            '--staff',
            type=int,
            default=50,
            help="Total staff members to seed (default: 50)"
        )
        parser.add_argument(
            '--seed',
            type=int,
            default=42,
            help="Deterministic PRNG seed value (default: 42)"
        )
        parser.add_argument(
            '--no-input',
            '--noinput',
            action='store_true',
            help="Do not prompt for confirmation when resetting"
        )
        parser.add_argument(
            '--reset',
            action='store_true',
            help="Wipe all demo authored rows before seeding"
        )
        parser.add_argument(
            '--strict-unique-names',
            action='store_true',
            default=True,
            help="Enforce global uniqueness for student (first_name, last_name) pairs (default: True)"
        )

    def handle(self, *args, **options):
        students_target = options['students']
        staff_target = options['staff']
        seed_value = options['seed']
        is_reset = options['reset']
        no_input = options.get('no_input', False)

        start_time = time.time()

        self.stdout.write(self.style.MIGRATE_HEADING("=" * 80))
        self.stdout.write(self.style.MIGRATE_HEADING("DEMO SEED DATA GENERATOR — DEMO PUBLIC SCHOOL ERP"))
        self.stdout.write(self.style.MIGRATE_HEADING(f"Target: {students_target} students, {staff_target} staff | Seed: {seed_value}"))
        self.stdout.write(self.style.MIGRATE_HEADING("=" * 80))

        # Check existing data if not resetting
        Student = apps.get_model('students', 'Student')
        existing_students = Student.objects.count()

        if is_reset:
            self.stdout.write(self.style.WARNING("Reset requested. Ready to wipe demo records."))
            if not no_input:
                confirm = input("Type 'yes' to confirm wipe: ")
                if confirm.strip().lower() != 'yes':
                    self.stdout.write(self.style.ERROR("Reset cancelled by user."))
                    return
            wipe_demo_data(self.stdout)
        elif existing_students > 0:
            self.stdout.write(self.style.SUCCESS(
                f"Database already contains {existing_students} students. Idempotent check: dataset already present, verifying validations and credentials..."
            ))
            ensure_core_admin_logins(self.stdout)
            run_seed_validations(students_target, staff_target, self.stdout)
            print_credentials_summary(self.stdout)
            self.stdout.write(self.style.SUCCESS("Idempotency check verified: 100% data intact, no duplicates created."))
            return

        # Initialize deterministic RNG and Generator
        rng = random.Random(seed_value)
        unique_gen = UniqueGenerator(rng)

        # 1. Admin Logins
        ensure_core_admin_logins(self.stdout)

        # 2. Settings, Academic Years, Classes, Subjects, Periods, Holidays
        academics_ctx = seed_settings_and_academics(rng, self.stdout)

        # 3. Staff, Roles, Teachers, Timetables
        staff_ctx = seed_staff_and_timetables(academics_ctx, unique_gen, self.stdout, staff_total=staff_target)

        # 4. Families, Guardians, Students, Enrolments, Logins
        student_ctx = seed_students_and_families(academics_ctx, staff_ctx, unique_gen, self.stdout, students_total=students_target)

        # 5. Fees: Structures, Invoices, Concessions, Waivers, Payments, Receipts
        fee_ctx = seed_fees(academics_ctx, staff_ctx, student_ctx, self.stdout)

        # 6. Attendance: Student & Staff
        seed_attendance(academics_ctx, staff_ctx, student_ctx, self.stdout)

        # 7. Library: Authors, Publishers, Categories, Books, Copies, Loans, Fines
        seed_library(academics_ctx, staff_ctx, student_ctx, unique_gen, self.stdout)

        # 8. Certificates & Alumni
        seed_certificates_and_alumni(academics_ctx, staff_ctx, student_ctx, unique_gen, self.stdout)

        # 9. Notices & Events
        seed_notices_and_events(academics_ctx, self.stdout)

        # 10. Exams, Schedules, Marks, Publications, Report Cards
        seed_exams_and_results(academics_ctx, staff_ctx, student_ctx, unique_gen, self.stdout)

        # 11. Post-seed assertions
        run_seed_validations(students_target, staff_target, self.stdout)

        # 12. Print Credentials Table
        print_credentials_summary(self.stdout)

        # 13. Print Summary of achieves and row counts
        elapsed = round(time.time() - start_time, 2)
        self.print_final_summary(student_ctx, elapsed)

    def print_final_summary(self, student_ctx, elapsed):
        reg_counts = student_ctx['region_counts']
        total_fams = sum(reg_counts.values()) or 1
        guj_pct = round((reg_counts.get('gujarat', 0) / total_fams) * 100, 1)
        north_pct = round((reg_counts.get('north_india', 0) / total_fams) * 100, 1)
        other_pct = round((reg_counts.get('other_india', 0) / total_fams) * 100, 1)

        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS(f"DEMO DATA SEEDED SUCCESSFULLY IN {elapsed}s"))
        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(f"Regional Distribution Achieved:")
        self.stdout.write(f"  - Gujarat:      {guj_pct}% (target: 60%)")
        self.stdout.write(f"  - North India:  {north_pct}% (target: 25%)")
        self.stdout.write(f"  - Other India:  {other_pct}% (target: 15%)")
        self.stdout.write("-" * 80)
        self.stdout.write("Total Rows Inserted By Module:")
        tables = [
            ('accounts', 'User'),
            ('students', 'Student'),
            ('students', 'StudentEnrolment'),
            ('parents', 'Family'),
            ('parents', 'Guardian'),
            ('staff', 'Staff'),
            ('staff', 'ClassTeacherAssignment'),
            ('staff', 'SubjectTeacherAssignment'),
            ('timetables', 'TimetableEntry'),
            ('fees', 'FeeStructure'),
            ('fees', 'Invoice'),
            ('fees', 'Payment'),
            ('fees', 'Receipt'),
            ('fees', 'Concession'),
            ('fees', 'Waiver'),
            ('attendance', 'StudentAttendance'),
            ('attendance', 'StaffAttendance'),
            ('library', 'Book'),
            ('library', 'BookCopy'),
            ('library', 'BookLoan'),
            ('library', 'LibraryFine'),
            ('certificates', 'Certificate'),
            ('certificates', 'CertificateRequest'),
            ('alumni', 'AlumniProfile'),
            ('notices', 'Notice'),
            ('events', 'Event'),
            ('exams', 'ExamSubjectSchedule'),
            ('exams', 'StudentMark'),
            ('exams', 'ExamSectionPublication'),
            ('exams', 'ReportCard'),
        ]
        for app_l, mod_l in tables:
            m = apps.get_model(app_l, mod_l)
            self.stdout.write(f"  - {app_l}.{mod_l:<28}: {m.objects.count()}")
        self.stdout.write("=" * 80 + "\n")
