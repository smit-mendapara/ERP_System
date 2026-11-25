from rest_framework import serializers
from academics.models import AcademicYear, AcademicClass
from students.models import Student
from .models import (
    FeeHead,
    FeeStructure,
    FeeStructureItem,
    StudentFeeLineOverride,
    Invoice,
    InvoiceLine,
    Concession,
    ConcessionType,
    Waiver,
    Payment,
    PaymentMethod,
    PaymentAttempt,
    Receipt,
)
from .pdf import format_paise


class FeeHeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeHead
        fields = ['id', 'code', 'name', 'description', 'is_active', 'is_system', 'created_at', 'updated_at']
        read_only_fields = ['id', 'is_system', 'created_at', 'updated_at']


class FeeStructureItemInputSerializer(serializers.Serializer):
    fee_head = serializers.PrimaryKeyRelatedField(queryset=FeeHead.objects.filter(is_active=True))
    amount_paise = serializers.IntegerField(min_value=0)
    instalments_count = serializers.IntegerField(min_value=1)
    instalment_schedule = serializers.ListField(child=serializers.DictField())
    order = serializers.IntegerField(required=False, default=0)


class FeeStructureItemSerializer(serializers.ModelSerializer):
    fee_head_name = serializers.CharField(source='fee_head.name', read_only=True)
    fee_head_code = serializers.CharField(source='fee_head.code', read_only=True)
    amount_formatted = serializers.SerializerMethodField()

    class Meta:
        model = FeeStructureItem
        fields = [
            'id', 'fee_head', 'fee_head_name', 'fee_head_code',
            'amount_paise', 'amount_formatted', 'instalments_count', 'instalment_schedule', 'order',
        ]

    def get_amount_formatted(self, obj):
        return format_paise(obj.amount_paise)


class FeeStructureSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    class_name = serializers.CharField(source='class_obj.class_grade.name', read_only=True)
    items = FeeStructureItemSerializer(many=True, read_only=True)
    total_annual_paise = serializers.SerializerMethodField()
    total_annual_formatted = serializers.SerializerMethodField()

    class Meta:
        model = FeeStructure
        fields = [
            'id', 'academic_year', 'academic_year_name', 'class_obj', 'class_name',
            'version', 'is_active', 'notes', 'created_by', 'created_at',
            'items', 'total_annual_paise', 'total_annual_formatted',
        ]
        read_only_fields = ['id', 'version', 'created_by', 'created_at']

    def get_total_annual_paise(self, obj):
        return sum(int(i.amount_paise) for i in obj.items.all())

    def get_total_annual_formatted(self, obj):
        return format_paise(self.get_total_annual_paise(obj))


class FeeStructureCreateSerializer(serializers.Serializer):
    academic_year = serializers.PrimaryKeyRelatedField(queryset=AcademicYear.objects.all())
    class_obj = serializers.PrimaryKeyRelatedField(queryset=AcademicClass.objects.all())
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = FeeStructureItemInputSerializer(many=True)


class FeeStructureUpdateSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True)
    items = FeeStructureItemInputSerializer(many=True)


class StudentFeeLineOverrideSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    fee_head_name = serializers.CharField(source='fee_head.name', read_only=True)

    class Meta:
        model = StudentFeeLineOverride
        fields = [
            'id', 'student', 'student_name', 'admission_number',
            'academic_year', 'academic_year_name', 'fee_head', 'fee_head_name',
            'excluded', 'amount_paise_override', 'reason', 'created_by', 'created_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at']


class LedgerGenerateInputSerializer(serializers.Serializer):
    class_id = serializers.UUIDField()
    academic_year_id = serializers.UUIDField()


class InvoiceLineSerializer(serializers.ModelSerializer):
    fee_head_name = serializers.CharField(source='fee_head.name', read_only=True)
    fee_head_code = serializers.CharField(source='fee_head.code', read_only=True)

    class Meta:
        model = InvoiceLine
        fields = ['id', 'fee_head', 'fee_head_name', 'fee_head_code', 'amount_paise', 'concession_paise', 'net_paise']


class WaiverSerializer(serializers.ModelSerializer):
    applied_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Waiver
        fields = ['id', 'invoice', 'amount_paise', 'reason', 'applied_by', 'applied_by_name', 'applied_at']

    def get_applied_by_name(self, obj):
        return obj.applied_by.get_full_name() or obj.applied_by.username


class PaymentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    receipt_id = serializers.SerializerMethodField()
    receipt_number = serializers.SerializerMethodField()
    amount_formatted = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice', 'student', 'student_name', 'admission_number',
            'amount_paise', 'amount_formatted', 'method', 'reference', 'paid_at',
            'recorded_by', 'note', 'proof_file', 'provider', 'provider_payment_id',
            'receipt_id', 'receipt_number', 'created_at',
        ]

    def get_receipt_id(self, obj):
        rec = getattr(obj, 'receipt', None)
        return str(rec.id) if rec else None

    def get_receipt_number(self, obj):
        rec = getattr(obj, 'receipt', None)
        return rec.receipt_number if rec else None

    def get_amount_formatted(self, obj):
        return format_paise(obj.amount_paise)


class InvoiceListSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    class_name = serializers.CharField(source='fee_structure_version.class_obj.class_grade.name', read_only=True)
    effective_status = serializers.CharField(read_only=True)
    paid_paise = serializers.IntegerField(read_only=True)
    waived_paise = serializers.IntegerField(read_only=True)
    outstanding_paise = serializers.IntegerField(read_only=True)
    total_formatted = serializers.SerializerMethodField()
    outstanding_formatted = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            'id', 'student', 'student_name', 'admission_number',
            'academic_year', 'academic_year_name', 'class_name',
            'fee_structure_version', 'instalment_sequence', 'due_date',
            'total_paise', 'total_formatted', 'late_fee_paise', 'concession_paise',
            'paid_paise', 'waived_paise', 'outstanding_paise', 'outstanding_formatted',
            'status', 'effective_status', 'cancelled_reason', 'created_at',
        ]

    def get_total_formatted(self, obj):
        return format_paise(obj.total_paise)

    def get_outstanding_formatted(self, obj):
        return format_paise(obj.outstanding_paise)


class InvoiceDetailSerializer(InvoiceListSerializer):
    lines = InvoiceLineSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    waivers = WaiverSerializer(many=True, read_only=True)
    structure_version_number = serializers.IntegerField(source='fee_structure_version.version', read_only=True)

    class Meta(InvoiceListSerializer.Meta):
        fields = InvoiceListSerializer.Meta.fields + [
            'structure_version_number', 'lines', 'payments', 'waivers',
        ]


class InvoiceCancelInputSerializer(serializers.Serializer):
    reason = serializers.CharField(required=True, allow_blank=False)


class InvoiceLateFeeInputSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class InvoiceConcessionInputSerializer(serializers.Serializer):
    fee_head = serializers.PrimaryKeyRelatedField(queryset=FeeHead.objects.all(), required=False, allow_null=True, default=None)
    type = serializers.ChoiceField(choices=ConcessionType.choices)
    value = serializers.IntegerField(required=False, default=0, min_value=0)
    reason = serializers.CharField(required=True, allow_blank=False)


class ConcessionRevokeInputSerializer(serializers.Serializer):
    reason = serializers.CharField(required=True, allow_blank=False)


class InvoiceWaiverInputSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(required=True, allow_blank=False)


class ManualPaymentInputSerializer(serializers.Serializer):
    method = serializers.ChoiceField(choices=[
        PaymentMethod.CASH,
        PaymentMethod.CHEQUE,
        PaymentMethod.UPI_OFFLINE,
        PaymentMethod.BANK_TRANSFER,
        PaymentMethod.DD,
    ])
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    paid_at = serializers.DateTimeField(required=False, allow_null=True)
    note = serializers.CharField(required=False, allow_blank=True, default="")
    proof_file = serializers.FileField(required=False, allow_null=True)
    amount_paise = serializers.IntegerField(required=False, allow_null=True)


class ConfirmOnlinePaymentInputSerializer(serializers.Serializer):
    provider_order_id = serializers.CharField(required=True)
    provider_payment_id = serializers.CharField(required=True)
    signature = serializers.CharField(required=True)


class PaymentAttemptSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    amount_formatted = serializers.SerializerMethodField()

    class Meta:
        model = PaymentAttempt
        fields = [
            'id', 'invoice', 'student', 'student_name', 'admission_number',
            'amount_paise', 'amount_formatted', 'provider', 'provider_order_id',
            'status', 'created_by_user', 'created_at', 'completed_at',
            'failure_reason', 'linked_payment',
        ]

    def get_amount_formatted(self, obj):
        return format_paise(obj.amount_paise)


class ReceiptSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='payment.student.full_name', read_only=True)
    admission_number = serializers.CharField(source='payment.student.admission_number', read_only=True)
    amount_paise = serializers.IntegerField(source='payment.amount_paise', read_only=True)
    amount_formatted = serializers.SerializerMethodField()
    method = serializers.CharField(source='payment.method', read_only=True)
    paid_at = serializers.DateTimeField(source='payment.paid_at', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)

    class Meta:
        model = Receipt
        fields = [
            'id', 'receipt_number', 'payment', 'academic_year', 'academic_year_name',
            'student_name', 'admission_number', 'amount_paise', 'amount_formatted',
            'method', 'paid_at', 'rendered_html', 'created_at',
        ]

    def get_amount_formatted(self, obj):
        return format_paise(obj.payment.amount_paise)
