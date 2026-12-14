import csv
import datetime
import os
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import HttpResponse, FileResponse, Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, get_client_ip
from .models import (
    AdmissionEnquiry,
    AdmissionApplication,
    AdmissionDocument,
    AdmissionAssessment,
    ClassCapacity,
    StudentInvitation,
)
from .permissions import IsSchoolAdmin
from .selectors import (
    get_admission_enquiries,
    get_admission_enquiry_by_id,
    get_admission_applications,
    get_admission_application_by_id,
    get_admission_dashboard_metrics,
    get_admission_reports,
    get_student_invitation_by_student_id,
)
from .serializers import (
    AdmissionEnquirySerializer,
    AdmissionDocumentSerializer,
    AdmissionAssessmentSerializer,
    AdmissionApplicationListSerializer,
    AdmissionApplicationDetailSerializer,
    ClassCapacitySerializer,
    StudentInvitationSerializer,
    StudentInvitationAcceptSerializer,
    PublicAdmissionEnquirySerializer,
    PublicAdmissionApplicationSerializer,
)
from .services import (
    create_admission_enquiry,
    update_admission_enquiry,
    convert_enquiry_to_application,
    create_admission_application,
    update_admission_application,
    submit_admission_application,
    review_admission_application,
    decide_admission_application,
    upload_admission_document,
    verify_admission_document,
    schedule_admission_assessment,
    record_admission_assessment_result,
    get_class_capacity_status,
    set_class_capacity,
    confirm_admission_and_convert_student,
    create_student_invitation,
    regenerate_student_invitation,
    revoke_student_invitation,
    accept_student_invitation,
    validate_student_invitation_token,
)


def sanitize_csv_cell(val):
    """Prevent CSV formula injection by prepending a single quote if string begins with =, +, -, @."""
    s = str(val if val is not None else "")
    if s.startswith(('=', '+', '-', '@', '\t', '\r')):
        return f"'{s}"
    return s


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==============================================================================
# 1. Dashboard & Reports
# ==============================================================================

class AdmissionDashboardView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        academic_year_id = request.query_params.get('academic_year')
        data = get_admission_dashboard_metrics(academic_year_id=academic_year_id)
        return Response(data, status=status.HTTP_200_OK)


class AdmissionReportsView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        academic_year_id = request.query_params.get('academic_year')
        data = get_admission_reports(academic_year_id=academic_year_id)
        return Response(data, status=status.HTTP_200_OK)


# ==============================================================================
# 2. Admission Enquiries ViewSet
# ==============================================================================

class AdmissionEnquiryViewSet(ModelViewSet):
    permission_classes = [IsSchoolAdmin]
    serializer_class = AdmissionEnquirySerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        return get_admission_enquiries(self.request.query_params)

    def create(self, request, *args, **kwargs):
        data = request.data
        try:
            enquiry = create_admission_enquiry(
                student_name=data.get('student_name'),
                parent_name=data.get('parent_name'),
                contact_number=data.get('contact_number'),
                academic_year=data.get('academic_year'),
                requested_class=data.get('requested_class'),
                email=data.get('email', ''),
                enquiry_source=data.get('enquiry_source', AdmissionEnquiry.SourceChoices.WALK_IN),
                enquiry_date=data.get('enquiry_date'),
                remarks=data.get('remarks', ''),
                follow_up_date=data.get('follow_up_date'),
                user=request.user,
            )
            serializer = self.get_serializer(enquiry)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise ValidationError(e.message_dict)
            raise ValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        try:
            updated = update_admission_enquiry(instance.id, user=request.user, **request.data)
            serializer = self.get_serializer(updated)
            return Response(serializer.data)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise ValidationError(e.message_dict)
            raise ValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})

    @action(detail=True, methods=['post'], url_path='convert')
    def convert_to_application(self, request, pk=None):
        """Convert enquiry to draft application."""
        application = convert_enquiry_to_application(pk, user=request.user)
        serializer = AdmissionApplicationDetailSerializer(application)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='export')
    def export_csv(self, request):
        """Export filtered enquiries to CSV."""
        enquiries = self.get_queryset()
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="admission_enquiries.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Enquiry Number', 'Student Name', 'Parent Name', 'Contact Number', 'Email',
            'Academic Year', 'Requested Class', 'Source', 'Date', 'Status', 'Follow-up Date', 'Remarks'
        ])

        for e in enquiries:
            writer.writerow([
                sanitize_csv_cell(e.enquiry_number),
                sanitize_csv_cell(e.student_name),
                sanitize_csv_cell(e.parent_name),
                sanitize_csv_cell(e.contact_number),
                sanitize_csv_cell(e.email),
                sanitize_csv_cell(e.academic_year.name if e.academic_year else ''),
                sanitize_csv_cell(e.requested_class.name if e.requested_class else ''),
                sanitize_csv_cell(e.get_enquiry_source_display()),
                sanitize_csv_cell(e.enquiry_date),
                sanitize_csv_cell(e.get_status_display()),
                sanitize_csv_cell(e.follow_up_date or ''),
                sanitize_csv_cell(e.remarks),
            ])

        log_activity(
            actor=request.user,
            action=ActionChoices.EXPORT,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionEnquiry',
            description=f"Exported {enquiries.count()} admission enquiries to CSV."
        )

        return response


# ==============================================================================
# 3. Admission Applications ViewSet
# ==============================================================================

class AdmissionApplicationViewSet(ModelViewSet):
    permission_classes = [IsSchoolAdmin]
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.action in ['retrieve', 'update', 'partial_update']:
            return AdmissionApplicationDetailSerializer
        return AdmissionApplicationListSerializer

    def get_queryset(self):
        return get_admission_applications(self.request.query_params)

    def create(self, request, *args, **kwargs):
        data = request.data
        try:
            app = create_admission_application(
                first_name=data.get('first_name'),
                last_name=data.get('last_name'),
                date_of_birth=data.get('date_of_birth'),
                academic_year=data.get('academic_year'),
                requested_class=data.get('requested_class'),
                primary_guardian_name=data.get('primary_guardian_name'),
                primary_guardian_phone=data.get('primary_guardian_phone'),
                middle_name=data.get('middle_name', ''),
                gender=data.get('gender', AdmissionApplication.GenderChoices.NOT_SPECIFIED),
                blood_group=data.get('blood_group', AdmissionApplication.BloodGroupChoices.UNKNOWN),
                email=data.get('email', ''),
                mobile_number=data.get('mobile_number', ''),
                address_line1=data.get('address_line1', ''),
                address_line2=data.get('address_line2', ''),
                city=data.get('city', ''),
                state=data.get('state', ''),
                postal_code=data.get('postal_code', ''),
                previous_school=data.get('previous_school', ''),
                previous_class=data.get('previous_class', ''),
                primary_guardian_relation=data.get('primary_guardian_relation', AdmissionApplication.GuardianRelationChoices.FATHER),
                primary_guardian_email=data.get('primary_guardian_email', ''),
                primary_guardian_occupation=data.get('primary_guardian_occupation', ''),
                secondary_guardian_name=data.get('secondary_guardian_name', ''),
                secondary_guardian_relation=data.get('secondary_guardian_relation', ''),
                secondary_guardian_phone=data.get('secondary_guardian_phone', ''),
                secondary_guardian_email=data.get('secondary_guardian_email', ''),
                secondary_guardian_occupation=data.get('secondary_guardian_occupation', ''),
                admission_category=data.get('admission_category', AdmissionApplication.CategoryChoices.GENERAL),
                application_date=data.get('application_date'),
                enquiry=data.get('enquiry'),
                internal_remarks=data.get('internal_remarks', ''),
                user=request.user,
            )
            serializer = AdmissionApplicationDetailSerializer(app)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise ValidationError(e.message_dict)
            raise ValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            updated = update_admission_application(instance.id, user=request.user, **request.data)
            serializer = AdmissionApplicationDetailSerializer(updated)
            return Response(serializer.data)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise ValidationError(e.message_dict)
            raise ValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.status != AdmissionApplication.StatusChoices.DRAFT:
            raise ValidationError("Only DRAFT applications can be deleted.")
        app_num = instance.application_number
        instance.delete()
        log_activity(
            actor=request.user,
            action=ActionChoices.DELETE,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionApplication',
            entity_display=app_num,
            description=f"Deleted draft admission application {app_num}."
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], url_path='submit')
    def submit(self, request, pk=None):
        """Submit a draft application for review."""
        app = submit_admission_application(pk, user=request.user)
        return Response(AdmissionApplicationDetailSerializer(app).data)

    @action(detail=True, methods=['post'], url_path='review')
    def review(self, request, pk=None):
        """Update review state (UNDER_REVIEW, DOCUMENTS_PENDING, VERIFIED)."""
        target_status = request.data.get('status')
        remarks = request.data.get('remarks', '')
        app = review_admission_application(pk, target_status=target_status, remarks=remarks, user=request.user)
        return Response(AdmissionApplicationDetailSerializer(app).data)

    @action(detail=True, methods=['post'], url_path='decision')
    def decision(self, request, pk=None):
        """Record formal admission decision: ACCEPTED, REJECTED, WAITLISTED, WITHDRAWN."""
        dec = request.data.get('decision')
        rejection_reason = request.data.get('rejection_reason', '')
        remarks = request.data.get('remarks', '')
        app = decide_admission_application(
            pk,
            decision=dec,
            rejection_reason=rejection_reason,
            remarks=remarks,
            user=request.user
        )
        return Response(AdmissionApplicationDetailSerializer(app).data)

    @action(detail=True, methods=['post'], url_path='confirm')
    def confirm(self, request, pk=None):
        """
        Confirm admission and convert applicant to active student & enrolment.
        """
        data = request.data
        result = confirm_admission_and_convert_student(
            pk,
            section_id=data.get('section_id'),
            family_workflow=data.get('family_workflow', 'NEW'),
            existing_family_id=data.get('existing_family_id'),
            family_label=data.get('family_label', ''),
            capacity_override=data.get('capacity_override', False),
            capacity_override_reason=data.get('capacity_override_reason', ''),
            user=request.user,
        )

        return Response({
            "message": "Admission confirmed and student successfully enrolled.",
            "student_id": str(result['student'].id),
            "admission_number": result['student'].admission_number,
            "enrolment_id": str(result['enrolment'].id),
            "invitation_token": result['raw_token'],
            "invitation_id": str(result['invitation'].id),
            "application": AdmissionApplicationDetailSerializer(result['application']).data,
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='export')
    def export_csv(self, request):
        """Export filtered applications to CSV."""
        apps = self.get_queryset()
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="admission_applications.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Application Number', 'Applicant Name', 'Date of Birth', 'Gender',
            'Academic Year', 'Requested Class', 'Category', 'Status',
            'Primary Guardian', 'Guardian Phone', 'Application Date', 'Enrolled Student Admission No'
        ])

        for a in apps:
            writer.writerow([
                sanitize_csv_cell(a.application_number),
                sanitize_csv_cell(a.applicant_full_name),
                sanitize_csv_cell(a.date_of_birth),
                sanitize_csv_cell(a.get_gender_display()),
                sanitize_csv_cell(a.academic_year.name if a.academic_year else ''),
                sanitize_csv_cell(a.requested_class.name if a.requested_class else ''),
                sanitize_csv_cell(a.get_admission_category_display()),
                sanitize_csv_cell(a.get_status_display()),
                sanitize_csv_cell(a.primary_guardian_name),
                sanitize_csv_cell(a.primary_guardian_phone),
                sanitize_csv_cell(a.application_date),
                sanitize_csv_cell(a.student.admission_number if a.student else 'N/A'),
            ])

        log_activity(
            actor=request.user,
            action=ActionChoices.EXPORT,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionApplication',
            description=f"Exported {apps.count()} admission applications to CSV."
        )

        return response


# ==============================================================================
# 4. Documents & Verification
# ==============================================================================

class AdmissionDocumentUploadView(APIView):
    permission_classes = [IsSchoolAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, application_id):
        file_obj = request.FILES.get('file')
        if not file_obj:
            raise ValidationError({"file": "No document file was uploaded."})

        doc = upload_admission_document(
            application_id=application_id,
            file=file_obj,
            document_type=request.data.get('document_type', AdmissionDocument.DocumentType.OTHER),
            title=request.data.get('title', file_obj.name),
            user=request.user,
        )
        return Response(AdmissionDocumentSerializer(doc).data, status=status.HTTP_201_CREATED)


class AdmissionDocumentVerifyView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request, pk):
        verification_status = request.data.get('verification_status')
        remarks = request.data.get('verification_remarks', '')
        doc = verify_admission_document(
            document_id=pk,
            verification_status=verification_status,
            verification_remarks=remarks,
            user=request.user,
        )
        return Response(AdmissionDocumentSerializer(doc).data, status=status.HTTP_200_OK)


class AdmissionDocumentDownloadView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request, pk):
        try:
            doc = AdmissionDocument.objects.get(id=pk)
        except AdmissionDocument.DoesNotExist:
            raise Http404("Document does not exist.")

        if not doc.file:
            raise Http404("Physical document file not found on server.")

        try:
            file_handle = doc.file.open('rb')
        except FileNotFoundError:
            raise Http404("Physical document file not found on server.")

        response = FileResponse(file_handle, content_type=doc.mime_type or 'application/octet-stream')
        response['Content-Disposition'] = f'inline; filename="{os.path.basename(doc.file.name)}"'
        return response


# ==============================================================================
# 5. Assessments & Interviews
# ==============================================================================

class AdmissionAssessmentView(APIView):
    permission_classes = [IsSchoolAdmin]

    def post(self, request, application_id):
        data = request.data
        assessment = schedule_admission_assessment(
            application_id=application_id,
            assessment_type=data.get('assessment_type', AdmissionAssessment.AssessmentType.ENTRANCE_TEST),
            title=data.get('title'),
            scheduled_date=data.get('scheduled_date'),
            scheduled_time=data.get('scheduled_time'),
            max_marks=data.get('max_marks'),
            conducted_by=data.get('conducted_by', ''),
            remarks=data.get('remarks', ''),
            user=request.user,
        )
        return Response(AdmissionAssessmentSerializer(assessment).data, status=status.HTTP_201_CREATED)


class AdmissionAssessmentDetailView(APIView):
    permission_classes = [IsSchoolAdmin]

    def patch(self, request, pk):
        data = request.data
        assessment = record_admission_assessment_result(
            assessment_id=pk,
            outcome=data.get('outcome'),
            marks_obtained=data.get('marks_obtained'),
            qualitative_result=data.get('qualitative_result', ''),
            remarks=data.get('remarks', ''),
            user=request.user,
        )
        return Response(AdmissionAssessmentSerializer(assessment).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        assessment = AdmissionAssessment.objects.get(id=pk)
        title = assessment.title
        app_num = assessment.application.application_number
        assessment.delete()
        log_activity(
            actor=request.user,
            action=ActionChoices.DELETE,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionAssessment',
            entity_display=f"{title} ({app_num})",
            description=f"Deleted assessment '{title}' for application {app_num}."
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


# ==============================================================================
# 6. Class Capacity Management
# ==============================================================================

class ClassCapacityView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        academic_year_id = request.query_params.get('academic_year')
        class_grade_id = request.query_params.get('class_grade')

        if academic_year_id and class_grade_id:
            status_data = get_class_capacity_status(academic_year_id, class_grade_id)
            return Response(status_data, status=status.HTTP_200_OK)

        qs = ClassCapacity.objects.select_related('academic_year', 'class_grade').all()
        if academic_year_id:
            qs = qs.filter(academic_year_id=academic_year_id)
        serializer = ClassCapacitySerializer(qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        data = request.data
        cap = set_class_capacity(
            academic_year_id=data.get('academic_year'),
            class_grade_id=data.get('class_grade'),
            max_capacity=data.get('max_capacity'),
            user=request.user,
        )
        return Response(ClassCapacitySerializer(cap).data, status=status.HTTP_200_OK)


# ==============================================================================
# 7. Student Invitations (Management & Public Acceptance)
# ==============================================================================

class StudentInvitationManagementView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request, student_id):
        invitation = get_student_invitation_by_student_id(student_id)
        if not invitation:
            return Response({'invitation': None}, status=status.HTTP_200_OK)
        return Response(StudentInvitationSerializer(invitation).data, status=status.HTTP_200_OK)

    def post(self, request, student_id):
        """Action handler: generate, regenerate, or revoke."""
        action_type = request.data.get('action', 'generate')
        if action_type == 'generate':
            from students.models import Student
            student = Student.objects.get(id=student_id)
            invitation, raw_token = create_student_invitation(student=student, user=request.user)
            return Response({
                'invitation': StudentInvitationSerializer(invitation).data,
                'raw_token': raw_token,
                'invite_link': f"/student-invite/{raw_token}"
            }, status=status.HTTP_201_CREATED)
        elif action_type == 'regenerate':
            invitation, raw_token = regenerate_student_invitation(student_id, user=request.user)
            return Response({
                'invitation': StudentInvitationSerializer(invitation).data,
                'raw_token': raw_token,
                'invite_link': f"/student-invite/{raw_token}"
            }, status=status.HTTP_200_OK)
        elif action_type == 'revoke':
            count = revoke_student_invitation(student_id, user=request.user)
            return Response({'revoked_count': count}, status=status.HTTP_200_OK)
        else:
            raise ValidationError(f"Invalid invitation action '{action_type}'.")


class StudentInvitationValidateView(APIView):
    """Public token verification endpoint (checks expiry and status without logging in)."""
    permission_classes = [AllowAny]

    def get(self, request, token):
        try:
            invitation = validate_student_invitation_token(token)
            student = invitation.student
            return Response({
                'valid': True,
                'student_name': student.full_name,
                'admission_number': student.admission_number,
                'email': student.email,
                'expires_at': invitation.expires_at,
            }, status=status.HTTP_200_OK)
        except ValidationError as e:
            msg = e.messages[0] if hasattr(e, 'messages') else str(e)
            return Response({'valid': False, 'message': msg}, status=status.HTTP_400_BAD_REQUEST)


class StudentInvitationAcceptView(APIView):
    """Public account registration endpoint using one-time cryptographically secure token."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = StudentInvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = accept_student_invitation(
            raw_token=serializer.validated_data['token'],
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )

        return Response({
            'message': 'Account created successfully. You can now log in.',
            'username': user.username,
        }, status=status.HTTP_201_CREATED)


# ==============================================================================
# 8. Public Admission Forms (Options, Enquiries & Applications)
# ==============================================================================

def check_public_rate_limit(request, action_key, max_requests=5, window_seconds=600):
    """
    In-memory / cache-based IP rate limiter for unauthenticated public endpoints.
    Returns (is_allowed, ip_address).
    """
    ip = get_client_ip(request) or '127.0.0.1'
    cache_key = f"admissions_rate_limit:{action_key}:{ip}"
    current_count = cache.get(cache_key, 0)
    if current_count >= max_requests:
        return False, ip
    cache.set(cache_key, current_count + 1, timeout=window_seconds)
    return True, ip


def check_honeypot(request):
    """
    Spam detection using hidden honeypot fields.
    Returns True if spam bot filled the honeypot.
    """
    for field in ['hp_field', 'website_url', 'company_name']:
        val = request.data.get(field)
        if val and str(val).strip():
            return True
    return False


class PublicAdmissionOptionsView(APIView):
    """
    Public configuration and options for prospective applicants.
    Exposes active academic years, available class grades, and document categories.
    No administrative or sensitive information is exposed.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        from school_settings.models import SchoolProfile
        from academics.models import AcademicYear, ClassGrade

        school = SchoolProfile.objects.first()
        school_data = {
            'name': school.name if school else 'School ERP',
            'logo_url': school.logo.url if (school and school.logo) else None,
            'address': school.address if school else '',
            'contact_number': school.contact_number if school else '',
            'email': school.email if school else '',
            'website': school.website if school else '',
            'description': school.description if school else '',
        }

        # Academic years (ordered with active first, then chronological)
        academic_years = [
            {
                'id': str(y.id),
                'name': y.name,
                'is_active': y.is_active,
                'start_date': str(y.start_date),
                'end_date': str(y.end_date),
            }
            for y in AcademicYear.objects.all().order_by('-is_active', '-start_date')
        ]

        # Class Grades
        classes = [
            {
                'id': str(c.id),
                'name': c.name,
                'display_order': c.display_order,
            }
            for c in ClassGrade.objects.all().order_by('display_order', 'name')
        ]

        return Response({
            'school_profile': school_data,
            'academic_years': academic_years,
            'classes': classes,
            'document_types': [
                {'value': k, 'label': v} for k, v in AdmissionDocument.DocumentType.choices
            ],
            'admission_categories': [
                {'value': k, 'label': v} for k, v in AdmissionApplication.CategoryChoices.choices
            ],
            'gender_choices': [
                {'value': k, 'label': v} for k, v in AdmissionApplication.GenderChoices.choices
            ],
            'blood_group_choices': [
                {'value': k, 'label': v} for k, v in AdmissionApplication.BloodGroupChoices.choices
            ],
            'guardian_relation_choices': [
                {'value': k, 'label': v} for k, v in AdmissionApplication.GuardianRelationChoices.choices
            ],
        }, status=status.HTTP_200_OK)


class PublicAdmissionEnquiryView(APIView):
    """
    Publicly accessible endpoint for prospective parents/guardians to submit enquiries.
    Guarded by honeypot anti-spam, IP rate limiting, and 15-minute duplicate submission check.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        # 1. Anti-spam honeypot
        if check_honeypot(request):
            return Response(
                {'error': 'Spam detected. Submission rejected.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 2. IP rate limit (max 5 submissions per 10 minutes per IP)
        allowed, ip = check_public_rate_limit(request, 'public_enquiry', max_requests=5, window_seconds=600)
        if not allowed:
            return Response(
                {'error': 'Too many submissions from this connection. Please wait 10 minutes before submitting another enquiry.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        # 3. Validate input
        serializer = PublicAdmissionEnquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 4. Check for duplicate recent submission within 15 minutes
        fifteen_mins_ago = timezone.now() - datetime.timedelta(minutes=15)
        recent_dup = AdmissionEnquiry.objects.filter(
            student_name__iexact=data['student_name'].strip(),
            contact_number=data['contact_number'].strip(),
            academic_year=data['academic_year'],
            created_at__gte=fifteen_mins_ago
        ).first()

        if recent_dup:
            return Response({
                'duplicate': True,
                'enquiry_number': recent_dup.enquiry_number,
                'student_name': recent_dup.student_name,
                'message': f"An enquiry for '{recent_dup.student_name}' was already submitted recently (Reference #{recent_dup.enquiry_number}). Our admissions office will get in touch with you shortly.",
            }, status=status.HTTP_200_OK)

        # 5. Create enquiry
        try:
            enquiry = create_admission_enquiry(
                student_name=data['student_name'],
                parent_name=data['parent_name'],
                contact_number=data['contact_number'],
                academic_year=data['academic_year'],
                requested_class=data['requested_class'],
                email=data.get('email', ''),
                enquiry_source=AdmissionEnquiry.SourceChoices.WEBSITE,
                remarks=data.get('remarks', ''),
                user=None,
            )
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise ValidationError(e.message_dict)
            raise ValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})

        log_activity(
            actor=None,
            action=ActionChoices.CREATE,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionEnquiry',
            entity_id=str(enquiry.id),
            entity_display=f"{enquiry.enquiry_number} - {enquiry.student_name}",
            description=f"Public website enquiry submitted by {enquiry.parent_name} for student {enquiry.student_name} (Enquiry #{enquiry.enquiry_number}).",
            request=request,
        )

        return Response({
            'success': True,
            'enquiry_number': enquiry.enquiry_number,
            'student_name': enquiry.student_name,
            'parent_name': enquiry.parent_name,
            'requested_class_name': enquiry.requested_class.name,
            'academic_year_name': enquiry.academic_year.name,
            'message': f"Thank you! Your enquiry has been received successfully. Your enquiry reference number is {enquiry.enquiry_number}.",
        }, status=status.HTTP_201_CREATED)


class PublicAdmissionApplicationView(APIView):
    """
    Publicly accessible endpoint for parents/guardians to submit admission applications and upload documents.
    Enforces honeypot spam protection, IP rate limiting, duplicate active application prevention,
    and transitions application directly to SUBMITTED status for School Admin review.
    """
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        # 1. Anti-spam honeypot
        if check_honeypot(request):
            return Response(
                {'error': 'Spam detected. Submission rejected.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 2. IP rate limit (max 5 submissions per hour per IP)
        allowed, ip = check_public_rate_limit(request, 'public_application', max_requests=5, window_seconds=3600)
        if not allowed:
            return Response(
                {'error': 'Too many application submissions from this connection. Please try again later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        # 3. Validate input
        serializer = PublicAdmissionApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 4. Atomic creation, document upload, and submission
        try:
            with transaction.atomic():
                app = create_admission_application(
                    first_name=data['first_name'],
                    middle_name=data.get('middle_name', ''),
                    last_name=data['last_name'],
                    date_of_birth=data['date_of_birth'],
                    academic_year=data['academic_year'],
                    requested_class=data['requested_class'],
                    primary_guardian_name=data['primary_guardian_name'],
                    primary_guardian_phone=data['primary_guardian_phone'],
                    gender=data.get('gender', AdmissionApplication.GenderChoices.NOT_SPECIFIED),
                    blood_group=data.get('blood_group', AdmissionApplication.BloodGroupChoices.UNKNOWN),
                    email=data.get('email', ''),
                    mobile_number=data.get('mobile_number', ''),
                    address_line1=data.get('address_line1', ''),
                    address_line2=data.get('address_line2', ''),
                    city=data.get('city', ''),
                    state=data.get('state', ''),
                    postal_code=data.get('postal_code', ''),
                    previous_school=data.get('previous_school', ''),
                    previous_class=data.get('previous_class', ''),
                    primary_guardian_relation=data.get('primary_guardian_relation', AdmissionApplication.GuardianRelationChoices.FATHER),
                    primary_guardian_email=data.get('primary_guardian_email', ''),
                    primary_guardian_occupation=data.get('primary_guardian_occupation', ''),
                    secondary_guardian_name=data.get('secondary_guardian_name', ''),
                    secondary_guardian_relation=data.get('secondary_guardian_relation', ''),
                    secondary_guardian_phone=data.get('secondary_guardian_phone', ''),
                    secondary_guardian_email=data.get('secondary_guardian_email', ''),
                    secondary_guardian_occupation=data.get('secondary_guardian_occupation', ''),
                    admission_category=data.get('admission_category', AdmissionApplication.CategoryChoices.GENERAL),
                    internal_remarks="Submitted via Public Online Admission Application Form.",
                    user=None,
                )

                # Upload attached documents
                uploaded_doc_count = 0
                for key, file_obj in request.FILES.items():
                    doc_type = None
                    for choice_val, _ in AdmissionDocument.DocumentType.choices:
                        if choice_val.lower() in key.lower():
                            doc_type = choice_val
                            break
                    if not doc_type:
                        doc_type = request.data.get(f'type_{key}') or request.data.get(f'document_type_{key}') or AdmissionDocument.DocumentType.OTHER

                    title = request.data.get(f'title_{key}') or file_obj.name
                    upload_admission_document(
                        application_id=app.id,
                        file=file_obj,
                        document_type=doc_type,
                        title=title,
                        user=None
                    )
                    uploaded_doc_count += 1

                # Transition application from DRAFT to SUBMITTED
                app = submit_admission_application(app.id, user=None)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise ValidationError(e.message_dict)
            raise ValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})

        # Log activity
        log_activity(
            actor=None,
            action=ActionChoices.CREATE,
            module=ModuleChoices.ADMISSIONS,
            entity_type='AdmissionApplication',
            entity_id=str(app.id),
            entity_display=f"{app.application_number} - {app.applicant_full_name}",
            description=f"Public online application {app.application_number} submitted for applicant '{app.applicant_full_name}' with {uploaded_doc_count} document(s).",
            request=request,
        )

        return Response({
            'success': True,
            'application_number': app.application_number,
            'applicant_full_name': app.applicant_full_name,
            'requested_class_name': app.requested_class.name,
            'academic_year_name': app.academic_year.name,
            'status': app.status,
            'uploaded_documents_count': uploaded_doc_count,
            'message': f"Application submitted successfully! Your application reference number is {app.application_number}. Please keep this number for all future inquiries.",
        }, status=status.HTTP_201_CREATED)

