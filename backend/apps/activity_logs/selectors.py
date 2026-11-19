from django.db.models import Q, QuerySet
from .models import ActivityLog


def get_activity_logs(
    *,
    search: str = "",
    module: str = "",
    action: str = "",
    actor_id: str = "",
    entity_type: str = "",
    date_from: str = "",
    date_to: str = "",
) -> QuerySet[ActivityLog]:
    """
    Retrieve filtered activity logs with select_related for actor.
    """
    qs = ActivityLog.objects.select_related('actor').all()

    if search:
        search = search.strip()
        qs = qs.filter(
            Q(actor_name__icontains=search) |
            Q(actor_username__icontains=search) |
            Q(description__icontains=search) |
            Q(entity_display__icontains=search) |
            Q(entity_id__icontains=search)
        )

    if module:
        qs = qs.filter(module=module)

    if action:
        qs = qs.filter(action=action)

    if actor_id:
        qs = qs.filter(actor_id=actor_id)

    if entity_type:
        qs = qs.filter(entity_type=entity_type)

    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)

    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    return qs.order_by('-created_at')


def get_activity_log_by_id(log_id: str) -> ActivityLog:
    """
    Retrieve single activity log entry by UUID.
    """
    return ActivityLog.objects.select_related('actor').get(pk=log_id)
