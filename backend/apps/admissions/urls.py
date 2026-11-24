from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AdmissionDashboardView,
    AdmissionReportsView,
    AdmissionEnquiryViewSet,
    AdmissionApplicationViewSet,
    AdmissionDocumentUploadView,
    AdmissionDocumentVerifyView,
    AdmissionDocumentDownloadView,
    AdmissionAssessmentView,
    AdmissionAssessmentDetailView,
    ClassCapacityView,
    StudentInvitationManagementView,
    StudentInvitationValidateView,
    StudentInvitationAcceptView,
    PublicAdmissionOptionsView,
    PublicAdmissionEnquiryView,
    PublicAdmissionApplicationView,
)

router = DefaultRouter()
router.register(r'enquiries', AdmissionEnquiryViewSet, basename='admission-enquiry')
router.register(r'applications', AdmissionApplicationViewSet, basename='admission-application')

urlpatterns = [
    # Public endpoints (accessible without authentication)
    path('public/options/', PublicAdmissionOptionsView.as_view(), name='public-admission-options'),
    path('public/enquiries/', PublicAdmissionEnquiryView.as_view(), name='public-admission-enquiry'),
    path('public/applications/', PublicAdmissionApplicationView.as_view(), name='public-admission-application'),

    # Dashboard & Reports
    path('dashboard/', AdmissionDashboardView.as_view(), name='admissions-dashboard'),
    path('reports/', AdmissionReportsView.as_view(), name='admissions-reports'),

    # Class Capacity Management
    path('capacity/', ClassCapacityView.as_view(), name='class-capacity'),

    # Document management
    path('applications/<uuid:application_id>/documents/', AdmissionDocumentUploadView.as_view(), name='admission-document-upload'),
    path('documents/<uuid:pk>/verify/', AdmissionDocumentVerifyView.as_view(), name='admission-document-verify'),
    path('documents/<uuid:pk>/download/', AdmissionDocumentDownloadView.as_view(), name='admission-document-download'),

    # Assessment management
    path('applications/<uuid:application_id>/assessments/', AdmissionAssessmentView.as_view(), name='admission-assessment-schedule'),
    path('assessments/<uuid:pk>/', AdmissionAssessmentDetailView.as_view(), name='admission-assessment-detail'),

    # Student invitations
    path('invitations/student/<uuid:student_id>/', StudentInvitationManagementView.as_view(), name='student-invitation-manage'),
    path('invitations/validate/<str:token>/', StudentInvitationValidateView.as_view(), name='student-invitation-validate'),
    path('invitations/accept/', StudentInvitationAcceptView.as_view(), name='student-invitation-accept'),

    # ViewSet routes
    path('', include(router.urls)),
]
