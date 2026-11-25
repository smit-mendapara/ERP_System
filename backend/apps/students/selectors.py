from django.db.models import Q, Prefetch
from .models import Student, StudentEnrolment, StudentDocument


def list_students(
    *,
    search=None,
    academic_year_id=None,
    academic_class_id=None,
    section_id=None,
    status=None
):
    """
    Retrieve students with optional filtering and search across names and admission number.
    Optimized with prefetching of current active enrolment.
    """
    qs = Student.objects.all().prefetch_related(
        Prefetch(
            'enrolments',
            queryset=StudentEnrolment.objects.select_related(
                'academic_year',
                'academic_class',
                'academic_class__class_grade',
                'section'
            ).order_by('-academic_year__start_date'),
            to_attr='prefetched_enrolments'
        )
    )

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(admission_number__icontains=term) |
            Q(first_name__icontains=term) |
            Q(last_name__icontains=term) |
            Q(middle_name__icontains=term)
        )

    if status:
        qs = qs.filter(status=status)

    if academic_year_id:
        qs = qs.filter(enrolments__academic_year_id=academic_year_id)

    if academic_class_id:
        qs = qs.filter(enrolments__academic_class_id=academic_class_id)

    if section_id:
        qs = qs.filter(enrolments__section_id=section_id)

    return qs.distinct().order_by('last_name', 'first_name')


def get_student_detail(student_id):
    """Retrieve full student record with enrolment history and uploaded documents."""
    return Student.objects.select_related(
        'user',
        'family',
        'family__primary_guardian',
        'family__primary_guardian__user',
    ).prefetch_related(
        Prefetch(
            'enrolments',
            queryset=StudentEnrolment.objects.select_related(
                'academic_year',
                'academic_class',
                'academic_class__class_grade',
                'section'
            ).order_by('-academic_year__start_date')
        ),
        'documents',
        'admission_invitations',
    ).get(id=student_id)


def list_student_enrolments(student_id):
    """Retrieve enrolment history for a student."""
    return StudentEnrolment.objects.filter(
        student_id=student_id
    ).select_related(
        'academic_year',
        'academic_class',
        'academic_class__class_grade',
        'section'
    ).order_by('-academic_year__start_date')


def list_student_documents(student_id):
    """Retrieve all uploaded documents for a student."""
    return StudentDocument.objects.filter(
        student_id=student_id
    ).order_by('-uploaded_at')


def get_roll_number_assignment_status(*, academic_year_id, academic_class_id, section_id):
    """
    Retrieve current roll number assignment statistics and student roster
    for a given academic year, class, and section cohort.
    """
    enrolments = StudentEnrolment.objects.filter(
        academic_year_id=academic_year_id,
        academic_class_id=academic_class_id,
        section_id=section_id,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    ).select_related('student').order_by('roll_number', 'student__last_name', 'student__first_name')

    total_enrolled = enrolments.count()
    assigned = [e for e in enrolments if (e.roll_number or "").strip()]
    awaiting = [e for e in enrolments if not (e.roll_number or "").strip()]

    students_list = [
        {
            'enrolment_id': str(e.id),
            'student_id': str(e.student_id),
            'student_name': e.student.full_name,
            'admission_number': e.student.admission_number,
            'roll_number': e.roll_number or None,
            'has_roll_number': bool((e.roll_number or "").strip())
        }
        for e in enrolments
    ]

    return {
        'total_enrolled': total_enrolled,
        'already_assigned_count': len(assigned),
        'awaiting_assignment_count': len(awaiting),
        'students': students_list
    }


