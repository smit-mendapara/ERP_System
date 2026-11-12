from django.core.exceptions import ValidationError
from django.db import transaction
from .models import AcademicYear, AcademicTerm, ClassGrade, AcademicClass, Section, Subject, ClassSubject


@transaction.atomic
def activate_academic_year(academic_year_id):
    """
    Atomically activate an academic year while deactivating all others.
    Uses select_for_update to avoid concurrency race conditions.
    """
    # Deactivate any currently active academic year
    AcademicYear.objects.select_for_update().filter(is_active=True).update(is_active=False)

    year = AcademicYear.objects.select_for_update().get(id=academic_year_id)
    year.is_active = True
    year.save(update_fields=['is_active', 'updated_at'])
    return year


@transaction.atomic
def create_academic_year(*, name, start_date, end_date, is_active=False):
    """Create a new AcademicYear with validations."""
    if end_date <= start_date:
        raise ValidationError("End date must be strictly after start date.")

    if is_active:
        # Atomic activation if requested at creation
        AcademicYear.objects.select_for_update().filter(is_active=True).update(is_active=False)

    year = AcademicYear(name=name, start_date=start_date, end_date=end_date, is_active=is_active)
    year.full_clean()
    year.save()
    return year


@transaction.atomic
def create_academic_term(*, academic_year, name, start_date, end_date, display_order=None):
    """Create an academic term under an academic year."""
    if display_order is None:
        last_order = AcademicTerm.objects.filter(academic_year=academic_year).count()
        display_order = (last_order + 1) * 10

    term = AcademicTerm(
        academic_year=academic_year,
        name=name,
        start_date=start_date,
        end_date=end_date,
        display_order=display_order
    )
    term.full_clean()
    term.save()
    return term


@transaction.atomic
def create_class_grade(*, name, display_order=None, is_active=True):
    """
    Create a reusable Class/Grade definition.
    Requires only a name as the primary input.
    """
    clean_name = name.strip()
    if display_order is None:
        count = ClassGrade.objects.count()
        display_order = (count + 1) * 10

    grade = ClassGrade(name=clean_name, display_order=display_order, is_active=is_active)
    grade.full_clean()
    grade.save()
    return grade


@transaction.atomic
def add_grade_to_academic_year(*, academic_year, class_grade):
    """Offer an existing ClassGrade in a specific AcademicYear."""
    academic_class, created = AcademicClass.objects.get_or_create(
        academic_year=academic_year,
        class_grade=class_grade
    )
    if not created:
        raise ValidationError("This class/grade is already offered in the specified academic year.")
    return academic_class


@transaction.atomic
def create_section(*, academic_class, name):
    """Create a section for an AcademicClass."""
    clean_name = name.strip()
    if Section.objects.filter(academic_class=academic_class, name__iexact=clean_name).exists():
        raise ValidationError(f"Section '{clean_name}' already exists for this class.")

    section = Section(academic_class=academic_class, name=clean_name)
    section.full_clean()
    section.save()
    return section


@transaction.atomic
def create_subject(*, name, code, description="", is_active=True):
    """
    Create a new Subject in the reusable catalogue.
    Normalizes code to uppercase and validates uniqueness.
    """
    clean_name = name.strip()
    clean_code = code.strip().upper()

    if not clean_name:
        raise ValidationError({"name": "Subject name is required."})
    if not clean_code:
        raise ValidationError({"code": "Subject code is required."})

    subject = Subject(
        name=clean_name,
        code=clean_code,
        description=description.strip() if description else "",
        is_active=is_active
    )
    subject.full_clean()
    subject.save()
    return subject


@transaction.atomic
def update_subject(subject_id, *, name=None, code=None, description=None, is_active=None):
    """Update fields on an existing Subject."""
    subject = Subject.objects.select_for_update().get(id=subject_id)
    if name is not None:
        subject.name = name.strip()
    if code is not None:
        subject.code = code.strip().upper()
    if description is not None:
        subject.description = description.strip()
    if is_active is not None:
        subject.is_active = is_active

    subject.full_clean()
    subject.save()
    return subject


@transaction.atomic
def allocate_subject_to_class(
    *,
    academic_class,
    subject,
    subject_type=ClassSubject.SubjectType.CORE,
    display_order=None,
    is_active=True
):
    """
    Allocate a Subject to an AcademicClass offering.
    Validates that the subject is active and prevents duplicates.
    """
    if not subject.is_active:
        raise ValidationError({"subject": f"Subject '{subject.name}' is inactive and cannot be allocated."})

    if ClassSubject.objects.filter(academic_class=academic_class, subject=subject).exists():
        raise ValidationError({"subject": f"Subject '{subject.name}' is already allocated to this class."})

    if display_order is None:
        count = ClassSubject.objects.filter(academic_class=academic_class).count()
        display_order = (count + 1) * 10

    allocation = ClassSubject(
        academic_class=academic_class,
        subject=subject,
        subject_type=subject_type,
        display_order=display_order,
        is_active=is_active
    )
    allocation.full_clean()
    allocation.save()
    return allocation


@transaction.atomic
def update_class_subject(allocation_id, *, subject_type=None, display_order=None, is_active=None):
    """Update properties of an existing class-subject allocation."""
    allocation = ClassSubject.objects.select_for_update().get(id=allocation_id)
    if subject_type is not None:
        allocation.subject_type = subject_type
    if display_order is not None:
        allocation.display_order = display_order
    if is_active is not None:
        allocation.is_active = is_active

    allocation.full_clean()
    allocation.save()
    return allocation

