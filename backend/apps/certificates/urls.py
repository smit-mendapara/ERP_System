from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CertificateTypeViewSet,
    CertificateTemplateViewSet,
    CertificateViewSet,
    CertificateRequestViewSet,
    PortalCertificateViewSet,
    PublicVerificationView,
)

app_name = 'certificates'

router = DefaultRouter()
router.register(r'types', CertificateTypeViewSet, basename='certificate-type')
router.register(r'templates', CertificateTemplateViewSet, basename='certificate-template')
router.register(r'register', CertificateViewSet, basename='certificate-register')
router.register(r'requests', CertificateRequestViewSet, basename='certificate-request')
router.register(r'portal', PortalCertificateViewSet, basename='certificate-portal')

urlpatterns = [
    path('verify/<str:code>/', PublicVerificationView.as_view(), name='public-verify'),
    path('', include(router.urls)),
]
