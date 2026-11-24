from django.urls import path
from .views import PortalNoticeViewSet

app_name = 'portal_notices'

urlpatterns = [
    path('', PortalNoticeViewSet.as_view({'get': 'list'}), name='portal-notice-list'),
    path('<uuid:pk>/', PortalNoticeViewSet.as_view({'get': 'retrieve'}), name='portal-notice-detail'),
]
