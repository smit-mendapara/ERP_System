import uuid
from typing import Optional, List, Dict, Any
from django.db.models import Q, Count, Case, When, IntegerField
from academics.models import AcademicClass
from .models import PromotionTransition, StudentPromotionDecision, PromotionDecisionHistory


def get_promotion_transitions(query_params: Optional[dict] = None):
    """
    Returns all promotion transitions, optionally filtered by status.
    """
    qs = PromotionTransition.objects.select_related(
        'source_academic_year',
        'destination_academic_year',
        'created_by',
        'updated_by'
    ).order_by('-created_at')

    if not query_params:
        return qs

    status = query_params.get('status')
    if status:
        qs = qs.filter(status=status)

    source_year_id = query_params.get('source_academic_year')
    if source_year_id:
        qs = qs.filter(source_academic_year_id=source_year_id)

    destination_year_id = query_params.get('destination_academic_year')
    if destination_year_id:
        qs = qs.filter(destination_academic_year_id=destination_year_id)

    return qs


def get_promotion_transition_by_id(transition_id: uuid.UUID) -> PromotionTransition:
    """
    Retrieves a single promotion transition by ID.
    """
    return PromotionTransition.objects.select_related(
        'source_academic_year',
        'destination_academic_year',
        'created_by',
        'updated_by'
    ).get(id=transition_id)


def get_transition_class_progress(transition_id: uuid.UUID) -> List[Dict[str, Any]]:
    """
    Computes class-by-class promotion progress for the source academic year of a transition.
    Returns counts of total students, finalized, pending, and per-decision distribution.
    """
    transition = get_promotion_transition_by_id(transition_id)
    source_year = transition.source_academic_year

    # Get all AcademicClasses in source academic year
    classes = AcademicClass.objects.filter(
        academic_year=source_year
    ).select_related('class_grade').order_by('class_grade__display_order')

    decisions_agg = StudentPromotionDecision.objects.filter(
        transition=transition
    ).values('source_enrolment__academic_class_id').annotate(
        total=Count('id'),
        finalized=Count(Case(When(is_finalized=True, then=1), output_field=IntegerField())),
        pending=Count(Case(When(decision=StudentPromotionDecision.DecisionChoices.PENDING, then=1), output_field=IntegerField())),
        promoted=Count(Case(When(decision=StudentPromotionDecision.DecisionChoices.PROMOTED, then=1), output_field=IntegerField())),
        retained=Count(Case(When(decision=StudentPromotionDecision.DecisionChoices.RETAINED, then=1), output_field=IntegerField())),
        transferred=Count(Case(When(decision=StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT, then=1), output_field=IntegerField())),
        withdrawn=Count(Case(When(decision=StudentPromotionDecision.DecisionChoices.WITHDRAWN, then=1), output_field=IntegerField())),
        graduated=Count(Case(When(decision=StudentPromotionDecision.DecisionChoices.GRADUATED, then=1), output_field=IntegerField())),
    )

    agg_by_class = {item['source_enrolment__academic_class_id']: item for item in decisions_agg}

    result = []
    for cls in classes:
        stats = agg_by_class.get(cls.id, {
            'total': 0,
            'finalized': 0,
            'pending': 0,
            'promoted': 0,
            'retained': 0,
            'transferred': 0,
            'withdrawn': 0,
            'graduated': 0,
        })
        total = stats['total']
        finalized = stats['finalized']
        pending = stats['pending']

        if total == 0:
            status = 'No Students'
        elif finalized == total:
            status = 'Completed'
        elif finalized > 0 or pending < total:
            status = 'In Progress'
        else:
            status = 'Not Started'

        result.append({
            'academic_class_id': cls.id,
            'class_name': cls.class_grade.name,
            'grade_name': cls.class_grade.name,
            'display_order': cls.class_grade.display_order,
            'total_students': total,
            'finalized_count': finalized,
            'pending_count': pending,
            'promoted_count': stats['promoted'],
            'retained_count': stats['retained'],
            'transferred_count': stats['transferred'],
            'withdrawn_count': stats['withdrawn'],
            'graduated_count': stats['graduated'],
            'status': status
        })

    return result


def get_student_promotion_decisions(
    transition_id: uuid.UUID,
    academic_year_id: Optional[uuid.UUID] = None,
    academic_class_id: Optional[uuid.UUID] = None,
    section_id: Optional[uuid.UUID] = None,
    decision: Optional[str] = None,
    search: Optional[str] = None,
    is_finalized: Optional[bool] = None
):
    """
    Returns query set of student promotion decisions for a transition with filtering.
    """
    qs = StudentPromotionDecision.objects.filter(
        transition_id=transition_id
    ).select_related(
        'student',
        'source_enrolment',
        'source_enrolment__academic_year',
        'source_enrolment__academic_class',
        'source_enrolment__academic_class__class_grade',
        'source_enrolment__section',
        'destination_class',
        'destination_class__class_grade',
        'destination_section',
        'destination_enrolment',
        'finalized_by'
    ).order_by(
        'source_enrolment__academic_class__class_grade__display_order',
        'source_enrolment__section__name',
        'student__last_name',
        'student__first_name'
    )

    if academic_year_id:
        qs = qs.filter(source_enrolment__academic_year_id=academic_year_id)

    if academic_class_id:
        qs = qs.filter(source_enrolment__academic_class_id=academic_class_id)

    if section_id:
        qs = qs.filter(source_enrolment__section_id=section_id)

    if decision:
        qs = qs.filter(decision=decision)

    if is_finalized is not None:
        qs = qs.filter(is_finalized=is_finalized)

    if search:
        search = search.strip()
        qs = qs.filter(
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(student__admission_number__icontains=search)
        )

    return qs


def get_promotion_decision_history(query_params: Optional[dict] = None):
    """
    Returns QuerySet of immutable promotion decision history with rich filtering.
    """
    qs = PromotionDecisionHistory.objects.select_related(
        'student',
        'source_academic_year',
        'destination_academic_year',
        'performed_by',
        'decision_record'
    ).order_by('-created_at')

    if not query_params:
        return qs

    student_id = query_params.get('student') or query_params.get('student_id')
    if student_id:
        qs = qs.filter(student_id=student_id)

    source_year_id = query_params.get('source_academic_year')
    if source_year_id:
        qs = qs.filter(source_academic_year_id=source_year_id)

    destination_year_id = query_params.get('destination_academic_year')
    if destination_year_id:
        qs = qs.filter(destination_academic_year_id=destination_year_id)

    new_decision = query_params.get('decision') or query_params.get('new_decision')
    if new_decision:
        qs = qs.filter(new_decision=new_decision)

    action_type = query_params.get('action_type')
    if action_type:
        qs = qs.filter(action_type=action_type)

    date_from = query_params.get('date_from')
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)

    date_to = query_params.get('date_to')
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    search = query_params.get('search')
    if search:
        search = search.strip()
        qs = qs.filter(
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(student__admission_number__icontains=search) |
            Q(source_class_name__icontains=search) |
            Q(new_destination__icontains=search) |
            Q(reason__icontains=search)
        )

    return qs
