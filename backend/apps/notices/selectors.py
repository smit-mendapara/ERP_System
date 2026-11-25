from typing import Optional
from django.db.models import Q, QuerySet
from django.utils import timezone

from core.targeting import (
    get_body_preview,
    get_current_academic_year,
    get_teacher_assigned_classes,
    visible_to_user,
)
from .models import Notice, NoticeRole, NoticeStatus


def effective_status(notice: Notice, now=None) -> str:
    """Authoritative read-time status computation per spec §5."""
    if now is None:
        now = timezone.now()
    if notice.status == NoticeStatus.DRAFT:
        return NoticeStatus.DRAFT
    if notice.publish_at > now:
        return NoticeStatus.SCHEDULED
    if notice.expire_at is not None and notice.expire_at <= now:
        return NoticeStatus.EXPIRED
    return NoticeStatus.PUBLISHED


def notices_for_user(user, now=None) -> QuerySet:
    """
    Authoritative targeting resolution selector per spec §3.
    Only notices whose effective status is PUBLISHED are returned.
    DRAFT, SCHEDULED, and EXPIRED notices are never returned.
    Resolves the logged-in user's role and computes class-level targeting.
    """
    if now is None:
        now = timezone.now()

    if not user or not user.is_authenticated or not user.is_active:
        return Notice.objects.none()

    # Base candidate pool: non-draft, published, not expired
    base_qs = Notice.objects.filter(
        status__in=[NoticeStatus.PUBLISHED, NoticeStatus.SCHEDULED],
        publish_at__lte=now
    ).filter(
        Q(expire_at__isnull=True) | Q(expire_at__gt=now)
    ).exclude(
        status=NoticeStatus.DRAFT
    ).prefetch_related('target_classes', 'attachments')

    return visible_to_user(
        base_qs,
        user,
        now=now,
        role_field='target_roles',
        class_field='target_classes'
    ).order_by('-publish_at')


def list_management_notices(user, params=None, now=None) -> QuerySet:
    """
    QuerySet for Admin / Principal / Teacher management endpoints.
    - Admin & Principal see all notices (all authors).
    - Teachers only see their own notices (author=user).
    - Supports status, author, search, publish_at_from, publish_at_to filters.
    """
    if now is None:
        now = timezone.now()

    qs = Notice.objects.select_related('author', 'last_edited_by').prefetch_related(
        'target_classes__class_grade',
        'target_classes__academic_year',
        'attachments'
    )

    is_admin = user.is_superuser or user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()
    if not is_admin:
        # Teacher view: restrict to own authored notices
        qs = qs.filter(author=user)

    if not params:
        return qs.order_by('-publish_at')

    status_filter = (params.get('status') or '').strip().upper()
    if status_filter == 'DRAFT':
        qs = qs.filter(status=NoticeStatus.DRAFT)
    elif status_filter == 'SCHEDULED':
        qs = qs.exclude(status=NoticeStatus.DRAFT).filter(publish_at__gt=now)
    elif status_filter == 'PUBLISHED':
        qs = qs.exclude(status=NoticeStatus.DRAFT).filter(
            publish_at__lte=now
        ).filter(
            Q(expire_at__isnull=True) | Q(expire_at__gt=now)
        )
    elif status_filter == 'EXPIRED':
        qs = qs.exclude(status=NoticeStatus.DRAFT).filter(
            expire_at__isnull=False,
            expire_at__lte=now
        )

    author_id = params.get('author')
    if author_id and is_admin:
        qs = qs.filter(author_id=author_id)

    search = (params.get('search') or '').strip()
    if search:
        qs = qs.filter(
            Q(title__icontains=search) | Q(body_markdown__icontains=search)
        )

    publish_at_from = params.get('publish_at_from')
    if publish_at_from:
        qs = qs.filter(publish_at__gte=publish_at_from)

    publish_at_to = params.get('publish_at_to')
    if publish_at_to:
        qs = qs.filter(publish_at__lte=publish_at_to)

    return qs.order_by('-publish_at')
