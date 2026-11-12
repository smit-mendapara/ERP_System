from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    HolidayCategoryViewSet,
    HolidayViewSet,
    HolidayCalendarView,
    CopyHolidaysPreviewView,
    CopyHolidaysConfirmView,
)

app_name = 'holidays'

router = DefaultRouter()
router.register('categories', HolidayCategoryViewSet, basename='holiday-category')
router.register('', HolidayViewSet, basename='holiday')

urlpatterns = [
    path('calendar/', HolidayCalendarView.as_view(), name='holiday-calendar'),
    path('copy-preview/', CopyHolidaysPreviewView.as_view(), name='copy-holidays-preview'),
    path('copy-confirm/', CopyHolidaysConfirmView.as_view(), name='copy-holidays-confirm'),
    path('', include(router.urls)),
]

