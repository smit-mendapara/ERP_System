import uuid
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


def validate_image_file_extension_and_size(file):
    """Validate uploaded image size (max 2MB) and extensions."""
    max_size_mb = 2
    if file.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"Image file size cannot exceed {max_size_mb} MB.")

    valid_extensions = ('.png', '.jpg', '.jpeg', '.webp')
    name = file.name.lower()
    if not any(name.endswith(ext) for ext in valid_extensions):
        raise ValidationError("Only .png, .jpg, .jpeg, and .webp images are supported.")


def book_cover_upload_path(instance, filename):
    """Generate safe unique storage path for book cover image."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'jpg'
    return f"library/covers/{instance.id}_{uuid.uuid4().hex[:8]}.{ext}"


class Author(models.Model):
    """
    Author master record. Reusable across books.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, help_text="Author full name.")
    biography = models.TextField(blank=True, default="", help_text="Author biography or background.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Author'
        verbose_name_plural = 'Authors'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='unique_library_author_name_ci')
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs = Author.objects.filter(name__iexact=self.name)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"name": f"Author with name '{self.name}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Publisher(models.Model):
    """
    Publisher master record.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, help_text="Publisher company/house name.")
    contact_email = models.EmailField(blank=True, default="", help_text="Publisher contact email.")
    address = models.TextField(blank=True, default="", help_text="Publisher mailing address.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Publisher'
        verbose_name_plural = 'Publishers'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='unique_library_publisher_name_ci')
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs = Publisher.objects.filter(name__iexact=self.name)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"name": f"Publisher with name '{self.name}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class BookCategory(models.Model):
    """
    Genre or category classification for books (e.g. Fiction, Science, History, Mathematics).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True, help_text="Category name.")
    code = models.CharField(max_length=64, unique=True, help_text="Category short code (e.g. 'FIC', 'SCI').")
    description = models.TextField(blank=True, default="", help_text="Category description.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Category'
        verbose_name_plural = 'Book Categories'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='unique_library_category_name_ci'),
            models.UniqueConstraint(Lower('code'), name='unique_library_category_code_ci')
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs = BookCategory.objects.filter(name__iexact=self.name)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"name": f"Category with name '{self.name}' already exists."})
        if self.code:
            self.code = self.code.strip().upper()
            qs = BookCategory.objects.filter(code__iexact=self.code)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"code": f"Category with code '{self.code}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Book(models.Model):
    """
    Book title/edition catalogue record. Represents the intellectual work, not physical copy.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, help_text="Book title.")
    subtitle = models.CharField(max_length=255, blank=True, default="", help_text="Optional subtitle.")
    isbn = models.CharField(max_length=32, blank=True, default="", db_index=True, help_text="ISBN-10 or ISBN-13.")
    edition = models.CharField(max_length=64, blank=True, default="", help_text="Edition (e.g. 1st, 2nd Revised).")
    publication_year = models.PositiveIntegerField(null=True, blank=True, help_text="Year of publication.")
    language = models.CharField(max_length=64, default="English", help_text="Language of the work.")
    description = models.TextField(blank=True, default="", help_text="Synopsis or book description.")
    cover_image = models.ImageField(
        upload_to=book_cover_upload_path,
        null=True,
        blank=True,
        validators=[validate_image_file_extension_and_size],
        help_text="Optional book cover image."
    )
    authors = models.ManyToManyField(Author, related_name='books', help_text="Book authors.")
    publisher = models.ForeignKey(
        Publisher,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='books',
        help_text="Book publisher."
    )
    category = models.ForeignKey(
        BookCategory,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='books',
        help_text="Subject/Genre category."
    )
    subject = models.CharField(max_length=128, blank=True, default="", help_text="Curriculum subject or topic association.")
    is_archived = models.BooleanField(default=False, help_text="Soft-archived catalogue status.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book'
        verbose_name_plural = 'Books'
        ordering = ['title']
        indexes = [
            models.Index(fields=['title'], name='idx_library_book_title'),
            models.Index(fields=['isbn'], name='idx_library_book_isbn'),
            models.Index(fields=['is_archived'], name='idx_library_book_archived'),
        ]

    def clean(self):
        super().clean()
        if self.title:
            self.title = self.title.strip()
        if self.isbn:
            self.isbn = self.isbn.strip().replace('-', '').replace(' ', '').upper()

    def save(self, *args, **kwargs):
        if self.title:
            self.title = self.title.strip()
        if self.isbn:
            self.isbn = self.isbn.strip().replace('-', '').replace(' ', '').upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title}"


class BookAcquisition(models.Model):
    """
    Acquisition / batch purchase record for books.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name='acquisitions', help_text="Associated book catalogue entry.")
    acquisition_date = models.DateField(default=timezone.now, help_text="Date of procurement or donation.")
    quantity = models.PositiveIntegerField(default=1, help_text="Number of copies acquired.")
    supplier_vendor = models.CharField(max_length=255, help_text="Vendor, bookstore, or donor name.")
    invoice_number = models.CharField(max_length=128, blank=True, default="", help_text="Invoice / receipt / bill reference.")
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Total purchase amount for the batch (optional for donations)."
    )
    notes = models.TextField(blank=True, default="", help_text="Acquisition notes or procurement details.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Acquisition'
        verbose_name_plural = 'Book Acquisitions'
        ordering = ['-acquisition_date']

    def __str__(self):
        return f"Acquisition: {self.book.title} ({self.quantity} copies on {self.acquisition_date})"


class CopyStatus(models.TextChoices):
    AVAILABLE = 'AVAILABLE', 'Available'
    ISSUED = 'ISSUED', 'Issued'
    RESERVED = 'RESERVED', 'Reserved/Held'
    LOST = 'LOST', 'Lost'
    DAMAGED = 'DAMAGED', 'Damaged'
    MAINTENANCE = 'MAINTENANCE', 'Under Maintenance'


class CopyCondition(models.TextChoices):
    NEW = 'NEW', 'New'
    EXCELLENT = 'EXCELLENT', 'Excellent'
    GOOD = 'GOOD', 'Good'
    FAIR = 'FAIR', 'Fair'
    POOR = 'POOR', 'Poor'
    DAMAGED = 'DAMAGED', 'Damaged'


class BookCopy(models.Model):
    """
    Individual physical copy of a book catalogue item.
    Enforces unique accession number and unique barcode.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name='copies', help_text="Associated catalogue title.")
    accession_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Unique accession identifier (e.g. LIB-0001)."
    )
    barcode = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Unique barcode printed/scanned on the physical copy."
    )
    acquisition = models.ForeignKey(
        BookAcquisition,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='copies',
        help_text="Optional acquisition record this copy originated from."
    )
    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Specific replacement/purchase price for this individual copy."
    )
    shelf_location = models.CharField(
        max_length=128,
        blank=True,
        default="",
        help_text="Shelf, rack, or aisle location (e.g. Shelf A-3)."
    )
    status = models.CharField(
        max_length=32,
        choices=CopyStatus.choices,
        default=CopyStatus.AVAILABLE,
        db_index=True,
        help_text="Current physical circulation status."
    )
    condition = models.CharField(
        max_length=32,
        choices=CopyCondition.choices,
        default=CopyCondition.GOOD,
        help_text="Physical copy condition."
    )
    acquisition_date = models.DateField(null=True, blank=True, default=timezone.now, help_text="Date copy entered inventory.")
    is_archived = models.BooleanField(default=False, help_text="Archived or decommissioned status.")
    notes = models.TextField(blank=True, default="", help_text="Condition or historical notes.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Copy'
        verbose_name_plural = 'Book Copies'
        ordering = ['accession_number']
        constraints = [
            models.UniqueConstraint(Lower('accession_number'), name='unique_library_copy_accession_ci'),
            models.UniqueConstraint(Lower('barcode'), name='unique_library_copy_barcode_ci'),
        ]
        indexes = [
            models.Index(fields=['status'], name='idx_library_copy_status'),
            models.Index(fields=['shelf_location'], name='idx_library_copy_shelf'),
        ]

    def clean(self):
        super().clean()
        if self.accession_number:
            self.accession_number = self.accession_number.strip().upper()
            qs = BookCopy.objects.filter(accession_number__iexact=self.accession_number)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"accession_number": f"A copy with accession number '{self.accession_number}' already exists."})

        if self.barcode:
            self.barcode = self.barcode.strip().upper()
            qs = BookCopy.objects.filter(barcode__iexact=self.barcode)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"barcode": f"A copy with barcode '{self.barcode}' already exists."})

    def save(self, *args, **kwargs):
        if self.accession_number:
            self.accession_number = self.accession_number.strip().upper()
        if self.barcode:
            self.barcode = self.barcode.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.book.title} ({self.accession_number})"


class BorrowerType(models.TextChoices):
    STUDENT = 'STUDENT', 'Student'
    TEACHER = 'TEACHER', 'Teacher'
    OTHER_STAFF = 'OTHER_STAFF', 'Other Staff Member'


class BorrowingRule(models.Model):
    """
    Configurable circulation and fine rules per borrower category.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    borrower_type = models.CharField(
        max_length=32,
        choices=BorrowerType.choices,
        unique=True,
        help_text="Borrower category this rule applies to."
    )
    borrowing_period_days = models.PositiveIntegerField(
        default=14,
        help_text="Standard loan duration in days (Default: Student=14, Staff=30)."
    )
    max_active_books = models.PositiveIntegerField(
        default=2,
        help_text="Maximum concurrent active loans permitted (Default: Student=2, Staff=5)."
    )
    max_renewals = models.PositiveIntegerField(
        default=1,
        help_text="Maximum consecutive renewals permitted per loan."
    )
    renewal_duration_days = models.PositiveIntegerField(
        default=14,
        help_text="Renewal extension period in days."
    )
    reservation_eligibility = models.BooleanField(
        default=True,
        help_text="Whether this borrower category can reserve books."
    )
    fine_enabled = models.BooleanField(
        default=True,
        help_text="Whether overdue fines are assessed for this category."
    )
    fine_rate_per_day = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('2.00'),
        help_text="Monetary fine assessed per calendar day overdue."
    )
    grace_period_days = models.PositiveIntegerField(
        default=1,
        help_text="Grace period days before overdue fines begin calculating."
    )
    max_fine_amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('200.00'),
        help_text="Maximum cap on total fine for a single loan."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Borrowing Rule'
        verbose_name_plural = 'Borrowing Rules'
        ordering = ['borrower_type']

    def __str__(self):
        return f"Rule: {self.get_borrower_type_display()} ({self.borrowing_period_days} days, max {self.max_active_books} books)"


class LibrarySettings(models.Model):
    """
    Global library configuration singleton.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    default_collection_period_days = models.PositiveIntegerField(
        default=2,
        help_text="Days a reserved book is held for collection after notice before being re-allocated."
    )
    overdue_calculation_enabled = models.BooleanField(
        default=True,
        help_text="Whether background or on-demand overdue status calculations are active."
    )
    allow_borrower_self_renew = models.BooleanField(
        default=True,
        help_text="Allow borrowers to initiate eligible renewals from their portal."
    )
    allow_borrower_reservation = models.BooleanField(
        default=True,
        help_text="Allow borrowers to initiate book reservations from their portal."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Library Settings'
        verbose_name_plural = 'Library Settings'

    def clean(self):
        super().clean()
        if not self.pk and LibrarySettings.objects.exists():
            raise ValidationError("Only one LibrarySettings instance is permitted.")

    def save(self, *args, **kwargs):
        if not self.pk and LibrarySettings.objects.exists():
            raise ValidationError("Only one LibrarySettings instance is permitted.")
        super().save(*args, **kwargs)

    def __str__(self):
        return "Library Global Settings"


class LoanStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    RETURNED = 'RETURNED', 'Returned'
    OVERDUE = 'OVERDUE', 'Overdue'


class BookLoan(models.Model):
    """
    Circulation loan record. Tracks issue, due date, returns, renewals, and borrower reference.
    Anchors to permanent Student or Staff profile without duplicating data.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    borrower_type = models.CharField(
        max_length=32,
        choices=BorrowerType.choices,
        help_text="Borrower classification."
    )
    student = models.ForeignKey(
        'students.Student',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='library_loans',
        help_text="Student borrower reference."
    )
    staff = models.ForeignKey(
        'staff.Staff',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='library_loans',
        help_text="Staff borrower reference."
    )
    book_copy = models.ForeignKey(
        BookCopy,
        on_delete=models.PROTECT,
        related_name='loans',
        help_text="Physical copy issued."
    )
    issue_date = models.DateTimeField(default=timezone.now, help_text="Timestamp book was issued.")
    due_date = models.DateTimeField(help_text="Calculated due date.")
    return_date = models.DateTimeField(null=True, blank=True, help_text="Timestamp copy was returned.")
    status = models.CharField(
        max_length=32,
        choices=LoanStatus.choices,
        default=LoanStatus.ACTIVE,
        db_index=True,
        help_text="Current loan state."
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='issued_library_loans',
        help_text="User/Librarian who authorized the issue."
    )
    returned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='processed_return_loans',
        help_text="User/Librarian who processed the return."
    )
    return_condition = models.CharField(
        max_length=32,
        choices=CopyCondition.choices,
        blank=True,
        default="",
        help_text="Condition of copy upon return."
    )
    return_notes = models.TextField(blank=True, default="", help_text="Remarks on return.")
    renewal_count = models.PositiveIntegerField(default=0, help_text="Times this loan has been renewed.")
    initial_borrowing_rule = models.JSONField(
        default=dict,
        blank=True,
        help_text="Snapshot of borrowing rule terms applied at time of issue."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Loan'
        verbose_name_plural = 'Book Loans'
        ordering = ['-issue_date']
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(borrower_type=BorrowerType.STUDENT) & Q(student__isnull=False) & Q(staff__isnull=True)) |
                    (Q(borrower_type__in=[BorrowerType.TEACHER, BorrowerType.OTHER_STAFF]) & Q(staff__isnull=False) & Q(student__isnull=True))
                ),
                name='chk_library_loan_borrower_valid'
            ),
        ]
        indexes = [
            models.Index(fields=['status', 'due_date'], name='idx_libloan_status_due'),
            models.Index(fields=['student', 'status'], name='idx_libloan_student_status'),
            models.Index(fields=['staff', 'status'], name='idx_libloan_staff_status'),
            models.Index(fields=['book_copy', 'status'], name='idx_libloan_copy_status'),
        ]

    def clean(self):
        super().clean()
        if self.borrower_type == BorrowerType.STUDENT:
            if not self.student or self.staff:
                raise ValidationError("Student loans must reference a Student record and have null Staff.")
        elif self.borrower_type in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF]:
            if not self.staff or self.student:
                raise ValidationError("Staff loans must reference a Staff record and have null Student.")

    def __str__(self):
        borrower_name = self.student.first_name + " " + self.student.last_name if self.student else (self.staff.full_name if self.staff else "Unknown")
        return f"Loan: {self.book_copy.accession_number} to {borrower_name} (Status: {self.status})"


class BookRenewalHistory(models.Model):
    """
    Audit log of each individual renewal on a loan.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    loan = models.ForeignKey(BookLoan, on_delete=models.PROTECT, related_name='renewals', help_text="Circulation loan.")
    renewal_number = models.PositiveIntegerField(help_text="Sequential renewal count (1, 2, ...).")
    previous_due_date = models.DateTimeField(help_text="Due date prior to this renewal.")
    new_due_date = models.DateTimeField(help_text="New due date after renewal.")
    renewed_at = models.DateTimeField(default=timezone.now, help_text="Timestamp renewal occurred.")
    renewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="User who initiated or authorized the renewal."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Renewal History'
        verbose_name_plural = 'Book Renewal Histories'
        ordering = ['-renewed_at']

    def __str__(self):
        return f"Renewal #{self.renewal_number} for Loan {self.loan_id}"


class ReservationStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    AVAILABLE_FOR_COLLECTION = 'AVAILABLE_FOR_COLLECTION', 'Available for Collection'
    FULFILLED = 'FULFILLED', 'Fulfilled'
    CANCELLED = 'CANCELLED', 'Cancelled'
    EXPIRED = 'EXPIRED', 'Expired'


class BookReservation(models.Model):
    """
    Queue-based book reservation system.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name='reservations', help_text="Book title reserved.")
    borrower_type = models.CharField(
        max_length=32,
        choices=BorrowerType.choices,
        help_text="Borrower classification."
    )
    student = models.ForeignKey(
        'students.Student',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='library_reservations',
        help_text="Student reservation anchor."
    )
    staff = models.ForeignKey(
        'staff.Staff',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='library_reservations',
        help_text="Staff reservation anchor."
    )
    queue_position = models.PositiveIntegerField(default=1, help_text="Fair queue order position.")
    status = models.CharField(
        max_length=32,
        choices=ReservationStatus.choices,
        default=ReservationStatus.PENDING,
        db_index=True,
        help_text="Reservation queue status."
    )
    reserved_at = models.DateTimeField(default=timezone.now, help_text="Timestamp reservation was created.")
    held_copy = models.ForeignKey(
        BookCopy,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='held_for_reservations',
        help_text="Physical copy currently held for this reservation."
    )
    available_from = models.DateTimeField(null=True, blank=True, help_text="When held copy became available for pickup.")
    collection_deadline = models.DateTimeField(null=True, blank=True, help_text="Expiry deadline to collect held book.")
    fulfilled_at = models.DateTimeField(null=True, blank=True, help_text="When book was issued and reservation fulfilled.")
    cancelled_at = models.DateTimeField(null=True, blank=True, help_text="When reservation was cancelled.")
    notes = models.TextField(blank=True, default="", help_text="Reservation notes.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Reservation'
        verbose_name_plural = 'Book Reservations'
        ordering = ['reserved_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(borrower_type=BorrowerType.STUDENT) & Q(student__isnull=False) & Q(staff__isnull=True)) |
                    (Q(borrower_type__in=[BorrowerType.TEACHER, BorrowerType.OTHER_STAFF]) & Q(staff__isnull=False) & Q(student__isnull=True))
                ),
                name='chk_library_reservation_borrower_valid'
            ),
        ]
        indexes = [
            models.Index(fields=['book', 'status', 'queue_position'], name='idx_libres_book_status_queue'),
            models.Index(fields=['student', 'status'], name='idx_libres_student_status'),
            models.Index(fields=['staff', 'status'], name='idx_libres_staff_status'),
        ]

    def __str__(self):
        borrower_name = self.student.first_name + " " + self.student.last_name if self.student else (self.staff.full_name if self.staff else "Unknown")
        return f"Reservation: {self.book.title} for {borrower_name} (Pos #{self.queue_position}, Status: {self.status})"


class FineStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    PARTIALLY_PAID = 'PARTIALLY_PAID', 'Partially Paid'
    PAID = 'PAID', 'Paid'
    WAIVED = 'WAIVED', 'Waived'


class LibraryFine(models.Model):
    """
    Auditable fine ledger for overdue circulation loans.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    loan = models.OneToOneField(BookLoan, on_delete=models.PROTECT, related_name='fine', help_text="Related circulation loan.")
    borrower_type = models.CharField(max_length=32, choices=BorrowerType.choices)
    student = models.ForeignKey('students.Student', null=True, blank=True, on_delete=models.PROTECT, related_name='library_fines')
    staff = models.ForeignKey('staff.Staff', null=True, blank=True, on_delete=models.PROTECT, related_name='library_fines')
    overdue_days = models.PositiveIntegerField(default=0, help_text="Count of billable overdue days.")
    assessed_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), help_text="Total calculated fine.")
    waived_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), help_text="Total authorized waived amount.")
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), help_text="Total amount paid to date.")
    balance_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), help_text="Remaining unpaid balance.")
    status = models.CharField(max_length=32, choices=FineStatus.choices, default=FineStatus.PENDING, db_index=True)
    notes = models.TextField(blank=True, default="", help_text="Fine assessment notes.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Library Fine'
        verbose_name_plural = 'Library Fines'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status'], name='idx_libfine_status'),
            models.Index(fields=['student', 'status'], name='idx_libfine_student_status'),
            models.Index(fields=['staff', 'status'], name='idx_libfine_staff_status'),
        ]

    def update_balance(self):
        """Calculate balance and update status deterministically."""
        self.balance_amount = max(Decimal('0.00'), self.assessed_amount - self.waived_amount - self.paid_amount)
        if self.balance_amount == Decimal('0.00'):
            if self.assessed_amount > Decimal('0.00') and self.waived_amount == self.assessed_amount:
                self.status = FineStatus.WAIVED
            else:
                self.status = FineStatus.PAID
        elif self.paid_amount > Decimal('0.00') or self.waived_amount > Decimal('0.00'):
            self.status = FineStatus.PARTIALLY_PAID
        else:
            self.status = FineStatus.PENDING

    def __str__(self):
        return f"Fine: Loan {self.loan_id} (Assessed: {self.assessed_amount}, Balance: {self.balance_amount})"


class FinePayment(models.Model):
    """
    Individual fine payment transaction record (supports partial payments).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fine = models.ForeignKey(LibraryFine, on_delete=models.PROTECT, related_name='payments', help_text="Fine ledger entry.")
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Amount paid in this transaction.")
    payment_date = models.DateTimeField(default=timezone.now, help_text="Timestamp payment was received.")
    payment_method = models.CharField(max_length=64, default="CASH", help_text="CASH, CARD, BANK_TRANSFER, etc.")
    reference_number = models.CharField(max_length=128, blank=True, default="", help_text="Receipt or transaction reference.")
    notes = models.TextField(blank=True, default="", help_text="Payment notes.")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, help_text="User who recorded payment.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Fine Payment'
        verbose_name_plural = 'Fine Payments'
        ordering = ['-payment_date']

    def __str__(self):
        return f"Payment: {self.amount} for Fine {self.fine_id} on {self.payment_date}"


class FineWaiver(models.Model):
    """
    Individual fine waiver/reduction record with mandatory justification.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fine = models.ForeignKey(LibraryFine, on_delete=models.PROTECT, related_name='waivers', help_text="Fine ledger entry.")
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Amount waived or reduced.")
    reason = models.TextField(help_text="Mandatory justification for waiver or reduction.")
    waived_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, help_text="Authorized user approving waiver.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Fine Waiver'
        verbose_name_plural = 'Fine Waivers'
        ordering = ['-created_at']

    def __str__(self):
        return f"Waiver: {self.amount} for Fine {self.fine_id}"


class IncidentType(models.TextChoices):
    LOST = 'LOST', 'Lost'
    DAMAGED = 'DAMAGED', 'Damaged'


class BookCopyIncident(models.Model):
    """
    Incident log for lost or damaged physical copies.
    Preserves audit history and allows authorized restoration or recovery.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    copy = models.ForeignKey(BookCopy, on_delete=models.PROTECT, related_name='incidents', help_text="Affected physical copy.")
    incident_type = models.CharField(max_length=32, choices=IncidentType.choices, help_text="Lost or Damaged.")
    loan = models.ForeignKey(BookLoan, null=True, blank=True, on_delete=models.SET_NULL, related_name='incidents', help_text="Associated loan if incident occurred during borrowing.")
    responsible_student = models.ForeignKey('students.Student', null=True, blank=True, on_delete=models.SET_NULL, help_text="Responsible student if known.")
    responsible_staff = models.ForeignKey('staff.Staff', null=True, blank=True, on_delete=models.SET_NULL, help_text="Responsible staff if known.")
    reported_date = models.DateTimeField(default=timezone.now, help_text="Date incident was reported.")
    reason = models.TextField(blank=True, default="", help_text="Circumstances or description of loss/damage.")
    replacement_or_compensation_details = models.TextField(blank=True, default="", help_text="Replacement copy or compensation arrangements.")
    notes = models.TextField(blank=True, default="", help_text="Staff notes.")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='recorded_copy_incidents')
    is_resolved = models.BooleanField(default=False, help_text="Whether copy has been recovered, restored, or written off.")
    resolution_type = models.CharField(max_length=64, blank=True, default="", help_text="RECOVERED, REPAIRED, REPLACED, WRITTEN_OFF.")
    resolution_date = models.DateTimeField(null=True, blank=True, help_text="When incident was resolved.")
    resolution_notes = models.TextField(blank=True, default="", help_text="Resolution details.")
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='resolved_copy_incidents')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Book Copy Incident'
        verbose_name_plural = 'Book Copy Incidents'
        ordering = ['-reported_date']

    def __str__(self):
        return f"{self.incident_type} Incident: Copy {self.copy.accession_number} on {self.reported_date}"


class StockVerificationStatus(models.TextChoices):
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    COMPLETED = 'COMPLETED', 'Completed'
    CANCELLED = 'CANCELLED', 'Cancelled'


class StockVerification(models.Model):
    """
    Physical stock verification session.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_name = models.CharField(max_length=255, help_text="Descriptive title or reference code for audit.")
    started_at = models.DateTimeField(default=timezone.now, help_text="Session start timestamp.")
    completed_at = models.DateTimeField(null=True, blank=True, help_text="Session finalization timestamp.")
    status = models.CharField(max_length=32, choices=StockVerificationStatus.choices, default=StockVerificationStatus.IN_PROGRESS)
    notes = models.TextField(blank=True, default="", help_text="Verification session notes.")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, help_text="Staff member who initiated verification.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Stock Verification'
        verbose_name_plural = 'Stock Verifications'
        ordering = ['-started_at']

    def __str__(self):
        return f"Stock Verification: {self.session_name} ({self.status})"


class StockItemResult(models.TextChoices):
    MATCHED = 'MATCHED', 'Matched'
    MISSING = 'MISSING', 'Expected But Not Scanned'
    UNEXPECTED = 'UNEXPECTED', 'Unexpected/Unregistered'
    DUPLICATE = 'DUPLICATE', 'Duplicate Scan'
    LOST_DAMAGED = 'LOST_DAMAGED', 'Previously Lost/Damaged'


class StockVerificationItem(models.Model):
    """
    Individual scanned record within a stock verification session.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    verification = models.ForeignKey(StockVerification, on_delete=models.CASCADE, related_name='items')
    copy = models.ForeignKey(BookCopy, null=True, blank=True, on_delete=models.SET_NULL, related_name='stock_verifications')
    scanned_barcode = models.CharField(max_length=64, help_text="Exact barcode read by scanner.")
    scan_time = models.DateTimeField(default=timezone.now, help_text="Timestamp copy was scanned.")
    result_status = models.CharField(max_length=32, choices=StockItemResult.choices, help_text="Discrepancy category.")
    notes = models.TextField(blank=True, default="", help_text="Discrepancy notes.")

    class Meta:
        app_label = 'library'
        verbose_name = 'Stock Verification Item'
        verbose_name_plural = 'Stock Verification Items'
        ordering = ['scan_time']

    def __str__(self):
        return f"Scan: {self.scanned_barcode} ({self.result_status})"


class LibraryNotification(models.Model):
    """
    In-app library notifications for borrowers.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='library_notifications',
        help_text="Recipient user account."
    )
    title = models.CharField(max_length=255, help_text="Notification heading.")
    message = models.TextField(help_text="Notification body.")
    notification_type = models.CharField(
        max_length=64,
        help_text="ISSUE, RETURN, DUE_REMINDER, OVERDUE, RESERVATION_READY, RESERVATION_EXPIRY, FINE_ASSESSED, FINE_PAID, GENERAL"
    )
    is_read = models.BooleanField(default=False, db_index=True)
    data = models.JSONField(default=dict, blank=True, help_text="Contextual payload (loan_id, reservation_id, etc.).")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        app_label = 'library'
        verbose_name = 'Library Notification'
        verbose_name_plural = 'Library Notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification to {self.user.username}: {self.title}"
