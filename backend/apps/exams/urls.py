from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ExamTypeViewSet,
    ExamViewSet,
    ExamScheduleViewSet,
    GradeSchemeViewSet,
    GradeSchemeEntryViewSet,
    ClassPublicationStatusView,
    ClassPublishView,
    ClassUnpublishView,
    AdminMarkDoneOnBehalfView,
    AdminRevertDoneOnBehalfView,
    AdminMarksGridView,
    AdminMarksSaveView,
    MarksMatrixView,
    AdminMarksImportView,
    AdminMarkCorrectView,
    AdminReportCardPreviewView,
    ExamReportView,
    StudentReportCardHistoryReportView,
    TeacherExamListView,
    TeacherMarksGridView,
    TeacherMarksSaveView,
    TeacherMarksImportView,
    TeacherSectionMarkDoneView,
    TeacherSectionRevertDoneView,
    TeacherClassResultsView,
)

app_name = 'exams'

router = DefaultRouter()
router.register(r'exam-types', ExamTypeViewSet, basename='exam-type')
router.register(r'exams', ExamViewSet, basename='exam')
router.register(r'grade-schemes', GradeSchemeViewSet, basename='grade-scheme')

urlpatterns = [
    path('exams/<uuid:exam_id>/schedules/', ExamScheduleViewSet.as_view({'get': 'list', 'post': 'create'}), name='exam-schedule-list'),
    path('exams/<uuid:exam_id>/schedules/<uuid:pk>/', ExamScheduleViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='exam-schedule-detail'),

    path('grade-schemes/<uuid:scheme_id>/entries/', GradeSchemeEntryViewSet.as_view({'get': 'list', 'post': 'create'}), name='grade-scheme-entry-list'),
    path('grade-schemes/<uuid:scheme_id>/entries/<uuid:pk>/', GradeSchemeEntryViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='grade-scheme-entry-detail'),

    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/publication-status/', ClassPublicationStatusView.as_view(), name='exam-class-publication-status'),
    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/publish/', ClassPublishView.as_view(), name='exam-class-publish'),
    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/unpublish/', ClassUnpublishView.as_view(), name='exam-class-unpublish'),

    path('exams/<uuid:exam_id>/sections/<uuid:section_id>/mark-done-on-behalf/', AdminMarkDoneOnBehalfView.as_view(), name='exam-section-mark-done-on-behalf'),
    path('exams/<uuid:exam_id>/sections/<uuid:section_id>/revert-done-on-behalf/', AdminRevertDoneOnBehalfView.as_view(), name='exam-section-revert-done-on-behalf'),

    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/subjects/<uuid:subject_id>/marks-grid/', AdminMarksGridView.as_view(), name='exam-marks-grid'),
    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/subjects/<uuid:subject_id>/marks/', AdminMarksSaveView.as_view(), name='exam-marks-save'),
    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/marks-matrix/', MarksMatrixView.as_view(), name='exam-marks-matrix'),
    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/subjects/<uuid:subject_id>/marks/import/', AdminMarksImportView.as_view(), name='exam-marks-import'),
    path('exams/<uuid:exam_id>/marks/<uuid:mark_id>/correct/', AdminMarkCorrectView.as_view(), name='exam-mark-correct'),

    path('exams/<uuid:exam_id>/classes/<uuid:class_id>/students/<uuid:student_id>/report-card/', AdminReportCardPreviewView.as_view(), name='exam-admin-report-card'),

    # 8 Exam Reports (explicit paths so they don't shadow fees/reports/<report_type>/)
    path('reports/student-report-card-history/<uuid:student_id>/', StudentReportCardHistoryReportView.as_view(), name='report-student-report-card-history'),
    path('reports/class-result-sheet/', ExamReportView.as_view(), {'report_type': 'class-result-sheet'}, name='report-class-result-sheet'),
    path('reports/detailed-class-result-sheet/', ExamReportView.as_view(), {'report_type': 'detailed-class-result-sheet'}, name='report-detailed-class-result-sheet'),
    path('reports/subject-performance/', ExamReportView.as_view(), {'report_type': 'subject-performance'}, name='report-subject-performance'),
    path('reports/subject-class-performance/', ExamReportView.as_view(), {'report_type': 'subject-class-performance'}, name='report-subject-class-performance'),
    path('reports/grade-distribution/', ExamReportView.as_view(), {'report_type': 'grade-distribution'}, name='report-grade-distribution'),
    path('reports/failed-students/', ExamReportView.as_view(), {'report_type': 'failed-students'}, name='report-failed-students'),
    path('reports/top-rankers/', ExamReportView.as_view(), {'report_type': 'top-rankers'}, name='report-top-rankers'),
    path('reports/publishing-log/', ExamReportView.as_view(), {'report_type': 'publishing-log'}, name='report-publishing-log'),
    path('reports/report-card-register/', ExamReportView.as_view(), {'report_type': 'report-card-register'}, name='report-report-card-register'),

    # Teacher endpoints
    path('teacher/exams/', TeacherExamListView.as_view(), name='teacher-exam-list'),
    path('teacher/exams/<uuid:exam_id>/classes/<uuid:class_id>/subjects/<uuid:subject_id>/marks-grid/', TeacherMarksGridView.as_view(), name='teacher-marks-grid'),
    path('teacher/exams/<uuid:exam_id>/classes/<uuid:class_id>/subjects/<uuid:subject_id>/marks/', TeacherMarksSaveView.as_view(), name='teacher-marks-save'),
    path('teacher/exams/<uuid:exam_id>/classes/<uuid:class_id>/subjects/<uuid:subject_id>/marks/import/', TeacherMarksImportView.as_view(), name='teacher-marks-import'),
    path('teacher/exams/<uuid:exam_id>/sections/<uuid:section_id>/mark-done/', TeacherSectionMarkDoneView.as_view(), name='teacher-section-mark-done'),
    path('teacher/exams/<uuid:exam_id>/sections/<uuid:section_id>/revert-done/', TeacherSectionRevertDoneView.as_view(), name='teacher-section-revert-done'),
    path('teacher/exams/<uuid:exam_id>/classes/<uuid:class_id>/results/', TeacherClassResultsView.as_view(), name='teacher-class-results'),

    path('', include(router.urls)),
]
