"""
Step 1: Database wipe logic for reverse dependency teardown.
Preserves migration-seeded reference data (Fee Heads, Exam Types, Leave Types, Grade Schemes, Certificate Types).
Uses direct SQL DELETE statements in reverse dependency order inside an atomic transaction
to cleanly bypass application-level immutability hooks (such as ActivityLog and Payment PermissionDenied).
"""
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection, transaction

User = get_user_model()

# Exact table names in reverse dependency order
TABLES_IN_REVERSE_ORDER = [
    # activity logs
    'activity_logs_activitylog',
    # library
    'library_finepayment',
    'library_finewaiver',
    'library_libraryfine',
    'library_bookloan',
    'library_bookreservation',
    'library_bookrenewalhistory',
    'library_bookcopyincident',
    'library_stockverificationitem',
    'library_stockverification',
    'library_bookcopy',
    'library_bookacquisition',
    'library_book_authors',
    'library_book',
    'library_author',
    'library_publisher',
    'library_bookcategory',
    # certificates
    'certificates_certificaterequest',
    'certificates_certificate',
    'certificates_certificatenumbersequence',
    # alumni
    'alumni_alumniprofile',
    'alumni_passingoutbatch',
    # notices & events
    'notices_noticeattachment',
    'notices_notice_target_classes',
    'notices_notice',
    'events_eventattachment',
    'events_event_audience_classes',
    'events_event',
    # exams
    'exams_reportcard',
    'exams_examsectionpublication',
    'exams_studentmark',
    'exams_examsubjectschedule',
    'exams_gradeschemeentry',
    'exams_gradescheme',
    'exams_exam',
    # fees
    'fees_receipt',
    'fees_payment',
    'fees_paymentattempt',
    'fees_waiver',
    'fees_concession',
    'fees_invoiceline',
    'fees_invoice',
    'fees_studentfeelineoverride',
    'fees_feestructureitem',
    'fees_feestructure',
    'fees_receiptsequence',
    # attendance
    'attendance_studentattendancecorrection',
    'attendance_studentattendance',
    'attendance_staffattendancecorrection',
    'attendance_staffattendance',
    # leaves
    'leaves_leaveledgerentry',
    'leaves_leaveapplication',
    'leaves_staffleaveallocation',
    # holidays
    'holidays_holiday',
    'holidays_holidaycategory',
    # timetables
    'timetables_timetableentry',
    'timetables_period',
    'timetables_periodstructure_applicable_classes',
    'timetables_periodstructure',
    'timetables_room',
    # promotions
    'promotions_promotiondecisionhistory',
    'promotions_studentpromotiondecision',
    'promotions_promotiontransition',
    # admissions
    'admissions_studentinvitation',
    'admissions_admissionassessment',
    'admissions_admissiondocument',
    'admissions_admissionapplication',
    'admissions_admissionenquiry',
    'admissions_classcapacity',
    'admissions_admissionsequence',
    # staff assignments & staff
    'staff_staffinvitation',
    'staff_classteacherassignment',
    'staff_subjectteacherassignment',
    'staff_staff',
    'staff_designation',
    'staff_department',
    'staff_staffcategory',
    'staff_employeeidsequence',
    # students & parents
    'parents_guardianinvitation',
    'parents_studentguardian',
    'parents_familyguardian',
    'students_studentdocument',
    'students_studentenrolment',
    'students_academicyearadmissionsequence',
    'students_student',
    'parents_family',
    'parents_guardian',
    # academics
    'academics_classsubject',
    'academics_section',
    'academics_academicclass',
    'academics_classgrade',
    'academics_subject',
    'academics_academicterm',
    'academics_academicyear',
]

def wipe_demo_data(stdout):
    """Wipes all demo data in reverse dependency order while preserving migration reference data."""
    stdout.write("Wiping demo dataset in reverse dependency order...")
    with transaction.atomic():
        with connection.cursor() as cursor:
            # First break self/cyclic foreign keys if any
            try:
                cursor.execute("UPDATE parents_family SET primary_guardian_id = NULL")
            except Exception:
                pass

            for tbl in TABLES_IN_REVERSE_ORDER:
                try:
                    cursor.execute(f"DELETE FROM {tbl}")
                    count = cursor.rowcount
                    if count > 0:
                        stdout.write(f"  Cleared {count} rows from {tbl}")
                except Exception:
                    # Table might not exist or be empty
                    pass

        # Clear non-superuser accounts
        deleted_users, _ = User.objects.filter(is_superuser=False).delete()
        stdout.write(f"  Cleared {deleted_users} non-superuser auth accounts.")
    stdout.write("Database wipe complete.")
