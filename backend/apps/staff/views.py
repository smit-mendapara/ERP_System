from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError

from accounts.permissions import IsSchoolAdmin, IsSchoolAdminOrReadOnly
from .models import (
    StaffCategory,
    Department,
    Designation,
    Staff,
    ClassTeacherAssignment,
    SubjectTeacherAssignment
)
from .selectors import (
    list_staff_categories,
    list_departments,
    list_designations,
    list_staff,
    get_staff_by_id,
    list_class_teacher_assignments,
    list_subject_teacher_assignments
)
from .serializers import (
    StaffCategorySerializer,
    DepartmentSerializer,
    DesignationSerializer,
    StaffListSerializer,
    StaffDetailSerializer,
    StaffCreateUpdateSerializer,
    StaffInvitationAcceptSerializer,
    ClassTeacherAssignmentSerializer,
    SubjectTeacherAssignmentSerializer
)
from .services import (
    create_staff_member,
    update_staff_member,
    regenerate_staff_invitation,
    revoke_staff_invitation,
    validate_invitation_token,
    accept_staff_invitation,
    assign_class_teacher,
    assign_subject_teacher
)


class StaffCategoryViewSet(viewsets.ModelViewSet):
    """
    CRUD management of staff categories (e.g. Teacher, Principal, Accountant).
    Allows school admins to configure categories and flag them as teaching or non-teaching.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = StaffCategorySerializer

    def get_queryset(self):
        is_active = self.request.query_params.get('is_active')
        is_teaching = self.request.query_params.get('is_teaching')
        active_bool = None
        teaching_bool = None
        if is_active is not None:
            active_bool = is_active.lower() in ('true', '1')
        if is_teaching is not None:
            teaching_bool = is_teaching.lower() in ('true', '1')
        return list_staff_categories(is_active=active_bool, is_teaching=teaching_bool)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except (DjangoValidationError, ProtectedError) as e:
            msg = e.messages[0] if hasattr(e, 'messages') else "Cannot delete this category because staff members depend on it. Please deactivate it instead."
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)


class DepartmentViewSet(viewsets.ModelViewSet):
    """
    CRUD management of school departments (e.g. Mathematics, Science, Administration).
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = DepartmentSerializer

    def get_queryset(self):
        is_active = self.request.query_params.get('is_active')
        active_bool = None
        if is_active is not None:
            active_bool = is_active.lower() in ('true', '1')
        return list_departments(is_active=active_bool)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except (DjangoValidationError, ProtectedError) as e:
            msg = e.messages[0] if hasattr(e, 'messages') else "Cannot delete this department because historical staff records or designations depend on it. Please deactivate it instead."
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)


class DesignationViewSet(viewsets.ModelViewSet):
    """
    CRUD management of designations / job titles (e.g. Senior Teacher, Head of Department).
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    serializer_class = DesignationSerializer

    def get_queryset(self):
        department_id = self.request.query_params.get('department')
        is_active = self.request.query_params.get('is_active')
        active_bool = None
        if is_active is not None:
            active_bool = is_active.lower() in ('true', '1')
        return list_designations(department_id=department_id, is_active=active_bool)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except (DjangoValidationError, ProtectedError) as e:
            msg = e.messages[0] if hasattr(e, 'messages') else "Cannot delete this designation because staff records depend on it. Please deactivate it instead."
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)


class StaffViewSet(viewsets.ModelViewSet):
    """
    Staff management viewset providing CRUD, search, filtering, and login invitation workflows.
    """
    permission_classes = [IsSchoolAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        params = self.request.query_params
        search = params.get('search')
        category_id = params.get('category')
        department_id = params.get('department')
        designation_id = params.get('designation')
        employment_type = params.get('employment_type')
        employment_status = params.get('employment_status')
        is_active_param = params.get('is_active')
        is_teaching_param = params.get('is_teaching')

        active_bool = None
        if is_active_param is not None:
            active_bool = is_active_param.lower() in ('true', '1')

        teaching_bool = None
        if is_teaching_param is not None:
            teaching_bool = is_teaching_param.lower() in ('true', '1')

        return list_staff(
            search=search,
            category_id=category_id,
            department_id=department_id,
            designation_id=designation_id,
            employment_type=employment_type,
            employment_status=employment_status,
            is_active=active_bool,
            is_teaching=teaching_bool
        )

    def get_serializer_class(self):
        if self.action == 'list':
            return StaffListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return StaffCreateUpdateSerializer
        return StaffDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = StaffCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        photo = request.FILES.get('photo')
        try:
            staff, invitation, raw_token = create_staff_member(
                staff_data=serializer.validated_data,
                photo=photo
            )
        except DjangoValidationError as e:
            raise DRFValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

        detail_data = StaffDetailSerializer(staff, context={'request': request}).data
        detail_data['invitation'] = {
            'id': str(invitation.id),
            'token': raw_token,
            'link': f"/staff-invite/{raw_token}",
            'expires_at': invitation.expires_at,
            'status': invitation.status
        }
        return Response(detail_data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = StaffCreateUpdateSerializer(instance, data=request.data, partial=kwargs.get('partial', False))
        serializer.is_valid(raise_exception=True)

        photo = request.FILES.get('photo')
        try:
            updated_staff = update_staff_member(
                staff_instance=instance,
                staff_data=serializer.validated_data,
                photo=photo
            )
        except DjangoValidationError as e:
            raise DRFValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

        return Response(StaffDetailSerializer(updated_staff, context={'request': request}).data)

    def destroy(self, request, *args, **kwargs):
        """Soft-deactivate staff member instead of hard deletion."""
        instance = self.get_object()
        instance.is_active = False
        instance.employment_status = Staff.EmploymentStatus.TERMINATED
        instance.save(update_fields=['is_active', 'employment_status', 'updated_at'])
        return Response({'message': 'Staff member deactivated safely.'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='deactivate')
    def deactivate(self, request, pk=None):
        instance = self.get_object()
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])
        return Response({'message': f"Staff member '{instance.full_name}' deactivated successfully.", 'is_active': False})

    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, pk=None):
        instance = self.get_object()
        instance.is_active = True
        instance.save(update_fields=['is_active', 'updated_at'])
        return Response({'message': f"Staff member '{instance.full_name}' activated successfully.", 'is_active': True})

    @action(detail=True, methods=['post'], url_path='generate-invitation')
    def generate_invitation(self, request, pk=None):
        """Regenerate or issue a fresh 24h invitation token."""
        instance = self.get_object()
        try:
            invitation, raw_token = regenerate_staff_invitation(instance)
            return Response({
                'invitation_id': str(invitation.id),
                'token': raw_token,
                'link': f"/staff-invite/{raw_token}",
                'expires_at': invitation.expires_at,
                'status': invitation.status,
                'role_group_name': invitation.role_group_name
            }, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            raise DRFValidationError(e.messages if hasattr(e, 'messages') else str(e))

    @action(detail=True, methods=['post'], url_path='revoke-invitation')
    def revoke_invitation(self, request, pk=None):
        """Revoke any pending invitations for this staff member."""
        instance = self.get_object()
        revoke_staff_invitation(instance)
        return Response({'message': 'Pending invitations revoked successfully.'}, status=status.HTTP_200_OK)


class StaffInvitationValidateView(APIView):
    """
    Public endpoint to validate an invitation token before rendering the public setup page.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        token = request.query_params.get('token')
        if not token:
            return Response({'valid': False, 'detail': 'Missing invitation token.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            invitation = validate_invitation_token(token)
            staff = invitation.staff
            return Response({
                'valid': True,
                'staff_name': staff.full_name,
                'email': staff.email,
                'category_name': staff.category.name if staff.category else None,
                'designation_name': staff.designation.name if staff.designation else None,
                'department_name': staff.department.name if staff.department else None,
                'role_group': invitation.role_group_name
            }, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({'valid': False, 'detail': str(e.messages[0] if hasattr(e, 'messages') else e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffInvitationAcceptView(APIView):
    """
    Public endpoint for staff member to accept invitation, choose username and password,
    and create their linked user account.
    """
    permission_classes = [AllowAny]

    @extend_schema(request=StaffInvitationAcceptSerializer)
    def post(self, request):
        serializer = StaffInvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data['token']
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']

        try:
            user, staff = accept_staff_invitation(
                raw_token=token,
                username=username,
                password=password
            )
            return Response({
                'success': True,
                'message': 'Account created successfully! You can now log in with your credentials.',
                'username': user.username
            }, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise DRFValidationError(e.message_dict)
            raise DRFValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})


class ClassTeacherAssignmentViewSet(viewsets.ModelViewSet):
    """
    CRUD management of academic-year-specific Class Teacher assignments.
    At most one Class Teacher per section per academic year.
    Restricted to School Admins.
    """
    permission_classes = [IsSchoolAdmin]
    serializer_class = ClassTeacherAssignmentSerializer

    def get_queryset(self):
        academic_year_id = self.request.query_params.get('academic_year')
        teacher_id = self.request.query_params.get('teacher')
        section_id = self.request.query_params.get('section')
        return list_class_teacher_assignments(
            academic_year_id=academic_year_id,
            teacher_id=teacher_id,
            section_id=section_id
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            assignment = assign_class_teacher(
                academic_year=serializer.validated_data['academic_year'],
                section=serializer.validated_data['section'],
                teacher=serializer.validated_data['teacher']
            )
            return Response(
                ClassTeacherAssignmentSerializer(assignment).data,
                status=status.HTTP_201_CREATED
            )
        except DjangoValidationError as e:
            raise DRFValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)


class SubjectTeacherAssignmentViewSet(viewsets.ModelViewSet):
    """
    CRUD management of academic-year-specific Subject Teacher assignments.
    Prevents conflicting teacher assignments per section & subject.
    Restricted to School Admins.
    """
    permission_classes = [IsSchoolAdmin]
    serializer_class = SubjectTeacherAssignmentSerializer

    def get_queryset(self):
        academic_year_id = self.request.query_params.get('academic_year')
        academic_class_id = self.request.query_params.get('academic_class')
        section_id = self.request.query_params.get('section')
        subject_id = self.request.query_params.get('subject')
        teacher_id = self.request.query_params.get('teacher')

        return list_subject_teacher_assignments(
            academic_year_id=academic_year_id,
            academic_class_id=academic_class_id,
            section_id=section_id,
            subject_id=subject_id,
            teacher_id=teacher_id
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            assignment = assign_subject_teacher(
                academic_year=serializer.validated_data['academic_year'],
                academic_class=serializer.validated_data['academic_class'],
                section=serializer.validated_data['section'],
                subject=serializer.validated_data['subject'],
                teacher=serializer.validated_data['teacher']
            )
            return Response(
                SubjectTeacherAssignmentSerializer(assignment).data,
                status=status.HTTP_201_CREATED
            )
        except DjangoValidationError as e:
            raise DRFValidationError(e.message_dict if hasattr(e, 'message_dict') else e.messages)

