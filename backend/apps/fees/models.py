import uuid
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


def payment_proof_upload_path(instance, filename):
    ext = filename.split('.')[-1].lower() if '.' in filename else 'bin'
    return f"fees/proofs/{instance.invoice_id}/{uuid.uuid4().hex[:12]}.{ext}"


class FeeHead(models.Model):
    """
    Master fee head classification (e.g. Tuition, Admission, Transport).
    Seeded system heads are protected from deletion.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'fees'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class FeeStructure(models.Model):
    """
    Versioned fee structure per (academic_year, class_obj).
    Only one active version per (academic_year, class_obj) at any time.
    Editing creates a new version while retaining previous versions for existing invoices.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='fee_structures',
    )
    class_obj = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='fee_structures',
    )
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_fee_structures',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'fees'
        ordering = ['-version', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year', 'class_obj', 'version'],
                name='unique_fee_structure_version',
            ),
            models.UniqueConstraint(
                fields=['academic_year', 'class_obj'],
                condition=Q(is_active=True),
                name='unique_active_fee_structure_per_year_class',
            ),
        ]

    def __str__(self):
        return f"{self.class_obj} - {self.academic_year.name} (v{self.version})"


class FeeStructureItem(models.Model):
    """
    Line item in a FeeStructure representing a FeeHead's annual amount (in paise)
    and its instalment schedule.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fee_structure = models.ForeignKey(
        FeeStructure,
        on_delete=models.CASCADE,
        related_name='items',
    )
    fee_head = models.ForeignKey(
        FeeHead,
        on_delete=models.PROTECT,
        related_name='structure_items',
    )
    amount_paise = models.BigIntegerField()
    instalments_count = models.PositiveIntegerField(default=1)
    instalment_schedule = models.JSONField(
        default=list,
        help_text="List of {sequence: int, due_date: YYYY-MM-DD, amount_paise: int}"
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'fees'
        ordering = ['order', 'fee_head__name']
        constraints = [
            models.UniqueConstraint(
                fields=['fee_structure', 'fee_head'],
                name='unique_fee_head_per_structure',
            ),
            models.CheckConstraint(
                condition=Q(amount_paise__gte=0),
                name='fee_structure_item_non_negative_amount',
            ),
        ]

    def clean(self):
        super().clean()
        if self.amount_paise < 0:
            raise ValidationError({"amount_paise": "Amount cannot be negative."})
        if self.instalments_count < 1:
            raise ValidationError({"instalments_count": "At least 1 instalment is required."})
        if not isinstance(self.instalment_schedule, list) or len(self.instalment_schedule) != self.instalments_count:
            raise ValidationError({"instalment_schedule": "Instalment schedule length must match instalments_count."})
        total = 0
        prev_date = None
        seen_seq = set()
        for idx, entry in enumerate(self.instalment_schedule):
            seq = entry.get('sequence')
            due_str = entry.get('due_date')
            amt = entry.get('amount_paise')
            if not isinstance(seq, int) or seq < 1 or seq in seen_seq:
                raise ValidationError({"instalment_schedule": f"Invalid or duplicate sequence at index {idx}."})
            seen_seq.add(seq)
            if not isinstance(amt, int) or amt < 0:
                raise ValidationError({"instalment_schedule": f"Invalid integer paise amount at sequence {seq}."})
            total += amt
            if not due_str:
                raise ValidationError({"instalment_schedule": f"Missing due_date at sequence {seq}."})
            if prev_date and due_str < prev_date:
                raise ValidationError({"instalment_schedule": "Instalment due dates must be ascending."})
            prev_date = due_str
        if total != self.amount_paise:
            raise ValidationError({"instalment_schedule": "Sum of instalment amounts must equal amount_paise."})


class StudentFeeLineOverride(models.Model):
    """
    Per-student override for a specific FeeHead in an academic year
    (e.g., Transport exclusion or custom fee amount in paise).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='fee_overrides',
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='student_fee_overrides',
    )
    fee_head = models.ForeignKey(
        FeeHead,
        on_delete=models.PROTECT,
        related_name='student_overrides',
    )
    excluded = models.BooleanField(default=False)
    amount_paise_override = models.BigIntegerField(null=True, blank=True)
    reason = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_fee_overrides',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'fees'
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'academic_year', 'fee_head'],
                name='unique_student_fee_override_per_year_head',
            ),
        ]

    def clean(self):
        super().clean()
        if not (self.reason or '').strip():
            raise ValidationError({"reason": "Override reason is required."})
        if not self.excluded and self.amount_paise_override is None:
            raise ValidationError({"amount_paise_override": "Provide an override amount or mark excluded."})
        if self.amount_paise_override is not None and self.amount_paise_override < 0:
            raise ValidationError({"amount_paise_override": "Override amount cannot be negative."})


class InvoiceStatus(models.TextChoices):
    UNPAID = 'UNPAID', 'Unpaid'
    OVERDUE = 'OVERDUE', 'Overdue'
    WAIVED = 'WAIVED', 'Waived'
    FULLY_PAID = 'FULLY_PAID', 'Fully Paid'
    CANCELLED = 'CANCELLED', 'Cancelled'


class Invoice(models.Model):
    """
    One invoice per (student, academic_year, instalment_sequence).
    Authoritative status is computed at read time from lines, payments, waivers, and due_date.
    All monetary values are integer paise.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='fee_invoices',
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='fee_invoices',
    )
    fee_structure_version = models.ForeignKey(
        FeeStructure,
        on_delete=models.PROTECT,
        related_name='invoices',
    )
    instalment_sequence = models.PositiveIntegerField()
    due_date = models.DateField(db_index=True)
    total_paise = models.BigIntegerField()
    late_fee_paise = models.BigIntegerField(default=0)
    concession_paise = models.BigIntegerField(default=0)
    status = models.CharField(
        max_length=16,
        choices=InvoiceStatus.choices,
        default=InvoiceStatus.UNPAID,
        db_index=True,
        help_text="Cached status for indexing; authoritative state is computed at read time."
    )
    cancelled_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'fees'
        ordering = ['due_date', 'instalment_sequence', 'created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'academic_year', 'instalment_sequence'],
                condition=~Q(status=InvoiceStatus.CANCELLED),
                name='unique_active_invoice_per_student_year_instalment',
            ),
            models.CheckConstraint(
                condition=Q(total_paise__gte=0) & Q(late_fee_paise__gte=0) & Q(concession_paise__gte=0),
                name='invoice_non_negative_amounts',
            ),
        ]

    @property
    def paid_paise(self) -> int:
        agg = self.payments.aggregate(total=Sum('amount_paise'))['total']
        return int(agg or 0)

    @property
    def waived_paise(self) -> int:
        agg = self.waivers.aggregate(total=Sum('amount_paise'))['total']
        return int(agg or 0)

    @property
    def lines_net_paise(self) -> int:
        agg = self.lines.aggregate(total=Sum('net_paise'))['total']
        return int(agg or 0)

    @property
    def outstanding_paise(self) -> int:
        if self.status == InvoiceStatus.CANCELLED:
            return 0
        rem = int(self.total_paise) - self.paid_paise - self.waived_paise
        return max(0, rem)

    def compute_effective_status(self, today=None) -> str:
        """
        Authoritative read-time invoice state computation from lines + payments + waivers + due_date.
        """
        if self.status == InvoiceStatus.CANCELLED:
            return InvoiceStatus.CANCELLED
        paid = self.paid_paise
        waived = self.waived_paise
        total = int(self.total_paise)
        if total == 0 or (paid + waived) >= total:
            if paid == 0 and waived > 0:
                return InvoiceStatus.WAIVED
            if total == 0 and waived == 0 and paid == 0:
                return InvoiceStatus.WAIVED
            return InvoiceStatus.FULLY_PAID
        if today is None:
            today = timezone.localdate()
        if self.due_date and self.due_date < today:
            return InvoiceStatus.OVERDUE
        return InvoiceStatus.UNPAID

    @property
    def effective_status(self) -> str:
        return self.compute_effective_status()

    def refresh_cached_status(self):
        new_status = self.compute_effective_status()
        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=['status'])

    def __str__(self):
        return f"Invoice {self.student.admission_number} Inst#{self.instalment_sequence} [{self.effective_status}]"


class InvoiceLine(models.Model):
    """
    Fee head breakdown line inside an Invoice (in integer paise).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='lines',
    )
    fee_head = models.ForeignKey(
        FeeHead,
        on_delete=models.PROTECT,
        related_name='invoice_lines',
    )
    amount_paise = models.BigIntegerField()
    concession_paise = models.BigIntegerField(default=0)
    net_paise = models.BigIntegerField()

    class Meta:
        app_label = 'fees'
        constraints = [
            models.CheckConstraint(
                condition=Q(net_paise__gte=0) & Q(amount_paise__gte=0) & Q(concession_paise__gte=0),
                name='invoice_line_non_negative_amounts',
            ),
        ]


class ConcessionType(models.TextChoices):
    PERCENTAGE = 'PERCENTAGE', 'Percentage (basis points)'
    FIXED = 'FIXED', 'Fixed Amount (paise)'
    FULL_EXEMPTION = 'FULL_EXEMPTION', 'Full Exemption (100%)'


class Concession(models.Model):
    """
    Manual fee concession applied to a student for an academic year.
    Percentage values are stored in basis points (e.g., 2500 = 25.00%).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='concessions',
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='concessions',
    )
    fee_head = models.ForeignKey(
        FeeHead,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='concessions',
        help_text="Null applies to all fee heads."
    )
    type = models.CharField(max_length=20, choices=ConcessionType.choices)
    value = models.BigIntegerField(
        default=0,
        help_text="Basis points for PERCENTAGE (0-10000), integer paise for FIXED, ignored for FULL_EXEMPTION."
    )
    instalment_sequence = models.PositiveIntegerField(null=True, blank=True)
    reason = models.TextField()
    applied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='applied_concessions',
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_reason = models.TextField(blank=True, default="")

    class Meta:
        app_label = 'fees'
        ordering = ['-applied_at']

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None


class Waiver(models.Model):
    """
    Direct post-generation waiver applied to an UNPAID or OVERDUE invoice.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='waivers',
    )
    amount_paise = models.BigIntegerField()
    reason = models.TextField()
    applied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='applied_waivers',
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'fees'
        ordering = ['-applied_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount_paise__gt=0),
                name='waiver_positive_amount',
            ),
        ]


class PaymentMethod(models.TextChoices):
    CASH = 'CASH', 'Cash'
    CHEQUE = 'CHEQUE', 'Cheque'
    UPI_OFFLINE = 'UPI_OFFLINE', 'UPI (Offline)'
    BANK_TRANSFER = 'BANK_TRANSFER', 'Bank Transfer'
    DD = 'DD', 'Demand Draft'
    ONLINE = 'ONLINE', 'Online Gateway'


class PaymentProviderType(models.TextChoices):
    MANUAL = 'MANUAL', 'Manual'
    MOCK = 'MOCK', 'Mock Gateway'
    RAZORPAY = 'RAZORPAY', 'Razorpay'


class Payment(models.Model):
    """
    Append-only, immutable payment record.
    No reversals or updates permitted. Amount is always in integer paise.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='payments',
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='fee_payments',
    )
    amount_paise = models.BigIntegerField()
    method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    reference = models.CharField(max_length=128, blank=True, default="")
    paid_at = models.DateTimeField()
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='recorded_fee_payments',
    )
    note = models.TextField(blank=True, default="")
    proof_file = models.FileField(
        upload_to=payment_proof_upload_path,
        null=True,
        blank=True,
    )
    provider = models.CharField(
        max_length=20,
        choices=PaymentProviderType.choices,
        default=PaymentProviderType.MANUAL,
    )
    provider_payment_id = models.CharField(
        max_length=128,
        null=True,
        blank=True,
        unique=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'fees'
        ordering = ['-paid_at', '-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(amount_paise__gt=0),
                name='payment_positive_amount',
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("Payments are immutable and append-only; updates are not permitted.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("Payments are immutable and cannot be deleted or reversed.")


class PaymentAttemptStatus(models.TextChoices):
    INITIATED = 'INITIATED', 'Initiated'
    SUCCESS = 'SUCCESS', 'Success'
    FAILED = 'FAILED', 'Failed'
    ABANDONED = 'ABANDONED', 'Abandoned'


class PaymentAttempt(models.Model):
    """
    Tracks online payment gateway attempts.
    Only a successful attempt creates a Payment row. Terminal states are immutable.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='payment_attempts',
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='fee_payment_attempts',
    )
    amount_paise = models.BigIntegerField()
    provider = models.CharField(
        max_length=20,
        choices=[
            (PaymentProviderType.MOCK, 'Mock Gateway'),
            (PaymentProviderType.RAZORPAY, 'Razorpay'),
        ],
    )
    provider_order_id = models.CharField(max_length=128, unique=True, db_index=True)
    status = models.CharField(
        max_length=16,
        choices=PaymentAttemptStatus.choices,
        default=PaymentAttemptStatus.INITIATED,
        db_index=True,
    )
    created_by_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='initiated_payment_attempts',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True, default="")
    linked_payment = models.ForeignKey(
        Payment,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='attempts',
    )

    class Meta:
        app_label = 'fees'
        ordering = ['-created_at']


class ReceiptSequence(models.Model):
    """
    Per-academic-year sequential counter for gap-free receipt numbers.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.OneToOneField(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='receipt_sequence',
    )
    last_value = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'fees'


class Receipt(models.Model):
    """
    Immutable HTML snapshot receipt issued upon payment.
    PDFs are generated on demand from rendered_html using xhtml2pdf (no PDF stored).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.OneToOneField(
        Payment,
        on_delete=models.PROTECT,
        related_name='receipt',
    )
    receipt_number = models.CharField(max_length=64, unique=True, db_index=True)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='fee_receipts',
    )
    rendered_html = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'fees'
        ordering = ['-created_at']
