import csv
import io
from decimal import Decimal, InvalidOperation
from typing import Iterable

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify
from xhtml2pdf import pisa

from academics.models import AcademicClass, AcademicYear, ClassSubject, Section, Subject
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from school_settings.models import SchoolProfile
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment

from .models import (
    Exam,
    ExamSectionPublication,
    ExamStatus,
    ExamSubjectSchedule,
    ExamType,
    GradeScheme,
    GradeSchemeEntry,
    ReportCard,
    SectionPublicationStatus,
    StudentMark,
)


def _log(actor, action, entity_type, entity_id, description, metadata=None):
    log_activity(
        actor=actor,
        action=action,
        module=ModuleChoices.EXAMS,
        entity_type=entity_type,
        entity_id=str(entity_id),
        description=description,
        metadata=metadata or {},
    )


def compile_html_to_pdf(html_content: str) -> bytes:
    """Compile HTML string into PDF bytes via xhtml2pdf."""
    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(io.StringIO(html_content), dest=pdf_buffer)
    if pisa_status.err:
        raise ValidationError('PDF compilation failed due to invalid HTML/CSS template content.')
    return pdf_buffer.getvalue()


# ==============================================================================
# ExamType & Exam Services
# ==============================================================================

def create_exam_type(*, data: dict, user) -> ExamType:
    code = data.get('code') or slugify(data['name'])
    et = ExamType.objects.create(
        code=code,
        name=data['name'],
        description=data.get('description', ''),
        is_active=data.get('is_active', True),
        is_system=False,
        order=data.get('order', 0),
    )
    _log(user, ActionChoices.EXAM_TYPE_CREATED, 'ExamType', et.id, f"Created exam type '{et.name}'.")
    return et


def update_exam_type(*, exam_type: ExamType, data: dict, user) -> ExamType:
    for field in ('name', 'description', 'is_active', 'order'):
        if field in data:
            setattr(exam_type, field, data[field])
    exam_type.save()
    _log(user, ActionChoices.EXAM_TYPE_EDITED, 'ExamType', exam_type.id, f"Updated exam type '{exam_type.name}'.")
    return exam_type


def delete_or_deactivate_exam_type(*, exam_type: ExamType, user) -> tuple[bool, ExamType | None]:
    """Returns (deleted, instance). Deactivates instead of deleting if referenced or system."""
    if exam_type.is_system or Exam.objects.filter(exam_type=exam_type).exists():
        exam_type.is_active = False
        exam_type.save(update_fields=['is_active', 'updated_at'])
        _log(user, ActionChoices.EXAM_TYPE_DEACTIVATED, 'ExamType', exam_type.id, f"Deactivated exam type '{exam_type.name}'.")
        return False, exam_type
    et_id = exam_type.id
    et_name = exam_type.name
    exam_type.delete()
    _log(user, ActionChoices.EXAM_TYPE_DEACTIVATED, 'ExamType', et_id, f"Deleted unused exam type '{et_name}'.")
    return True, None


def create_exam(*, data: dict, user) -> Exam:
    exam = Exam(
        academic_year=data['academic_year'],
        exam_type=data['exam_type'],
        name=data['name'],
        start_date=data['start_date'],
        end_date=data['end_date'],
        status=ExamStatus.ACTIVE,
        notes=data.get('notes', ''),
        created_by=user,
    )
    exam.full_clean()
    exam.save()
    _log(user, ActionChoices.EXAM_CREATED, 'Exam', exam.id, f"Created exam '{exam.name}' ({exam.academic_year.name}).")
    return exam


def update_exam(*, exam: Exam, data: dict, user) -> Exam:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot edit a cancelled exam.')
    for field in ('exam_type', 'name', 'start_date', 'end_date', 'status', 'notes'):
        if field in data:
            if field == 'status' and data[field] == ExamStatus.CANCELLED:
                raise ValidationError('Use the cancel endpoint to cancel an exam with a reason.')
            setattr(exam, field, data[field])
    exam.full_clean()
    exam.save()
    _log(user, ActionChoices.EXAM_EDITED, 'Exam', exam.id, f"Updated exam '{exam.name}'.")
    return exam


def cancel_exam(*, exam: Exam, reason: str, user) -> Exam:
    clean_reason = (reason or '').strip()
    if not clean_reason:
        raise ValidationError({'reason': 'A cancellation reason is required.'})
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Exam is already cancelled.')
    exam.status = ExamStatus.CANCELLED
    exam.cancel_reason = clean_reason
    exam.save(update_fields=['status', 'cancel_reason', 'updated_at'])
    _log(
        user,
        ActionChoices.EXAM_CANCELLED,
        'Exam',
        exam.id,
        f"Cancelled exam '{exam.name}'. Reason: {clean_reason}",
        metadata={'reason': clean_reason},
    )
    return exam


def apply_exam_to_classes(*, exam: Exam, class_ids: Iterable, user, default_max: int = 100, default_pass: int = 33) -> dict:
    """
    Idempotently creates ExamSubjectSchedule rows from active ClassSubject allocations
    for the given AcademicClass IDs (belonging to exam.academic_year), and ensures
    ExamSectionPublication rows exist for each section of those classes.
    """
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot apply schedules to a cancelled exam.')

    classes = AcademicClass.objects.filter(id__in=list(class_ids), academic_year=exam.academic_year)
    created_schedules = 0
    created_publications = 0

    with transaction.atomic():
        for ac in classes:
            allocs = ClassSubject.objects.filter(academic_class=ac, is_active=True).select_related('subject')
            for idx, alloc in enumerate(allocs, start=1):
                _, created = ExamSubjectSchedule.objects.get_or_create(
                    exam=exam,
                    class_obj=ac,
                    subject=alloc.subject,
                    defaults={
                        'is_counting': True,
                        'theory_max_marks': default_max,
                        'theory_pass_marks': default_pass,
                        'practical_max_marks': None,
                        'practical_pass_marks': None,
                        'exam_date': exam.start_date,
                        'order': alloc.display_order or idx,
                    },
                )
                if created:
                    created_schedules += 1
            for sec in ac.sections.all():
                _, sec_created = ExamSectionPublication.objects.get_or_create(
                    exam=exam,
                    section=sec,
                    defaults={'class_obj': ac, 'status': SectionPublicationStatus.IN_PROGRESS},
                )
                if sec_created:
                    created_publications += 1

    _log(
        user,
        ActionChoices.EXAM_SCHEDULE_UPDATED,
        'Exam',
        exam.id,
        f"Applied exam '{exam.name}' to {classes.count()} class(es); created {created_schedules} schedules.",
        metadata={'created_schedules': created_schedules, 'created_publications': created_publications},
    )
    return {'classes_processed': classes.count(), 'created_schedules': created_schedules}


def upsert_schedule(*, exam: Exam, data: dict, user, schedule: ExamSubjectSchedule | None = None) -> ExamSubjectSchedule:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot modify schedules of a cancelled exam.')

    class_obj = data.get('class_obj') or (schedule.class_obj if schedule else None)
    if class_obj and class_obj.academic_year_id != exam.academic_year_id:
        raise ValidationError({'class_obj': 'Class must belong to the exam academic year.'})

    if schedule is None:
        schedule = ExamSubjectSchedule(exam=exam, **data)
    else:
        for k, v in data.items():
            setattr(schedule, k, v)
    schedule.full_clean()
    schedule.save()

    # Ensure ExamSectionPublication rows exist for all sections of class_obj
    for sec in schedule.class_obj.sections.all():
        ExamSectionPublication.objects.get_or_create(
            exam=exam,
            section=sec,
            defaults={'class_obj': schedule.class_obj, 'status': SectionPublicationStatus.IN_PROGRESS},
        )

    _log(
        user,
        ActionChoices.EXAM_SCHEDULE_UPDATED,
        'ExamSubjectSchedule',
        schedule.id,
        f"Updated schedule for {schedule.subject.name} in {schedule.class_obj} ({exam.name}).",
    )
    return schedule


# ==============================================================================
# Grade Scheme Services
# ==============================================================================

def create_grade_scheme(*, academic_year: AcademicYear, class_obj: AcademicClass, name: str, entries: list[dict], show_grades: bool, show_percentage: bool, user) -> GradeScheme:
    if class_obj.academic_year_id != academic_year.id:
        raise ValidationError({'class_obj': 'Class does not belong to the selected academic year.'})
    if not entries:
        raise ValidationError({'entries': 'At least one grade entry is required.'})

    with transaction.atomic():
        GradeScheme.objects.filter(academic_year=academic_year, class_obj=class_obj, is_active=True).update(is_active=False)
        latest = GradeScheme.objects.filter(academic_year=academic_year, class_obj=class_obj).order_by('-version').first()
        next_version = (latest.version + 1) if latest else 1
        scheme = GradeScheme.objects.create(
            academic_year=academic_year,
            class_obj=class_obj,
            name=name,
            is_active=True,
            version=next_version,
            show_grades=show_grades,
            show_percentage=show_percentage,
            created_by=user,
        )
        for idx, entry in enumerate(entries, start=1):
            GradeSchemeEntry.objects.create(
                grade_scheme=scheme,
                grade_letter=entry['grade_letter'],
                description_label=entry['description_label'],
                min_percentage=Decimal(str(entry['min_percentage'])),
                order=entry.get('order', idx),
            )
    action = ActionChoices.GRADE_SCHEME_NEW_VERSION if next_version > 1 else ActionChoices.GRADE_SCHEME_CREATED
    _log(user, action, 'GradeScheme', scheme.id, f"Saved grade scheme '{scheme.name}' v{scheme.version} for {class_obj}.")
    return scheme


def update_grade_scheme_new_version(*, existing_scheme: GradeScheme, data: dict, user) -> GradeScheme:
    entries = data.get('entries')
    if entries is None:
        entries = [
            {
                'grade_letter': e.grade_letter,
                'description_label': e.description_label,
                'min_percentage': e.min_percentage,
                'order': e.order,
            }
            for e in existing_scheme.entries.all()
        ]
    return create_grade_scheme(
        academic_year=existing_scheme.academic_year,
        class_obj=existing_scheme.class_obj,
        name=data.get('name', existing_scheme.name),
        entries=entries,
        show_grades=data.get('show_grades', existing_scheme.show_grades),
        show_percentage=data.get('show_percentage', existing_scheme.show_percentage),
        user=user,
    )


def activate_grade_scheme(*, scheme: GradeScheme, user) -> GradeScheme:
    with transaction.atomic():
        GradeScheme.objects.filter(academic_year=scheme.academic_year, class_obj=scheme.class_obj, is_active=True).update(is_active=False)
        scheme.is_active = True
        scheme.save(update_fields=['is_active'])
    _log(user, ActionChoices.GRADE_SCHEME_ACTIVATED, 'GradeScheme', scheme.id, f"Activated grade scheme '{scheme.name}' v{scheme.version}.")
    return scheme


def lookup_grade(percentage: Decimal, entries: list[GradeSchemeEntry]) -> tuple[str, str]:
    """Return (grade_letter, description_label) for a percentage using entries sorted desc by min_percentage."""
    if not entries:
        return ('-', '')
    sorted_entries = sorted(entries, key=lambda e: (e.min_percentage, -e.order), reverse=True)
    for entry in sorted_entries:
        if percentage >= entry.min_percentage:
            return (entry.grade_letter, entry.description_label)
    last = sorted_entries[-1]
    return (last.grade_letter, last.description_label)


# ==============================================================================
# Teacher Scope & Marks Services
# ==============================================================================

def get_teacher_allowed_section_ids_for_subject(*, user, academic_year: AcademicYear, class_obj: AcademicClass, subject: Subject) -> tuple[set, set]:
    """
    Returns (allowed_section_ids, class_teacher_section_ids) for a teacher user.
    - class_teacher_section_ids: sections of class_obj where user is Class Teacher.
    - allowed_section_ids: union of class_teacher_section_ids and sections where user is Subject Teacher for subject.
    """
    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return set(), set()

    ct_ids = set(
        ClassTeacherAssignment.objects.filter(
            teacher=staff,
            academic_year=academic_year,
            section__academic_class=class_obj,
        ).values_list('section_id', flat=True)
    )
    st_ids = set(
        SubjectTeacherAssignment.objects.filter(
            teacher=staff,
            academic_year=academic_year,
            academic_class=class_obj,
            subject=subject,
        ).values_list('section_id', flat=True)
    )
    return ct_ids.union(st_ids), ct_ids


def _validate_mark_values(*, schedule: ExamSubjectSchedule, is_absent: bool, theory, practical):
    if is_absent:
        return None, None

    if theory is None or theory == '':
        raise ValidationError('Theory marks are required when student is not absent.')
    try:
        theory_dec = Decimal(str(theory))
    except (InvalidOperation, TypeError):
        raise ValidationError('Invalid theory marks value.')
    if theory_dec < 0 or theory_dec > Decimal(schedule.theory_max_marks):
        raise ValidationError(f'Theory marks must be between 0 and {schedule.theory_max_marks}.')

    prac_dec = None
    if schedule.practical_max_marks is not None:
        if practical is None or practical == '':
            raise ValidationError('Practical marks are required for this subject.')
        try:
            prac_dec = Decimal(str(practical))
        except (InvalidOperation, TypeError):
            raise ValidationError('Invalid practical marks value.')
        if prac_dec < 0 or prac_dec > Decimal(schedule.practical_max_marks):
            raise ValidationError(f'Practical marks must be between 0 and {schedule.practical_max_marks}.')
    elif practical is not None and practical != '':
        raise ValidationError('Practical marks are not applicable for this subject.')

    return theory_dec, prac_dec


def save_marks_bulk(*, exam: Exam, class_obj: AcademicClass, subject: Subject, rows: list[dict], user, is_admin: bool = False) -> dict:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot enter marks for a cancelled exam.')

    schedule = ExamSubjectSchedule.objects.filter(exam=exam, class_obj=class_obj, subject=subject).first()
    if not schedule:
        raise ValidationError('No schedule found for this exam, class, and subject.')

    enrolments = {
        str(e.student_id): e
        for e in StudentEnrolment.objects.filter(
            academic_year=exam.academic_year,
            academic_class=class_obj,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).select_related('student', 'section')
    }

    allowed_section_ids = None
    ct_section_ids = set()
    st_section_ids = set()
    if not is_admin:
        staff = getattr(user, 'staff_profile', None)
        allowed_section_ids, ct_section_ids = get_teacher_allowed_section_ids_for_subject(
            user=user, academic_year=exam.academic_year, class_obj=class_obj, subject=subject
        )
        if staff:
            st_section_ids = set(
                SubjectTeacherAssignment.objects.filter(
                    teacher=staff,
                    academic_year=exam.academic_year,
                    academic_class=class_obj,
                    subject=subject,
                ).values_list('section_id', flat=True)
            )
        if not allowed_section_ids:
            raise ValidationError('You are not assigned to enter marks for this class/subject.')

    # Block edits for sections that are already READY or PUBLISHED (unless admin using correct endpoint)
    pub_status_by_section = {
        str(p.section_id): p.status
        for p in ExamSectionPublication.objects.filter(exam=exam, class_obj=class_obj)
    }

    saved_count = 0
    cross_subject_edits = []

    with transaction.atomic():
        for row in rows:
            sid = str(row['student_id'])
            enr = enrolments.get(sid)
            if not enr:
                raise ValidationError(f'Student {sid} is not actively enrolled in {class_obj}.')

            if allowed_section_ids is not None and enr.section_id not in allowed_section_ids:
                raise ValidationError(f'You do not have permission to edit marks for student {enr.student.full_name} in section {enr.section.name}.')

            sec_status = pub_status_by_section.get(str(enr.section_id), SectionPublicationStatus.IN_PROGRESS)
            if sec_status == SectionPublicationStatus.PUBLISHED:
                raise ValidationError(f'Section {enr.section.name} is already PUBLISHED. Unpublish the class before editing marks.')
            if not is_admin and sec_status == SectionPublicationStatus.READY:
                raise ValidationError(f'Section {enr.section.name} is marked Done (READY). Revert Done before editing marks.')

            is_absent = bool(row.get('is_absent', False))
            theory_dec, prac_dec = _validate_mark_values(
                schedule=schedule,
                is_absent=is_absent,
                theory=row.get('theory_marks_obtained'),
                practical=row.get('practical_marks_obtained'),
            )

            existing = StudentMark.objects.select_for_update().filter(
                exam=exam, student_id=sid, subject=subject
            ).first()

            if existing:
                existing.theory_marks_obtained = theory_dec
                existing.practical_marks_obtained = prac_dec
                existing.is_absent = is_absent
                existing.last_edited_by = user
                existing.last_edited_at = timezone.now()
                existing.save()
                mark_obj = existing
            else:
                mark_obj = StudentMark.objects.create(
                    exam=exam,
                    student_id=sid,
                    subject=subject,
                    class_obj=class_obj,
                    theory_marks_obtained=theory_dec,
                    practical_marks_obtained=prac_dec,
                    is_absent=is_absent,
                    entered_by=user,
                )
            saved_count += 1

            # Distinct log if class teacher edits a subject they do not teach
            if not is_admin and enr.section_id in ct_section_ids and enr.section_id not in st_section_ids:
                cross_subject_edits.append((mark_obj, enr))

        _log(
            user,
            ActionChoices.MARKS_ENTERED,
            'ExamSubjectSchedule',
            schedule.id,
            f"Saved {saved_count} mark(s) for {subject.name} in {class_obj} ({exam.name}).",
            metadata={'saved_count': saved_count, 'class_id': str(class_obj.id), 'subject_id': str(subject.id)},
        )
        for mark_obj, enr in cross_subject_edits:
            _log(
                user,
                ActionChoices.MARKS_CLASS_TEACHER_CROSS_SUBJECT_EDIT,
                'StudentMark',
                mark_obj.id,
                f"Class teacher edited non-assigned subject {subject.name} for {enr.student.full_name} ({enr.student.admission_number}).",
                metadata={'student_id': str(enr.student_id), 'subject_id': str(subject.id), 'section_id': str(enr.section_id)},
            )

    return {'saved_count': saved_count}


def import_marks_csv(*, exam: Exam, class_obj: AcademicClass, subject: Subject, csv_file, user, is_admin: bool = False) -> dict:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot import marks for a cancelled exam.')

    schedule = ExamSubjectSchedule.objects.filter(exam=exam, class_obj=class_obj, subject=subject).first()
    if not schedule:
        raise ValidationError('No schedule found for this exam, class, and subject.')

    raw = csv_file.read()
    if isinstance(raw, bytes):
        text = raw.decode('utf-8-sig')
    else:
        text = str(raw)

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or 'admission_number' not in [f.strip().lower() for f in reader.fieldnames]:
        raise ValidationError('CSV must contain an "admission_number" header column.')

    enrolments_by_adm = {
        e.student.admission_number.strip().lower(): e
        for e in StudentEnrolment.objects.filter(
            academic_year=exam.academic_year,
            academic_class=class_obj,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).select_related('student', 'section')
    }

    parsed_rows = []
    errors = []
    for line_no, raw_row in enumerate(reader, start=2):
        norm = {k.strip().lower(): (v.strip() if v is not None else '') for k, v in raw_row.items() if k}
        adm = norm.get('admission_number', '')
        enr = enrolments_by_adm.get(adm.lower())
        if not enr:
            errors.append({'row': line_no, 'admission_number': adm, 'error': f"Unknown or unenrolled admission_number '{adm}' in {class_obj}."})
            continue

        ab_val = norm.get('is_absent', norm.get('ab', '')).lower()
        is_absent = ab_val in ('1', 'true', 'yes', 'ab', 'y')
        theory_val = norm.get('theory_marks', norm.get('theory', norm.get('theory_marks_obtained', '')))
        prac_val = norm.get('practical_marks', norm.get('practical', norm.get('practical_marks_obtained', '')))
        if theory_val.upper() == 'AB':
            is_absent = True
            theory_val = ''
            prac_val = ''

        try:
            _validate_mark_values(
                schedule=schedule,
                is_absent=is_absent,
                theory=theory_val if theory_val != '' else None,
                practical=prac_val if prac_val != '' else None,
            )
        except ValidationError as exc:
            errors.append({'row': line_no, 'admission_number': adm, 'error': '; '.join(exc.messages)})
            continue

        parsed_rows.append({
            'student_id': enr.student_id,
            'is_absent': is_absent,
            'theory_marks_obtained': theory_val if theory_val != '' else None,
            'practical_marks_obtained': prac_val if prac_val != '' else None,
        })

    if errors:
        _log(
            user,
            ActionChoices.MARKS_IMPORTED,
            'ExamSubjectSchedule',
            schedule.id,
            f"CSV marks import failed validation for {subject.name} ({len(errors)} errors).",
            metadata={'saved_count': 0, 'error_count': len(errors)},
        )
        return {'saved_count': 0, 'error_count': len(errors), 'errors': errors}

    res = save_marks_bulk(exam=exam, class_obj=class_obj, subject=subject, rows=parsed_rows, user=user, is_admin=is_admin)
    _log(
        user,
        ActionChoices.MARKS_IMPORTED,
        'ExamSubjectSchedule',
        schedule.id,
        f"Imported {res['saved_count']} mark(s) via CSV for {subject.name} in {class_obj}.",
        metadata={'saved_count': res['saved_count'], 'error_count': 0},
    )
    return {'saved_count': res['saved_count'], 'error_count': 0, 'errors': []}


def _get_teacher_matrix_scope(*, user, academic_year, class_obj):
    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return set(), set()
    ct_section_ids = set(
        ClassTeacherAssignment.objects.filter(
            teacher=staff,
            academic_year=academic_year,
            section__academic_class=class_obj,
        ).values_list('section_id', flat=True)
    )
    st_pairs = set(
        SubjectTeacherAssignment.objects.filter(
            teacher=staff,
            academic_year=academic_year,
            academic_class=class_obj,
        ).values_list('section_id', 'subject_id')
    )
    return ct_section_ids, st_pairs


def get_teacher_teaching_progress(*, exam: Exam, staff) -> list[dict]:
    """
    Return per-(section, subject) marks completion status for a teacher in an exam.
    Covers both Class Teacher sections (all scheduled subjects) and Subject Teacher assignments.
    """
    if not staff:
        return []

    ct_assigns = list(
        ClassTeacherAssignment.objects.filter(
            teacher=staff,
            academic_year=exam.academic_year,
        ).select_related('section__academic_class__class_grade')
    )
    st_assigns = list(
        SubjectTeacherAssignment.objects.filter(
            teacher=staff,
            academic_year=exam.academic_year,
        ).select_related('academic_class__class_grade', 'section', 'subject')
    )

    class_ids = {a.section.academic_class_id for a in ct_assigns} | {a.academic_class_id for a in st_assigns}
    if not class_ids:
        return []

    schedules = list(
        ExamSubjectSchedule.objects.filter(exam=exam, class_obj_id__in=class_ids)
        .select_related('class_obj__class_grade', 'subject')
        .order_by('class_obj__class_grade__name', 'subject__name')
    )
    schedules_by_class = {}
    for sch in schedules:
        schedules_by_class.setdefault(sch.class_obj_id, []).append(sch)

    assignments_map = {}
    for a in ct_assigns:
        for sch in schedules_by_class.get(a.section.academic_class_id, []):
            key = (a.section_id, sch.subject_id)
            assignments_map[key] = {
                'class_id': str(a.section.academic_class_id),
                'class_name': a.section.academic_class.class_grade.name,
                'section_id': str(a.section_id),
                'section_name': a.section.name,
                'subject_id': str(sch.subject_id),
                'subject_name': sch.subject.name,
                'subject_code': sch.subject.code,
                'is_class_teacher': True,
            }

    for a in st_assigns:
        scheduled_subs = {sch.subject_id for sch in schedules_by_class.get(a.academic_class_id, [])}
        if a.subject_id not in scheduled_subs:
            continue
        key = (a.section_id, a.subject_id)
        if key not in assignments_map:
            assignments_map[key] = {
                'class_id': str(a.academic_class_id),
                'class_name': a.academic_class.class_grade.name,
                'section_id': str(a.section_id),
                'section_name': a.section.name,
                'subject_id': str(a.subject_id),
                'subject_name': a.subject.name,
                'subject_code': a.subject.code,
                'is_class_teacher': False,
            }

    if not assignments_map:
        return []

    section_ids = {sec_id for sec_id, _ in assignments_map.keys()}
    subject_ids = {sub_id for _, sub_id in assignments_map.keys()}

    enrolments = list(
        StudentEnrolment.objects.filter(
            academic_year=exam.academic_year,
            section_id__in=section_ids,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).values_list('student_id', 'section_id')
    )
    student_to_section = {sid: sec_id for sid, sec_id in enrolments}
    total_by_section = {}
    for _, sec_id in enrolments:
        total_by_section[sec_id] = total_by_section.get(sec_id, 0) + 1

    entered_counts = {}
    if student_to_section:
        marks_qs = StudentMark.objects.filter(
            exam=exam,
            student_id__in=student_to_section.keys(),
            subject_id__in=subject_ids,
        ).values_list('student_id', 'subject_id')
        for sid, sub_id in marks_qs:
            sec_id = student_to_section.get(sid)
            if sec_id:
                pair = (sec_id, sub_id)
                entered_counts[pair] = entered_counts.get(pair, 0) + 1

    rows = []
    for (sec_id, sub_id), info in assignments_map.items():
        total = total_by_section.get(sec_id, 0)
        entered = entered_counts.get((sec_id, sub_id), 0)
        rows.append({
            **info,
            'entered_count': entered,
            'total_students': total,
            'is_done': total > 0 and entered >= total,
        })

    rows.sort(key=lambda r: (r['class_name'], r['section_name'], r['subject_name']))
    return rows


def get_marks_matrix(*, exam: Exam, class_obj: AcademicClass, user, is_admin: bool, section_id=None) -> dict:
    schedules = list(
        ExamSubjectSchedule.objects.filter(exam=exam, class_obj=class_obj)
        .select_related('subject')
        .order_by('exam_date', 'subject__name')
    )

    enr_qs = StudentEnrolment.objects.filter(
        academic_year=exam.academic_year,
        academic_class=class_obj,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE,
    ).select_related('student', 'section').order_by('section__name', 'roll_number', 'student__first_name')

    if section_id:
        enr_qs = enr_qs.filter(section_id=section_id)

    ct_section_ids, st_pairs = (set(), set()) if is_admin else _get_teacher_matrix_scope(
        user=user, academic_year=exam.academic_year, class_obj=class_obj
    )
    if not is_admin:
        if not ct_section_ids:
            raise PermissionDenied('Only the assigned Class Teacher can access the spreadsheet marks matrix.')
        enr_qs = enr_qs.filter(section_id__in=ct_section_ids)

    enrolments = list(enr_qs)
    pub_status_by_section = {
        str(p.section_id): p.status
        for p in ExamSectionPublication.objects.filter(exam=exam, class_obj=class_obj)
    }

    marks_map = {
        (str(m.student_id), str(m.subject_id)): m
        for m in StudentMark.objects.filter(exam=exam, class_obj=class_obj)
    }

    schedule_cols = [
        {
            'schedule_id': str(s.id),
            'subject_id': str(s.subject_id),
            'subject_name': s.subject.name,
            'subject_code': s.subject.code,
            'is_counting': s.is_counting,
            'theory_max_marks': s.theory_max_marks,
            'theory_pass_marks': s.theory_pass_marks,
            'practical_max_marks': s.practical_max_marks,
            'practical_pass_marks': s.practical_pass_marks,
            'exam_date': s.exam_date.isoformat(),
        }
        for s in schedules
    ]

    rows = []
    for enr in enrolments:
        sec_status = pub_status_by_section.get(str(enr.section_id), SectionPublicationStatus.IN_PROGRESS)
        is_locked = sec_status == SectionPublicationStatus.PUBLISHED or (
            not is_admin and sec_status == SectionPublicationStatus.READY
        )
        marks_dict = {}
        for s in schedules:
            can_edit = not is_locked and (
                is_admin
                or enr.section_id in ct_section_ids
                or (enr.section_id, s.subject_id) in st_pairs
            )
            m = marks_map.get((str(enr.student_id), str(s.subject_id)))
            marks_dict[str(s.subject_id)] = {
                'theory_marks_obtained': float(m.theory_marks_obtained) if m and m.theory_marks_obtained is not None else None,
                'practical_marks_obtained': float(m.practical_marks_obtained) if m and m.practical_marks_obtained is not None else None,
                'is_absent': m.is_absent if m else False,
                'editable': can_edit,
            }
        rows.append({
            'student_id': str(enr.student_id),
            'admission_number': enr.student.admission_number,
            'student_name': enr.student.full_name,
            'roll_number': enr.roll_number,
            'section_id': str(enr.section_id),
            'section_name': enr.section.name,
            'section_status': sec_status,
            'marks': marks_dict,
        })

    return {
        'exam_id': str(exam.id),
        'class_id': str(class_obj.id),
        'schedules': schedule_cols,
        'rows': rows,
    }


def save_marks_matrix(*, exam: Exam, class_obj: AcademicClass, entries: list[dict], user, is_admin: bool) -> dict:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot enter marks for a cancelled exam.')

    schedules_by_subject = {
        str(s.subject_id): s
        for s in ExamSubjectSchedule.objects.filter(exam=exam, class_obj=class_obj).select_related('subject')
    }
    enrolments = {
        str(e.student_id): e
        for e in StudentEnrolment.objects.filter(
            academic_year=exam.academic_year,
            academic_class=class_obj,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).select_related('student', 'section')
    }

    ct_section_ids, st_pairs = (set(), set()) if is_admin else _get_teacher_matrix_scope(
        user=user, academic_year=exam.academic_year, class_obj=class_obj
    )
    pub_status_by_section = {
        str(p.section_id): p.status
        for p in ExamSectionPublication.objects.filter(exam=exam, class_obj=class_obj)
    }

    saved_count = 0
    with transaction.atomic():
        for entry in entries:
            sid = str(entry['student_id'])
            sub_id = str(entry['subject_id'])
            enr = enrolments.get(sid)
            if not enr:
                raise ValidationError(f'Student {sid} is not actively enrolled in {class_obj}.')

            schedule = schedules_by_subject.get(sub_id)
            if not schedule:
                raise ValidationError(f'Subject {sub_id} is not scheduled for {class_obj} in this exam.')

            if not is_admin:
                if enr.section_id not in ct_section_ids:
                    raise ValidationError(
                        f'Only the assigned Class Teacher can edit {schedule.subject.name} marks for {enr.student.full_name} ({enr.section.name}) in the spreadsheet matrix.'
                    )

            sec_status = pub_status_by_section.get(str(enr.section_id), SectionPublicationStatus.IN_PROGRESS)
            if sec_status == SectionPublicationStatus.PUBLISHED:
                raise ValidationError(f'Section {enr.section.name} is already PUBLISHED. Unpublish the class before editing marks.')
            if not is_admin and sec_status == SectionPublicationStatus.READY:
                raise ValidationError(f'Section {enr.section.name} is marked Done (READY). Revert Done before editing marks.')

            is_absent = bool(entry.get('is_absent', False))
            theory_dec, prac_dec = _validate_mark_values(
                schedule=schedule,
                is_absent=is_absent,
                theory=entry.get('theory_marks_obtained'),
                practical=entry.get('practical_marks_obtained'),
            )

            existing = StudentMark.objects.select_for_update().filter(
                exam=exam, student_id=sid, subject_id=sub_id
            ).first()

            if existing:
                existing.theory_marks_obtained = theory_dec
                existing.practical_marks_obtained = prac_dec
                existing.is_absent = is_absent
                existing.last_edited_by = user
                existing.last_edited_at = timezone.now()
                existing.save()
            else:
                StudentMark.objects.create(
                    exam=exam,
                    student_id=sid,
                    subject_id=sub_id,
                    class_obj=class_obj,
                    theory_marks_obtained=theory_dec,
                    practical_marks_obtained=prac_dec,
                    is_absent=is_absent,
                    entered_by=user,
                )
            saved_count += 1

        _log(
            user,
            ActionChoices.MARKS_ENTERED,
            'Exam',
            exam.id,
            f"Saved {saved_count} matrix mark(s) in {class_obj} ({exam.name}).",
            metadata={'saved_count': saved_count, 'class_id': str(class_obj.id)},
        )

    return {'saved_count': saved_count}


def admin_correct_mark(*, exam: Exam, mark: StudentMark, data: dict, reason: str, user) -> StudentMark:
    clean_reason = (reason or '').strip()
    if not clean_reason:
        raise ValidationError({'reason': 'Correction reason is required.'})
    if mark.exam_id != exam.id:
        raise ValidationError('Mark does not belong to this exam.')
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot correct marks on a cancelled exam.')

    enr = StudentEnrolment.objects.filter(
        student=mark.student,
        academic_year=exam.academic_year,
        academic_class=mark.class_obj,
    ).first()
    if enr:
        pub = ExamSectionPublication.objects.filter(exam=exam, section=enr.section).first()
        if pub and pub.status == SectionPublicationStatus.PUBLISHED:
            raise ValidationError('Cannot correct marks while the section is PUBLISHED. Unpublish the class first.')

    schedule = ExamSubjectSchedule.objects.filter(exam=exam, class_obj=mark.class_obj, subject=mark.subject).first()
    if not schedule:
        raise ValidationError('Schedule not found for this mark.')

    is_absent = bool(data.get('is_absent', mark.is_absent))
    theory_dec, prac_dec = _validate_mark_values(
        schedule=schedule,
        is_absent=is_absent,
        theory=data.get('theory_marks_obtained'),
        practical=data.get('practical_marks_obtained'),
    )
    with transaction.atomic():
        locked = StudentMark.objects.select_for_update().get(pk=mark.pk)
        locked.is_absent = is_absent
        locked.theory_marks_obtained = theory_dec
        locked.practical_marks_obtained = prac_dec
        locked.last_edited_by = user
        locked.last_edited_at = timezone.now()
        locked.save()

    _log(
        user,
        ActionChoices.MARKS_CORRECTED_BY_ADMIN,
        'StudentMark',
        locked.id,
        f"Admin corrected marks for {locked.student.full_name} in {locked.subject.name}. Reason: {clean_reason}",
        metadata={'reason': clean_reason, 'student_id': str(locked.student_id), 'subject_id': str(locked.subject_id)},
    )
    return locked


# ==============================================================================
# Done Gate, Class State, Publish / Unpublish & Report Cards
# ==============================================================================

def compute_class_state(exam: Exam, class_obj: AcademicClass) -> dict:
    sections = list(class_obj.sections.all().order_by('name'))
    pubs = {
        p.section_id: p
        for p in ExamSectionPublication.objects.filter(exam=exam, class_obj=class_obj).select_related(
            'section', 'marked_done_by', 'published_by', 'unpublished_by'
        )
    }
    section_rows = []
    statuses = []
    for sec in sections:
        pub = pubs.get(sec.id)
        st = pub.status if pub else SectionPublicationStatus.IN_PROGRESS
        statuses.append(st)
        section_rows.append({
            'section_id': str(sec.id),
            'section_name': sec.name,
            'status': st,
            'marked_done_by': pub.marked_done_by.get_full_name() or pub.marked_done_by.username if (pub and pub.marked_done_by) else None,
            'marked_done_at': pub.marked_done_at if pub else None,
            'published_at': pub.published_at if pub else None,
            'unpublish_reason': pub.unpublish_reason if pub else '',
        })

    if not statuses:
        class_state = 'DRAFT'
    elif all(s == SectionPublicationStatus.PUBLISHED for s in statuses):
        class_state = 'PUBLISHED'
    elif any(s == SectionPublicationStatus.PUBLISHED for s in statuses):
        class_state = 'PARTIAL'
    elif all(s == SectionPublicationStatus.READY for s in statuses):
        class_state = 'READY'
    else:
        class_state = 'DRAFT'

    can_publish = bool(statuses) and all(s == SectionPublicationStatus.READY for s in statuses)
    can_unpublish = any(s == SectionPublicationStatus.PUBLISHED for s in statuses)

    return {
        'class_id': str(class_obj.id),
        'class_name': class_obj.class_grade.name,
        'class_state': class_state,
        'can_publish': can_publish,
        'can_unpublish': can_unpublish,
        'sections': section_rows,
    }


def check_section_marks_completeness(exam: Exam, section: Section) -> list[dict]:
    """Return list of missing {student_id, student_name, admission_number, missing_subjects[]}."""
    schedules = list(ExamSubjectSchedule.objects.filter(exam=exam, class_obj=section.academic_class).select_related('subject'))
    if not schedules:
        raise ValidationError('No subject schedules are defined for this class in this exam.')

    enrolments = list(
        StudentEnrolment.objects.filter(
            academic_year=exam.academic_year,
            section=section,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).select_related('student').order_by('roll_number', 'student__first_name')
    )
    existing_pairs = set(
        StudentMark.objects.filter(
            exam=exam,
            class_obj=section.academic_class,
            student_id__in=[e.student_id for e in enrolments],
        ).values_list('student_id', 'subject_id')
    )

    missing = []
    for enr in enrolments:
        missing_subs = [s.subject.name for s in schedules if (enr.student_id, s.subject_id) not in existing_pairs]
        if missing_subs:
            missing.append({
                'student_id': str(enr.student_id),
                'student_name': enr.student.full_name,
                'admission_number': enr.student.admission_number,
                'missing_subjects': missing_subs,
            })
    return missing


def mark_section_done(*, exam: Exam, section: Section, user, on_behalf: bool = False, reason: str = '') -> ExamSectionPublication:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot mark Done for a cancelled exam.')
    if on_behalf and not (reason or '').strip():
        raise ValidationError({'reason': 'Reason is required when marking Done on behalf of a class teacher.'})

    missing = check_section_marks_completeness(exam, section)
    if missing:
        summary = '; '.join(f"{m['student_name']} ({', '.join(m['missing_subjects'])})" for m in missing[:5])
        if len(missing) > 5:
            summary += f" and {len(missing) - 5} more"
        raise ValidationError({
            'detail': f'Cannot mark section Done. Missing marks for: {summary}',
            'missing': missing,
        })

    with transaction.atomic():
        pub, _ = ExamSectionPublication.objects.select_for_update().get_or_create(
            exam=exam,
            section=section,
            defaults={'class_obj': section.academic_class, 'status': SectionPublicationStatus.IN_PROGRESS},
        )
        if pub.status == SectionPublicationStatus.PUBLISHED:
            raise ValidationError('Section is already PUBLISHED.')
        pub.status = SectionPublicationStatus.READY
        pub.marked_done_by = user
        pub.marked_done_at = timezone.now()
        pub.save()

    action = ActionChoices.SECTION_MARKED_DONE_ON_BEHALF if on_behalf else ActionChoices.SECTION_MARKED_DONE
    desc = f"Marked {section} Done for '{exam.name}'." + (f" Reason: {reason.strip()}" if on_behalf else "")
    _log(user, action, 'ExamSectionPublication', pub.id, desc, metadata={'reason': reason.strip()} if on_behalf else {})
    return pub


def revert_section_done(*, exam: Exam, section: Section, user, on_behalf: bool = False, reason: str = '') -> ExamSectionPublication:
    if on_behalf and not (reason or '').strip():
        raise ValidationError({'reason': 'Reason is required when reverting Done on behalf of a class teacher.'})

    with transaction.atomic():
        pub = ExamSectionPublication.objects.select_for_update().filter(exam=exam, section=section).first()
        if not pub:
            raise ValidationError('Section publication record not found.')
        if pub.status == SectionPublicationStatus.PUBLISHED:
            raise ValidationError('Cannot revert Done after section is PUBLISHED. Unpublish the class first.')
        if pub.status != SectionPublicationStatus.READY:
            raise ValidationError('Section is not in READY state.')
        pub.status = SectionPublicationStatus.IN_PROGRESS
        pub.save(update_fields=['status'])

    action = ActionChoices.SECTION_REVERTED_DONE_ON_BEHALF if on_behalf else ActionChoices.SECTION_REVERTED_DONE
    desc = f"Reverted {section} to IN_PROGRESS for '{exam.name}'." + (f" Reason: {reason.strip()}" if on_behalf else "")
    _log(user, action, 'ExamSectionPublication', pub.id, desc, metadata={'reason': reason.strip()} if on_behalf else {})
    return pub


def compute_section_results(*, exam: Exam, section: Section) -> list[dict]:
    """
    Lazily compute subject-wise & overall totals, percentage, grade, pass/fail, and per-section rank
    for all active students in `section`.
    """
    schedules = list(
        ExamSubjectSchedule.objects.filter(exam=exam, class_obj=section.academic_class)
        .select_related('subject')
        .order_by('order', 'exam_date', 'subject__name')
    )
    enrolments = list(
        StudentEnrolment.objects.filter(
            academic_year=exam.academic_year,
            section=section,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).select_related('student').order_by('roll_number', 'student__first_name')
    )
    marks_qs = StudentMark.objects.filter(
        exam=exam,
        class_obj=section.academic_class,
        student_id__in=[e.student_id for e in enrolments],
    )
    marks_map = {(m.student_id, m.subject_id): m for m in marks_qs}

    scheme = GradeScheme.objects.filter(
        academic_year=exam.academic_year,
        class_obj=section.academic_class,
        is_active=True,
    ).prefetch_related('entries').first()
    entries = list(scheme.entries.all()) if scheme else []
    show_grades = scheme.show_grades if scheme else True
    show_percentage = scheme.show_percentage if scheme else True

    student_results = []
    for enr in enrolments:
        subject_rows = []
        total_max = Decimal('0')
        total_obtained = Decimal('0')
        overall_passed = True

        for sch in schedules:
            mark = marks_map.get((enr.student_id, sch.subject_id))
            sub_max = Decimal(sch.total_max_marks)
            if mark is None or mark.is_absent:
                sub_obtained_disp = 'AB'
                sub_obtained_num = Decimal('0')
                sub_passed = False
                sub_pct = Decimal('0.00')
                sub_grade = 'AB'
            else:
                th = mark.theory_marks_obtained or Decimal('0')
                pr = mark.practical_marks_obtained or Decimal('0')
                sub_obtained_num = th + pr
                sub_obtained_disp = f"{sub_obtained_num:g}"
                sub_passed = th >= Decimal(sch.theory_pass_marks)
                if sch.practical_max_marks is not None:
                    sub_passed = sub_passed and (pr >= Decimal(sch.practical_pass_marks))
                sub_pct = ((sub_obtained_num / sub_max) * Decimal('100')).quantize(Decimal('0.01')) if sub_max > 0 else Decimal('0.00')
                sub_grade, _ = lookup_grade(sub_pct, entries)

            if not sub_passed:
                overall_passed = False

            if sch.is_counting:
                total_max += sub_max
                total_obtained += sub_obtained_num

            subject_rows.append({
                'subject_id': str(sch.subject_id),
                'subject_name': sch.subject.name,
                'subject_code': sch.subject.code,
                'is_counting': sch.is_counting,
                'theory_max': sch.theory_max_marks,
                'practical_max': sch.practical_max_marks,
                'max_marks': int(sub_max),
                'theory_obtained': None if (not mark or mark.is_absent) else float(mark.theory_marks_obtained or 0),
                'practical_obtained': None if (not mark or mark.is_absent or mark.practical_marks_obtained is None) else float(mark.practical_marks_obtained),
                'obtained_display': sub_obtained_disp,
                'obtained_numeric': float(sub_obtained_num),
                'grade': sub_grade,
                'passed': sub_passed,
                'is_absent': bool(not mark or mark.is_absent),
            })

        percentage = ((total_obtained / total_max) * Decimal('100')).quantize(Decimal('0.01')) if total_max > 0 else Decimal('0.00')
        overall_grade, overall_grade_label = lookup_grade(percentage, entries)

        student_results.append({
            'student': enr.student,
            'enrolment': enr,
            'subjects': subject_rows,
            'total_max': int(total_max),
            'total_obtained': float(total_obtained),
            'percentage': float(percentage),
            'percentage_dec': percentage,
            'overall_grade': overall_grade,
            'overall_grade_label': overall_grade_label,
            'passed': overall_passed,
            'result_label': 'PASS' if overall_passed else 'FAIL',
            'show_grades': show_grades,
            'show_percentage': show_percentage,
        })

    # Compute per-section rank across ALL students (including failed), ordered by percentage desc
    sorted_by_pct = sorted(student_results, key=lambda r: r['percentage_dec'], reverse=True)
    last_pct = None
    last_rank = 0
    for idx, item in enumerate(sorted_by_pct, start=1):
        if last_pct is None or item['percentage_dec'] != last_pct:
            last_rank = idx
            last_pct = item['percentage_dec']
        item['rank'] = last_rank

    return student_results


def render_report_card_html(*, exam: Exam, section: Section, result_row: dict) -> str:
    school = SchoolProfile.objects.first()
    school_name = school.name if school else 'School ERP Institution'
    school_address = school.address if school else ''
    school_contact = school.contact_number if school else ''
    student = result_row['student']
    enr = result_row['enrolment']

    rows_html = ''
    for sub in result_row['subjects']:
        note = ' <span style="color:#64748b;font-size:10px;">(Non-counting)</span>' if not sub['is_counting'] else ''
        status_txt = 'PASS' if sub['passed'] else 'FAIL'
        status_color = '#15803d' if sub['passed'] else '#b91c1c'
        grade_cell = f"<td style='text-align:center;'>{sub['grade']}</td>" if result_row['show_grades'] else ''
        rows_html += (
            f"<tr>"
            f"<td>{sub['subject_name']}{note}</td>"
            f"<td style='text-align:center;'>{sub['max_marks']}</td>"
            f"<td style='text-align:center;font-weight:bold;'>{sub['obtained_display']}</td>"
            f"{grade_cell}"
            f"<td style='text-align:center;color:{status_color};font-weight:bold;'>{status_txt}</td>"
            f"</tr>"
        )

    grade_header = "<th style='text-align:center;'>Grade</th>" if result_row['show_grades'] else ''
    pct_cell = f"<td><strong>Percentage:</strong> {result_row['percentage']:.2f}%</td>" if result_row['show_percentage'] else ''
    grade_footer = f"<td><strong>Overall Grade:</strong> {result_row['overall_grade']} ({result_row['overall_grade_label']})</td>" if result_row['show_grades'] else ''
    res_color = '#15803d' if result_row['passed'] else '#b91c1c'

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  @page {{ size: A4; margin: 18mm; }}
  body {{ font-family: Helvetica, Arial, sans-serif; color: #0f172a; font-size: 12px; }}
  .header {{ text-align: center; border-bottom: 2px solid #1e293b; padding-bottom: 10px; margin-bottom: 14px; }}
  .header h1 {{ margin: 0; font-size: 20px; text-transform: uppercase; letter-spacing: 0.5px; }}
  .header p {{ margin: 3px 0; color: #475569; font-size: 11px; }}
  .title {{ text-align: center; font-size: 14px; font-weight: bold; margin: 10px 0; text-transform: uppercase; background: #f1f5f9; padding: 6px; }}
  .meta-table {{ width: 100%; border-collapse: collapse; margin-bottom: 14px; }}
  .meta-table td {{ padding: 4px 6px; font-size: 11px; }}
  .marks-table {{ width: 100%; border-collapse: collapse; margin-bottom: 16px; }}
  .marks-table th, .marks-table td {{ border: 1px solid #cbd5e1; padding: 7px 8px; font-size: 11px; }}
  .marks-table th {{ background-color: #1e293b; color: #ffffff; text-align: left; }}
  .summary-table {{ width: 100%; border-collapse: collapse; margin-bottom: 28px; background: #f8fafc; }}
  .summary-table td {{ border: 1px solid #cbd5e1; padding: 8px; font-size: 11px; }}
  .signatures {{ width: 100%; margin-top: 40px; border-collapse: collapse; }}
  .signatures td {{ width: 33%; text-align: center; padding-top: 30px; font-size: 11px; }}
  .sig-line {{ border-top: 1px solid #334155; width: 75%; margin: 0 auto 4px auto; }}
</style>
</head>
<body>
  <div class="header">
    <h1>{school_name}</h1>
    <p>{school_address}</p>
    <p>{school_contact}</p>
  </div>
  <div class="title">Report Card — {exam.name} ({exam.academic_year.name})</div>
  <table class="meta-table">
    <tr>
      <td><strong>Student Name:</strong> {student.full_name}</td>
      <td><strong>Admission No:</strong> {student.admission_number}</td>
    </tr>
    <tr>
      <td><strong>Class &amp; Section:</strong> {section.academic_class.class_grade.name} - {section.name}</td>
      <td><strong>Roll Number:</strong> {enr.roll_number or 'N/A'}</td>
    </tr>
  </table>
  <table class="marks-table">
    <thead>
      <tr>
        <th>Subject</th>
        <th style="text-align:center;">Max Marks</th>
        <th style="text-align:center;">Obtained</th>
        {grade_header}
        <th style="text-align:center;">Result</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>
  <table class="summary-table">
    <tr>
      <td><strong>Total Marks:</strong> {result_row['total_obtained']:g} / {result_row['total_max']}</td>
      {pct_cell}
      {grade_footer}
    </tr>
    <tr>
      <td><strong>Section Rank:</strong> #{result_row['rank']}</td>
      <td colspan="2"><strong>Final Result:</strong> <span style="color:{res_color};font-weight:bold;">{result_row['result_label']}</span></td>
    </tr>
  </table>
  <table class="signatures">
    <tr>
      <td><div class="sig-line"></div>Class Teacher</td>
      <td><div class="sig-line"></div>Controller of Examinations</td>
      <td><div class="sig-line"></div>Principal</td>
    </tr>
  </table>
</body>
</html>"""


def publish_class_exam(*, exam: Exam, class_obj: AcademicClass, user) -> dict:
    if exam.status == ExamStatus.CANCELLED:
        raise ValidationError('Cannot publish a cancelled exam.')

    sections = list(class_obj.sections.all())
    if not sections:
        raise ValidationError('No sections exist for this class.')

    with transaction.atomic():
        pubs = []
        not_ready = []
        for sec in sections:
            pub, _ = ExamSectionPublication.objects.select_for_update().get_or_create(
                exam=exam,
                section=sec,
                defaults={'class_obj': class_obj, 'status': SectionPublicationStatus.IN_PROGRESS},
            )
            if pub.status != SectionPublicationStatus.READY:
                not_ready.append(f"{sec.name} ({pub.status})")
            pubs.append((sec, pub))

        if not_ready:
            raise ValidationError(f"All sections must be READY before publishing. Pending: {', '.join(not_ready)}")

        now = timezone.now()
        cards_generated = 0
        for sec, pub in pubs:
            pub.status = SectionPublicationStatus.PUBLISHED
            pub.published_by = user
            pub.published_at = now
            pub.save()

            section_results = compute_section_results(exam=exam, section=sec)
            for res in section_results:
                html_snapshot = render_report_card_html(exam=exam, section=sec, result_row=res)
                ReportCard.objects.update_or_create(
                    exam=exam,
                    student=res['student'],
                    defaults={
                        'section_publication': pub,
                        'rendered_html': html_snapshot,
                    },
                )
                cards_generated += 1

        _log(
            user,
            ActionChoices.CLASS_PUBLISHED,
            'AcademicClass',
            class_obj.id,
            f"Published results for {class_obj.class_grade.name} in '{exam.name}' ({len(pubs)} sections).",
            metadata={'exam_id': str(exam.id), 'sections_count': len(pubs)},
        )
        _log(
            user,
            ActionChoices.REPORT_CARD_GENERATED,
            'AcademicClass',
            class_obj.id,
            f"Generated {cards_generated} report card snapshot(s) for {class_obj.class_grade.name} in '{exam.name}'.",
            metadata={'exam_id': str(exam.id), 'cards_generated': cards_generated},
        )

    return {'published_sections': len(pubs), 'report_cards_generated': cards_generated}


def unpublish_class_exam(*, exam: Exam, class_obj: AcademicClass, user, reason: str) -> dict:
    clean_reason = (reason or '').strip()
    if not clean_reason:
        raise ValidationError({'reason': 'An unpublish reason is required.'})

    with transaction.atomic():
        pubs = list(
            ExamSectionPublication.objects.select_for_update().filter(
                exam=exam, class_obj=class_obj, status=SectionPublicationStatus.PUBLISHED
            )
        )
        if not pubs:
            raise ValidationError('No published sections found for this class.')

        now = timezone.now()
        for pub in pubs:
            pub.status = SectionPublicationStatus.READY
            pub.unpublished_by = user
            pub.unpublished_at = now
            pub.unpublish_reason = clean_reason
            pub.save()

        _log(
            user,
            ActionChoices.CLASS_UNPUBLISHED,
            'AcademicClass',
            class_obj.id,
            f"Unpublished results for {class_obj.class_grade.name} in '{exam.name}'. Reason: {clean_reason}",
            metadata={'exam_id': str(exam.id), 'reason': clean_reason, 'sections_count': len(pubs)},
        )

    return {'unpublished_sections': len(pubs)}
