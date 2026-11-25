from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    FamilyViewSet,
    GuardianViewSet,
    RelationshipDirectView,
    StudentGuardiansView,
    StudentGuardianRelationshipDetailView,
    GuardianInvitationManagementView,
    GuardianInvitationValidateView,
    GuardianInvitationAcceptView,
)

app_name = 'parents'

router = DefaultRouter()
router.register('families', FamilyViewSet, basename='family')
router.register('members', GuardianViewSet, basename='guardian-member')
router.register('', FamilyViewSet, basename='family-root')

urlpatterns = [
    # Guardian portal invitations
    path('invitations/guardian/<uuid:guardian_id>/', GuardianInvitationManagementView.as_view(), name='guardian-invitation-manage'),
    path('invitations/validate/<str:token>/', GuardianInvitationValidateView.as_view(), name='guardian-invitation-validate'),
    path('invitations/accept/', GuardianInvitationAcceptView.as_view(), name='guardian-invitation-accept'),

    # Direct relationship access
    path('relationships/<uuid:relationship_id>/', RelationshipDirectView.as_view(), name='relationship-direct'),

    # Student-guardian relationships
    path('students/<uuid:student_id>/', StudentGuardiansView.as_view(), name='student-guardians'),
    path('students/<uuid:student_id>/<uuid:guardian_id>/', StudentGuardianRelationshipDetailView.as_view(), name='student-guardian-detail'),
] + router.urls
