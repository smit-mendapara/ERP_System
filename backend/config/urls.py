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
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include(api_v1_patterns)),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
