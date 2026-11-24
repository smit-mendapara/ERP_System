import datetime
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from staff.models import Staff, StaffCategory, Department, Designation
from students.models import Student
from library.models import (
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
from library.selectors import (
    get_book_detail,
    list_books,
    get_borrowing_rules,
    get_library_settings,
    get_library_dashboard_metrics,
)
from library.services import (
    create_book,
    update_book,
    archive_book,
    create_book_copy,
    archive_book_copy,
    create_book_acquisition,
    update_borrowing_rule,
    designate_librarian,
    remove_librarian,
    check_borrower_eligibility,
    issue_book,
    return_book,
    renew_book,
    create_book_reservation,
    cancel_book_reservation,
    process_expired_reservations,
    calculate_overdue_fines,
    record_fine_payment,
    record_fine_waiver,
    mark_copy_lost_or_damaged,
    resolve_copy_incident,
    start_stock_verification,
    scan_stock_verification_barcode,
    finalize_stock_verification,
)

User = get_user_model()


class LibraryBaseTestCase(TestCase):
    def setUp(self):
        # 1. Groups
        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.librarian_group, _ = Group.objects.get_or_create(name='Librarian')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.student_group, _ = Group.objects.get_or_create(name='Student')

        # 2. Users
        self.admin_user = User.objects.create_user(
            username='admin_user', password='password123', email='admin@school.com', first_name='Admin', last_name='User'
        )
        self.admin_user.groups.add(self.admin_group)

        self.librarian_user = User.objects.create_user(
            username='librarian_user', password='password123', email='librarian@school.com', first_name='Lib', last_name='Rarian'
        )
        self.librarian_user.groups.add(self.librarian_group)

        self.student_user = User.objects.create_user(
            username='student_user', password='password123', email='student@school.com', first_name='Jane', last_name='Doe'
        )
        self.student_user.groups.add(self.student_group)

        self.teacher_user = User.objects.create_user(
            username='teacher_user', password='password123', email='teacher@school.com', first_name='John', last_name='Smith'
        )
        self.teacher_user.groups.add(self.teacher_group)

        # 3. Staff Categories & Profiles
        self.teaching_cat, _ = StaffCategory.objects.get_or_create(
            name='Teaching Staff', code='TCH', is_teaching=True
        )
        self.non_teaching_cat, _ = StaffCategory.objects.get_or_create(
            name='Support Staff', code='SPT', is_teaching=False
        )

        self.teacher_staff = Staff.objects.create(
            employee_id='EMP-TCH-001',
            full_name='John Smith',
            category=self.teaching_cat,
            joining_date=timezone.now().date(),
            mobile_number='9876543210',
            user=self.teacher_user
        )

        self.other_staff = Staff.objects.create(
            employee_id='EMP-SPT-001',
            full_name='Bob Assistant',
            category=self.non_teaching_cat,
            joining_date=timezone.now().date(),
            mobile_number='9876543211',
            user=None # Staff without login account
        )

        # 4. Student Profile
        self.student = Student.objects.create(
            admission_number='ADM-2026-001',
            first_name='Jane',
            last_name='Doe',
            date_of_birth=datetime.date(2010, 5, 15),
            user=self.student_user,
            status=Student.StatusChoices.ACTIVE
        )

        # 5. Masters
        self.author = Author.objects.create(name='Isaac Newton')
        self.publisher = Publisher.objects.create(name='Cambridge Press')
        self.category = BookCategory.objects.create(name='Science & Physics', code='SCI-PHY')

        # 6. Ensure default borrowing rules
        get_borrowing_rules()
        get_library_settings()

        self.client = APIClient()


class LibraryCatalogueAndInventoryTests(LibraryBaseTestCase):
    def test_book_creation_and_copy_counts(self):
        book = create_book(
            title='Philosophiæ Naturalis Principia Mathematica',
            isbn='9780521076470',
            author_ids=[self.author.id],
            publisher_id=self.publisher.id,
            category_id=self.category.id
        )
        self.assertEqual(book.title, 'Philosophiæ Naturalis Principia Mathematica')
        self.assertEqual(book.authors.count(), 1)

        # Create 3 copies
        c1 = create_book_copy(book_id=book.id, accession_number='ACC-0001', barcode='BAR-0001')
        c2 = create_book_copy(book_id=book.id, accession_number='ACC-0002', barcode='BAR-0002')
        c3 = create_book_copy(book_id=book.id, accession_number='ACC-0003', barcode='BAR-0003')

        annotated = get_book_detail(book.id)
        self.assertEqual(annotated.total_copies_count, 3)
        self.assertEqual(annotated.available_copies_count, 3)
        self.assertEqual(annotated.issued_copies_count, 0)

        # Test unique accession number and unique barcode enforcement
        with self.assertRaises(Exception):
            create_book_copy(book_id=book.id, accession_number='acc-0001', barcode='NEW-BAR-999')

        with self.assertRaises(Exception):
            create_book_copy(book_id=book.id, accession_number='NEW-ACC-999', barcode='bar-0001')

    def test_book_acquisition_creates_physical_copies(self):
        book = create_book(title='Calculus Made Easy', author_ids=[self.author.id])
        acquisition = create_book_acquisition(
            book_id=book.id,
            quantity=5,
            supplier_vendor='Apex Booksellers',
            invoice_number='INV-2026-99',
            total_amount=Decimal('1500.00'),
            shelf_location='Shelf B-2'
        )
        self.assertEqual(acquisition.quantity, 5)
        self.assertEqual(acquisition.copies.count(), 5)
        self.assertEqual(acquisition.copies.first().purchase_price, Decimal('300.00'))
        self.assertEqual(acquisition.copies.first().shelf_location, 'Shelf B-2')

        detail = get_book_detail(book.id)
        self.assertEqual(detail.total_copies_count, 5)
        self.assertEqual(detail.available_copies_count, 5)

    def test_archiving_rules(self):
        book = create_book(title='To Be Archived')
        copy = create_book_copy(book_id=book.id)

        # Issue copy
        issue_book(borrower_type=BorrowerType.STUDENT, student_id=self.student.id, copy_id=copy.id)

        # Attempt to archive while copy is issued must fail
        with self.assertRaises(ValidationError):
            archive_book_copy(copy=copy)

        with self.assertRaises(ValidationError):
            archive_book(book=book)

        # Return book and now archiving should succeed
        return_book(copy_id=copy.id)
        archive_book(book=book)
        book.refresh_from_db()
        self.assertTrue(book.is_archived)


class CirculationWorkflowTests(LibraryBaseTestCase):
    def setUp(self):
        super().setUp()
        self.book = create_book(title='Data Structures & Algorithms')
        self.copy1 = create_book_copy(book_id=self.book.id, accession_number='DSA-001', barcode='BAR-DSA-001')
        self.copy2 = create_book_copy(book_id=self.book.id, accession_number='DSA-002', barcode='BAR-DSA-002')

    def test_successful_issue_and_return_workflow(self):
        # 1. Issue copy1 to student
        loan = issue_book(
            borrower_type=BorrowerType.STUDENT,
            student_id=self.student.id,
            copy_id=self.copy1.id,
            issued_by_user=self.librarian_user
        )
        self.assertEqual(loan.status, LoanStatus.ACTIVE)
        self.copy1.refresh_from_db()
        self.assertEqual(self.copy1.status, CopyStatus.ISSUED)

        # Verify borrower notification created
        notif = LibraryNotification.objects.filter(user=self.student_user, notification_type='ISSUE').first()
        self.assertIsNotNone(notif)

        # 2. Cannot issue an already issued copy
        with self.assertRaises(ValidationError):
            issue_book(
                borrower_type=BorrowerType.TEACHER,
                staff_id=self.teacher_staff.id,
                copy_id=self.copy1.id
            )

        # 3. Return copy1
        returned_loan = return_book(
            copy_id=self.copy1.id,
            returned_by_user=self.librarian_user,
            return_condition=CopyCondition.GOOD
        )
        self.assertEqual(returned_loan.status, LoanStatus.RETURNED)
        self.copy1.refresh_from_db()
        self.assertEqual(self.copy1.status, CopyStatus.AVAILABLE)

        # Loan record remains preserved
        self.assertEqual(BookLoan.objects.filter(id=loan.id, status=LoanStatus.RETURNED).count(), 1)

    def test_max_active_books_limit_enforced_by_borrower_type(self):
        # Default student limit is 2
        c3 = create_book_copy(book_id=self.book.id, accession_number='DSA-003', barcode='BAR-DSA-003')

        issue_book(borrower_type=BorrowerType.STUDENT, student_id=self.student.id, copy_id=self.copy1.id)
        issue_book(borrower_type=BorrowerType.STUDENT, student_id=self.student.id, copy_id=self.copy2.id)

        # 3rd book issue must be rejected
        with self.assertRaises(ValidationError) as ctx:
            issue_book(borrower_type=BorrowerType.STUDENT, student_id=self.student.id, copy_id=c3.id)
        self.assertIn("maximum borrowing limit", str(ctx.exception))

    def test_staff_borrower_without_login_account_can_borrow(self):
        # other_staff has user=None
        self.assertIsNone(self.other_staff.user)
        loan = issue_book(
            borrower_type=BorrowerType.OTHER_STAFF,
            staff_id=self.other_staff.id,
            copy_id=self.copy1.id,
            issued_by_user=self.admin_user
        )
        self.assertEqual(loan.staff_id, self.other_staff.id)
        self.assertEqual(loan.borrower_type, BorrowerType.OTHER_STAFF)

    def test_renewal_workflow_and_limits(self):
        loan = issue_book(
            borrower_type=BorrowerType.STUDENT,
            student_id=self.student.id,
            copy_id=self.copy1.id
        )
        initial_due = loan.due_date

        # First renewal succeeds
        renewed_loan = renew_book(loan_id=loan.id, renewed_by_user=self.student_user)
        self.assertEqual(renewed_loan.renewal_count, 1)
        self.assertGreater(renewed_loan.due_date, initial_due)
        self.assertEqual(BookRenewalHistory.objects.filter(loan=loan).count(), 1)

        # Second renewal fails (default limit is 1)
        with self.assertRaises(ValidationError) as ctx:
            renew_book(loan_id=loan.id)
        self.assertIn("Maximum renewal limit", str(ctx.exception))


class ReservationQueueTests(LibraryBaseTestCase):
    def setUp(self):
        super().setUp()
        self.book = create_book(title='Quantum Mechanics')
        self.copy = create_book_copy(book_id=self.book.id)

        # Issue the only copy to John Smith (Teacher)
        issue_book(borrower_type=BorrowerType.TEACHER, staff_id=self.teacher_staff.id, copy_id=self.copy.id)

    def test_reservation_queue_and_fulfilment_on_return(self):
        # 1. Student reserves the book
        res1 = create_book_reservation(
            book_id=self.book.id,
            borrower_type=BorrowerType.STUDENT,
            student_id=self.student.id
        )
        self.assertEqual(res1.queue_position, 1)
        self.assertEqual(res1.status, ReservationStatus.PENDING)

        # 2. Other staff reserves the book
        res2 = create_book_reservation(
            book_id=self.book.id,
            borrower_type=BorrowerType.OTHER_STAFF,
            staff_id=self.other_staff.id
        )
        self.assertEqual(res2.queue_position, 2)

        # Duplicate reservation by same student rejected
        with self.assertRaises(ValidationError):
            create_book_reservation(
                book_id=self.book.id,
                borrower_type=BorrowerType.STUDENT,
                student_id=self.student.id
            )

        # 3. Return the book -> copy moves to RESERVED and holds for res1 (Student)
        return_book(copy_id=self.copy.id)

        res1.refresh_from_db()
        self.copy.refresh_from_db()
        self.assertEqual(self.copy.status, CopyStatus.RESERVED)
        self.assertEqual(res1.status, ReservationStatus.AVAILABLE_FOR_COLLECTION)
        self.assertEqual(res1.held_copy_id, self.copy.id)
        self.assertIsNotNone(res1.collection_deadline)

        # Notification sent to student
        notif = LibraryNotification.objects.filter(user=self.student_user, notification_type='RESERVATION_READY').first()
        self.assertIsNotNone(notif)

        # 4. Another borrower cannot issue the held copy
        with self.assertRaises(ValidationError) as ctx:
            issue_book(borrower_type=BorrowerType.OTHER_STAFF, staff_id=self.other_staff.id, copy_id=self.copy.id)
        self.assertIn("held for another borrower", str(ctx.exception))

        # 5. The reserved student issues the held copy
        issued_loan = issue_book(borrower_type=BorrowerType.STUDENT, student_id=self.student.id, copy_id=self.copy.id)
        res1.refresh_from_db()
        self.assertEqual(res1.status, ReservationStatus.FULFILLED)
        self.copy.refresh_from_db()
        self.assertEqual(self.copy.status, CopyStatus.ISSUED)

    def test_reservation_expiry_advances_queue(self):
        res1 = create_book_reservation(
            book_id=self.book.id,
            borrower_type=BorrowerType.STUDENT,
            student_id=self.student.id
        )
        res2 = create_book_reservation(
            book_id=self.book.id,
            borrower_type=BorrowerType.OTHER_STAFF,
            staff_id=self.other_staff.id
        )

        return_book(copy_id=self.copy.id)
        res1.refresh_from_db()

        # Simulate past collection deadline
        res1.collection_deadline = timezone.now() - datetime.timedelta(hours=1)
        res1.save(update_fields=['collection_deadline'])

        # Process expired reservations
        process_expired_reservations()

        res1.refresh_from_db()
        res2.refresh_from_db()
        self.copy.refresh_from_db()

        self.assertEqual(res1.status, ReservationStatus.EXPIRED)
        self.assertIsNone(res1.held_copy)

        # Queue advanced: held copy moved to res2
        self.assertEqual(res2.status, ReservationStatus.AVAILABLE_FOR_COLLECTION)
        self.assertEqual(res2.held_copy_id, self.copy.id)
        self.assertEqual(self.copy.status, CopyStatus.RESERVED)


class OverdueAndFinesTests(LibraryBaseTestCase):
    def setUp(self):
        super().setUp()
        self.book = create_book(title='Advanced Mathematics')
        self.copy = create_book_copy(book_id=self.book.id)

    def test_overdue_calculation_grace_period_and_max_fine(self):
        # Configure rule: 14 days, grace period 1 day, ₹2.00 per day, max ₹50.00
        update_borrowing_rule(
            borrower_type=BorrowerType.STUDENT,
            borrowing_period_days=14,
            max_active_books=2,
            max_renewals=1,
            renewal_duration_days=14,
            reservation_eligibility=True,
            fine_enabled=True,
            fine_rate_per_day=Decimal('2.00'),
            grace_period_days=1,
            max_fine_amount=Decimal('50.00')
        )

        # Issue book with due date in the past (6 days ago)
        past_issue = timezone.now() - datetime.timedelta(days=20)
        past_due = past_issue + datetime.timedelta(days=14) # 6 days ago
        loan = BookLoan.objects.create(
            borrower_type=BorrowerType.STUDENT,
            student=self.student,
            book_copy=self.copy,
            issue_date=past_issue,
            due_date=past_due,
            status=LoanStatus.ACTIVE
        )
        self.copy.status = CopyStatus.ISSUED
        self.copy.save()

        # 1. Calculate fines idempotently
        calculate_overdue_fines()
        fine = LibraryFine.objects.get(loan=loan)

        # 6 calendar days overdue - 1 grace day = 5 billable days * ₹2.00 = ₹10.00
        self.assertEqual(fine.assessed_amount, Decimal('10.00'))
        self.assertEqual(fine.balance_amount, Decimal('10.00'))
        self.assertEqual(fine.status, FineStatus.PENDING)

        # Repeated calculation should not double charge
        calculate_overdue_fines()
        fine.refresh_from_db()
        self.assertEqual(fine.assessed_amount, Decimal('10.00'))

        # 2. Record partial payment of ₹4.00
        payment = record_fine_payment(fine_id=fine.id, amount=Decimal('4.00'), payment_method='CASH')
        fine.refresh_from_db()
        self.assertEqual(fine.paid_amount, Decimal('4.00'))
        self.assertEqual(fine.balance_amount, Decimal('6.00'))
        self.assertEqual(fine.status, FineStatus.PARTIALLY_PAID)

        # Cannot overpay balance
        with self.assertRaises(ValidationError):
            record_fine_payment(fine_id=fine.id, amount=Decimal('10.00'))

        # 3. Record waiver with mandatory reason
        with self.assertRaises(ValidationError):
            record_fine_waiver(fine_id=fine.id, amount=Decimal('2.00'), reason='')

        waiver = record_fine_waiver(fine_id=fine.id, amount=Decimal('2.00'), reason='Principal discretionary reduction.')
        fine.refresh_from_db()
        self.assertEqual(fine.waived_amount, Decimal('2.00'))
        self.assertEqual(fine.balance_amount, Decimal('4.00'))

        # 4. Pay remaining balance
        record_fine_payment(fine_id=fine.id, amount=Decimal('4.00'))
        fine.refresh_from_db()
        self.assertEqual(fine.balance_amount, Decimal('0.00'))
        self.assertEqual(fine.status, FineStatus.PAID)


class LostDamagedAndStockVerificationTests(LibraryBaseTestCase):
    def setUp(self):
        super().setUp()
        self.book = create_book(title='Chemistry Laboratory Guide')
        self.copy = create_book_copy(book_id=self.book.id, accession_number='CHM-001', barcode='BAR-CHM-001')

    def test_lost_damaged_incident_and_restoration(self):
        incident = mark_copy_lost_or_damaged(
            copy_id=self.copy.id,
            incident_type=IncidentType.DAMAGED,
            reason='Water damage during laboratory practical.',
            recorded_by_user=self.librarian_user
        )
        self.copy.refresh_from_db()
        self.assertEqual(self.copy.status, CopyStatus.DAMAGED)

        # Cannot issue damaged copy
        with self.assertRaises(ValidationError):
            issue_book(borrower_type=BorrowerType.STUDENT, student_id=self.student.id, copy_id=self.copy.id)

        # Resolve incident and restore to available
        resolve_copy_incident(
            incident_id=incident.id,
            resolution_type='REPAIRED',
            resolution_notes='Repaired binding and dried pages.',
            restore_copy_to_available=True,
            resolved_by_user=self.librarian_user
        )
        self.copy.refresh_from_db()
        self.assertEqual(self.copy.status, CopyStatus.AVAILABLE)

    def test_stock_verification_audit_session(self):
        c2 = create_book_copy(book_id=self.book.id, accession_number='CHM-002', barcode='BAR-CHM-002')

        session = start_stock_verification(session_name='Annual Library Audit 2026', created_by_user=self.librarian_user)
        self.assertEqual(session.status, StockVerificationStatus.IN_PROGRESS)

        # 1. Scan c1 -> MATCHED
        item1 = scan_stock_verification_barcode(verification_id=session.id, barcode='BAR-CHM-001')
        self.assertEqual(item1.result_status, StockItemResult.MATCHED)

        # 2. Duplicate scan -> DUPLICATE
        item_dup = scan_stock_verification_barcode(verification_id=session.id, barcode='BAR-CHM-001')
        self.assertEqual(item_dup.result_status, StockItemResult.DUPLICATE)

        # 3. Unrecognized barcode -> UNEXPECTED
        item_unexp = scan_stock_verification_barcode(verification_id=session.id, barcode='UNKNOWN-999')
        self.assertEqual(item_unexp.result_status, StockItemResult.UNEXPECTED)

        # 4. Finalize verification -> unscanned c2 marked as MISSING
        finalize_stock_verification(verification_id=session.id, completed_by_user=self.librarian_user)
        session.refresh_from_db()
        self.assertEqual(session.status, StockVerificationStatus.COMPLETED)

        missing_item = StockVerificationItem.objects.filter(verification=session, result_status=StockItemResult.MISSING).first()
        self.assertIsNotNone(missing_item)
        self.assertEqual(missing_item.scanned_barcode, c2.barcode)


class PermissionsAndSelfServiceSecurityTests(LibraryBaseTestCase):
    def setUp(self):
        super().setUp()
        self.book = create_book(title='World History Atlas')
        self.copy = create_book_copy(book_id=self.book.id)

    def test_borrower_cannot_access_admin_api(self):
        self.client.force_authenticate(user=self.student_user)

        # Borrower cannot create books
        resp = self.client.post('/api/v1/library/books/', {'title': 'Hacker Book'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        # Borrower cannot update borrowing rules
        resp = self.client.put(f'/api/v1/library/rules/{BorrowerType.STUDENT}/', {'borrowing_period_days': 100}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        # Borrower cannot issue books
        resp = self.client.post('/api/v1/library/circulation/issue/', {
            'borrower_type': BorrowerType.STUDENT,
            'student_id': str(self.student.id),
            'copy_id': str(self.copy.id)
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_borrower_self_service_isolation(self):
        # Create a second student
        student2_user = User.objects.create_user(username='student2', password='password123')
        student2_user.groups.add(self.student_group)
        student2 = Student.objects.create(
            admission_number='ADM-2026-002',
            first_name='Alice',
            last_name='Wonder',
            date_of_birth=datetime.date(2011, 2, 2),
            user=student2_user,
            status=Student.StatusChoices.ACTIVE
        )

        loan = issue_book(
            borrower_type=BorrowerType.STUDENT,
            student_id=self.student.id,
            copy_id=self.copy.id
        )

        # Student 2 logs in and tries to renew Student 1's loan
        self.client.force_authenticate(user=student2_user)
        resp = self.client.post('/api/v1/library/self-service/renew-loan/', {'loan_id': str(loan.id)}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        # Student 2 views my-loans (must be empty, cannot see Student 1's loan)
        resp = self.client.get('/api/v1/library/self-service/my-loans/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 0)

        # Student 1 views my-loans (sees their 1 loan)
        self.client.force_authenticate(user=self.student_user)
        resp = self.client.get('/api/v1/library/self-service/my-loans/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['id'], str(loan.id))

    def test_reports_and_csv_export_permissions(self):
        # School Admin can export CSV
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.get('/api/v1/library/reports/?report_type=catalogue&export=true')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp['Content-Type'], 'text/csv')

        # Borrower cannot access reports endpoint
        self.client.force_authenticate(user=self.student_user)
        resp = self.client.get('/api/v1/library/reports/?report_type=catalogue&export=true')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_assigned_library_and_librarian_automatically_reflected_in_librarians_api(self):
        dept_lib, _ = Department.objects.get_or_create(name='Library', defaults={'code': 'LIB'})
        desig_lib, _ = Designation.objects.get_or_create(name='Librarian', defaults={'code': 'LIB', 'department': dept_lib})

        # 1. Onboard new staff as librarian without a user account pre-existing
        new_staff = Staff.objects.create(
            employee_id='EMP-LIB-999',
            full_name='Clara Oswald',
            category=self.non_teaching_cat,
            department=dept_lib,
            designation=desig_lib,
            joining_date=timezone.now().date(),
            mobile_number='9876543999',
            user=None
        )

        # Query librarians API as School Admin
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.get('/api/v1/library/librarians/librarians/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # Verify Clara Oswald appears with is_librarian = True
        clara_entry = next((u for u in resp.data if u['username'] == 'emp-lib-999'), None)
        self.assertIsNotNone(clara_entry)
        self.assertTrue(clara_entry['is_librarian'])
        self.assertEqual(clara_entry['full_name'], 'Clara Oswald')

        # 2. Update existing staff member (teacher_staff) to Library and Librarian
        self.teacher_staff.department = dept_lib
        self.teacher_staff.designation = desig_lib
        self.teacher_staff.save()

        resp2 = self.client.get('/api/v1/library/librarians/librarians/')
        teacher_entry = next((u for u in resp2.data if u['username'] == self.teacher_user.username), None)
        self.assertIsNotNone(teacher_entry)
        self.assertTrue(teacher_entry['is_librarian'])
