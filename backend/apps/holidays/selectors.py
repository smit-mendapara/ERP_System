import datetime
from django.db.models import Q, F
from .models import Holiday, HolidayCategory


def list_holiday_categories(*, is_active=None):
    """
    List holiday categories with optional active status filtering.
    """
    qs = HolidayCategory.objects.all().order_by('name')
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def list_holidays(
    *,
    academic_year_id=None,
    category_id=None,
    month=None,
    start_date=None,
    end_date=None,
    is_active=None,
    search=None
):
    """
    List holidays with comprehensive filtering, search, and ordering.
    """
    qs = Holiday.objects.all().select_related(
        'category',
        'academic_year',
        'created_by',
        'updated_by'
    ).order_by('start_date', 'name')

    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if category_id:
        qs = qs.filter(category_id=category_id)
    if month:
        try:
            m = int(month)
            if 1 <= m <= 12:
                qs = qs.filter(
                    Q(start_date__month=m) |
                    Q(end_date__month=m) |
                    Q(
                        start_date__month__lte=m,
                        end_date__month__gte=m,
                        start_date__year=F('end_date__year')
                    ) |
                    Q(
                        start_date__year__lt=F('end_date__year'),
                        start_date__month__lte=m
                    ) |
                    Q(
                        start_date__year__lt=F('end_date__year'),
                        end_date__month__gte=m
                    )
                )
        except (ValueError, TypeError):
            pass
    if start_date:
        qs = qs.filter(end_date__gte=start_date)
    if end_date:
        qs = qs.filter(start_date__lte=end_date)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    if search:
        search = search.strip()
        qs = qs.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search) |
            Q(category__name__icontains=search)
        )

    return qs


def get_holiday_by_id(holiday_id):
    """
    Retrieve single holiday by UUID.
    """
    return Holiday.objects.select_related(
        'category',
        'academic_year',
        'created_by',
        'updated_by'
    ).get(id=holiday_id)


def get_holiday_calendar_events(*, start_date, end_date, academic_year_id=None):
    """
    Retrieve active holidays overlapping [start_date, end_date] formatted for calendar display.
    """
    if isinstance(start_date, str):
        start_date = datetime.date.fromisoformat(start_date)
    if isinstance(end_date, str):
        end_date = datetime.date.fromisoformat(end_date)

    qs = Holiday.objects.filter(
        is_active=True,
        start_date__lte=end_date,
        end_date__gte=start_date
    ).select_related('category', 'academic_year').order_by('start_date')

    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)

    events = []
    for h in qs:
        events.append({
            "id": str(h.id),
            "name": h.name,
            "category_id": str(h.category.id),
            "category_name": h.category.name,
            "category_code": h.category.code,
            "start_date": h.start_date.isoformat(),
            "end_date": h.end_date.isoformat(),
            "duration_days": h.duration_days,
            "is_multi_day": h.is_multi_day,
            "description": h.description,
            "academic_year_id": str(h.academic_year.id),
            "academic_year_name": h.academic_year.name,
        })
    return events


def get_active_holiday_for_date(target_date):
    """
    Return the active holiday for a given calendar date, or None.
    Used by attendance validation and sheet generation.
    """
    if isinstance(target_date, str):
        target_date = datetime.date.fromisoformat(target_date)

    return Holiday.objects.filter(
        start_date__lte=target_date,
        end_date__gte=target_date,
        is_active=True
    ).select_related('category', 'academic_year').first()

