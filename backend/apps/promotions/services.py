import uuid
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from academics.models import AcademicYear, AcademicClass, Section, ClassGrade
from academics.services import create_academic_year
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from school_settings.services import get_or_create_roll_number_config
from students.models import Student, StudentEnrolment
from students.services import create_student_enrolment
from .models import PromotionTransition, StudentPromotionDecision, PromotionDecisionHistory


# ==============================================================================
# 1. Academic Year Transition Setup Services
# ==============================================================================

@transaction.atomic
def ensure_destination_academic_classes(*, source_academic_year, destination_academic_year):
    """
    Ensure the destination academic year has all academic classes and sections
    corresponding to the source academic year (and active class grades),
    enabling students to be placed in target classes and sections during promotions.
    """
    source_classes = AcademicClass.objects.filter(
        academic_year=source_academic_year
    ).select_related('class_grade').prefetch_related('sections')

    existing_dest_classes = {
        ac.class_grade_id: ac for ac in AcademicClass.objects.filter(
            academic_year=destination_academic_year
        ).select_related('class_grade').prefetch_related('sections')
    }

    # 1. Ensure all source class grades exist in destination academic year
    for sc in source_classes:
        dest_class = existing_dest_classes.get(sc.class_grade_id)
        if not dest_class:
            dest_class = AcademicClass.objects.create(
                academic_year=destination_academic_year,
                class_grade=sc.class_grade
            )
            existing_dest_classes[sc.class_grade_id] = dest_class

        # Ensure sections exist for dest_class
        existing_sec_names = set(dest_class.sections.values_list('name', flat=True))
        src_sections = list(sc.sections.all())
        if src_sections:
            for s in src_sections:
                if s.name not in existing_sec_names:
                    Section.objects.create(academic_class=dest_class, name=s.name)
                    existing_sec_names.add(s.name)
        else:
            if not existing_sec_names:
                Section.objects.create(academic_class=dest_class, name='A')

    # 2. Also ensure any other active ClassGrades in the school are offered
    active_grades = ClassGrade.objects.filter(is_active=True).exclude(id__in=existing_dest_classes.keys())
    for g in active_grades:
        dest_class = AcademicClass.objects.create(
            academic_year=destination_academic_year,
            class_grade=g
        )
        Section.objects.create(academic_class=dest_class, name='A')


@transaction.atomic
def create_destination_academic_year(
    *,
    source_academic_year_id,
    name,
    start_date,
    end_date,
    user=None
) -> AcademicYear:
    """
    Create a new destination AcademicYear during promotion workflow setup.
    Guarantees that the new academic year remains INACTIVE upon creation.
    Validates chronological sequence against the source year.
    Provisions destination academic classes and sections based on source year.
    """
    source_year = AcademicYear.objects.get(id=source_academic_year_id)
    if end_date <= start_date:
        raise ValidationError({"end_date": "Academic year end date must be strictly after the start date."})

    if start_date <= source_year.start_date:
        raise ValidationError({
            "start_date": f"Destination academic year start date ({start_date}) must follow source year start date ({source_year.start_date})."
        })

    if AcademicYear.objects.filter(name__iexact=name.strip()).exists():
        raise ValidationError({"name": f"An academic year named '{name}' already exists."})

    # Always create as inactive (do not automatically activate)
    new_year = create_academic_year(
        name=name.strip(),
        start_date=start_date,
        end_date=end_date,
        is_active=False
    )

    # Provision classes and sections in destination year
    ensure_destination_academic_classes(
        source_academic_year=source_year,
        destination_academic_year=new_year
    )

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.PROMOTIONS,
        entity_type='AcademicYear',
        entity_id=str(new_year.id),
        entity_display=new_year.name,
        description=f"Created destination academic year '{new_year.name}' for promotion transition from '{source_year.name}'.",
        metadata={'source_year_id': str(source_year.id), 'destination_year_id': str(new_year.id)}
    )

    return new_year


@transaction.atomic
def get_or_create_promotion_transition(
    *,
    source_academic_year_id,
    destination_academic_year_id,
    user=None
) -> PromotionTransition:
    """
    Initialize or retrieve a promotion transition session between two academic years.
    Ensures classes/sections exist in destination year, and
    populates draft student promotion decision records for all active enrolments in the source year.
    """
    if str(source_academic_year_id) == str(destination_academic_year_id):
        raise ValidationError("Source and destination academic years must be different.")

    source_year = AcademicYear.objects.get(id=source_academic_year_id)
    destination_year = AcademicYear.objects.get(id=destination_academic_year_id)

    if destination_year.start_date <= source_year.start_date:
        raise ValidationError("Destination academic year must chronologically follow the source academic year.")

    transition, created = PromotionTransition.objects.select_for_update().get_or_create(
        source_academic_year=source_year,
        destination_academic_year=destination_year,
        defaults={'created_by': user, 'updated_by': user}
    )

    # Ensure destination academic classes and sections are provisioned
    ensure_destination_academic_classes(
        source_academic_year=source_year,
        destination_academic_year=destination_year
    )

    # Sync student decision records for all active source enrolments
    source_enrolments = StudentEnrolment.objects.select_related(
        'student', 'academic_class__class_grade', 'section'
    ).filter(
        academic_year=source_year,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    )

    existing_student_ids = set(
        StudentPromotionDecision.objects.filter(transition=transition).values_list('student_id', flat=True)
    )

    new_decisions = []
    for enr in source_enrolments:
        if enr.student_id not in existing_student_ids:
            new_decisions.append(
                StudentPromotionDecision(
                    transition=transition,
                    student=enr.student,
                    source_enrolment=enr,
                    decision=StudentPromotionDecision.DecisionChoices.PENDING,
                )
            )

    if new_decisions:
        StudentPromotionDecision.objects.bulk_create(new_decisions)

    if created:
        log_activity(
            actor=user,
            action=ActionChoices.CREATE,
            module=ModuleChoices.PROMOTIONS,
            entity_type='PromotionTransition',
            entity_id=str(transition.id),
            entity_display=str(transition),
            description=f"Started promotion transition from '{source_year.name}' to '{destination_year.name}'."
        )

    return transition


# ==============================================================================
# 2. Student Decision Management Services (Save Drafts)
# ==============================================================================

@transaction.atomic
def save_student_promotion_decisions(
    *,
    transition_id,
    decisions_data,
    expected_academic_year_id=None,
    expected_academic_class_id=None,
    expected_section_id=None,
    user=None
):
    """
    Save or update draft student promotion decisions.
    decisions_data: list of dicts with:
      - decision_id (or student_id)
      - decision
      - destination_class_id (optional)
      - destination_section_id (optional)
      - source_academic_year_id (optional)
      - source_section_id (optional)
      - reason (optional)
    """
    transition = PromotionTransition.objects.select_for_update().get(id=transition_id)
    updated_records = []

    for item in decisions_data:
        dec_id = item.get('id') or item.get('decision_id')
        student_id = item.get('student_id')

        select_qs = StudentPromotionDecision.objects.select_for_update().select_related(
            'student',
            'source_enrolment__academic_year',
            'source_enrolment__academic_class__class_grade',
            'source_enrolment__section'
        )

        if dec_id:
            record = select_qs.get(id=dec_id, transition=transition)
        elif student_id:
            record = select_qs.get(student_id=student_id, transition=transition)
        else:
            continue

        # Validate that the student belongs to the requested source academic year, class, and section
        src_enrolment = record.source_enrolment
        if expected_academic_year_id and str(src_enrolment.academic_year_id) != str(expected_academic_year_id):
            raise ValidationError(
                f"Student '{record.student.full_name}' ({record.student.admission_number}) belongs to academic year '{src_enrolment.academic_year.name}', not the selected academic year."
            )

        if expected_academic_class_id and str(src_enrolment.academic_class_id) != str(expected_academic_class_id):
            raise ValidationError(
                f"Student '{record.student.full_name}' ({record.student.admission_number}) belongs to class '{src_enrolment.academic_class.class_grade.name}', not the selected class."
            )

        if expected_section_id and str(src_enrolment.section_id) != str(expected_section_id):
            raise ValidationError(
                f"Student '{record.student.full_name}' ({record.student.admission_number}) belongs to section '{src_enrolment.section.name}', not the selected section."
            )

        item_src_year = item.get('source_academic_year_id')
        if item_src_year and str(src_enrolment.academic_year_id) != str(item_src_year):
            raise ValidationError(
                f"Student '{record.student.full_name}' ({record.student.admission_number}) does not belong to the requested source academic year."
            )

        item_src_sec = item.get('source_section_id')
        if item_src_sec and str(src_enrolment.section_id) != str(item_src_sec):
            raise ValidationError(
                f"Student '{record.student.full_name}' ({record.student.admission_number}) does not belong to requested section '{src_enrolment.section.name}'."
            )

        if record.is_finalized:
            # Cannot silently overwrite finalized decisions through draft save
            continue

        new_dec = item.get('decision', record.decision)
        dest_class_id = item.get('destination_class') or item.get('destination_class_id')
        dest_section_id = item.get('destination_section') or item.get('destination_section_id')
        reason = item.get('reason', '')

        record.decision = new_dec
        record.reason = (reason or "").strip()

        if new_dec in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED]:
            if dest_class_id:
                record.destination_class_id = dest_class_id
            if dest_section_id:
                record.destination_section_id = dest_section_id
        else:
            # Clear destination placement for Transferred/Withdrawn/Pending
            record.destination_class = None
            record.destination_section = None

        record.full_clean()
        record.save()
        updated_records.append(record)

    transition.updated_by = user
    transition.save(update_fields=['updated_by', 'updated_at'])

    return updated_records


# ==============================================================================
# 3. Class-wise and Whole-School Preview & Confirmation
# ==============================================================================

def get_class_promotion_summary(*, transition_id, academic_class_id):
    """
    Compile preview metrics, decisions breakdown, and validation errors for a specific class.
    """
    transition = PromotionTransition.objects.get(id=transition_id)
    records = StudentPromotionDecision.objects.filter(
        transition=transition,
        source_enrolment__academic_class_id=academic_class_id
    ).select_related(
        'student',
        'source_enrolment__academic_class__class_grade',
        'source_enrolment__section',
        'destination_class__class_grade',
        'destination_section'
    )

    total_students = records.count()
    promoted = records.filter(decision=StudentPromotionDecision.DecisionChoices.PROMOTED).count()
    retained = records.filter(decision=StudentPromotionDecision.DecisionChoices.RETAINED).count()
    transferred = records.filter(decision=StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT).count()
    withdrawn = records.filter(decision=StudentPromotionDecision.DecisionChoices.WITHDRAWN).count()
    graduated = records.filter(decision=StudentPromotionDecision.DecisionChoices.GRADUATED).count()
    pending = records.filter(decision=StudentPromotionDecision.DecisionChoices.PENDING).count()
    finalized = records.filter(is_finalized=True).count()

    validation_errors = []
    missing_destinations = 0

    for r in records:
        if r.decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED]:
            if not r.destination_class or not r.destination_section:
                missing_destinations += 1
                validation_errors.append(f"{r.student.full_name}: Missing destination class or section.")
        elif r.decision in [StudentPromotionDecision.DecisionChoices.RETAINED, StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT, StudentPromotionDecision.DecisionChoices.WITHDRAWN, StudentPromotionDecision.DecisionChoices.GRADUATED]:
            if not r.reason or not r.reason.strip():
                validation_errors.append(f"{r.student.full_name}: Reason required for {r.get_decision_display()}.")

        # Check unexpected pre-existing destination enrolment
        if r.decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED] and not r.is_finalized:
            existing_dest = StudentEnrolment.objects.filter(
                student=r.student,
                academic_year=transition.destination_academic_year
            ).exists()
            if existing_dest:
                validation_errors.append(f"{r.student.full_name}: Already has an active enrolment in {transition.destination_academic_year.name}.")

    can_confirm = (total_students > 0) and (pending == 0) and (missing_destinations == 0) and (len(validation_errors) == 0)

    return {
        'total_students': total_students,
        'promoted_count': promoted,
        'retained_count': retained,
        'transferred_count': transferred,
        'withdrawn_count': withdrawn,
        'graduated_count': graduated,
        'pending_count': pending,
        'finalized_count': finalized,
        'missing_destinations': missing_destinations,
        'validation_errors': validation_errors,
        'can_confirm': can_confirm,
        'is_fully_finalized': finalized == total_students and total_students > 0
    }


@transaction.atomic
def confirm_class_promotion(
    *,
    transition_id,
    academic_class_id,
    user=None
):
    """
    Enact promotion placement decisions for all students in a specific source class.
    Creates new StudentEnrolment records in destination year for Promoted & Retained students.
    Updates source enrolments and student statuses for Transferred & Withdrawn students.
    Appends permanent records to PromotionDecisionHistory.
    """
    transition = PromotionTransition.objects.select_for_update().get(id=transition_id)
    summary = get_class_promotion_summary(transition_id=transition.id, academic_class_id=academic_class_id)

    if not summary['can_confirm']:
        err_msg = "; ".join(summary['validation_errors']) if summary['validation_errors'] else f"{summary['pending_count']} student(s) still have pending decisions."
        raise ValidationError(f"Cannot confirm class promotion: {err_msg}")

    records = StudentPromotionDecision.objects.select_for_update(of=('self',)).filter(
        transition=transition,
        source_enrolment__academic_class_id=academic_class_id
    ).select_related(
        'student',
        'source_enrolment__academic_class__class_grade',
        'source_enrolment__section',
        'destination_class__class_grade',
        'destination_section'
    )

    now = timezone.now()
    history_entries = []
    enacted_count = 0

    for r in records:
        if r.is_finalized:
            continue

        src_enrolment = r.source_enrolment
        src_class_name = src_enrolment.academic_class.class_grade.name
        src_section_name = src_enrolment.section.name

        if r.decision == StudentPromotionDecision.DecisionChoices.PROMOTED:
            # 1. Update source enrolment status
            src_enrolment.status = StudentEnrolment.EnrolmentStatus.PROMOTED
            src_enrolment.save(update_fields=['status', 'updated_at'])

            # 2. Create destination enrolment
            dest_enrolment = create_student_enrolment(
                student=r.student,
                academic_year=transition.destination_academic_year,
                academic_class=r.destination_class,
                section=r.destination_section,
                roll_number="",
                enrolment_date=transition.destination_academic_year.start_date,
                status=StudentEnrolment.EnrolmentStatus.ACTIVE
            )
            r.destination_enrolment = dest_enrolment

        elif r.decision == StudentPromotionDecision.DecisionChoices.RETAINED:
            # 1. Update source enrolment status
            src_enrolment.status = StudentEnrolment.EnrolmentStatus.DETAINED
            src_enrolment.save(update_fields=['status', 'updated_at'])

            # 2. Create destination enrolment in same grade
            dest_enrolment = create_student_enrolment(
                student=r.student,
                academic_year=transition.destination_academic_year,
                academic_class=r.destination_class,
                section=r.destination_section,
                roll_number="",
                enrolment_date=transition.destination_academic_year.start_date,
                status=StudentEnrolment.EnrolmentStatus.ACTIVE
            )
            r.destination_enrolment = dest_enrolment

        elif r.decision == StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT:
            src_enrolment.status = StudentEnrolment.EnrolmentStatus.WITHDRAWN
            src_enrolment.save(update_fields=['status', 'updated_at'])
            r.student.status = Student.StatusChoices.INACTIVE
            r.student.save(update_fields=['status', 'updated_at'])

        elif r.decision == StudentPromotionDecision.DecisionChoices.WITHDRAWN:
            src_enrolment.status = StudentEnrolment.EnrolmentStatus.WITHDRAWN
            src_enrolment.save(update_fields=['status', 'updated_at'])
            r.student.status = Student.StatusChoices.INACTIVE
            r.student.save(update_fields=['status', 'updated_at'])

        elif r.decision == StudentPromotionDecision.DecisionChoices.GRADUATED:
            src_enrolment.status = StudentEnrolment.EnrolmentStatus.COMPLETED
            src_enrolment.save(update_fields=['status', 'updated_at'])
            r.student.status = Student.StatusChoices.LEFT
            r.student.save(update_fields=['status', 'updated_at'])

            from alumni.models import PassingOutBatch, AlumniProfile
            batch_name = f"{src_class_name} - Class of {transition.source_academic_year.name}"
            batch, _ = PassingOutBatch.objects.get_or_create(
                name=batch_name,
                defaults={
                    'graduating_academic_year': transition.source_academic_year,
                    'graduating_class': r.source_enrolment.academic_class,
                    'is_active': True,
                    'created_by': user
                }
            )
            if not AlumniProfile.objects.filter(student=r.student).exists():
                AlumniProfile.objects.create(
                    student=r.student,
                    batch=batch,
                    contact_mobile=r.student.mobile_number or None,
                    contact_email=r.student.email or None,
                    current_address=r.student.address_line1 or None,
                    promoted_by=user
                )

        r.is_finalized = True
        r.finalized_at = now
        r.finalized_by = user
        r.save()
        enacted_count += 1

        dest_display = f"{r.destination_class.class_grade.name} - {r.destination_section.name}" if r.destination_class and r.destination_section else ""

        history_entries.append(
            PromotionDecisionHistory(
                decision_record=r,
                student=r.student,
                source_academic_year=transition.source_academic_year,
                source_class_name=src_class_name,
                source_section_name=src_section_name,
                destination_academic_year=transition.destination_academic_year,
                previous_decision="",
                new_decision=r.decision,
                previous_destination="",
                new_destination=dest_display,
                reason=r.reason,
                action_type=PromotionDecisionHistory.ActionType.INITIAL_CONFIRMATION,
                performed_by=user
            )
        )

    if history_entries:
        PromotionDecisionHistory.objects.bulk_create(history_entries)

    # Check if all classes in whole transition are now finalized
    all_decisions_count = StudentPromotionDecision.objects.filter(transition=transition).count()
    finalized_decisions_count = StudentPromotionDecision.objects.filter(transition=transition, is_finalized=True).count()

    if all_decisions_count > 0 and finalized_decisions_count == all_decisions_count:
        transition.status = PromotionTransition.TransitionStatus.COMPLETED
        transition.finalized_at = now
        transition.updated_by = user
        transition.save(update_fields=['status', 'finalized_at', 'updated_by', 'updated_at'])

    source_class = AcademicClass.objects.get(id=academic_class_id)
    class_label = source_class.class_grade.name if hasattr(source_class, 'class_grade') else str(source_class)

    log_activity(
        actor=user,
        action=ActionChoices.CONFIRM if hasattr(ActionChoices, 'CONFIRM') else ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.PROMOTIONS,
        entity_type='PromotionTransition',
        entity_id=str(transition.id),
        entity_display=f"{transition.source_academic_year.name} -> {transition.destination_academic_year.name}",
        description=f"Confirmed promotion processing for class {class_label} ({enacted_count} students finalized).",
        metadata={
            'academic_class_id': str(academic_class_id),
            'enacted_count': enacted_count,
            'transition_id': str(transition.id)
        }
    )

    return {
        'enacted_count': enacted_count,
        'confirmed_count': enacted_count,
        'transition_status': transition.status,
        'summary': get_class_promotion_summary(transition_id=transition.id, academic_class_id=academic_class_id)
    }


@transaction.atomic
def confirm_whole_school_promotion(*, transition_id, user=None):
    """
    Enact promotion decisions across all classes in the whole school.
    All student decisions must be non-pending and valid.
    """
    transition = PromotionTransition.objects.select_for_update().get(id=transition_id)
    records = StudentPromotionDecision.objects.select_for_update().filter(transition=transition)

    pending_count = records.filter(decision=StudentPromotionDecision.DecisionChoices.PENDING).count()
    if pending_count > 0:
        raise ValidationError(f"Cannot confirm whole-school promotion: {pending_count} student(s) still have pending decisions.")

    # Get distinct source classes
    class_ids = records.values_list('source_enrolment__academic_class_id', flat=True).distinct()
    total_enacted = 0

    for cid in class_ids:
        res = confirm_class_promotion(transition_id=transition.id, academic_class_id=cid, user=user)
        total_enacted += res['enacted_count']

    transition.refresh_from_db()
    transition.status = PromotionTransition.TransitionStatus.COMPLETED
    transition.finalized_at = timezone.now()
    transition.updated_by = user
    transition.save(update_fields=['status', 'finalized_at', 'updated_by', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.PROMOTIONS,
        entity_type='PromotionTransition',
        entity_id=str(transition.id),
        entity_display=str(transition),
        description=f"Completed whole-school promotion confirmation ({total_enacted} students enacted)."
    )

    return {
        'total_enacted': total_enacted,
        'transition_status': transition.status,
    }


# ==============================================================================
# 4. Post-Promotion Decision Changes
# ==============================================================================

@transaction.atomic
def change_finalized_promotion_decision(
    *,
    decision_id,
    new_decision,
    destination_class_id=None,
    destination_section_id=None,
    reason,
    user=None
):
    """
    Post-promotion decision alteration for finalized student records.
    Mandatory reason required. Preserves original decisions in PromotionDecisionHistory.
    Safely adjusts destination-year StudentEnrolment records without destroying historical enrolments.
    """
    if not reason or not reason.strip():
        raise ValidationError({"reason": "A mandatory justification reason is required for post-promotion decision changes."})

    record = StudentPromotionDecision.objects.select_for_update(of=('self',)).select_related(
        'transition', 'student', 'source_enrolment__academic_class__class_grade',
        'source_enrolment__section', 'destination_class__class_grade', 'destination_section',
        'destination_enrolment'
    ).get(id=decision_id)

    if not record.is_finalized:
        raise ValidationError("Only finalized decisions can be modified through the post-promotion change workflow.")

    transition = record.transition
    old_decision = record.decision
    old_dest_display = f"{record.destination_class.class_grade.name} - {record.destination_section.name}" if record.destination_class and record.destination_section else ""

    src_enrolment = record.source_enrolment
    src_class_name = src_enrolment.academic_class.class_grade.name
    src_section_name = src_enrolment.section.name

    dest_class = None
    dest_section = None

    if new_decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED]:
        if not destination_class_id or not destination_section_id:
            raise ValidationError("Destination class and section are required for promoted and retained outcomes.")
        dest_class = AcademicClass.objects.get(id=destination_class_id)
        dest_section = Section.objects.get(id=destination_section_id)
        if dest_section.academic_class_id != dest_class.id:
            raise ValidationError("Selected destination section does not belong to the selected destination class.")
        if dest_class.academic_year_id != transition.destination_academic_year_id:
            raise ValidationError("Destination class must belong to the destination academic year.")

    # 1. Handle Destination Enrolment transitions
    # If old decision was Promoted/Retained and new is Transferred/Withdrawn:
    if old_decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED] and new_decision in [StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT, StudentPromotionDecision.DecisionChoices.WITHDRAWN]:
        if record.destination_enrolment:
            # Delete or deactivate planned destination enrolment
            dest_enr = record.destination_enrolment
            record.destination_enrolment = None
            dest_enr.delete()

        src_enrolment.status = StudentEnrolment.EnrolmentStatus.WITHDRAWN
        src_enrolment.save(update_fields=['status', 'updated_at'])
        record.student.status = Student.StatusChoices.INACTIVE
        record.student.save(update_fields=['status', 'updated_at'])

    elif new_decision == StudentPromotionDecision.DecisionChoices.GRADUATED:
        if record.destination_enrolment:
            dest_enr = record.destination_enrolment
            record.destination_enrolment = None
            dest_enr.delete()

        src_enrolment.status = StudentEnrolment.EnrolmentStatus.COMPLETED
        src_enrolment.save(update_fields=['status', 'updated_at'])
        record.student.status = Student.StatusChoices.LEFT
        record.student.save(update_fields=['status', 'updated_at'])

        from alumni.models import PassingOutBatch, AlumniProfile
        batch_name = f"{src_class_name} - Class of {transition.source_academic_year.name}"
        batch, _ = PassingOutBatch.objects.get_or_create(
            name=batch_name,
            defaults={
                'graduating_academic_year': transition.source_academic_year,
                'graduating_class': record.source_enrolment.academic_class,
                'is_active': True,
                'created_by': user
            }
        )
        if not hasattr(record.student, 'alumni_profile') or record.student.alumni_profile is None:
            AlumniProfile.objects.create(
                student=record.student,
                batch=batch,
                contact_mobile=record.student.mobile_number or None,
                contact_email=record.student.email or None,
                current_address=record.student.address_line1 or None,
                promoted_by=user
            )

    # If old decision was Transferred/Withdrawn and new is Promoted/Retained:
    elif old_decision in [StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT, StudentPromotionDecision.DecisionChoices.WITHDRAWN] and new_decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED]:
        # Reactivate student
        record.student.status = Student.StatusChoices.ACTIVE
        record.student.save(update_fields=['status', 'updated_at'])

        # Create new destination enrolment
        dest_enrolment = create_student_enrolment(
            student=record.student,
            academic_year=transition.destination_academic_year,
            academic_class=dest_class,
            section=dest_section,
            roll_number="",
            enrolment_date=transition.destination_academic_year.start_date,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )
        record.destination_enrolment = dest_enrolment

        src_status = StudentEnrolment.EnrolmentStatus.PROMOTED if new_decision == StudentPromotionDecision.DecisionChoices.PROMOTED else StudentEnrolment.EnrolmentStatus.DETAINED
        src_enrolment.status = src_status
        src_enrolment.save(update_fields=['status', 'updated_at'])

    # If staying Promoted/Retained but changing class/section or switching between Promoted <-> Retained:
    elif old_decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED] and new_decision in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED]:
        if record.destination_enrolment:
            record.destination_enrolment.academic_class = dest_class
            record.destination_enrolment.section = dest_section
            record.destination_enrolment.save(update_fields=['academic_class', 'section', 'updated_at'])
        else:
            dest_enrolment = create_student_enrolment(
                student=record.student,
                academic_year=transition.destination_academic_year,
                academic_class=dest_class,
                section=dest_section,
                roll_number="",
                enrolment_date=transition.destination_academic_year.start_date,
                status=StudentEnrolment.EnrolmentStatus.ACTIVE
            )
            record.destination_enrolment = dest_enrolment

        src_status = StudentEnrolment.EnrolmentStatus.PROMOTED if new_decision == StudentPromotionDecision.DecisionChoices.PROMOTED else StudentEnrolment.EnrolmentStatus.DETAINED
        src_enrolment.status = src_status
        src_enrolment.save(update_fields=['status', 'updated_at'])

    # 2. Update decision record
    record.decision = new_decision
    record.destination_class = dest_class
    record.destination_section = dest_section
    record.reason = reason.strip()
    record.save()

    new_dest_display = f"{dest_class.class_grade.name} - {dest_section.name}" if dest_class and dest_section else ""

    # 3. Append to immutable history
    PromotionDecisionHistory.objects.create(
        decision_record=record,
        student=record.student,
        source_academic_year=transition.source_academic_year,
        source_class_name=src_class_name,
        source_section_name=src_section_name,
        destination_academic_year=transition.destination_academic_year,
        previous_decision=old_decision,
        new_decision=new_decision,
        previous_destination=old_dest_display,
        new_destination=new_dest_display,
        reason=reason.strip(),
        action_type=PromotionDecisionHistory.ActionType.POST_PROMOTION_CHANGE,
        performed_by=user
    )

    log_activity(
        actor=user,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.PROMOTIONS,
        entity_type='StudentPromotionDecision',
        entity_id=str(record.id),
        entity_display=f"{record.student.full_name} ({record.student.admission_number})",
        description=f"Post-promotion decision changed for {record.student.full_name}: {old_decision} -> {new_decision}.",
        changes={
            'decision': {'old': old_decision, 'new': new_decision},
            'destination': {'old': old_dest_display, 'new': new_dest_display}
        },
        metadata={'reason': reason.strip()}
    )

    return record


# ==============================================================================
# 5. Optional Roll-Number Reshuffling
# ==============================================================================

def preview_roll_number_reshuffle(*, academic_class_id, section_id, academic_year_id=None):
    """
    Calculate proposed sequential roll numbers (1..N) for a destination cohort.
    Uses the school's configured sort rule (LAST_NAME or FIRST_NAME, tiebreak on admission_number).
    Returns list of current and proposed assignments without modifying database.
    """
    if not academic_year_id:
        cls_obj = AcademicClass.objects.get(id=academic_class_id)
        academic_year_id = cls_obj.academic_year_id
    config = get_or_create_roll_number_config()
    sort_by = config.sort_by

    enrolments = list(
        StudentEnrolment.objects.select_related('student', 'academic_class__class_grade', 'section').filter(
            academic_year_id=academic_year_id,
            academic_class_id=academic_class_id,
            section_id=section_id,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        )
    )

    if sort_by == 'LAST_NAME':
        enrolments.sort(key=lambda e: (
            e.student.last_name.lower().strip(),
            e.student.first_name.lower().strip(),
            e.student.admission_number.lower().strip()
        ))
    else:  # FIRST_NAME
        enrolments.sort(key=lambda e: (
            e.student.first_name.lower().strip(),
            e.student.last_name.lower().strip(),
            e.student.admission_number.lower().strip()
        ))

    preview_rows = []
    for idx, e in enumerate(enrolments, start=1):
        preview_rows.append({
            'enrolment_id': str(e.id),
            'student_id': str(e.student_id),
            'student_name': e.student.full_name,
            'admission_number': e.student.admission_number,
            'current_roll_number': e.roll_number or "",
            'proposed_roll_number': str(idx),
            'changed': (e.roll_number or "") != str(idx)
        })

    return {
        'total_students': len(enrolments),
        'changed_count': sum(1 for r in preview_rows if r['changed']),
        'preview': preview_rows
    }


@transaction.atomic
def confirm_roll_number_reshuffle(*, academic_class_id, section_id, academic_year_id=None, user=None):
    """
    Transactionally reshuffle roll numbers in a specific destination cohort to sequential 1..N.
    Safe against collisions and audited in ActivityLog.
    """
    if not academic_year_id:
        cls_obj = AcademicClass.objects.get(id=academic_class_id)
        academic_year_id = cls_obj.academic_year_id
    preview = preview_roll_number_reshuffle(
        academic_year_id=academic_year_id,
        academic_class_id=academic_class_id,
        section_id=section_id
    )

    enrolments = StudentEnrolment.objects.select_for_update().filter(
        academic_year_id=academic_year_id,
        academic_class_id=academic_class_id,
        section_id=section_id,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    )
    enrolment_map = {str(e.id): e for e in enrolments}

    for row in preview['preview']:
        enr = enrolment_map.get(row['enrolment_id'])
        if enr and enr.roll_number != row['proposed_roll_number']:
            enr.roll_number = row['proposed_roll_number']
            enr.save(update_fields=['roll_number', 'updated_at'])

    academic_class = AcademicClass.objects.get(id=academic_class_id)
    section = Section.objects.get(id=section_id)
    class_label = academic_class.class_grade.name if hasattr(academic_class, 'class_grade') else str(academic_class)

    log_activity(
        actor=user,
        action=ActionChoices.ASSIGN,
        module=ModuleChoices.PROMOTIONS,
        entity_type='StudentEnrolment',
        entity_display=f"{class_label} - {section.name}",
        description=f"Reshuffled roll numbers sequentially (1 to {preview['total_students']}) in {class_label} - {section.name}.",
        metadata={
            'academic_year_id': str(academic_year_id),
            'academic_class_id': str(academic_class_id),
            'section_id': str(section_id),
            'reshuffled_count': preview['changed_count']
        }
    )

    return {
        'total_students': preview['total_students'],
        'reshuffled_count': preview['changed_count']
    }


@transaction.atomic
def graduate_class_to_alumni(
    *,
    academic_class_id,
    transition_id=None,
    batch_name=None,
    user=None
) -> dict:
    """
    Directly graduates all active students of a given academic class to an alumni cohort.
    1. Sets student enrolments in this class to status = COMPLETED.
    2. Sets student records to status = LEFT.
    3. If within a promotion transition, updates student decision to GRADUATED and finalizes it.
    4. Creates or links the PassingOutBatch and creates AlumniProfile for each student.
    5. Records ActivityLog and returns summary metrics.
    """
    from alumni.models import PassingOutBatch, AlumniProfile

    academic_class = AcademicClass.objects.select_related('academic_year', 'class_grade').get(id=academic_class_id)
    academic_year = academic_class.academic_year

    transition = None
    if transition_id:
        transition = PromotionTransition.objects.select_for_update().filter(id=transition_id).first()
        if transition:
            academic_year = transition.source_academic_year

    enrolments = StudentEnrolment.objects.select_for_update().filter(
        academic_class=academic_class,
        academic_year=academic_year
    ).select_related('student', 'section', 'academic_class__class_grade')

    if not enrolments.exists():
        raise ValidationError(f"No students found enrolled in {academic_class.class_grade.name} for academic year {academic_year.name}.")

    final_batch_name = (batch_name or f"{academic_class.class_grade.name} - Class of {academic_year.name}").strip()
    batch = PassingOutBatch.objects.filter(name__iexact=final_batch_name).first()
    if not batch:
        batch = PassingOutBatch.objects.create(
            name=final_batch_name,
            graduating_academic_year=academic_year,
            graduating_class=academic_class,
            is_active=True,
            created_by=user
        )

    now = timezone.now()
    graduated_count = 0
    already_alumni_count = 0
    history_entries = []

    for enr in enrolments:
        stu = enr.student

        # 1. Update enrolment status
        enr.status = StudentEnrolment.EnrolmentStatus.COMPLETED
        enr.save(update_fields=['status', 'updated_at'])

        # 2. Update student status to LEFT
        if stu.status != Student.StatusChoices.LEFT:
            stu.status = Student.StatusChoices.LEFT
            stu.save(update_fields=['status', 'updated_at'])

        # 3. Update transition decision if active
        if transition:
            dec = StudentPromotionDecision.objects.filter(transition=transition, student=stu).first()
            if dec:
                dec.decision = StudentPromotionDecision.DecisionChoices.GRADUATED
                dec.destination_class = None
                dec.destination_section = None
                dec.destination_enrolment = None
                dec.reason = f"Graduated to Alumni cohort '{batch.name}'."
                dec.is_finalized = True
                dec.finalized_at = now
                dec.finalized_by = user
                dec.save()

                history_entries.append(
                    PromotionDecisionHistory(
                        decision_record=dec,
                        student=stu,
                        source_academic_year=academic_year,
                        source_class_name=academic_class.class_grade.name,
                        source_section_name=enr.section.name if enr.section else "",
                        destination_academic_year=transition.destination_academic_year,
                        previous_decision="",
                        new_decision=StudentPromotionDecision.DecisionChoices.GRADUATED,
                        previous_destination="",
                        new_destination="Alumni Cohort",
                        reason=dec.reason,
                        action_type=PromotionDecisionHistory.ActionType.INITIAL_CONFIRMATION,
                        performed_by=user
                    )
                )

        # 4. Create AlumniProfile if not already created
        if not AlumniProfile.objects.filter(student=stu).exists():
            AlumniProfile.objects.create(
                student=stu,
                batch=batch,
                contact_mobile=stu.mobile_number or None,
                contact_email=stu.email or None,
                current_address=stu.address_line1 or None,
                promoted_by=user
            )
            graduated_count += 1
        else:
            already_alumni_count += 1

    if history_entries:
        PromotionDecisionHistory.objects.bulk_create(history_entries)

    # Check if all decisions in transition are finalized
    if transition:
        remaining = StudentPromotionDecision.objects.filter(
            transition=transition,
            is_finalized=False
        ).count()
        if remaining == 0:
            transition.status = PromotionTransition.TransitionStatus.COMPLETED
            transition.finalized_at = now
            transition.updated_by = user
            transition.save(update_fields=['status', 'finalized_at', 'updated_by', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ALUMNI,
        description=f"Graduated class '{academic_class.class_grade.name}' ({academic_year.name}) to alumni batch '{batch.name}' ({graduated_count} students promoted).",
        entity_type="PassingOutBatch",
        entity_id=str(batch.id)
    )

    return {
        'batch_id': str(batch.id),
        'batch_name': batch.name,
        'total_students': enrolments.count(),
        'graduated_count': graduated_count,
        'already_alumni_count': already_alumni_count,
    }
