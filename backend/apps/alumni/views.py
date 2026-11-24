import csv
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from students.models import Student
from .models import PassingOutBatch, AlumniProfile
from .permissions import (
    IsSchoolAdmin,
    IsPrincipal,
    IsSchoolAdminOrPrincipal,
    IsAlumniUser,
)
from .selectors import (
    list_batches,
    get_batch_by_id,
    list_eligible_students_for_promotion,
    list_alumni_profiles,
    get_alumni_profile_by_id,
    get_alumni_profile_for_user,
    list_batchmates_for_alumni,
    get_alumni_reports_data,
)
from .serializers import (
    PassingOutBatchSerializer,
    PassingOutBatchCreateUpdateSerializer,
    AlumniProfileListSerializer,
    AlumniProfileDetailSerializer,
    AlumniProfileAdminUpdateSerializer,
    AlumniProfileSelfUpdateSerializer,
    BatchmateSerializer,
    PromoteInputSerializer,
    BulkPromoteInputSerializer,
    EligibleStudentSerializer,
)
from .services import (
    create_batch,
    update_batch,
    delete_batch,
    promote_student_to_alumni,
    bulk_promote_students,
    unpromote_alumni,
    update_alumni_profile_by_admin,
    update_alumni_profile_by_self,
)


def sanitize_csv_cell(val) -> str:
    """Prevent CSV formula injection by prepending single quote if value begins with dangerous characters."""
    if val is None:
        return ""
    s = str(val)
    if s.startswith(('=', '+', '-', '@', '\t', '\r')):
        return f"'{s}"
    return s


class PassingOutBatchViewSet(viewsets.ModelViewSet):
    """
    CRUD for PassingOutBatch cohorts.
    Read: School Admin & Principal.
    Write: School Admin only.
    """
    queryset = PassingOutBatch.objects.all()
    serializer_class = PassingOutBatchSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated(), IsSchoolAdminOrPrincipal()]
        return [IsAuthenticated(), IsSchoolAdmin()]

    def get_queryset(self):
        is_active_param = self.request.query_params.get('is_active')
        is_active = None
        if is_active_param is not None:
            if is_active_param.lower() in ['true', '1']:
                is_active = True
            elif is_active_param.lower() in ['false', '0']:
                is_active = False
        return list_batches(is_active=is_active)

    def create(self, request, *args, **kwargs):
        serializer = PassingOutBatchCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch = create_batch(
            name=serializer.validated_data['name'],
            graduating_academic_year=serializer.validated_data['graduating_academic_year'],
            graduating_class=serializer.validated_data.get('graduating_class'),
            user=request.user
        )
        # Re-fetch with annotations
        batch_annotated = get_batch_by_id(str(batch.id))
        return Response(PassingOutBatchSerializer(batch_annotated or batch).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        batch = self.get_object()
        serializer = PassingOutBatchCreateUpdateSerializer(batch, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        updated_batch = update_batch(batch, user=request.user, **serializer.validated_data)
        batch_annotated = get_batch_by_id(str(updated_batch.id))
        return Response(PassingOutBatchSerializer(batch_annotated or updated_batch).data)

    def destroy(self, request, *args, **kwargs):
        batch = self.get_object()
        delete_batch(batch, user=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AlumniProfileViewSet(viewsets.ModelViewSet):
    """
    Alumni directory, registration, promotion, bulk-promotion, and reports.
    Read & Reports: School Admin & Principal.
    Promotion & Edit & Delete: School Admin only.
    """
    queryset = AlumniProfile.objects.all()

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'reports', 'export_csv', 'eligible_students']:
            return [IsAuthenticated(), IsSchoolAdminOrPrincipal()]
        return [IsAuthenticated(), IsSchoolAdmin()]

    def get_serializer_class(self):
        if self.action == 'list':
            return AlumniProfileListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return AlumniProfileAdminUpdateSerializer
        return AlumniProfileDetailSerializer

    def get_queryset(self):
        batch_id = self.request.query_params.get('batch') or self.request.query_params.get('batch_id')
        city = self.request.query_params.get('city')
        country = self.request.query_params.get('country')
        occupation = self.request.query_params.get('occupation')
        institution = self.request.query_params.get('institution')
        search = self.request.query_params.get('search')

        return list_alumni_profiles(
            batch_id=batch_id,
            city=city,
            country=country,
            occupation=occupation,
            institution=institution,
            search=search
        )

    def update(self, request, *args, **kwargs):
        profile = self.get_object()
        serializer = AlumniProfileAdminUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_profile = update_alumni_profile_by_admin(profile, user=request.user, validated_data=serializer.validated_data)
        detailed = get_alumni_profile_by_id(str(updated_profile.id))
        return Response(AlumniProfileDetailSerializer(detailed or updated_profile).data)

    def partial_update(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        profile = self.get_object()
        unpromote_alumni(profile, user=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'], url_path='promote')
    def promote(self, request):
        serializer = PromoteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = get_object_or_404(Student, id=serializer.validated_data['student_id'])
        batch = get_object_or_404(PassingOutBatch, id=serializer.validated_data['batch_id'])

        profile = promote_student_to_alumni(student=student, batch=batch, user=request.user)
        detailed = get_alumni_profile_by_id(str(profile.id))
        return Response(AlumniProfileDetailSerializer(detailed or profile).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='bulk-promote')
    def bulk_promote(self, request):
        serializer = BulkPromoteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch = get_object_or_404(PassingOutBatch, id=serializer.validated_data['batch_id'])

        result = bulk_promote_students(
            batch=batch,
            student_ids=serializer.validated_data['student_ids'],
            user=request.user
        )
        return Response(result, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='eligible-students')
    def eligible_students(self, request):
        class_id = request.query_params.get('class_id')
        section_id = request.query_params.get('section_id')
        academic_year_id = request.query_params.get('academic_year_id')
        search = request.query_params.get('search')

        qs = list_eligible_students_for_promotion(
            class_id=class_id,
            section_id=section_id,
            academic_year_id=academic_year_id,
            search=search
        )
        return Response(EligibleStudentSerializer(qs, many=True).data)

    @action(detail=False, methods=['get'], url_path='reports')
    def reports(self, request):
        data = get_alumni_reports_data()
        return Response(data)

    @action(detail=False, methods=['get'], url_path='export-csv')
    def export_csv(self, request):
        qs = self.get_queryset()
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="alumni_register.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Full Name',
            'Admission Number',
            'Batch',
            'Gender',
            'Date of Birth',
            'Mobile',
            'Email',
            'Current City',
            'Current Country',
            'Higher Education Institution',
            'Higher Education Degree',
            'Occupation Title',
            'Organisation',
            'Do Not Contact',
            'Promoted At',
        ])

        for p in qs:
            writer.writerow([
                sanitize_csv_cell(f"{p.student.first_name} {p.student.last_name}".strip()),
                sanitize_csv_cell(p.student.admission_number),
                sanitize_csv_cell(p.batch.name),
                sanitize_csv_cell(p.student.get_gender_display() if hasattr(p.student, 'get_gender_display') else p.student.gender),
                sanitize_csv_cell(str(p.student.date_of_birth) if p.student.date_of_birth else ""),
                sanitize_csv_cell(p.contact_mobile or ""),
                sanitize_csv_cell(p.contact_email or ""),
                sanitize_csv_cell(p.current_city or ""),
                sanitize_csv_cell(p.current_country or ""),
                sanitize_csv_cell(p.higher_education_institution or ""),
                sanitize_csv_cell(p.higher_education_degree or ""),
                sanitize_csv_cell(p.occupation_title or ""),
                sanitize_csv_cell(p.occupation_organisation or ""),
                sanitize_csv_cell("Yes" if p.do_not_contact else "No"),
                sanitize_csv_cell(p.promoted_at.strftime('%Y-%m-%d %H:%M:%S') if p.promoted_at else ""),
            ])

        return response


class PortalAlumniViewSet(viewsets.ViewSet):
    """
    Self-service portal for logged-in alumni.
    """
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'], url_path='status')
    def status(self, request):
        profile = get_alumni_profile_for_user(request.user)
        if not profile:
            return Response({'is_alumni': False})
        return Response({
            'is_alumni': True,
            'alumni_id': str(profile.id),
            'student_name': f"{profile.student.first_name} {profile.student.last_name}".strip(),
            'batch_name': profile.batch.name,
            'batch_id': str(profile.batch.id),
            'hide_from_directory': profile.hide_from_directory,
            'do_not_contact': profile.do_not_contact,
        })

    @action(detail=False, methods=['get', 'patch'], url_path='me', permission_classes=[IsAuthenticated, IsAlumniUser])
    def me(self, request):
        profile = get_alumni_profile_for_user(request.user)
        if not profile:
            raise NotFound("Alumni profile not found.")

        if request.method == 'GET':
            detailed = get_alumni_profile_by_id(str(profile.id))
            return Response(AlumniProfileDetailSerializer(detailed or profile).data)

        # PATCH self-edit
        from .services import LOCKED_SELF_EDIT_FIELDS
        attempted_locked = set(request.data.keys()).intersection(LOCKED_SELF_EDIT_FIELDS)
        if attempted_locked:
            raise ValidationError(
                f"The following fields are locked and cannot be edited by alumni: {', '.join(sorted(attempted_locked))}."
            )

        serializer = AlumniProfileSelfUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_alumni_profile_by_self(profile, user=request.user, validated_data=serializer.validated_data)
        detailed = get_alumni_profile_by_id(str(updated.id))
        return Response(AlumniProfileDetailSerializer(detailed or updated).data)

    @action(detail=False, methods=['get'], url_path='batchmates', permission_classes=[IsAuthenticated, IsAlumniUser])
    def batchmates(self, request):
        profile = get_alumni_profile_for_user(request.user)
        if not profile:
            raise NotFound("Alumni profile not found.")

        search = request.query_params.get('search')
        qs = list_batchmates_for_alumni(profile, search=search)

        # Optional pagination support
        page = request.query_params.get('page')
        if page:
            from rest_framework.pagination import PageNumberPagination
            paginator = PageNumberPagination()
            paginator.page_size = 20
            page_obj = paginator.paginate_queryset(qs, request)
            if page_obj is not None:
                serializer = BatchmateSerializer(page_obj, many=True)
                return paginator.get_paginated_response(serializer.data)

        serializer = BatchmateSerializer(qs, many=True)
        return Response(serializer.data)
