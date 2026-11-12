from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SchoolProfileView,
    WorkingDayListView,
    AdmissionNumberConfigView,
    RollNumberConfigView,
    EmployeeIDConfigView,
    CertificateTemplateViewSet
)

app_name = 'school_settings'

router = DefaultRouter()
router.register(r'certificate-templates', CertificateTemplateViewSet, basename='certificate-template')

urlpatterns = [
    path('profile/', SchoolProfileView.as_view(), name='school-profile'),
    path('working-days/', WorkingDayListView.as_view(), name='working-days-list'),
    path('admission-number-config/', AdmissionNumberConfigView.as_view(), name='admission-number-config'),
    path('roll-number-config/', RollNumberConfigView.as_view(), name='roll-number-config'),
    path('employee-id-config/', EmployeeIDConfigView.as_view(), name='employee-id-config'),
    path('', include(router.urls)),
]


