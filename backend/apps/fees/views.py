import html
import json
import uuid
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import AcademicYear, AcademicClass
from school_settings.selectors import get_school_profile
from students.models import Student, StudentEnrolment

from .models import (
    FeeHead,
    FeeStructure,
    StudentFeeLineOverride,
    Invoice,
    InvoiceStatus,
    Concession,
    Payment,
    PaymentAttempt,
    Receipt,
)
from .pdf import compile_html_to_pdf, format_paise, render_student_statement_html
from .permissions import (
    IsFeeViewer,
    IsFeeStructureManager,
    IsAdminOrAccountant,
    IsFeeAdminOnly,
    IsReceiptViewer,
    IsParentPortalOnly,
)
from .providers import MockProvider, get_payment_provider
from .reports import (
    report_collection,
    report_outstanding,
    report_defaulters,
    report_concessions,
    report_waivers,
    report_invoices,
    report_receipts,
    report_payment_reconciliation,
    rows_to_csv,
)
from .serializers import (
    FeeHeadSerializer,
    FeeStructureSerializer,
    FeeStructureCreateSerializer,
    FeeStructureUpdateSerializer,
    StudentFeeLineOverrideSerializer,
    LedgerGenerateInputSerializer,
    InvoiceListSerializer,
    InvoiceDetailSerializer,
    InvoiceCancelInputSerializer,
    InvoiceLateFeeInputSerializer,
    InvoiceConcessionInputSerializer,
    ConcessionRevokeInputSerializer,
    InvoiceWaiverInputSerializer,
    ManualPaymentInputSerializer,
    ConfirmOnlinePaymentInputSerializer,
    PaymentSerializer,
    PaymentAttemptSerializer,
    ReceiptSerializer,
)
from .services import (
    create_fee_head,
    update_fee_head,
    delete_or_deactivate_fee_head,
    create_fee_structure,
    create_new_fee_structure_version,
    activate_fee_structure,
    delete_or_deactivate_fee_structure,
    upsert_student_fee_override,
    generate_ledger_for_class,
    generate_ledger_for_school,
    cancel_invoice,
    add_late_fee,
    apply_concession_to_invoice,
    revoke_concession,
    apply_waiver,
    record_manual_payment,
    initiate_online_payment,
    confirm_online_payment,
    fail_online_payment_attempt,
    process_payment_webhook,
)


def _raise_drf(exc: DjangoValidationError):
    if hasattr(exc, 'message_dict'):
        raise DRFValidationError(exc.message_dict)
    raise DRFValidationError({'detail': exc.messages[0] if hasattr(exc, 'messages') else str(exc)})


# ==============================================================================
# 1. Management ViewSets (Admin / Principal / Accountant)
# ==============================================================================

class FeeHeadViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsFeeStructureManager]
    serializer_class = FeeHeadSerializer
    queryset = FeeHead.objects.all()

    def create(self, request, *args, **kwargs):
        serializer = FeeHeadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            fh = create_fee_head(
                name=serializer.validated_data['name'],
                code=serializer.validated_data.get('code', ''),
                description=serializer.validated_data.get('description', ''),
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(FeeHeadSerializer(fh).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        fh = self.get_object()
        serializer = FeeHeadSerializer(fh, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            updated = update_fee_head(fee_head=fh, data=serializer.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(FeeHeadSerializer(updated).data)

    def destroy(self, request, *args, **kwargs):
        fh = self.get_object()
        try:
            res = delete_or_deactivate_fee_head(fee_head=fh, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        if res['action'] == 'deactivated':
            return Response({'detail': 'Referenced fee head deactivated instead of deleted.'}, status=status.HTTP_200_OK)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FeeStructureViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsFeeStructureManager]
    serializer_class = FeeStructureSerializer

    def get_queryset(self):
        qs = FeeStructure.objects.select_related('academic_year', 'class_obj__class_grade', 'created_by').prefetch_related('items__fee_head')
        ay = self.request.query_params.get('academic_year')
        if ay:
            qs = qs.filter(academic_year_id=ay)
        cls_id = self.request.query_params.get('class_id')
        if cls_id:
            qs = qs.filter(class_obj_id=cls_id)
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=(is_active.lower() in ('true', '1')))
        return qs

    def create(self, request, *args, **kwargs):
        serializer = FeeStructureCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        v = serializer.validated_data
        try:
            fs = create_fee_structure(
                academic_year=v['academic_year'],
                class_obj=v['class_obj'],
                notes=v.get('notes', ''),
                items_data=v['items'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(FeeStructureSerializer(fs).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        base_fs = self.get_object()
        serializer = FeeStructureUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        v = serializer.validated_data
        try:
            new_fs = create_new_fee_structure_version(
                base_structure=base_fs,
                notes=v.get('notes'),
                items_data=v['items'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(FeeStructureSerializer(new_fs).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, pk=None):
        fs = self.get_object()
        updated = activate_fee_structure(fee_structure=fs, user=request.user)
        return Response(FeeStructureSerializer(updated).data)

    def destroy(self, request, *args, **kwargs):
        fs = self.get_object()
        try:
            res = delete_or_deactivate_fee_structure(fee_structure=fs, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        if res['action'] == 'deactivated':
            return Response({'detail': 'Referenced fee structure deactivated to preserve invoice history.'}, status=status.HTTP_200_OK)
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentFeeLineOverrideViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsFeeStructureManager]
    serializer_class = StudentFeeLineOverrideSerializer

    def get_queryset(self):
        qs = StudentFeeLineOverride.objects.select_related('student', 'academic_year', 'fee_head', 'created_by')
        if self.request.query_params.get('student'):
            qs = qs.filter(student_id=self.request.query_params['student'])
        if self.request.query_params.get('academic_year'):
            qs = qs.filter(academic_year_id=self.request.query_params['academic_year'])
        return qs.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        serializer = StudentFeeLineOverrideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        v = serializer.validated_data
        try:
            ov = upsert_student_fee_override(
                student=v['student'],
                academic_year=v['academic_year'],
                fee_head=v['fee_head'],
                excluded=v.get('excluded', False),
                amount_paise_override=v.get('amount_paise_override'),
                reason=v['reason'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(StudentFeeLineOverrideSerializer(ov).data, status=status.HTTP_201_CREATED)


class LedgerGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrAccountant]

    def post(self, request):
        serializer = LedgerGenerateInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = generate_ledger_for_class(
                class_id=serializer.validated_data['class_id'],
                academic_year_id=serializer.validated_data['academic_year_id'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(result, status=status.HTTP_200_OK)


class SchoolLedgerGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrAccountant]

    def post(self, request):
        ay_id = request.data.get('academic_year_id')
        if not ay_id:
            raise DRFValidationError({'academic_year_id': 'academic_year_id is required.'})
        try:
            result = generate_ledger_for_school(academic_year_id=ay_id, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(result, status=status.HTTP_200_OK)


class LedgerClassSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsFeeViewer]

    def get(self, request):
        ay_id = request.query_params.get('academic_year_id')
        if ay_id:
            ay = get_object_or_404(AcademicYear, id=ay_id)
        else:
            ay = AcademicYear.objects.filter(is_active=True).first() or AcademicYear.objects.order_by('-start_date').first()
        if not ay:
            return Response({'academic_year': None, 'classes': []})

        classes = AcademicClass.objects.filter(academic_year=ay).select_related('class_grade').order_by('class_grade__display_order', 'class_grade__name')
        result = []
        for cls in classes:
            enrolments = StudentEnrolment.objects.filter(
                academic_year=ay, academic_class=cls, status=StudentEnrolment.EnrolmentStatus.ACTIVE
            )
            student_ids = list(enrolments.values_list('student_id', flat=True))
            active_fs = FeeStructure.objects.filter(academic_year=ay, class_obj=cls, is_active=True).first()
            inv_qs = Invoice.objects.filter(
                academic_year=ay, student_id__in=student_ids
            ).exclude(status=InvoiceStatus.CANCELLED).prefetch_related('payments', 'waivers')
            inv_count = inv_qs.count()
            total_billed = sum(int(i.total_paise) for i in inv_qs)
            total_outstanding = sum(i.outstanding_paise for i in inv_qs)

            result.append({
                'class_id': str(cls.id),
                'class_name': cls.class_grade.name,
                'total_students': len(student_ids),
                'has_fee_structure': bool(active_fs),
                'fee_structure_version': active_fs.version if active_fs else None,
                'invoices_generated_count': inv_count,
                'is_generated': inv_count > 0,
                'total_billed_paise': total_billed,
                'total_outstanding_paise': total_outstanding,
            })

        return Response({
            'academic_year': {'id': str(ay.id), 'name': ay.name},
            'classes': result,
        })


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsFeeViewer]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InvoiceDetailSerializer
        return InvoiceListSerializer

    def get_queryset(self):
        qs = Invoice.objects.select_related(
            'student', 'academic_year', 'fee_structure_version__class_obj__class_grade'
        ).prefetch_related('lines__fee_head', 'payments__receipt', 'waivers')
        p = self.request.query_params
        if p.get('student'):
            qs = qs.filter(student_id=p['student'])
        if p.get('academic_year'):
            qs = qs.filter(academic_year_id=p['academic_year'])
        if p.get('class_id'):
            qs = qs.filter(fee_structure_version__class_obj_id=p['class_id'])
        if p.get('due_from'):
            qs = qs.filter(due_date__gte=p['due_from'])
        if p.get('due_to'):
            qs = qs.filter(due_date__lte=p['due_to'])
        search = (p.get('search') or '').strip()
        if search:
            qs = qs.filter(
                Q(student__first_name__icontains=search)
                | Q(student__last_name__icontains=search)
                | Q(student__admission_number__icontains=search)
            )
        status_filter = (p.get('status') or '').strip().upper()
        if status_filter:
            matching_ids = [inv.id for inv in qs if inv.compute_effective_status() == status_filter]
            qs = qs.filter(id__in=matching_ids)
        return qs

    @action(detail=True, methods=['post'], url_path='cancel', permission_classes=[IsAuthenticated, IsFeeAdminOnly])
    def cancel(self, request, pk=None):
        inv = self.get_object()
        ser = InvoiceCancelInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            updated = cancel_invoice(invoice=inv, reason=ser.validated_data['reason'], user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(InvoiceDetailSerializer(updated).data)

    @action(detail=True, methods=['post'], url_path='late-fee', permission_classes=[IsAuthenticated, IsAdminOrAccountant])
    def late_fee(self, request, pk=None):
        inv = self.get_object()
        ser = InvoiceLateFeeInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            updated = add_late_fee(
                invoice=inv,
                amount_paise=ser.validated_data['amount_paise'],
                note=ser.validated_data.get('note', ''),
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(InvoiceDetailSerializer(updated).data)

    @action(detail=True, methods=['post'], url_path='concessions', permission_classes=[IsAuthenticated, IsFeeAdminOnly])
    def concessions(self, request, pk=None):
        inv = self.get_object()
        ser = InvoiceConcessionInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            conc = apply_concession_to_invoice(
                invoice=inv,
                fee_head=v.get('fee_head'),
                concession_type=v['type'],
                value=v.get('value', 0),
                reason=v['reason'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        inv.refresh_from_db()
        return Response({'concession_id': str(conc.id), 'invoice': InvoiceDetailSerializer(inv).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='waivers', permission_classes=[IsAuthenticated, IsFeeAdminOnly])
    def waivers(self, request, pk=None):
        inv = self.get_object()
        ser = InvoiceWaiverInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            waiver = apply_waiver(
                invoice=inv,
                amount_paise=v['amount_paise'],
                reason=v['reason'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        inv.refresh_from_db()
        return Response({'waiver_id': str(waiver.id), 'invoice': InvoiceDetailSerializer(inv).data}, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=['post'],
        url_path='payments/manual',
        permission_classes=[IsAuthenticated, IsAdminOrAccountant],
        parser_classes=[JSONParser, MultiPartParser, FormParser],
    )
    def manual_payment(self, request, pk=None):
        inv = self.get_object()
        ser = ManualPaymentInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            payment, receipt = record_manual_payment(
                invoice=inv,
                method=v['method'],
                reference=v.get('reference', ''),
                paid_at=v.get('paid_at'),
                note=v.get('note', ''),
                proof_file=v.get('proof_file'),
                user=request.user,
                supplied_amount_paise=v.get('amount_paise'),
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(
            {
                'payment': PaymentSerializer(payment).data,
                'receipt': ReceiptSerializer(receipt).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ConcessionRevokeView(APIView):
    permission_classes = [IsAuthenticated, IsFeeAdminOnly]

    def post(self, request, pk):
        conc = get_object_or_404(Concession, id=pk)
        ser = ConcessionRevokeInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            updated = revoke_concession(concession=conc, reason=ser.validated_data['reason'], user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({'id': str(updated.id), 'revoked_at': updated.revoked_at})


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsFeeViewer]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        qs = Payment.objects.select_related('student', 'invoice', 'receipt')
        if self.request.query_params.get('student'):
            qs = qs.filter(student_id=self.request.query_params['student'])
        if self.request.query_params.get('method'):
            qs = qs.filter(method=self.request.query_params['method'])
        return qs


class PaymentAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsFeeViewer]
    serializer_class = PaymentAttemptSerializer
    queryset = PaymentAttempt.objects.select_related('student', 'invoice', 'linked_payment')


class ReceiptViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsReceiptViewer]
    serializer_class = ReceiptSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Receipt.objects.select_related('payment__student', 'academic_year')
        guardian = getattr(user, 'guardian_profile', None)
        if guardian and not (user.is_superuser or user.groups.filter(name__in=['School Admin', 'Admin', 'Principal', 'Accountant']).exists()):
            if guardian.family_id:
                qs = qs.filter(payment__student__family_id=guardian.family_id)
            else:
                return qs.none()
        return qs

    @action(detail=True, methods=['get'], url_path='pdf')
    def pdf(self, request, pk=None):
        receipt = self.get_object()
        pdf_bytes = compile_html_to_pdf(receipt.rendered_html)
        resp = HttpResponse(pdf_bytes, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="{receipt.receipt_number}.pdf"'
        return resp


# ==============================================================================
# 2. Reports Views (Admin / Principal / Accountant)
# ==============================================================================

class FeeReportView(APIView):
    permission_classes = [IsAuthenticated, IsFeeViewer]

    REPORT_MAP = {
        'collection': report_collection,
        'outstanding': report_outstanding,
        'defaulters': report_defaulters,
        'concessions': report_concessions,
        'waivers': report_waivers,
        'invoices': report_invoices,
        'receipts': report_receipts,
        'payment-reconciliation': report_payment_reconciliation,
    }

    def get(self, request, report_type):
        handler = self.REPORT_MAP.get(report_type)
        if not handler:
            return Response({'detail': 'Unknown report type.'}, status=status.HTTP_404_NOT_FOUND)
        data = handler(request.query_params)
        if request.query_params.get('export') == 'csv':
            csv_text = rows_to_csv(data.get('rows', []))
            resp = HttpResponse(csv_text, content_type='text/csv')
            resp['Content-Disposition'] = f'attachment; filename="fee-{report_type}-report.csv"'
            return resp

        from django.core.paginator import Paginator
        try:
            page_num = max(1, int(request.query_params.get('page', 1)))
        except (TypeError, ValueError):
            page_num = 1
        try:
            page_size = min(100, max(1, int(request.query_params.get('page_size', 20))))
        except (TypeError, ValueError):
            page_size = 20

        rows = data.get('rows', [])
        paginator = Paginator(rows, page_size)
        page_obj = paginator.get_page(page_num)

        paginated_data = {
            **data,
            'rows': list(page_obj.object_list),
            'count': paginator.count,
            'page': page_obj.number,
            'page_size': page_size,
            'total_pages': paginator.num_pages,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
        }
        return Response(paginated_data)


class StudentStatementReportView(APIView):
    permission_classes = [IsAuthenticated, IsFeeViewer]

    def get(self, request, student_id):
        student = get_object_or_404(Student, id=student_id)
        ay_id = request.query_params.get('academic_year')
        ay = get_object_or_404(AcademicYear, id=ay_id) if ay_id else None
        qs = Invoice.objects.filter(student=student).prefetch_related('payments', 'waivers')
        if ay:
            qs = qs.filter(academic_year=ay)

        if request.query_params.get('format') == 'pdf':
            html_str = render_student_statement_html(student=student, academic_year=ay, invoices=list(qs))
            pdf_bytes = compile_html_to_pdf(html_str)
            resp = HttpResponse(pdf_bytes, content_type='application/pdf')
            resp['Content-Disposition'] = f'attachment; filename="statement-{student.admission_number}.pdf"'
            return resp

        if request.query_params.get('format') == 'html':
            html_str = render_student_statement_html(student=student, academic_year=ay, invoices=list(qs))
            return HttpResponse(html_str, content_type='text/html')

        return Response({
            'student': {'id': str(student.id), 'full_name': student.full_name, 'admission_number': student.admission_number},
            'invoices': InvoiceListSerializer(qs, many=True).data,
        })


# ==============================================================================
# 3. Parent-Only Portal Fee Views (Students Receive 403)
# ==============================================================================

class PortalFeeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Parent-only fee portal. Students receive 403 Forbidden on every endpoint.
    """
    permission_classes = [IsAuthenticated, IsParentPortalOnly]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return InvoiceDetailSerializer
        return InvoiceListSerializer

    def get_queryset(self):
        guardian = getattr(self.request.user, 'guardian_profile', None)
        if not guardian or not guardian.family_id:
            return Invoice.objects.none()
        qs = Invoice.objects.filter(
            student__family_id=guardian.family_id
        ).exclude(status=InvoiceStatus.CANCELLED).select_related(
            'student', 'academic_year', 'fee_structure_version__class_obj__class_grade'
        ).prefetch_related('lines__fee_head', 'payments__receipt', 'waivers')

        child_id = self.request.query_params.get('child_id')
        if child_id:
            qs = qs.filter(student_id=child_id)
        return qs

    @action(detail=True, methods=['get'], url_path='receipts')
    def receipts(self, request, pk=None):
        inv = self.get_object()
        recs = Receipt.objects.filter(payment__invoice=inv).select_related('payment__student', 'academic_year')
        return Response(ReceiptSerializer(recs, many=True).data)

    @action(detail=True, methods=['post'], url_path='pay-online')
    def pay_online(self, request, pk=None):
        inv = self.get_object()
        # Reject any attempt to supply a partial amount
        if 'amount_paise' in request.data or 'amount' in request.data:
            raise DRFValidationError({"amount_paise": "Partial or custom amounts are not allowed; full invoice outstanding is required."})
        try:
            res = initiate_online_payment(invoice=inv, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({
            'attempt_id': str(res['attempt'].id),
            'provider_order_id': res['provider_order_id'],
            'amount_paise': res['attempt'].amount_paise,
            'client_payload': res['client_payload'],
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='confirm-online')
    def confirm_online(self, request, pk=None):
        inv = self.get_object()
        ser = ConfirmOnlinePaymentInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        try:
            payment, receipt, _ = confirm_online_payment(
                invoice=inv,
                provider_order_id=v['provider_order_id'],
                provider_payment_id=v['provider_payment_id'],
                signature=v['signature'],
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({
            'payment': PaymentSerializer(payment).data,
            'receipt': ReceiptSerializer(receipt).data,
        }, status=status.HTTP_200_OK)


# ==============================================================================
# 4. Mock Gateway & Webhook Endpoints
# ==============================================================================

class MockGatewayPageView(APIView):
    """
    Server-rendered simulated payment gateway page at /mock-gateway/{order_id}.
    """
    permission_classes = [AllowAny]

    def get(self, request, order_id):
        attempt = get_object_or_404(
            PaymentAttempt.objects.select_related('invoice', 'student', 'invoice__academic_year'),
            provider_order_id=order_id,
        )
        school = get_school_profile()
        school_name = html.escape(school.name if school else "School ERP")
        amount_str = format_paise(attempt.amount_paise)
        student_name = html.escape(attempt.student.full_name)

        page_html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Simulated Payment Gateway — {school_name}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #f8fafc; margin: 0; padding: 32px 16px; color: #0f172a; }}
    .card {{ max-width: 460px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 24px; box-shadow: 0 4px 12px rgba(0,0,0,0.04); }}
    .banner {{ background: #fef3c7; border: 1px solid #f59e0b; color: #92400e; padding: 10px 12px; border-radius: 10px; font-size: 12px; font-weight: 600; margin-bottom: 18px; text-align: center; }}
    .amount {{ font-size: 28px; font-weight: 800; color: #4f46e5; margin: 12px 0; }}
    .meta {{ font-size: 13px; color: #475569; line-height: 1.7; background: #f8fafc; padding: 12px; border-radius: 10px; border: 1px solid #e2e8f0; }}
    .actions {{ display: flex; gap: 10px; margin-top: 20px; }}
    button {{ flex: 1; padding: 11px 14px; border-radius: 10px; border: none; font-weight: 600; font-size: 13px; cursor: pointer; }}
    .btn-success {{ background: #059669; color: #fff; }}
    .btn-fail {{ background: #e11d48; color: #fff; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="banner">Simulated Payment Gateway — Demo Only. No real money is charged.</div>
    <h2 style="margin:0 0 4px 0;">{school_name}</h2>
    <div class="amount">{amount_str}</div>
    <div class="meta">
      <div><strong>Order ID:</strong> <code>{html.escape(order_id)}</code></div>
      <div><strong>Student:</strong> {student_name} ({html.escape(attempt.student.admission_number)})</div>
      <div><strong>Invoice:</strong> Instalment #{attempt.invoice.instalment_sequence} ({html.escape(attempt.invoice.academic_year.name)})</div>
      <div><strong>Status:</strong> {html.escape(attempt.status)}</div>
    </div>
    <div class="actions">
      <form method="post" action="/api/v1/mock-gateway/callback/" style="flex:1;">
        <input type="hidden" name="provider_order_id" value="{html.escape(order_id)}" />
        <input type="hidden" name="outcome" value="success" />
        <button type="submit" class="btn-success" style="width:100%;">Simulate Success</button>
      </form>
      <form method="post" action="/api/v1/mock-gateway/callback/" style="flex:1;">
        <input type="hidden" name="provider_order_id" value="{html.escape(order_id)}" />
        <input type="hidden" name="outcome" value="failure" />
        <button type="submit" class="btn-fail" style="width:100%;">Simulate Failure</button>
      </form>
    </div>
  </div>
</body>
</html>"""
        return HttpResponse(page_html, content_type='text/html')


class MockGatewayCallbackView(APIView):
    """
    Handles Simulate Success / Simulate Failure button press from /mock-gateway/{order_id}.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        order_id = request.data.get('provider_order_id') or request.POST.get('provider_order_id')
        outcome = (request.data.get('outcome') or request.POST.get('outcome') or 'success').lower()
        attempt = get_object_or_404(PaymentAttempt, provider_order_id=order_id)

        if outcome == 'failure':
            fail_online_payment_attempt(
                provider_order_id=order_id,
                failure_reason="Simulated gateway payment failure",
            )
            return Response({'status': 'FAILED', 'provider_order_id': order_id}, status=status.HTTP_200_OK)

        provider = MockProvider()
        payment_id = f"mock_pay_{uuid.uuid4().hex[:16]}"
        signature = provider.compute_signature(order_id, payment_id)

        payment, receipt, _ = confirm_online_payment(
            invoice=attempt.invoice,
            provider_order_id=order_id,
            provider_payment_id=payment_id,
            signature=signature,
            user=attempt.created_by_user,
        )

        # Schedule asynchronous webhook delivery when requested outside test isolation
        if request.data.get('trigger_async_webhook'):
            webhook_url = request.build_absolute_uri('/api/v1/webhooks/payments/')
            provider.schedule_async_webhook(
                provider_order_id=order_id,
                provider_payment_id=payment_id,
                amount_paise=attempt.amount_paise,
                webhook_url=webhook_url,
            )

        return Response({
            'status': 'SUCCESS',
            'provider_order_id': order_id,
            'provider_payment_id': payment_id,
            'signature': signature,
            'receipt_number': receipt.receipt_number,
        }, status=status.HTTP_200_OK)


class PaymentWebhookView(APIView):
    """
    Provider-agnostic idempotent payment webhook receiver.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        raw_body = request.body or json.dumps(request.data).encode('utf-8')
        try:
            res = process_payment_webhook(headers=request.headers, raw_body=raw_body)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res, status=status.HTTP_200_OK)
