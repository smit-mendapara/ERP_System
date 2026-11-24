from django.db.models import Count, Q
from students.models import Student
from .models import PassingOutBatch, AlumniProfile


def list_batches(*, is_active: bool | None = None):
    qs = PassingOutBatch.objects.select_related(
        'graduating_academic_year',
        'graduating_class',
        'graduating_class__class_grade',
        'created_by'
    ).annotate(
        alumni_count=Count('alumni_profiles')
    ).order_by('-graduating_academic_year__start_date', 'name')

    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def get_batch_by_id(batch_id: str) -> PassingOutBatch | None:
    return PassingOutBatch.objects.select_related(
        'graduating_academic_year',
        'graduating_class',
        'graduating_class__class_grade',
        'created_by'
    ).annotate(
        alumni_count=Count('alumni_profiles')
    ).filter(id=batch_id).first()


def list_eligible_students_for_promotion(
    *,
    class_id: str | None = None,
    section_id: str | None = None,
    academic_year_id: str | None = None,
    search: str | None = None
):
    """
    Returns students who have status = 'LEFT' and do NOT have an AlumniProfile.
    """
    qs = Student.objects.filter(
        status=Student.StatusChoices.LEFT,
        alumni_profile__isnull=True
    ).prefetch_related('enrolments', 'enrolments__academic_class', 'enrolments__section', 'enrolments__academic_year')

    if class_id:
        qs = qs.filter(enrolments__academic_class_id=class_id)
    if section_id:
        qs = qs.filter(enrolments__section_id=section_id)
    if academic_year_id:
        qs = qs.filter(enrolments__academic_year_id=academic_year_id)
    if search:
        qs = qs.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(admission_number__icontains=search)
        )
    return qs.distinct().order_by('first_name', 'last_name')


def list_alumni_profiles(
    *,
    batch_id: str | None = None,
    city: str | None = None,
    country: str | None = None,
    occupation: str | None = None,
    institution: str | None = None,
    search: str | None = None
):
    """
    Alumni directory listing for administrators and principal.
    """
    qs = AlumniProfile.objects.select_related(
        'student',
        'batch',
        'batch__graduating_academic_year',
        'batch__graduating_class',
        'batch__graduating_class__class_grade',
        'promoted_by'
    ).order_by('-promoted_at')

    if batch_id:
        qs = qs.filter(batch_id=batch_id)
    if city:
        qs = qs.filter(current_city__icontains=city)
    if country:
        qs = qs.filter(current_country__icontains=country)
    if occupation:
        qs = qs.filter(
            Q(occupation_title__icontains=occupation) |
            Q(occupation_organisation__icontains=occupation)
        )
    if institution:
        qs = qs.filter(higher_education_institution__icontains=institution)
    if search:
        qs = qs.filter(
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(student__admission_number__icontains=search) |
            Q(batch__name__icontains=search)
        )
    return qs


def get_alumni_profile_by_id(profile_id: str) -> AlumniProfile | None:
    return AlumniProfile.objects.select_related(
        'student',
        'batch',
        'batch__graduating_academic_year',
        'batch__graduating_class',
        'batch__graduating_class__class_grade',
        'promoted_by'
    ).filter(id=profile_id).first()


def get_alumni_profile_for_user(user) -> AlumniProfile | None:
    """Retrieve AlumniProfile for an authenticated student user."""
    student = getattr(user, 'student_profile', None)
    if not student:
        return None
    return getattr(student, 'alumni_profile', None)


def list_batchmates_for_alumni(alumni_profile: AlumniProfile, search: str | None = None):
    """
    Returns peers in the same batch, excluding self and those with hide_from_directory=True.
    """
    qs = AlumniProfile.objects.filter(
        batch=alumni_profile.batch,
        hide_from_directory=False
    ).exclude(
        id=alumni_profile.id
    ).select_related(
        'student',
        'batch'
    ).order_by('student__first_name', 'student__last_name')

    if search:
        qs = qs.filter(
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(current_city__icontains=search) |
            Q(occupation_organisation__icontains=search)
        )
    return qs


def get_alumni_reports_data():
    """Aggregated analytical statistics for reports tab."""
    total_alumni = AlumniProfile.objects.count()
    total_batches = PassingOutBatch.objects.count()

    batch_counts = list(
        PassingOutBatch.objects.annotate(count=Count('alumni_profiles')).values('id', 'name', 'count').order_by('-count')
    )

    top_cities = list(
        AlumniProfile.objects.exclude(current_city__isnull=True).exclude(current_city='')
        .values('current_city')
        .annotate(count=Count('id'))
        .order_by('-count')[:10]
    )

    top_countries = list(
        AlumniProfile.objects.exclude(current_country__isnull=True).exclude(current_country='')
        .values('current_country')
        .annotate(count=Count('id'))
        .order_by('-count')[:10]
    )

    top_occupations = list(
        AlumniProfile.objects.exclude(occupation_organisation__isnull=True).exclude(occupation_organisation='')
        .values('occupation_organisation')
        .annotate(count=Count('id'))
        .order_by('-count')[:10]
    )

    top_institutions = list(
        AlumniProfile.objects.exclude(higher_education_institution__isnull=True).exclude(higher_education_institution='')
        .values('higher_education_institution')
        .annotate(count=Count('id'))
        .order_by('-count')[:10]
    )

    recent_promotions = list(
        AlumniProfile.objects.select_related('student', 'batch', 'promoted_by')
        .order_by('-promoted_at')[:15]
    )

    return {
        'total_alumni': total_alumni,
        'total_batches': total_batches,
        'batch_counts': batch_counts,
        'top_cities': top_cities,
        'top_countries': top_countries,
        'top_occupations': top_occupations,
        'top_institutions': top_institutions,
        'recent_promotions': [
            {
                'id': str(p.id),
                'student_name': f"{p.student.first_name} {p.student.last_name}".strip(),
                'admission_number': p.student.admission_number,
                'batch_name': p.batch.name,
                'promoted_by_name': p.promoted_by.get_full_name() or p.promoted_by.username,
                'promoted_at': str(p.promoted_at),
            }
            for p in recent_promotions
        ],
    }
