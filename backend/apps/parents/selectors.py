from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from .models import Family, Guardian, FamilyGuardian, StudentGuardian


def list_families(*, search: str = None, is_active: bool = None):
    """
    Search and list Family units.
    Supports filtering by search query across primary guardian name, any member guardian name,
    mobile number, or family label.
    """
    qs = Family.objects.select_related(
        'primary_guardian'
    ).prefetch_related(
        'guardians',
        'students',
        'students__enrolments',
        'students__enrolments__academic_class__class_grade',
        'students__enrolments__section'
    ).annotate(
        children_count=Count('students', distinct=True),
        guardians_count=Count('guardians', distinct=True)
    ).order_by('-created_at')

    if is_active is not None:
        qs = qs.filter(is_active=is_active)

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(primary_guardian__full_name__icontains=term) |
            Q(guardians__full_name__icontains=term) |
            Q(guardians__mobile_number__icontains=term) |
            Q(family_label__icontains=term)
        ).distinct()

    return qs


def get_family_detail(family_id):
    """
    Retrieve single Family unit with full pre-fetched hierarchy:
    Guardians, family memberships, children, and student-specific guardian relationships.
    """
    return get_object_or_404(
        Family.objects.select_related(
            'primary_guardian'
        ).prefetch_related(
            'guardians',
            'family_guardians',
            'family_guardians__guardian',
            'students',
            'students__enrolments',
            'students__enrolments__academic_class__class_grade',
            'students__enrolments__section',
            'students__guardian_relationships',
            'students__guardian_relationships__guardian'
        ),
        id=family_id
    )


def search_families_for_admission(query_term: str = ""):
    """
    Specialized lookup for the student admission sibling workflow.
    Matches primary guardian name, any guardian name, mobile number, or family label.
    Returns rich summary for explicit admin selection.
    """
    term = (query_term or "").strip()
    if not term:
        # Return recent families by default
        return Family.objects.select_related('primary_guardian').prefetch_related('guardians', 'students')[:15]

    return Family.objects.select_related(
        'primary_guardian'
    ).prefetch_related(
        'guardians',
        'students'
    ).filter(
        Q(primary_guardian__full_name__icontains=term) |
        Q(guardians__full_name__icontains=term) |
        Q(guardians__mobile_number__icontains=term) |
        Q(family_label__icontains=term)
    ).distinct()[:25]


def list_guardians_for_student(student_id):
    """
    Retrieve all guardian relationships for a specific student.
    """
    return StudentGuardian.objects.filter(
        student_id=student_id
    ).select_related('guardian', 'guardian__family').order_by('relationship_type', 'created_at')


def list_family_students(family_id):
    """
    Retrieve all enrolled students belonging to this family.
    """
    family = get_object_or_404(Family, id=family_id)
    return family.students.all().prefetch_related(
        'enrolments',
        'enrolments__academic_class__class_grade',
        'enrolments__section'
    ).order_by('last_name', 'first_name')
