from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    PeriodStructureViewSet,
    PeriodViewSet,
    RoomViewSet,
    TimetableEntryViewSet,
    SectionScheduleView,
    MyScheduleView,
    ParentChildrenView,
    ChildScheduleView,
    BulkSaveTimetableAPIView,
    CopyTimetablePreviewAPIView,
    CopyTimetableConfirmAPIView,
)

router = DefaultRouter()
router.register(r'period-structures', PeriodStructureViewSet, basename='period-structure')
router.register(r'periods', PeriodViewSet, basename='period')
router.register(r'rooms', RoomViewSet, basename='room')
router.register(r'entries', TimetableEntryViewSet, basename='timetable-entry')

urlpatterns = [
    path('', include(router.urls)),
    path('section-schedule/', SectionScheduleView.as_view(), name='section-schedule'),
    path('my-schedule/', MyScheduleView.as_view(), name='my-schedule'),
    path('parent/children/', ParentChildrenView.as_view(), name='parent-children'),
    path('parent/child-schedule/', ChildScheduleView.as_view(), name='child-schedule'),
    path('bulk-save/', BulkSaveTimetableAPIView.as_view(), name='bulk-save'),
    path('copy-preview/', CopyTimetablePreviewAPIView.as_view(), name='copy-preview'),
    path('copy-confirm/', CopyTimetableConfirmAPIView.as_view(), name='copy-confirm'),
]

