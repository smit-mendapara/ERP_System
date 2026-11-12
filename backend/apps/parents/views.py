from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsSchoolAdmin, IsSchoolAdminOrSuperAdmin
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
    delete_student_guardian_relationship
)


class FamilyViewSet(viewsets.ModelViewSet):
    """
    CRUD management of Family units in the School ERP.
    Guarded strictly for School Admin users.
    """
    permission_classes = [IsAuthenticated, IsSchoolAdminOrSuperAdmin]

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
    permission_classes = [IsAuthenticated, IsSchoolAdminOrSuperAdmin]
    serializer_class = GuardianSerializer
    queryset = Guardian.objects.all().order_by('full_name')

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
    permission_classes = [IsAuthenticated, IsSchoolAdminOrSuperAdmin]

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
