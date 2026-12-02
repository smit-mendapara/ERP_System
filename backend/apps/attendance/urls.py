from django.urls import path
from .views import (
    ClassTeacherSectionsView,
    StudentAttendanceSheetView,
    StudentAttendanceBulkView,
    StudentAttendanceCorrectionView,
    StudentAttendanceSummaryView,
    StudentAttendanceReportView,
    StudentAttendanceExportCSVView,
    StaffAttendanceSheetView,
    StaffAttendanceBulkView,
    StaffAttendanceCorrectionView,
    StaffAttendanceSummaryView,
    StaffAttendanceReportView,
    StaffAttendanceExportCSVView,
)

app_name = 'attendance'

urlpatterns = [
    # Student Attendance
    path('my-sections/', ClassTeacherSectionsView.as_view(), name='class-teacher-sections'),
    path('students/sheet/', StudentAttendanceSheetView.as_view(), name='student-sheet'),
    path('students/bulk/', StudentAttendanceBulkView.as_view(), name='student-bulk'),
    path('students/<uuid:pk>/correct/', StudentAttendanceCorrectionView.as_view(), name='student-correct'),
    path('students/summary/', StudentAttendanceSummaryView.as_view(), name='student-summary'),
    path('students/report/', StudentAttendanceReportView.as_view(), name='student-report'),
    path('students/export-csv/', StudentAttendanceExportCSVView.as_view(), name='student-export-csv'),

    # Staff Attendance
    path('staff/sheet/', StaffAttendanceSheetView.as_view(), name='staff-sheet'),
    path('staff/bulk/', StaffAttendanceBulkView.as_view(), name='staff-bulk'),
    path('staff/<uuid:pk>/correct/', StaffAttendanceCorrectionView.as_view(), name='staff-correct'),
    path('staff/summary/', StaffAttendanceSummaryView.as_view(), name='staff-summary'),
    path('staff/report/', StaffAttendanceReportView.as_view(), name='staff-report'),
    path('staff/export-csv/', StaffAttendanceExportCSVView.as_view(), name='staff-export-csv'),
]

