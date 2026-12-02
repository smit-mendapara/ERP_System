"""
Step 7: Library activity.
Seeded targets:
- Authors: 80
- Publishers: 40
- Categories: 20
- Titles: 500
- Copies: ~1200
- Loans: 250 (60% returned on time, 20% active, 15% overdue, 5% severely overdue)
- Reservations: 40
- Fines: 80 (attached to overdue loans, 40% paid, 60% unpaid)
- Acquisitions: 30
- student.kabir has 3 active loans and a fine
"""
import datetime
import decimal
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction
from ..seed_data_pools import (
    BOOK_GENRES_CATEGORIES,
    PUBLISHERS_LIST,
    AUTHOR_NAMES
)

User = get_user_model()

def seed_library(context, staff_ctx, student_ctx, unique_gen, stdout):
    stdout.write("Seeding library system: authors, publishers, categories, books, copies, loans, fines...")
    rng = unique_gen.rng
    all_students = student_ctx['all_students']
    all_staff = staff_ctx['staff_objects']
    librarian_user = User.objects.get(username="librarian")
    kabir_stu = student_ctx['kabir_stu']

    Author = apps.get_model('library', 'Author')
    Publisher = apps.get_model('library', 'Publisher')
    BookCategory = apps.get_model('library', 'BookCategory')
    Book = apps.get_model('library', 'Book')
    BookAcquisition = apps.get_model('library', 'BookAcquisition')
    BookCopy = apps.get_model('library', 'BookCopy')
    BorrowingRule = apps.get_model('library', 'BorrowingRule')
    BookLoan = apps.get_model('library', 'BookLoan')
    BookReservation = apps.get_model('library', 'BookReservation')
    LibraryFine = apps.get_model('library', 'LibraryFine')
    FinePayment = apps.get_model('library', 'FinePayment')

    with transaction.atomic():
        # 1. Borrowing Rules
        rule_student, _ = BorrowingRule.objects.get_or_create(
            borrower_type='STUDENT',
            defaults={
                'borrowing_period_days': 14,
                'max_active_books': 3,
                'max_renewals': 2,
                'renewal_duration_days': 7,
                'reservation_eligibility': True,
                'fine_enabled': True,
                'fine_rate_per_day': decimal.Decimal('2.00'),
                'grace_period_days': 1,
                'max_fine_amount': decimal.Decimal('100.00')
            }
        )
        rule_snapshot_student = {
            'borrower_type': 'STUDENT',
            'borrowing_period_days': 14,
            'max_active_books': 3,
            'max_renewals': 2,
            'renewal_duration_days': 7,
            'fine_enabled': True,
            'fine_rate_per_day': '2.00',
            'grace_period_days': 1,
            'max_fine_amount': '100.00'
        }

        # 2. Categories (20 categories)
        categories = []
        for name, code, desc in BOOK_GENRES_CATEGORIES[:20]:
            cat, _ = BookCategory.objects.get_or_create(
                code=code,
                defaults={'name': name, 'description': desc}
            )
            categories.append(cat)

        # 3. Publishers (40 publishers)
        publishers = []
        for p_idx, p_name in enumerate(PUBLISHERS_LIST[:40]):
            clean_slug = "".join(c for c in p_name.lower() if c.isalnum())[:10]
            pub, _ = Publisher.objects.get_or_create(
                name=p_name,
                defaults={
                    'contact_email': f"contact@{clean_slug}{p_idx}.com",
                    'address': "New Delhi, India"
                }
            )
            publishers.append(pub)

        # 4. Authors (80 authors)
        authors = []
        for a_name in AUTHOR_NAMES[:80]:
            ath, _ = Author.objects.get_or_create(
                name=a_name,
                defaults={'biography': f"Eminent author and scholar {a_name}."}
            )
            authors.append(ath)

        # 5. Book Titles (500 titles)
        # Generate titles across categories
        book_titles = []
        book_title_stems = [
            "Fundamentals of", "Introduction to", "Advanced Concepts in", "Principles of",
            "A Comprehensive Guide to", "The Story of", "Modern Perspectives on",
            "Essential Readings in", "Mastering", "Explorations in", "Handbook of",
            "Key Themes in", "Discovering", "Insights into", "Illustrated Guide to",
            "Classic Works of", "Anthology of", "Foundation Course in", "Selected Writings in"
        ]

        books_to_create = []
        for i in range(500):
            cat = categories[i % len(categories)]
            pub = publishers[i % len(publishers)]
            stem = book_title_stems[i % len(book_title_stems)]
            title = f"{stem} {cat.name} Vol. { (i // len(categories)) + 1 }"
            isbn = f"978-81-{rng.randint(1000, 9999)}-{rng.randint(100, 999)}-{rng.randint(0, 9)}"

            b = Book(
                title=title,
                subtitle=f"Edition for Secondary & Higher Secondary Education",
                isbn=isbn,
                edition=f"{rng.randint(1, 6)}th Edition",
                publication_year=rng.randint(2015, 2026),
                language="English" if i % 4 != 0 else ("Hindi" if i % 2 == 0 else "Gujarati"),
                description=f"Standard reference textbook and curriculum guide on {cat.name}.",
                publisher=pub,
                category=cat,
                subject=cat.name,
                is_archived=False
            )
            books_to_create.append(b)

        Book.objects.bulk_create(books_to_create, batch_size=1000)
        all_books = list(Book.objects.all())

        # Link authors to books (M2M)
        book_author_pairs = []
        BookAuthorThrough = Book.authors.through
        for i, b in enumerate(all_books):
            primary_ath = authors[i % len(authors)]
            book_author_pairs.append(BookAuthorThrough(book_id=b.id, author_id=primary_ath.id))
            if i % 3 == 0:
                sec_ath = authors[(i + 7) % len(authors)]
                book_author_pairs.append(BookAuthorThrough(book_id=b.id, author_id=sec_ath.id))

        BookAuthorThrough.objects.bulk_create(book_author_pairs, batch_size=1000)

        # 6. Book Acquisitions (30 acquisitions)
        acquisitions = []
        for a_idx in range(30):
            target_book = all_books[a_idx * 10]
            acq = BookAcquisition(
                book=target_book,
                acquisition_date=datetime.date(2025, rng.randint(4, 12), rng.randint(1, 28)),
                quantity=40,
                supplier_vendor="Kitab Mahal Distributors",
                invoice_number=f"INV-KM-{202500 + a_idx}",
                total_amount=decimal.Decimal('12000.00'),
                notes="Bulk annual library procurement"
            )
            acquisitions.append(acq)
        BookAcquisition.objects.bulk_create(acquisitions, batch_size=1000)
        persisted_acqs = list(BookAcquisition.objects.all())

        # 7. Book Copies (~1200 copies)
        # ~2 to 3 copies per book for the first 400 books, 1 copy for the rest -> ~1200 copies
        copies_to_create = []
        copy_counter = 0

        for b_idx, b in enumerate(all_books):
            num_copies = 3 if b_idx < 250 else (2 if b_idx < 450 else 1)
            acq_ref = persisted_acqs[b_idx % len(persisted_acqs)] if b_idx < len(persisted_acqs) * 10 else None

            for _ in range(num_copies):
                copy_counter += 1
                acc_num = f"ACC{copy_counter:06d}"
                barcode = f"BC{copy_counter:08d}"
                shelf = f"STACK-{(copy_counter % 20) + 1}-{chr(65 + (copy_counter % 6))}"

                c = BookCopy(
                    book=b,
                    accession_number=acc_num,
                    barcode=barcode,
                    acquisition=acq_ref,
                    purchase_price=decimal.Decimal(rng.choice([250, 350, 450, 550, 650, 800])),
                    shelf_location=shelf,
                    status='AVAILABLE',
                    condition='EXCELLENT' if copy_counter % 3 == 0 else 'GOOD',
                    acquisition_date=datetime.date(2025, 4, 15),
                    is_archived=False,
                    notes=""
                )
                copies_to_create.append(c)

        BookCopy.objects.bulk_create(copies_to_create, batch_size=1000)
        all_copies = list(BookCopy.objects.all())
        stdout.write(f"  Created {len(all_copies)} book copies.")

        # 8. Book Loans (250 loans)
        # Realism rule:
        # 60% returned on time (150)
        # 20% currently active / not due (50)
        # 15% overdue 7-30 days (38)
        # 5% severely overdue >30 days with fine (12)
        # Special: student.kabir has 3 active loans and a fine
        loans_to_create = []
        loan_plan = [
            ('RETURNED', 150),
            ('ACTIVE', 50),
            ('OVERDUE_MODERATE', 38),
            ('OVERDUE_SEVERE', 12)
        ]

        now_dt = datetime.datetime(2026, 11, 20, 10, 0, tzinfo=datetime.timezone.utc)
        loan_idx = 0

        # Assign 3 active loans to student.kabir first
        kabir_copies = all_copies[:3]
        for c in kabir_copies:
            c.status = 'ISSUED'
            c.save(update_fields=['status'])
            loans_to_create.append(BookLoan(
                borrower_type='STUDENT',
                student=kabir_stu,
                book_copy=c,
                issue_date=now_dt - datetime.timedelta(days=5),
                due_date=now_dt + datetime.timedelta(days=9),
                status='ACTIVE',
                issued_by=librarian_user,
                initial_borrowing_rule=rule_snapshot_student
            ))

        # Assign the rest of loans
        copy_ptr = 3
        stu_ptr = 0

        # Plan targets minus kabir
        # 150 returned
        for _ in range(150):
            cp = all_copies[copy_ptr]
            copy_ptr += 1
            borrower = all_students[stu_ptr % len(all_students)]
            stu_ptr += 1

            issue_d = now_dt - datetime.timedelta(days=rng.randint(30, 90))
            due_d = issue_d + datetime.timedelta(days=14)
            ret_d = due_d - datetime.timedelta(days=rng.randint(1, 5))

            loans_to_create.append(BookLoan(
                borrower_type='STUDENT',
                student=borrower,
                book_copy=cp,
                issue_date=issue_d,
                due_date=due_d,
                return_date=ret_d,
                status='RETURNED',
                issued_by=librarian_user,
                returned_by=librarian_user,
                return_condition='GOOD',
                initial_borrowing_rule=rule_snapshot_student
            ))

        # 47 more active loans
        for _ in range(47):
            cp = all_copies[copy_ptr]
            copy_ptr += 1
            borrower = all_students[stu_ptr % len(all_students)]
            stu_ptr += 1
            cp.status = 'ISSUED'
            cp.save(update_fields=['status'])

            issue_d = now_dt - datetime.timedelta(days=rng.randint(1, 7))
            due_d = issue_d + datetime.timedelta(days=14)

            loans_to_create.append(BookLoan(
                borrower_type='STUDENT',
                student=borrower,
                book_copy=cp,
                issue_date=issue_d,
                due_date=due_d,
                status='ACTIVE',
                issued_by=librarian_user,
                initial_borrowing_rule=rule_snapshot_student
            ))

        # 38 overdue moderate (7-30 days overdue)
        overdue_moderate_loans = []
        for _ in range(38):
            cp = all_copies[copy_ptr]
            copy_ptr += 1
            borrower = all_students[stu_ptr % len(all_students)]
            stu_ptr += 1
            cp.status = 'ISSUED'
            cp.save(update_fields=['status'])

            od_days = rng.randint(7, 30)
            due_d = now_dt - datetime.timedelta(days=od_days)
            issue_d = due_d - datetime.timedelta(days=14)

            loan = BookLoan(
                borrower_type='STUDENT',
                student=borrower,
                book_copy=cp,
                issue_date=issue_d,
                due_date=due_d,
                status='OVERDUE',
                issued_by=librarian_user,
                initial_borrowing_rule=rule_snapshot_student
            )
            loans_to_create.append(loan)
            overdue_moderate_loans.append((loan, od_days))

        # 12 overdue severe (>30 days overdue)
        overdue_severe_loans = []
        for _ in range(12):
            cp = all_copies[copy_ptr]
            copy_ptr += 1
            borrower = all_students[stu_ptr % len(all_students)]
            stu_ptr += 1
            cp.status = 'ISSUED'
            cp.save(update_fields=['status'])

            od_days = rng.randint(31, 55)
            due_d = now_dt - datetime.timedelta(days=od_days)
            issue_d = due_d - datetime.timedelta(days=14)

            loan = BookLoan(
                borrower_type='STUDENT',
                student=borrower,
                book_copy=cp,
                issue_date=issue_d,
                due_date=due_d,
                status='OVERDUE',
                issued_by=librarian_user,
                initial_borrowing_rule=rule_snapshot_student
            )
            loans_to_create.append(loan)
            overdue_severe_loans.append((loan, od_days))

        BookLoan.objects.bulk_create(loans_to_create, batch_size=1000)
        persisted_loans = list(BookLoan.objects.filter(status='OVERDUE').select_related('student'))

        # 9. Library Fines (80 fines: attached to overdue loans & returned loans with past late fees)
        # Spec: 40% paid, 60% unpaid
        # Kabir also has a fine
        fines_to_create = []
        fine_payments_to_create = []

        # Kabir's past returned loan with fine
        kabir_past_copy = all_copies[copy_ptr]
        copy_ptr += 1
        kabir_past_loan = BookLoan.objects.create(
            borrower_type='STUDENT',
            student=kabir_stu,
            book_copy=kabir_past_copy,
            issue_date=now_dt - datetime.timedelta(days=45),
            due_date=now_dt - datetime.timedelta(days=31),
            return_date=now_dt - datetime.timedelta(days=10),
            status='RETURNED',
            issued_by=librarian_user,
            returned_by=librarian_user,
            return_condition='GOOD',
            initial_borrowing_rule=rule_snapshot_student
        )
        kabir_fine = LibraryFine.objects.create(
            loan=kabir_past_loan,
            borrower_type='STUDENT',
            student=kabir_stu,
            overdue_days=21,
            assessed_amount=decimal.Decimal('42.00'),
            waived_amount=decimal.Decimal('0.00'),
            paid_amount=decimal.Decimal('0.00'),
            balance_amount=decimal.Decimal('42.00'),
            status='PENDING',
            notes="Late return penalty of 21 days"
        )

        fine_counter = 1
        # Add fines for the 50 current overdue loans
        for loan in persisted_loans:
            od_days = (now_dt.date() - loan.due_date.date()).days
            fine_amount = decimal.Decimal(str(min(100, od_days * 2)))

            # 40% paid, 60% unpaid
            is_paid = (fine_counter % 5 in [1, 2])
            fine_counter += 1

            paid_amt = fine_amount if is_paid else decimal.Decimal('0.00')
            bal_amt = decimal.Decimal('0.00') if is_paid else fine_amount
            f_status = 'PAID' if is_paid else 'PENDING'

            fine = LibraryFine(
                loan=loan,
                borrower_type='STUDENT',
                student=loan.student,
                overdue_days=od_days,
                assessed_amount=fine_amount,
                waived_amount=decimal.Decimal('0.00'),
                paid_amount=paid_amt,
                balance_amount=bal_amt,
                status=f_status,
                notes=f"Overdue fine for {od_days} days"
            )
            fines_to_create.append((fine, is_paid, paid_amt))

        # Add 29 more fines on returned loans to reach 80 total fines
        returned_loans = list(BookLoan.objects.filter(status='RETURNED').exclude(id=kabir_past_loan.id)[:29])
        for r_loan in returned_loans:
            od_days = rng.randint(5, 15)
            fine_amount = decimal.Decimal(str(od_days * 2))
            is_paid = (fine_counter % 5 in [1, 2])
            fine_counter += 1

            paid_amt = fine_amount if is_paid else decimal.Decimal('0.00')
            bal_amt = decimal.Decimal('0.00') if is_paid else fine_amount
            f_status = 'PAID' if is_paid else 'PENDING'

            fine = LibraryFine(
                loan=r_loan,
                borrower_type='STUDENT',
                student=r_loan.student,
                overdue_days=od_days,
                assessed_amount=fine_amount,
                waived_amount=decimal.Decimal('0.00'),
                paid_amount=paid_amt,
                balance_amount=bal_amt,
                status=f_status,
                notes="Late return penalty recorded"
            )
            fines_to_create.append((fine, is_paid, paid_amt))

        fine_objs = [item[0] for item in fines_to_create]
        LibraryFine.objects.bulk_create(fine_objs, batch_size=1000)

        # Create FinePayments for paid fines
        persisted_fines = list(LibraryFine.objects.filter(status='PAID'))
        for f in persisted_fines:
            fine_payments_to_create.append(FinePayment(
                fine=f,
                amount=f.paid_amount,
                payment_date=now_dt - datetime.timedelta(days=2),
                payment_method="CASH",
                reference_number=f"FP-CASH-{f.id.hex[:6].upper()}",
                notes="Cash collection at circulation desk",
                recorded_by=librarian_user
            ))
        FinePayment.objects.bulk_create(fine_payments_to_create, batch_size=1000)

        # 10. Book Reservations (40 reservations)
        reservations_to_create = []
        for r_idx in range(40):
            bk = all_books[(r_idx * 7) % len(all_books)]
            st = all_students[(r_idx * 5) % len(all_students)]
            reservations_to_create.append(BookReservation(
                book=bk,
                borrower_type='STUDENT',
                student=st,
                queue_position=1,
                status='PENDING' if r_idx % 2 == 0 else 'AVAILABLE_FOR_COLLECTION',
                reserved_at=now_dt - datetime.timedelta(days=rng.randint(1, 5)),
                collection_deadline=now_dt + datetime.timedelta(days=3) if r_idx % 2 != 0 else None,
                notes="Online portal reservation request"
            ))
        BookReservation.objects.bulk_create(reservations_to_create, batch_size=1000)

    stdout.write(f"Library seeded: 500 books, ~1200 copies, 250 loans, 80 fines ({len(fine_payments_to_create)} paid), 40 reservations, 30 acquisitions.")
