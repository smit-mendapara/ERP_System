import datetime
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsSchoolAdmin,
    IsSchoolAdminOrReadOnly,
    IsAuthenticatedApplicationUser,
)
from .models import Holiday, HolidayCategory
from .selectors import (
    list_holiday_categories,
    list_holidays,
    get_holiday_by_id,
    get_holiday_calendar_events,
)
from .serializers import (
    HolidayCategorySerializer,
    HolidayListSerializer,
    HolidayDetailSerializer,
    HolidayCreateSerializer,
    HolidayUpdateSerializer,
    CopyHolidaysPreviewInputSerializer,
    CopyHolidaysConfirmInputSerializer,
)
from .services import (
    ensure_default_holiday_categories,
    check_attendance_conflicts_for_dates,
    create_holiday,
    update_holiday,
    copy_holidays_preview,
    copy_holidays_confirm,
    AttendanceConflictError,
)


class HolidayCategoryViewSet(viewsets.ModelViewSet):
    """
    CRUD endpoints for Holiday Categories.
    School Admin has full management access; authenticated staff have read-only access.
    """
    serializer_class = HolidayCategorySerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        # Ensure initial categories exist
        ensure_default_holiday_categories()
        is_active = self.request.query_params.get('is_active')
        active_bool = is_active.lower() == 'true' if is_active is not None else None
        return list_holiday_categories(is_active=active_bool)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete category because historical holidays depend on it. Deactivate it instead."},
                status=status.HTTP_400_BAD_REQUEST
            )
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        category = self.get_object()
        category.is_active = not category.is_active
        category.save(update_fields=['is_active', 'updated_at'])
        return Response(HolidayCategorySerializer(category).data, status=status.HTTP_200_OK)


class HolidayViewSet(viewsets.ModelViewSet):
    """
    CRUD endpoints for Holidays.
    School Admin has full management access; authenticated staff have read-only access.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return HolidayDetailSerializer
        if self.action == 'create':
            return HolidayCreateSerializer
        if self.action in ['update', 'partial_update']:
            return HolidayUpdateSerializer
        return HolidayListSerializer

    def get_queryset(self):
        academic_year_id = self.request.query_params.get('academic_year')
        category_id = self.request.query_params.get('category')
        month = self.request.query_params.get('month')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        is_active = self.request.query_params.get('is_active')
        active_bool = is_active.lower() == 'true' if is_active is not None else None
        search = self.request.query_params.get('search')

        return list_holidays(
            academic_year_id=academic_year_id,
            category_id=category_id,
            month=month,
            start_date=start_date,
            end_date=end_date,
            is_active=active_bool,
            search=search
        )

    def create(self, request, *args, **kwargs):
        serializer = HolidayCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = create_holiday(
                name=data['name'],
                category_id=data['category'],
                academic_year_id=data['academic_year'],
                start_date=data['start_date'],
                end_date=data.get('end_date'),
                description=data.get('description', ''),
                is_active=data.get('is_active', True),
                user=request.user,
                confirm_attendance_conflict=data.get('confirm_attendance_conflict', False)
            )

            if isinstance(result, list):
                res_serializer = HolidayListSerializer(result, many=True)
                return Response(res_serializer.data, status=status.HTTP_201_CREATED)
            else:
                res_serializer = HolidayDetailSerializer(result)
                return Response(res_serializer.data, status=status.HTTP_201_CREATED)
        except AttendanceConflictError as e:
            return Response(
                {
                    "attendance_conflict": True,
                    "conflict_info": e.conflict_info,
                    "detail": e.message,
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except DjangoValidationError as e:
            return Response(
                e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        serializer = HolidayUpdateSerializer(data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        pk = kwargs.get('pk')

        try:
            holiday = update_holiday(
                holiday_id=pk,
                name=data.get('name'),
                category_id=data.get('category'),
                start_date=data.get('start_date'),
                end_date=data.get('end_date'),
                description=data.get('description'),
                is_active=data.get('is_active'),
                user=request.user,
                confirm_attendance_conflict=data.get('confirm_attendance_conflict', False)
            )
            return Response(HolidayDetailSerializer(holiday).data, status=status.HTTP_200_OK)
        except AttendanceConflictError as e:
            return Response(
                {
                    "attendance_conflict": True,
                    "conflict_info": e.conflict_info,
                    "detail": e.message,
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except DjangoValidationError as e:
            return Response(
                e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], url_path='attendance-conflicts')
    def attendance_conflicts(self, request, pk=None):
        holiday = self.get_object()
        conflicts = check_attendance_conflicts_for_dates(holiday.start_date, holiday.end_date)
        return Response(conflicts, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='check-conflicts')
    def check_conflicts(self, request):
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date') or start_date
        if not start_date:
            return Response({"detail": "start_date is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            s_date = datetime.date.fromisoformat(start_date)
            e_date = datetime.date.fromisoformat(end_date)
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        conflicts = check_attendance_conflicts_for_dates(s_date, e_date)
        return Response(conflicts, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        holiday = self.get_object()
        holiday.is_active = not holiday.is_active
        holiday.updated_by = request.user
        holiday.save(update_fields=['is_active', 'updated_by', 'updated_at'])
        return Response(HolidayDetailSerializer(holiday).data, status=status.HTTP_200_OK)


class HolidayCalendarView(APIView):
    """
    Calendar view endpoint providing active holiday events within a date range.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        academic_year_id = request.query_params.get('academic_year')

        if not start_date or not end_date:
            return Response(
                {"detail": "start_date and end_date query parameters are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            s_date = datetime.date.fromisoformat(start_date)
            e_date = datetime.date.fromisoformat(end_date)
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        events = get_holiday_calendar_events(
            start_date=s_date,
            end_date=e_date,
            academic_year_id=academic_year_id
        )
        return Response(events, status=status.HTTP_200_OK)


class CopyHolidaysPreviewView(APIView):
    """
    Preview holidays to be copied from source academic year to destination academic year.
    Calculates destination dates and surfaces overlaps or conflicts.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = CopyHolidaysPreviewInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            preview = copy_holidays_preview(
                source_year_id=data['source_year_id'],
                destination_year_id=data['destination_year_id']
            )
            return Response(preview, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CopyHolidaysConfirmView(APIView):
    """
    Atomically copy confirmed holidays to destination academic year.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = CopyHolidaysConfirmInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = copy_holidays_confirm(
                destination_year_id=data['destination_year_id'],
                selected_holidays=data['selected_holidays'],
                user=request.user,
                confirm_attendance_conflicts=data.get('confirm_attendance_conflicts', False)
            )
            return Response(result, status=status.HTTP_201_CREATED)
        except AttendanceConflictError as e:
            return Response(
                {
                    "attendance_conflict": True,
                    "conflict_info": e.conflict_info,
                    "detail": e.message,
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except DjangoValidationError as e:
            return Response(
                e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
