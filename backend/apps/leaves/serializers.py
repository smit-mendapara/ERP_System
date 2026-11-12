from decimal import Decimal
from rest_framework import serializers

from academics.models import AcademicYear
from staff.models import Staff
from .models import (
    LeaveType,
    StaffLeaveAllocation,
    LeaveApplication,
    LeaveLedgerEntry,
)


class LeaveTypeSerializer(serializers.ModelSerializer):
    """Serializer for LeaveType configuration."""
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = LeaveType
        fields = [
            'id',
            'name',
            'code',
            'description',
            'is_paid',
            'is_active',
            'annual_quota',
            'is_carry_forward_enabled',
            'max_carry_forward_days',
            'is_half_day_allowed',
            'is_document_required',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StaffLeaveAllocationSerializer(serializers.ModelSerializer):
    """Serializer for individual staff leave allocations."""
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    staff_employee_id = serializers.CharField(source='staff.employee_id', read_only=True)
    leave_type_name = serializers.CharField(source='leave_type.name', read_only=True)
    leave_type_code = serializers.CharField(source='leave_type.code', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    total_credited_days = serializers.DecimalField(max_digits=5, decimal_places=1, read_only=True)

    class Meta:
        model = StaffLeaveAllocation
        fields = [
            'id',
            'staff',
            'staff_name',
            'staff_employee_id',
            'leave_type',
            'leave_type_name',
            'leave_type_code',
            'academic_year',
            'academic_year_name',
            'allocated_days',
            'carried_forward_days',
            'total_credited_days',
            'notes',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StaffAllocationItemSerializer(serializers.Serializer):
    staff = serializers.UUIDField()
    allocated_days = serializers.DecimalField(max_digits=5, decimal_places=1)
    carried_forward_days = serializers.DecimalField(max_digits=5, decimal_places=1, default=Decimal('0.0'))
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class BulkStaffAllocationInputSerializer(serializers.Serializer):
    academic_year = serializers.UUIDField()
    leave_type = serializers.UUIDField()
    allocations = serializers.ListField(child=StaffAllocationItemSerializer())


class CalculateDaysInputSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    is_half_day = serializers.BooleanField(default=False)


class LeaveApplicationListSerializer(serializers.ModelSerializer):
    """Compact serializer for listing applications in tables."""
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    staff_employee_id = serializers.CharField(source='staff.employee_id', read_only=True)
    department_name = serializers.CharField(source='staff.department.name', default="", read_only=True)
    leave_type_name = serializers.CharField(source='leave_type.name', read_only=True)
    leave_type_code = serializers.CharField(source='leave_type.code', read_only=True)
    is_paid = serializers.BooleanField(source='leave_type.is_paid', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    has_document = serializers.SerializerMethodField()

    class Meta:
        model = LeaveApplication
        fields = [
            'id',
            'staff',
            'staff_name',
            'staff_employee_id',
            'department_name',
            'leave_type',
            'leave_type_name',
            'leave_type_code',
            'is_paid',
            'academic_year',
            'academic_year_name',
            'start_date',
            'end_date',
            'is_half_day',
            'half_day_period',
            'reason',
            'applied_days',
            'status',
            'status_display',
            'has_document',
            'submitted_at',
            'decided_at',
            'decision_remarks',
        ]

    def get_has_document(self, obj):
        return bool(obj.document)


class LeaveApplicationDetailSerializer(serializers.ModelSerializer):
    """Full detail view for single application dossier."""
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    staff_employee_id = serializers.CharField(source='staff.employee_id', read_only=True)
    department_name = serializers.CharField(source='staff.department.name', default="", read_only=True)
    designation_name = serializers.CharField(source='staff.designation.name', default="", read_only=True)
    leave_type_name = serializers.CharField(source='leave_type.name', read_only=True)
    leave_type_code = serializers.CharField(source='leave_type.code', read_only=True)
    is_paid = serializers.BooleanField(source='leave_type.is_paid', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    decided_by_name = serializers.CharField(source='decided_by.get_full_name', default="", read_only=True)
    cancellation_decided_by_name = serializers.CharField(source='cancellation_decided_by.get_full_name', default="", read_only=True)
    has_document = serializers.SerializerMethodField()

    class Meta:
        model = LeaveApplication
        fields = [
            'id',
            'staff',
            'staff_name',
            'staff_employee_id',
            'department_name',
            'designation_name',
            'leave_type',
            'leave_type_name',
            'leave_type_code',
            'is_paid',
            'academic_year',
            'academic_year_name',
            'start_date',
            'end_date',
            'is_half_day',
            'half_day_period',
            'reason',
            'past_date_explanation',
            'has_document',
            'document_name',
            'applied_days',
            'status',
            'status_display',
            'submitted_at',
            'decided_at',
            'decided_by',
            'decided_by_name',
            'decision_remarks',
            'cancellation_reason',
            'cancellation_requested_at',
            'cancellation_decided_at',
            'cancellation_decided_by',
            'cancellation_decided_by_name',
            'cancellation_remarks',
            'created_at',
            'updated_at',
        ]

    def get_has_document(self, obj):
        return bool(obj.document)


class LeaveApplicationCreateSerializer(serializers.ModelSerializer):
    """Input serializer for submitting a new application."""
    staff = serializers.PrimaryKeyRelatedField(
        queryset=Staff.objects.all(),
        required=False
    )

    class Meta:
        model = LeaveApplication
        fields = [
            'staff',
            'leave_type',
            'academic_year',
            'start_date',
            'end_date',
            'is_half_day',
            'half_day_period',
            'reason',
            'past_date_explanation',
            'document',
        ]


class LeaveApprovalInputSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, default="")
    confirm_attendance_conflicts = serializers.BooleanField(default=False)
    allow_negative_balance = serializers.BooleanField(default=False)


class LeaveRejectionInputSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, default="")


class LeaveCancellationRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(required=True)


class LeaveCancellationDecisionSerializer(serializers.Serializer):
    is_approved = serializers.BooleanField(required=True)
    remarks = serializers.CharField(required=False, allow_blank=True, default="")

