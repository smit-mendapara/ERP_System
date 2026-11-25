from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.paginator import Paginator
from django.http import HttpResponse
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .dashboard_service import get_dashboard_for_user
from .permissions import IsDashboardUser, IsReportsIndexUser
from .report_services import (
    MAX_EXPORT_ROWS,
    build_annual_review,
    build_attendance_fees_correlation,
    build_class_360,
    build_parent_summary,
    build_performance_fees_correlation,
    build_student_360,
    build_teacher_activity_summary,
    compile_html_to_pdf,
    get_reports_index_for_user,
    log_report_export,
    rows_to_csv,
)


def _raise_drf(exc: DjangoValidationError):
    if hasattr(exc, 'message_dict'):
        raise DRFValidationError(exc.message_dict)
    raise DRFValidationError({'detail': exc.messages})


def _paginate(data: dict, query_params) -> dict:
    try:
        page_num = max(1, int(query_params.get('page', 1)))
    except (TypeError, ValueError):
        page_num = 1
    try:
        page_size = min(100, max(1, int(query_params.get('page_size', 20))))
    except (TypeError, ValueError):
        page_size = 20

    rows = data.get('rows', [])
    paginator = Paginator(rows, page_size)
    page_obj = paginator.get_page(page_num)
    return {
        **data,
        'rows': list(page_obj.object_list),
        'count': paginator.count,
        'page': page_obj.number,
        'page_size': page_size,
        'total_pages': paginator.num_pages,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
    }


def _export_response(*, request, report_key: str, data: dict, title: str, allow_pdf: bool = False):
    fmt = (request.query_params.get('format') or 'csv').lower()
    rows = data.get('rows', [])
    capped_rows = rows[:MAX_EXPORT_ROWS]
    filters = {k: v for k, v in request.query_params.items() if k != 'format'}

    if fmt == 'pdf' and allow_pdf:
        headers = list(capped_rows[0].keys()) if capped_rows else []
        th_html = ''.join(f"<th>{h.replace('_', ' ').title()}</th>" for h in headers)
        tr_html = ''.join(
            '<tr>' + ''.join(f"<td>{r.get(h, '')}</td>" for h in headers) + '</tr>'
            for r in capped_rows
        )
        html_str = (
            f"<html><head><style>@page{{size:A4 landscape;margin:12mm;}}"
            f"body{{font-family:Helvetica,Arial,sans-serif;font-size:10px;}}"
            f"table{{width:100%;border-collapse:collapse;margin-top:10px;}}"
            f"th,td{{border:1px solid #cbd5e1;padding:5px 6px;}}"
            f"th{{background:#1e293b;color:#fff;text-align:left;}}</style></head>"
            f"<body><h2>{title}</h2>"
            f"<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>"
            f"</body></html>"
        )
        pdf_bytes = compile_html_to_pdf(html_str)
        log_report_export(user=request.user, report_key=report_key, filters=filters, row_count=len(capped_rows), fmt='pdf')
        resp = HttpResponse(pdf_bytes, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="{report_key}.pdf"'
        return resp

    csv_text = rows_to_csv(capped_rows)
    log_report_export(user=request.user, report_key=report_key, filters=filters, row_count=len(capped_rows), fmt='csv')
    resp = HttpResponse(csv_text, content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="{report_key}.csv"'
    return resp


class DashboardView(APIView):
    permission_classes = [IsAuthenticated, IsDashboardUser]

    def get(self, request):
        return Response(get_dashboard_for_user(request.user))


class ReportsIndexView(APIView):
    permission_classes = [IsAuthenticated, IsReportsIndexUser]

    def get(self, request):
        return Response(get_reports_index_for_user(request.user))


class Student360View(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sid = request.query_params.get('student_id')
        if not sid:
            raise DRFValidationError({'student_id': 'student_id is required.'})
        try:
            data = build_student_360(user=request.user, student_id=sid, academic_year_id=request.query_params.get('academic_year'))
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(_paginate(data, request.query_params))


class _BaseExportView(APIView):
    permission_classes = [IsAuthenticated]

    def perform_content_negotiation(self, request, force=False):
        renderers = self.get_renderers()
        return (renderers[0], renderers[0].media_type)


class Student360ExportView(_BaseExportView):

    def get(self, request):
        sid = request.query_params.get('student_id')
        if not sid:
            raise DRFValidationError({'student_id': 'student_id is required.'})
        data = build_student_360(user=request.user, student_id=sid, academic_year_id=request.query_params.get('academic_year'))
        return _export_response(request=request, report_key='student-360', data=data, title='Student 360° Report', allow_pdf=True)


class Class360View(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cid = request.query_params.get('class_id')
        if not cid:
            raise DRFValidationError({'class_id': 'class_id is required.'})
        data = build_class_360(
            user=request.user,
            class_id=cid,
            section_id=request.query_params.get('section_id'),
            academic_year_id=request.query_params.get('academic_year'),
        )
        return Response(_paginate(data, request.query_params))


class Class360ExportView(_BaseExportView):

    def get(self, request):
        cid = request.query_params.get('class_id')
        if not cid:
            raise DRFValidationError({'class_id': 'class_id is required.'})
        data = build_class_360(
            user=request.user,
            class_id=cid,
            section_id=request.query_params.get('section_id'),
            academic_year_id=request.query_params.get('academic_year'),
        )
        return _export_response(request=request, report_key='class-360', data=data, title='Class 360° Report', allow_pdf=True)


class AttendanceFeesCorrelationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pct = float(request.query_params.get('attendance_threshold_pct', 75))
        min_out = int(request.query_params.get('min_outstanding_paise', 1))
        data = build_attendance_fees_correlation(
            user=request.user,
            academic_year_id=request.query_params.get('academic_year'),
            class_id=request.query_params.get('class_id'),
            attendance_threshold_pct=pct,
            min_outstanding_paise=min_out,
        )
        return Response(_paginate(data, request.query_params))


class AttendanceFeesCorrelationExportView(_BaseExportView):

    def get(self, request):
        pct = float(request.query_params.get('attendance_threshold_pct', 75))
        min_out = int(request.query_params.get('min_outstanding_paise', 1))
        data = build_attendance_fees_correlation(
            user=request.user,
            academic_year_id=request.query_params.get('academic_year'),
            class_id=request.query_params.get('class_id'),
            attendance_threshold_pct=pct,
            min_outstanding_paise=min_out,
        )
        return _export_response(request=request, report_key='attendance-fees-correlation', data=data, title='Attendance & Fees Correlation', allow_pdf=False)


class PerformanceFeesCorrelationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        min_out = int(request.query_params.get('min_outstanding_paise', 1))
        data = build_performance_fees_correlation(
            user=request.user,
            exam_id=request.query_params.get('exam_id'),
            class_id=request.query_params.get('class_id'),
            min_outstanding_paise=min_out,
            for_csv=False,
        )
        return Response(_paginate(data, request.query_params))


class PerformanceFeesCorrelationExportView(_BaseExportView):

    def get(self, request):
        min_out = int(request.query_params.get('min_outstanding_paise', 1))
        data = build_performance_fees_correlation(
            user=request.user,
            exam_id=request.query_params.get('exam_id'),
            class_id=request.query_params.get('class_id'),
            min_outstanding_paise=min_out,
            for_csv=True,
        )
        return _export_response(request=request, report_key='performance-fees-correlation', data=data, title='Performance & Fees Correlation (Sensitive)', allow_pdf=False)


class TeacherActivitySummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = build_teacher_activity_summary(
            user=request.user,
            academic_year_id=request.query_params.get('academic_year'),
            from_date=request.query_params.get('from_date'),
            to_date=request.query_params.get('to_date'),
        )
        return Response(_paginate(data, request.query_params))


class TeacherActivitySummaryExportView(_BaseExportView):

    def get(self, request):
        data = build_teacher_activity_summary(
            user=request.user,
            academic_year_id=request.query_params.get('academic_year'),
            from_date=request.query_params.get('from_date'),
            to_date=request.query_params.get('to_date'),
        )
        return _export_response(request=request, report_key='teacher-activity-summary', data=data, title='Teacher Activity Summary', allow_pdf=False)


class AnnualReviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = build_annual_review(user=request.user, academic_year_id=request.query_params.get('academic_year'))
        return Response(_paginate(data, request.query_params))


class AnnualReviewExportView(_BaseExportView):

    def get(self, request):
        data = build_annual_review(user=request.user, academic_year_id=request.query_params.get('academic_year'))
        return _export_response(request=request, report_key='annual-review', data=data, title='Annual Institutional Review', allow_pdf=True)


class ParentSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = build_parent_summary(user=request.user, parent_id=request.query_params.get('parent_id'))
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(_paginate(data, request.query_params))


class ParentSummaryExportView(_BaseExportView):

    def get(self, request):
        try:
            data = build_parent_summary(user=request.user, parent_id=request.query_params.get('parent_id'))
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return _export_response(request=request, report_key='parent-summary', data=data, title='Parent Summary Report', allow_pdf=True)
