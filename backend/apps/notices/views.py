from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from academics.models import AcademicClass
from .models import Notice, NoticeAttachment
from .permissions import IsNoticePublisher
from .selectors import (
    list_management_notices,
    notices_for_user,
    get_teacher_assigned_classes,
)
from .serializers import (
    NoticeListAdminSerializer,
    NoticeDetailAdminSerializer,
    NoticeCreateUpdateSerializer,
    NoticeAttachmentSerializer,
    NoticeAttachmentUploadSerializer,
    PortalNoticeListSerializer,
    PortalNoticeDetailSerializer,
    ClassTargetSerializer,
)
from .services import (
    create_notice,
    update_notice,
    delete_notice,
    add_notice_attachment,
    delete_notice_attachment,
)


class NoticePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class NoticeViewSet(viewsets.ModelViewSet):
    """
    Admin, Principal, and Teacher management endpoints under /api/v1/notices/.
    - Admin & Principal have full visibility and management of all notices.
    - Teachers can only view, create, edit, and delete their own notices for assigned classes.
    """
    permission_classes = [IsAuthenticated, IsNoticePublisher]
    pagination_class = NoticePagination
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return list_management_notices(self.request.user, self.request.query_params)

    def get_serializer_class(self):
        if self.action == 'list':
            return NoticeListAdminSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return NoticeCreateUpdateSerializer
        return NoticeDetailAdminSerializer

    def create(self, request, *args, **kwargs):
        serializer = NoticeCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            notice = create_notice(
                user=request.user,
                **serializer.validated_data
            )
            out = NoticeDetailAdminSerializer(notice, context={'request': request})
            return Response(out.data, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def update(self, request, *args, **kwargs):
        notice = self.get_object()
        serializer = NoticeCreateUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            updated_notice = update_notice(
                notice=notice,
                user=request.user,
                **serializer.validated_data
            )
            out = NoticeDetailAdminSerializer(updated_notice, context={'request': request})
            return Response(out.data)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def destroy(self, request, *args, **kwargs):
        notice = self.get_object()
        try:
            delete_notice(notice=notice, user=request.user)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    @action(detail=True, methods=['post'], url_path='attachments', parser_classes=[MultiPartParser, FormParser])
    def upload_attachment(self, request, pk=None):
        notice = self.get_object()
        serializer = NoticeAttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            attachment = add_notice_attachment(
                notice=notice,
                file=serializer.validated_data['file'],
                order=serializer.validated_data.get('order', 0),
                user=request.user
            )
            out = NoticeAttachmentSerializer(attachment, context={'request': request})
            return Response(out.data, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    @action(detail=True, methods=['delete'], url_path=r'attachments/(?P<attachment_id>[^/.]+)')
    def remove_attachment(self, request, pk=None, attachment_id=None):
        notice = self.get_object()
        attachment = get_object_or_404(NoticeAttachment, id=attachment_id, notice=notice)
        try:
            delete_notice_attachment(attachment=attachment, user=request.user)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    @action(detail=False, methods=['get'], url_path='assigned-classes')
    def assigned_classes(self, request):
        """Helper endpoint for the notice authoring form to get accessible classes."""
        user = request.user
        is_admin = user.is_superuser or user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()
        if is_admin:
            classes = AcademicClass.objects.select_related('class_grade', 'academic_year').filter(
                academic_year__is_active=True
            ).order_by('class_grade__display_order')
        else:
            classes = get_teacher_assigned_classes(user).select_related('class_grade', 'academic_year')
        return Response(ClassTargetSerializer(classes, many=True).data)


class PortalNoticeViewSet(viewsets.ViewSet):
    """
    Read-only public portal feed under /api/v1/portal/notices/.
    Resolves the logged-in user's role and computes class-level targeting server-side (§3).
    No read tracking of any kind.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = NoticePagination

    def list(self, request):
        qs = notices_for_user(request.user)

        search = (request.query_params.get('search') or '').strip()
        if search:
            from django.db.models import Q
            qs = qs.filter(Q(title__icontains=search) | Q(body_markdown__icontains=search))

        paginator = NoticePagination()
        page = paginator.paginate_queryset(qs, request)
        if page is not None:
            serializer = PortalNoticeListSerializer(page, many=True, context={'request': request})
            return paginator.get_paginated_response(serializer.data)

        serializer = PortalNoticeListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        # Must be in user's targeted notices
        user_notices = notices_for_user(request.user)
        notice = user_notices.filter(id=pk).first()
        if not notice:
            raise NotFound("Notice not found or not accessible.")

        serializer = PortalNoticeDetailSerializer(notice, context={'request': request})
        return Response(serializer.data)
