from rest_framework.routers import DefaultRouter
from .views import PortalEventViewSet

app_name = 'portal-events'

router = DefaultRouter()
router.register(r'', PortalEventViewSet, basename='portal-event')

urlpatterns = router.urls
