from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import NoticeViewSet, PortalNoticeViewSet

app_name = 'notices'

router = DefaultRouter()
router.register(r'', NoticeViewSet, basename='notice')

urlpatterns = [
    # Support portal notice endpoints under notices namespace as well
    path('portal/', PortalNoticeViewSet.as_view({'get': 'list'}), name='notice-portal-list'),
    path('portal/<uuid:pk>/', PortalNoticeViewSet.as_view({'get': 'retrieve'}), name='notice-portal-detail'),
    path('', include(router.urls)),
]
