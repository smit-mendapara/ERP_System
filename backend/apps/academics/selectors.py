from django.db.models import Q
from .models import AcademicYear, AcademicTerm, ClassGrade, AcademicClass, Section, Subject, ClassSubject


def list_academic_years():
    """Retrieve all academic years ordered by start date."""
    return AcademicYear.objects.all().order_by('-start_date')


def get_active_academic_year():
    """Retrieve the currently active academic year or None."""
    return AcademicYear.objects.filter(is_active=True).first()


def list_terms_for_year(academic_year_id):
    """Retrieve all terms belonging to a specific academic year."""
    return AcademicTerm.objects.filter(academic_year_id=academic_year_id).order_by('display_order', 'start_date')


def list_class_grades(is_active=None):
    """Retrieve reusable class/grade definitions."""
    qs = ClassGrade.objects.all().order_by('display_order', 'name')
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def list_academic_classes(academic_year_id=None):
    """Retrieve academic class offerings, optionally filtered by academic year."""
    qs = AcademicClass.objects.select_related('class_grade', 'academic_year').prefetch_related('sections')
    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    return qs.order_by('class_grade__display_order', 'class_grade__name')


def list_sections_for_class(academic_class_id):
    """Retrieve all sections for an academic class."""
    return Section.objects.filter(academic_class_id=academic_class_id).order_by('name')


def list_subjects(is_active=None, search=None):
    """Retrieve reusable subjects with optional filtering and search."""
    qs = Subject.objects.all().order_by('name')
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    if search:
        clean_search = search.strip()
        qs = qs.filter(Q(name__icontains=clean_search) | Q(code__icontains=clean_search))
    return qs


def list_class_subjects(academic_class_id=None, academic_year_id=None, subject_type=None, is_active=None):
    """Retrieve class subject allocations with related lookups."""
    qs = ClassSubject.objects.select_related(
        'academic_class',
        'academic_class__class_grade',
        'academic_class__academic_year',
        'subject'
    )
    if academic_class_id:
        qs = qs.filter(academic_class_id=academic_class_id)
    if academic_year_id:
        qs = qs.filter(academic_class__academic_year_id=academic_year_id)
    if subject_type:
        qs = qs.filter(subject_type=subject_type)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs.order_by('academic_class', 'display_order', 'subject__name')


