from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    LeaveTypeViewSet,
    StaffLeaveAllocationViewSet,
    CalculateLeaveDaysView,
    StaffLeaveBalancesView,
    LeaveApplicationViewSet,
    LeaveDashboardMetricsView,
    LeaveExportCSVView,
)

router = DefaultRouter()
router.register(r'types', LeaveTypeViewSet, basename='leave-type')
router.register(r'allocations', StaffLeaveAllocationViewSet, basename='leave-allocation')
router.register(r'applications', LeaveApplicationViewSet, basename='leave-application')

urlpatterns = [
    path('calculate-days/', CalculateLeaveDaysView.as_view(), name='leave-calculate-days'),
    path('balances/', StaffLeaveBalancesView.as_view(), name='leave-balances'),
    path('dashboard-metrics/', LeaveDashboardMetricsView.as_view(), name='leave-dashboard-metrics'),
    path('export-csv/', LeaveExportCSVView.as_view(), name='leave-export-csv'),
    path('', include(router.urls)),
]

