from rest_framework.routers import DefaultRouter
from .views import PortalFeeViewSet

app_name = 'portal-fees'

router = DefaultRouter()
router.register(r'', PortalFeeViewSet, basename='portal-fee')

urlpatterns = router.urls
