from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    StaffCategoryViewSet,
    DepartmentViewSet,
    DesignationViewSet,
    StaffViewSet,
    StaffInvitationValidateView,
    StaffInvitationAcceptView,
    ClassTeacherAssignmentViewSet,
    SubjectTeacherAssignmentViewSet
)

app_name = 'staff'

router = DefaultRouter()
router.register(r'categories', StaffCategoryViewSet, basename='staff-category')
router.register(r'departments', DepartmentViewSet, basename='department')
router.register(r'designations', DesignationViewSet, basename='designation')
router.register(r'class-teachers', ClassTeacherAssignmentViewSet, basename='class-teacher')
router.register(r'subject-teachers', SubjectTeacherAssignmentViewSet, basename='subject-teacher')
router.register(r'members', StaffViewSet, basename='staff-member')

urlpatterns = [
    # Public invitation acceptance endpoints
    path('invitations/validate/', StaffInvitationValidateView.as_view(), name='invitation-validate'),
    path('invitations/accept/', StaffInvitationAcceptView.as_view(), name='invitation-accept'),

    path('', include(router.urls)),
]

