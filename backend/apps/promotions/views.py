import csv
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ViewSet

from .models import PromotionDecisionHistory
from .permissions import IsSchoolAdmin
from .selectors import (
    get_promotion_transitions,
    get_promotion_transition_by_id,
    get_transition_class_progress,
    get_student_promotion_decisions,
    get_promotion_decision_history,
)
from .serializers import (
    DestinationAcademicYearCreateSerializer,
    PromotionTransitionSerializer,
    PromotionTransitionCreateSerializer,
    StudentPromotionDecisionSerializer,
    BatchSaveDecisionsSerializer,
    ClassPromotionActionSerializer,
    GraduateClassActionSerializer,
    PostPromotionChangeSerializer,
    RollNumberReshuffleActionSerializer,
    PromotionDecisionHistorySerializer,
)
from .services import (
    ensure_destination_academic_classes,
    create_destination_academic_year,
    get_or_create_promotion_transition,
    save_student_promotion_decisions,
    get_class_promotion_summary,
    confirm_class_promotion,
    confirm_whole_school_promotion,
    graduate_class_to_alumni,
    change_finalized_promotion_decision,
    preview_roll_number_reshuffle,
    confirm_roll_number_reshuffle,
)


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = 'page_size'
    max_page_size = 200


class DestinationAcademicYearCreateAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = DestinationAcademicYearCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            year = create_destination_academic_year(
                source_academic_year_id=serializer.validated_data['source_academic_year_id'],
                name=serializer.validated_data['name'],
                start_date=serializer.validated_data['start_date'],
                end_date=serializer.validated_data['end_date'],
                user=request.user
            )
            return Response({
                'id': str(year.id),
                'name': year.name,
                'start_date': year.start_date,
                'end_date': year.end_date,
                'is_active': year.is_active
            }, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class PromotionTransitionViewSet(ViewSet):
    permission_classes = [IsSchoolAdmin]

    def list(self, request):
        transitions = get_promotion_transitions(request.query_params)
        serializer = PromotionTransitionSerializer(transitions, many=True)
        return Response(serializer.data)

    def create(self, request):
        serializer = PromotionTransitionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            transition = get_or_create_promotion_transition(
                source_academic_year_id=serializer.validated_data['source_academic_year_id'],
                destination_academic_year_id=serializer.validated_data['destination_academic_year_id'],
                user=request.user
            )
            out_serializer = PromotionTransitionSerializer(transition)
            return Response(out_serializer.data, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def retrieve(self, request, pk=None):
        try:
            transition = get_promotion_transition_by_id(pk)
            # Ensure destination academic classes and sections are provisioned
            ensure_destination_academic_classes(
                source_academic_year=transition.source_academic_year,
                destination_academic_year=transition.destination_academic_year
            )
        except Exception:
            return Response({'detail': 'Promotion transition not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = PromotionTransitionSerializer(transition)
        return Response(serializer.data)

    def progress(self, request, pk=None):
        try:
            progress_data = get_transition_class_progress(pk)
            return Response(progress_data)
        except Exception as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def decisions(self, request, pk=None):
        academic_year_id = request.query_params.get('academic_year')
        academic_class_id = request.query_params.get('academic_class')
        section_id = request.query_params.get('section')
        decision = request.query_params.get('decision')
        search = request.query_params.get('search')
        is_finalized_raw = request.query_params.get('is_finalized')
        is_finalized = None
        if is_finalized_raw is not None:
            is_finalized = is_finalized_raw.lower() in ['true', '1']

        qs = get_student_promotion_decisions(
            transition_id=pk,
            academic_year_id=academic_year_id,
            academic_class_id=academic_class_id,
            section_id=section_id,
            decision=decision,
            search=search,
            is_finalized=is_finalized
        )

        paginator = StandardResultsSetPagination()
        # If client passes page_size=-1 or all=true, allow unpaginated for bulk actions
        if request.query_params.get('all') == 'true' or request.query_params.get('page_size') == '-1':
            serializer = StudentPromotionDecisionSerializer(qs, many=True)
            return Response({'results': serializer.data, 'count': qs.count()})

        page = paginator.paginate_queryset(qs, request)
        serializer = StudentPromotionDecisionSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def save_decisions(self, request, pk=None):
        serializer = BatchSaveDecisionsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated_records = save_student_promotion_decisions(
                transition_id=pk,
                decisions_data=serializer.validated_data['decisions'],
                expected_academic_year_id=serializer.validated_data.get('academic_year_id'),
                expected_academic_class_id=serializer.validated_data.get('academic_class_id'),
                expected_section_id=serializer.validated_data.get('section_id'),
                user=request.user
            )
            return Response({'message': f'Successfully saved {len(updated_records)} student decision drafts.'})
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def preview_class(self, request, pk=None):
        serializer = ClassPromotionActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            summary = get_class_promotion_summary(
                transition_id=pk,
                academic_class_id=serializer.validated_data['academic_class_id']
            )
            return Response(summary)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def confirm_class(self, request, pk=None):
        serializer = ClassPromotionActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = confirm_class_promotion(
                transition_id=pk,
                academic_class_id=serializer.validated_data['academic_class_id'],
                user=request.user
            )
            return Response(result)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def graduate_class(self, request, pk=None):
        serializer = GraduateClassActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = graduate_class_to_alumni(
                transition_id=pk,
                academic_class_id=serializer.validated_data['academic_class_id'],
                batch_name=serializer.validated_data.get('batch_name'),
                user=request.user
            )
            return Response(result)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def preview_whole_school(self, request, pk=None):
        try:
            summary = get_class_promotion_summary(
                transition_id=pk,
                academic_class_id=None
            )
            return Response(summary)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

    def confirm_whole_school(self, request, pk=None):
        try:
            result = confirm_whole_school_promotion(
                transition_id=pk,
                user=request.user
            )
            return Response(result)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class StandaloneGraduateClassAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = GraduateClassActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = graduate_class_to_alumni(
                transition_id=request.data.get('transition_id'),
                academic_class_id=serializer.validated_data['academic_class_id'],
                batch_name=serializer.validated_data.get('batch_name'),
                user=request.user
            )
            return Response(result)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class PostPromotionChangeAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request, pk=None):
        serializer = PostPromotionChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            decision = change_finalized_promotion_decision(
                decision_id=pk,
                new_decision=serializer.validated_data['new_decision'],
                destination_class_id=serializer.validated_data.get('destination_class_id'),
                destination_section_id=serializer.validated_data.get('destination_section_id'),
                reason=serializer.validated_data['reason'],
                user=request.user
            )
            out_serializer = StudentPromotionDecisionSerializer(decision)
            return Response(out_serializer.data)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class RollNumberReshufflePreviewAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = RollNumberReshuffleActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            preview = preview_roll_number_reshuffle(
                academic_class_id=serializer.validated_data['academic_class_id'],
                section_id=serializer.validated_data['section_id']
            )
            return Response(preview)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class RollNumberReshuffleConfirmAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = RollNumberReshuffleActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = confirm_roll_number_reshuffle(
                academic_class_id=serializer.validated_data['academic_class_id'],
                section_id=serializer.validated_data['section_id'],
                user=request.user
            )
            return Response(result)
        except DjangoValidationError as e:
            raise ValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class PromotionDecisionHistoryListAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        qs = get_promotion_decision_history(request.query_params)

        if request.query_params.get('export') == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="promotion_history.csv"'
            writer = csv.writer(response)
            writer.writerow([
                'Timestamp',
                'Student Name',
                'Admission Number',
                'Source Year',
                'Source Class',
                'Source Section',
                'Destination Year',
                'Action Type',
                'Previous Decision',
                'New Decision',
                'Previous Destination',
                'New Destination',
                'Reason',
                'Performed By'
            ])
            for h in qs:
                writer.writerow([
                    h.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    h.student.full_name,
                    h.student.admission_number,
                    h.source_academic_year.name,
                    h.source_class_name,
                    h.source_section_name,
                    h.destination_academic_year.name,
                    h.get_action_type_display(),
                    h.previous_decision,
                    h.new_decision,
                    h.previous_destination,
                    h.new_destination,
                    h.reason,
                    h.performed_by.get_full_name() if h.performed_by else 'System'
                ])
            return response

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = PromotionDecisionHistorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class StudentPromotionHistoryAPIView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request, student_id):
        qs = PromotionDecisionHistory.objects.filter(
            student_id=student_id
        ).select_related(
            'student',
            'source_academic_year',
            'destination_academic_year',
            'performed_by'
        ).order_by('-created_at')

        serializer = PromotionDecisionHistorySerializer(qs, many=True)
        return Response(serializer.data)
