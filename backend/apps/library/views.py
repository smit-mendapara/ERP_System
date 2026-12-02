import csv
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db.models import Q, Value
from django.db.models.functions import Concat
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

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
from .permissions import (
    IsSchoolAdmin,
    IsLibrarianOrSchoolAdmin,
    IsLibrarianOrReadOnly,
    IsLibraryBorrower,
)
from .selectors import (
    list_books,
    get_book_detail,
    list_book_copies,
    get_copy_by_id,
    get_copy_by_barcode,
    get_copy_by_accession,
    list_authors,
    list_publishers,
    list_categories,
    list_acquisitions,
    get_borrowing_rules,
    get_library_settings,
    list_loans,
    get_loan_detail,
    list_reservations,
    list_fines,
    list_copy_incidents,
    list_stock_verifications,
    get_stock_verification_detail,
    list_user_notifications,
    get_library_dashboard_metrics,
)
from .services import (
    create_author,
    update_author,
    create_publisher,
    update_publisher,
    create_book_category,
    update_book_category,
    create_book,
    update_book,
    archive_book,
    create_book_copy,
    update_book_copy,
    archive_book_copy,
    create_book_acquisition,
    update_borrowing_rule,
    update_library_settings,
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
    send_library_notification,
)
from .serializers import (
    AuthorSerializer,
    PublisherSerializer,
    BookCategorySerializer,
    BookListSerializer,
    BookDetailSerializer,
    BookCreateUpdateSerializer,
    BookCopySerializer,
    BookCopyCreateSerializer,
    BookCopyUpdateSerializer,
    BookAcquisitionSerializer,
    BookAcquisitionCreateSerializer,
    BorrowingRuleSerializer,
    LibrarySettingsSerializer,
    LibrarianUserSerializer,
    BookLoanListSerializer,
    BookLoanDetailSerializer,
    BookIssueInputSerializer,
    BookReturnInputSerializer,
    BookRenewalInputSerializer,
    BookReservationSerializer,
    BookReservationCreateSerializer,
    LibraryFineSerializer,
    FinePaymentSerializer,
    FinePaymentInputSerializer,
    FineWaiverSerializer,
    FineWaiverInputSerializer,
    BookCopyIncidentSerializer,
    MarkLostDamagedInputSerializer,
    ResolveIncidentInputSerializer,
    StockVerificationListSerializer,
    StockVerificationDetailSerializer,
    StockVerificationItemSerializer,
    StockScanInputSerializer,
    LibraryNotificationSerializer,
    BorrowerEligibilitySerializer,
)

User = get_user_model()


# ==============================================================================
# Master Records ViewSets (Author, Publisher, Category)
# ==============================================================================

class AuthorViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrReadOnly]
    serializer_class = AuthorSerializer

    def get_queryset(self):
        search = self.request.query_params.get('search')
        return list_authors(search=search)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        author = create_author(
            name=serializer.validated_data['name'],
            biography=serializer.validated_data.get('biography', ''),
            request=request
        )
        return Response(AuthorSerializer(author).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        author = self.get_object()
        serializer = self.get_serializer(author, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        author = update_author(
            author=author,
            name=serializer.validated_data.get('name'),
            biography=serializer.validated_data.get('biography'),
            request=request
        )
        return Response(AuthorSerializer(author).data)


class PublisherViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrReadOnly]
    serializer_class = PublisherSerializer

    def get_queryset(self):
        search = self.request.query_params.get('search')
        return list_publishers(search=search)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        publisher = create_publisher(
            name=serializer.validated_data['name'],
            contact_email=serializer.validated_data.get('contact_email', ''),
            address=serializer.validated_data.get('address', ''),
            request=request
        )
        return Response(PublisherSerializer(publisher).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        publisher = self.get_object()
        serializer = self.get_serializer(publisher, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        publisher = update_publisher(
            publisher=publisher,
            name=serializer.validated_data.get('name'),
            contact_email=serializer.validated_data.get('contact_email'),
            address=serializer.validated_data.get('address'),
            request=request
        )
        return Response(PublisherSerializer(publisher).data)


class BookCategoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrReadOnly]
    serializer_class = BookCategorySerializer

    def get_queryset(self):
        search = self.request.query_params.get('search')
        return list_categories(search=search)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = create_book_category(
            name=serializer.validated_data['name'],
            code=serializer.validated_data['code'],
            description=serializer.validated_data.get('description', ''),
            request=request
        )
        return Response(BookCategorySerializer(category).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        category = self.get_object()
        serializer = self.get_serializer(category, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category = update_book_category(
            category=category,
            name=serializer.validated_data.get('name'),
            code=serializer.validated_data.get('code'),
            description=serializer.validated_data.get('description'),
            request=request
        )
        return Response(BookCategorySerializer(category).data)


# ==============================================================================
# Book Catalogue ViewSet
# ==============================================================================

class BookViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == 'list':
            return BookListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return BookCreateUpdateSerializer
        return BookDetailSerializer

    def get_queryset(self):
        params = self.request.query_params
        return list_books(
            search=params.get('search'),
            category_id=params.get('category'),
            author_id=params.get('author'),
            publisher_id=params.get('publisher'),
            is_archived=params.get('is_archived', 'false').lower() == 'true',
            available_only=params.get('available_only', 'false').lower() == 'true',
        )

    def get_object(self):
        return get_book_detail(self.kwargs['pk'])

    def create(self, request, *args, **kwargs):
        serializer = BookCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        book = create_book(
            title=data['title'],
            subtitle=data.get('subtitle', ''),
            isbn=data.get('isbn', ''),
            edition=data.get('edition', ''),
            publication_year=data.get('publication_year'),
            language=data.get('language', 'English'),
            description=data.get('description', ''),
            cover_image=request.FILES.get('cover_image'),
            author_ids=data.get('author_ids', []),
            publisher_id=data.get('publisher_id'),
            category_id=data.get('category_id'),
            subject=data.get('subject', ''),
            request=request
        )
        return Response(BookDetailSerializer(get_book_detail(book.id)).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        book = self.get_object()
        serializer = BookCreateUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        book = update_book(
            book=book,
            title=data.get('title'),
            subtitle=data.get('subtitle'),
            isbn=data.get('isbn'),
            edition=data.get('edition'),
            publication_year=data.get('publication_year'),
            language=data.get('language'),
            description=data.get('description'),
            cover_image=request.FILES.get('cover_image'),
            author_ids=data.get('author_ids'),
            publisher_id=data.get('publisher_id'),
            category_id=data.get('category_id'),
            subject=data.get('subject'),
            request=request
        )
        return Response(BookDetailSerializer(get_book_detail(book.id)).data)

    @action(detail=True, methods=['post'], url_path='archive')
    def archive(self, request, pk=None):
        book = self.get_object()
        book = archive_book(book=book, request=request)
        return Response({'detail': f"Book '{book.title}' archived successfully."})


# ==============================================================================
# Physical Copies ViewSet
# ==============================================================================

class BookCopyViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]
    serializer_class = BookCopySerializer

    def get_queryset(self):
        params = self.request.query_params
        return list_book_copies(
            book_id=params.get('book'),
            search=params.get('search'),
            status=params.get('status'),
            condition=params.get('condition'),
            shelf_location=params.get('shelf_location'),
            is_archived=params.get('is_archived', 'false').lower() == 'true',
        )

    def create(self, request, *args, **kwargs):
        serializer = BookCopyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        copy = create_book_copy(
            book_id=data['book_id'],
            accession_number=data.get('accession_number'),
            barcode=data.get('barcode'),
            purchase_price=data.get('purchase_price'),
            shelf_location=data.get('shelf_location', ''),
            condition=data.get('condition', CopyCondition.GOOD),
            acquisition_date=data.get('acquisition_date'),
            notes=data.get('notes', ''),
            request=request
        )
        return Response(BookCopySerializer(copy).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        copy = self.get_object()
        serializer = BookCopyUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        copy = update_book_copy(
            copy=copy,
            shelf_location=data.get('shelf_location'),
            condition=data.get('condition'),
            purchase_price=data.get('purchase_price'),
            notes=data.get('notes'),
            request=request
        )
        return Response(BookCopySerializer(copy).data)

    @action(detail=True, methods=['post'], url_path='archive')
    def archive(self, request, pk=None):
        copy = self.get_object()
        copy = archive_book_copy(copy=copy, request=request)
        return Response({'detail': f"Copy '{copy.accession_number}' archived successfully."})

    @action(detail=False, methods=['get'], url_path='lookup')
    def lookup(self, request):
        barcode = (request.query_params.get('barcode') or '').strip()
        accession = (request.query_params.get('accession') or '').strip()
        identifier = (request.query_params.get('identifier') or '').strip()

        search_val = identifier or barcode or accession
        if not search_val:
            return Response({'detail': "Please provide barcode or accession parameter."}, status=status.HTTP_400_BAD_REQUEST)

        copy = BookCopy.objects.select_related('book').filter(
            Q(barcode__iexact=search_val) | Q(accession_number__iexact=search_val)
        ).first()

        if not copy and barcode and accession and barcode != accession:
            copy = BookCopy.objects.select_related('book').filter(
                Q(barcode__iexact=barcode) | Q(accession_number__iexact=accession)
            ).first()

        if copy:
            return Response(BookCopySerializer(copy).data)

        return Response({'detail': f"No copy found with barcode or accession number '{search_val}'."}, status=status.HTTP_404_NOT_FOUND)


# ==============================================================================
# Acquisition ViewSet
# ==============================================================================

class BookAcquisitionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]
    serializer_class = BookAcquisitionSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        params = self.request.query_params
        return list_acquisitions(
            book_id=params.get('book'),
            search=params.get('search')
        )

    def create(self, request, *args, **kwargs):
        serializer = BookAcquisitionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        acquisition = create_book_acquisition(
            book_id=data['book_id'],
            quantity=data['quantity'],
            supplier_vendor=data['supplier_vendor'],
            acquisition_date=data.get('acquisition_date'),
            invoice_number=data.get('invoice_number', ''),
            total_amount=data.get('total_amount'),
            shelf_location=data.get('shelf_location', ''),
            notes=data.get('notes', ''),
            request=request
        )
        return Response(BookAcquisitionSerializer(acquisition).data, status=status.HTTP_201_CREATED)


# ==============================================================================
# Configuration & Librarian Designation ViewSets
# ==============================================================================

class BorrowingRuleViewSet(viewsets.ViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def list(self, request):
        rules = get_borrowing_rules()
        return Response(BorrowingRuleSerializer(rules, many=True).data)

    def update(self, request, pk=None):
        borrower_type = pk.upper()
        if borrower_type not in BorrowerType.values:
            return Response({'detail': f"Invalid borrower type '{borrower_type}'."}, status=status.HTTP_400_BAD_REQUEST)

        rule = update_borrowing_rule(
            borrower_type=borrower_type,
            borrowing_period_days=int(request.data.get('borrowing_period_days', 14)),
            max_active_books=int(request.data.get('max_active_books', 2)),
            max_renewals=int(request.data.get('max_renewals', 1)),
            renewal_duration_days=int(request.data.get('renewal_duration_days', 14)),
            reservation_eligibility=bool(request.data.get('reservation_eligibility', True)),
            fine_enabled=bool(request.data.get('fine_enabled', True)),
            fine_rate_per_day=Decimal(str(request.data.get('fine_rate_per_day', '2.00'))),
            grace_period_days=int(request.data.get('grace_period_days', 1)),
            max_fine_amount=Decimal(str(request.data.get('max_fine_amount', '200.00'))),
            request=request
        )
        return Response(BorrowingRuleSerializer(rule).data)


class LibrarySettingsView(APIView):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def get(self, request):
        settings = get_library_settings()
        return Response(LibrarySettingsSerializer(settings).data)

    def patch(self, request):
        settings = update_library_settings(
            default_collection_period_days=request.data.get('default_collection_period_days'),
            overdue_calculation_enabled=request.data.get('overdue_calculation_enabled'),
            allow_borrower_self_renew=request.data.get('allow_borrower_self_renew'),
            allow_borrower_reservation=request.data.get('allow_borrower_reservation'),
            request=request
        )
        return Response(LibrarySettingsSerializer(settings).data)


class LibrarianManagementViewSet(viewsets.ViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    @action(detail=False, methods=['get'], url_path='librarians')
    def list_librarians(self, request):
        from staff.models import Staff
        # Synchronize any active staff members assigned as Department=Library & Designation=Librarian
        lib_staff = Staff.objects.filter(is_active=True).filter(
            Q(department__name__icontains='Library') | Q(department__code__in=['LIB', 'LIBRARY', 'LIBRARY_DEPT']),
            Q(designation__name__icontains='Librarian') | Q(designation__code__in=['LIB', 'LIBRARIAN'])
        )
        for s in lib_staff:
            s.sync_librarian_role()

        search = request.query_params.get('search')
        qs = User.objects.filter(is_active=True).exclude(is_superuser=True)
        if search:
            term = search.strip()
            qs = qs.filter(Q(username__icontains=term) | Q(first_name__icontains=term) | Q(last_name__icontains=term) | Q(email__icontains=term))
        return Response(LibrarianUserSerializer(qs[:100], many=True).data)

    @action(detail=False, methods=['post'], url_path='designate')
    def designate(self, request):
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'detail': "user_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        user = designate_librarian(user_id=user_id, request=request)
        return Response(LibrarianUserSerializer(user).data)

    @action(detail=False, methods=['post'], url_path='revoke')
    def revoke(self, request):
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'detail': "user_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        user = remove_librarian(user_id=user_id, request=request)
        return Response(LibrarianUserSerializer(user).data)


# ==============================================================================
# Borrower Lookup & Eligibility API
# ==============================================================================

class BorrowerLookupView(APIView):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def get(self, request):
        borrower_type = request.query_params.get('borrower_type')
        query = request.query_params.get('query', '').strip()

        allowed_types = list(BorrowerType.values) + ['STAFF']
        if not borrower_type or borrower_type not in allowed_types:
            return Response({'detail': "Valid borrower_type is required (STUDENT, STAFF, TEACHER, OTHER_STAFF)."}, status=status.HTTP_400_BAD_REQUEST)

        results = []
        if borrower_type == BorrowerType.STUDENT:
            qs = Student.objects.annotate(
                full_name_annotated=Concat('first_name', Value(' '), 'last_name')
            ).all()
            if query:
                parts = query.split()
                name_q = (
                    Q(admission_number__icontains=query) |
                    Q(first_name__icontains=query) |
                    Q(last_name__icontains=query) |
                    Q(full_name_annotated__icontains=query)
                )
                if len(parts) > 1:
                    multi_q = Q()
                    for p in parts:
                        multi_q &= (
                            Q(first_name__icontains=p) |
                            Q(last_name__icontains=p) |
                            Q(admission_number__icontains=p)
                        )
                    name_q |= multi_q
                qs = qs.filter(name_q)

            for student in qs[:20]:
                eligibility = check_borrower_eligibility(
                    borrower_type=BorrowerType.STUDENT,
                    student_id=student.id
                )
                results.append({
                    'id': str(student.id),
                    'identifier': student.admission_number,
                    'name': f"{student.first_name} {student.last_name}".strip(),
                    'status': student.status,
                    'borrower_type': BorrowerType.STUDENT,
                    'eligibility': {
                        'is_eligible': eligibility['is_eligible'],
                        'reasons': eligibility['reasons'],
                        'active_loans_count': eligibility['active_loans_count'],
                        'max_active_books': eligibility['max_active_books'],
                        'borrowing_period_days': eligibility['borrowing_period_days'],
                    }
                })
        else:
            qs = Staff.objects.select_related('category').all()
            if borrower_type == BorrowerType.TEACHER:
                qs = qs.filter(category__is_teaching=True)
            elif borrower_type == BorrowerType.OTHER_STAFF:
                qs = qs.filter(category__is_teaching=False)

            if query:
                parts = query.split()
                staff_q = (
                    Q(employee_id__icontains=query) |
                    Q(full_name__icontains=query)
                )
                if len(parts) > 1:
                    multi_q = Q()
                    for p in parts:
                        multi_q &= (
                            Q(full_name__icontains=p) |
                            Q(employee_id__icontains=p)
                        )
                    staff_q |= multi_q
                qs = qs.filter(staff_q)

            for staff in qs[:20]:
                is_teaching = bool(staff.category and getattr(staff.category, 'is_teaching', False))
                actual_type = BorrowerType.TEACHER if is_teaching else BorrowerType.OTHER_STAFF
                eligibility = check_borrower_eligibility(
                    borrower_type=actual_type,
                    staff_id=staff.id
                )
                results.append({
                    'id': str(staff.id),
                    'identifier': staff.employee_id,
                    'name': staff.full_name,
                    'status': staff.employment_status,
                    'borrower_type': actual_type,
                    'eligibility': {
                        'is_eligible': eligibility['is_eligible'],
                        'reasons': eligibility['reasons'],
                        'active_loans_count': eligibility['active_loans_count'],
                        'max_active_books': eligibility['max_active_books'],
                        'borrowing_period_days': eligibility['borrowing_period_days'],
                    }
                })

        return Response(results)


# ==============================================================================
# Circulation ViewSets (Loans, Issue, Return, Renewal)
# ==============================================================================

class CirculationViewSet(viewsets.ViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    @action(detail=False, methods=['post'], url_path='issue')
    def issue(self, request):
        serializer = BookIssueInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        loan = issue_book(
            borrower_type=data['borrower_type'],
            student_id=data.get('student_id'),
            staff_id=data.get('staff_id'),
            copy_id=data.get('copy_id'),
            barcode=data.get('barcode'),
            accession_number=data.get('accession_number'),
            issued_by_user=request.user,
            custom_due_date=data.get('custom_due_date'),
            request=request
        )
        return Response(BookLoanDetailSerializer(loan).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='return')
    def process_return(self, request):
        serializer = BookReturnInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        loan = return_book(
            copy_id=data.get('copy_id'),
            barcode=data.get('barcode'),
            accession_number=data.get('accession_number'),
            loan_id=data.get('loan_id'),
            returned_by_user=request.user,
            return_condition=data.get('return_condition', ''),
            return_notes=data.get('return_notes', ''),
            request=request
        )
        return Response(BookLoanDetailSerializer(loan).data)

    @action(detail=False, methods=['post'], url_path='renew')
    def renew(self, request):
        serializer = BookRenewalInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        loan = renew_book(
            loan_id=data['loan_id'],
            renewed_by_user=request.user,
            request=request
        )
        return Response(BookLoanDetailSerializer(loan).data)


class BookLoanViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def get_serializer_class(self):
        if self.action == 'list':
            return BookLoanListSerializer
        return BookLoanDetailSerializer

    def get_queryset(self):
        params = self.request.query_params
        return list_loans(
            borrower_type=params.get('borrower_type'),
            student_id=params.get('student'),
            staff_id=params.get('staff'),
            book_id=params.get('book'),
            status=params.get('status'),
            search=params.get('search'),
            overdue_only=params.get('overdue_only', 'false').lower() == 'true',
        )

    def get_object(self):
        return get_loan_detail(self.kwargs['pk'])


# ==============================================================================
# Reservations ViewSet
# ==============================================================================

class BookReservationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]
    serializer_class = BookReservationSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        # Process expired reservations on demand to keep queue up-to-date
        process_expired_reservations()

        params = self.request.query_params
        return list_reservations(
            book_id=params.get('book'),
            borrower_type=params.get('borrower_type'),
            student_id=params.get('student'),
            staff_id=params.get('staff'),
            status=params.get('status'),
            search=params.get('search'),
        )

    def create(self, request, *args, **kwargs):
        serializer = BookReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        reservation = create_book_reservation(
            book_id=data['book_id'],
            borrower_type=data.get('borrower_type') or BorrowerType.STUDENT,
            student_id=data.get('student_id'),
            staff_id=data.get('staff_id'),
            notes=data.get('notes', ''),
            request=request
        )
        return Response(BookReservationSerializer(reservation).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        reservation = cancel_book_reservation(reservation_id=pk, request=request)
        return Response(BookReservationSerializer(reservation).data)


# ==============================================================================
# Overdue and Fines ViewSet
# ==============================================================================

class LibraryFineViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]
    serializer_class = LibraryFineSerializer

    def get_queryset(self):
        # Trigger on-demand overdue calculation
        calculate_overdue_fines()

        params = self.request.query_params
        return list_fines(
            borrower_type=params.get('borrower_type'),
            student_id=params.get('student'),
            staff_id=params.get('staff'),
            status=params.get('status'),
            search=params.get('search'),
            outstanding_only=params.get('outstanding_only', 'false').lower() == 'true',
        )

    @action(detail=False, methods=['post'], url_path='pay')
    def pay_fine(self, request):
        serializer = FinePaymentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = record_fine_payment(
            fine_id=data['fine_id'],
            amount=data['amount'],
            payment_method=data.get('payment_method', 'CASH'),
            reference_number=data.get('reference_number', ''),
            notes=data.get('notes', ''),
            recorded_by_user=request.user,
            request=request
        )
        return Response(FinePaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='waive')
    def waive_fine(self, request):
        serializer = FineWaiverInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        waiver = record_fine_waiver(
            fine_id=data['fine_id'],
            amount=data['amount'],
            reason=data['reason'],
            waived_by_user=request.user,
            request=request
        )
        return Response(FineWaiverSerializer(waiver).data, status=status.HTTP_201_CREATED)


# ==============================================================================
# Lost and Damaged Books ViewSet
# ==============================================================================

class BookCopyIncidentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]
    serializer_class = BookCopyIncidentSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        params = self.request.query_params
        return list_copy_incidents(
            copy_id=params.get('copy'),
            incident_type=params.get('incident_type'),
            is_resolved=params.get('is_resolved') if params.get('is_resolved') is None else params.get('is_resolved').lower() == 'true',
            search=params.get('search'),
        )

    @action(detail=False, methods=['post'], url_path='report')
    def report(self, request):
        serializer = MarkLostDamagedInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        incident = mark_copy_lost_or_damaged(
            copy_id=data['copy_id'],
            incident_type=data['incident_type'],
            reason=data.get('reason', ''),
            loan_id=data.get('loan_id'),
            student_id=data.get('student_id'),
            staff_id=data.get('staff_id'),
            replacement_or_compensation_details=data.get('replacement_or_compensation_details', ''),
            notes=data.get('notes', ''),
            recorded_by_user=request.user,
            request=request
        )
        return Response(BookCopyIncidentSerializer(incident).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='resolve')
    def resolve(self, request):
        serializer = ResolveIncidentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        incident = resolve_copy_incident(
            incident_id=data['incident_id'],
            resolution_type=data['resolution_type'],
            resolution_notes=data.get('resolution_notes', ''),
            restore_copy_to_available=data.get('restore_copy_to_available', False),
            resolved_by_user=request.user,
            request=request
        )
        return Response(BookCopyIncidentSerializer(incident).data)


# ==============================================================================
# Stock Verification ViewSet
# ==============================================================================

class StockVerificationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return StockVerificationDetailSerializer
        return StockVerificationListSerializer

    def get_queryset(self):
        params = self.request.query_params
        return list_stock_verifications(status=params.get('status'))

    def get_object(self):
        return get_stock_verification_detail(self.kwargs['pk'])

    def create(self, request, *args, **kwargs):
        session_name = request.data.get('session_name')
        if not session_name or not session_name.strip():
            return Response({'detail': "session_name is required."}, status=status.HTTP_400_BAD_REQUEST)

        verification = start_stock_verification(
            session_name=session_name.strip(),
            notes=request.data.get('notes', ''),
            created_by_user=request.user,
            request=request
        )
        return Response(StockVerificationDetailSerializer(verification).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='scan')
    def scan_item(self, request, pk=None):
        serializer = StockScanInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        item = scan_stock_verification_barcode(
            verification_id=pk,
            barcode=data['barcode'],
            notes=data.get('notes', ''),
            request=request
        )
        return Response(StockVerificationItemSerializer(item).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='finalize')
    def finalize_session(self, request, pk=None):
        verification = finalize_stock_verification(
            verification_id=pk,
            completed_by_user=request.user,
            request=request
        )
        return Response(StockVerificationDetailSerializer(verification).data)


# ==============================================================================
# Library Dashboard View
# ==============================================================================

class LibraryDashboardView(APIView):
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def get(self, request):
        metrics = get_library_dashboard_metrics()
        return Response({
            'total_titles': metrics['total_titles'],
            'total_copies': metrics['total_copies'],
            'available_copies': metrics['available_copies'],
            'issued_copies': metrics['issued_copies'],
            'reserved_copies': metrics['reserved_copies'],
            'lost_copies': metrics['lost_copies'],
            'damaged_copies': metrics['damaged_copies'],
            'overdue_loans_count': metrics['overdue_loans_count'],
            'outstanding_fines': str(metrics['outstanding_fines']),
            'total_fines_collected': str(metrics['total_fines_collected']),
            'total_fines_waived': str(metrics['total_fines_waived']),
            'pending_reservations_count': metrics['pending_reservations_count'],
            'ready_for_collection_count': metrics['ready_for_collection_count'],
            'recent_issues': BookLoanListSerializer(metrics['recent_issues'], many=True).data,
            'recent_returns': BookLoanListSerializer(metrics['recent_returns'], many=True).data,
            'overdue_loans': BookLoanListSerializer(metrics['overdue_loans'], many=True).data,
            'reservations_awaiting_pickup': BookReservationSerializer(metrics['reservations_awaiting_pickup'], many=True).data,
        })


# ==============================================================================
# Library Reports and CSV Exports
# ==============================================================================

class LibraryReportsView(APIView):
    """
    Searchable, filterable Library Reports with CSV Export for all 16 required reports.
    """
    permission_classes = [IsLibrarianOrSchoolAdmin]

    def get(self, request):
        report_type = request.query_params.get('report_type', 'catalogue')
        export_csv = request.query_params.get('export', 'false').lower() == 'true'

        if export_csv:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="library_report_{report_type}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
            writer = csv.writer(response)

            if report_type == 'catalogue':
                writer.writerow(['Title', 'Subtitle', 'ISBN', 'Edition', 'Language', 'Authors', 'Publisher', 'Category', 'Subject', 'Total Copies', 'Available'])
                for b in list_books():
                    authors_str = ", ".join([a.name for a in b.authors.all()])
                    writer.writerow([b.title, b.subtitle, b.isbn, b.edition, b.language, authors_str, str(b.publisher or ''), str(b.category or ''), b.subject, b.total_copies_count, b.available_copies_count])

            elif report_type == 'inventory':
                writer.writerow(['Accession No', 'Barcode', 'Book Title', 'ISBN', 'Shelf Location', 'Status', 'Condition', 'Purchase Price', 'Acquisition Date'])
                for c in list_book_copies():
                    writer.writerow([c.accession_number, c.barcode, c.book.title, c.book.isbn, c.shelf_location, c.status, c.condition, c.purchase_price or '', c.acquisition_date or ''])

            elif report_type == 'issued_books':
                writer.writerow(['Accession No', 'Book Title', 'Borrower Type', 'Borrower Name', 'Borrower ID', 'Issue Date', 'Due Date', 'Status'])
                for l in list_loans(status=LoanStatus.ACTIVE):
                    b_name = f"{l.student.first_name} {l.student.last_name}" if l.student else (l.staff.full_name if l.staff else '')
                    b_id = l.student.admission_number if l.student else (l.staff.employee_id if l.staff else '')
                    writer.writerow([l.book_copy.accession_number, l.book_copy.book.title, l.borrower_type, b_name, b_id, l.issue_date.strftime('%Y-%m-%d %H:%M'), l.due_date.strftime('%Y-%m-%d'), l.status])

            elif report_type == 'overdue_books':
                writer.writerow(['Accession No', 'Book Title', 'Borrower Type', 'Borrower Name', 'Borrower ID', 'Due Date', 'Days Overdue'])
                for l in list_loans(overdue_only=True):
                    b_name = f"{l.student.first_name} {l.student.last_name}" if l.student else (l.staff.full_name if l.staff else '')
                    b_id = l.student.admission_number if l.student else (l.staff.employee_id if l.staff else '')
                    days_overdue = (timezone.now().date() - l.due_date.date()).days
                    writer.writerow([l.book_copy.accession_number, l.book_copy.book.title, l.borrower_type, b_name, b_id, l.due_date.strftime('%Y-%m-%d'), days_overdue])

            elif report_type == 'reservations':
                writer.writerow(['Book Title', 'Borrower Type', 'Borrower Name', 'Borrower ID', 'Queue Position', 'Status', 'Reserved At', 'Deadline'])
                for r in list_reservations():
                    b_name = f"{r.student.first_name} {r.student.last_name}" if r.student else (r.staff.full_name if r.staff else '')
                    b_id = r.student.admission_number if r.student else (r.staff.employee_id if r.staff else '')
                    deadline = r.collection_deadline.strftime('%Y-%m-%d %H:%M') if r.collection_deadline else ''
                    writer.writerow([r.book.title, r.borrower_type, b_name, b_id, r.queue_position, r.status, r.reserved_at.strftime('%Y-%m-%d %H:%M'), deadline])

            elif report_type == 'fines':
                writer.writerow(['Loan ID', 'Book Title', 'Borrower Name', 'Borrower ID', 'Assessed Amount', 'Paid Amount', 'Waived Amount', 'Balance', 'Status'])
                for f in list_fines():
                    b_name = f"{f.student.first_name} {f.student.last_name}" if f.student else (f.staff.full_name if f.staff else '')
                    b_id = f.student.admission_number if f.student else (f.staff.employee_id if f.staff else '')
                    writer.writerow([str(f.loan_id), f.loan.book_copy.book.title, b_name, b_id, f.assessed_amount, f.paid_amount, f.waived_amount, f.balance_amount, f.status])

            elif report_type == 'lost_damaged':
                writer.writerow(['Accession No', 'Book Title', 'Incident Type', 'Responsible Borrower', 'Reported Date', 'Reason', 'Is Resolved', 'Resolution Type'])
                for inc in list_copy_incidents():
                    resp_name = f"{inc.responsible_student.first_name} {inc.responsible_student.last_name}" if inc.responsible_student else (inc.responsible_staff.full_name if inc.responsible_staff else '')
                    writer.writerow([inc.copy.accession_number, inc.copy.book.title, inc.incident_type, resp_name, inc.reported_date.strftime('%Y-%m-%d'), inc.reason, inc.is_resolved, inc.resolution_type])

            elif report_type == 'acquisitions':
                writer.writerow(['Book Title', 'Quantity', 'Supplier/Vendor', 'Invoice No', 'Total Amount', 'Acquisition Date', 'Notes'])
                for acq in list_acquisitions():
                    writer.writerow([acq.book.title, acq.quantity, acq.supplier_vendor, acq.invoice_number, acq.total_amount or '', acq.acquisition_date, acq.notes])

            else:
                writer.writerow(['Record Type', 'Detail'])
                writer.writerow([report_type, 'Report generated successfully.'])

            return response

        # Non-CSV JSON summary response
        return Response({
            'report_type': report_type,
            'generated_at': timezone.now().isoformat(),
            'detail': "CSV export available with ?export=true parameter."
        })


# ==============================================================================
# Borrower Self-Service Portal ViewSet
# ==============================================================================

class BorrowerSelfServiceViewSet(viewsets.ViewSet):
    """
    Endpoints for borrower self-service:
    Strictly isolated so Students and Staff can only view and manage their own records.
    """
    permission_classes = [IsAuthenticated]

    def _resolve_borrower(self, user):
        """Resolves whether current user is linked to a Student or Staff profile."""
        student = getattr(user, 'student_profile', None)
        if student:
            return BorrowerType.STUDENT, student, None

        staff = getattr(user, 'staff_profile', None)
        if staff:
            b_type = BorrowerType.TEACHER if (staff.category and staff.category.is_teaching) else BorrowerType.OTHER_STAFF
            return b_type, None, staff

        return None, None, None

    @action(detail=False, methods=['get'], url_path='my-profile')
    def my_profile(self, request):
        b_type, student, staff = self._resolve_borrower(request.user)
        if not b_type:
            return Response({'detail': "No Student or Staff borrower profile is linked to your user account."}, status=status.HTTP_404_NOT_FOUND)

        eligibility_raw = check_borrower_eligibility(
            borrower_type=b_type,
            student_id=student.id if student else None,
            staff_id=staff.id if staff else None
        )
        eligibility = {
            'is_eligible': eligibility_raw.get('is_eligible', False),
            'reasons': eligibility_raw.get('reasons', []),
            'active_loans_count': eligibility_raw.get('active_loans_count', 0),
            'max_active_books': eligibility_raw.get('max_active_books', 0),
            'borrowing_period_days': eligibility_raw.get('borrowing_period_days', 0),
        }
        settings = get_library_settings()

        return Response({
            'borrower_type': b_type,
            'borrower_id': str(student.id if student else staff.id),
            'identifier': student.admission_number if student else staff.employee_id,
            'name': f"{student.first_name} {student.last_name}".strip() if student else staff.full_name,
            'eligibility': eligibility,
            'settings': {
                'allow_self_renew': settings.allow_borrower_self_renew,
                'allow_reservation': settings.allow_borrower_reservation,
            }
        })

    @action(detail=False, methods=['get'], url_path='my-loans')
    def my_loans(self, request):
        b_type, student, staff = self._resolve_borrower(request.user)
        if not b_type:
            return Response([])

        loans = list_loans(
            borrower_type=b_type,
            student_id=student.id if student else None,
            staff_id=staff.id if staff else None
        )
        return Response(BookLoanListSerializer(loans, many=True).data)

    @action(detail=False, methods=['get'], url_path='my-reservations')
    def my_reservations(self, request):
        b_type, student, staff = self._resolve_borrower(request.user)
        if not b_type:
            return Response([])

        reservations = list_reservations(
            borrower_type=b_type,
            student_id=student.id if student else None,
            staff_id=staff.id if staff else None
        )
        return Response(BookReservationSerializer(reservations, many=True).data)

    @action(detail=False, methods=['get'], url_path='my-fines')
    def my_fines(self, request):
        b_type, student, staff = self._resolve_borrower(request.user)
        if not b_type:
            return Response([])

        fines = list_fines(
            borrower_type=b_type,
            student_id=student.id if student else None,
            staff_id=staff.id if staff else None
        )
        return Response(LibraryFineSerializer(fines, many=True).data)

    @action(detail=False, methods=['post'], url_path='renew-loan')
    def renew_loan(self, request):
        loan_id = request.data.get('loan_id')
        if not loan_id:
            return Response({'detail': "loan_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Enforce borrower ownership
        loan = BookLoan.objects.select_related('student', 'staff').get(id=loan_id)
        is_owner = (
            (loan.student and loan.student.user_id == request.user.id) or
            (loan.staff and loan.staff.user_id == request.user.id)
        )
        if not is_owner:
            return Response({'detail': "You are not authorized to renew this loan."}, status=status.HTTP_403_FORBIDDEN)

        settings = get_library_settings()
        if not settings.allow_borrower_self_renew:
            return Response({'detail': "Self-service renewals are currently disabled."}, status=status.HTTP_403_FORBIDDEN)

        loan = renew_book(loan_id=loan.id, renewed_by_user=request.user, request=request)
        return Response(BookLoanDetailSerializer(loan).data)

    @action(detail=False, methods=['post'], url_path='reserve-book')
    def reserve_book(self, request):
        book_id = request.data.get('book_id')
        if not book_id:
            return Response({'detail': "book_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        b_type, student, staff = self._resolve_borrower(request.user)
        if not b_type:
            return Response({'detail': "Borrower profile not found."}, status=status.HTTP_404_NOT_FOUND)

        settings = get_library_settings()
        if not settings.allow_borrower_reservation:
            return Response({'detail': "Self-service reservations are currently disabled."}, status=status.HTTP_403_FORBIDDEN)

        reservation = create_book_reservation(
            book_id=book_id,
            borrower_type=b_type,
            student_id=student.id if student else None,
            staff_id=staff.id if staff else None,
            notes=request.data.get('notes', ''),
            request=request
        )
        return Response(BookReservationSerializer(reservation).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='cancel-reservation')
    def cancel_reservation(self, request):
        reservation_id = request.data.get('reservation_id')
        if not reservation_id:
            return Response({'detail': "reservation_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        reservation = BookReservation.objects.select_related('student', 'staff').get(id=reservation_id)
        is_owner = (
            (reservation.student and reservation.student.user_id == request.user.id) or
            (reservation.staff and reservation.staff.user_id == request.user.id)
        )
        if not is_owner:
            return Response({'detail': "You are not authorized to cancel this reservation."}, status=status.HTTP_403_FORBIDDEN)

        reservation = cancel_book_reservation(reservation_id=reservation.id, request=request)
        return Response(BookReservationSerializer(reservation).data)

    @action(detail=False, methods=['get'], url_path='my-notifications')
    def my_notifications(self, request):
        unread_only = request.query_params.get('unread_only', 'false').lower() == 'true'
        notifs = list_user_notifications(user_id=request.user.id, unread_only=unread_only)
        return Response(LibraryNotificationSerializer(notifs[:50], many=True).data)

    @action(detail=False, methods=['post'], url_path='mark-notification-read')
    def mark_notification_read(self, request):
        notif_id = request.data.get('notification_id')
        if not notif_id:
            return Response({'detail': "notification_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        LibraryNotification.objects.filter(id=notif_id, user_id=request.user.id).update(is_read=True)
        return Response({'detail': "Notification marked as read."})
