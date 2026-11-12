from django.urls import path
from rest_framework.routers import DefaultRouter
from parents.views import (
    StudentGuardiansView,
    StudentGuardianRelationshipDetailView
)
from .views import StudentViewSet, StudentDocumentDownloadView

app_name = 'students'

router = DefaultRouter()
router.register('', StudentViewSet, basename='student')

urlpatterns = [
    # Confidential Documents
    path('<uuid:student_id>/documents/<uuid:document_id>/download/', StudentDocumentDownloadView.as_view(), name='student-document-download'),
    path('<uuid:student_id>/documents/<uuid:document_id>/', StudentDocumentDownloadView.as_view(), name='student-document-delete'),

    # Guardian Relationships
    path('<uuid:student_id>/guardians/', StudentGuardiansView.as_view(), name='student-guardians'),
    path('<uuid:student_id>/guardians/<uuid:guardian_id>/', StudentGuardianRelationshipDetailView.as_view(), name='student-guardian-detail'),
] + router.urls

