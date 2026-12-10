import csv
import io
from collections import Counter
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404

from academics.models import AcademicClass, Section
from activity_logs.models import ActivityLog, ActionChoices, ModuleChoices
from students.models import Student, StudentEnrolment

from .models import Exam, ExamSectionPublication, ExamSubjectSchedule, ReportCard, SectionPublicationStatus
from .services import compute_section_results


def rows_to_csv(rows: list[dict]) -> str:
    if not rows:
        return ''
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def _get_exam_and_sections(params):
    exam_id = params.get('exam_id')
    class_id = params.get('class_id')
    section_id = params.get('section_id')
    if not exam_id:
        raise ValidationError({'exam_id': 'exam_id query parameter is required.'})
    exam = get_object_or_404(Exam, id=exam_id)
    sections_qs = Section.objects.filter(academic_class__academic_year=exam.academic_year).select_related('academic_class__class_grade')
    if class_id:
        sections_qs = sections_qs.filter(academic_class_id=class_id)
    if section_id:
        sections_qs = sections_qs.filter(id=section_id)
    return exam, list(sections_qs.order_by('academic_class__class_grade__display_order', 'name'))


def report_class_result_sheet(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    rows = []
    for sec in sections:
        for res in compute_section_results(exam=exam, section=sec):
            rows.append({
                'student_id': str(res['student'].id),
                'admission_number': res['student'].admission_number,
                'student_name': res['student'].full_name,
                'class_name': sec.academic_class.class_grade.name,
                'section_name': sec.name,
                'roll_number': res['enrolment'].roll_number or '',
                'total_obtained': res['total_obtained'],
                'total_max': res['total_max'],
                'percentage': res['percentage'],
                'grade': res['overall_grade'],
                'rank': res['rank'],
                'result': res['result_label'],
            })
    return {'exam_name': exam.name, 'rows': rows}


def report_subject_performance(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    agg = {}
    for sec in sections:
        for res in compute_section_results(exam=exam, section=sec):
            for sub in res['subjects']:
                key = (sec.academic_class.class_grade.name, sub['subject_code'], sub['subject_name'])
                bucket = agg.setdefault(key, {'scores': [], 'appeared': 0, 'absent': 0, 'passed': 0, 'max': sub['max_marks']})
                if sub['is_absent']:
                    bucket['absent'] += 1
                else:
                    bucket['appeared'] += 1
                    bucket['scores'].append(sub['obtained_numeric'])
                    if sub['passed']:
                        bucket['passed'] += 1

    rows = []
    for (cls_name, code, sname), b in sorted(agg.items()):
        scores = b['scores']
        avg = round(sum(scores) / len(scores), 2) if scores else 0.0
        pass_pct = round((b['passed'] / b['appeared']) * 100, 2) if b['appeared'] else 0.0
        rows.append({
            'class_name': cls_name,
            'subject_code': code,
            'subject_name': sname,
            'max_marks': b['max'],
            'appeared': b['appeared'],
            'absent': b['absent'],
            'passed': b['passed'],
            'pass_percentage': pass_pct,
            'average_marks': avg,
            'highest_marks': max(scores) if scores else 0,
            'lowest_marks': min(scores) if scores else 0,
        })
    return {'exam_name': exam.name, 'rows': rows}


def report_grade_distribution(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    counts = Counter()
    labels = {}
    for sec in sections:
        for res in compute_section_results(exam=exam, section=sec):
            g = res['overall_grade']
            counts[g] += 1
            labels[g] = res['overall_grade_label']
    rows = [{'grade': g, 'description': labels.get(g, ''), 'student_count': cnt} for g, cnt in counts.items()]
    return {'exam_name': exam.name, 'rows': rows}


def report_failed_students(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    rows = []
    for sec in sections:
        for res in compute_section_results(exam=exam, section=sec):
            if not res['passed']:
                failed_subs = [
                    f"{s['subject_name']} ({s['obtained_display']}/{s['max_marks']})"
                    for s in res['subjects'] if not s['passed']
                ]
                rows.append({
                    'admission_number': res['student'].admission_number,
                    'student_name': res['student'].full_name,
                    'class_name': sec.academic_class.class_grade.name,
                    'section_name': sec.name,
                    'percentage': res['percentage'],
                    'failed_subjects': ', '.join(failed_subs),
                })
    return {'exam_name': exam.name, 'rows': rows}


def report_top_rankers(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    top_n = int(params.get('limit', 3))
    rows = []
    for sec in sections:
        results = [r for r in compute_section_results(exam=exam, section=sec) if r['rank'] <= top_n]
        results.sort(key=lambda r: r['rank'])
        for res in results:
            rows.append({
                'class_name': sec.academic_class.class_grade.name,
                'section_name': sec.name,
                'rank': res['rank'],
                'admission_number': res['student'].admission_number,
                'student_name': res['student'].full_name,
                'total_obtained': res['total_obtained'],
                'total_max': res['total_max'],
                'percentage': res['percentage'],
                'grade': res['overall_grade'],
                'result': res['result_label'],
            })
    return {'exam_name': exam.name, 'rows': rows}


def report_publishing_log(params) -> dict:
    qs = ActivityLog.objects.filter(
        module=ModuleChoices.EXAMS,
        action__in=[
            ActionChoices.SECTION_MARKED_DONE,
            ActionChoices.SECTION_REVERTED_DONE,
            ActionChoices.SECTION_MARKED_DONE_ON_BEHALF,
            ActionChoices.SECTION_REVERTED_DONE_ON_BEHALF,
            ActionChoices.CLASS_PUBLISHED,
            ActionChoices.CLASS_UNPUBLISHED,
        ],
    ).order_by('-created_at')[:200]
    rows = [
        {
            'timestamp': log.created_at.isoformat(),
            'action': log.action,
            'actor': log.actor_name or log.actor_username or 'System',
            'description': log.description,
        }
        for log in qs
    ]
    return {'rows': rows}


def report_report_card_register(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    pubs = {
        p.section_id: p
        for p in ExamSectionPublication.objects.filter(exam=exam, section__in=sections)
    }
    cards = {
        c.student_id: c
        for c in ReportCard.objects.filter(exam=exam)
    }
    rows = []
    for sec in sections:
        pub = pubs.get(sec.id)
        for res in compute_section_results(exam=exam, section=sec):
            card = cards.get(res['student'].id)
            rows.append({
                'admission_number': res['student'].admission_number,
                'student_name': res['student'].full_name,
                'class_name': sec.academic_class.class_grade.name,
                'section_name': sec.name,
                'publication_status': pub.status if pub else SectionPublicationStatus.IN_PROGRESS,
                'report_card_generated': bool(card),
                'generated_at': card.generated_at.isoformat() if card else None,
                'percentage': res['percentage'],
                'result': res['result_label'],
            })
    return {'exam_name': exam.name, 'rows': rows}


def report_student_report_card_history(student_id) -> dict:
    student = get_object_or_404(Student, id=student_id)
    cards = ReportCard.objects.filter(student=student).select_related(
        'exam__academic_year',
        'exam__exam_type',
        'section_publication__section',
        'section_publication__class_obj__class_grade',
    ).order_by('-exam__academic_year__start_date', '-exam__start_date')

    rows = []
    for card in cards:
        rows.append({
            'report_card_id': str(card.id),
            'exam_id': str(card.exam_id),
            'exam_name': card.exam.name,
            'exam_type': card.exam.exam_type.name,
            'academic_year': card.exam.academic_year.name,
            'class_name': card.section_publication.class_obj.class_grade.name,
            'section_name': card.section_publication.section.name,
            'publication_status': card.section_publication.status,
            'generated_at': card.generated_at.isoformat(),
        })
    return {
        'student_id': str(student.id),
        'student_name': student.full_name,
        'admission_number': student.admission_number,
        'rows': rows,
    }


def report_subject_class_performance(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    subject_id = params.get('subject_id')
    if not subject_id:
        raise ValidationError({'subject_id': 'subject_id query parameter is required.'})

    rows = []
    scores = []
    appeared = 0
    absent = 0
    passed = 0
    subject_label = ''
    class_label = ''

    for sec in sections:
        class_label = sec.academic_class.class_grade.name
        for res in compute_section_results(exam=exam, section=sec):
            sub = next((s for s in res['subjects'] if s['subject_id'] == str(subject_id)), None)
            if not sub:
                continue
            subject_label = f"{sub['subject_name']} ({sub['subject_code']})"
            if sub['is_absent']:
                absent += 1
                sub_status = 'AB'
            else:
                appeared += 1
                scores.append(sub['obtained_numeric'])
                if sub['passed']:
                    passed += 1
                sub_status = 'PASS' if sub['passed'] else 'FAIL'

            sub_pct = round((sub['obtained_numeric'] / sub['max_marks']) * 100, 2) if sub['max_marks'] else 0.0
            rows.append({
                'roll_number': res['enrolment'].roll_number or '',
                'student_name': res['student'].full_name,
                'section_name': sec.name,
                'theory_marks': sub['theory_obtained'] if sub['theory_obtained'] is not None else 'AB',
                'practical_marks': (
                    '—' if sub['practical_max'] is None
                    else (sub['practical_obtained'] if sub['practical_obtained'] is not None else 'AB')
                ),
                'obtained': sub['obtained_display'],
                'max_marks': sub['max_marks'],
                'percentage': sub_pct,
                'grade': sub['grade'],
                'status': sub_status,
            })

    summary = {
        'appeared': appeared,
        'absent': absent,
        'passed': passed,
        'pass_percentage': round((passed / appeared) * 100, 2) if appeared else 0.0,
        'average_marks': round(sum(scores) / len(scores), 2) if scores else 0.0,
        'highest_marks': max(scores) if scores else 0,
        'lowest_marks': min(scores) if scores else 0,
    }
    return {
        'exam_name': exam.name,
        'class_name': class_label,
        'subject_name': subject_label,
        'summary': summary,
        'rows': rows,
    }


def report_detailed_class_result_sheet(params) -> dict:
    exam, sections = _get_exam_and_sections(params)
    rows = []
    subject_cols = []
    seen_subjects = set()

    for sec in sections:
        for res in compute_section_results(exam=exam, section=sec):
            for sub in res['subjects']:
                if sub['subject_code'] not in seen_subjects:
                    seen_subjects.add(sub['subject_code'])
                    subject_cols.append(sub['subject_code'])

            row = {
                'roll_number': res['enrolment'].roll_number or '',
                'student_name': res['student'].full_name,
                'section_name': sec.name,
            }
            sub_map = {s['subject_code']: s['obtained_display'] for s in res['subjects']}
            for code in subject_cols:
                row[code] = sub_map.get(code, '—')

            row['total_obtained'] = res['total_obtained']
            row['total_max'] = res['total_max']
            row['percentage'] = res['percentage']
            row['grade'] = res['overall_grade']
            row['rank'] = res['rank']
            row['result'] = res['result_label']
            rows.append(row)

    return {'exam_name': exam.name, 'rows': rows}
