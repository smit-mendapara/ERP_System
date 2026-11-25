import datetime
from typing import List, Dict, Any, Callable
from django.core.exceptions import ValidationError
from django.utils import timezone

from core.targeting import visible_to_user
from holidays.models import Holiday
from .models import Event, EventStatus


class CalendarSourceRegistry:
    """
    Extensible registry for calendar sources.
    External modules (e.g. Examination) can register their own source fetcher
    without modifying Event or Holiday code.
    """
    def __init__(self):
        self._sources: List[Callable[[Any, datetime.datetime, datetime.datetime], List[Dict[str, Any]]]] = []

    def register(self, source_fetcher: Callable[[Any, datetime.datetime, datetime.datetime], List[Dict[str, Any]]]):
        """Register a new calendar source fetcher callable."""
        if source_fetcher not in self._sources:
            self._sources.append(source_fetcher)

    def unregister(self, source_fetcher: Callable):
        """Unregister a calendar source fetcher callable (useful for tests)."""
        if source_fetcher in self._sources:
            self._sources.remove(source_fetcher)

    def get_items(self, user, date_from: datetime.datetime, date_to: datetime.datetime) -> List[Dict[str, Any]]:
        """Collect and sort items from all registered sources by start_at asc."""
        items: List[Dict[str, Any]] = []
        for fetcher in self._sources:
            items.extend(fetcher(user, date_from, date_to))

        # Sort all aggregated items by start_at ascending
        return sorted(items, key=lambda x: x.get('start_at', ''))


calendar_registry = CalendarSourceRegistry()


def event_calendar_source(user, date_from: datetime.datetime, date_to: datetime.datetime) -> List[Dict[str, Any]]:
    """
    Fetches events visible to the user (PUBLISHED and CANCELLED, excluding DRAFT)
    intersecting the requested date range.
    """
    base_qs = Event.objects.filter(
        status__in=[EventStatus.PUBLISHED, EventStatus.CANCELLED],
        start_at__lte=date_to,
        end_at__gte=date_from
    ).prefetch_related('audience_classes')

    # Apply targeting resolution
    targeted_qs = visible_to_user(
        base_qs,
        user,
        role_field='audience_roles',
        class_field='audience_classes'
    )

    items = []
    for event in targeted_qs:
        items.append({
            "id": f"event:{event.id}",
            "source": "event",
            "title": event.title,
            "start_at": event.start_at.isoformat(),
            "end_at": event.end_at.isoformat(),
            "is_all_day": event.is_all_day,
            "category": event.category,
            "location": event.location or None,
            "status": event.status,
            "detail_url": f"/portal/events/{event.id}",
        })
    return items


def holiday_calendar_source(user, date_from: datetime.datetime, date_to: datetime.datetime) -> List[Dict[str, Any]]:
    """
    Fetches active holidays in the requested date range.
    Holidays are read-only and visible to all users.
    """
    start_date = date_from.date() if isinstance(date_from, datetime.datetime) else date_from
    end_date = date_to.date() if isinstance(date_to, datetime.datetime) else date_to

    holidays = Holiday.objects.filter(
        is_active=True,
        start_date__lte=end_date,
        end_date__gte=start_date
    ).order_by('start_date')

    current_tz = timezone.get_current_timezone()
    items = []
    for holiday in holidays:
        # Convert date to timezone-aware datetime spanning the day(s)
        dt_start = timezone.make_aware(datetime.datetime.combine(holiday.start_date, datetime.time.min), current_tz)
        dt_end = timezone.make_aware(datetime.datetime.combine(holiday.end_date, datetime.time.max), current_tz)
        items.append({
            "id": f"holiday:{holiday.id}",
            "source": "holiday",
            "title": holiday.name,
            "start_at": dt_start.isoformat(),
            "end_at": dt_end.isoformat(),
            "is_all_day": True,
            "category": "HOLIDAY",
            "location": None,
            "status": "PUBLISHED",
            "detail_url": "",
        })
    return items


# Register the default sources
calendar_registry.register(event_calendar_source)
calendar_registry.register(holiday_calendar_source)


def calendar_items_for_user(user, date_from: datetime.datetime, date_to: datetime.datetime) -> List[Dict[str, Any]]:
    """
    Main aggregator service querying all registered calendar sources.
    Validates range <= 366 days and returns merged, sorted calendar items.
    """
    if date_to < date_from:
        raise ValidationError({"date_to": "End date cannot be earlier than start date."})

    delta = date_to - date_from
    if delta.days > 366:
        raise ValidationError({"range": "Date range cannot exceed 366 days."})

    return calendar_registry.get_items(user, date_from, date_to)
