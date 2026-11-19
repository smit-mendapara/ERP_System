from django.urls import path
from .views import ActivityLogListView, ActivityLogDetailView, ActivityLogExportView

app_name = 'activity_logs'

urlpatterns = [
    path('', ActivityLogListView.as_view(), name='activity-logs-list'),
    path('export/', ActivityLogExportView.as_view(), name='activity-logs-export'),
    path('<uuid:pk>/', ActivityLogDetailView.as_view(), name='activity-logs-detail'),
]
