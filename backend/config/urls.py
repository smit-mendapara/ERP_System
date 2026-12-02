"""
Root URL configuration for School ERP project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from fees.views import MockGatewayPageView
from certificates.views import PublicVerificationView

# Version 1 API URLs
api_v1_patterns = [
    # OpenAPI Schema and Documentation
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Modular Domain endpoints
    path('auth/', include('accounts.urls', namespace='accounts')),
    path('school/', include('school_settings.urls', namespace='school_settings')),
    path('academics/', include('academics.urls', namespace='academics')),
    path('students/', include('students.urls', namespace='students')),
    path('guardians/', include('parents.urls', namespace='guardians')),
    path('staff/', include('staff.urls', namespace='staff')),
    path('attendance/', include('attendance.urls', namespace='attendance')),
    path('holidays/', include('holidays.urls', namespace='holidays')),
    path('leaves/', include('leaves.urls')),
    path('timetables/', include('timetables.urls')),
    path('activity-logs/', include('activity_logs.urls')),
    path('admissions/', include('admissions.urls')),
    path('promotions/', include('promotions.urls')),
    path('library/', include('library.urls', namespace='library')),
    path('certificates/', include('certificates.urls', namespace='certificates')),
    path('alumni/', include('alumni.urls', namespace='alumni')),
    path('notices/', include('notices.urls', namespace='notices')),
    path('portal/notices/', include('notices.portal_urls', namespace='portal-notices')),
    path('events/', include('events.urls', namespace='events')),
    path('calendar/', include('events.calendar_urls', namespace='calendar')),
    path('portal/events/', include('events.portal_urls', namespace='portal-events')),
    path('portal/fees/', include('fees.portal_urls', namespace='portal-fees')),
    path('portal/results/', include('exams.portal_urls', namespace='portal-results')),
    path('', include('reports.urls', namespace='reports')),
    path('', include('exams.urls', namespace='exams')),
    path('', include('fees.urls', namespace='fees')),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('mock-gateway/<str:order_id>/', MockGatewayPageView.as_view(), name='mock-gateway-page'),
    path('mock-gateway/<str:order_id>', MockGatewayPageView.as_view(), name='mock-gateway-page-noslash'),
    path('verify/<str:code>/', PublicVerificationView.as_view(), name='root-public-verify'),
    path('verify/<str:code>', PublicVerificationView.as_view(), name='root-public-verify-noslash'),
    path('api/v1/', include(api_v1_patterns)),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
