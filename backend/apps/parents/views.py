from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsSchoolAdmin, IsSchoolAdminOrSuperAdmin, IsSchoolAdminOrReadOnly
from .models import Family, Guardian, StudentGuardian
from .selectors import (
    list_families,
    get_family_detail,
    search_families_for_admission,
    list_family_students,
    list_guardians_for_student
)
from .serializers import (
    FamilyListSerializer,
    FamilyDetailSerializer,
    FamilySearchAdmissionSerializer,
    GuardianSerializer,
    GuardianInvitationSerializer,
    GuardianInvitationAcceptSerializer,
    ChangePrimaryGuardianSerializer,
    UpdateRelationshipSerializer,
    StudentGuardianRelationshipItemSerializer
)
from .services import (
    create_family_with_guardians,
    change_family_primary_guardian,
    add_guardian_to_family,
    remove_guardian_from_family,
    update_guardian,
    toggle_guardian_status,
    toggle_family_status,
    update_student_guardian_relationship,
    delete_student_guardian_relationship,
    create_guardian_invitation,
    regenerate_guardian_invitation,
    revoke_guardian_invitation,
    get_guardian_latest_invitation,
    validate_guardian_invitation_token,
    accept_guardian_invitation,
)


class FamilyViewSet(viewsets.ModelViewSet):
    """
    CRUD management of Family units in the School ERP.
    Guarded strictly for School Admin users for modifications, read-only for teachers.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdminOrReadOnly]

    def get_permissions(self):
        if self.action in ['create', 'destroy', 'change_primary', 'toggle_status', 'add_guardian', 'remove_guardian']:
            return [IsAuthenticated(), IsSchoolAdminOrSuperAdmin()]
        return [IsAuthenticated(), IsSchoolAdminOrReadOnly()]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FamilyDetailSerializer
        if self.action == 'search_admission':
            return FamilySearchAdmissionSerializer
        return FamilyListSerializer

    def get_queryset(self):
        search = self.request.query_params.get('search', '').strip() or None
        is_active_param = self.request.query_params.get('is_active')
        is_active = None
        if is_active_param is not None:
            is_active = is_active_param.lower() in ['true', '1']
        return list_families(search=search, is_active=is_active)

    def get_object(self):
        return get_family_detail(self.kwargs.get('pk'))

    def create(self, request, *args, **kwargs):
        family_label = request.data.get('family_label', '')
        guardians_data = request.data.get('guardians', [])
        primary_idx = int(request.data.get('primary_guardian_index', 0))

        family = create_family_with_guardians(
            family_label=family_label,
            guardians_data=guardians_data,
            primary_guardian_index=primary_idx
        )
        return Response(FamilyDetailSerializer(family).data, status=status.HTTP_201_CREATED)

    @extend_schema(responses={200: FamilySearchAdmissionSerializer(many=True)})
    @action(detail=False, methods=['get'], url_path='search-admission')
    def search_admission(self, request):
        """Search families for Option B sibling admission."""
        query = request.query_params.get('q', '').strip()
        results = search_families_for_admission(query)
        return Response(FamilySearchAdmissionSerializer(results, many=True).data, status=status.HTTP_200_OK)

    @extend_schema(request=ChangePrimaryGuardianSerializer, responses={200: FamilyDetailSerializer})
    @action(detail=True, methods=['post'], url_path='change-primary')
    def change_primary(self, request, pk=None):
        """Atomically change the single primary guardian of this family."""
        serializer = ChangePrimaryGuardianSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        family = change_family_primary_guardian(
            family_id=self.get_object().id,
            new_primary_guardian_id=serializer.validated_data['guardian_id']
        )
        return Response(FamilyDetailSerializer(family).data, status=status.HTTP_200_OK)

    @extend_schema(responses={200: FamilyDetailSerializer})
    @action(detail=True, methods=['post'], url_path='toggle-status')
    def toggle_status(self, request, pk=None):
        """Toggle active/inactive status of family."""
        family = toggle_family_status(self.get_object().id)
        return Response(FamilyDetailSerializer(family).data, status=status.HTTP_200_OK)

    @extend_schema(responses={201: GuardianSerializer})
    @action(detail=True, methods=['post'], url_path='add-guardian')
    def add_guardian(self, request, pk=None):
        """Add a new guardian member to this family."""
        family = self.get_object()
        is_primary = bool(request.data.get('is_primary', False))
        guardian, _ = add_guardian_to_family(
            family_id=family.id,
            guardian_data=request.data,
            is_primary=is_primary
        )
        return Response(GuardianSerializer(guardian).data, status=status.HTTP_201_CREATED)

    @extend_schema(responses={204: None})
    @action(detail=True, methods=['delete'], url_path='guardians/(?P<guardian_id>[^/.]+)')
    def remove_guardian(self, request, pk=None, guardian_id=None):
        """Remove a guardian from this family (prevented if removing primary)."""
        family = self.get_object()
        remove_guardian_from_family(family_id=family.id, guardian_id=guardian_id)
        return Response({"detail": "Guardian removed from family."}, status=status.HTTP_204_NO_CONTENT)


class GuardianViewSet(viewsets.ModelViewSet):
    """
    Direct CRUD management of individual Guardian profile details.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdminOrReadOnly]
    serializer_class = GuardianSerializer
    queryset = Guardian.objects.all().order_by('full_name')

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'toggle_status']:
            return [IsAuthenticated(), IsSchoolAdminOrSuperAdmin()]
        return [IsAuthenticated(), IsSchoolAdminOrReadOnly()]

    def perform_update(self, serializer):
        serializer.instance = update_guardian(
            guardian_id=self.get_object().id,
            **serializer.validated_data
        )

    @extend_schema(responses={200: GuardianSerializer})
    @action(detail=True, methods=['post'], url_path='toggle-status')
    def toggle_status(self, request, pk=None):
        guardian = toggle_guardian_status(self.get_object().id)
        return Response(GuardianSerializer(guardian).data, status=status.HTTP_200_OK)


class StudentGuardiansView(APIView):
    """
    List or add guardians for a specific student.
    GET: /api/v1/students/{student_id}/guardians/
    """
    permission_classes = [IsAuthenticated, IsSchoolAdminOrReadOnly]

    @extend_schema(responses={200: StudentGuardianRelationshipItemSerializer(many=True)})
    def get(self, request, student_id):
        rels = list_guardians_for_student(student_id)
        return Response(StudentGuardianRelationshipItemSerializer(rels, many=True).data, status=status.HTTP_200_OK)


class StudentGuardianRelationshipDetailView(APIView):
    """
    Manage student-specific guardian relationships by (student_id, guardian_id).
    PATCH: /api/v1/students/{student_id}/guardians/{guardian_id}/
    DELETE: /api/v1/students/{student_id}/guardians/{guardian_id}/
    """
    permission_classes = [IsAuthenticated, IsSchoolAdminOrSuperAdmin]

    @extend_schema(request=UpdateRelationshipSerializer, responses={200: StudentGuardianRelationshipItemSerializer})
    def patch(self, request, student_id, guardian_id):
        serializer = UpdateRelationshipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rel = update_student_guardian_relationship(
            student_id=student_id,
            guardian_id=guardian_id,
            relationship_type=serializer.validated_data['relationship_type']
        )
        return Response(StudentGuardianRelationshipItemSerializer(rel).data, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, student_id, guardian_id):
        delete_student_guardian_relationship(student_id=student_id, guardian_id=guardian_id)
        return Response({"detail": "Relationship removed."}, status=status.HTTP_204_NO_CONTENT)


class RelationshipDirectView(APIView):
    """
    Direct access to relationship operations by relationship UUID.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdminOrSuperAdmin]

    @extend_schema(request=UpdateRelationshipSerializer, responses={200: StudentGuardianRelationshipItemSerializer})
    def patch(self, request, relationship_id):
        serializer = UpdateRelationshipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rel = StudentGuardian.objects.get(id=relationship_id)
        updated = update_student_guardian_relationship(
            student_id=rel.student_id,
            guardian_id=rel.guardian_id,
            relationship_type=serializer.validated_data['relationship_type']
        )
        return Response(StudentGuardianRelationshipItemSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, relationship_id):
        rel = StudentGuardian.objects.get(id=relationship_id)
        delete_student_guardian_relationship(student_id=rel.student_id, guardian_id=rel.guardian_id)
        return Response({"detail": "Relationship removed."}, status=status.HTTP_204_NO_CONTENT)


# ==============================================================================
# Guardian Account Invitations (Management & Public Acceptance)
# ==============================================================================

class GuardianInvitationManagementView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdminOrSuperAdmin]

    def get(self, request, guardian_id):
        invitation = get_guardian_latest_invitation(guardian_id)
        if not invitation:
            return Response({'invitation': None}, status=status.HTTP_200_OK)
        return Response(GuardianInvitationSerializer(invitation).data, status=status.HTTP_200_OK)

    def post(self, request, guardian_id):
        """Action handler: generate, regenerate, or revoke."""
        action_type = request.data.get('action', 'generate')
        try:
            if action_type == 'generate':
                guardian = get_object_or_404(Guardian, id=guardian_id)
                invitation, raw_token = create_guardian_invitation(guardian=guardian, user=request.user)
                return Response({
                    'invitation': GuardianInvitationSerializer(invitation).data,
                    'raw_token': raw_token,
                    'invite_link': f"/guardian-invite/{raw_token}",
                }, status=status.HTTP_201_CREATED)
            elif action_type == 'regenerate':
                invitation, raw_token = regenerate_guardian_invitation(guardian_id, user=request.user)
                return Response({
                    'invitation': GuardianInvitationSerializer(invitation).data,
                    'raw_token': raw_token,
                    'invite_link': f"/guardian-invite/{raw_token}",
                }, status=status.HTTP_200_OK)
            elif action_type == 'revoke':
                count = revoke_guardian_invitation(guardian_id, user=request.user)
                return Response({'revoked_count': count}, status=status.HTTP_200_OK)
            else:
                raise DRFValidationError({"detail": f"Invalid invitation action '{action_type}'."})
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise DRFValidationError(e.message_dict)
            raise DRFValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})


class GuardianInvitationValidateView(APIView):
    """Public token verification endpoint (checks expiry and status without logging in)."""
    permission_classes = [AllowAny]

    def get(self, request, token):
        try:
            invitation = validate_guardian_invitation_token(token)
            guardian = invitation.guardian
            children = []
            if guardian.family:
                children = [
                    {'id': str(s.id), 'full_name': s.full_name, 'admission_number': s.admission_number}
                    for s in guardian.family.students.all()
                ]
            return Response({
                'valid': True,
                'guardian_name': guardian.full_name,
                'email': guardian.email,
                'mobile_number': guardian.mobile_number,
                'children': children,
                'expires_at': invitation.expires_at,
            }, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            msg = e.messages[0] if hasattr(e, 'messages') else str(e)
            return Response({'valid': False, 'message': msg}, status=status.HTTP_400_BAD_REQUEST)


class GuardianInvitationAcceptView(APIView):
    """Public account registration endpoint using one-time cryptographically secure token."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = GuardianInvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = accept_guardian_invitation(
                raw_token=serializer.validated_data['token'],
                username=serializer.validated_data['username'],
                password=serializer.validated_data['password'],
            )
            return Response({
                'message': 'Guardian account created successfully. You can now log in.',
                'username': user.username,
            }, status=status.HTTP_201_CREATED)
        except DjangoValidationError as e:
            if hasattr(e, 'message_dict'):
                raise DRFValidationError(e.message_dict)
            raise DRFValidationError({'detail': e.messages[0] if hasattr(e, 'messages') else str(e)})
