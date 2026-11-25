from django.urls import path
from .views import (
    PortalResultsListView,
    PortalResultDetailView,
    PortalResultDownloadView,
)

app_name = 'portal-results'

urlpatterns = [
    path('', PortalResultsListView.as_view(), name='portal-results-list'),
    path('<uuid:report_card_id>/', PortalResultDetailView.as_view(), name='portal-result-detail'),
    path('<uuid:report_card_id>/download/', PortalResultDownloadView.as_view(), name='portal-result-download'),
]
