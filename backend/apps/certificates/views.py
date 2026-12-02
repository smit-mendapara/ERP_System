import io
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from students.models import Student
from .models import (
    CertificateType,
    CertificateTemplate,
    CertificateTemplateVersion,
    Certificate,
    CertificateRequest,
)
from .permissions import (
    IsSchoolAdmin,
    IsSchoolAdminOrPrincipal,
    IsPortalRequester,
)
from .selectors import (
    list_certificate_types,
    get_certificate_type_by_code,
    list_certificate_templates,
    get_certificate_template_by_id,
    list_certificates,
    get_certificate_by_id,
    get_certificate_by_verification_code,
    list_certificate_requests,
)
from .serializers import (
    CertificateTypeSerializer,
    CertificateTemplateSerializer,
    CertificateTemplateVersionSerializer,
    CertificateTemplateCreateUpdateSerializer,
    CertificateListSerializer,
    CertificateDetailSerializer,
    CertificateIssueInputSerializer,
    CertificateBulkIssueInputSerializer,
    CertificateCancelInputSerializer,
    CertificateReissueInputSerializer,
    CertificateRequestSerializer,
    CertificateRequestCreateInputSerializer,
    CertificateRequestRejectInputSerializer,
    PublicVerificationSerializer,
)
from .services import (
    issue_certificate,
    bulk_issue_certificates,
    cancel_certificate,
    reissue_certificate,
    submit_certificate_request,
    approve_certificate_request,
    reject_certificate_request,
    withdraw_certificate_request,
    generate_certificate_pdf_bytes,
    create_or_update_template_version,
    render_html_template,
    build_template_context,
)


class CertificateTypeViewSet(viewsets.ModelViewSet):
    """
    CRUD for Certificate Types.
    Read: Authenticated users (students, parents, staff can view active types).
    Write: School Admin.
    """
    serializer_class = CertificateTypeSerializer

    def get_queryset(self):
        qs = CertificateType.objects.all().order_by('code')
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            if is_active.lower() in ['true', '1']:
                qs = qs.filter(is_active=True)
            elif is_active.lower() in ['false', '0']:
                qs = qs.filter(is_active=False)
        return qs

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        return [IsSchoolAdmin()]


class CertificateTemplateViewSet(viewsets.ModelViewSet):
    """
    Template Management and Versioning.
    """
    queryset = CertificateTemplate.objects.all().select_related('certificate_type').prefetch_related('versions')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CertificateTemplateCreateUpdateSerializer
        return CertificateTemplateSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'preview']:
            return [IsSchoolAdminOrPrincipal()]
        return [IsSchoolAdmin()]

    def perform_create(self, serializer):
        html_content = serializer.validated_data.pop('html_content', '')
        version_note = serializer.validated_data.pop('version_note', 'Initial version')
        template = serializer.save()
        if html_content:
            create_or_update_template_version(
                template=template,
                html_content=html_content,
                user=self.request.user,
                note=version_note
            )

    @action(detail=True, methods=['post'], url_path='versions')
    def create_version(self, request, pk=None):
        template = self.get_object()
        html_content = request.data.get('html_content')
        note = request.data.get('note', '')
        if not html_content:
            return Response({'detail': 'html_content is required.'}, status=status.HTTP_400_BAD_REQUEST)

        version = create_or_update_template_version(
            template=template,
            html_content=html_content,
            user=request.user,
            note=note
        )
        return Response(CertificateTemplateVersionSerializer(version).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='preview')
    def preview(self, request):
        html_content = request.data.get('html_content')
        type_code = request.data.get('certificate_type_code', 'TC')
        custom_inputs = request.data.get('custom_inputs', {})

        cert_type = get_certificate_type_by_code(type_code)
        if not html_content and cert_type:
            active_tmpl = cert_type.templates.filter(is_active=True).first()
            if active_tmpl and active_tmpl.latest_version:
                html_content = active_tmpl.latest_version.html_content

        if not html_content:
            return Response({'detail': 'html_content is required for preview.'}, status=status.HTTP_400_BAD_REQUEST)

        dummy_context = {
            'student': {
                'id': '00000000-0000-0000-0000-000000000000',
                'first_name': 'Aarav',
                'middle_name': 'Kumar',
                'last_name': 'Sharma',
                'full_name': 'Aarav Kumar Sharma',
                'admission_number': 'DPS2026001',
                'date_of_birth': '2012-05-14',
                'gender': 'Male',
                'blood_group': 'B+',
                'status': 'ACTIVE',
            },
            'enrolment': {
                'class_name': 'Class 10',
                'section_name': 'A',
                'roll_number': '12',
                'academic_year': '2026-2027',
            },
            'school': {
                'name': 'Greenwood International School',
                'address': 'Plot 42, Knowledge Park III, Institutional Area',
                'contact_number': '+91 98765 43210',
                'email': 'principal@greenwood.edu',
                'website': 'https://greenwood.edu',
            },
            'certificate': {
                'number': f"{type_code}/2026-27/0001",
                'issue_date': '2026-11-23',
                'valid_until': '2027-02-21' if (cert_type and cert_type.validity_days) else '',
                'verification_code': 'SAMPLEVERIF12',
                'verification_url': 'http://localhost:5173/verify/SAMPLEVERIF12',
                'qr_code_data_uri': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
            },
            'custom': {
                'leaving_date': '2026-11-30',
                'reason_for_leaving': 'Parent relocation to another city',
                'purpose': 'Passport application and official verification',
                'conduct_rating': 'Exemplary',
                'destination_board': 'CBSE New Delhi',
                'conduct_remarks': 'Demonstrated outstanding academic integrity and civic discipline',
                **custom_inputs,
            },
        }

        rendered = render_html_template(html_content, dummy_context)
        return Response({'rendered_html': rendered}, status=status.HTTP_200_OK)


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Certificate Register, Issuance, Cancellation, Re-issue, and PDF streaming.
    - list, issue, bulk-issue, reissue, cancel: School Admin and Principal.
    - retrieve, pdf: School Admin, Principal, or student/parent if the certificate belongs to their accessible student.
    """
    def get_permissions(self):
        if self.action in ['retrieve', 'pdf']:
            return [IsAuthenticated()]
        return [IsSchoolAdminOrPrincipal()]

    def get_queryset(self):
        user = self.request.user
        # For students or parents retrieving a certificate
        is_admin_or_principal = (
            user.is_superuser or
            user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists() or
            (hasattr(user, 'staff_profile') and user.staff_profile.role in ['School Admin', 'Admin', 'Principal'])
        )
        if not is_admin_or_principal:
            # Filter certificates by accessible students
            from .views import PortalCertificateViewSet
            accessible = PortalCertificateViewSet._get_accessible_students(None, user)
            return Certificate.objects.filter(student__in=accessible).select_related(
                'student', 'certificate_type', 'academic_year', 'issued_by'
            )

        return list_certificates(
            student_id=self.request.query_params.get('student_id'),
            type_code=self.request.query_params.get('type_code'),
            academic_year_id=self.request.query_params.get('academic_year_id'),
            status=self.request.query_params.get('status'),
            search=self.request.query_params.get('search'),
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CertificateDetailSerializer
        return CertificateListSerializer

    @action(detail=False, methods=['post'], url_path='issue')
    def issue(self, request):
        serializer = CertificateIssueInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        student = get_object_or_404(Student, id=serializer.validated_data['student_id'])
        cert_type = get_object_or_404(CertificateType, code__iexact=serializer.validated_data['certificate_type_code'])

        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
        cert = issue_certificate(
            student=student,
            certificate_type=cert_type,
            custom_inputs=serializer.validated_data.get('custom_inputs', {}),
            issuer_user=request.user,
            site_url=frontend_url
        )
        return Response(CertificateDetailSerializer(cert).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='bulk-issue')
    def bulk_issue(self, request):
        serializer = CertificateBulkIssueInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cert_type = get_object_or_404(CertificateType, code__iexact=serializer.validated_data['certificate_type_code'])

        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
        result = bulk_issue_certificates(
            student_ids=serializer.validated_data['student_ids'],
            certificate_type=cert_type,
            custom_inputs_by_student=serializer.validated_data.get('custom_inputs_by_student', {}),
            issuer_user=request.user,
            site_url=frontend_url
        )
        return Response(result, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        cert = self.get_object()
        serializer = CertificateCancelInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated_cert = cancel_certificate(
            certificate=cert,
            reason=serializer.validated_data['reason'],
            user=request.user
        )
        return Response(CertificateDetailSerializer(updated_cert).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='reissue')
    def reissue(self, request, pk=None):
        cert = self.get_object()
        serializer = CertificateReissueInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
        new_cert = reissue_certificate(
            old_certificate=cert,
            custom_inputs=serializer.validated_data.get('custom_inputs', {}),
            user=request.user,
            site_url=frontend_url
        )
        return Response(CertificateDetailSerializer(new_cert).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'], url_path='pdf')
    def pdf(self, request, pk=None):
        cert = self.get_object()
        pdf_bytes = generate_certificate_pdf_bytes(cert)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        filename = f"{cert.number.replace('/', '_')}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class CertificateRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Administrative Review Queue for Portal Certificate Requests.
    """
    permission_classes = [IsSchoolAdminOrPrincipal]
    serializer_class = CertificateRequestSerializer

    def get_queryset(self):
        return list_certificate_requests(
            student_id=self.request.query_params.get('student_id'),
            type_code=self.request.query_params.get('type_code'),
            status=self.request.query_params.get('status'),
            search=self.request.query_params.get('search'),
        )

    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, pk=None):
        req_obj = self.get_object()
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
        cert = approve_certificate_request(
            request_instance=req_obj,
            user=request.user,
            site_url=frontend_url
        )
        return Response(CertificateDetailSerializer(cert).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        req_obj = self.get_object()
        serializer = CertificateRequestRejectInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        rejected = reject_certificate_request(
            request_instance=req_obj,
            reason=serializer.validated_data['reason'],
            user=request.user
        )
        return Response(CertificateRequestSerializer(rejected).data, status=status.HTTP_200_OK)


class PortalCertificateViewSet(viewsets.ViewSet):
    """
    Student and Parent Portal Self-Service API.
    """
    permission_classes = [IsAuthenticated, IsPortalRequester]

    def _get_accessible_students(self, user):
        if hasattr(user, 'student_profile') and user.student_profile:
            return Student.objects.filter(id=user.student_profile.id)
        if hasattr(user, 'guardian_profile') and user.guardian_profile and user.guardian_profile.family:
            return user.guardian_profile.family.students.all()
        return Student.objects.none()

    @action(detail=False, methods=['get'], url_path='my-students')
    def my_students(self, request):
        students = self._get_accessible_students(request.user)
        data = [
            {
                'id': str(s.id),
                'full_name': f"{s.first_name} {s.last_name}".strip(),
                'admission_number': s.admission_number,
                'status': s.status,
            }
            for s in students
        ]
        return Response(data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='my-certificates')
    def my_certificates(self, request):
        student_id = request.query_params.get('student_id')
        accessible = self._get_accessible_students(request.user)
        if student_id:
            accessible = accessible.filter(id=student_id)

        certs = Certificate.objects.filter(student__in=accessible).select_related(
            'student', 'certificate_type', 'academic_year', 'issued_by'
        ).order_by('-issued_at')
        return Response(CertificateListSerializer(certs, many=True).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='my-requests')
    def my_requests(self, request):
        student_id = request.query_params.get('student_id')
        accessible = self._get_accessible_students(request.user)
        if student_id:
            accessible = accessible.filter(id=student_id)

        reqs = CertificateRequest.objects.filter(student__in=accessible).select_related(
            'student', 'certificate_type', 'requested_by_user', 'reviewed_by', 'issued_certificate'
        ).order_by('-created_at')
        return Response(CertificateRequestSerializer(reqs, many=True).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='types')
    def available_types(self, request):
        types = CertificateType.objects.filter(is_active=True).order_by('code')
        return Response(CertificateTypeSerializer(types, many=True).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='request')
    def request_certificate(self, request):
        serializer = CertificateRequestCreateInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        accessible = self._get_accessible_students(request.user)
        student = get_object_or_404(accessible, id=serializer.validated_data['student_id'])
        cert_type = get_object_or_404(CertificateType, code__iexact=serializer.validated_data['certificate_type_code'])

        role = CertificateRequest.RequesterRoleChoices.STUDENT if hasattr(request.user, 'student_profile') and request.user.student_profile else CertificateRequest.RequesterRoleChoices.PARENT

        req_obj = submit_certificate_request(
            student=student,
            certificate_type=cert_type,
            requested_by_user=request.user,
            requested_by_role=role,
            input_values=serializer.validated_data.get('input_values', {})
        )
        return Response(CertificateRequestSerializer(req_obj).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='withdraw')
    def withdraw_request(self, request, pk=None):
        accessible = self._get_accessible_students(request.user)
        req_obj = get_object_or_404(CertificateRequest, id=pk, student__in=accessible)
        withdrawn = withdraw_certificate_request(req_obj, request.user)
        return Response(CertificateRequestSerializer(withdrawn).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='detail')
    def get_certificate_detail(self, request, pk=None):
        accessible = self._get_accessible_students(request.user)
        cert = get_object_or_404(Certificate, id=pk, student__in=accessible)
        return Response(CertificateDetailSerializer(cert).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='pdf')
    def pdf(self, request, pk=None):
        accessible = self._get_accessible_students(request.user)
        cert = get_object_or_404(Certificate, id=pk, student__in=accessible)
        pdf_bytes = generate_certificate_pdf_bytes(cert)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        filename = f"{cert.number.replace('/', '_')}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class PublicVerificationView(APIView):
    """
    Public, unauthenticated verification endpoint.
    Exposes minimal, non-PII verification data for API requests,
    or redirects web browsers to the frontend verification UI (/verify/:code).
    """
    permission_classes = [AllowAny]

    def get(self, request, code=None):
        # If an end user visits this URL directly in a browser (text/html),
        # redirect them to the frontend verification page:
        accept = request.META.get('HTTP_ACCEPT', '')
        if 'text/html' in accept and 'application/json' not in accept:
            frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
            return redirect(f"{frontend_url}/verify/{code}")

        cert = get_certificate_by_verification_code(code)
        if not cert:
            return Response({
                'is_valid': False,
                'status': 'NOT_FOUND',
                'message': 'No certificate matches this verification identifier.'
            }, status=status.HTTP_404_NOT_FOUND)

        school = cert.issued_by.school_profile if hasattr(cert.issued_by, 'school_profile') else None
        school_name = school.name if school else "Institutional School"

        # Check if cancelled or expired
        if cert.status == Certificate.StatusChoices.CANCELLED:
            status_text = 'CANCELLED'
            message = "This certificate was officially cancelled by the issuing institution."
        elif cert.is_expired:
            status_text = 'EXPIRED'
            message = f"This certificate has expired as of {cert.valid_until}."
        else:
            status_text = 'VALID'
            message = "This is an authentic, valid institutional certificate."

        data = {
            'is_valid': cert.status == Certificate.StatusChoices.ISSUED and not cert.is_expired,
            'status': status_text,
            'certificate_number': cert.number,
            'certificate_type': cert.certificate_type.display_name,
            'student_name': f"{cert.student.first_name} {cert.student.last_name}".strip(),
            'admission_number': cert.student.admission_number,
            'issue_date': str(cert.issued_at.date()),
            'valid_until': str(cert.valid_until) if cert.valid_until else None,
            'is_expired': cert.is_expired,
            'school_name': school_name,
            'message': message,
        }
        return Response(PublicVerificationSerializer(data).data, status=status.HTTP_200_OK)
