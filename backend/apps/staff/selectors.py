from django.db.models import Q
from .models import (
    StaffCategory,
    Department,
    Designation,
    Staff,
    ClassTeacherAssignment,
    SubjectTeacherAssignment
)
from .services import ensure_default_staff_data


def list_staff_categories(*, is_active=None, is_teaching=None):
    """List staff categories with optional active and teaching filters."""
    ensure_default_staff_data()
    qs = StaffCategory.objects.all()
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    if is_teaching is not None:
        qs = qs.filter(is_teaching=is_teaching)
    return qs.order_by('name')


def list_departments(*, is_active=None):
    """List school departments."""
    ensure_default_staff_data()
    qs = Department.objects.all()
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs.order_by('name')


def list_designations(*, department_id=None, is_active=None):
    """List designations optionally filtered by department."""
    ensure_default_staff_data()
    qs = Designation.objects.select_related('department').all()
    if department_id:
        qs = qs.filter(department_id=department_id)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs.order_by('name')


def list_staff(
    *,
    search=None,
    category_id=None,
    department_id=None,
    designation_id=None,
    employment_type=None,
    employment_status=None,
    is_active=None,
    is_teaching=None
):
    """
    List staff members with search and multi-attribute filters.
    """
    qs = Staff.objects.select_related('category', 'department', 'designation', 'user').all()

    if search:
        search = search.strip()
        qs = qs.filter(
            Q(full_name__icontains=search) |
            Q(employee_id__icontains=search) |
            Q(mobile_number__icontains=search) |
            Q(email__icontains=search)
        )

    if category_id:
        qs = qs.filter(category_id=category_id)

    if department_id:
        qs = qs.filter(department_id=department_id)

    if designation_id:
        qs = qs.filter(designation_id=designation_id)

    if employment_type:
        qs = qs.filter(employment_type=employment_type)

    if employment_status:
        qs = qs.filter(employment_status=employment_status)

    if is_active is not None:
        qs = qs.filter(is_active=is_active)

    if is_teaching is not None:
        qs = qs.filter(category__is_teaching=is_teaching)

    return qs.order_by('employee_id')


def get_staff_by_id(staff_id):
    """Retrieve staff member by UUID."""
    return Staff.objects.select_related(
        'category',
        'department',
        'designation',
        'user'
    ).filter(id=staff_id).first()


def list_class_teacher_assignments(*, academic_year_id=None, teacher_id=None, section_id=None):
    """Retrieve class teacher assignments."""
    qs = ClassTeacherAssignment.objects.select_related(
        'academic_year',
        'section',
        'section__academic_class',
        'section__academic_class__class_grade',
        'teacher',
        'teacher__category'
    ).all()

    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if teacher_id:
        qs = qs.filter(teacher_id=teacher_id)
    if section_id:
        qs = qs.filter(section_id=section_id)

    return qs.order_by('academic_year', 'section')


def list_subject_teacher_assignments(
    *,
    academic_year_id=None,
    academic_class_id=None,
    section_id=None,
    subject_id=None,
    teacher_id=None
):
    """Retrieve subject teacher assignments."""
    qs = SubjectTeacherAssignment.objects.select_related(
        'academic_year',
        'academic_class',
        'academic_class__class_grade',
        'section',
        'subject',
        'teacher',
        'teacher__category'
    ).all()

    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if academic_class_id:
        qs = qs.filter(academic_class_id=academic_class_id)
    if section_id:
        qs = qs.filter(section_id=section_id)
    if subject_id:
        qs = qs.filter(subject_id=subject_id)
    if teacher_id:
        qs = qs.filter(teacher_id=teacher_id)

    return qs.order_by('academic_year', 'academic_class', 'section', 'subject')

