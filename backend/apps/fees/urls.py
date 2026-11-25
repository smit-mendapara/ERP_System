from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    FeeHeadViewSet,
    FeeStructureViewSet,
    StudentFeeLineOverrideViewSet,
    LedgerGenerateView,
    SchoolLedgerGenerateView,
    LedgerClassSummaryView,
    InvoiceViewSet,
    ConcessionRevokeView,
    PaymentViewSet,
    PaymentAttemptViewSet,
    ReceiptViewSet,
    FeeReportView,
    StudentStatementReportView,
    MockGatewayCallbackView,
    PaymentWebhookView,
)

app_name = 'fees'

router = DefaultRouter()
router.register(r'fee-heads', FeeHeadViewSet, basename='fee-head')
router.register(r'fee-structures', FeeStructureViewSet, basename='fee-structure')
router.register(r'student-fee-overrides', StudentFeeLineOverrideViewSet, basename='student-fee-override')
router.register(r'invoices', InvoiceViewSet, basename='invoice')
router.register(r'payments', PaymentViewSet, basename='payment')
router.register(r'payment-attempts', PaymentAttemptViewSet, basename='payment-attempt')
router.register(r'receipts', ReceiptViewSet, basename='receipt')

urlpatterns = [
    path('ledger/generate/', LedgerGenerateView.as_view(), name='ledger-generate'),
    path('ledger/generate-school/', SchoolLedgerGenerateView.as_view(), name='ledger-generate-school'),
    path('ledger/class-summary/', LedgerClassSummaryView.as_view(), name='ledger-class-summary'),
    path('concessions/<uuid:pk>/revoke/', ConcessionRevokeView.as_view(), name='concession-revoke'),
    path('reports/student-statement/<uuid:student_id>/', StudentStatementReportView.as_view(), name='report-student-statement'),
    path('reports/<str:report_type>/', FeeReportView.as_view(), name='fee-report'),
    path('mock-gateway/callback/', MockGatewayCallbackView.as_view(), name='mock-gateway-callback'),
    path('mock-gateway/callback', MockGatewayCallbackView.as_view(), name='mock-gateway-callback-noslash'),
    path('webhooks/payments/', PaymentWebhookView.as_view(), name='payment-webhook'),
    path('', include(router.urls)),
]
