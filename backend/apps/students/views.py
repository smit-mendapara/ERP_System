import os
import re
from django.db.models import ProtectedError
from django.http import FileResponse, Http404
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsSchoolAdminOrReadOnly
from school_settings.models import CertificateTemplate
from school_settings.selectors import get_active_certificate_template, get_school_profile
from .models import Student, StudentEnrolment, StudentDocument
from .selectors import (
    list_students,
    get_student_detail,
    list_student_enrolments,
    list_student_documents,
    get_roll_number_assignment_status
)
from .serializers import (
    StudentListSerializer,
    StudentDetailSerializer,
    StudentCreateSerializer,
    StudentUpdateSerializer,
    StudentStatusChangeSerializer,
    StudentEnrolmentSerializer,
    StudentDocumentSerializer,
    StudentDocumentUploadSerializer,
    BulkRollNumberAssignInputSerializer,
    CertificateGenerateInputSerializer,
    CertificatePreviewInputSerializer
)
from .services import (
    change_student_status,
    update_student_photo,
    create_student_enrolment,
    upload_student_document,
    delete_student_document,
    assign_bulk_roll_numbers,
    generate_student_certificate
)



class StudentViewSet(viewsets.ModelViewSet):
    """
    Complete Student Information Management ViewSet.
    Supports listing with search/filtering, creation with initial enrolment,
    detail inspection, profile updates, status changes, and photo/document uploads.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == 'list':
            return StudentListSerializer
        if self.action == 'create':
            return StudentCreateSerializer
        if self.action in ['update', 'partial_update']:
            return StudentUpdateSerializer
        return StudentDetailSerializer

    def get_queryset(self):
        params = self.request.query_params
        return list_students(
            search=params.get('search'),
            academic_year_id=params.get('academic_year'),
            academic_class_id=params.get('academic_class'),
            section_id=params.get('section'),
            status=params.get('status')
        )

    def get_object(self):
        student_id = self.kwargs.get('pk')
        try:
            return get_student_detail(student_id)
        except Student.DoesNotExist:
            raise Http404(f"No student found with ID '{student_id}'.")

    def create(self, request, *args, **kwargs):
        from admissions.services import create_student_invitation
        from parents.services import create_guardian_invitation

        serializer = StudentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()

        # 1. Automatically generate Student portal invitation link
        student_inv, student_raw_token = create_student_invitation(
            student=student,
            user=request.user
        )

        # 2. Automatically generate Guardian portal invitation link if primary guardian has no login yet
        guardian_inv_payload = None
        primary_guardian = None
        if student.family:
            primary_guardian = student.family.primary_guardian or student.family.guardians.first()

        if primary_guardian and primary_guardian.user_id is None:
            guardian_inv, guardian_raw_token = create_guardian_invitation(
                guardian=primary_guardian,
                user=request.user
            )
            guardian_inv_payload = {
                'id': str(guardian_inv.id),
                'guardian_id': str(primary_guardian.id),
                'guardian_name': primary_guardian.full_name,
                'status': guardian_inv.effective_status,
                'expires_at': guardian_inv.expires_at,
                'token': guardian_raw_token,
                'link': f"/guardian-invite/{guardian_raw_token}",
            }

        detail_serializer = StudentDetailSerializer(student)
        response_data = dict(detail_serializer.data)
        response_data['student_invitation'] = {
            'id': str(student_inv.id),
            'status': student_inv.effective_status,
            'expires_at': student_inv.expires_at,
            'token': student_raw_token,
            'link': f"/student-invite/{student_raw_token}",
        }
        response_data['guardian_invitation'] = guardian_inv_payload
        response_data['guardian_account_status'] = {
            'guardian_id': str(primary_guardian.id) if primary_guardian else None,
            'guardian_name': primary_guardian.full_name if primary_guardian else None,
            'has_account': bool(primary_guardian and primary_guardian.user_id is not None),
            'username': (
                primary_guardian.user.username
                if (primary_guardian and primary_guardian.user_id and primary_guardian.user)
                else None
            ),
        }
        return Response(response_data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {
                    "detail": "Cannot delete student because historical academic enrolments exist. Please deactivate the student profile instead."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='change-status')
    def change_status(self, request, pk=None):
        student = self.get_object()
        serializer = StudentStatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated_student = change_student_status(student.id, serializer.validated_data['status'])
        return Response(StudentDetailSerializer(updated_student).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='upload-photo', parser_classes=[MultiPartParser, FormParser])
    def upload_photo(self, request, pk=None):
        student = self.get_object()
        photo_file = request.FILES.get('photo')
        if not photo_file:
            return Response({'photo': ['No image file provided.']}, status=status.HTTP_400_BAD_REQUEST)

        updated_student = update_student_photo(student.id, photo_file)
        photo_url = updated_student.photo.url if updated_student.photo else None
        return Response({'photo': photo_url, 'detail': 'Student photograph updated.'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get', 'post'], url_path='enrolments')
    def enrolments(self, request, pk=None):
        student = self.get_object()

        if request.method == 'GET':
            enrolments = list_student_enrolments(student.id)
            serializer = StudentEnrolmentSerializer(enrolments, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        # POST: Create a new enrolment record
        data = request.data.copy()
        data['student'] = student.id
        serializer = StudentEnrolmentSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        enrolment = create_student_enrolment(
            student=student,
            academic_year=serializer.validated_data['academic_year'],
            academic_class=serializer.validated_data['academic_class'],
            section=serializer.validated_data['section'],
            roll_number=serializer.validated_data.get('roll_number', ''),
            enrolment_date=serializer.validated_data.get('enrolment_date'),
            status=serializer.validated_data.get('status', StudentEnrolment.EnrolmentStatus.ACTIVE)
        )
        return Response(StudentEnrolmentSerializer(enrolment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='documents', parser_classes=[MultiPartParser, FormParser, JSONParser])
    def documents(self, request, pk=None):
        student = self.get_object()

        if request.method == 'GET':
            docs = list_student_documents(student.id)
            serializer = StudentDocumentSerializer(docs, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        # POST: Upload a document
        doc_file = request.FILES.get('file')
        if not doc_file:
            return Response({'file': ['No file uploaded.']}, status=status.HTTP_400_BAD_REQUEST)

        doc_type = request.data.get('document_type', StudentDocument.DocumentTypeChoices.OTHER)
        title = request.data.get('title', '')
        description = request.data.get('description', '')

        document = upload_student_document(
            student=student,
            file=doc_file,
            document_type=doc_type,
            title=title,
            description=description,
            user=request.user
        )
        return Response(StudentDocumentSerializer(document).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='roll-numbers/status')
    def roll_numbers_status(self, request):
        academic_year = request.query_params.get('academic_year')
        academic_class = request.query_params.get('academic_class')
        section = request.query_params.get('section')

        if not all([academic_year, academic_class, section]):
            return Response(
                {"detail": "Parameters 'academic_year', 'academic_class', and 'section' are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        status_data = get_roll_number_assignment_status(
            academic_year_id=academic_year,
            academic_class_id=academic_class,
            section_id=section
        )
        return Response(status_data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='roll-numbers/assign')
    def assign_roll_numbers(self, request):
        serializer = BulkRollNumberAssignInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = assign_bulk_roll_numbers(
            academic_year=serializer.validated_data['academic_year'],
            academic_class=serializer.validated_data['academic_class'],
            section=serializer.validated_data['section']
        )
        return Response(result, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='certificates/preview')
    def preview_certificate(self, request, pk=None):
        student = self.get_object()
        serializer = CertificatePreviewInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cert_type = serializer.validated_data['certificate_type']
        additional_data = serializer.validated_data.get('additional_data', {})

        template = get_active_certificate_template(cert_type)
        if not template:
            return Response(
                {"detail": f"No active template configured for certificate type '{cert_type}'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        active_enrolment = student.enrolments.filter(
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        ).select_related('academic_year', 'academic_class__class_grade', 'section').first()
        if not active_enrolment:
            active_enrolment = student.enrolments.select_related(
                'academic_year', 'academic_class__class_grade', 'section'
            ).first()

        school_profile = get_school_profile()
        today_str = timezone.now().strftime('%Y-%m-%d')

        placeholders = {
            'student_name': student.full_name,
            'admission_number': student.admission_number,
            'date_of_birth': student.date_of_birth.strftime('%Y-%m-%d') if student.date_of_birth else 'N/A',
            'gender': student.get_gender_display(),
            'class_name': active_enrolment.academic_class.class_grade.name if active_enrolment else 'N/A',
            'section_name': active_enrolment.section.name if active_enrolment else 'N/A',
            'roll_number': active_enrolment.roll_number if (active_enrolment and active_enrolment.roll_number) else 'N/A',
            'academic_year': active_enrolment.academic_year.name if active_enrolment else 'N/A',
            'school_name': school_profile.name if school_profile else 'School ERP',
            'school_address': school_profile.address if school_profile else '',
            'school_contact': school_profile.contact_number if school_profile else '',
            'school_email': school_profile.email if school_profile else '',
            'issue_date': today_str,
            'reason_for_leaving': additional_data.get('reason_for_leaving', 'Completed Course of Study'),
            'conduct_remarks': additional_data.get('conduct_remarks', 'Good'),
            'date_of_leaving': additional_data.get('date_of_leaving', today_str),
            'dues_cleared': additional_data.get('dues_cleared', 'Yes, all institutional dues cleared'),
        }

        def replace_tokens(text):
            if not text:
                return text
            for key, val in placeholders.items():
                pattern = rf'\{{\{{\s*{key}\s*\}}\}}'
                text = re.sub(pattern, str(val), text)
            return text

        return Response({
            'student_id': str(student.id),
            'student_name': student.full_name,
            'admission_number': student.admission_number,
            'certificate_type': cert_type,
            'certificate_type_display': template.get_certificate_type_display(),
            'template_title': template.title,
            'template_version': template.version,
            'heading': replace_tokens(template.heading),
            'subheading': replace_tokens(template.subheading),
            'body_content': replace_tokens(template.body_content),
            'footer_content': replace_tokens(template.footer_content),
            'signature_title': template.signature_title,
            'issue_date': today_str,
            'placeholders_used': placeholders
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='certificates/generate')
    def generate_certificate(self, request, pk=None):
        student = self.get_object()
        serializer = CertificateGenerateInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cert_type = serializer.validated_data['certificate_type']
        additional_data = serializer.validated_data.get('additional_data', {})

        document = generate_student_certificate(
            student=student,
            certificate_type=cert_type,
            additional_data=additional_data,
            issuer_user=request.user
        )
        return Response(StudentDocumentSerializer(document).data, status=status.HTTP_201_CREATED)



class StudentDocumentDownloadView(APIView):
    """
    Secure file streaming endpoint.
    Restricts access to authenticated School Admins and authorized staff.
    Prevents cross-student ID tampering and unauthorized downloads.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get(self, request, student_id, document_id):
        try:
            document = StudentDocument.objects.select_related('student').get(
                id=document_id,
                student_id=student_id
            )
        except StudentDocument.DoesNotExist:
            raise Http404("Requested document not found.")

        if not document.file:
            raise Http404("Document file missing from physical storage.")

        try:
            file_handle = document.file.open('rb')
        except FileNotFoundError:
            raise Http404("Document file missing from physical storage.")

        response = FileResponse(
            file_handle,
            content_type=document.mime_type or 'application/octet-stream',
            as_attachment=True,
            filename=document.original_filename
        )
        return response

    def delete(self, request, student_id, document_id):
        try:
            document = StudentDocument.objects.get(id=document_id, student_id=student_id)
        except StudentDocument.DoesNotExist:
            raise Http404("Document not found.")

        delete_student_document(document.id)
        return Response(status=status.HTTP_204_NO_CONTENT)

