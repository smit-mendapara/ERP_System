import csv
import io
from statistics import median
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from xhtml2pdf import pisa

from academics.models import AcademicClass, AcademicYear, Section
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from admissions.models import AdmissionApplication
from alumni.models import AlumniProfile
from attendance.models import StudentAttendance
from certificates.models import Certificate
from events.models import Event, EventStatus
from exams.models import (
    Exam,
    ExamSectionPublication,
    ExamStatus,
    ReportCard,
    SectionPublicationStatus,
    StudentMark,
)
from exams.services import compute_section_results
from fees.models import Invoice, InvoiceStatus, Payment
from library.models import BookLoan, LoanStatus
from parents.models import Guardian
from staff.models import ClassTeacherAssignment, Staff, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment

from .permissions import resolve_dashboard_role

MAX_EXPORT_ROWS = 10000


def rows_to_csv(rows: list[dict], fieldnames: list[str] | None = None) -> str:
    if not rows:
        if not fieldnames:
            return ''
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        return buf.getvalue()
    cols = fieldnames or list(rows[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows[:MAX_EXPORT_ROWS])
    return buf.getvalue()


def compile_html_to_pdf(html_content: str) -> bytes:
    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(io.StringIO(html_content), dest=pdf_buffer)
    if pisa_status.err:
        raise ValidationError('PDF generation failed.')
    return pdf_buffer.getvalue()


def log_report_export(*, user, report_key: str, filters: dict, row_count: int, fmt: str):
    log_activity(
        actor=user,
        action=ActionChoices.REPORT_EXPORTED,
        module=ModuleChoices.REPORTS,
        entity_type='Report',
        entity_id=report_key,
        description=f"Exported {report_key} ({fmt.upper()}, {row_count} rows).",
        metadata={'report_key': report_key, 'filters': filters, 'row_count': row_count, 'format': fmt},
    )


def _teacher_section_ids(user, academic_year=None) -> set:
    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return set()
    ct_qs = ClassTeacherAssignment.objects.filter(teacher=staff)
    st_qs = SubjectTeacherAssignment.objects.filter(teacher=staff)
    if academic_year:
        ct_qs = ct_qs.filter(academic_year=academic_year)
        st_qs = st_qs.filter(academic_year=academic_year)
    return set(ct_qs.values_list('section_id', flat=True)) | set(st_qs.values_list('section_id', flat=True))


def _student_fee_summary(student: Student, ay: AcademicYear | None = None) -> dict:
    invs = Invoice.objects.filter(student=student).exclude(status=InvoiceStatus.CANCELLED).prefetch_related('payments', 'waivers')
    if ay:
        invs = invs.filter(academic_year=ay)
    total_paise = 0
    paid_paise = 0
    waived_paise = 0
    for inv in invs:
        total_paise += inv.total_paise
        paid_paise += sum(p.amount_paise for p in inv.payments.all())
        waived_paise += sum(w.amount_paise for w in inv.waivers.all())
    outstanding_paise = max(0, total_paise - paid_paise - waived_paise)
    return {
        'invoice_count': invs.count(),
        'total_paise': int(total_paise),
        'paid_paise': int(paid_paise),
        'waived_paise': int(waived_paise),
        'outstanding_paise': int(outstanding_paise),
    }


def get_reports_index_for_user(user) -> dict:
    role = resolve_dashboard_role(user)
    cross_module = []

    if role in {'admin', 'principal', 'accountant', 'teacher', 'parent_portal', 'student_portal'}:
        cross_module.append({
            'key': 'student_360',
            'title': 'Student 360° Report',
            'description': 'Unified profile, enrolment, attendance, fees, exam results, library, and certificates.',
            'path': '/reports/student-360',
            'exports': ['csv', 'pdf'],
        })
    if role in {'admin', 'principal', 'accountant', 'teacher'}:
        cross_module.append({
            'key': 'class_360',
            'title': 'Class 360° Report',
            'description': 'Class/section aggregate across attendance, fee collection, exam results, and library.',
            'path': '/reports/class-360',
            'exports': ['csv', 'pdf'],
        })
    if role in {'admin', 'principal'}:
        cross_module.append({
            'key': 'attendance_fees_correlation',
            'title': 'Attendance & Fees Correlation',
            'description': 'Students below attendance threshold with outstanding fee balances.',
            'path': '/reports/attendance-fees-correlation',
            'exports': ['csv'],
        })
    if role == 'admin':
        cross_module.append({
            'key': 'performance_fees_correlation',
            'title': 'Performance & Fees Correlation',
            'description': 'Sensitive: students with failing performance and outstanding fee balances.',
            'path': '/reports/performance-fees-correlation',
            'exports': ['csv'],
            'sensitive': True,
        })
    if role in {'admin', 'principal', 'teacher'}:
        cross_module.append({
            'key': 'teacher_activity_summary',
            'title': 'Teacher Activity Summary',
            'description': 'Marks entered, sections marked Done, sections published, and classes taught.',
            'path': '/reports/teacher-activity-summary',
            'exports': ['csv'],
        })
    if role in {'admin', 'principal', 'accountant'}:
        cross_module.append({
            'key': 'annual_review',
            'title': 'Annual Institutional Review',
            'description': 'Year-level executive summary across admissions, attendance, fees, exams, library, certificates, and alumni.',
            'path': '/reports/annual-review',
            'exports': ['csv', 'pdf'],
        })
    if role in {'admin', 'principal', 'accountant', 'parent_portal'}:
        cross_module.append({
            'key': 'parent_summary',
            'title': 'Parent Family Summary',
            'description': 'Consolidated per-child attendance, fee summary, and latest published exam result.',
            'path': '/reports/parent-summary',
            'exports': ['csv', 'pdf'],
        })

    existing_modules = []
    if role in {'admin', 'principal'}:
        existing_modules = [
            {'key': 'attendance', 'category': 'Attendance', 'title': 'Attendance Reports', 'description': 'Daily, monthly, and defaulter attendance reports.', 'path': '/attendance'},
            {'key': 'fees', 'category': 'Fee', 'title': 'Fee Management Reports', 'description': 'Collection, outstanding, defaulters, concessions, waivers, and receipts.', 'path': '/fees'},
            {'key': 'exams', 'category': 'Exam', 'title': 'Examination Reports', 'description': 'Class result sheets, subject performance, grade distribution, top rankers.', 'path': '/exams'},
            {'key': 'library', 'category': 'Library', 'title': 'Library Reports', 'description': 'Circulation, overdue loans, fines, and stock verification reports.', 'path': '/library'},
            {'key': 'certificates', 'category': 'Certificates', 'title': 'Certificate Register', 'description': 'Issued and cancelled institutional certificates.', 'path': '/certificates'},
            {'key': 'alumni', 'category': 'Alumni', 'title': 'Alumni Register', 'description': 'Graduated student batches and alumni directory.', 'path': '/alumni'},
        ]
    elif role == 'accountant':
        existing_modules = [
            {'key': 'fees', 'category': 'Fee', 'title': 'Fee Management Reports', 'description': 'Collection, outstanding, defaulters, and receipts.', 'path': '/fees'},
        ]
    elif role == 'teacher':
        existing_modules = [
            {'key': 'attendance', 'category': 'Attendance', 'title': 'Class Attendance', 'description': 'View class attendance logs.', 'path': '/attendance'},
            {'key': 'exams', 'category': 'Exam', 'title': 'My Exam Results', 'description': 'View published results for your assigned classes.', 'path': '/teacher/exams'},
        ]

    return {
        'role': role,
        'cross_module': cross_module,
        'existing_modules': existing_modules,
    }


# ==============================================================================
# 1. Student 360°
# ==============================================================================

def build_student_360(*, user, student_id: str, academic_year_id: str | None = None) -> dict:
    role = resolve_dashboard_role(user)
    if role in {'librarian', 'alumni_portal', 'unknown'}:
        raise PermissionDenied('You do not have access to Student 360° report.')

    student = get_object_or_404(Student, id=student_id)
    ay = get_object_or_404(AcademicYear, id=academic_year_id) if academic_year_id else None

    if role == 'student_portal':
        own = getattr(user, 'student_profile', None)
        if not own or own.id != student.id:
            raise PermissionDenied('Students may only view their own Student 360° report.')
    elif role == 'parent_portal':
        guardian = getattr(user, 'guardian_profile', None)
        if not guardian or not guardian.family_id or student.family_id != guardian.family_id:
            raise PermissionDenied('Parents may only view their own children.')
    elif role == 'teacher':
        sec_ids = _teacher_section_ids(user, ay)
        enrolled = StudentEnrolment.objects.filter(student=student, section_id__in=sec_ids).exists()
        if not enrolled:
            raise PermissionDenied('Teachers may only view students in their assigned classes.')

    profile = {
        'id': str(student.id),
        'admission_number': student.admission_number,
        'full_name': student.full_name,
        'status': student.status,
    }
    fee_ledger = _student_fee_summary(student, ay)

    # Accountant sees fee fields + minimal profile only (redacted academic/attendance/library/certs)
    if role == 'accountant':
        return {
            'redacted_for_role': 'accountant',
            'profile': profile,
            'fee_ledger': fee_ledger,
            'rows': [{
                'admission_number': student.admission_number,
                'student_name': student.full_name,
                'total_paise': fee_ledger['total_paise'],
                'paid_paise': fee_ledger['paid_paise'],
                'outstanding_paise': fee_ledger['outstanding_paise'],
            }],
        }

    enrolments = list(
        StudentEnrolment.objects.filter(student=student).select_related('academic_year', 'academic_class__class_grade', 'section').order_by('-academic_year__start_date')
    )
    enrolment_history = [
        {
            'academic_year': e.academic_year.name,
            'class_name': e.academic_class.class_grade.name,
            'section_name': e.section.name,
            'roll_number': e.roll_number,
            'status': e.status,
        }
        for e in enrolments
    ]

    att_qs = StudentAttendance.objects.filter(student=student)
    if ay:
        att_qs = att_qs.filter(academic_year=ay)
    att_total = att_qs.count()
    att_present = att_qs.filter(status=StudentAttendance.StatusChoices.PRESENT).count()
    attendance_summary = {
        'total_days': att_total,
        'present_days': att_present,
        'absent_days': att_total - att_present,
        'attendance_pct': round((att_present / att_total) * 100, 2) if att_total else None,
    }

    cards_qs = ReportCard.objects.filter(
        student=student,
        section_publication__status=SectionPublicationStatus.PUBLISHED,
    ).exclude(exam__status=ExamStatus.CANCELLED).select_related('exam__academic_year')
    if ay:
        cards_qs = cards_qs.filter(exam__academic_year=ay)
    exam_results = [
        {'exam_name': c.exam.name, 'academic_year': c.exam.academic_year.name, 'generated_at': c.generated_at.isoformat()}
        for c in cards_qs
    ]

    loans_qs = BookLoan.objects.filter(student=student).select_related('book_copy__book')
    library_activity = {
        'total_loans': loans_qs.count(),
        'active_loans': loans_qs.filter(status__in=[LoanStatus.ACTIVE, LoanStatus.OVERDUE]).count(),
    }

    certs_qs = Certificate.objects.filter(student=student, status=Certificate.StatusChoices.ISSUED).select_related('certificate_type')
    if ay:
        certs_qs = certs_qs.filter(academic_year=ay)
    certificates_issued = [
        {'number': c.number, 'type': c.certificate_type.name, 'issued_at': c.issued_at.date().isoformat()}
        for c in certs_qs
    ]

    guardians = []
    if student.family_id:
        guardians = [
            {'full_name': g.full_name, 'mobile_number': g.mobile_number}
            for g in Guardian.objects.filter(family_id=student.family_id)
        ]

    rows = [{
        'admission_number': student.admission_number,
        'student_name': student.full_name,
        'attendance_pct': attendance_summary['attendance_pct'],
        'fee_total_paise': fee_ledger['total_paise'],
        'fee_paid_paise': fee_ledger['paid_paise'],
        'fee_outstanding_paise': fee_ledger['outstanding_paise'],
        'published_exams_count': len(exam_results),
        'library_active_loans': library_activity['active_loans'],
        'certificates_count': len(certificates_issued),
    }]

    return {
        'profile': profile,
        'enrolment_history': enrolment_history,
        'attendance_summary': attendance_summary,
        'fee_ledger': fee_ledger,
        'exam_results': exam_results,
        'library_activity': library_activity,
        'certificates_issued': certificates_issued,
        'guardians': guardians,
        'rows': rows,
    }


# ==============================================================================
# 2. Class 360°
# ==============================================================================

def build_class_360(*, user, class_id: str, section_id: str | None = None, academic_year_id: str | None = None) -> dict:
    role = resolve_dashboard_role(user)
    if role not in {'admin', 'principal', 'accountant', 'teacher'}:
        raise PermissionDenied('You do not have access to Class 360° report.')

    ac = get_object_or_404(AcademicClass, id=class_id)
    ay = get_object_or_404(AcademicYear, id=academic_year_id) if academic_year_id else ac.academic_year

    if role == 'teacher':
        sec_ids = _teacher_section_ids(user, ay)
        if section_id:
            if str(section_id) not in {str(s) for s in sec_ids}:
                raise PermissionDenied('You are not assigned to this section.')
        elif not Section.objects.filter(academic_class=ac, id__in=sec_ids).exists():
            raise PermissionDenied('You are not assigned to this class.')

    enr_qs = StudentEnrolment.objects.filter(academic_class=ac, academic_year=ay, status=StudentEnrolment.EnrolmentStatus.ACTIVE)
    if section_id:
        enr_qs = enr_qs.filter(section_id=section_id)
    student_ids = list(enr_qs.values_list('student_id', flat=True))
    student_count = len(student_ids)

    invs = Invoice.objects.filter(student_id__in=student_ids, academic_year=ay).exclude(status=InvoiceStatus.CANCELLED).prefetch_related('payments', 'waivers')
    fee_total = 0
    fee_paid = 0
    for inv in invs:
        fee_total += inv.total_paise
        fee_paid += sum(p.amount_paise for p in inv.payments.all())
    fee_summary = {
        'total_paise': int(fee_total),
        'collected_paise': int(fee_paid),
        'outstanding_paise': int(max(0, fee_total - fee_paid)),
    }

    if role == 'accountant':
        return {
            'redacted_for_role': 'accountant',
            'class_name': ac.class_grade.name,
            'academic_year': ay.name,
            'student_count': student_count,
            'fee_collection_summary': fee_summary,
            'rows': [{
                'class_name': ac.class_grade.name,
                'student_count': student_count,
                **fee_summary,
            }],
        }

    # Aggregate queries (never load all exam records into memory)
    att_qs = StudentAttendance.objects.filter(academic_class=ac, academic_year=ay)
    if section_id:
        att_qs = att_qs.filter(section_id=section_id)
    att_agg = att_qs.aggregate(
        total=Count('id'),
        present=Count('id', filter=Q(status=StudentAttendance.StatusChoices.PRESENT)),
    )
    att_total = att_agg['total'] or 0
    att_present = att_agg['present'] or 0
    attendance_summary = {
        'records': att_total,
        'present': att_present,
        'attendance_pct': round((att_present / att_total) * 100, 2) if att_total else None,
    }

    exam_agg = StudentMark.objects.filter(class_obj=ac).aggregate(
        total_marks_rows=Count('id'),
        absent_rows=Count('id', filter=Q(is_absent=True)),
    )
    pub_count = ExamSectionPublication.objects.filter(class_obj=ac, status=SectionPublicationStatus.PUBLISHED).count()
    exam_summary = {
        'marks_entries_count': exam_agg['total_marks_rows'] or 0,
        'absent_entries_count': exam_agg['absent_rows'] or 0,
        'published_sections_count': pub_count,
    }

    lib_agg = BookLoan.objects.filter(student_id__in=student_ids).aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(status__in=[LoanStatus.ACTIVE, LoanStatus.OVERDUE])),
    )
    upcoming_events = [
        {'title': e.title, 'start_at': e.start_at.isoformat()}
        for e in Event.objects.filter(status=EventStatus.PUBLISHED, end_at__gte=timezone.now()).order_by('start_at')[:5]
    ]

    rows = [{
        'class_name': ac.class_grade.name,
        'academic_year': ay.name,
        'student_count': student_count,
        'attendance_pct': attendance_summary['attendance_pct'],
        'fee_collected_paise': fee_summary['collected_paise'],
        'fee_outstanding_paise': fee_summary['outstanding_paise'],
        'exam_marks_entries': exam_summary['marks_entries_count'],
        'library_active_loans': lib_agg['active'] or 0,
    }]

    return {
        'class_name': ac.class_grade.name,
        'academic_year': ay.name,
        'student_count': student_count,
        'attendance_summary': attendance_summary,
        'fee_collection_summary': fee_summary,
        'exam_results_summary': exam_summary,
        'library_activity_summary': {'total_loans': lib_agg['total'] or 0, 'active_loans': lib_agg['active'] or 0},
        'upcoming_events': upcoming_events,
        'rows': rows,
    }


# ==============================================================================
# 3. Attendance & Fees Correlation
# ==============================================================================

def build_attendance_fees_correlation(*, user, academic_year_id: str | None = None, class_id: str | None = None, attendance_threshold_pct: float = 75.0, min_outstanding_paise: int = 1) -> dict:
    role = resolve_dashboard_role(user)
    if role not in {'admin', 'principal'}:
        raise PermissionDenied('Restricted to School Admin and Principal.')

    enr_qs = StudentEnrolment.objects.filter(status=StudentEnrolment.EnrolmentStatus.ACTIVE).select_related('student', 'academic_year', 'academic_class__class_grade')
    if academic_year_id:
        enr_qs = enr_qs.filter(academic_year_id=academic_year_id)
    if class_id:
        enr_qs = enr_qs.filter(academic_class_id=class_id)

    rows = []
    for enr in enr_qs:
        att_agg = StudentAttendance.objects.filter(student=enr.student, academic_year=enr.academic_year).aggregate(
            total=Count('id'),
            present=Count('id', filter=Q(status=StudentAttendance.StatusChoices.PRESENT)),
        )
        total = att_agg['total'] or 0
        if total == 0:
            continue
        pct = round((att_agg['present'] / total) * 100, 2)
        if pct >= attendance_threshold_pct:
            continue
        fee = _student_fee_summary(enr.student, enr.academic_year)
        if fee['outstanding_paise'] >= min_outstanding_paise:
            rows.append({
                'admission_number': enr.student.admission_number,
                'student_name': enr.student.full_name,
                'class_name': enr.academic_class.class_grade.name,
                'attendance_pct': pct,
                'outstanding_paise': fee['outstanding_paise'],
            })

    return {'rows': rows}


# ==============================================================================
# 4. Performance & Fees Correlation (SENSITIVE — Admin Only)
# ==============================================================================

def build_performance_fees_correlation(*, user, exam_id: str | None = None, class_id: str | None = None, min_outstanding_paise: int = 1, for_csv: bool = False) -> dict:
    role = resolve_dashboard_role(user)
    if role != 'admin':
        raise PermissionDenied('This sensitive report is restricted to School Admin only.')

    exam = get_object_or_404(Exam, id=exam_id) if exam_id else Exam.objects.exclude(status=ExamStatus.CANCELLED).order_by('-start_date').first()
    if not exam:
        return {'sensitive': True, 'summary': {'count': 0, 'median_outstanding_paise': 0}, 'rows': []}

    sec_qs = Section.objects.filter(academic_class__academic_year=exam.academic_year)
    if class_id:
        sec_qs = sec_qs.filter(academic_class_id=class_id)

    rows = []
    outstanding_vals = []
    for sec in sec_qs:
        for res in compute_section_results(exam=exam, section=sec):
            if res['passed']:
                continue
            fee = _student_fee_summary(res['student'], exam.academic_year)
            if fee['outstanding_paise'] >= min_outstanding_paise:
                outstanding_vals.append(fee['outstanding_paise'])
                if for_csv:
                    # Locked decision: no names in the CSV list
                    rows.append({'admission_number': res['student'].admission_number})
                else:
                    rows.append({
                        'admission_number': res['student'].admission_number,
                        'name': res['student'].full_name,
                    })

    med_out = int(median(outstanding_vals)) if outstanding_vals else 0
    return {
        'sensitive': True,
        'exam_name': exam.name,
        'summary': {
            'count': len(rows),
            'median_outstanding_paise': med_out,
        },
        'rows': rows,
    }


# ==============================================================================
# 5. Teacher Activity Summary
# ==============================================================================

def build_teacher_activity_summary(*, user, academic_year_id: str | None = None, from_date=None, to_date=None) -> dict:
    role = resolve_dashboard_role(user)
    if role not in {'admin', 'principal', 'teacher'}:
        raise PermissionDenied('Restricted to Admin, Principal, and Teachers.')

    ay = get_object_or_404(AcademicYear, id=academic_year_id) if academic_year_id else (
        AcademicYear.objects.filter(is_active=True).first() or AcademicYear.objects.order_by('-start_date').first()
    )

    staff_qs = Staff.objects.filter(category__is_teaching=True).select_related('user')
    if role == 'teacher':
        own = getattr(user, 'staff_profile', None)
        if not own:
            return {'rows': []}
        staff_qs = staff_qs.filter(id=own.id)

    rows = []
    for st in staff_qs:
        marks_qs = StudentMark.objects.filter(entered_by=st.user) if st.user_id else StudentMark.objects.none()
        if ay:
            marks_qs = marks_qs.filter(exam__academic_year=ay)
        if from_date:
            marks_qs = marks_qs.filter(entered_at__date__gte=from_date)
        if to_date:
            marks_qs = marks_qs.filter(entered_at__date__lte=to_date)

        done_qs = ExamSectionPublication.objects.filter(marked_done_by=st.user) if st.user_id else ExamSectionPublication.objects.none()
        pub_qs = ExamSectionPublication.objects.filter(published_by=st.user) if st.user_id else ExamSectionPublication.objects.none()
        if ay:
            done_qs = done_qs.filter(exam__academic_year=ay)
            pub_qs = pub_qs.filter(exam__academic_year=ay)

        ct_classes = set(ClassTeacherAssignment.objects.filter(teacher=st, academic_year=ay).values_list('section__academic_class_id', flat=True)) if ay else set()
        st_classes = set(SubjectTeacherAssignment.objects.filter(teacher=st, academic_year=ay).values_list('academic_class_id', flat=True)) if ay else set()

        rows.append({
            'employee_id': st.employee_id,
            'teacher_name': st.full_name,
            'marks_entered_count': marks_qs.count(),
            'sections_marked_done': done_qs.count(),
            'sections_published': pub_qs.count(),
            'classes_taught': len(ct_classes | st_classes),
        })

    return {'academic_year': ay.name if ay else None, 'rows': rows}


# ==============================================================================
# 6. Annual Review
# ==============================================================================

def build_annual_review(*, user, academic_year_id: str | None = None) -> dict:
    role = resolve_dashboard_role(user)
    if role not in {'admin', 'principal', 'accountant'}:
        raise PermissionDenied('Restricted to Admin, Principal, and Accountant.')

    ay = get_object_or_404(AcademicYear, id=academic_year_id) if academic_year_id else (
        AcademicYear.objects.filter(is_active=True).first() or AcademicYear.objects.order_by('-start_date').first()
    )
    if not ay:
        return {'academic_year': None, 'rows': []}

    invs = Invoice.objects.filter(academic_year=ay).exclude(status=InvoiceStatus.CANCELLED).prefetch_related('payments', 'waivers')
    billed = sum(i.total_paise for i in invs)
    collected = sum(sum(p.amount_paise for p in i.payments.all()) for i in invs)
    fee_summary = {'billed_paise': int(billed), 'collected_paise': int(collected), 'outstanding_paise': int(max(0, billed - collected))}

    if role == 'accountant':
        return {
            'redacted_for_role': 'accountant',
            'academic_year': ay.name,
            'fee_collection_summary': fee_summary,
            'rows': [{'metric': 'Fee Billed (₹)', 'value': f"₹{fee_summary['billed_paise'] / 100:,.2f}"}, {'metric': 'Fee Collected (₹)', 'value': f"₹{fee_summary['collected_paise'] / 100:,.2f}"}],
        }

    admissions_count = AdmissionApplication.objects.filter(academic_year=ay).count()
    att_agg = StudentAttendance.objects.filter(academic_year=ay).aggregate(
        total=Count('id'),
        present=Count('id', filter=Q(status=StudentAttendance.StatusChoices.PRESENT)),
    )
    att_avg = round((att_agg['present'] / att_agg['total']) * 100, 2) if att_agg['total'] else None

    exams_count = Exam.objects.filter(academic_year=ay).exclude(status=ExamStatus.CANCELLED).count()
    cards_count = ReportCard.objects.filter(exam__academic_year=ay, section_publication__status=SectionPublicationStatus.PUBLISHED).count()
    loans_count = BookLoan.objects.filter(issue_date__date__gte=ay.start_date, issue_date__date__lte=ay.end_date).count()
    certs_count = Certificate.objects.filter(academic_year=ay, status=Certificate.StatusChoices.ISSUED).count()
    alumni_count = AlumniProfile.objects.filter(batch__graduating_academic_year=ay).count()

    rows = [
        {'section': 'Admissions', 'metric': 'Applications', 'value': admissions_count},
        {'section': 'Attendance', 'metric': 'Average %', 'value': att_avg if att_avg is not None else 'N/A'},
        {'section': 'Fees', 'metric': 'Collected (₹)', 'value': f"₹{fee_summary['collected_paise'] / 100:,.2f}"},
        {'section': 'Fees', 'metric': 'Outstanding (₹)', 'value': f"₹{fee_summary['outstanding_paise'] / 100:,.2f}"},
        {'section': 'Exams', 'metric': 'Active Exams', 'value': exams_count},
        {'section': 'Exams', 'metric': 'Published Report Cards', 'value': cards_count},
        {'section': 'Library', 'metric': 'Loans Issued', 'value': loans_count},
        {'section': 'Certificates', 'metric': 'Certificates Issued', 'value': certs_count},
        {'section': 'Alumni', 'metric': 'Alumni Promoted', 'value': alumni_count},
    ]

    return {
        'academic_year': ay.name,
        'admissions_summary': {'applications': admissions_count},
        'attendance_average': {'average_pct': att_avg},
        'fee_collection_summary': fee_summary,
        'exam_pass_rate_summary': {'active_exams': exams_count, 'published_report_cards': cards_count},
        'library_usage_summary': {'loans_issued': loans_count},
        'certificates_issued_summary': {'issued': certs_count},
        'alumni_promoted_summary': {'promoted': alumni_count},
        'rows': rows,
    }


# ==============================================================================
# 7. Parent Summary
# ==============================================================================

def build_parent_summary(*, user, parent_id: str | None = None) -> dict:
    role = resolve_dashboard_role(user)
    if role not in {'admin', 'principal', 'accountant', 'parent_portal'}:
        raise PermissionDenied('You do not have access to Parent Summary.')

    if role == 'parent_portal':
        guardian = getattr(user, 'guardian_profile', None)
        if not guardian:
            raise PermissionDenied('Guardian profile required.')
        if parent_id and str(parent_id) != str(guardian.id):
            raise PermissionDenied('Parents may only view their own family summary.')
    else:
        if not parent_id:
            raise ValidationError({'parent_id': 'parent_id is required.'})
        guardian = get_object_or_404(Guardian, id=parent_id)

    children = list(Student.objects.filter(family_id=guardian.family_id).order_by('first_name')) if guardian.family_id else []
    rows = []
    for child in children:
        fee = _student_fee_summary(child)
        if role == 'accountant':
            rows.append({
                'admission_number': child.admission_number,
                'student_name': child.full_name,
                'fee_total_paise': fee['total_paise'],
                'fee_paid_paise': fee['paid_paise'],
                'fee_outstanding_paise': fee['outstanding_paise'],
            })
        else:
            att_agg = StudentAttendance.objects.filter(student=child).aggregate(
                total=Count('id'),
                present=Count('id', filter=Q(status=StudentAttendance.StatusChoices.PRESENT)),
            )
            att_pct = round((att_agg['present'] / att_agg['total']) * 100, 2) if att_agg['total'] else None
            last_card = ReportCard.objects.filter(
                student=child, section_publication__status=SectionPublicationStatus.PUBLISHED
            ).exclude(exam__status=ExamStatus.CANCELLED).select_related('exam').order_by('-generated_at').first()
            rows.append({
                'admission_number': child.admission_number,
                'student_name': child.full_name,
                'attendance_pct': att_pct,
                'fee_outstanding_paise': fee['outstanding_paise'],
                'last_exam': last_card.exam.name if last_card else 'None',
            })

    return {
        'parent_name': guardian.full_name,
        'children_count': len(children),
        'rows': rows,
    }
