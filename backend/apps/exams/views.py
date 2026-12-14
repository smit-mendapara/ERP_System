from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError as DRFValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import AcademicClass, AcademicYear, Section, Subject
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment

from .models import (
    Exam,
    ExamSectionPublication,
    ExamStatus,
    ExamSubjectSchedule,
    ExamType,
    GradeScheme,
    GradeSchemeEntry,
    ReportCard,
    SectionPublicationStatus,
    StudentMark,
)
from .permissions import (
    IsExamAdminOnly,
    IsExamAdminOrReadPrincipal,
    IsExamViewer,
    IsResultPortalUser,
    IsTeacherPortal,
    is_parent_user,
    is_school_admin,
    is_student_user,
    is_teacher_user,
)
from .reports import (
    report_class_result_sheet,
    report_detailed_class_result_sheet,
    report_failed_students,
    report_grade_distribution,
    report_publishing_log,
    report_report_card_register,
    report_student_report_card_history,
    report_subject_class_performance,
    report_subject_performance,
    report_top_rankers,
    rows_to_csv,
)
from .serializers import (
    AdminMarkCorrectSerializer,
    ApplyToClassesSerializer,
    BulkMarksInputSerializer,
    ExamSerializer,
    ExamSubjectScheduleSerializer,
    ExamTypeSerializer,
    GradeSchemeEntrySerializer,
    GradeSchemeSerializer,
    GradeSchemeWriteSerializer,
    ReasonInputSerializer,
)
from .services import (
    activate_grade_scheme,
    admin_correct_mark,
    apply_exam_to_classes,
    cancel_exam,
    compile_html_to_pdf,
    compute_class_state,
    compute_section_results,
    create_exam,
    create_exam_type,
    create_grade_scheme,
    delete_or_deactivate_exam_type,
    get_marks_matrix,
    get_teacher_allowed_section_ids_for_subject,
    get_teacher_teaching_progress,
    import_marks_csv,
    mark_section_done,
    publish_class_exam,
    revert_section_done,
    save_marks_bulk,
    save_marks_matrix,
    unpublish_class_exam,
    update_exam,
    update_exam_type,
    update_grade_scheme_new_version,
    upsert_schedule,
)


def _raise_drf(exc: DjangoValidationError):
    if hasattr(exc, 'message_dict'):
        raise DRFValidationError(exc.message_dict)
    raise DRFValidationError({'detail': exc.messages})


# ==============================================================================
# 1. Admin / Principal Views
# ==============================================================================

class ExamTypeViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsExamAdminOrReadPrincipal]
    serializer_class = ExamTypeSerializer
    queryset = ExamType.objects.all()

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            et = create_exam_type(data=ser.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(et).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        ser = self.get_serializer(instance, data=request.data, partial=partial)
        ser.is_valid(raise_exception=True)
        try:
            et = update_exam_type(exam_type=instance, data=ser.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(et).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        deleted, updated = delete_or_deactivate_exam_type(exam_type=instance, user=request.user)
        if deleted:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'deactivated': True, 'exam_type': self.get_serializer(updated).data}, status=status.HTTP_200_OK)


class ExamViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsExamAdminOrReadPrincipal]
    serializer_class = ExamSerializer
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = Exam.objects.select_related('academic_year', 'exam_type', 'created_by')
        ay = self.request.query_params.get('academic_year')
        et = self.request.query_params.get('exam_type')
        st = self.request.query_params.get('status')
        if ay:
            qs = qs.filter(academic_year_id=ay)
        if et:
            qs = qs.filter(exam_type_id=et)
        if st:
            qs = qs.filter(status=st)
        return qs

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            exam = create_exam(data=ser.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(exam).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        ser = self.get_serializer(instance, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        try:
            exam = update_exam(exam=instance, data=ser.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(exam).data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsExamAdminOnly])
    def cancel(self, request, pk=None):
        exam = self.get_object()
        ser = ReasonInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            exam = cancel_exam(exam=exam, reason=ser.validated_data['reason'], user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(exam).data)

    @action(detail=True, methods=['post'], url_path='apply-to-classes', permission_classes=[IsAuthenticated, IsExamAdminOnly])
    def apply_to_classes(self, request, pk=None):
        exam = self.get_object()
        ser = ApplyToClassesSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            res = apply_exam_to_classes(
                exam=exam,
                class_ids=ser.validated_data['class_ids'],
                user=request.user,
                default_max=ser.validated_data.get('default_max', 100),
                default_pass=ser.validated_data.get('default_pass', 33),
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res)


class ExamScheduleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsExamAdminOrReadPrincipal]
    serializer_class = ExamSubjectScheduleSerializer

    def get_queryset(self):
        exam_id = self.kwargs['exam_id']
        qs = ExamSubjectSchedule.objects.filter(exam_id=exam_id).select_related('class_obj__class_grade', 'subject')
        class_id = self.request.query_params.get('class_id')
        if class_id:
            qs = qs.filter(class_obj_id=class_id)
        return qs

    def create(self, request, *args, **kwargs):
        exam = get_object_or_404(Exam, id=self.kwargs['exam_id'])
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            sch = upsert_schedule(exam=exam, data=ser.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(sch).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        ser = self.get_serializer(instance, data=request.data, partial=partial)
        ser.is_valid(raise_exception=True)
        try:
            sch = upsert_schedule(exam=instance.exam, data=ser.validated_data, user=request.user, schedule=instance)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(self.get_serializer(sch).data)


class GradeSchemeViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsExamAdminOrReadPrincipal]
    serializer_class = GradeSchemeSerializer
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = GradeScheme.objects.select_related('academic_year', 'class_obj__class_grade').prefetch_related('entries')
        ay = self.request.query_params.get('academic_year')
        cls_id = self.request.query_params.get('class_id')
        active = self.request.query_params.get('is_active')
        if ay:
            qs = qs.filter(academic_year_id=ay)
        if cls_id:
            qs = qs.filter(class_obj_id=cls_id)
        if active in ('true', '1'):
            qs = qs.filter(is_active=True)
        return qs

    def create(self, request, *args, **kwargs):
        ser = GradeSchemeWriteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        v = ser.validated_data
        ay = get_object_or_404(AcademicYear, id=v['academic_year'])
        cls_obj = get_object_or_404(AcademicClass, id=v['class_obj'])
        try:
            scheme = create_grade_scheme(
                academic_year=ay,
                class_obj=cls_obj,
                name=v['name'],
                entries=v.get('entries', []),
                show_grades=v.get('show_grades', True),
                show_percentage=v.get('show_percentage', True),
                user=request.user,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(GradeSchemeSerializer(scheme).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        ser = GradeSchemeWriteSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        try:
            new_scheme = update_grade_scheme_new_version(existing_scheme=instance, data=ser.validated_data, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(GradeSchemeSerializer(new_scheme).data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsExamAdminOnly])
    def activate(self, request, pk=None):
        scheme = self.get_object()
        scheme = activate_grade_scheme(scheme=scheme, user=request.user)
        return Response(GradeSchemeSerializer(scheme).data)


class GradeSchemeEntryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsExamAdminOrReadPrincipal]
    serializer_class = GradeSchemeEntrySerializer

    def get_queryset(self):
        return GradeSchemeEntry.objects.filter(grade_scheme_id=self.kwargs['scheme_id'])

    def perform_create(self, serializer):
        scheme = get_object_or_404(GradeScheme, id=self.kwargs['scheme_id'])
        serializer.save(grade_scheme=scheme)


class ClassPublicationStatusView(APIView):
    permission_classes = [IsAuthenticated, IsExamViewer]

    def get(self, request, exam_id, class_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        return Response(compute_class_state(exam, class_obj))


class ClassPublishView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]

    def post(self, request, exam_id, class_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        try:
            res = publish_class_exam(exam=exam, class_obj=class_obj, user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res)


class ClassUnpublishView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]

    def post(self, request, exam_id, class_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        ser = ReasonInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            res = unpublish_class_exam(exam=exam, class_obj=class_obj, user=request.user, reason=ser.validated_data['reason'])
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res)


class AdminMarkDoneOnBehalfView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]

    def post(self, request, exam_id, section_id):
        exam = get_object_or_404(Exam, id=exam_id)
        section = get_object_or_404(Section, id=section_id)
        ser = ReasonInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            pub = mark_section_done(exam=exam, section=section, user=request.user, on_behalf=True, reason=ser.validated_data['reason'])
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({'section_id': str(pub.section_id), 'status': pub.status})


class AdminRevertDoneOnBehalfView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]

    def post(self, request, exam_id, section_id):
        exam = get_object_or_404(Exam, id=exam_id)
        section = get_object_or_404(Section, id=section_id)
        ser = ReasonInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            pub = revert_section_done(exam=exam, section=section, user=request.user, on_behalf=True, reason=ser.validated_data['reason'])
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({'section_id': str(pub.section_id), 'status': pub.status})


def _build_marks_grid_response(*, exam: Exam, class_obj: AcademicClass, subject: Subject, allowed_section_ids=None):
    schedule = get_object_or_404(ExamSubjectSchedule, exam=exam, class_obj=class_obj, subject=subject)
    enr_qs = StudentEnrolment.objects.filter(
        academic_year=exam.academic_year,
        academic_class=class_obj,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE,
    ).select_related('student', 'section').order_by('section__name', 'roll_number', 'student__first_name')
    if allowed_section_ids is not None:
        enr_qs = enr_qs.filter(section_id__in=allowed_section_ids)

    enrolments = list(enr_qs)
    marks_map = {
        m.student_id: m
        for m in StudentMark.objects.filter(exam=exam, class_obj=class_obj, subject=subject)
    }
    pubs_map = {
        p.section_id: p.status
        for p in ExamSectionPublication.objects.filter(exam=exam, class_obj=class_obj)
    }

    rows = []
    for enr in enrolments:
        mark = marks_map.get(enr.student_id)
        rows.append({
            'mark_id': str(mark.id) if mark else None,
            'student_id': str(enr.student_id),
            'admission_number': enr.student.admission_number,
            'student_name': enr.student.full_name,
            'section_id': str(enr.section_id),
            'section_name': enr.section.name,
            'section_status': pubs_map.get(enr.section_id, SectionPublicationStatus.IN_PROGRESS),
            'roll_number': enr.roll_number or '',
            'is_absent': mark.is_absent if mark else False,
            'theory_marks_obtained': float(mark.theory_marks_obtained) if (mark and mark.theory_marks_obtained is not None) else None,
            'practical_marks_obtained': float(mark.practical_marks_obtained) if (mark and mark.practical_marks_obtained is not None) else None,
        })
    return {
        'schedule': ExamSubjectScheduleSerializer(schedule).data,
        'rows': rows,
    }


class AdminMarksGridView(APIView):
    permission_classes = [IsAuthenticated, IsExamViewer]

    def get(self, request, exam_id, class_id, subject_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        subject = get_object_or_404(Subject, id=subject_id)
        return Response(_build_marks_grid_response(exam=exam, class_obj=class_obj, subject=subject))


class AdminMarksSaveView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]

    def post(self, request, exam_id, class_id, subject_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        subject = get_object_or_404(Subject, id=subject_id)
        ser = BulkMarksInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            res = save_marks_bulk(exam=exam, class_obj=class_obj, subject=subject, rows=ser.validated_data['rows'], user=request.user, is_admin=True)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res)


class MarksMatrixView(APIView):
    permission_classes = [IsAuthenticated]

    def _check_access(self, user):
        if is_school_admin(user):
            return True
        if is_teacher_user(user):
            return False
        raise PermissionDenied('Only school admins or teachers can access the marks matrix.')

    def get(self, request, exam_id, class_id):
        is_admin = self._check_access(request.user)
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        section_id = request.query_params.get('section_id') or None
        data = get_marks_matrix(
            exam=exam,
            class_obj=class_obj,
            user=request.user,
            is_admin=is_admin,
            section_id=section_id,
        )
        return Response(data)

    def post(self, request, exam_id, class_id):
        is_admin = self._check_access(request.user)
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        entries = request.data.get('entries')
        if not isinstance(entries, list):
            raise DRFValidationError({'entries': 'Must be a list of mark entries.'})
        try:
            res = save_marks_matrix(
                exam=exam,
                class_obj=class_obj,
                entries=entries,
                user=request.user,
                is_admin=is_admin,
            )
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res)


class AdminMarksImportView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, exam_id, class_id, subject_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        subject = get_object_or_404(Subject, id=subject_id)
        csv_file = request.FILES.get('file')
        if not csv_file:
            raise DRFValidationError({'file': 'CSV file is required.'})
        try:
            res = import_marks_csv(exam=exam, class_obj=class_obj, subject=subject, csv_file=csv_file, user=request.user, is_admin=True)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        status_code = status.HTTP_400_BAD_REQUEST if res.get('error_count', 0) > 0 else status.HTTP_200_OK
        return Response(res, status=status_code)


class AdminMarkCorrectView(APIView):
    permission_classes = [IsAuthenticated, IsExamAdminOnly]

    def post(self, request, exam_id, mark_id):
        exam = get_object_or_404(Exam, id=exam_id)
        mark = get_object_or_404(StudentMark, id=mark_id, exam=exam)
        ser = AdminMarkCorrectSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            updated = admin_correct_mark(exam=exam, mark=mark, data=ser.validated_data, reason=ser.validated_data['reason'], user=request.user)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({
            'id': str(updated.id),
            'is_absent': updated.is_absent,
            'theory_marks_obtained': float(updated.theory_marks_obtained) if updated.theory_marks_obtained is not None else None,
            'practical_marks_obtained': float(updated.practical_marks_obtained) if updated.practical_marks_obtained is not None else None,
        })


class AdminReportCardPreviewView(APIView):
    permission_classes = [IsAuthenticated, IsExamViewer]

    def get(self, request, exam_id, class_id, student_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        student = get_object_or_404(Student, id=student_id)
        enr = get_object_or_404(StudentEnrolment, student=student, academic_year=exam.academic_year, academic_class=class_obj)

        card = ReportCard.objects.filter(exam=exam, student=student).first()
        if card:
            html_str = card.rendered_html
        else:
            from .services import render_report_card_html
            results = compute_section_results(exam=exam, section=enr.section)
            row = next((r for r in results if r['student'].id == student.id), None)
            if not row:
                raise Http404('Student result not found.')
            html_str = render_report_card_html(exam=exam, section=enr.section, result_row=row)

        if request.query_params.get('format') == 'pdf':
            pdf_bytes = compile_html_to_pdf(html_str)
            resp = HttpResponse(pdf_bytes, content_type='application/pdf')
            resp['Content-Disposition'] = f'attachment; filename="report-card-{student.admission_number}.pdf"'
            return resp

        return Response({'student_id': str(student.id), 'exam_id': str(exam.id), 'html': html_str})


def _paginate_rows(data: dict, query_params) -> dict:
    from django.core.paginator import Paginator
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


class ExamReportView(APIView):
    permission_classes = [IsAuthenticated, IsExamViewer]

    REPORT_MAP = {
        'class-result-sheet': report_class_result_sheet,
        'detailed-class-result-sheet': report_detailed_class_result_sheet,
        'subject-performance': report_subject_performance,
        'subject-class-performance': report_subject_class_performance,
        'grade-distribution': report_grade_distribution,
        'failed-students': report_failed_students,
        'top-rankers': report_top_rankers,
        'publishing-log': report_publishing_log,
        'report-card-register': report_report_card_register,
    }

    def get(self, request, report_type):
        handler = self.REPORT_MAP.get(report_type)
        if not handler:
            raise Http404('Unknown exam report.')
        try:
            data = handler(request.query_params)
        except DjangoValidationError as exc:
            _raise_drf(exc)

        export_rows = data.get('rows', [])
        if report_type == 'class-result-sheet' and request.query_params.get('export') in ('csv', 'pdf'):
            excluded_cols = {'student_id', 'admission_number'}
            export_rows = [{k: v for k, v in r.items() if k not in excluded_cols} for r in export_rows]

        if request.query_params.get('export') == 'csv':
            csv_text = rows_to_csv(export_rows)
            resp = HttpResponse(csv_text, content_type='text/csv')
            resp['Content-Disposition'] = f'attachment; filename="exam-{report_type}.csv"'
            return resp

        if request.query_params.get('export') == 'pdf' and report_type in (
            'class-result-sheet',
            'detailed-class-result-sheet',
            'subject-class-performance',
            'report-card-register',
        ):
            rows = export_rows
            headers = list(rows[0].keys()) if rows else []
            th_html = ''.join(f"<th>{h.replace('_', ' ').title()}</th>" for h in headers)
            tr_html = ''.join(
                '<tr>' + ''.join(f"<td>{r.get(h, '')}</td>" for h in headers) + '</tr>'
                for r in rows
            )
            subtitle = ''
            if report_type == 'subject-class-performance' and data.get('subject_name'):
                s = data.get('summary', {})
                subtitle = f"<p style='font-size:10px;color:#475569;'>{data.get('class_name', '')} — {data.get('subject_name', '')} | Avg: {s.get('average_marks', 0)} | Highest: {s.get('highest_marks', 0)} | Lowest: {s.get('lowest_marks', 0)} | Pass %: {s.get('pass_percentage', 0)}% | Absent: {s.get('absent', 0)}</p>"
            html_str = f"""<html><head><style>@page{{size:A4 landscape;margin:10mm;}}body{{font-family:Helvetica,Arial,sans-serif;font-size:9px;}}table{{width:100%;border-collapse:collapse;}}th,td{{border:1px solid #cbd5e1;padding:3px 5px;}}th{{background:#1e293b;color:#fff;}}</style></head><body><h2>{report_type.replace('-', ' ').title()} — {data.get('exam_name', '')}</h2>{subtitle}<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></body></html>"""
            pdf_bytes = compile_html_to_pdf(html_str)
            resp = HttpResponse(pdf_bytes, content_type='application/pdf')
            resp['Content-Disposition'] = f'attachment; filename="exam-{report_type}.pdf"'
            return resp

        return Response(_paginate_rows(data, request.query_params))


class StudentReportCardHistoryReportView(APIView):
    permission_classes = [IsAuthenticated, IsExamViewer]

    def get(self, request, student_id):
        data = report_student_report_card_history(student_id)
        if request.query_params.get('export') == 'csv':
            csv_text = rows_to_csv(data.get('rows', []))
            resp = HttpResponse(csv_text, content_type='text/csv')
            resp['Content-Disposition'] = f'attachment; filename="student-report-card-history.csv"'
            return resp
        return Response(_paginate_rows(data, request.query_params))


# ==============================================================================
# 2. Teacher Views
# ==============================================================================

class TeacherExamListView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]

    def get(self, request):
        staff = getattr(request.user, 'staff_profile', None)
        if not staff:
            return Response([])

        ct_assigns = list(
            ClassTeacherAssignment.objects.filter(teacher=staff).select_related('section__academic_class__class_grade', 'academic_year')
        )
        st_assigns = list(
            SubjectTeacherAssignment.objects.filter(teacher=staff).select_related('academic_class__class_grade', 'section', 'subject', 'academic_year')
        )
        year_ids = {a.academic_year_id for a in ct_assigns} | {a.academic_year_id for a in st_assigns}
        exams = Exam.objects.filter(academic_year_id__in=year_ids).exclude(status=ExamStatus.CANCELLED).select_related('academic_year', 'exam_type')

        payload = []
        for exam in exams:
            ct_sections = [a for a in ct_assigns if a.academic_year_id == exam.academic_year_id]
            st_items = [a for a in st_assigns if a.academic_year_id == exam.academic_year_id]
            ct_class_ids = {a.section.academic_class_id for a in ct_sections}
            st_class_ids = {a.academic_class_id for a in st_items}
            all_class_ids = ct_class_ids | st_class_ids

            schedules = ExamSubjectSchedule.objects.filter(exam=exam, class_obj_id__in=all_class_ids).select_related('class_obj__class_grade', 'subject')
            allowed_subjects = []
            for sch in schedules:
                is_ct = sch.class_obj_id in ct_class_ids
                is_st = any(a.academic_class_id == sch.class_obj_id and a.subject_id == sch.subject_id for a in st_items)
                if is_ct or is_st:
                    allowed_subjects.append({
                        'class_id': str(sch.class_obj_id),
                        'class_name': sch.class_obj.class_grade.name,
                        'subject_id': str(sch.subject_id),
                        'subject_name': sch.subject.name,
                        'subject_code': sch.subject.code,
                        'is_class_teacher': is_ct,
                    })

            if not allowed_subjects and not ct_sections:
                continue

            pubs = {
                p.section_id: p.status
                for p in ExamSectionPublication.objects.filter(exam=exam, section_id__in=[a.section_id for a in ct_sections])
            }
            my_sections = [
                {
                    'section_id': str(a.section_id),
                    'section_name': a.section.name,
                    'class_id': str(a.section.academic_class_id),
                    'class_name': a.section.academic_class.class_grade.name,
                    'status': pubs.get(a.section_id, SectionPublicationStatus.IN_PROGRESS),
                }
                for a in ct_sections
            ]

            payload.append({
                'id': str(exam.id),
                'name': exam.name,
                'academic_year': str(exam.academic_year_id),
                'academic_year_name': exam.academic_year.name,
                'exam_type_name': exam.exam_type.name,
                'start_date': exam.start_date,
                'end_date': exam.end_date,
                'status': exam.status,
                'subjects': allowed_subjects,
                'class_teacher_sections': my_sections,
                'teaching_progress': get_teacher_teaching_progress(exam=exam, staff=staff),
            })

        return Response(payload)


class TeacherMarksGridView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]

    def get(self, request, exam_id, class_id, subject_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        subject = get_object_or_404(Subject, id=subject_id)
        allowed_sec_ids, _ = get_teacher_allowed_section_ids_for_subject(
            user=request.user, academic_year=exam.academic_year, class_obj=class_obj, subject=subject
        )
        if not allowed_sec_ids:
            raise PermissionDenied('You are not assigned to this class/subject.')
        return Response(_build_marks_grid_response(exam=exam, class_obj=class_obj, subject=subject, allowed_section_ids=allowed_sec_ids))


class TeacherMarksSaveView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]

    def post(self, request, exam_id, class_id, subject_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        subject = get_object_or_404(Subject, id=subject_id)
        allowed_sec_ids, _ = get_teacher_allowed_section_ids_for_subject(
            user=request.user, academic_year=exam.academic_year, class_obj=class_obj, subject=subject
        )
        if not allowed_sec_ids:
            raise PermissionDenied('You are not assigned to this class/subject.')
        ser = BulkMarksInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            res = save_marks_bulk(exam=exam, class_obj=class_obj, subject=subject, rows=ser.validated_data['rows'], user=request.user, is_admin=False)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response(res)


class TeacherMarksImportView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, exam_id, class_id, subject_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        subject = get_object_or_404(Subject, id=subject_id)
        allowed_sec_ids, _ = get_teacher_allowed_section_ids_for_subject(
            user=request.user, academic_year=exam.academic_year, class_obj=class_obj, subject=subject
        )
        if not allowed_sec_ids:
            raise PermissionDenied('You are not assigned to this class/subject.')
        csv_file = request.FILES.get('file')
        if not csv_file:
            raise DRFValidationError({'file': 'CSV file is required.'})
        try:
            res = import_marks_csv(exam=exam, class_obj=class_obj, subject=subject, csv_file=csv_file, user=request.user, is_admin=False)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        status_code = status.HTTP_400_BAD_REQUEST if res.get('error_count', 0) > 0 else status.HTTP_200_OK
        return Response(res, status=status_code)


class TeacherSectionMarkDoneView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]

    def post(self, request, exam_id, section_id):
        exam = get_object_or_404(Exam, id=exam_id)
        section = get_object_or_404(Section, id=section_id)
        staff = getattr(request.user, 'staff_profile', None)
        is_ct = staff and ClassTeacherAssignment.objects.filter(
            teacher=staff, section=section, academic_year=exam.academic_year
        ).exists()
        if not is_ct:
            raise PermissionDenied('Only the assigned Class Teacher for this section can mark it Done.')
        try:
            pub = mark_section_done(exam=exam, section=section, user=request.user, on_behalf=False)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({'section_id': str(pub.section_id), 'status': pub.status})


class TeacherSectionRevertDoneView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]

    def post(self, request, exam_id, section_id):
        exam = get_object_or_404(Exam, id=exam_id)
        section = get_object_or_404(Section, id=section_id)
        staff = getattr(request.user, 'staff_profile', None)
        is_ct = staff and ClassTeacherAssignment.objects.filter(
            teacher=staff, section=section, academic_year=exam.academic_year
        ).exists()
        if not is_ct:
            raise PermissionDenied('Only the assigned Class Teacher for this section can revert Done.')
        try:
            pub = revert_section_done(exam=exam, section=section, user=request.user, on_behalf=False)
        except DjangoValidationError as exc:
            _raise_drf(exc)
        return Response({'section_id': str(pub.section_id), 'status': pub.status})


class TeacherClassResultsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherPortal]

    def get(self, request, exam_id, class_id):
        exam = get_object_or_404(Exam, id=exam_id)
        class_obj = get_object_or_404(AcademicClass, id=class_id)
        staff = getattr(request.user, 'staff_profile', None)
        if not staff:
            raise PermissionDenied('Teacher profile required.')

        ct_sec_ids = set(
            ClassTeacherAssignment.objects.filter(
                teacher=staff, academic_year=exam.academic_year, section__academic_class=class_obj
            ).values_list('section_id', flat=True)
        )
        st_sub_ids = set(
            SubjectTeacherAssignment.objects.filter(
                teacher=staff, academic_year=exam.academic_year, academic_class=class_obj
            ).values_list('subject_id', flat=True)
        )
        st_sec_ids = set(
            SubjectTeacherAssignment.objects.filter(
                teacher=staff, academic_year=exam.academic_year, academic_class=class_obj
            ).values_list('section_id', flat=True)
        )
        if not ct_sec_ids and not st_sec_ids:
            raise PermissionDenied('You are not assigned to this class.')

        pubs = ExamSectionPublication.objects.filter(
            exam=exam, class_obj=class_obj, status=SectionPublicationStatus.PUBLISHED,
            section_id__in=ct_sec_ids.union(st_sec_ids),
        ).select_related('section')
        section_id_param = request.query_params.get('section_id')
        if section_id_param:
            pubs = pubs.filter(section_id=section_id_param)

        rows = []
        for pub in pubs:
            is_ct_sec = pub.section_id in ct_sec_ids
            for res in compute_section_results(exam=exam, section=pub.section):
                subs = res['subjects'] if is_ct_sec else [s for s in res['subjects'] if s['subject_id'] in {str(x) for x in st_sub_ids}]
                rows.append({
                    'student_id': str(res['student'].id),
                    'admission_number': res['student'].admission_number,
                    'student_name': res['student'].full_name,
                    'section_name': pub.section.name,
                    'percentage': res['percentage'] if is_ct_sec else None,
                    'grade': res['overall_grade'] if is_ct_sec else None,
                    'rank': res['rank'] if is_ct_sec else None,
                    'result': res['result_label'] if is_ct_sec else None,
                    'subjects': subs,
                })
        return Response({'exam_name': exam.name, 'class_name': class_obj.class_grade.name, 'rows': rows})


# ==============================================================================
# 3. Portal Views (Parent & Student)
# ==============================================================================

def _get_portal_student_ids(user) -> list:
    if is_parent_user(user):
        guardian = getattr(user, 'guardian_profile', None)
        if not guardian or not guardian.family_id:
            return []
        return list(Student.objects.filter(family_id=guardian.family_id).values_list('id', flat=True))
    if is_student_user(user):
        student = getattr(user, 'student_profile', None)
        return [student.id] if student else []
    return []


class PortalResultsListView(APIView):
    permission_classes = [IsAuthenticated, IsResultPortalUser]

    def get(self, request):
        student_ids = _get_portal_student_ids(request.user)
        if not student_ids:
            return Response([])

        child_id = request.query_params.get('child_id')
        if child_id:
            if str(child_id) not in {str(s) for s in student_ids}:
                return Response([])
            student_ids = [child_id]

        cards = ReportCard.objects.filter(
            student_id__in=student_ids,
            section_publication__status=SectionPublicationStatus.PUBLISHED,
        ).exclude(exam__status=ExamStatus.CANCELLED).select_related(
            'exam__academic_year',
            'exam__exam_type',
            'student',
            'section_publication__section',
            'section_publication__class_obj__class_grade',
        ).order_by('-exam__academic_year__start_date', '-exam__start_date')

        # Compute percentage & result without exposing rank in portal list
        section_cache = {}
        payload = []
        for card in cards:
            sec_key = (card.exam_id, card.section_publication.section_id)
            if sec_key not in section_cache:
                section_cache[sec_key] = {
                    r['student'].id: r
                    for r in compute_section_results(exam=card.exam, section=card.section_publication.section)
                }
            res_row = section_cache[sec_key].get(card.student_id)
            payload.append({
                'report_card_id': str(card.id),
                'exam_id': str(card.exam_id),
                'exam_name': card.exam.name,
                'exam_type': card.exam.exam_type.name,
                'academic_year': card.exam.academic_year.name,
                'student_id': str(card.student_id),
                'student_name': card.student.full_name,
                'admission_number': card.student.admission_number,
                'class_name': card.section_publication.class_obj.class_grade.name,
                'section_name': card.section_publication.section.name,
                'percentage': res_row['percentage'] if res_row else None,
                'result': res_row['result_label'] if res_row else None,
                'generated_at': card.generated_at,
            })
        return Response(payload)


def _get_owned_published_report_card(user, report_card_id) -> ReportCard:
    student_ids = _get_portal_student_ids(user)
    card = ReportCard.objects.filter(
        id=report_card_id,
        student_id__in=student_ids,
        section_publication__status=SectionPublicationStatus.PUBLISHED,
    ).exclude(exam__status=ExamStatus.CANCELLED).select_related('exam', 'student').first()
    if not card:
        raise Http404('Report card not found.')
    return card


class PortalResultDetailView(APIView):
    permission_classes = [IsAuthenticated, IsResultPortalUser]

    def get(self, request, report_card_id):
        card = _get_owned_published_report_card(request.user, report_card_id)
        return Response({
            'report_card_id': str(card.id),
            'exam_name': card.exam.name,
            'student_name': card.student.full_name,
            'html': card.rendered_html,
        })


class PortalResultDownloadView(APIView):
    permission_classes = [IsAuthenticated, IsResultPortalUser]

    def get(self, request, report_card_id):
        card = _get_owned_published_report_card(request.user, report_card_id)
        pdf_bytes = compile_html_to_pdf(card.rendered_html)
        resp = HttpResponse(pdf_bytes, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="report-card-{card.student.admission_number}.pdf"'
        return resp
