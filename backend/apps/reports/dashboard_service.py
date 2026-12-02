from datetime import timedelta
from django.core.cache import cache
from django.db.models import Count, Q, Sum
from django.utils import timezone

from academics.models import AcademicClass, AcademicYear
from activity_logs.models import ActivityLog
from admissions.models import AdmissionApplication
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
    ExamSubjectSchedule,
)
from fees.models import Invoice, InvoiceStatus, Payment, Receipt, Waiver
from library.models import BookLoan, BookReservation, FineStatus, LibraryFine, LoanStatus, ReservationStatus
from notices.models import Notice, NoticeStatus
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment

from .permissions import resolve_dashboard_role

DASHBOARD_CACHE_TTL = 60


def _today():
    return timezone.localdate()


def _month_start(today):
    return today.replace(day=1)


def _current_year():
    return AcademicYear.objects.filter(is_active=True).first() or AcademicYear.objects.order_by('-start_date').first()


def _attendance_today_pct(today, section_ids=None) -> dict:
    qs = StudentAttendance.objects.filter(date=today)
    if section_ids is not None:
        qs = qs.filter(section_id__in=section_ids)
    total = qs.count()
    if total == 0:
        return {'value': None, 'present': 0, 'total': 0, 'trend': 'No attendance marked today'}
    present = qs.filter(status=StudentAttendance.StatusChoices.PRESENT).count()
    pct = round((present / total) * 100, 1)
    return {'value': pct, 'present': present, 'total': total, 'trend': f'{present}/{total} present'}


def _attendance_7day_trend(today) -> list[dict]:
    start = today - timedelta(days=6)
    rows = (
        StudentAttendance.objects.filter(date__gte=start, date__lte=today)
        .values('date')
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status=StudentAttendance.StatusChoices.PRESENT)),
        )
        .order_by('date')
    )
    by_date = {r['date']: r for r in rows}
    trend = []
    for i in range(7):
        d = start + timedelta(days=i)
        r = by_date.get(d)
        pct = round((r['present'] / r['total']) * 100, 1) if (r and r['total']) else 0
        trend.append({'date': d.strftime('%d %b'), 'pct': pct})
    return trend


def _fee_aggregates(today, m_start) -> dict:
    month_col = Payment.objects.filter(paid_at__date__gte=m_start, paid_at__date__lte=today).aggregate(total=Sum('amount_paise'))['total'] or 0
    today_col = Payment.objects.filter(paid_at__date=today).aggregate(total=Sum('amount_paise'))['total'] or 0
    receipts_today = Receipt.objects.filter(created_at__date=today).count()

    active_invs = Invoice.objects.exclude(status__in=[InvoiceStatus.CANCELLED, InvoiceStatus.FULLY_PAID, InvoiceStatus.WAIVED]).prefetch_related('payments', 'waivers')
    outstanding_paise = 0
    overdue_count = 0
    for inv in active_invs:
        paid = sum(p.amount_paise for p in inv.payments.all())
        waived = sum(w.amount_paise for w in inv.waivers.all())
        rem = max(0, inv.total_paise - paid - waived)
        if rem > 0:
            outstanding_paise += rem
            if inv.due_date < today:
                overdue_count += 1
    return {
        'collection_today_paise': int(today_col),
        'collection_month_paise': int(month_col),
        'outstanding_paise': int(outstanding_paise),
        'overdue_count': overdue_count,
        'receipts_today': receipts_today,
    }


def _latest_notices(limit=3) -> list[dict]:
    now = timezone.now()
    qs = Notice.objects.filter(status=NoticeStatus.PUBLISHED, publish_at__lte=now).filter(
        Q(expire_at__isnull=True) | Q(expire_at__gt=now)
    ).order_by('-publish_at')[:limit]
    return [{'id': str(n.id), 'title': n.title, 'publish_at': n.publish_at.isoformat()} for n in qs]


def _upcoming_events(limit=3) -> list[dict]:
    now = timezone.now()
    qs = Event.objects.filter(status=EventStatus.PUBLISHED, end_at__gte=now).order_by('start_at')[:limit]
    return [{'id': str(e.id), 'title': e.title, 'category': e.category, 'start_at': e.start_at.isoformat()} for e in qs]


def _child_widgets(student: Student, today, m_start, ay) -> dict:
    att_qs = StudentAttendance.objects.filter(student=student, date__gte=m_start, date__lte=today)
    att_total = att_qs.count()
    att_present = att_qs.filter(status=StudentAttendance.StatusChoices.PRESENT).count()
    att_pct = round((att_present / att_total) * 100, 1) if att_total else None

    invs = Invoice.objects.filter(student=student).exclude(status__in=[InvoiceStatus.CANCELLED, InvoiceStatus.FULLY_PAID, InvoiceStatus.WAIVED]).prefetch_related('payments', 'waivers')
    due_paise = 0
    overdue_paise = 0
    for inv in invs:
        paid = sum(p.amount_paise for p in inv.payments.all())
        waived = sum(w.amount_paise for w in inv.waivers.all())
        rem = max(0, inv.total_paise - paid - waived)
        if rem > 0:
            due_paise += rem
            if inv.due_date < today:
                overdue_paise += rem

    last_card = ReportCard.objects.filter(
        student=student,
        section_publication__status=SectionPublicationStatus.PUBLISHED,
    ).exclude(exam__status=ExamStatus.CANCELLED).select_related('exam').order_by('-generated_at').first()

    active_loans = BookLoan.objects.filter(
        student=student,
        status__in=[LoanStatus.ACTIVE, LoanStatus.OVERDUE],
    ).count()

    enr = StudentEnrolment.objects.filter(student=student, academic_year=ay, status=StudentEnrolment.EnrolmentStatus.ACTIVE).select_related('academic_class__class_grade', 'section').first() if ay else None
    class_label = f"{enr.academic_class.class_grade.name} - {enr.section.name}" if enr else "Not Enrolled"

    return {
        'student_id': str(student.id),
        'student_name': student.full_name,
        'admission_number': student.admission_number,
        'class_name': class_label,
        'widgets': {
            'attendance.this_month_pct': {'value': att_pct, 'trend': f'{att_present}/{att_total} days' if att_total else 'No records this month', 'link': '/attendance'},
            'fees.due': {'value': due_paise, 'trend': 'Due' if due_paise else 'All clear', 'link': '/portal/fees'},
            'fees.overdue': {'value': overdue_paise, 'trend': 'Overdue' if overdue_paise else 'None overdue', 'link': '/portal/fees'},
            'exams.last_result': {
                'value': last_card.exam.name if last_card else None,
                'trend': 'Published' if last_card else 'No published results',
                'link': '/portal/results',
            },
            'library.active_loans': {'value': active_loans, 'trend': 'Active book loans', 'link': '/my-library'},
        },
    }


def _build_dashboard_payload(user, role: str) -> dict:
    today = _today()
    m_start = _month_start(today)
    ay = _current_year()

    if role == 'admin':
        fees = _fee_aggregates(today, m_start)
        active_students = Student.objects.filter(status=Student.StatusChoices.ACTIVE).count()
        admissions_month = AdmissionApplication.objects.filter(
            created_at__date__gte=m_start, created_at__date__lte=today
        ).count()
        pending_pub = ExamSectionPublication.objects.filter(
            status__in=[SectionPublicationStatus.IN_PROGRESS, SectionPublicationStatus.READY]
        ).exclude(exam__status=ExamStatus.CANCELLED).values('exam_id', 'class_obj_id').distinct().count()
        upcoming_exams = Exam.objects.filter(status=ExamStatus.ACTIVE, end_date__gte=today).count()
        issued_today = BookLoan.objects.filter(issue_date__date=today).count()
        overdue_loans = BookLoan.objects.filter(
            Q(status=LoanStatus.OVERDUE) | Q(status=LoanStatus.ACTIVE, due_date__lt=timezone.now())
        ).count()
        certs_month = Certificate.objects.filter(
            issued_at__date__gte=m_start, issued_at__date__lte=today, status=Certificate.StatusChoices.ISSUED
        ).count()
        latest_logs = [
            {'id': str(l.id), 'action': l.action, 'description': l.description, 'created_at': l.created_at.isoformat()}
            for l in ActivityLog.objects.order_by('-created_at')[:5]
        ]
        return {
            'role': role,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'widgets': {
                'students.active': {'value': active_students, 'trend': 'Active enrolment', 'link': '/students'},
                'students.admissions_month': {'value': admissions_month, 'trend': 'This month', 'link': '/admissions'},
                'attendance.today_pct': {**_attendance_today_pct(today), 'link': '/attendance'},
                'attendance.7day_trend': {'value': _attendance_7day_trend(today), 'trend': 'Last 7 days', 'link': '/attendance'},
                'fees.collection_month': {'value': fees['collection_month_paise'], 'trend': 'Collected this month', 'link': '/fees'},
                'fees.outstanding_total': {'value': fees['outstanding_paise'], 'trend': 'Total pending', 'link': '/fees'},
                'fees.overdue_count': {'value': fees['overdue_count'], 'trend': 'Past due date', 'link': '/fees'},
                'exams.pending_publish': {'value': pending_pub, 'trend': 'Classes pending publish', 'link': '/exams'},
                'exams.upcoming': {'value': upcoming_exams, 'trend': 'Active exams', 'link': '/exams'},
                'library.issued_today': {'value': issued_today, 'trend': 'Books issued today', 'link': '/library'},
                'library.overdue': {'value': overdue_loans, 'trend': 'Overdue returns', 'link': '/library'},
                'certificates.issued_month': {'value': certs_month, 'trend': 'Issued this month', 'link': '/certificates'},
                'notices.latest': {'value': _latest_notices(3), 'trend': 'Latest notices', 'link': '/notices'},
                'events.upcoming': {'value': _upcoming_events(3), 'trend': 'Upcoming events', 'link': '/calendar'},
                'activity.latest': {'value': latest_logs, 'trend': 'Recent audit events', 'link': '/activity-logs'},
            },
        }

    if role == 'principal':
        fees = _fee_aggregates(today, m_start)
        active_students = Student.objects.filter(status=Student.StatusChoices.ACTIVE).count()
        pending_pub = ExamSectionPublication.objects.filter(
            status__in=[SectionPublicationStatus.IN_PROGRESS, SectionPublicationStatus.READY]
        ).exclude(exam__status=ExamStatus.CANCELLED).values('exam_id', 'class_obj_id').distinct().count()
        recently_published = ExamSectionPublication.objects.filter(
            status=SectionPublicationStatus.PUBLISHED
        ).values('exam_id', 'class_obj_id').distinct().count()
        overdue_loans = BookLoan.objects.filter(
            Q(status=LoanStatus.OVERDUE) | Q(status=LoanStatus.ACTIVE, due_date__lt=timezone.now())
        ).count()
        return {
            'role': role,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'widgets': {
                'students.active': {'value': active_students, 'trend': 'Active enrolment', 'link': '/students'},
                'attendance.today_pct': {**_attendance_today_pct(today), 'link': '/attendance'},
                'attendance.7day_trend': {'value': _attendance_7day_trend(today), 'trend': 'Last 7 days', 'link': '/attendance'},
                'fees.collection_month': {'value': fees['collection_month_paise'], 'trend': 'Collected this month', 'link': '/fees'},
                'exams.pending_publish': {'value': pending_pub, 'trend': 'Classes pending publish', 'link': '/exams'},
                'exams.recently_published': {'value': recently_published, 'trend': 'Published class results', 'link': '/exams'},
                'library.overdue': {'value': overdue_loans, 'trend': 'Overdue returns', 'link': '/library'},
                'notices.latest': {'value': _latest_notices(3), 'trend': 'Latest notices', 'link': '/notices'},
                'events.upcoming': {'value': _upcoming_events(3), 'trend': 'Upcoming events', 'link': '/calendar'},
            },
        }

    if role == 'accountant':
        fees = _fee_aggregates(today, m_start)
        return {
            'role': role,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'widgets': {
                'fees.collection_today': {'value': fees['collection_today_paise'], 'trend': 'Collected today', 'link': '/fees'},
                'fees.collection_month': {'value': fees['collection_month_paise'], 'trend': 'Collected this month', 'link': '/fees'},
                'fees.outstanding_total': {'value': fees['outstanding_paise'], 'trend': 'Total unpaid', 'link': '/fees'},
                'fees.overdue_count': {'value': fees['overdue_count'], 'trend': 'Overdue invoices', 'link': '/fees'},
                'fees.receipts_today': {'value': fees['receipts_today'], 'trend': 'Receipts issued today', 'link': '/fees'},
            },
        }

    if role == 'librarian':
        issued_today = BookLoan.objects.filter(issue_date__date=today).count()
        overdue_loans = BookLoan.objects.filter(
            Q(status=LoanStatus.OVERDUE) | Q(status=LoanStatus.ACTIVE, due_date__lt=timezone.now())
        ).count()
        pending_res = BookReservation.objects.filter(status=ReservationStatus.PENDING).count()
        fines_out = LibraryFine.objects.filter(
            status__in=[FineStatus.PENDING, FineStatus.PARTIALLY_PAID]
        ).aggregate(total=Sum('balance_amount'))['total'] or 0
        return {
            'role': role,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'widgets': {
                'library.issued_today': {'value': issued_today, 'trend': 'Issued today', 'link': '/library'},
                'library.overdue': {'value': overdue_loans, 'trend': 'Overdue loans', 'link': '/library'},
                'library.reservations_pending': {'value': pending_res, 'trend': 'Pending reservations', 'link': '/library'},
                'library.fines_outstanding': {'value': float(fines_out), 'trend': 'Outstanding fines', 'link': '/library'},
            },
        }

    if role == 'teacher':
        staff = getattr(user, 'staff_profile', None)
        is_class_teacher = ClassTeacherAssignment.objects.filter(teacher=staff).exists() if staff else False
        ct_secs = set(ClassTeacherAssignment.objects.filter(teacher=staff, academic_year=ay).values_list('section_id', flat=True)) if (staff and ay) else set()
        st_secs = set(SubjectTeacherAssignment.objects.filter(teacher=staff, academic_year=ay).values_list('section_id', flat=True)) if (staff and ay) else set()
        all_secs = ct_secs | st_secs
        stu_count = StudentEnrolment.objects.filter(academic_year=ay, section_id__in=all_secs, status=StudentEnrolment.EnrolmentStatus.ACTIVE).count() if (ay and all_secs) else 0
        my_pub_ready = ExamSectionPublication.objects.filter(section_id__in=ct_secs, status=SectionPublicationStatus.READY).count() if ct_secs else 0
        my_pub_inprog = ExamSectionPublication.objects.filter(section_id__in=ct_secs, status=SectionPublicationStatus.IN_PROGRESS).count() if ct_secs else 0

        # Build classes taught list
        classes_dict = {}
        if staff:
            from timetables.models import TimetableEntry
            st_qs = SubjectTeacherAssignment.objects.filter(teacher=staff)
            if ay:
                st_qs = st_qs.filter(academic_year=ay)
            st_qs = st_qs.select_related('academic_class__class_grade', 'section', 'subject')
            for a in st_qs:
                c_name = a.academic_class.class_grade.name if a.academic_class and a.academic_class.class_grade else "Class"
                s_name = a.section.name if a.section else ""
                subj = a.subject.name if a.subject else ""
                key = (c_name, s_name)
                if key not in classes_dict:
                    classes_dict[key] = []
                if subj and subj not in classes_dict[key]:
                    classes_dict[key].append(subj)

            ct_qs = ClassTeacherAssignment.objects.filter(teacher=staff)
            if ay:
                ct_qs = ct_qs.filter(academic_year=ay)
            ct_qs = ct_qs.select_related('section__academic_class__class_grade', 'section')
            for a in ct_qs:
                c_name = a.section.academic_class.class_grade.name if a.section and a.section.academic_class and a.section.academic_class.class_grade else "Class"
                s_name = a.section.name if a.section else ""
                key = (c_name, s_name)
                if key not in classes_dict:
                    classes_dict[key] = ["Class Teacher"]

            tt_qs = TimetableEntry.objects.filter(teacher=staff)
            if ay:
                tt_qs = tt_qs.filter(academic_year=ay)
            tt_qs = tt_qs.select_related('academic_class__class_grade', 'section', 'subject')
            for t in tt_qs:
                c_name = t.academic_class.class_grade.name if t.academic_class and t.academic_class.class_grade else "Class"
                s_name = t.section.name if t.section else ""
                subj = t.subject.name if t.subject else ""
                key = (c_name, s_name)
                if key not in classes_dict:
                    classes_dict[key] = []
                if subj and subj not in classes_dict[key]:
                    classes_dict[key].append(subj)

        classes_list = []
        for (c_name, s_name), subjs in sorted(classes_dict.items()):
            s_str = f" - Section {s_name}" if s_name else ""
            sub_str = f" ({', '.join(subjs)})" if subjs else ""
            classes_list.append(f"{c_name}{s_str}{sub_str}")

        staff_data = {
            'employee_id': staff.employee_id if staff else '',
            'full_name': staff.full_name if staff else (user.get_full_name() or user.username),
            'classes_taught': classes_list,
        } if staff else None

        return {
            'role': role,
            'is_class_teacher': is_class_teacher,
            'staff_profile': staff_data,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'widgets': {
                'my_classes.today_attendance': {**_attendance_today_pct(today, section_ids=all_secs), 'link': '/attendance'},
                'my_marks.pending_entry': {'value': my_pub_inprog, 'trend': 'Sections awaiting Done', 'link': '/teacher/exams'},
                'my_sections.publish_status': {'value': my_pub_ready, 'trend': 'Sections marked Ready', 'link': '/teacher/exams'},
                'my_classes.student_count': {'value': stu_count, 'trend': 'Students in your classes', 'link': '/students'},
                'notices.latest': {'value': _latest_notices(3), 'trend': 'Latest notices', 'link': '/notices'},
                'events.upcoming': {'value': _upcoming_events(3), 'trend': 'Upcoming events', 'link': '/events'},
            },
        }

    if role == 'parent_portal':
        guardian = getattr(user, 'guardian_profile', None)
        children = list(Student.objects.filter(family_id=guardian.family_id).order_by('first_name')) if (guardian and guardian.family_id) else []
        guardian_data = {
            'id': str(guardian.id),
            'full_name': guardian.full_name,
            'mobile_number': guardian.mobile_number,
            'email': guardian.email or user.email,
            'occupation': guardian.occupation,
            'address': guardian.address,
            'family_label': guardian.family.family_label if guardian.family else '',
        } if guardian else None
        return {
            'role': role,
            'guardian_profile': guardian_data,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'children': [_child_widgets(c, today, m_start, ay) for c in children],
            'widgets': {
                'notices.latest_3': {'value': _latest_notices(3), 'trend': 'Latest notices', 'link': '/portal/notices'},
                'events.upcoming_3': {'value': _upcoming_events(3), 'trend': 'Upcoming events', 'link': '/portal/events'},
            },
        }

    if role == 'student_portal':
        student = getattr(user, 'student_profile', None)
        child_data = _child_widgets(student, today, m_start, ay) if student else None
        base_widgets = child_data['widgets'] if child_data else {}
        return {
            'role': role,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'student': {
                'student_id': child_data['student_id'],
                'student_name': child_data['student_name'],
                'admission_number': child_data['admission_number'],
                'class_name': child_data['class_name'],
            } if child_data else None,
            'widgets': {
                'attendance.this_month_pct': base_widgets.get('attendance.this_month_pct', {'value': None, 'trend': 'No data', 'link': '/attendance'}),
                'fees.status_readonly': {'value': base_widgets.get('fees.due', {}).get('value', 0), 'trend': 'Read-only status', 'link': '/portal/notices'},
                'exams.last_result': base_widgets.get('exams.last_result', {'value': None, 'trend': 'No published results', 'link': '/portal/results'}),
                'library.active_loans': base_widgets.get('library.active_loans', {'value': 0, 'trend': 'Active loans', 'link': '/my-library'}),
                'notices.latest_3': {'value': _latest_notices(3), 'trend': 'Latest notices', 'link': '/portal/notices'},
                'events.upcoming_3': {'value': _upcoming_events(3), 'trend': 'Upcoming events', 'link': '/portal/events'},
            },
        }

    if role == 'alumni_portal':
        return {
            'role': role,
            'cached_ttl_seconds': DASHBOARD_CACHE_TTL,
            'generated_at': timezone.now().isoformat(),
            'widgets': {
                'notices.latest_3': {'value': _latest_notices(3), 'trend': 'Latest notices', 'link': '/portal/notices'},
                'events.upcoming_3': {'value': _upcoming_events(3), 'trend': 'Upcoming events', 'link': '/portal/events'},
                'certificates.shortcut': {'value': 'Request Certificate', 'trend': 'Attestation portal', 'link': '/my-certificates'},
            },
        }

    return {'role': role, 'cached_ttl_seconds': DASHBOARD_CACHE_TTL, 'widgets': {}}


def get_dashboard_for_user(user) -> dict:
    role = resolve_dashboard_role(user)
    if role in {'admin', 'principal', 'accountant', 'librarian'}:
        cache_key = f"dashboard:v1:{role}"
    else:
        cache_key = f"dashboard:v1:{role}:{user.id}"

    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    payload = _build_dashboard_payload(user, role)
    cache.set(cache_key, payload, DASHBOARD_CACHE_TTL)
    return payload
