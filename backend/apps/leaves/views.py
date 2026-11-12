import csv
import mimetypes
from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError
from django.http import HttpResponse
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
from academics.models import AcademicYear
from staff.models import Staff
from .models import (
    LeaveType,
    StaffLeaveAllocation,
    LeaveApplication,
    LeaveLedgerEntry,
)
from .selectors import (
    list_leave_types,
    get_leave_type_by_id,
    list_staff_allocations,
    list_leave_applications,
    get_leave_application_by_id,
    get_staff_leave_balances_summary,
    get_leave_dashboard_metrics,
)
from .serializers import (
    LeaveTypeSerializer,
    StaffLeaveAllocationSerializer,
    BulkStaffAllocationInputSerializer,
    CalculateDaysInputSerializer,
    LeaveApplicationListSerializer,
    LeaveApplicationDetailSerializer,
    LeaveApplicationCreateSerializer,
    LeaveApprovalInputSerializer,
    LeaveRejectionInputSerializer,
    LeaveCancellationRequestSerializer,
    LeaveCancellationDecisionSerializer,
)
from .services import (
    ensure_default_leave_types,
    calculate_chargeable_leave_days,
    get_or_create_staff_allocation,
    get_staff_leave_balance,
    check_attendance_conflicts_for_leave,
    create_leave_application,
    approve_leave_application,
    reject_leave_application,
    request_leave_cancellation,
    decide_leave_cancellation,
    AttendanceConflictError,
)


class LeaveTypeViewSet(viewsets.ModelViewSet):
    """
    CRUD endpoints for Leave Types.
    School Admin has full management access; authenticated staff have read-only access.
    """
    serializer_class = LeaveTypeSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        ensure_default_leave_types()
        is_active = self.request.query_params.get('is_active')
        active_bool = is_active.lower() == 'true' if is_active is not None else None
        return list_leave_types(is_active=active_bool)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete leave type because historical allocations or applications depend on it. Deactivate it instead."},
                status=status.HTTP_400_BAD_REQUEST
            )
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        leave_type = self.get_object()
        leave_type.is_active = not leave_type.is_active
        leave_type.save(update_fields=['is_active', 'updated_at'])
        return Response(LeaveTypeSerializer(leave_type).data, status=status.HTTP_200_OK)


class StaffLeaveAllocationViewSet(viewsets.ModelViewSet):
    """
    Staff Leave Allocation endpoints.
    School Admin can configure allocations; staff can view their own allocations.
    """
    serializer_class = StaffLeaveAllocationSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        staff_id = self.request.query_params.get('staff')
        academic_year_id = self.request.query_params.get('academic_year')
        leave_type_id = self.request.query_params.get('leave_type')

        is_admin = self.request.user.groups.filter(name__in=['School Admin', 'Admin']).exists()
        if not is_admin:
            # Regular staff can only see their own allocations
            staff_profile = getattr(self.request.user, 'staff_profile', None)
            staff_id = str(staff_profile.id) if staff_profile else '00000000-0000-0000-0000-000000000000'

        return list_staff_allocations(
            staff_id=staff_id,
            academic_year_id=academic_year_id,
            leave_type_id=leave_type_id
        )

    def perform_create(self, serializer):
        alloc = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        # Record initial ledger entry
        if alloc.allocated_days > Decimal('0.0'):
            LeaveLedgerEntry.objects.create(
                staff=alloc.staff,
                leave_type=alloc.leave_type,
                academic_year=alloc.academic_year,
                entry_type=LeaveLedgerEntry.EntryType.ALLOCATION,
                days=alloc.allocated_days,
                notes=f"Annual allocation configured by {self.request.user.get_full_name() or self.request.user.username}.",
                created_by=self.request.user
            )

    @action(detail=False, methods=['post'], url_path='bulk-allocate', permission_classes=[IsSchoolAdmin])
    def bulk_allocate(self, request):
        serializer = BulkStaffAllocationInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        academic_year = AcademicYear.objects.get(id=data['academic_year'])
        leave_type = LeaveType.objects.get(id=data['leave_type'])

        created_or_updated = []
        for item in data['allocations']:
            staff = Staff.objects.get(id=item['staff'])
            alloc, created = StaffLeaveAllocation.objects.update_or_create(
                staff=staff,
                leave_type=leave_type,
                academic_year=academic_year,
                defaults={
                    "allocated_days": item['allocated_days'],
                    "carried_forward_days": item.get('carried_forward_days', Decimal('0.0')),
                    "notes": item.get('notes', ''),
                    "updated_by": request.user,
                }
            )
            # Create ledger entry
            LeaveLedgerEntry.objects.create(
                staff=staff,
                leave_type=leave_type,
                academic_year=academic_year,
                entry_type=LeaveLedgerEntry.EntryType.ALLOCATION,
                days=item['allocated_days'],
                notes=f"Bulk allocation update ({academic_year.name}).",
                created_by=request.user
            )
            created_or_updated.append(alloc)

        return Response(
            {"message": f"Successfully allocated leaves for {len(created_or_updated)} staff member(s)."},
            status=status.HTTP_200_OK
        )


class CalculateLeaveDaysView(APIView):
    """
    Calculate chargeable working days for a proposed date range.
    Excludes holidays and weekly non-working days.
    """
    permission_classes = [IsAuthenticatedApplicationUser]

    def post(self, request):
        serializer = CalculateDaysInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = calculate_chargeable_leave_days(
                data['start_date'],
                data['end_date'],
                is_half_day=data['is_half_day']
            )
            return Response(result, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffLeaveBalancesView(APIView):
    """
    Get balances across all active leave types for a staff member in a given academic year.
    """
    permission_classes = [IsAuthenticatedApplicationUser]

    def get(self, request):
        academic_year_id = request.query_params.get('academic_year')
        if not academic_year_id:
            active_year = AcademicYear.objects.filter(is_active=True).first()
            if not active_year:
                active_year = AcademicYear.objects.first()
            if not active_year:
                return Response([], status=status.HTTP_200_OK)
            academic_year = active_year
        else:
            academic_year = AcademicYear.objects.get(id=academic_year_id)

        # Check staff context
        is_admin = request.user.groups.filter(name__in=['School Admin', 'Admin']).exists()
        staff_id = request.query_params.get('staff')

        if is_admin and staff_id:
            staff = Staff.objects.get(id=staff_id)
        else:
            staff = getattr(request.user, 'staff_profile', None)
            if not staff:
                return Response(
                    {"detail": "No active staff profile linked to your user account."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        balances = get_staff_leave_balances_summary(staff, academic_year)
        return Response(balances, status=status.HTTP_200_OK)


class LeaveApplicationViewSet(viewsets.ModelViewSet):
    """
    CRUD and workflow endpoints for Leave Applications.
    Staff members apply for and manage their own leaves.
    School Admin reviews, approves, rejects, and manages cancellations.
    """
    permission_classes = [IsAuthenticatedApplicationUser]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return LeaveApplicationDetailSerializer
        if self.action == 'create':
            return LeaveApplicationCreateSerializer
        return LeaveApplicationListSerializer

    def get_queryset(self):
        user = self.request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()

        staff_id = self.request.query_params.get('staff')
        academic_year_id = self.request.query_params.get('academic_year')
        leave_type_id = self.request.query_params.get('leave_type')
        leave_status = self.request.query_params.get('status')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        month = self.request.query_params.get('month')
        search = self.request.query_params.get('search')

        if not is_admin:
            # Regular staff can only access their own applications
            staff_profile = getattr(user, 'staff_profile', None)
            staff_id = str(staff_profile.id) if staff_profile else '00000000-0000-0000-0000-000000000000'

        return list_leave_applications(
            staff_id=staff_id,
            academic_year_id=academic_year_id,
            leave_type_id=leave_type_id,
            status=leave_status,
            start_date=start_date,
            end_date=end_date,
            month=month,
            search=search
        )

    def create(self, request, *args, **kwargs):
        serializer = LeaveApplicationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()

        if is_admin and data.get('staff'):
            staff = data['staff']
        else:
            staff = getattr(user, 'staff_profile', None)
            if not staff:
                return Response(
                    {"detail": "Your user account does not have a linked active staff profile."},
                    status=status.HTTP_403_FORBIDDEN
                )

        try:
            app = create_leave_application(
                staff=staff,
                leave_type=data['leave_type'],
                academic_year=data['academic_year'],
                start_date=data['start_date'],
                end_date=data['end_date'],
                reason=data['reason'],
                is_half_day=data.get('is_half_day', False),
                half_day_period=data.get('half_day_period', ''),
                past_date_explanation=data.get('past_date_explanation', ''),
                document=request.FILES.get('document'),
                document_name=request.FILES['document'].name if 'document' in request.FILES else '',
                user=user
            )
            return Response(LeaveApplicationDetailSerializer(app).data, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                return Response(e.message_dict, status=status.HTTP_400_BAD_REQUEST)
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[IsSchoolAdmin])
    def approve(self, request, pk=None):
        serializer = LeaveApprovalInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            app = approve_leave_application(
                pk,
                decided_by=request.user,
                remarks=data.get('remarks', ''),
                confirm_attendance_conflicts=data.get('confirm_attendance_conflicts', False),
                allow_negative_balance=data.get('allow_negative_balance', False)
            )
            return Response(LeaveApplicationDetailSerializer(app).data, status=status.HTTP_200_OK)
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
            if hasattr(e, 'message_dict'):
                return Response(e.message_dict, status=status.HTTP_400_BAD_REQUEST)
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[IsSchoolAdmin])
    def reject(self, request, pk=None):
        serializer = LeaveRejectionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            app = reject_leave_application(
                pk,
                decided_by=request.user,
                remarks=data.get('remarks', '')
            )
            return Response(LeaveApplicationDetailSerializer(app).data, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='request-cancellation')
    def request_cancellation(self, request, pk=None):
        serializer = LeaveCancellationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        app = self.get_object()
        user = request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()

        # Check ownership if not admin
        if not is_admin and app.staff.user != user:
            return Response(
                {"detail": "You do not have permission to cancel this leave application."},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            updated = request_leave_cancellation(
                pk,
                reason=data['reason'],
                requested_by=user
            )
            return Response(LeaveApplicationDetailSerializer(updated).data, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='decide-cancellation', permission_classes=[IsSchoolAdmin])
    def decide_cancellation(self, request, pk=None):
        serializer = LeaveCancellationDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            app = decide_leave_cancellation(
                pk,
                is_approved=data['is_approved'],
                decided_by=request.user,
                remarks=data.get('remarks', '')
            )
            return Response(LeaveApplicationDetailSerializer(app).data, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], url_path='attendance-conflicts')
    def attendance_conflicts(self, request, pk=None):
        app = self.get_object()
        calc = calculate_chargeable_leave_days(
            app.start_date,
            app.end_date,
            is_half_day=app.is_half_day
        )
        working_dates = [d for d in calc["working_dates"]]
        conflicts = check_attendance_conflicts_for_leave(app.staff, working_dates)
        return Response(conflicts, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='document')
    def document(self, request, pk=None):
        app = self.get_object()
        user = request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()

        if not is_admin and app.staff.user != user:
            return Response(
                {"detail": "You do not have permission to access this supporting document."},
                status=status.HTTP_403_FORBIDDEN
            )

        if not app.document:
            return Response({"detail": "No document attached to this application."}, status=status.HTTP_404_NOT_FOUND)

        try:
            filename = app.document_name or app.document.name.split('/')[-1]
            content_type, _ = mimetypes.guess_type(app.document.path)
            content_type = content_type or 'application/octet-stream'

            response = HttpResponse(app.document.read(), content_type=content_type)
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            return response
        except FileNotFoundError:
            return Response({"detail": "Document file not found on server storage."}, status=status.HTTP_404_NOT_FOUND)


class LeaveDashboardMetricsView(APIView):
    """
    Get key performance indicators for the School Admin leave management dashboard.
    """
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        academic_year_id = request.query_params.get('academic_year')
        if not academic_year_id:
            active_year = AcademicYear.objects.filter(is_active=True).first() or AcademicYear.objects.first()
            if not active_year:
                return Response({
                    "pending_applications": 0,
                    "cancel_requested_applications": 0,
                    "approved_this_month": 0,
                    "on_leave_today": 0,
                }, status=status.HTTP_200_OK)
            academic_year = active_year
        else:
            academic_year = AcademicYear.objects.get(id=academic_year_id)

        metrics = get_leave_dashboard_metrics(academic_year)
        return Response(metrics, status=status.HTTP_200_OK)


class LeaveExportCSVView(APIView):
    """
    Export filtered leave applications as CSV for reporting and compliance audits.
    """
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        academic_year_id = request.query_params.get('academic_year')
        leave_type_id = request.query_params.get('leave_type')
        status_filter = request.query_params.get('status')
        month = request.query_params.get('month')

        qs = list_leave_applications(
            academic_year_id=academic_year_id,
            leave_type_id=leave_type_id,
            status=status_filter,
            month=month
        )

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="staff_leave_report.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Employee ID',
            'Staff Name',
            'Department',
            'Designation',
            'Leave Type',
            'Paid / Unpaid',
            'Academic Year',
            'Start Date',
            'End Date',
            'Is Half Day',
            'Chargeable Days',
            'Status',
            'Submitted Date',
            'Decided Date',
            'Decision Remarks',
            'Reason',
        ])

        for app in qs:
            writer.writerow([
                app.staff.employee_id,
                app.staff.full_name,
                app.staff.department.name if app.staff.department else '',
                app.staff.designation.name if app.staff.designation else '',
                app.leave_type.name,
                'Paid' if app.leave_type.is_paid else 'Unpaid',
                app.academic_year.name,
                str(app.start_date),
                str(app.end_date),
                'Yes' if app.is_half_day else 'No',
                str(app.applied_days),
                app.get_status_display(),
                app.submitted_at.strftime('%Y-%m-%d %H:%M') if app.submitted_at else '',
                app.decided_at.strftime('%Y-%m-%d %H:%M') if app.decided_at else '',
                app.decision_remarks,
                app.reason,
            ])

        return response

