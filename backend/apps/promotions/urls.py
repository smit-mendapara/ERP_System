from django.urls import path
from .views import (
    DestinationAcademicYearCreateAPIView,
    PromotionTransitionViewSet,
    StandaloneGraduateClassAPIView,
    PostPromotionChangeAPIView,
    RollNumberReshufflePreviewAPIView,
    RollNumberReshuffleConfirmAPIView,
    PromotionDecisionHistoryListAPIView,
    StudentPromotionHistoryAPIView,
)

app_name = 'promotions'

urlpatterns = [
    # Academic Year Creation for promotion transitions
    path('academic-years/', DestinationAcademicYearCreateAPIView.as_view(), name='destination-academic-year-create'),

    # Transition sessions
    path('transitions/', PromotionTransitionViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='transition-list-create'),
    path('transitions/<uuid:pk>/', PromotionTransitionViewSet.as_view({
        'get': 'retrieve'
    }), name='transition-detail'),
    path('transitions/<uuid:pk>/progress/', PromotionTransitionViewSet.as_view({
        'get': 'progress'
    }), name='transition-progress'),
    path('transitions/<uuid:pk>/decisions/', PromotionTransitionViewSet.as_view({
        'get': 'decisions'
    }), name='transition-decisions'),
    path('transitions/<uuid:pk>/save-decisions/', PromotionTransitionViewSet.as_view({
        'post': 'save_decisions'
    }), name='transition-save-decisions'),
    path('transitions/<uuid:pk>/preview-class/', PromotionTransitionViewSet.as_view({
        'post': 'preview_class'
    }), name='transition-preview-class'),
    path('transitions/<uuid:pk>/confirm-class/', PromotionTransitionViewSet.as_view({
        'post': 'confirm_class'
    }), name='transition-confirm-class'),
    path('transitions/<uuid:pk>/graduate-class/', PromotionTransitionViewSet.as_view({
        'post': 'graduate_class'
    }), name='transition-graduate-class'),
    path('graduate-class/', StandaloneGraduateClassAPIView.as_view(), name='standalone-graduate-class'),
    path('transitions/<uuid:pk>/preview-whole-school/', PromotionTransitionViewSet.as_view({
        'get': 'preview_whole_school',
        'post': 'preview_whole_school'
    }), name='transition-preview-whole-school'),
    path('transitions/<uuid:pk>/confirm-whole-school/', PromotionTransitionViewSet.as_view({
        'post': 'confirm_whole_school'
    }), name='transition-confirm-whole-school'),

    # Post-promotion decision changes
    path('decisions/<uuid:pk>/change/', PostPromotionChangeAPIView.as_view(), name='decision-change'),

    # Roll-number reshuffle preview & confirmation
    path('roll-numbers/preview/', RollNumberReshufflePreviewAPIView.as_view(), name='roll-numbers-preview'),
    path('roll-numbers/confirm/', RollNumberReshuffleConfirmAPIView.as_view(), name='roll-numbers-confirm'),

    # Promotion History
    path('history/', PromotionDecisionHistoryListAPIView.as_view(), name='history-list'),
    path('students/<uuid:student_id>/history/', StudentPromotionHistoryAPIView.as_view(), name='student-history'),
]
