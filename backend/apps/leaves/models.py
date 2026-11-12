import uuid
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F
from django.db.models.functions import Lower
from django.utils import timezone


def validate_leave_document(file):
    """Validate supporting document size (max 5MB) and file type."""
    max_size_mb = 5
    if file.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"Supporting document file size cannot exceed {max_size_mb} MB.")

    valid_extensions = ('.pdf', '.jpg', '.jpeg', '.png', '.webp', '.doc', '.docx')
    name = file.name.lower()
    if not any(name.endswith(ext) for ext in valid_extensions):
        raise ValidationError("Only PDF, Images (.jpg, .jpeg, .png, .webp), and Word documents (.doc, .docx) are supported.")


def leave_document_upload_path(instance, filename):
    """Generate safe unique storage path for leave application documents."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'pdf'
    staff_id = getattr(instance, 'staff_id', 'general')
    return f"leaves/documents/{staff_id}/{uuid.uuid4().hex[:12]}.{ext}"


class LeaveType(models.Model):
    """
    Configurable Leave Type (e.g. Casual Leave, Sick Leave, Earned Leave, Maternity Leave, Unpaid Leave).
    Managed exclusively by School Admin.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True, help_text="Leave type name, e.g. 'Casual Leave'.")
    code = models.CharField(max_length=64, unique=True, help_text="Unique uppercase code, e.g. 'CASUAL'.")
    description = models.TextField(blank=True, default="", help_text="Description and policy guidance.")
    is_paid = models.BooleanField(
        default=True,
        help_text="Paid leave consumes allocated balance; unpaid leave is tracked separately without balance deduction."
    )
    is_active = models.BooleanField(default=True, help_text="Active status flag for safe deactivation.")
    annual_quota = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=Decimal('0.0'),
        help_text="Default annual allocation policy in days."
    )
    is_carry_forward_enabled = models.BooleanField(
        default=False,
        help_text="Whether unspent balance carries forward to the following policy year."
    )
    max_carry_forward_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=Decimal('0.0'),
        help_text="Maximum days eligible to carry forward if carry-forward is enabled."
    )
    is_half_day_allowed = models.BooleanField(
        default=True,
        help_text="Allow staff to request 0.5-day half-day leaves."
    )
    is_document_required = models.BooleanField(
        default=False,
        help_text="Require staff to attach supporting medical/official documents."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_leave_types'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_leave_types'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'leaves'
        verbose_name = "Leave Type"
        verbose_name_plural = "Leave Types"
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name="unique_leave_type_name_ci"),
            models.UniqueConstraint(Lower('code'), name="unique_leave_type_code_ci"),
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs_name = LeaveType.objects.filter(name__iexact=self.name)
            if self.pk:
                qs_name = qs_name.exclude(pk=self.pk)
            if qs_name.exists():
                raise ValidationError({"name": f"A leave type with name '{self.name}' already exists."})

        if self.code:
            self.code = self.code.strip().upper()
            qs_code = LeaveType.objects.filter(code__iexact=self.code)
            if self.pk:
                qs_code = qs_code.exclude(pk=self.pk)
            if qs_code.exists():
                raise ValidationError({"code": f"A leave type with code '{self.code}' already exists."})

        if self.annual_quota < Decimal('0.0'):
            raise ValidationError({"annual_quota": "Annual quota cannot be negative."})

        if self.is_carry_forward_enabled and self.max_carry_forward_days < Decimal('0.0'):
            raise ValidationError({"max_carry_forward_days": "Maximum carry-forward days cannot be negative."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.leave_applications.exists() or self.staff_allocations.exists():
            raise ValidationError("Cannot delete leave type because historical allocations or applications depend on it. Deactivate it instead.")
        super().delete(*args, **kwargs)

    def __str__(self):
        paid_label = "Paid" if self.is_paid else "Unpaid"
        return f"{self.name} ({self.code}) - {paid_label}"


class StaffLeaveAllocation(models.Model):
    """
    Annual leave allocation configured for a specific staff member, leave type, and academic year.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        'staff.Staff',
        on_delete=models.PROTECT,
        related_name='leave_allocations',
        help_text="Assigned staff member."
    )
    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name='staff_allocations',
        help_text="Applicable leave type."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='staff_leave_allocations',
        help_text="Applicable policy academic year."
    )
    allocated_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=Decimal('0.0'),
        help_text="Days allocated for this academic year."
    )
    carried_forward_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=Decimal('0.0'),
        help_text="Days carried forward from prior policy year."
    )
    notes = models.TextField(blank=True, default="", help_text="Optional remarks or allocation policy notes.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_leave_allocations'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_leave_allocations'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'leaves'
        verbose_name = "Staff Leave Allocation"
        verbose_name_plural = "Staff Leave Allocations"
        ordering = ['academic_year', 'staff__full_name', 'leave_type__name']
        constraints = [
            models.UniqueConstraint(
                fields=['staff', 'leave_type', 'academic_year'],
                name='unique_staff_leave_allocation_per_year'
            )
        ]

    @property
    def total_credited_days(self):
        """Total credited days (allocated + carried forward)."""
        return self.allocated_days + self.carried_forward_days

    def clean(self):
        super().clean()
        if self.allocated_days < Decimal('0.0'):
            raise ValidationError({"allocated_days": "Allocated days cannot be negative."})
        if self.carried_forward_days < Decimal('0.0'):
            raise ValidationError({"carried_forward_days": "Carried forward days cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.staff.full_name} - {self.leave_type.name} ({self.academic_year.name}): {self.total_credited_days} days"


class LeaveApplication(models.Model):
    """
    Staff leave application with workflow state management:
    PENDING -> APPROVED / REJECTED -> CANCEL_REQUESTED -> CANCELLED.
    """
    class HalfDayPeriod(models.TextChoices):
        FIRST_HALF = 'FIRST_HALF', 'Morning / First Half'
        SECOND_HALF = 'SECOND_HALF', 'Afternoon / Second Half'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        CANCEL_REQUESTED = 'CANCEL_REQUESTED', 'Cancellation Requested'
        CANCELLED = 'CANCELLED', 'Cancelled'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        'staff.Staff',
        on_delete=models.PROTECT,
        related_name='leave_applications',
        help_text="Staff member applying for leave."
    )
    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name='leave_applications',
        help_text="Selected leave classification."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='leave_applications',
        help_text="Academic year context."
    )
    start_date = models.DateField(db_index=True, help_text="Starting date of leave.")
    end_date = models.DateField(db_index=True, help_text="Ending date of leave.")
    is_half_day = models.BooleanField(default=False, help_text="True if applying for a 0.5-day half-day leave.")
    half_day_period = models.CharField(
        max_length=16,
        choices=HalfDayPeriod.choices,
        blank=True,
        default="",
        help_text="Morning or afternoon period if half-day."
    )
    reason = models.TextField(help_text="Stated reason for the leave application.")
    past_date_explanation = models.TextField(
        blank=True,
        default="",
        help_text="Mandatory justification when leave includes past dates."
    )
    document = models.FileField(
        upload_to=leave_document_upload_path,
        null=True,
        blank=True,
        validators=[validate_leave_document],
        help_text="Optional or mandatory supporting document."
    )
    document_name = models.CharField(max_length=255, blank=True, default="")
    applied_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=Decimal('0.0'),
        help_text="Calculated chargeable working days (excluding holidays & non-working days)."
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        help_text="Lifecycle state of the leave application."
    )
    submitted_at = models.DateTimeField(default=timezone.now)

    # Decision details
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='decided_leave_applications',
        help_text="School Admin who decided this application."
    )
    decision_remarks = models.TextField(blank=True, default="", help_text="Remarks recorded upon approval/rejection.")

    # Cancellation workflow details
    cancellation_reason = models.TextField(blank=True, default="", help_text="Reason for cancellation request.")
    cancellation_requested_at = models.DateTimeField(null=True, blank=True)
    cancellation_decided_at = models.DateTimeField(null=True, blank=True)
    cancellation_decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='decided_leave_cancellations',
        help_text="School Admin who decided the cancellation request."
    )
    cancellation_remarks = models.TextField(blank=True, default="", help_text="Remarks recorded upon cancellation decision.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'leaves'
        verbose_name = "Leave Application"
        verbose_name_plural = "Leave Applications"
        ordering = ['-submitted_at', '-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=F('start_date')),
                name="leave_app_end_date_gte_start_date"
            )
        ]
        indexes = [
            models.Index(fields=['staff', 'status']),
            models.Index(fields=['academic_year', 'status']),
            models.Index(fields=['start_date', 'end_date']),
        ]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValidationError({"end_date": "End date cannot be earlier than start date."})

            if self.is_half_day and self.start_date != self.end_date:
                raise ValidationError({"is_half_day": "Half-day leave is only applicable for a single day (start date must equal end date)."})

            if self.is_half_day and not self.half_day_period:
                raise ValidationError({"half_day_period": "Please select morning or afternoon period for half-day leave."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.staff.full_name} - {self.leave_type.name} ({self.start_date} to {self.end_date}): {self.get_status_display()}"


class LeaveLedgerEntry(models.Model):
    """
    Immutable auditable ledger entry tracking every balance mutation for accounting integrity.
    """
    class EntryType(models.TextChoices):
        ALLOCATION = 'ALLOCATION', 'Annual Allocation'
        CARRY_FORWARD = 'CARRY_FORWARD', 'Carried Forward'
        DEBIT = 'DEBIT', 'Approved Leave Debit'
        CREDIT_REVERSAL = 'CREDIT_REVERSAL', 'Cancellation Reversal Credit'
        MANUAL_ADJUSTMENT = 'MANUAL_ADJUSTMENT', 'Manual Adjustment'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        'staff.Staff',
        on_delete=models.PROTECT,
        related_name='leave_ledger_entries',
        help_text="Staff member."
    )
    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name='ledger_entries',
        help_text="Applicable leave type."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='leave_ledger_entries',
        help_text="Applicable academic year context."
    )
    application = models.ForeignKey(
        LeaveApplication,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='ledger_entries',
        help_text="Associated leave application (if debit or reversal)."
    )
    entry_type = models.CharField(
        max_length=24,
        choices=EntryType.choices,
        help_text="Ledger entry transaction category."
    )
    days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        help_text="Debit (-) or Credit (+) amount in days."
    )
    notes = models.TextField(blank=True, default="", help_text="Transaction notes or audit reason.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='recorded_leave_ledger_entries'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'leaves'
        verbose_name = "Leave Ledger Entry"
        verbose_name_plural = "Leave Ledger Entries"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['staff', 'leave_type', 'academic_year']),
            models.Index(fields=['entry_type', 'created_at']),
        ]

    def __str__(self):
        return f"{self.staff.full_name} | {self.leave_type.code} | {self.entry_type} | {self.days} days"

