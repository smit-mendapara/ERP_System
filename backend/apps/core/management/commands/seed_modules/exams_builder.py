"""
Step 10: Exams, subject schedules, marks, publications, and report cards.
Strictly implements locked decisions:
- Exams: 2 (Term 1 and Term 2)
- Term 1:
  - fully published for Classes 1-8 (all sections PUBLISHED)
  - fully in-progress for Classes 9-12 (all sections IN_PROGRESS)
  - Report cards (~300 for Term 1) with rendered HTML snapshots
  - Realism marks distribution: 20% >85%, 40% 65-85%, 30% 45-65%, 10% <45% (failures)
  - student.rohan has failing marks
  - student.ananya is top ranker
  - ~15 AB records across students
- Term 2:
  - 6 classes fully IN_PROGRESS
  - 4 classes partially done (some sections READY, some IN_PROGRESS)
  - 2 classes fully READY awaiting publish
"""
import datetime
import decimal
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction
from exams.models import SectionPublicationStatus
from exams.services import compute_section_results, render_report_card_html

User = get_user_model()

def seed_exams_and_results(context, staff_ctx, student_ctx, unique_gen, stdout):
    stdout.write("Seeding exams, subject schedules, student marks, section publications, and report cards...")
    rng = unique_gen.rng
    ay_curr = context['ay_curr']
    curr_classes = context['curr_classes']
    curr_sections = context['curr_sections']
    all_students = student_ctx['all_students']
    principal_user = User.objects.get(username="principal")
    teacher_user = User.objects.get(username="teacher.8a")

    ExamType = apps.get_model('exams', 'ExamType')
    Exam = apps.get_model('exams', 'Exam')
    ExamSubjectSchedule = apps.get_model('exams', 'ExamSubjectSchedule')
    StudentMark = apps.get_model('exams', 'StudentMark')
    ExamSectionPublication = apps.get_model('exams', 'ExamSectionPublication')
    ReportCard = apps.get_model('exams', 'ReportCard')
    ClassSubject = apps.get_model('academics', 'ClassSubject')
    StudentEnrolment = apps.get_model('students', 'StudentEnrolment')

    # Specific demo student pointers
    rohan_stu = student_ctx['rohan_stu']
    ananya_stu = student_ctx['ananya_stu']

    with transaction.atomic():
        # Get or create ExamType
        half_yearly_type = ExamType.objects.filter(code='half-yearly').first()
        if not half_yearly_type:
            half_yearly_type, _ = ExamType.objects.get_or_create(
                code='half-yearly',
                defaults={'name': 'Half-Yearly Examination', 'is_active': True, 'is_system': True, 'order': 2}
            )

        annual_type = ExamType.objects.filter(code='annual').first()
        if not annual_type:
            annual_type, _ = ExamType.objects.get_or_create(
                code='annual',
                defaults={'name': 'Annual Examination', 'is_active': True, 'is_system': True, 'order': 3}
            )

        # 1. Create 2 Exams (Term 1 and Term 2)
        exam_term1, _ = Exam.objects.get_or_create(
            academic_year=ay_curr,
            name="Term 1 Mid-Session Examination 2026",
            defaults={
                'exam_type': half_yearly_type,
                'start_date': datetime.date(2026, 9, 15),
                'end_date': datetime.date(2026, 9, 28),
                'status': 'SCHEDULED',
                'created_by': principal_user
            }
        )

        exam_term2, _ = Exam.objects.get_or_create(
            academic_year=ay_curr,
            name="Term 2 Final Examination 2027",
            defaults={
                'exam_type': annual_type,
                'start_date': datetime.date(2027, 3, 1),
                'end_date': datetime.date(2027, 3, 15),
                'status': 'SCHEDULED',
                'created_by': principal_user
            }
        )

        # 2. ExamSubjectSchedules (~140 schedules)
        # ClassSubjects are already linked. For each class, create schedules for both exams.
        schedules_t1 = []
        schedules_t2 = []

        for ac in curr_classes:
            g_num = ac.class_grade.display_order
            class_subs = list(ClassSubject.objects.filter(academic_class=ac, is_active=True).select_related('subject'))

            for cs_idx, cs in enumerate(class_subs):
                # Term 1 Schedule
                s1 = ExamSubjectSchedule(
                    exam=exam_term1,
                    class_obj=ac,
                    subject=cs.subject,
                    is_counting=(cs.subject.code not in ["ART", "PE"]),
                    theory_max_marks=80 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 100,
                    theory_pass_marks=27 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 33,
                    practical_max_marks=20 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 0,
                    practical_pass_marks=6 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 0,
                    exam_date=datetime.date(2026, 9, 15 + (cs_idx % 10)),
                    duration_minutes=180,
                    order=cs_idx + 1
                )
                schedules_t1.append(s1)

                # Term 2 Schedule
                s2 = ExamSubjectSchedule(
                    exam=exam_term2,
                    class_obj=ac,
                    subject=cs.subject,
                    is_counting=(cs.subject.code not in ["ART", "PE"]),
                    theory_max_marks=80 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 100,
                    theory_pass_marks=27 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 33,
                    practical_max_marks=20 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 0,
                    practical_pass_marks=6 if cs.subject.code in ["PHYS", "CHEM", "BIO", "COMP"] else 0,
                    exam_date=datetime.date(2027, 3, 1 + (cs_idx % 10)),
                    duration_minutes=180,
                    order=cs_idx + 1
                )
                schedules_t2.append(s2)

        ExamSubjectSchedule.objects.bulk_create(schedules_t1 + schedules_t2, batch_size=1000)
        stdout.write(f"  Created {len(schedules_t1)} schedules for Term 1, {len(schedules_t2)} for Term 2.")

        # 3. Student Marks for Term 1 (~1800 rows)
        # Distribution: 20% >85%, 40% 65-85%, 30% 45-65%, 10% <45% (failures)
        # Exactly ~15 AB records
        # Special cases:
        # ananya_stu: Top ranker (>90% in all subjects)
        # rohan_stu: Has a failing subject (<33% in Maths/Science)

        active_enrolments = list(
            StudentEnrolment.objects.filter(
                academic_year=ay_curr,
                status=StudentEnrolment.EnrolmentStatus.ACTIVE
            ).select_related('student', 'academic_class', 'section')
        )

        persisted_schedules_t1 = list(ExamSubjectSchedule.objects.filter(exam=exam_term1).select_related('subject', 'class_obj'))
        sched_map = {} # class_id -> list of schedules
        for sch in persisted_schedules_t1:
            sched_map.setdefault(sch.class_obj_id, []).append(sch)

        marks_to_create = []
        ab_count = 0
        now_dt = datetime.datetime(2026, 10, 5, 14, 0, tzinfo=datetime.timezone.utc)

        for enr in active_enrolments:
            stu = enr.student
            ac_schedules = sched_map.get(enr.academic_class_id, [])

            # Determine performance tier for student
            is_ananya = (ananya_stu and stu.id == ananya_stu.id)
            is_rohan = (rohan_stu and stu.id == rohan_stu.id)

            stu_rand = stu.id.int % 100
            if is_ananya or stu_rand < 20:
                tier = 'TOP' # 86-98%
            elif stu_rand < 60:
                tier = 'UPPER_MID' # 66-85%
            elif stu_rand < 90:
                tier = 'LOWER_MID' # 46-65%
            else:
                tier = 'FAILING' # 25-44%

            for sch in ac_schedules:
                is_ab = False
                if ab_count < 15 and (sch.id.int + stu.id.int) % 113 == 0 and not is_ananya and not is_rohan:
                    is_ab = True
                    ab_count += 1

                if is_ab:
                    th_obt = decimal.Decimal('0.00')
                    pr_obt = decimal.Decimal('0.00')
                else:
                    # Specific demo adjustments
                    if is_ananya:
                        pct = rng.uniform(0.90, 0.98)
                    elif is_rohan and sch.subject.code in ['MATH', 'SCI']:
                        pct = rng.uniform(0.20, 0.30) # Failing
                    elif is_rohan:
                        pct = rng.uniform(0.55, 0.70)
                    else:
                        if tier == 'TOP':
                            pct = rng.uniform(0.86, 0.98)
                        elif tier == 'UPPER_MID':
                            pct = rng.uniform(0.66, 0.85)
                        elif tier == 'LOWER_MID':
                            pct = rng.uniform(0.46, 0.65)
                        else:
                            pct = rng.uniform(0.25, 0.44)

                    th_max = sch.theory_max_marks
                    pr_max = sch.practical_max_marks

                    th_obt = decimal.Decimal(str(round(th_max * pct, 1)))
                    pr_obt = decimal.Decimal(str(round(pr_max * pct, 1))) if pr_max > 0 else decimal.Decimal('0.00')

                mark = StudentMark(
                    exam=exam_term1,
                    student=stu,
                    subject=sch.subject,
                    class_obj=enr.academic_class,
                    theory_marks_obtained=th_obt,
                    practical_marks_obtained=pr_obt,
                    is_absent=is_ab,
                    entered_by=teacher_user,
                    entered_at=now_dt
                )
                marks_to_create.append(mark)

        StudentMark.objects.bulk_create(marks_to_create, batch_size=1000)
        stdout.write(f"  Inserted {len(marks_to_create)} marks records for Term 1 (with {ab_count} absent records).")

        # 4. Publications & Report Cards for Term 1
        # Spec:
        # Classes 1-8 (display_order 1 to 8): all sections PUBLISHED (16 sections)
        # Classes 9-12 (display_order 9 to 12): all sections IN_PROGRESS (8 sections)
        # Report cards: ~300 for Term 1 (generated for published sections)
        pub_t1_objects = []
        report_cards_to_create = []

        pub_time = datetime.datetime(2026, 10, 10, 10, 0, tzinfo=datetime.timezone.utc)

        for sec in curr_sections:
            ac = sec.academic_class
            g_num = ac.class_grade.display_order

            if g_num <= 8:
                status = SectionPublicationStatus.PUBLISHED
                pub = ExamSectionPublication.objects.create(
                    exam=exam_term1,
                    section=sec,
                    class_obj=ac,
                    status=status,
                    marked_done_by=principal_user,
                    marked_done_at=pub_time,
                    published_by=principal_user,
                    published_at=pub_time
                )
                pub_t1_objects.append(pub)

                # Compute section results & generate HTML snapshots for report cards
                section_results = compute_section_results(exam=exam_term1, section=sec)
                for res in section_results:
                    html_snap = render_report_card_html(exam=exam_term1, section=sec, result_row=res)
                    report_cards_to_create.append(ReportCard(
                        exam=exam_term1,
                        student=res['student'],
                        section_publication=pub,
                        rendered_html=html_snap,
                        generated_at=pub_time
                    ))
            else:
                # Classes 9-12: fully IN_PROGRESS
                pub = ExamSectionPublication.objects.create(
                    exam=exam_term1,
                    section=sec,
                    class_obj=ac,
                    status=SectionPublicationStatus.IN_PROGRESS
                )
                pub_t1_objects.append(pub)

        ReportCard.objects.bulk_create(report_cards_to_create, batch_size=1000)
        stdout.write(f"  Generated {len(report_cards_to_create)} report card snapshots for Term 1 (Classes 1-8).")

        # 5. Section Publications for Term 2 (24 sections)
        # Spec locked decision:
        # 6 classes fully IN_PROGRESS (Classes 1-6 = 12 sections)
        # 4 classes partially done (Classes 7-10: Section A = READY, Section B = IN_PROGRESS)
        # 2 classes fully READY awaiting publish (Classes 11-12 = 4 sections READY)
        pub_t2_objects = []

        for sec in curr_sections:
            ac = sec.academic_class
            g_num = ac.class_grade.display_order

            if g_num <= 6:
                t2_status = SectionPublicationStatus.IN_PROGRESS
                done_by, done_at = None, None
            elif g_num <= 10:
                if sec.name == 'A':
                    t2_status = SectionPublicationStatus.READY
                    done_by, done_at = principal_user, pub_time
                else:
                    t2_status = SectionPublicationStatus.IN_PROGRESS
                    done_by, done_at = None, None
            else:
                # Classes 11 and 12
                t2_status = SectionPublicationStatus.READY
                done_by, done_at = principal_user, pub_time

            pub_t2_objects.append(ExamSectionPublication(
                exam=exam_term2,
                section=sec,
                class_obj=ac,
                status=t2_status,
                marked_done_by=done_by,
                marked_done_at=done_at
            ))

        ExamSectionPublication.objects.bulk_create(pub_t2_objects, batch_size=1000)
        stdout.write("Term 2 exam section publications created matching locked state specification.")
