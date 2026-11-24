import datetime
from decimal import Decimal
from django.db.models import (
    Q, Count, Case, When, IntegerField, Prefetch, Sum, Value, F
)
from django.utils import timezone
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
    LoanStatus,
    ReservationStatus,
    FineStatus,
    BorrowerType,
    BorrowingRule,
    LibrarySettings,
)


def get_annotated_books_queryset():
    """
    Returns Book queryset annotated with live physical copy statistics:
    total, available, issued, reserved, lost, and damaged copies.
    """
    return Book.objects.annotate(
        total_copies_count=Count(
            Case(
                When(copies__is_archived=False, then=1),
                output_field=IntegerField()
            )
        ),
        available_copies_count=Count(
            Case(
                When(copies__is_archived=False, copies__status=CopyStatus.AVAILABLE, then=1),
                output_field=IntegerField()
            )
        ),
        issued_copies_count=Count(
            Case(
                When(copies__is_archived=False, copies__status=CopyStatus.ISSUED, then=1),
                output_field=IntegerField()
            )
        ),
        reserved_copies_count=Count(
            Case(
                When(copies__is_archived=False, copies__status=CopyStatus.RESERVED, then=1),
                output_field=IntegerField()
            )
        ),
        lost_copies_count=Count(
            Case(
                When(copies__is_archived=False, copies__status=CopyStatus.LOST, then=1),
                output_field=IntegerField()
            )
        ),
        damaged_copies_count=Count(
            Case(
                When(copies__is_archived=False, copies__status=CopyStatus.DAMAGED, then=1),
                output_field=IntegerField()
            )
        ),
    ).select_related('publisher', 'category').prefetch_related('authors')


def list_books(
    *,
    search=None,
    category_id=None,
    author_id=None,
    publisher_id=None,
    is_archived=False,
    available_only=False
):
    """
    Filter and search book catalogue.
    """
    qs = get_annotated_books_queryset()

    if is_archived is not None:
        qs = qs.filter(is_archived=is_archived)

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(title__icontains=term) |
            Q(subtitle__icontains=term) |
            Q(isbn__icontains=term) |
            Q(subject__icontains=term) |
            Q(authors__name__icontains=term) |
            Q(publisher__name__icontains=term)
        )

    if category_id:
        qs = qs.filter(category_id=category_id)

    if author_id:
        qs = qs.filter(authors__id=author_id)

    if publisher_id:
        qs = qs.filter(publisher_id=publisher_id)

    if available_only:
        qs = qs.filter(available_copies_count__gt=0)

    return qs.distinct().order_by('title')


def get_book_detail(book_id):
    """Retrieve single book with copy statistics, authors, publisher, and copies."""
    return get_annotated_books_queryset().prefetch_related(
        Prefetch(
            'copies',
            queryset=BookCopy.objects.filter(is_archived=False).order_by('accession_number')
        )
    ).get(id=book_id)


def list_book_copies(
    *,
    book_id=None,
    search=None,
    status=None,
    condition=None,
    shelf_location=None,
    is_archived=False
):
    """Retrieve book copies with filtering."""
    qs = BookCopy.objects.select_related('book', 'acquisition').all()

    if is_archived is not None:
        qs = qs.filter(is_archived=is_archived)

    if book_id:
        qs = qs.filter(book_id=book_id)

    if status:
        qs = qs.filter(status=status)

    if condition:
        qs = qs.filter(condition=condition)

    if shelf_location:
        qs = qs.filter(shelf_location__icontains=shelf_location.strip())

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(accession_number__icontains=term) |
            Q(barcode__icontains=term) |
            Q(shelf_location__icontains=term) |
            Q(book__title__icontains=term) |
            Q(book__isbn__icontains=term)
        )

    return qs.order_by('accession_number')


def get_copy_by_id(copy_id):
    return BookCopy.objects.select_related('book', 'acquisition').get(id=copy_id)


def get_copy_by_barcode(barcode):
    return BookCopy.objects.select_related('book', 'acquisition').get(barcode__iexact=barcode.strip().upper())


def get_copy_by_accession(accession_number):
    return BookCopy.objects.select_related('book', 'acquisition').get(accession_number__iexact=accession_number.strip().upper())


def list_authors(search=None):
    qs = Author.objects.annotate(books_count=Count('books')).all()
    if search:
        qs = qs.filter(name__icontains=search.strip())
    return qs.order_by('name')


def list_publishers(search=None):
    qs = Publisher.objects.annotate(books_count=Count('books')).all()
    if search:
        qs = qs.filter(name__icontains=search.strip())
    return qs.order_by('name')


def list_categories(search=None):
    qs = BookCategory.objects.annotate(books_count=Count('books')).all()
    if search:
        term = search.strip()
        qs = qs.filter(Q(name__icontains=term) | Q(code__icontains=term))
    return qs.order_by('name')


def list_acquisitions(*, book_id=None, search=None):
    qs = BookAcquisition.objects.select_related('book').prefetch_related('copies').all()
    if book_id:
        qs = qs.filter(book_id=book_id)
    if search:
        term = search.strip()
        qs = qs.filter(
            Q(supplier_vendor__icontains=term) |
            Q(invoice_number__icontains=term) |
            Q(book__title__icontains=term)
        )
    return qs.order_by('-acquisition_date')


def get_borrowing_rules():
    """Retrieve all borrowing rules, or create defaults if missing."""
    rules = list(BorrowingRule.objects.all().order_by('borrower_type'))
    if len(rules) < 3:
        # Auto-seed defaults if needed
        defaults = [
            (BorrowerType.STUDENT, 14, 2, 1, 14, True, True, Decimal('2.00'), 1, Decimal('200.00')),
            (BorrowerType.TEACHER, 30, 5, 1, 30, True, False, Decimal('0.00'), 3, Decimal('0.00')),
            (BorrowerType.OTHER_STAFF, 30, 5, 1, 30, True, True, Decimal('2.00'), 2, Decimal('200.00')),
        ]
        for b_type, period, max_b, max_ren, ren_dur, res_elig, fine_en, fine_r, grace, max_f in defaults:
            rule, _ = BorrowingRule.objects.get_or_create(
                borrower_type=b_type,
                defaults={
                    'borrowing_period_days': period,
                    'max_active_books': max_b,
                    'max_renewals': max_ren,
                    'renewal_duration_days': ren_dur,
                    'reservation_eligibility': res_elig,
                    'fine_enabled': fine_en,
                    'fine_rate_per_day': fine_r,
                    'grace_period_days': grace,
                    'max_fine_amount': max_f,
                }
            )
        rules = list(BorrowingRule.objects.all().order_by('borrower_type'))
    return rules


def get_borrowing_rule_for_type(borrower_type):
    rules = {r.borrower_type: r for r in get_borrowing_rules()}
    return rules.get(borrower_type)


def get_library_settings():
    settings, _ = LibrarySettings.objects.get_or_create(
        defaults={
            'default_collection_period_days': 2,
            'overdue_calculation_enabled': True,
            'allow_borrower_self_renew': True,
            'allow_borrower_reservation': True,
        }
    )
    return settings


def list_loans(
    *,
    borrower_type=None,
    student_id=None,
    staff_id=None,
    book_id=None,
    status=None,
    search=None,
    overdue_only=False
):
    """Retrieve loan records with comprehensive filtering."""
    qs = BookLoan.objects.select_related(
        'book_copy',
        'book_copy__book',
        'student',
        'staff',
        'issued_by',
        'returned_by'
    ).prefetch_related('renewals', 'fine').all()

    if borrower_type:
        qs = qs.filter(borrower_type=borrower_type)

    if student_id:
        qs = qs.filter(student_id=student_id)

    if staff_id:
        qs = qs.filter(staff_id=staff_id)

    if book_id:
        qs = qs.filter(book_copy__book_id=book_id)

    if status:
        qs = qs.filter(status=status)

    if overdue_only:
        now = timezone.now()
        qs = qs.filter(status=LoanStatus.ACTIVE, due_date__lt=now)

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(book_copy__accession_number__icontains=term) |
            Q(book_copy__barcode__icontains=term) |
            Q(book_copy__book__title__icontains=term) |
            Q(student__admission_number__icontains=term) |
            Q(student__first_name__icontains=term) |
            Q(student__last_name__icontains=term) |
            Q(staff__employee_id__icontains=term) |
            Q(staff__full_name__icontains=term)
        )

    return qs.order_by('-issue_date')


def get_loan_detail(loan_id):
    return BookLoan.objects.select_related(
        'book_copy',
        'book_copy__book',
        'student',
        'staff',
        'issued_by',
        'returned_by'
    ).prefetch_related('renewals', 'fine', 'fine__payments', 'fine__waivers').get(id=loan_id)


def list_reservations(
    *,
    book_id=None,
    borrower_type=None,
    student_id=None,
    staff_id=None,
    status=None,
    search=None
):
    qs = BookReservation.objects.select_related(
        'book',
        'held_copy',
        'student',
        'staff'
    ).all()

    if book_id:
        qs = qs.filter(book_id=book_id)

    if borrower_type:
        qs = qs.filter(borrower_type=borrower_type)

    if student_id:
        qs = qs.filter(student_id=student_id)

    if staff_id:
        qs = qs.filter(staff_id=staff_id)

    if status:
        qs = qs.filter(status=status)

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(book__title__icontains=term) |
            Q(student__admission_number__icontains=term) |
            Q(student__first_name__icontains=term) |
            Q(student__last_name__icontains=term) |
            Q(staff__employee_id__icontains=term) |
            Q(staff__full_name__icontains=term) |
            Q(held_copy__accession_number__icontains=term)
        )

    return qs.order_by('reserved_at')


def list_fines(
    *,
    borrower_type=None,
    student_id=None,
    staff_id=None,
    status=None,
    search=None,
    outstanding_only=False
):
    qs = LibraryFine.objects.select_related(
        'loan',
        'loan__book_copy',
        'loan__book_copy__book',
        'student',
        'staff'
    ).prefetch_related('payments', 'waivers').all()

    if borrower_type:
        qs = qs.filter(borrower_type=borrower_type)

    if student_id:
        qs = qs.filter(student_id=student_id)

    if staff_id:
        qs = qs.filter(staff_id=staff_id)

    if status:
        qs = qs.filter(status=status)

    if outstanding_only:
        qs = qs.filter(balance_amount__gt=Decimal('0.00'))

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(loan__book_copy__book__title__icontains=term) |
            Q(loan__book_copy__accession_number__icontains=term) |
            Q(student__admission_number__icontains=term) |
            Q(student__first_name__icontains=term) |
            Q(student__last_name__icontains=term) |
            Q(staff__employee_id__icontains=term) |
            Q(staff__full_name__icontains=term)
        )

    return qs.order_by('-created_at')


def list_copy_incidents(*, copy_id=None, incident_type=None, is_resolved=None, search=None):
    qs = BookCopyIncident.objects.select_related(
        'copy',
        'copy__book',
        'loan',
        'responsible_student',
        'responsible_staff',
        'recorded_by',
        'resolved_by'
    ).all()

    if copy_id:
        qs = qs.filter(copy_id=copy_id)

    if incident_type:
        qs = qs.filter(incident_type=incident_type)

    if is_resolved is not None:
        qs = qs.filter(is_resolved=is_resolved)

    if search:
        term = search.strip()
        qs = qs.filter(
            Q(copy__accession_number__icontains=term) |
            Q(copy__barcode__icontains=term) |
            Q(copy__book__title__icontains=term) |
            Q(reason__icontains=term)
        )

    return qs.order_by('-reported_date')


def list_stock_verifications(*, status=None):
    qs = StockVerification.objects.select_related('created_by').prefetch_related('items').all()
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-started_at')


def get_stock_verification_detail(verification_id):
    return StockVerification.objects.select_related('created_by').prefetch_related(
        Prefetch('items', queryset=StockVerificationItem.objects.select_related('copy', 'copy__book').order_by('scan_time'))
    ).get(id=verification_id)


def list_user_notifications(user_id, unread_only=False):
    qs = LibraryNotification.objects.filter(user_id=user_id)
    if unread_only:
        qs = qs.filter(is_read=False)
    return qs.order_by('-created_at')


def get_library_dashboard_metrics():
    """
    Computes dashboard summary metrics with query optimization.
    """
    total_titles = Book.objects.filter(is_archived=False).count()
    copy_stats = BookCopy.objects.filter(is_archived=False).aggregate(
        total=Count('id'),
        available=Count(Case(When(status=CopyStatus.AVAILABLE, then=1), output_field=IntegerField())),
        issued=Count(Case(When(status=CopyStatus.ISSUED, then=1), output_field=IntegerField())),
        reserved=Count(Case(When(status=CopyStatus.RESERVED, then=1), output_field=IntegerField())),
        lost=Count(Case(When(status=CopyStatus.LOST, then=1), output_field=IntegerField())),
        damaged=Count(Case(When(status=CopyStatus.DAMAGED, then=1), output_field=IntegerField())),
    )

    now = timezone.now()
    overdue_loans_count = BookLoan.objects.filter(status=LoanStatus.ACTIVE, due_date__lt=now).count()
    fines_agg = LibraryFine.objects.aggregate(
        total_assessed=Sum('assessed_amount'),
        total_paid=Sum('paid_amount'),
        total_waived=Sum('waived_amount'),
        total_outstanding=Sum('balance_amount'),
    )

    pending_reservations_count = BookReservation.objects.filter(status=ReservationStatus.PENDING).count()
    ready_for_collection_count = BookReservation.objects.filter(status=ReservationStatus.AVAILABLE_FOR_COLLECTION).count()

    recent_issues = BookLoan.objects.select_related('book_copy__book', 'student', 'staff').order_by('-issue_date')[:5]
    recent_returns = BookLoan.objects.filter(status=LoanStatus.RETURNED).select_related('book_copy__book', 'student', 'staff').order_by('-return_date')[:5]
    overdue_loans = BookLoan.objects.filter(status=LoanStatus.ACTIVE, due_date__lt=now).select_related('book_copy__book', 'student', 'staff').order_by('due_date')[:5]
    reservations_awaiting_pickup = BookReservation.objects.filter(status=ReservationStatus.AVAILABLE_FOR_COLLECTION).select_related('book', 'held_copy', 'student', 'staff').order_by('collection_deadline')[:5]

    return {
        'total_titles': total_titles,
        'total_copies': copy_stats['total'] or 0,
        'available_copies': copy_stats['available'] or 0,
        'issued_copies': copy_stats['issued'] or 0,
        'reserved_copies': copy_stats['reserved'] or 0,
        'lost_copies': copy_stats['lost'] or 0,
        'damaged_copies': copy_stats['damaged'] or 0,
        'overdue_loans_count': overdue_loans_count,
        'outstanding_fines': fines_agg['total_outstanding'] or Decimal('0.00'),
        'total_fines_collected': fines_agg['total_paid'] or Decimal('0.00'),
        'total_fines_waived': fines_agg['total_waived'] or Decimal('0.00'),
        'pending_reservations_count': pending_reservations_count,
        'ready_for_collection_count': ready_for_collection_count,
        'recent_issues': recent_issues,
        'recent_returns': recent_returns,
        'overdue_loans': overdue_loans,
        'reservations_awaiting_pickup': reservations_awaiting_pickup,
    }
