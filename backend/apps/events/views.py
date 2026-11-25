import datetime
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.targeting import visible_to_user
from .aggregator import calendar_items_for_user
from .models import Event, EventAttachment, EventStatus
from .permissions import (
    IsEventPublisher,
    is_school_admin_user,
    is_principal_user,
    is_teacher_user,
)
from .serializers import (
    CalendarItemSerializer,
    EventAttachmentSerializer,
    EventCancelSerializer,
    EventCreateUpdateSerializer,
    EventDetailAdminSerializer,
    EventListAdminSerializer,
    PortalEventDetailSerializer,
    PortalEventListSerializer,
)
from .services import (
    add_event_attachment,
    cancel_event,
    create_event,
    delete_event,
    delete_event_attachment,
    update_event,
)


def parse_iso_datetime(val: str):
    if not val:
        return None
    val = val.strip()
    # When '+' in timezone offset like +00:00 is decoded in query params as a space, restore '+'
    if ' ' in val and not val.endswith('Z'):
        parts = val.rsplit(' ', 1)
        if len(parts) == 2 and (':' in parts[1] or (len(parts[1]) in (2, 4) and parts[1].isdigit())):
            val = f"{parts[0]}+{parts[1]}"
    dt = parse_datetime(val)
    if dt is not None:
        return dt
    d = parse_date(val)
    if d is not None:
        return datetime.datetime.combine(d, datetime.time.min)
    try:
        return datetime.datetime.fromisoformat(val)
    except Exception:
        return None


class EventViewSet(viewsets.ModelViewSet):
    """
    Management ViewSet for Events.
    - Admin & Principal have full access to all events.
    - Teachers can only view, create, edit, cancel, and delete their own authored events.
    """
    permission_classes = [IsAuthenticated, IsEventPublisher]

    def get_queryset(self):
        user = self.request.user
        qs = Event.objects.select_related('author', 'cancelled_by', 'last_edited_by').prefetch_related(
            'audience_classes__class_grade',
            'attachments',
        )

        is_admin = is_school_admin_user(user) or is_principal_user(user)
        if not is_admin:
            # Teacher only sees own authored events
            qs = qs.filter(author=user)

        params = self.request.query_params
        status_filter = (params.get('status') or '').strip().upper()
        if status_filter in [EventStatus.DRAFT, EventStatus.PUBLISHED, EventStatus.CANCELLED]:
            qs = qs.filter(status=status_filter)

        category_filter = (params.get('category') or '').strip().upper()
        if category_filter:
            qs = qs.filter(category=category_filter)

        role_filter = (params.get('audience_role') or '').strip().upper()
        if role_filter:
            qs = qs.filter(audience_roles__contains=[role_filter])

        date_from = params.get('date_from')
        if date_from:
            try:
                dt_from = parse_iso_datetime(date_from)
                if dt_from:
                    qs = qs.filter(start_at__gte=dt_from)
            except Exception:
                pass

        date_to = params.get('date_to')
        if date_to:
            try:
                dt_to = parse_iso_datetime(date_to)
                if dt_to:
                    qs = qs.filter(start_at__lte=dt_to)
            except Exception:
                pass

        search = (params.get('search') or '').strip()
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(description_markdown__icontains=search))

        return qs.order_by('start_at')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return EventCreateUpdateSerializer
        if self.action == 'retrieve':
            return EventDetailAdminSerializer
        return EventListAdminSerializer

    def create(self, request, *args, **kwargs):
        serializer = EventCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        save_as_draft = validated.pop('save_as_draft', False)
        audience_classes = validated.pop('audience_classes', [])

        try:
            event = create_event(
                title=validated['title'],
                description_markdown=validated.get('description_markdown', ''),
                category=validated['category'],
                start_at=validated['start_at'],
                end_at=validated['end_at'],
                is_all_day=validated.get('is_all_day', False),
                location=validated.get('location', ''),
                audience_roles=validated['audience_roles'],
                audience_classes=audience_classes,
                save_as_draft=save_as_draft,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

        detail_serializer = EventDetailAdminSerializer(event, context={'request': request})
        return Response(detail_serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        event = self.get_object()
        serializer = EventCreateUpdateSerializer(data=request.data, partial=(self.action == 'partial_update'))
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        try:
            updated_event = update_event(
                event=event,
                data=validated,
                user=request.user,
                attachments_changed=False,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

        detail_serializer = EventDetailAdminSerializer(updated_event, context={'request': request})
        return Response(detail_serializer.data)

    def destroy(self, request, *args, **kwargs):
        event = self.get_object()
        try:
            delete_event(event=event, user=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        event = self.get_object()
        serializer = EventCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data['cancel_reason']

        try:
            cancelled_event = cancel_event(event=event, cancel_reason=reason, user=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

        detail_serializer = EventDetailAdminSerializer(cancelled_event, context={'request': request})
        return Response(detail_serializer.data)

    @action(detail=True, methods=['post'], url_path='attachments')
    def upload_attachment(self, request, pk=None):
        event = self.get_object()
        file_obj = request.FILES.get('file')
        if not file_obj:
            raise DRFValidationError({"file": "File is required."})

        try:
            attachment = add_event_attachment(event=event, file=file_obj, user=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

        att_serializer = EventAttachmentSerializer(attachment, context={'request': request})
        return Response(att_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path=r'attachments/(?P<att_id>[^/.]+)')
    def delete_attachment(self, request, pk=None, att_id=None):
        event = self.get_object()
        attachment = get_object_or_404(EventAttachment, id=att_id, event=event)

        try:
            delete_event_attachment(attachment=attachment, user=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CalendarView(APIView):
    """
    Read-only Calendar aggregator endpoint merging Event + Holiday Master.
    Accessible to all authenticated users.
    Query parameters:
    - from: start ISO timestamp or date (required)
    - to: end ISO timestamp or date (required)
    - range max: 366 days
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from_str = request.query_params.get('from')
        to_str = request.query_params.get('to')

        if not from_str or not to_str:
            raise DRFValidationError({"params": "Both 'from' and 'to' query parameters are required."})

        try:
            dt_from = parse_iso_datetime(from_str)
            dt_to = parse_iso_datetime(to_str)
            if not dt_from or not dt_to:
                raise ValueError("Could not parse timestamp")
        except Exception as exc:
            raise DRFValidationError({"params": f"Invalid date format: {str(exc)}"})

        if timezone.is_naive(dt_from):
            dt_from = timezone.make_aware(dt_from, timezone.get_current_timezone())
        if timezone.is_naive(dt_to):
            dt_to = timezone.make_aware(dt_to, timezone.get_current_timezone())

        try:
            items = calendar_items_for_user(request.user, dt_from, dt_to)
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

        serializer = CalendarItemSerializer(items, many=True)
        return Response(serializer.data)


class PortalEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Portal feed of visible events for the logged-in user.
    Shows PUBLISHED and CANCELLED events matching role and class targeting.
    Returns 404 for events outside the user's audience scope.
    """
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        base_qs = Event.objects.filter(
            status__in=[EventStatus.PUBLISHED, EventStatus.CANCELLED]
        ).prefetch_related('attachments', 'audience_classes')

        targeted_qs = visible_to_user(
            base_qs,
            user,
            role_field='audience_roles',
            class_field='audience_classes'
        )

        params = self.request.query_params
        category = (params.get('category') or '').strip().upper()
        if category:
            targeted_qs = targeted_qs.filter(category=category)

        date_from = params.get('date_from')
        if date_from:
            try:
                dt_from = parse_iso_datetime(date_from)
                if dt_from:
                    targeted_qs = targeted_qs.filter(start_at__gte=dt_from)
            except Exception:
                pass

        date_to = params.get('date_to')
        if date_to:
            try:
                dt_to = parse_iso_datetime(date_to)
                if dt_to:
                    targeted_qs = targeted_qs.filter(start_at__lte=dt_to)
            except Exception:
                pass

        search = (params.get('search') or '').strip()
        if search:
            targeted_qs = targeted_qs.filter(
                Q(title__icontains=search) | Q(description_markdown__icontains=search)
            )

        return targeted_qs.order_by('start_at')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PortalEventDetailSerializer
        return PortalEventListSerializer
