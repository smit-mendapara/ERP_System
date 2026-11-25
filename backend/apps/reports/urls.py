from django.urls import path
from .views import (
    DashboardView,
    ReportsIndexView,
    Student360View,
    Student360ExportView,
    Class360View,
    Class360ExportView,
    AttendanceFeesCorrelationView,
    AttendanceFeesCorrelationExportView,
    PerformanceFeesCorrelationView,
    PerformanceFeesCorrelationExportView,
    TeacherActivitySummaryView,
    TeacherActivitySummaryExportView,
    AnnualReviewView,
    AnnualReviewExportView,
    ParentSummaryView,
    ParentSummaryExportView,
)

app_name = 'reports'

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('reports/', ReportsIndexView.as_view(), name='reports-index'),
    path('reports/student-360/', Student360View.as_view(), name='report-student-360'),
    path('reports/student-360/export/', Student360ExportView.as_view(), name='report-student-360-export'),
    path('reports/class-360/', Class360View.as_view(), name='report-class-360'),
    path('reports/class-360/export/', Class360ExportView.as_view(), name='report-class-360-export'),
    path('reports/attendance-fees-correlation/', AttendanceFeesCorrelationView.as_view(), name='report-attendance-fees-correlation'),
    path('reports/attendance-fees-correlation/export/', AttendanceFeesCorrelationExportView.as_view(), name='report-attendance-fees-correlation-export'),
    path('reports/performance-fees-correlation/', PerformanceFeesCorrelationView.as_view(), name='report-performance-fees-correlation'),
    path('reports/performance-fees-correlation/export/', PerformanceFeesCorrelationExportView.as_view(), name='report-performance-fees-correlation-export'),
    path('reports/teacher-activity-summary/', TeacherActivitySummaryView.as_view(), name='report-teacher-activity-summary'),
    path('reports/teacher-activity-summary/export/', TeacherActivitySummaryExportView.as_view(), name='report-teacher-activity-summary-export'),
    path('reports/annual-review/', AnnualReviewView.as_view(), name='report-annual-review'),
    path('reports/annual-review/export/', AnnualReviewExportView.as_view(), name='report-annual-review-export'),
    path('reports/parent-summary/', ParentSummaryView.as_view(), name='report-parent-summary'),
    path('reports/parent-summary/export/', ParentSummaryExportView.as_view(), name='report-parent-summary-export'),
]
