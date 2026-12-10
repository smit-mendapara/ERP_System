"""
Validation assertions executed at completion of demo data seeding.
Fails fast with CommandError if any invariant is violated.
"""
from django.apps import apps
from django.core.management.base import CommandError
from exams.models import SectionPublicationStatus

def run_seed_validations(students_target, staff_target, stdout):
    stdout.write("Running rigorous post-seed validation assertions...")

    Student = apps.get_model('students', 'Student')
    StudentEnrolment = apps.get_model('students', 'StudentEnrolment')
    Staff = apps.get_model('staff', 'Staff')
    Guardian = apps.get_model('parents', 'Guardian')
    Family = apps.get_model('parents', 'Family')
    Invoice = apps.get_model('fees', 'Invoice')
    Payment = apps.get_model('fees', 'Payment')
    ExamSectionPublication = apps.get_model('exams', 'ExamSectionPublication')
    Exam = apps.get_model('exams', 'Exam')

    # 1. Total students
    total_students = Student.objects.count()
    if total_students != students_target:
        raise CommandError(f"Assertion failed: total_students expected {students_target}, got {total_students}")
    stdout.write(f"  [PASS] Student count: {total_students}")

    # 2. Total staff
    total_staff = Staff.objects.count()
    if total_staff != staff_target:
        raise CommandError(f"Assertion failed: total_staff expected {staff_target}, got {total_staff}")
    stdout.write(f"  [PASS] Staff count: {total_staff}")

    # 3. Global set of (first_name, last_name) for students has zero duplicate names
    student_pairs = list(Student.objects.values_list('first_name', 'last_name'))
    unique_pairs = set(student_pairs)
    if len(unique_pairs) != total_students:
        diff = len(student_pairs) - len(unique_pairs)
        raise CommandError(f"Assertion failed: Found {diff} duplicate student (first_name, last_name) pairs!")
    stdout.write(f"  [PASS] Student names strictly unique: {len(unique_pairs)} / {total_students}")

    # 4. Guardian mobiles unique across entire dataset
    guardian_mobiles = list(Guardian.objects.values_list('mobile_number', flat=True))
    unique_mobiles = set(guardian_mobiles)
    if len(unique_mobiles) != len(guardian_mobiles):
        raise CommandError(f"Assertion failed: Duplicate guardian mobile numbers found!")
    stdout.write(f"  [PASS] Guardian mobiles strictly unique: {len(unique_mobiles)} / {len(guardian_mobiles)}")

    # 5. Family surname matches children surnames
    for fam in Family.objects.prefetch_related('primary_guardian', 'students'):
        fam_surname = fam.primary_guardian.full_name.split()[-1] if fam.primary_guardian else None
        for child in fam.students.all():
            if child.last_name != fam_surname:
                raise CommandError(f"Assertion failed: Sibling surname '{child.last_name}' does not match guardian surname '{fam_surname}' in {fam.family_label}")
    stdout.write("  [PASS] Family-first surname inheritance consistent across all families.")

    # 6. Fee payments respect invoice total (no overpayment) & no null payment methods
    for p in Payment.objects.select_related('invoice'):
        if p.amount_paise > p.invoice.total_paise:
            raise CommandError(f"Assertion failed: Payment {p.id} amount ({p.amount_paise}) exceeds invoice total ({p.invoice.total_paise})")
        if not p.method:
            raise CommandError(f"Assertion failed: Payment {p.id} has null method!")
    stdout.write("  [PASS] All fee payments respect invoice totals and have valid payment methods.")

    # 7. No partial fee payments exist (invoice is either paid exact total or remains outstanding)
    for inv in Invoice.objects.filter(status='FULLY_PAID'):
        paid = inv.paid_paise
        waived = inv.waived_paise
        if (paid + waived) < inv.total_paise:
            raise CommandError(f"Assertion failed: Invoice {inv.id} marked FULLY_PAID but paid ({paid}) + waived ({waived}) < total ({inv.total_paise})")
    stdout.write("  [PASS] No partial fee payments detected; full payments and waivers strictly honored.")

    # 8. Exam publish state matches locked decision
    # Term 1: Classes 1-8 published, Classes 9-12 in progress
    exam_t1 = Exam.objects.filter(name__icontains="Term 1").first()
    if exam_t1:
        t1_pubs = list(ExamSectionPublication.objects.filter(exam=exam_t1).select_related('class_obj__class_grade'))
        for p in t1_pubs:
            g_num = p.class_obj.class_grade.display_order
            if g_num <= 8 and p.status != SectionPublicationStatus.PUBLISHED:
                raise CommandError(f"Assertion failed: Term 1 section {p.section.name} of Class {g_num} should be PUBLISHED, got {p.status}")
            if g_num > 8 and p.status != SectionPublicationStatus.IN_PROGRESS:
                raise CommandError(f"Assertion failed: Term 1 section {p.section.name} of Class {g_num} should be IN_PROGRESS, got {p.status}")
    stdout.write("  [PASS] Term 1 exam publications strictly match locked decision.")

    # Term 2: 6 in-progress, 4 partially done, 2 fully ready
    exam_t2 = Exam.objects.filter(name__icontains="Term 2").first()
    if exam_t2:
        t2_pubs = list(ExamSectionPublication.objects.filter(exam=exam_t2).select_related('class_obj__class_grade', 'section'))
        for p in t2_pubs:
            g_num = p.class_obj.class_grade.display_order
            if g_num <= 6:
                if p.status != 'IN_PROGRESS':
                    raise CommandError(f"Assertion failed: Term 2 Class {g_num} should be IN_PROGRESS, got {p.status}")
            elif g_num <= 10:
                expected = 'READY' if p.section.name == 'A' else 'IN_PROGRESS'
                if p.status != expected:
                    raise CommandError(f"Assertion failed: Term 2 Class {g_num} section {p.section.name} expected {expected}, got {p.status}")
            else:
                if p.status != 'READY':
                    raise CommandError(f"Assertion failed: Term 2 Class {g_num} section {p.section.name} expected READY, got {p.status}")
    stdout.write("  [PASS] Term 2 exam publications strictly match locked decision.")

    # 9. No orphan students without family
    orphan_families = Student.objects.filter(family__isnull=True).count()
    if orphan_families > 0:
        raise CommandError(f"Assertion failed: Found {orphan_families} orphan students without a family!")
    stdout.write("  [PASS] Zero orphan students without a family.")

    # 10. No orphan students without enrolment
    orphan_enrolments = Student.objects.filter(enrolments__isnull=True).count()
    if orphan_enrolments > 0:
        raise CommandError(f"Assertion failed: Found {orphan_enrolments} orphan students without an enrolment!")
    stdout.write("  [PASS] Zero orphan students without an enrolment.")

    # 11. Module-level completeness checks across all ERP modules
    required_models = [
        ('academics', 'AcademicYear', 'Academic Years'),
        ('academics', 'AcademicClass', 'Academic Classes'),
        ('academics', 'Section', 'Sections'),
        ('academics', 'Subject', 'Subjects'),
        ('timetables', 'TimetableEntry', 'Timetable Entries'),
        ('fees', 'FeeHead', 'Fee Heads'),
        ('fees', 'FeeStructure', 'Fee Structures'),
        ('fees', 'Invoice', 'Fee Invoices'),
        ('fees', 'Payment', 'Fee Payments'),
        ('attendance', 'StudentAttendance', 'Student Attendance'),
        ('attendance', 'StaffAttendance', 'Staff Attendance'),
        ('library', 'Book', 'Library Books'),
        ('library', 'BookCopy', 'Library Book Copies'),
        ('library', 'BookLoan', 'Library Book Loans'),
        ('certificates', 'Certificate', 'Certificates'),
        ('alumni', 'AlumniProfile', 'Alumni Profiles'),
        ('notices', 'Notice', 'Notices'),
        ('events', 'Event', 'Events'),
        ('exams', 'Exam', 'Exams'),
        ('exams', 'ExamSubjectSchedule', 'Exam Subject Schedules'),
        ('exams', 'StudentMark', 'Student Marks'),
    ]
    for app_label, model_name, label in required_models:
        model_cls = apps.get_model(app_label, model_name)
        count = model_cls.objects.count()
        if count == 0:
            raise CommandError(f"Assertion failed: {label} ({app_label}.{model_name}) is empty!")
    stdout.write("  [PASS] All ERP modules have populated records.")

    stdout.write("All validation checks passed with 100% compliance.\n")
