from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework import serializers

from students.models import Student
from staff.models import Staff
from .models import (
    Author,
    Publisher,
    BookCategory,
    Book,
    BookCopy,
    BookAcquisition,
    BookLoan,
    BookRenewalHistory,
    BookReservation,
    LibraryFine,
    FinePayment,
    FineWaiver,
    BookCopyIncident,
    StockVerification,
    StockVerificationItem,
    LibraryNotification,
    CopyStatus,
    CopyCondition,
    LoanStatus,
    ReservationStatus,
    FineStatus,
    IncidentType,
    BorrowerType,
    BorrowingRule,
    LibrarySettings,
)

User = get_user_model()


# ==============================================================================
# Master Records Serializers
# ==============================================================================

class AuthorSerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Author
        fields = ['id', 'name', 'biography', 'books_count', 'created_at', 'updated_at']


class PublisherSerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Publisher
        fields = ['id', 'name', 'contact_email', 'address', 'books_count', 'created_at', 'updated_at']


class BookCategorySerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = BookCategory
        fields = ['id', 'name', 'code', 'description', 'books_count', 'created_at', 'updated_at']


# ==============================================================================
# Catalogue & Physical Copies Serializers
# ==============================================================================

class BookCopySimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookCopy
        fields = [
            'id', 'accession_number', 'barcode', 'shelf_location',
            'status', 'condition', 'purchase_price', 'acquisition_date',
            'is_archived', 'notes'
        ]


class BookListSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True, read_only=True)
    publisher = PublisherSerializer(read_only=True)
    category = BookCategorySerializer(read_only=True)
    total_copies_count = serializers.IntegerField(read_only=True, default=0)
    available_copies_count = serializers.IntegerField(read_only=True, default=0)
    issued_copies_count = serializers.IntegerField(read_only=True, default=0)
    reserved_copies_count = serializers.IntegerField(read_only=True, default=0)
    lost_copies_count = serializers.IntegerField(read_only=True, default=0)
    damaged_copies_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'subtitle', 'isbn', 'edition', 'publication_year',
            'language', 'description', 'cover_image', 'subject', 'is_archived',
            'authors', 'publisher', 'category',
            'total_copies_count', 'available_copies_count', 'issued_copies_count',
            'reserved_copies_count', 'lost_copies_count', 'damaged_copies_count',
            'created_at', 'updated_at'
        ]


class BookDetailSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True, read_only=True)
    publisher = PublisherSerializer(read_only=True)
    category = BookCategorySerializer(read_only=True)
    copies = BookCopySimpleSerializer(many=True, read_only=True)
    total_copies_count = serializers.IntegerField(read_only=True, default=0)
    available_copies_count = serializers.IntegerField(read_only=True, default=0)
    issued_copies_count = serializers.IntegerField(read_only=True, default=0)
    reserved_copies_count = serializers.IntegerField(read_only=True, default=0)
    lost_copies_count = serializers.IntegerField(read_only=True, default=0)
    damaged_copies_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'subtitle', 'isbn', 'edition', 'publication_year',
            'language', 'description', 'cover_image', 'subject', 'is_archived',
            'authors', 'publisher', 'category', 'copies',
            'total_copies_count', 'available_copies_count', 'issued_copies_count',
            'reserved_copies_count', 'lost_copies_count', 'damaged_copies_count',
            'created_at', 'updated_at'
        ]


class BookCreateUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    subtitle = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    isbn = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    edition = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    publication_year = serializers.IntegerField(required=False, allow_null=True)
    language = serializers.CharField(max_length=64, required=False, default="English")
    description = serializers.CharField(required=False, allow_blank=True, default="")
    cover_image = serializers.ImageField(required=False, allow_null=True)
    author_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list)
    publisher_id = serializers.UUIDField(required=False, allow_null=True)
    category_id = serializers.UUIDField(required=False, allow_null=True)
    subject = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")


class BookCopySerializer(serializers.ModelSerializer):
    book = BookListSerializer(read_only=True)
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_isbn = serializers.CharField(source='book.isbn', read_only=True)

    class Meta:
        model = BookCopy
        fields = [
            'id', 'book', 'book_title', 'book_isbn', 'accession_number',
            'barcode', 'acquisition', 'purchase_price', 'shelf_location',
            'status', 'condition', 'acquisition_date', 'is_archived',
            'notes', 'created_at', 'updated_at'
        ]


class BookCopyCreateSerializer(serializers.Serializer):
    book_id = serializers.UUIDField()
    accession_number = serializers.CharField(max_length=64, required=False, allow_blank=True)
    barcode = serializers.CharField(max_length=64, required=False, allow_blank=True)
    purchase_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    shelf_location = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    condition = serializers.ChoiceField(choices=CopyCondition.choices, required=False, default=CopyCondition.GOOD)
    acquisition_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class BookCopyUpdateSerializer(serializers.Serializer):
    shelf_location = serializers.CharField(max_length=128, required=False, allow_blank=True)
    condition = serializers.ChoiceField(choices=CopyCondition.choices, required=False)
    purchase_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class BookAcquisitionSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    copies_count = serializers.IntegerField(source='copies.count', read_only=True)

    class Meta:
        model = BookAcquisition
        fields = [
            'id', 'book', 'book_title', 'acquisition_date', 'quantity',
            'supplier_vendor', 'invoice_number', 'total_amount', 'notes',
            'copies_count', 'created_at', 'updated_at'
        ]


class BookAcquisitionCreateSerializer(serializers.Serializer):
    book_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)
    supplier_vendor = serializers.CharField(max_length=255)
    acquisition_date = serializers.DateField(required=False, allow_null=True)
    invoice_number = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    shelf_location = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


# ==============================================================================
# Configuration & Librarian Serializers
# ==============================================================================

class BorrowingRuleSerializer(serializers.ModelSerializer):
    borrower_type_display = serializers.CharField(source='get_borrower_type_display', read_only=True)

    class Meta:
        model = BorrowingRule
        fields = [
            'id', 'borrower_type', 'borrower_type_display',
            'borrowing_period_days', 'max_active_books', 'max_renewals',
            'renewal_duration_days', 'reservation_eligibility',
            'fine_enabled', 'fine_rate_per_day', 'grace_period_days',
            'max_fine_amount', 'created_at', 'updated_at'
        ]


class LibrarySettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibrarySettings
        fields = [
            'id', 'default_collection_period_days', 'overdue_calculation_enabled',
            'allow_borrower_self_renew', 'allow_borrower_reservation', 'updated_at'
        ]


class LibrarianUserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    is_librarian = serializers.SerializerMethodField()
    employee_id = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()
    designation_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'is_librarian',
            'is_active',
            'employee_id',
            'department_name',
            'designation_name'
        ]

    def get_full_name(self, obj):
        if hasattr(obj, 'staff_profile') and obj.staff_profile and obj.staff_profile.full_name:
            return obj.staff_profile.full_name
        name = f"{obj.first_name} {obj.last_name}".strip()
        return name if name else obj.username

    def get_is_librarian(self, obj):
        return obj.groups.filter(name='Librarian').exists()

    def get_employee_id(self, obj):
        if hasattr(obj, 'staff_profile') and obj.staff_profile:
            return obj.staff_profile.employee_id
        return None

    def get_department_name(self, obj):
        if hasattr(obj, 'staff_profile') and obj.staff_profile and obj.staff_profile.department:
            return obj.staff_profile.department.name
        return None

    def get_designation_name(self, obj):
        if hasattr(obj, 'staff_profile') and obj.staff_profile and obj.staff_profile.designation:
            return obj.staff_profile.designation.name
        return None


# ==============================================================================
# Circulation Serializers
# ==============================================================================

class BookRenewalHistorySerializer(serializers.ModelSerializer):
    renewed_by_username = serializers.CharField(source='renewed_by.username', read_only=True, default="")

    class Meta:
        model = BookRenewalHistory
        fields = ['id', 'renewal_number', 'previous_due_date', 'new_due_date', 'renewed_at', 'renewed_by_username']


class BookLoanListSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book_copy.book.title', read_only=True)
    accession_number = serializers.CharField(source='book_copy.accession_number', read_only=True)
    barcode = serializers.CharField(source='book_copy.barcode', read_only=True)
    borrower_name = serializers.SerializerMethodField()
    borrower_identifier = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()

    class Meta:
        model = BookLoan
        fields = [
            'id', 'borrower_type', 'book_title', 'accession_number', 'barcode',
            'borrower_name', 'borrower_identifier', 'issue_date', 'due_date',
            'return_date', 'status', 'renewal_count', 'is_overdue', 'created_at'
        ]

    def get_borrower_name(self, obj):
        if obj.student:
            return f"{obj.student.first_name} {obj.student.last_name}".strip()
        if obj.staff:
            return obj.staff.full_name
        return "Unknown"

    def get_borrower_identifier(self, obj):
        if obj.student:
            return obj.student.admission_number
        if obj.staff:
            return obj.staff.employee_id
        return ""

    def get_is_overdue(self, obj):
        from django.utils import timezone
        return obj.status == LoanStatus.ACTIVE and obj.due_date < timezone.now()


class BookLoanDetailSerializer(serializers.ModelSerializer):
    book_copy = BookCopySerializer(read_only=True)
    borrower_name = serializers.SerializerMethodField()
    borrower_identifier = serializers.SerializerMethodField()
    renewals = BookRenewalHistorySerializer(many=True, read_only=True)
    issued_by_username = serializers.CharField(source='issued_by.username', read_only=True, default="")
    returned_by_username = serializers.CharField(source='returned_by.username', read_only=True, default="")
    fine = serializers.SerializerMethodField()

    class Meta:
        model = BookLoan
        fields = [
            'id', 'borrower_type', 'book_copy', 'student', 'staff',
            'borrower_name', 'borrower_identifier', 'issue_date', 'due_date',
            'return_date', 'status', 'issued_by_username', 'returned_by_username',
            'return_condition', 'return_notes', 'renewal_count',
            'initial_borrowing_rule', 'renewals', 'fine', 'created_at', 'updated_at'
        ]

    def get_borrower_name(self, obj):
        if obj.student:
            return f"{obj.student.first_name} {obj.student.last_name}".strip()
        if obj.staff:
            return obj.staff.full_name
        return "Unknown"

    def get_borrower_identifier(self, obj):
        if obj.student:
            return obj.student.admission_number
        if obj.staff:
            return obj.staff.employee_id
        return ""

    def get_fine(self, obj):
        if hasattr(obj, 'fine'):
            return {
                'id': str(obj.fine.id),
                'assessed_amount': str(obj.fine.assessed_amount),
                'paid_amount': str(obj.fine.paid_amount),
                'waived_amount': str(obj.fine.waived_amount),
                'balance_amount': str(obj.fine.balance_amount),
                'status': obj.fine.status,
            }
        return None


class BookIssueInputSerializer(serializers.Serializer):
    borrower_type = serializers.ChoiceField(choices=BorrowerType.choices)
    student_id = serializers.UUIDField(required=False, allow_null=True)
    staff_id = serializers.UUIDField(required=False, allow_null=True)
    copy_id = serializers.UUIDField(required=False, allow_null=True)
    barcode = serializers.CharField(max_length=64, required=False, allow_blank=True)
    accession_number = serializers.CharField(max_length=64, required=False, allow_blank=True)
    custom_due_date = serializers.DateTimeField(required=False, allow_null=True)

    def validate(self, attrs):
        if not attrs.get('copy_id') and not attrs.get('barcode') and not attrs.get('accession_number'):
            raise serializers.ValidationError("At least one copy identifier (copy_id, barcode, or accession_number) must be provided.")
        if attrs.get('borrower_type') == BorrowerType.STUDENT and not attrs.get('student_id'):
            raise serializers.ValidationError("student_id is required for student loans.")
        if attrs.get('borrower_type') in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF] and not attrs.get('staff_id'):
            raise serializers.ValidationError("staff_id is required for staff loans.")
        return attrs


class BookReturnInputSerializer(serializers.Serializer):
    copy_id = serializers.UUIDField(required=False, allow_null=True)
    barcode = serializers.CharField(max_length=64, required=False, allow_blank=True)
    accession_number = serializers.CharField(max_length=64, required=False, allow_blank=True)
    loan_id = serializers.UUIDField(required=False, allow_null=True)
    return_condition = serializers.ChoiceField(choices=CopyCondition.choices, required=False, allow_blank=True)
    return_notes = serializers.CharField(required=False, allow_blank=True, default="")


class BookRenewalInputSerializer(serializers.Serializer):
    loan_id = serializers.UUIDField()


# ==============================================================================
# Reservations Serializers
# ==============================================================================

class BookReservationSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_isbn = serializers.CharField(source='book.isbn', read_only=True)
    borrower_name = serializers.SerializerMethodField()
    borrower_identifier = serializers.SerializerMethodField()
    held_copy_accession = serializers.CharField(source='held_copy.accession_number', read_only=True, default="")

    class Meta:
        model = BookReservation
        fields = [
            'id', 'book', 'book_title', 'book_isbn', 'borrower_type',
            'student', 'staff', 'borrower_name', 'borrower_identifier',
            'queue_position', 'status', 'reserved_at', 'held_copy',
            'held_copy_accession', 'available_from', 'collection_deadline',
            'fulfilled_at', 'cancelled_at', 'notes', 'created_at'
        ]

    def get_borrower_name(self, obj):
        if obj.student:
            return f"{obj.student.first_name} {obj.student.last_name}".strip()
        if obj.staff:
            return obj.staff.full_name
        return "Unknown"

    def get_borrower_identifier(self, obj):
        if obj.student:
            return obj.student.admission_number
        if obj.staff:
            return obj.staff.employee_id
        return ""


class BookReservationCreateSerializer(serializers.Serializer):
    book_id = serializers.UUIDField()
    borrower_type = serializers.ChoiceField(choices=BorrowerType.choices, required=False)
    student_id = serializers.UUIDField(required=False, allow_null=True)
    staff_id = serializers.UUIDField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


# ==============================================================================
# Overdue & Fines Serializers
# ==============================================================================

class FinePaymentSerializer(serializers.ModelSerializer):
    recorded_by_username = serializers.CharField(source='recorded_by.username', read_only=True, default="")

    class Meta:
        model = FinePayment
        fields = [
            'id', 'fine', 'amount', 'payment_date', 'payment_method',
            'reference_number', 'notes', 'recorded_by_username', 'created_at'
        ]


class FineWaiverSerializer(serializers.ModelSerializer):
    waived_by_username = serializers.CharField(source='waived_by.username', read_only=True, default="")

    class Meta:
        model = FineWaiver
        fields = ['id', 'fine', 'amount', 'reason', 'waived_by_username', 'created_at']


class LibraryFineSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='loan.book_copy.book.title', read_only=True)
    accession_number = serializers.CharField(source='loan.book_copy.accession_number', read_only=True)
    borrower_name = serializers.SerializerMethodField()
    borrower_identifier = serializers.SerializerMethodField()
    payments = FinePaymentSerializer(many=True, read_only=True)
    waivers = FineWaiverSerializer(many=True, read_only=True)

    class Meta:
        model = LibraryFine
        fields = [
            'id', 'loan', 'book_title', 'accession_number', 'borrower_type',
            'borrower_name', 'borrower_identifier', 'overdue_days',
            'assessed_amount', 'waived_amount', 'paid_amount', 'balance_amount',
            'status', 'notes', 'payments', 'waivers', 'created_at', 'updated_at'
        ]

    def get_borrower_name(self, obj):
        if obj.student:
            return f"{obj.student.first_name} {obj.student.last_name}".strip()
        if obj.staff:
            return obj.staff.full_name
        return "Unknown"

    def get_borrower_identifier(self, obj):
        if obj.student:
            return obj.student.admission_number
        if obj.staff:
            return obj.staff.employee_id
        return ""


class FinePaymentInputSerializer(serializers.Serializer):
    fine_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    payment_method = serializers.CharField(max_length=64, default="CASH")
    reference_number = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class FineWaiverInputSerializer(serializers.Serializer):
    fine_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    reason = serializers.CharField(min_length=3, help_text="Mandatory reason for fine waiver or reduction.")


# ==============================================================================
# Lost and Damaged Copies Serializers
# ==============================================================================

class BookCopyIncidentSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='copy.book.title', read_only=True)
    accession_number = serializers.CharField(source='copy.accession_number', read_only=True)
    barcode = serializers.CharField(source='copy.barcode', read_only=True)
    responsible_borrower_name = serializers.SerializerMethodField()
    recorded_by_username = serializers.CharField(source='recorded_by.username', read_only=True, default="")
    resolved_by_username = serializers.CharField(source='resolved_by.username', read_only=True, default="")

    class Meta:
        model = BookCopyIncident
        fields = [
            'id', 'copy', 'book_title', 'accession_number', 'barcode',
            'incident_type', 'loan', 'responsible_borrower_name', 'reported_date',
            'reason', 'replacement_or_compensation_details', 'notes',
            'recorded_by_username', 'is_resolved', 'resolution_type',
            'resolution_date', 'resolution_notes', 'resolved_by_username',
            'created_at'
        ]

    def get_responsible_borrower_name(self, obj):
        if obj.responsible_student:
            return f"{obj.responsible_student.first_name} {obj.responsible_student.last_name}"
        if obj.responsible_staff:
            return obj.responsible_staff.full_name
        return ""


class MarkLostDamagedInputSerializer(serializers.Serializer):
    copy_id = serializers.UUIDField()
    incident_type = serializers.ChoiceField(choices=IncidentType.choices)
    loan_id = serializers.UUIDField(required=False, allow_null=True)
    student_id = serializers.UUIDField(required=False, allow_null=True)
    staff_id = serializers.UUIDField(required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    replacement_or_compensation_details = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ResolveIncidentInputSerializer(serializers.Serializer):
    incident_id = serializers.UUIDField()
    resolution_type = serializers.CharField(max_length=64)
    resolution_notes = serializers.CharField(required=False, allow_blank=True, default="")
    restore_copy_to_available = serializers.BooleanField(default=False)


# ==============================================================================
# Stock Verification Serializers
# ==============================================================================

class StockVerificationItemSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='copy.book.title', read_only=True, default="")
    accession_number = serializers.CharField(source='copy.accession_number', read_only=True, default="")

    class Meta:
        model = StockVerificationItem
        fields = [
            'id', 'copy', 'book_title', 'accession_number',
            'scanned_barcode', 'scan_time', 'result_status', 'notes'
        ]


class StockVerificationDetailSerializer(serializers.ModelSerializer):
    items = StockVerificationItemSerializer(many=True, read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True, default="")
    discrepancy_counts = serializers.SerializerMethodField()

    class Meta:
        model = StockVerification
        fields = [
            'id', 'session_name', 'started_at', 'completed_at', 'status',
            'notes', 'created_by_username', 'discrepancy_counts', 'items', 'created_at'
        ]

    def get_discrepancy_counts(self, obj):
        counts = {}
        for item in obj.items.all():
            counts[item.result_status] = counts.get(item.result_status, 0) + 1
        return counts


class StockVerificationListSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(source='created_by.username', read_only=True, default="")
    scanned_items_count = serializers.IntegerField(source='items.count', read_only=True)

    class Meta:
        model = StockVerification
        fields = [
            'id', 'session_name', 'started_at', 'completed_at', 'status',
            'notes', 'created_by_username', 'scanned_items_count', 'created_at'
        ]


class StockScanInputSerializer(serializers.Serializer):
    barcode = serializers.CharField(max_length=64)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


# ==============================================================================
# Notifications & Borrower Eligibility Serializers
# ==============================================================================

class LibraryNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryNotification
        fields = ['id', 'title', 'message', 'notification_type', 'is_read', 'data', 'created_at']


class BorrowerEligibilitySerializer(serializers.Serializer):
    is_eligible = serializers.BooleanField()
    reasons = serializers.ListField(child=serializers.CharField())
    active_loans_count = serializers.IntegerField()
    max_active_books = serializers.IntegerField()
    borrowing_period_days = serializers.IntegerField()
