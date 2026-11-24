import datetime
import math
from decimal import Decimal
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import transaction, models
from django.db.models import Q, Max
from django.utils import timezone

from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes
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
    StockVerificationStatus,
    StockItemResult,
    BorrowerType,
    BorrowingRule,
    LibrarySettings,
)
from .selectors import (
    get_borrowing_rule_for_type,
    get_borrowing_rules,
    get_library_settings,
    get_copy_by_barcode,
    get_copy_by_accession,
)

User = get_user_model()


# ==============================================================================
# Helper & Notification Services
# ==============================================================================

def send_library_notification(*, user, title, message, notification_type, data=None):
    """
    Creates an in-app notification for the user. Gracefully skips if user is None.
    """
    if not user:
        return None
    return LibraryNotification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type,
        data=data or {},
    )


# ==============================================================================
# Concurrency-Safe Sequence & Barcode Generators
# ==============================================================================

@transaction.atomic
def generate_next_accession_number(prefix="LIB-") -> str:
    """
    Generate sequential accession number (e.g. LIB-0001, LIB-0002).
    """
    copies = BookCopy.objects.filter(accession_number__startswith=prefix).select_for_update(of=('self',))
    max_num = 0
    for copy in copies:
        suffix = copy.accession_number[len(prefix):]
        if suffix.isdigit():
            max_num = max(max_num, int(suffix))

    candidate_num = max_num + 1
    while True:
        candidate = f"{prefix}{str(candidate_num).zfill(4)}"
        if not BookCopy.objects.filter(accession_number__iexact=candidate).exists():
            return candidate
        candidate_num += 1


@transaction.atomic
def generate_unique_barcode(prefix="BC") -> str:
    """
    Generate unique alphanumeric barcode for physical book copy.
    """
    year = timezone.now().year
    full_prefix = f"{prefix}{year}"
    copies = BookCopy.objects.filter(barcode__startswith=full_prefix).select_for_update(of=('self',))
    max_num = 0
    for copy in copies:
        suffix = copy.barcode[len(full_prefix):]
        if suffix.isdigit():
            max_num = max(max_num, int(suffix))

    candidate_num = max_num + 1
    while True:
        candidate = f"{full_prefix}{str(candidate_num).zfill(5)}"
        if not BookCopy.objects.filter(barcode__iexact=candidate).exists():
            return candidate
        candidate_num += 1


# ==============================================================================
# Master Records Management (Author, Publisher, Category)
# ==============================================================================

def create_author(*, name, biography="", request=None) -> Author:
    author = Author.objects.create(name=name.strip(), biography=biography)
    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='Author',
        entity_id=str(author.id),
        entity_display=author.name,
        description=f"Created author '{author.name}'.",
        request=request
    )
    return author


def update_author(*, author: Author, name=None, biography=None, request=None) -> Author:
    old_data = {'name': author.name, 'biography': author.biography}
    if name is not None:
        author.name = name.strip()
    if biography is not None:
        author.biography = biography
    author.save()

    changes = compute_field_changes(old_data, {'name': author.name, 'biography': author.biography}, ['name', 'biography'])
    if changes:
        log_activity(
            actor=request.user if request else None,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.LIBRARY,
            entity_type='Author',
            entity_id=str(author.id),
            entity_display=author.name,
            description=f"Updated author '{author.name}'.",
            changes=changes,
            request=request
        )
    return author


def create_publisher(*, name, contact_email="", address="", request=None) -> Publisher:
    publisher = Publisher.objects.create(
        name=name.strip(),
        contact_email=contact_email.strip(),
        address=address.strip()
    )
    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='Publisher',
        entity_id=str(publisher.id),
        entity_display=publisher.name,
        description=f"Created publisher '{publisher.name}'.",
        request=request
    )
    return publisher


def update_publisher(*, publisher: Publisher, name=None, contact_email=None, address=None, request=None) -> Publisher:
    old_data = {'name': publisher.name, 'contact_email': publisher.contact_email, 'address': publisher.address}
    if name is not None:
        publisher.name = name.strip()
    if contact_email is not None:
        publisher.contact_email = contact_email.strip()
    if address is not None:
        publisher.address = address.strip()
    publisher.save()

    changes = compute_field_changes(old_data, {
        'name': publisher.name,
        'contact_email': publisher.contact_email,
        'address': publisher.address
    }, ['name', 'contact_email', 'address'])
    if changes:
        log_activity(
            actor=request.user if request else None,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.LIBRARY,
            entity_type='Publisher',
            entity_id=str(publisher.id),
            entity_display=publisher.name,
            description=f"Updated publisher '{publisher.name}'.",
            changes=changes,
            request=request
        )
    return publisher


def create_book_category(*, name, code, description="", request=None) -> BookCategory:
    category = BookCategory.objects.create(
        name=name.strip(),
        code=code.strip().upper(),
        description=description.strip()
    )
    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookCategory',
        entity_id=str(category.id),
        entity_display=category.name,
        description=f"Created book category '{category.name}' ({category.code}).",
        request=request
    )
    return category


def update_book_category(*, category: BookCategory, name=None, code=None, description=None, request=None) -> BookCategory:
    old_data = {'name': category.name, 'code': category.code, 'description': category.description}
    if name is not None:
        category.name = name.strip()
    if code is not None:
        category.code = code.strip().upper()
    if description is not None:
        category.description = description.strip()
    category.save()

    changes = compute_field_changes(old_data, {
        'name': category.name,
        'code': category.code,
        'description': category.description
    }, ['name', 'code', 'description'])
    if changes:
        log_activity(
            actor=request.user if request else None,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.LIBRARY,
            entity_type='BookCategory',
            entity_id=str(category.id),
            entity_display=category.name,
            description=f"Updated book category '{category.name}'.",
            changes=changes,
            request=request
        )
    return category


# ==============================================================================
# Catalogue & Physical Copies
# ==============================================================================

@transaction.atomic
def create_book(
    *,
    title,
    subtitle="",
    isbn="",
    edition="",
    publication_year=None,
    language="English",
    description="",
    cover_image=None,
    author_ids=None,
    publisher_id=None,
    category_id=None,
    subject="",
    request=None
) -> Book:
    book = Book(
        title=title.strip(),
        subtitle=subtitle.strip(),
        isbn=isbn.strip(),
        edition=edition.strip(),
        publication_year=publication_year,
        language=language.strip(),
        description=description.strip(),
        publisher_id=publisher_id,
        category_id=category_id,
        subject=subject.strip(),
    )
    if cover_image:
        book.cover_image = cover_image
    book.save()

    if author_ids:
        book.authors.set(author_ids)

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='Book',
        entity_id=str(book.id),
        entity_display=book.title,
        description=f"Added book '{book.title}' to the library catalogue.",
        request=request
    )
    return book


@transaction.atomic
def update_book(
    *,
    book: Book,
    title=None,
    subtitle=None,
    isbn=None,
    edition=None,
    publication_year=None,
    language=None,
    description=None,
    cover_image=None,
    author_ids=None,
    publisher_id=None,
    category_id=None,
    subject=None,
    request=None
) -> Book:
    old_data = {
        'title': book.title,
        'subtitle': book.subtitle,
        'isbn': book.isbn,
        'edition': book.edition,
        'publication_year': book.publication_year,
        'language': book.language,
        'publisher': str(book.publisher) if book.publisher else "",
        'category': str(book.category) if book.category else "",
        'subject': book.subject,
    }

    if title is not None:
        book.title = title.strip()
    if subtitle is not None:
        book.subtitle = subtitle.strip()
    if isbn is not None:
        book.isbn = isbn.strip()
    if edition is not None:
        book.edition = edition.strip()
    if publication_year is not None:
        book.publication_year = publication_year
    if language is not None:
        book.language = language.strip()
    if description is not None:
        book.description = description.strip()
    if cover_image is not None:
        book.cover_image = cover_image
    if publisher_id is not None:
        book.publisher_id = publisher_id
    if category_id is not None:
        book.category_id = category_id
    if subject is not None:
        book.subject = subject.strip()

    book.save()

    if author_ids is not None:
        book.authors.set(author_ids)

    new_data = {
        'title': book.title,
        'subtitle': book.subtitle,
        'isbn': book.isbn,
        'edition': book.edition,
        'publication_year': book.publication_year,
        'language': book.language,
        'publisher': str(book.publisher) if book.publisher else "",
        'category': str(book.category) if book.category else "",
        'subject': book.subject,
    }

    changes = compute_field_changes(old_data, new_data, list(old_data.keys()))
    if changes:
        log_activity(
            actor=request.user if request else None,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.LIBRARY,
            entity_type='Book',
            entity_id=str(book.id),
            entity_display=book.title,
            description=f"Updated catalogue details for book '{book.title}'.",
            changes=changes,
            request=request
        )
    return book


@transaction.atomic
def archive_book(*, book: Book, request=None) -> Book:
    """
    Soft-archive a book. Prevents archiving if active loans or pending reservations exist.
    """
    active_loans = BookLoan.objects.filter(book_copy__book=book, status=LoanStatus.ACTIVE).exists()
    if active_loans:
        raise ValidationError("Cannot archive book while physical copies have active borrowing loans.")

    active_reservations = BookReservation.objects.filter(
        book=book,
        status__in=[ReservationStatus.PENDING, ReservationStatus.AVAILABLE_FOR_COLLECTION]
    ).exists()
    if active_reservations:
        raise ValidationError("Cannot archive book while active reservations exist in the queue.")

    book.is_archived = True
    book.save(update_fields=['is_archived', 'updated_at'])

    # Also archive associated copies
    book.copies.update(is_archived=True)

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.LIBRARY,
        entity_type='Book',
        entity_id=str(book.id),
        entity_display=book.title,
        description=f"Archived book '{book.title}' and its physical copies.",
        request=request
    )
    return book


@transaction.atomic
def create_book_copy(
    *,
    book_id,
    accession_number=None,
    barcode=None,
    acquisition_id=None,
    purchase_price=None,
    shelf_location="",
    condition=CopyCondition.GOOD,
    acquisition_date=None,
    notes="",
    request=None
) -> BookCopy:
    if not accession_number:
        accession_number = generate_next_accession_number()
    if not barcode:
        barcode = generate_unique_barcode()

    copy = BookCopy.objects.create(
        book_id=book_id,
        accession_number=accession_number.strip().upper(),
        barcode=barcode.strip().upper(),
        acquisition_id=acquisition_id,
        purchase_price=purchase_price,
        shelf_location=shelf_location.strip(),
        condition=condition,
        acquisition_date=acquisition_date or timezone.now().date(),
        notes=notes.strip(),
        status=CopyStatus.AVAILABLE
    )

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookCopy',
        entity_id=str(copy.id),
        entity_display=f"{copy.book.title} ({copy.accession_number})",
        description=f"Created physical book copy '{copy.accession_number}' with barcode '{copy.barcode}'.",
        request=request
    )
    return copy


@transaction.atomic
def update_book_copy(
    *,
    copy: BookCopy,
    shelf_location=None,
    condition=None,
    purchase_price=None,
    notes=None,
    request=None
) -> BookCopy:
    old_data = {
        'shelf_location': copy.shelf_location,
        'condition': copy.condition,
        'purchase_price': str(copy.purchase_price) if copy.purchase_price else "",
        'notes': copy.notes
    }

    if shelf_location is not None:
        copy.shelf_location = shelf_location.strip()
    if condition is not None:
        copy.condition = condition
    if purchase_price is not None:
        copy.purchase_price = purchase_price
    if notes is not None:
        copy.notes = notes.strip()

    copy.save()

    changes = compute_field_changes(old_data, {
        'shelf_location': copy.shelf_location,
        'condition': copy.condition,
        'purchase_price': str(copy.purchase_price) if copy.purchase_price else "",
        'notes': copy.notes
    }, ['shelf_location', 'condition', 'purchase_price', 'notes'])

    if changes:
        log_activity(
            actor=request.user if request else None,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.LIBRARY,
            entity_type='BookCopy',
            entity_id=str(copy.id),
            entity_display=f"{copy.book.title} ({copy.accession_number})",
            description=f"Updated physical copy '{copy.accession_number}'.",
            changes=changes,
            request=request
        )
    return copy


@transaction.atomic
def archive_book_copy(*, copy: BookCopy, request=None) -> BookCopy:
    copy.refresh_from_db()
    if copy.status == CopyStatus.ISSUED:
        raise ValidationError("Cannot archive physical copy while it is actively issued on loan.")
    if copy.status == CopyStatus.RESERVED:
        raise ValidationError("Cannot archive physical copy while held for a reservation.")

    copy.is_archived = True
    copy.save(update_fields=['is_archived', 'updated_at'])

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookCopy',
        entity_id=str(copy.id),
        entity_display=f"{copy.book.title} ({copy.accession_number})",
        description=f"Archived physical copy '{copy.accession_number}'.",
        request=request
    )
    return copy


@transaction.atomic
def create_book_acquisition(
    *,
    book_id,
    quantity,
    supplier_vendor,
    acquisition_date=None,
    invoice_number="",
    total_amount=None,
    shelf_location="",
    notes="",
    request=None
) -> BookAcquisition:
    """
    Creates acquisition record and automatically provisions `quantity` physical copies
    with sequential accession numbers and unique barcodes.
    """
    if quantity < 1:
        raise ValidationError("Acquisition quantity must be at least 1.")

    acquisition = BookAcquisition.objects.create(
        book_id=book_id,
        quantity=quantity,
        supplier_vendor=supplier_vendor.strip(),
        acquisition_date=acquisition_date or timezone.now().date(),
        invoice_number=invoice_number.strip(),
        total_amount=total_amount,
        notes=notes.strip()
    )

    per_copy_price = None
    if total_amount and quantity > 0:
        per_copy_price = round(total_amount / Decimal(quantity), 2)

    created_copies = []
    for _ in range(quantity):
        copy = create_book_copy(
            book_id=book_id,
            acquisition_id=acquisition.id,
            purchase_price=per_copy_price,
            shelf_location=shelf_location,
            acquisition_date=acquisition.acquisition_date,
            request=request
        )
        created_copies.append(copy)

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookAcquisition',
        entity_id=str(acquisition.id),
        entity_display=f"Acquisition #{acquisition.id} ({acquisition.book.title})",
        description=f"Recorded acquisition of {quantity} copies of '{acquisition.book.title}' from '{supplier_vendor}'.",
        metadata={'copies_created': [c.accession_number for c in created_copies]},
        request=request
    )
    return acquisition


# ==============================================================================
# Configuration & Librarian RBAC
# ==============================================================================

@transaction.atomic
def update_borrowing_rule(
    *,
    borrower_type,
    borrowing_period_days,
    max_active_books,
    max_renewals,
    renewal_duration_days,
    reservation_eligibility,
    fine_enabled,
    fine_rate_per_day,
    grace_period_days,
    max_fine_amount,
    request=None
) -> BorrowingRule:
    rule, _ = BorrowingRule.objects.get_or_create(borrower_type=borrower_type)
    old_data = {
        'borrowing_period_days': rule.borrowing_period_days,
        'max_active_books': rule.max_active_books,
        'max_renewals': rule.max_renewals,
        'renewal_duration_days': rule.renewal_duration_days,
        'reservation_eligibility': rule.reservation_eligibility,
        'fine_enabled': rule.fine_enabled,
        'fine_rate_per_day': str(rule.fine_rate_per_day),
        'grace_period_days': rule.grace_period_days,
        'max_fine_amount': str(rule.max_fine_amount),
    }

    rule.borrowing_period_days = borrowing_period_days
    rule.max_active_books = max_active_books
    rule.max_renewals = max_renewals
    rule.renewal_duration_days = renewal_duration_days
    rule.reservation_eligibility = reservation_eligibility
    rule.fine_enabled = fine_enabled
    rule.fine_rate_per_day = fine_rate_per_day
    rule.grace_period_days = grace_period_days
    rule.max_fine_amount = max_fine_amount
    rule.save()

    new_data = {
        'borrowing_period_days': rule.borrowing_period_days,
        'max_active_books': rule.max_active_books,
        'max_renewals': rule.max_renewals,
        'renewal_duration_days': rule.renewal_duration_days,
        'reservation_eligibility': rule.reservation_eligibility,
        'fine_enabled': rule.fine_enabled,
        'fine_rate_per_day': str(rule.fine_rate_per_day),
        'grace_period_days': rule.grace_period_days,
        'max_fine_amount': str(rule.max_fine_amount),
    }

    changes = compute_field_changes(old_data, new_data, list(old_data.keys()))
    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BorrowingRule',
        entity_id=str(rule.id),
        entity_display=f"Borrowing Rule for {rule.get_borrower_type_display()}",
        description=f"Updated borrowing rules for {rule.get_borrower_type_display()}.",
        changes=changes,
        request=request
    )
    return rule


@transaction.atomic
def update_library_settings(
    *,
    default_collection_period_days=None,
    overdue_calculation_enabled=None,
    allow_borrower_self_renew=None,
    allow_borrower_reservation=None,
    request=None
) -> LibrarySettings:
    settings = get_library_settings()
    if default_collection_period_days is not None:
        settings.default_collection_period_days = default_collection_period_days
    if overdue_calculation_enabled is not None:
        settings.overdue_calculation_enabled = overdue_calculation_enabled
    if allow_borrower_self_renew is not None:
        settings.allow_borrower_self_renew = allow_borrower_self_renew
    if allow_borrower_reservation is not None:
        settings.allow_borrower_reservation = allow_borrower_reservation
    settings.save()

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='LibrarySettings',
        entity_id=str(settings.id),
        entity_display="Library Settings",
        description="Updated global library settings.",
        request=request
    )
    return settings


@transaction.atomic
def designate_librarian(*, user_id, request=None) -> User:
    """
    Assign user to 'Librarian' Django Group.
    """
    user = User.objects.get(id=user_id)
    librarian_group, _ = Group.objects.get_or_create(name='Librarian')
    user.groups.add(librarian_group)

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.ASSIGN,
        module=ModuleChoices.LIBRARY,
        entity_type='User',
        entity_id=str(user.id),
        entity_display=user.get_full_name() or user.username,
        description=f"Designated user '{user.username}' as Librarian.",
        request=request
    )
    return user


@transaction.atomic
def remove_librarian(*, user_id, request=None) -> User:
    """
    Remove user from 'Librarian' Django Group.
    """
    user = User.objects.get(id=user_id)
    librarian_group, _ = Group.objects.get_or_create(name='Librarian')
    user.groups.remove(librarian_group)

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.UNASSIGN,
        module=ModuleChoices.LIBRARY,
        entity_type='User',
        entity_id=str(user.id),
        entity_display=user.get_full_name() or user.username,
        description=f"Revoked Librarian designation from user '{user.username}'.",
        request=request
    )
    return user


# ==============================================================================
# Borrower Verification & Eligibility Check
# ==============================================================================

def check_borrower_eligibility(*, borrower_type, student_id=None, staff_id=None):
    """
    Validates existence, active status, loan counts, and existing overdue loans.
    """
    rule = get_borrowing_rule_for_type(borrower_type)
    if not rule:
        return {'is_eligible': False, 'reasons': ["No borrowing rule configured for this borrower type."]}

    reasons = []
    student = None
    staff = None

    if borrower_type == BorrowerType.STUDENT:
        if not student_id:
            return {'is_eligible': False, 'reasons': ["Student ID is required."]}
        try:
            student = Student.objects.get(id=student_id)
            if student.status != Student.StatusChoices.ACTIVE:
                reasons.append(f"Student is currently marked as {student.status}.")
        except Student.DoesNotExist:
            return {'is_eligible': False, 'reasons': ["Student profile does not exist."]}

        active_loans_count = BookLoan.objects.filter(student=student, status=LoanStatus.ACTIVE).count()
        overdue_loans = BookLoan.objects.filter(
            student=student, status=LoanStatus.ACTIVE, due_date__lt=timezone.now()
        ).count()
        if overdue_loans > 0:
            reasons.append(f"Borrower has {overdue_loans} overdue book(s) requiring immediate return.")

    elif borrower_type in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF]:
        if not staff_id:
            return {'is_eligible': False, 'reasons': ["Staff ID is required."]}
        try:
            staff = Staff.objects.select_related('category').get(id=staff_id)
            if not staff.is_active or staff.employment_status != Staff.EmploymentStatus.ACTIVE:
                reasons.append(f"Staff member is currently {staff.employment_status}.")

            # Validate teacher vs other staff category
            if borrower_type == BorrowerType.TEACHER and not staff.category.is_teaching:
                reasons.append("Staff member is not classified as teaching staff.")
            elif borrower_type == BorrowerType.OTHER_STAFF and staff.category.is_teaching:
                reasons.append("Staff member is teaching staff; select Teacher borrower type.")
        except Staff.DoesNotExist:
            return {'is_eligible': False, 'reasons': ["Staff profile does not exist."]}

        active_loans_count = BookLoan.objects.filter(staff=staff, status=LoanStatus.ACTIVE).count()
        overdue_loans = BookLoan.objects.filter(
            staff=staff, status=LoanStatus.ACTIVE, due_date__lt=timezone.now()
        ).count()
        if overdue_loans > 0:
            reasons.append(f"Borrower has {overdue_loans} overdue book(s) requiring immediate return.")
    else:
        return {'is_eligible': False, 'reasons': ["Invalid borrower type."]}

    if active_loans_count >= rule.max_active_books:
        reasons.append(f"Borrower has reached the maximum borrowing limit ({rule.max_active_books} active books).")

    is_eligible = len(reasons) == 0
    return {
        'is_eligible': is_eligible,
        'reasons': reasons,
        'active_loans_count': active_loans_count,
        'max_active_books': rule.max_active_books,
        'borrowing_period_days': rule.borrowing_period_days,
        'student': student,
        'staff': staff,
    }


# ==============================================================================
# Circulation: Book Issue Workflow
# ==============================================================================

@transaction.atomic
def issue_book(
    *,
    borrower_type,
    student_id=None,
    staff_id=None,
    copy_id=None,
    barcode=None,
    accession_number=None,
    issued_by_user=None,
    custom_due_date=None,
    request=None
) -> BookLoan:
    """
    Atomically issues a physical book copy to an eligible borrower.
    Uses select_for_update() row locking to prevent race conditions.
    """
    # 1. Resolve and lock physical copy
    copy_qs = BookCopy.objects.select_for_update()
    if copy_id:
        copy_qs = copy_qs.filter(id=copy_id)
    elif barcode:
        copy_qs = copy_qs.filter(barcode__iexact=barcode.strip().upper())
    elif accession_number:
        copy_qs = copy_qs.filter(accession_number__iexact=accession_number.strip().upper())
    else:
        raise ValidationError("Physical copy identifier (copy_id, barcode, or accession_number) is required.")

    copy = copy_qs.first()
    if not copy:
        raise ValidationError("Physical book copy could not be found.")

    if copy.is_archived:
        raise ValidationError("Cannot issue an archived physical copy.")

    # 2. Check copy availability & reservation hold
    if copy.status == CopyStatus.ISSUED:
        raise ValidationError(f"Copy '{copy.accession_number}' is already issued on an active loan.")
    if copy.status in [CopyStatus.LOST, CopyStatus.DAMAGED]:
        raise ValidationError(f"Copy '{copy.accession_number}' is marked as {copy.status} and cannot be issued.")
    if copy.status == CopyStatus.MAINTENANCE:
        raise ValidationError(f"Copy '{copy.accession_number}' is under maintenance.")

    # If held for reservation, ensure the borrower issuing it is the reservation holder!
    if copy.status == CopyStatus.RESERVED:
        res_qs = BookReservation.objects.filter(
            held_copy=copy,
            status=ReservationStatus.AVAILABLE_FOR_COLLECTION
        )
        if borrower_type == BorrowerType.STUDENT:
            res_qs = res_qs.filter(student_id=student_id)
        else:
            res_qs = res_qs.filter(staff_id=staff_id)

        matching_res = res_qs.first()
        if not matching_res:
            raise ValidationError(f"Copy '{copy.accession_number}' is currently held for another borrower's reservation.")

    # 3. Check borrower eligibility
    eligibility = check_borrower_eligibility(
        borrower_type=borrower_type,
        student_id=student_id,
        staff_id=staff_id
    )
    if not eligibility['is_eligible']:
        raise ValidationError("; ".join(eligibility['reasons']))

    rule = get_borrowing_rule_for_type(borrower_type)

    # 4. Calculate due date
    now = timezone.now()
    if custom_due_date:
        due_date = custom_due_date
    else:
        due_date = now + datetime.timedelta(days=rule.borrowing_period_days)

    # Rule snapshot
    rule_snapshot = {
        'borrower_type': rule.borrower_type,
        'borrowing_period_days': rule.borrowing_period_days,
        'max_active_books': rule.max_active_books,
        'max_renewals': rule.max_renewals,
        'renewal_duration_days': rule.renewal_duration_days,
        'fine_enabled': rule.fine_enabled,
        'fine_rate_per_day': str(rule.fine_rate_per_day),
        'grace_period_days': rule.grace_period_days,
        'max_fine_amount': str(rule.max_fine_amount),
    }

    # 5. Create loan atomically
    loan = BookLoan.objects.create(
        borrower_type=borrower_type,
        student_id=student_id if borrower_type == BorrowerType.STUDENT else None,
        staff_id=staff_id if borrower_type in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF] else None,
        book_copy=copy,
        issue_date=now,
        due_date=due_date,
        status=LoanStatus.ACTIVE,
        issued_by=issued_by_user or (request.user if request else None),
        initial_borrowing_rule=rule_snapshot,
    )

    # 6. Update copy status
    copy.status = CopyStatus.ISSUED
    copy.save(update_fields=['status', 'updated_at'])

    # 7. Fulfill reservation if copy was held for this borrower
    BookReservation.objects.filter(
        held_copy=copy,
        status=ReservationStatus.AVAILABLE_FOR_COLLECTION
    ).update(
        status=ReservationStatus.FULFILLED,
        fulfilled_at=now,
        updated_at=now
    )

    # 8. Activity Log
    borrower_display = (
        f"{eligibility['student'].first_name} {eligibility['student'].last_name}"
        if eligibility['student'] else eligibility['staff'].full_name
    )
    log_activity(
        actor=issued_by_user or (request.user if request else None),
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookLoan',
        entity_id=str(loan.id),
        entity_display=f"Loan #{loan.id} ({copy.accession_number})",
        description=f"Issued book '{copy.book.title}' (Copy: {copy.accession_number}) to {borrower_display}. Due date: {due_date.strftime('%Y-%m-%d')}.",
        metadata={'due_date': str(due_date), 'copy_accession': copy.accession_number},
        request=request
    )

    # 9. Send Notification to borrower if account exists
    borrower_user = None
    if eligibility['student'] and eligibility['student'].user:
        borrower_user = eligibility['student'].user
    elif eligibility['staff'] and eligibility['staff'].user:
        borrower_user = eligibility['staff'].user

    send_library_notification(
        user=borrower_user,
        title="Book Issued",
        message=f"You have borrowed '{copy.book.title}' (Accession: {copy.accession_number}). Please return it by {due_date.strftime('%d %b %Y')}.",
        notification_type="ISSUE",
        data={'loan_id': str(loan.id), 'due_date': str(due_date)}
    )

    return loan


# ==============================================================================
# Circulation: Book Return Workflow
# ==============================================================================

@transaction.atomic
def return_book(
    *,
    copy_id=None,
    barcode=None,
    accession_number=None,
    loan_id=None,
    returned_by_user=None,
    return_condition="",
    return_notes="",
    request=None
) -> BookLoan:
    """
    Atomically processes book return:
    1. Updates loan state to RETURNED with timestamp and returned_by user.
    2. Calculates applicable overdue fines and persists in LibraryFine ledger.
    3. Checks reservation queue: holds copy for next pending reservation if present;
       otherwise sets copy to AVAILABLE.
    """
    now = timezone.now()

    # 1. Resolve loan and lock copy
    if loan_id:
        loan = BookLoan.objects.select_for_update().get(id=loan_id)
        copy = BookCopy.objects.select_for_update().get(id=loan.book_copy_id)
    else:
        copy_qs = BookCopy.objects.select_for_update()
        if copy_id:
            copy = copy_qs.get(id=copy_id)
        elif barcode:
            copy = copy_qs.get(barcode__iexact=barcode.strip().upper())
        elif accession_number:
            copy = copy_qs.get(accession_number__iexact=accession_number.strip().upper())
        else:
            raise ValidationError("Copy identifier or loan_id is required for return.")

        loan = BookLoan.objects.select_for_update().filter(
            book_copy=copy, status=LoanStatus.ACTIVE
        ).order_by('-issue_date').first()

    if not loan or loan.status == LoanStatus.RETURNED:
        raise ValidationError(f"No active loan found for physical copy '{copy.accession_number}'.")

    # 2. Update loan record
    loan.status = LoanStatus.RETURNED
    loan.return_date = now
    loan.returned_by = returned_by_user or (request.user if request else None)
    if return_condition:
        loan.return_condition = return_condition
        copy.condition = return_condition
    if return_notes:
        loan.return_notes = return_notes
    loan.save()

    # 3. Assess overdue fine if return is past due
    rule = get_borrowing_rule_for_type(loan.borrower_type)
    fine = None
    if rule and rule.fine_enabled and loan.return_date > loan.due_date:
        delta = loan.return_date.date() - loan.due_date.date()
        overdue_days = delta.days
        billable_days = max(0, overdue_days - rule.grace_period_days)
        if billable_days > 0:
            assessed_amount = min(rule.max_fine_amount, Decimal(billable_days) * rule.fine_rate_per_day)
            fine, created = LibraryFine.objects.get_or_create(
                loan=loan,
                defaults={
                    'borrower_type': loan.borrower_type,
                    'student': loan.student,
                    'staff': loan.staff,
                    'overdue_days': overdue_days,
                    'assessed_amount': assessed_amount,
                    'balance_amount': assessed_amount,
                    'status': FineStatus.PENDING,
                    'notes': f"Overdue return: {overdue_days} calendar days overdue ({billable_days} billable days after grace period).",
                }
            )
            if not created:
                fine.overdue_days = overdue_days
                fine.assessed_amount = assessed_amount
                fine.update_balance()
                fine.save()

            # Notify borrower of overdue fine
            borrower_user = loan.student.user if loan.student else (loan.staff.user if loan.staff else None)
            send_library_notification(
                user=borrower_user,
                title="Library Overdue Fine Assessed",
                message=f"A fine of ₹{fine.assessed_amount} was assessed for overdue return of '{copy.book.title}'.",
                notification_type="FINE_ASSESSED",
                data={'fine_id': str(fine.id), 'amount': str(fine.assessed_amount)}
            )

    # 4. Check Reservation Queue for Title
    settings = get_library_settings()
    next_reservation = BookReservation.objects.select_for_update().filter(
        book=copy.book,
        status=ReservationStatus.PENDING
    ).order_by('queue_position', 'reserved_at').first()

    if next_reservation:
        # Move copy into hold workflow
        copy.status = CopyStatus.RESERVED
        copy.save(update_fields=['status', 'condition', 'updated_at'])

        collection_deadline = now + datetime.timedelta(days=settings.default_collection_period_days)
        next_reservation.held_copy = copy
        next_reservation.status = ReservationStatus.AVAILABLE_FOR_COLLECTION
        next_reservation.available_from = now
        next_reservation.collection_deadline = collection_deadline
        next_reservation.save()

        # Notify reservation recipient
        res_user = next_reservation.student.user if next_reservation.student else (
            next_reservation.staff.user if next_reservation.staff else None
        )
        send_library_notification(
            user=res_user,
            title="Reserved Book Ready for Collection",
            message=f"Your reserved book '{copy.book.title}' is now ready for collection! Please collect it by {collection_deadline.strftime('%d %b %Y, %I:%M %p')}.",
            notification_type="RESERVATION_READY",
            data={'reservation_id': str(next_reservation.id), 'deadline': str(collection_deadline)}
        )
    else:
        copy.status = CopyStatus.AVAILABLE
        copy.save(update_fields=['status', 'condition', 'updated_at'])

    # 5. Activity Log
    borrower_display = (
        f"{loan.student.first_name} {loan.student.last_name}"
        if loan.student else loan.staff.full_name
    )
    log_activity(
        actor=returned_by_user or (request.user if request else None),
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookLoan',
        entity_id=str(loan.id),
        entity_display=f"Return #{loan.id} ({copy.accession_number})",
        description=f"Processed return of '{copy.book.title}' (Copy: {copy.accession_number}) from {borrower_display}." + (f" Overdue fine assessed: ₹{fine.assessed_amount}." if fine else ""),
        request=request
    )

    # 6. Notify borrower of return
    borrower_user = loan.student.user if loan.student else (loan.staff.user if loan.staff else None)
    send_library_notification(
        user=borrower_user,
        title="Book Returned Successfully",
        message=f"'{copy.book.title}' (Accession: {copy.accession_number}) has been returned successfully.",
        notification_type="RETURN",
        data={'loan_id': str(loan.id)}
    )

    return loan


# ==============================================================================
# Circulation: Book Renewal Workflow
# ==============================================================================

@transaction.atomic
def renew_book(
    *,
    loan_id,
    renewed_by_user=None,
    request=None
) -> BookLoan:
    """
    Renews an active loan:
    - Validates renewal limits under applicable rule.
    - Validates that no pending reservations conflict with the renewal.
    - Extends due date and preserves renewal history record.
    """
    loan = BookLoan.objects.select_for_update().get(id=loan_id)

    if loan.status != LoanStatus.ACTIVE:
        raise ValidationError("Only active loans can be renewed.")

    rule = get_borrowing_rule_for_type(loan.borrower_type)
    if not rule:
        raise ValidationError("No borrowing policy rule configured for this borrower type.")

    if loan.renewal_count >= rule.max_renewals:
        raise ValidationError(f"Maximum renewal limit of {rule.max_renewals} has already been reached for this loan.")

    # Check if a pending reservation queue exists for this book
    conflicting_reservations = BookReservation.objects.filter(
        book=loan.book_copy.book,
        status__in=[ReservationStatus.PENDING, ReservationStatus.AVAILABLE_FOR_COLLECTION]
    ).exists()
    if conflicting_reservations:
        raise ValidationError("Cannot renew book because other borrowers are waiting in the reservation queue.")

    previous_due_date = loan.due_date
    now = timezone.now()
    new_due_date = loan.due_date + datetime.timedelta(days=rule.renewal_duration_days)

    loan.renewal_count += 1
    loan.due_date = new_due_date
    loan.save(update_fields=['renewal_count', 'due_date', 'updated_at'])

    # Record renewal history
    BookRenewalHistory.objects.create(
        loan=loan,
        renewal_number=loan.renewal_count,
        previous_due_date=previous_due_date,
        new_due_date=new_due_date,
        renewed_at=now,
        renewed_by=renewed_by_user or (request.user if request else None)
    )

    # Activity Log
    borrower_display = (
        f"{loan.student.first_name} {loan.student.last_name}"
        if loan.student else loan.staff.full_name
    )
    log_activity(
        actor=renewed_by_user or (request.user if request else None),
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookLoan',
        entity_id=str(loan.id),
        entity_display=f"Renewal #{loan.renewal_count} ({loan.book_copy.accession_number})",
        description=f"Renewed book '{loan.book_copy.book.title}' for {borrower_display}. New due date: {new_due_date.strftime('%Y-%m-%d')}.",
        metadata={'new_due_date': str(new_due_date), 'renewal_count': loan.renewal_count},
        request=request
    )

    # Notify borrower
    borrower_user = loan.student.user if loan.student else (loan.staff.user if loan.staff else None)
    send_library_notification(
        user=borrower_user,
        title="Book Renewed",
        message=f"Loan for '{loan.book_copy.book.title}' renewed (Renewal #{loan.renewal_count}). New due date: {new_due_date.strftime('%d %b %Y')}.",
        notification_type="RENEWAL",
        data={'loan_id': str(loan.id), 'due_date': str(new_due_date)}
    )

    return loan


# ==============================================================================
# Reservations Workflow
# ==============================================================================

@transaction.atomic
def create_book_reservation(
    *,
    book_id,
    borrower_type,
    student_id=None,
    staff_id=None,
    notes="",
    request=None
) -> BookReservation:
    """
    Creates a queue-based reservation for a book title.
    Enforces that borrowers can only reserve when no physical copy is available,
    and prevents duplicate active reservations.
    """
    book = Book.objects.get(id=book_id)
    if book.is_archived:
        raise ValidationError("Cannot reserve an archived book.")

    rule = get_borrowing_rule_for_type(borrower_type)
    if not rule or not rule.reservation_eligibility:
        raise ValidationError(f"Reservation is not enabled for {borrower_type}.")

    # Prevent duplicate active reservations for the same borrower and book
    existing_reservation = BookReservation.objects.filter(
        book=book,
        borrower_type=borrower_type,
        student_id=student_id if borrower_type == BorrowerType.STUDENT else None,
        staff_id=staff_id if borrower_type in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF] else None,
        status__in=[ReservationStatus.PENDING, ReservationStatus.AVAILABLE_FOR_COLLECTION]
    ).exists()
    if existing_reservation:
        raise ValidationError("You already have an active reservation for this book.")

    # Check if borrower already has an active loan for this book
    already_borrowed = BookLoan.objects.filter(
        book_copy__book=book,
        borrower_type=borrower_type,
        student_id=student_id if borrower_type == BorrowerType.STUDENT else None,
        staff_id=staff_id if borrower_type in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF] else None,
        status=LoanStatus.ACTIVE
    ).exists()
    if already_borrowed:
        raise ValidationError("You currently have an active borrowed copy of this book.")

    # Calculate fair queue position
    max_pos = BookReservation.objects.filter(
        book=book,
        status=ReservationStatus.PENDING
    ).aggregate(max_pos=Max('queue_position'))['max_pos'] or 0

    reservation = BookReservation.objects.create(
        book=book,
        borrower_type=borrower_type,
        student_id=student_id if borrower_type == BorrowerType.STUDENT else None,
        staff_id=staff_id if borrower_type in [BorrowerType.TEACHER, BorrowerType.OTHER_STAFF] else None,
        queue_position=max_pos + 1,
        status=ReservationStatus.PENDING,
        notes=notes.strip()
    )

    borrower_display = (
        f"{reservation.student.first_name} {reservation.student.last_name}"
        if reservation.student else reservation.staff.full_name
    )
    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookReservation',
        entity_id=str(reservation.id),
        entity_display=f"Reservation #{reservation.id} ({book.title})",
        description=f"Reserved '{book.title}' for {borrower_display} (Queue position #{reservation.queue_position}).",
        request=request
    )

    return reservation


@transaction.atomic
def cancel_book_reservation(*, reservation_id, request=None) -> BookReservation:
    """
    Cancels reservation and advances queue or releases held copy.
    """
    now = timezone.now()
    reservation = BookReservation.objects.select_for_update().get(id=reservation_id)

    if reservation.status not in [ReservationStatus.PENDING, ReservationStatus.AVAILABLE_FOR_COLLECTION]:
        raise ValidationError("Only pending or ready-for-collection reservations can be cancelled.")

    held_copy = reservation.held_copy

    reservation.status = ReservationStatus.CANCELLED
    reservation.cancelled_at = now
    reservation.held_copy = None
    reservation.save(update_fields=['status', 'cancelled_at', 'held_copy', 'updated_at'])

    # Re-order queue positions for remaining pending reservations for this book
    pending_res = BookReservation.objects.filter(
        book=reservation.book,
        status=ReservationStatus.PENDING
    ).order_by('reserved_at')
    for idx, res in enumerate(pending_res, start=1):
        if res.queue_position != idx:
            res.queue_position = idx
            res.save(update_fields=['queue_position', 'updated_at'])

    # If this reservation had a copy held, offer to next pending reservation or make copy AVAILABLE
    if held_copy:
        settings = get_library_settings()
        next_res = BookReservation.objects.select_for_update().filter(
            book=reservation.book,
            status=ReservationStatus.PENDING
        ).order_by('queue_position', 'reserved_at').first()

        if next_res:
            deadline = now + datetime.timedelta(days=settings.default_collection_period_days)
            next_res.held_copy = held_copy
            next_res.status = ReservationStatus.AVAILABLE_FOR_COLLECTION
            next_res.available_from = now
            next_res.collection_deadline = deadline
            next_res.save()

            res_user = next_res.student.user if next_res.student else (next_res.staff.user if next_res.staff else None)
            send_library_notification(
                user=res_user,
                title="Reserved Book Ready for Collection",
                message=f"'{reservation.book.title}' is now ready for collection! Please pick it up by {deadline.strftime('%d %b %Y, %I:%M %p')}.",
                notification_type="RESERVATION_READY",
                data={'reservation_id': str(next_res.id), 'deadline': str(deadline)}
            )
        else:
            held_copy.status = CopyStatus.AVAILABLE
            held_copy.save(update_fields=['status', 'updated_at'])

    log_activity(
        actor=request.user if request else None,
        action=ActionChoices.CANCEL,
        module=ModuleChoices.LIBRARY,
        entity_type='BookReservation',
        entity_id=str(reservation.id),
        entity_display=f"Reservation #{reservation.id}",
        description=f"Cancelled reservation for '{reservation.book.title}'.",
        request=request
    )
    return reservation


@transaction.atomic
def process_expired_reservations():
    """
    Idempotent background/on-demand process:
    Finds reservations in AVAILABLE_FOR_COLLECTION past collection_deadline,
    expires them, releases the held copy, and re-allocates to next queue position.
    """
    now = timezone.now()
    expired_reservations = BookReservation.objects.select_for_update().filter(
        status=ReservationStatus.AVAILABLE_FOR_COLLECTION,
        collection_deadline__lt=now
    )

    expired_count = 0
    settings = get_library_settings()

    for res in expired_reservations:
        copy = res.held_copy
        res.status = ReservationStatus.EXPIRED
        res.held_copy = None
        res.save(update_fields=['status', 'held_copy', 'updated_at'])
        expired_count += 1

        # Notify borrower of expiry
        b_user = res.student.user if res.student else (res.staff.user if res.staff else None)
        send_library_notification(
            user=b_user,
            title="Book Reservation Expired",
            message=f"Your reservation hold for '{res.book.title}' has expired because it was not collected within the designated collection window.",
            notification_type="RESERVATION_EXPIRY",
            data={'reservation_id': str(res.id)}
        )

        if copy:
            # Advance to next pending reservation for this book
            next_res = BookReservation.objects.select_for_update().filter(
                book=res.book,
                status=ReservationStatus.PENDING
            ).order_by('queue_position', 'reserved_at').first()

            if next_res:
                deadline = now + datetime.timedelta(days=settings.default_collection_period_days)
                next_res.held_copy = copy
                next_res.status = ReservationStatus.AVAILABLE_FOR_COLLECTION
                next_res.available_from = now
                next_res.collection_deadline = deadline
                next_res.save()

                next_user = next_res.student.user if next_res.student else (next_res.staff.user if next_res.staff else None)
                send_library_notification(
                    user=next_user,
                    title="Reserved Book Ready for Collection",
                    message=f"'{copy.book.title}' is now ready for collection! Please collect it by {deadline.strftime('%d %b %Y, %I:%M %p')}.",
                    notification_type="RESERVATION_READY",
                    data={'reservation_id': str(next_res.id), 'deadline': str(deadline)}
                )
            else:
                copy.status = CopyStatus.AVAILABLE
                copy.save(update_fields=['status', 'updated_at'])

    return expired_count


# ==============================================================================
# Overdue Calculation & Fines Management
# ==============================================================================

@transaction.atomic
def calculate_overdue_fines():
    """
    Idempotent process that evaluates active overdue loans and updates or creates
    fine records without duplicate financial charges.
    """
    now = timezone.now()
    active_overdue_loans = BookLoan.objects.select_for_update().filter(
        status=LoanStatus.ACTIVE,
        due_date__lt=now
    )

    processed = 0
    for loan in active_overdue_loans:
        rule = get_borrowing_rule_for_type(loan.borrower_type)
        if not rule or not rule.fine_enabled:
            continue

        delta = now.date() - loan.due_date.date()
        overdue_days = delta.days
        billable_days = max(0, overdue_days - rule.grace_period_days)
        if billable_days <= 0:
            continue

        assessed_amount = min(rule.max_fine_amount, Decimal(billable_days) * rule.fine_rate_per_day)

        fine, created = LibraryFine.objects.get_or_create(
            loan=loan,
            defaults={
                'borrower_type': loan.borrower_type,
                'student': loan.student,
                'staff': loan.staff,
                'overdue_days': overdue_days,
                'assessed_amount': assessed_amount,
                'balance_amount': assessed_amount,
                'status': FineStatus.PENDING,
                'notes': f"Unreturned overdue book ({overdue_days} calendar days overdue).",
            }
        )
        if not created and fine.assessed_amount != assessed_amount:
            fine.overdue_days = overdue_days
            fine.assessed_amount = assessed_amount
            fine.update_balance()
            fine.save()

        processed += 1
    return processed


@transaction.atomic
def record_fine_payment(
    *,
    fine_id,
    amount,
    payment_method="CASH",
    reference_number="",
    notes="",
    recorded_by_user=None,
    request=None
) -> FinePayment:
    """
    Records full or partial fine payment. Validates that paid amount does not exceed balance.
    """
    fine = LibraryFine.objects.select_for_update().get(id=fine_id)

    amount = Decimal(str(amount))
    if amount <= Decimal('0.00'):
        raise ValidationError("Payment amount must be greater than zero.")

    if amount > fine.balance_amount:
        raise ValidationError(f"Payment amount (₹{amount}) cannot exceed the outstanding balance (₹{fine.balance_amount}).")

    payment = FinePayment.objects.create(
        fine=fine,
        amount=amount,
        payment_date=timezone.now(),
        payment_method=payment_method.strip(),
        reference_number=reference_number.strip(),
        notes=notes.strip(),
        recorded_by=recorded_by_user or (request.user if request else None)
    )

    fine.paid_amount += amount
    fine.update_balance()
    fine.save(update_fields=['paid_amount', 'balance_amount', 'status', 'updated_at'])

    borrower_display = (
        f"{fine.student.first_name} {fine.student.last_name}"
        if fine.student else fine.staff.full_name
    )
    log_activity(
        actor=recorded_by_user or (request.user if request else None),
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='FinePayment',
        entity_id=str(payment.id),
        entity_display=f"Payment ₹{amount} for Fine #{fine.id}",
        description=f"Recorded fine payment of ₹{amount} from {borrower_display} via {payment_method}. Remaining balance: ₹{fine.balance_amount}.",
        request=request
    )

    # Notify borrower
    b_user = fine.student.user if fine.student else (fine.staff.user if fine.staff else None)
    send_library_notification(
        user=b_user,
        title="Fine Payment Received",
        message=f"Received fine payment of ₹{amount}. Remaining balance: ₹{fine.balance_amount}.",
        notification_type="FINE_PAID",
        data={'payment_id': str(payment.id), 'amount': str(amount), 'balance': str(fine.balance_amount)}
    )

    return payment


@transaction.atomic
def record_fine_waiver(
    *,
    fine_id,
    amount,
    reason,
    waived_by_user=None,
    request=None
) -> FineWaiver:
    """
    Waives or reduces fine balance with mandatory justification recorded in Activity Logs.
    """
    fine = LibraryFine.objects.select_for_update().get(id=fine_id)

    if not reason or not reason.strip():
        raise ValidationError("A mandatory justification reason must be provided for fine waivers or reductions.")

    amount = Decimal(str(amount))
    if amount <= Decimal('0.00'):
        raise ValidationError("Waiver amount must be greater than zero.")

    if amount > fine.balance_amount:
        raise ValidationError(f"Waiver amount (₹{amount}) cannot exceed the outstanding balance (₹{fine.balance_amount}).")

    waiver = FineWaiver.objects.create(
        fine=fine,
        amount=amount,
        reason=reason.strip(),
        waived_by=waived_by_user or (request.user if request else None)
    )

    fine.waived_amount += amount
    fine.update_balance()
    fine.save(update_fields=['waived_amount', 'balance_amount', 'status', 'updated_at'])

    borrower_display = (
        f"{fine.student.first_name} {fine.student.last_name}"
        if fine.student else fine.staff.full_name
    )
    log_activity(
        actor=waived_by_user or (request.user if request else None),
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='FineWaiver',
        entity_id=str(waiver.id),
        entity_display=f"Waiver ₹{amount} for Fine #{fine.id}",
        description=f"Waived ₹{amount} for {borrower_display}. Reason: {reason.strip()}.",
        metadata={'waiver_amount': str(amount), 'reason': reason.strip()},
        request=request
    )

    return waiver


# ==============================================================================
# Lost and Damaged Copies
# ==============================================================================

@transaction.atomic
def mark_copy_lost_or_damaged(
    *,
    copy_id,
    incident_type,
    reason="",
    loan_id=None,
    student_id=None,
    staff_id=None,
    replacement_or_compensation_details="",
    notes="",
    recorded_by_user=None,
    request=None
) -> BookCopyIncident:
    """
    Marks a physical copy as Lost or Damaged, updates its status, and creates an audit incident.
    """
    copy = BookCopy.objects.select_for_update().select_related('book').get(id=copy_id)

    if incident_type not in [IncidentType.LOST, IncidentType.DAMAGED]:
        raise ValidationError("Incident type must be either 'LOST' or 'DAMAGED'.")

    # If loan is active on this copy, resolve borrower details
    loan = None
    if loan_id:
        loan = BookLoan.objects.get(id=loan_id)
        if loan.student_id:
            student_id = loan.student_id
        if loan.staff_id:
            staff_id = loan.staff_id

    # Update copy status
    new_status = CopyStatus.LOST if incident_type == IncidentType.LOST else CopyStatus.DAMAGED
    copy.status = new_status
    if incident_type == IncidentType.DAMAGED:
        copy.condition = CopyCondition.DAMAGED
    copy.save(update_fields=['status', 'condition', 'updated_at'])

    incident = BookCopyIncident.objects.create(
        copy=copy,
        incident_type=incident_type,
        loan=loan,
        responsible_student_id=student_id,
        responsible_staff_id=staff_id,
        reported_date=timezone.now(),
        reason=reason.strip(),
        replacement_or_compensation_details=replacement_or_compensation_details.strip(),
        notes=notes.strip(),
        recorded_by=recorded_by_user or (request.user if request else None)
    )

    log_activity(
        actor=recorded_by_user or (request.user if request else None),
        action=ActionChoices.STATUS_CHANGE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookCopyIncident',
        entity_id=str(incident.id),
        entity_display=f"{incident_type} Incident ({copy.accession_number})",
        description=f"Marked physical copy '{copy.accession_number}' of '{copy.book.title}' as {incident_type}. Reason: {reason}.",
        request=request
    )

    return incident


@transaction.atomic
def resolve_copy_incident(
    *,
    incident_id,
    resolution_type,
    resolution_notes="",
    restore_copy_to_available=False,
    resolved_by_user=None,
    request=None
) -> BookCopyIncident:
    """
    Resolves an existing lost or damaged incident (e.g. book recovered or repaired).
    """
    incident = BookCopyIncident.objects.select_for_update().select_related('copy').get(id=incident_id)

    incident.is_resolved = True
    incident.resolution_type = resolution_type.strip()
    incident.resolution_date = timezone.now()
    incident.resolution_notes = resolution_notes.strip()
    incident.resolved_by = resolved_by_user or (request.user if request else None)
    incident.save()

    if restore_copy_to_available:
        copy = incident.copy
        copy.status = CopyStatus.AVAILABLE
        copy.condition = CopyCondition.GOOD
        copy.save(update_fields=['status', 'condition', 'updated_at'])

    log_activity(
        actor=resolved_by_user or (request.user if request else None),
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='BookCopyIncident',
        entity_id=str(incident.id),
        entity_display=f"Resolved {incident.incident_type} ({incident.copy.accession_number})",
        description=f"Resolved incident on copy '{incident.copy.accession_number}'. Action: {resolution_type}." + (" Restored copy to Available." if restore_copy_to_available else ""),
        request=request
    )

    return incident


# ==============================================================================
# Stock Verification
# ==============================================================================

@transaction.atomic
def start_stock_verification(
    *,
    session_name,
    notes="",
    created_by_user=None,
    request=None
) -> StockVerification:
    """
    Begins a physical stock verification audit session.
    """
    verification = StockVerification.objects.create(
        session_name=session_name.strip(),
        started_at=timezone.now(),
        status=StockVerificationStatus.IN_PROGRESS,
        notes=notes.strip(),
        created_by=created_by_user or (request.user if request else None)
    )

    log_activity(
        actor=created_by_user or (request.user if request else None),
        action=ActionChoices.CREATE,
        module=ModuleChoices.LIBRARY,
        entity_type='StockVerification',
        entity_id=str(verification.id),
        entity_display=verification.session_name,
        description=f"Initiated stock verification audit session '{verification.session_name}'.",
        request=request
    )
    return verification


@transaction.atomic
def scan_stock_verification_barcode(
    *,
    verification_id,
    barcode,
    notes="",
    request=None
) -> StockVerificationItem:
    """
    Records a barcode scan in a verification session and determines discrepancy type:
    - MATCHED: copy exists and was expected in inventory.
    - DUPLICATE: copy was already scanned in this session.
    - LOST_DAMAGED: copy is currently listed in system as lost or damaged.
    - UNEXPECTED: barcode does not match any registered physical copy.
    """
    verification = StockVerification.objects.select_for_update().get(id=verification_id)
    if verification.status != StockVerificationStatus.IN_PROGRESS:
        raise ValidationError("Cannot scan barcodes into a verification session that is not In Progress.")

    clean_barcode = barcode.strip().upper()
    now = timezone.now()

    # Check for duplicate scan in this session
    already_scanned = StockVerificationItem.objects.filter(
        verification=verification,
        scanned_barcode__iexact=clean_barcode
    ).exists()

    copy = BookCopy.objects.filter(barcode__iexact=clean_barcode, is_archived=False).first()

    if already_scanned:
        result_status = StockItemResult.DUPLICATE
    elif not copy:
        result_status = StockItemResult.UNEXPECTED
    elif copy.status in [CopyStatus.LOST, CopyStatus.DAMAGED]:
        result_status = StockItemResult.LOST_DAMAGED
    else:
        result_status = StockItemResult.MATCHED

    item = StockVerificationItem.objects.create(
        verification=verification,
        copy=copy,
        scanned_barcode=clean_barcode,
        scan_time=now,
        result_status=result_status,
        notes=notes.strip()
    )
    return item


@transaction.atomic
def finalize_stock_verification(
    *,
    verification_id,
    completed_by_user=None,
    request=None
) -> StockVerification:
    """
    Finalizes the stock verification audit:
    - Identifies all non-archived copies in inventory not scanned in this session,
      and records them as MISSING discrepancy items for audit review.
    - Marks session as COMPLETED.
    - Does NOT automatically delete or alter physical copies (requires manual review).
    """
    verification = StockVerification.objects.select_for_update().get(id=verification_id)
    if verification.status != StockVerificationStatus.IN_PROGRESS:
        raise ValidationError("Session is not In Progress.")

    now = timezone.now()

    # Find copies that were expected but not scanned
    scanned_copy_ids = StockVerificationItem.objects.filter(
        verification=verification,
        copy__isnull=False
    ).values_list('copy_id', flat=True)

    unscanned_copies = BookCopy.objects.filter(
        is_archived=False
    ).exclude(id__in=scanned_copy_ids)

    missing_items = []
    for copy in unscanned_copies:
        missing_items.append(
            StockVerificationItem(
                verification=verification,
                copy=copy,
                scanned_barcode=copy.barcode,
                scan_time=now,
                result_status=StockItemResult.MISSING,
                notes="Expected physical copy was not scanned during audit."
            )
        )

    if missing_items:
        StockVerificationItem.objects.bulk_create(missing_items)

    verification.status = StockVerificationStatus.COMPLETED
    verification.completed_at = now
    verification.save(update_fields=['status', 'completed_at', 'updated_at'])

    log_activity(
        actor=completed_by_user or (request.user if request else None),
        action=ActionChoices.UPDATE,
        module=ModuleChoices.LIBRARY,
        entity_type='StockVerification',
        entity_id=str(verification.id),
        entity_display=verification.session_name,
        description=f"Completed stock verification session '{verification.session_name}'. Found {len(missing_items)} unscanned copies.",
        request=request
    )
    return verification
