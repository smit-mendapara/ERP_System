from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser, JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsSchoolAdminOrReadOnly, IsSchoolAdminOrSuperAdmin
from .models import CertificateTemplate, SUPPORTED_CERTIFICATE_PLACEHOLDERS
from .selectors import (
    list_working_days,
    get_admission_config,
    get_roll_number_config,
    get_employee_id_config,
    list_certificate_templates,
    get_certificate_template_detail
)
from .serializers import (
    SchoolProfileSerializer,
    WorkingDaySerializer,
    BulkWorkingDayUpdateSerializer,
    AdmissionNumberConfigSerializer,
    RollNumberConfigSerializer,
    EmployeeIDConfigSerializer,
    CertificateTemplateSerializer,
    CertificateTemplateCreateUpdateSerializer
)
from .services import (
    get_or_create_school_profile,
    update_school_profile,
    bulk_update_working_days,
    update_admission_config,
    update_roll_number_config,
    update_employee_id_config,
    create_certificate_template,
    update_certificate_template,
    activate_certificate_template
)


class SchoolProfileView(APIView):
    """
    Get or update the single School Profile.
    Accessible read-only to authenticated users; update restricted to School Admin.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    serializer_class = SchoolProfileSerializer

    @extend_schema(responses={200: SchoolProfileSerializer})
    def get(self, request):
        profile = get_or_create_school_profile()
        serializer = SchoolProfileSerializer(profile, context={'request': request})
        return Response(serializer.data)

    @extend_schema(request=SchoolProfileSerializer, responses={200: SchoolProfileSerializer})
    def put(self, request):
        profile = update_school_profile(request.data, request.FILES)
        serializer = SchoolProfileSerializer(profile, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(request=SchoolProfileSerializer, responses={200: SchoolProfileSerializer})
    def patch(self, request):
        profile = update_school_profile(request.data, request.FILES)
        serializer = SchoolProfileSerializer(profile, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class WorkingDayListView(APIView):
    """
    List or bulk-update school weekly working days.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = WorkingDaySerializer

    @extend_schema(responses={200: WorkingDaySerializer(many=True)})
    def get(self, request):
        days = list_working_days()
        serializer = WorkingDaySerializer(days, many=True)
        return Response(serializer.data)

    @extend_schema(request=BulkWorkingDayUpdateSerializer, responses={200: WorkingDaySerializer(many=True)})
    def post(self, request):
        serializer = BulkWorkingDayUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated_days = bulk_update_working_days(serializer.validated_data['days'])
        return Response(WorkingDaySerializer(updated_days, many=True).data, status=status.HTTP_200_OK)


class AdmissionNumberConfigView(APIView):
    """
    Get or update the singleton admission number generation configuration.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = AdmissionNumberConfigSerializer

    @extend_schema(responses={200: AdmissionNumberConfigSerializer})
    def get(self, request):
        config = get_admission_config()
        return Response(AdmissionNumberConfigSerializer(config).data)

    @extend_schema(request=AdmissionNumberConfigSerializer, responses={200: AdmissionNumberConfigSerializer})
    def put(self, request):
        serializer = AdmissionNumberConfigSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_admission_config(
            prefix=serializer.validated_data['prefix'],
            sequence_length=serializer.validated_data['sequence_length']
        )
        return Response(AdmissionNumberConfigSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(request=AdmissionNumberConfigSerializer, responses={200: AdmissionNumberConfigSerializer})
    def patch(self, request):
        return self.put(request)


class RollNumberConfigView(APIView):
    """
    Get or update the singleton roll number assignment configuration (sort order).
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = RollNumberConfigSerializer

    @extend_schema(responses={200: RollNumberConfigSerializer})
    def get(self, request):
        config = get_roll_number_config()
        return Response(RollNumberConfigSerializer(config).data)

    @extend_schema(request=RollNumberConfigSerializer, responses={200: RollNumberConfigSerializer})
    def put(self, request):
        serializer = RollNumberConfigSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_roll_number_config(
            sort_by=serializer.validated_data['sort_by']
        )
        return Response(RollNumberConfigSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(request=RollNumberConfigSerializer, responses={200: RollNumberConfigSerializer})
    def patch(self, request):
        return self.put(request)


class EmployeeIDConfigView(APIView):
    """
    Get or update the singleton employee ID generation configuration.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = EmployeeIDConfigSerializer

    @extend_schema(responses={200: EmployeeIDConfigSerializer})
    def get(self, request):
        config = get_employee_id_config()
        return Response(EmployeeIDConfigSerializer(config).data)

    @extend_schema(request=EmployeeIDConfigSerializer, responses={200: EmployeeIDConfigSerializer})
    def put(self, request):
        serializer = EmployeeIDConfigSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_employee_id_config(
            prefix=serializer.validated_data['prefix'],
            sequence_length=serializer.validated_data['sequence_length']
        )
        return Response(EmployeeIDConfigSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(request=EmployeeIDConfigSerializer, responses={200: EmployeeIDConfigSerializer})
    def patch(self, request):
        return self.put(request)


class CertificateTemplateViewSet(viewsets.ModelViewSet):
    """
    CRUD management of Certificate Templates under School Settings.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    pagination_class = None

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CertificateTemplateCreateUpdateSerializer
        return CertificateTemplateSerializer

    def get_queryset(self):
        cert_type = self.request.query_params.get('certificate_type')
        is_active_param = self.request.query_params.get('is_active')
        is_active = None
        if is_active_param is not None:
            is_active = is_active_param.lower() in ['true', '1']
        return list_certificate_templates(certificate_type=cert_type, is_active=is_active)

    def get_object(self):
        return get_certificate_template_detail(self.kwargs.get('pk'))

    def perform_create(self, serializer):
        serializer.instance = create_certificate_template(**serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = update_certificate_template(
            template_id=self.get_object().id,
            **serializer.validated_data
        )

    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, pk=None):
        template = self.get_object()
        activated = activate_certificate_template(template.id)
        return Response(CertificateTemplateSerializer(activated).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='placeholders')
    def placeholders(self, request):
        return Response({
            'placeholders': [
                {'token': f"{{{{ {k} }}}}", 'key': k, 'description': v}
                for k, v in sorted(SUPPORTED_CERTIFICATE_PLACEHOLDERS.items())
            ]
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='preview')
    def preview(self, request, pk=None):
        """Preview template by substituting sample or custom placeholders."""
        template = self.get_object()
        sample_data = {
            'student_name': 'John Doe',
            'admission_number': 'STU20260001',
            'date_of_birth': '2012-05-15',
            'gender': 'Male',
            'class_name': 'Grade 8',
            'section_name': 'A',
            'roll_number': '12',
            'academic_year': '2026–2027',
            'school_name': 'Springdale International Academy',
            'school_address': '123 Education Boulevard, Metropolis',
            'school_contact': '+1 (555) 234-5678',
            'school_email': 'admissions@springdale.edu',
            'issue_date': '2026-11-05',
            'reason_for_leaving': 'Parent relocation to another state',
            'conduct_remarks': 'Exemplary conduct and enthusiastic participation',
            'date_of_leaving': '2026-11-01',
            'dues_cleared': 'All academic, library, and laboratory dues cleared in full',
        }
        # Allow caller to override placeholders
        custom_data = request.data.get('sample_data', {})
        sample_data.update(custom_data)

        import re
        def replace_tokens(text):
            if not text:
                return text
            for key, val in sample_data.items():
                pattern = rf'\{{\{{\s*{key}\s*\}}\}}'
                text = re.sub(pattern, str(val), text)
            return text

        return Response({
            'template_id': str(template.id),
            'title': template.title,
            'version': template.version,
            'heading': replace_tokens(template.heading),
            'subheading': replace_tokens(template.subheading),
            'body_content': replace_tokens(template.body_content),
            'footer_content': replace_tokens(template.footer_content),
            'signature_title': template.signature_title,
            'include_school_logo': template.include_school_logo
        }, status=status.HTTP_200_OK)

