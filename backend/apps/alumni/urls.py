from rest_framework.routers import DefaultRouter
from .views import (
    PassingOutBatchViewSet,
    AlumniProfileViewSet,
    PortalAlumniViewSet,
)

app_name = 'alumni'

router = DefaultRouter()
router.register(r'batches', PassingOutBatchViewSet, basename='batch')
router.register(r'portal', PortalAlumniViewSet, basename='portal')
router.register(r'', AlumniProfileViewSet, basename='alumni')

urlpatterns = router.urls
