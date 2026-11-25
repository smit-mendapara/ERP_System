from rest_framework import serializers
from .models import Family, Guardian, FamilyGuardian, StudentGuardian, GuardianInvitation


class GuardianInvitationSerializer(serializers.ModelSerializer):
    effective_status = serializers.CharField(read_only=True)

    class Meta:
        model = GuardianInvitation
        fields = [
            'id',
            'status',
            'effective_status',
            'expires_at',
            'accepted_at',
            'created_at',
        ]
        read_only_fields = fields


class GuardianInvitationAcceptSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    username = serializers.CharField(required=True, max_length=150)
    password = serializers.CharField(required=True, write_only=True, min_length=8)


class GuardianSerializer(serializers.ModelSerializer):
    """
    Standard serializer for Guardian profiles.
    """
    is_primary = serializers.SerializerMethodField()
    has_login = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    latest_invitation = serializers.SerializerMethodField()

    class Meta:
        model = Guardian
        fields = [
            'id',
            'family_id',
            'full_name',
            'mobile_number',
            'email',
            'occupation',
            'address',
            'is_primary',
            'is_active',
            'has_login',
            'username',
            'latest_invitation',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id', 'family_id', 'is_primary', 'has_login', 'username',
            'latest_invitation', 'created_at', 'updated_at',
        ]

    def get_has_login(self, obj):
        return bool(obj.user_id)

    def get_username(self, obj):
        return obj.user.username if obj.user_id and obj.user else None

    def get_latest_invitation(self, obj):
        inv = obj.invitations.first()
        if not inv:
            return None
        return {
            'id': str(inv.id),
            'status': inv.effective_status,
            'expires_at': inv.expires_at,
            'accepted_at': inv.accepted_at,
            'created_at': inv.created_at,
        }

    def get_is_primary(self, obj):
        if not obj.family_id:
            return False
        # If family relationship is pre-fetched
        if hasattr(obj, 'family_memberships'):
            membership = next((m for m in obj.family_memberships.all() if m.family_id == obj.family_id), None)
            if membership:
                return membership.is_primary
        return FamilyGuardian.objects.filter(family_id=obj.family_id, guardian_id=obj.id, is_primary=True).exists()

    def validate_full_name(self, value):
        val = value.strip()
        if not val:
            raise serializers.ValidationError("Full name cannot be blank.")
        return val

    def validate_mobile_number(self, value):
        val = value.strip()
        if not val:
            raise serializers.ValidationError("Mobile number cannot be blank.")
        return val


class FamilyListSerializer(serializers.ModelSerializer):
    """
    Serializer for the Family-centric Guardian Management directory.
    Main Title rule: displays the full name of the primary guardian, NOT the family label.
    """
    display_name = serializers.CharField(read_only=True)
    primary_guardian_name = serializers.SerializerMethodField()
    primary_guardian_mobile = serializers.SerializerMethodField()
    primary_guardian_email = serializers.SerializerMethodField()
    other_guardian_names = serializers.SerializerMethodField()
    children_count = serializers.IntegerField(read_only=True, default=0)
    guardians_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Family
        fields = [
            'id',
            'display_name',
            'primary_guardian_name',
            'primary_guardian_mobile',
            'primary_guardian_email',
            'family_label',
            'other_guardian_names',
            'children_count',
            'guardians_count',
            'is_active',
            'created_at',
            'updated_at',
        ]

    def get_primary_guardian_name(self, obj):
        return obj.primary_guardian.full_name if obj.primary_guardian else "—"

    def get_primary_guardian_mobile(self, obj):
        return obj.primary_guardian.mobile_number if obj.primary_guardian else "—"

    def get_primary_guardian_email(self, obj):
        return obj.primary_guardian.email if obj.primary_guardian else ""

    def get_other_guardian_names(self, obj):
        guardians = list(obj.guardians.all())
        primary_id = obj.primary_guardian_id
        others = [g.full_name for g in guardians if g.id != primary_id]
        return others


class FamilyStudentSummarySerializer(serializers.Serializer):
    """
    Summary of child enrolled in the school belonging to this family.
    """
    id = serializers.UUIDField()
    admission_number = serializers.CharField()
    full_name = serializers.CharField()
    gender = serializers.CharField()
    status = serializers.CharField()
    class_name = serializers.SerializerMethodField()
    section_name = serializers.SerializerMethodField()

    def get_class_name(self, obj):
        current_enrol = obj.current_enrolment
        if current_enrol and current_enrol.academic_class:
            return current_enrol.academic_class.class_grade.name
        return "—"

    def get_section_name(self, obj):
        current_enrol = obj.current_enrolment
        if current_enrol and current_enrol.section:
            return current_enrol.section.name
        return "—"


class StudentGuardianRelationshipItemSerializer(serializers.Serializer):
    """
    Individual guardian-child relationship matrix entry.
    """
    id = serializers.UUIDField()
    relationship_id = serializers.UUIDField(source='id', read_only=True)
    student_id = serializers.UUIDField()
    student_name = serializers.CharField(source='student.full_name')
    guardian_id = serializers.UUIDField()
    guardian_name = serializers.CharField(source='guardian.full_name')
    full_name = serializers.CharField(source='guardian.full_name', read_only=True)
    mobile_number = serializers.CharField(source='guardian.mobile_number', read_only=True)
    email = serializers.CharField(source='guardian.email', read_only=True, allow_null=True)
    occupation = serializers.CharField(source='guardian.occupation', read_only=True, allow_null=True)
    address = serializers.CharField(source='guardian.address', read_only=True, allow_null=True)
    relationship_type = serializers.CharField()
    relationship_type_display = serializers.CharField(source='get_relationship_type_display')
    is_active = serializers.BooleanField(source='guardian.is_active', read_only=True)
    is_primary = serializers.SerializerMethodField()
    is_primary_contact = serializers.SerializerMethodField(method_name='get_is_primary')

    def get_is_primary(self, obj):
        if hasattr(obj.guardian, 'family') and obj.guardian.family:
            return str(obj.guardian.family.primary_guardian_id) == str(obj.guardian_id)
        return False


class FamilyDetailSerializer(serializers.ModelSerializer):
    """
    Complete Family dossier view with guardians, children, and relationship matrix.
    """
    display_name = serializers.CharField(read_only=True)
    guardians = GuardianSerializer(many=True, read_only=True)
    students = FamilyStudentSummarySerializer(many=True, read_only=True)
    relationships = serializers.SerializerMethodField()

    class Meta:
        model = Family
        fields = [
            'id',
            'display_name',
            'family_label',
            'primary_guardian_id',
            'is_active',
            'guardians',
            'students',
            'relationships',
            'created_at',
            'updated_at',
        ]

    def get_relationships(self, obj):
        student_ids = [s.id for s in obj.students.all()]
        rels = StudentGuardian.objects.filter(student_id__in=student_ids).select_related('student', 'guardian')
        return StudentGuardianRelationshipItemSerializer(rels, many=True).data


class FamilySearchAdmissionSerializer(serializers.ModelSerializer):
    """
    Compact search result serializer for Option B sibling admission family selection.
    """
    primary_guardian_name = serializers.SerializerMethodField()
    other_guardian_names = serializers.SerializerMethodField()
    children_count = serializers.SerializerMethodField()
    guardians = serializers.SerializerMethodField()

    class Meta:
        model = Family
        fields = [
            'id',
            'display_name',
            'family_label',
            'primary_guardian_name',
            'other_guardian_names',
            'children_count',
            'guardians',
        ]

    def get_primary_guardian_name(self, obj):
        return obj.primary_guardian.full_name if obj.primary_guardian else "—"

    def get_other_guardian_names(self, obj):
        guardians = list(obj.guardians.all())
        primary_id = obj.primary_guardian_id
        return [g.full_name for g in guardians if g.id != primary_id]

    def get_children_count(self, obj):
        return obj.students.count()

    def get_guardians(self, obj):
        primary_id = obj.primary_guardian_id
        return [
            {
                'id': str(g.id),
                'full_name': g.full_name,
                'mobile_number': g.mobile_number,
                'email': g.email,
                'occupation': g.occupation,
                'is_primary': (g.id == primary_id)
            }
            for g in obj.guardians.all()
        ]


class ChangePrimaryGuardianSerializer(serializers.Serializer):
    """
    Input serializer for changing the single primary guardian of a family.
    """
    guardian_id = serializers.UUIDField(required=True)


class UpdateRelationshipSerializer(serializers.Serializer):
    """
    Input serializer for updating a student-specific relationship type with a guardian.
    """
    relationship_type = serializers.ChoiceField(
        choices=StudentGuardian.RelationshipChoices.choices,
        required=True
    )


class StudentGuardianRelationshipSerializer(serializers.ModelSerializer):
    """
    Serializer for student-guardian relationships viewed in student profile.
    """
    relationship_id = serializers.UUIDField(source='id', read_only=True)
    guardian_id = serializers.UUIDField(source='guardian.id', read_only=True)
    full_name = serializers.CharField(source='guardian.full_name', read_only=True)
    mobile_number = serializers.CharField(source='guardian.mobile_number', read_only=True)
    email = serializers.CharField(source='guardian.email', read_only=True)
    occupation = serializers.CharField(source='guardian.occupation', read_only=True)
    address = serializers.CharField(source='guardian.address', read_only=True)
    is_active = serializers.BooleanField(source='guardian.is_active', read_only=True)
    is_primary = serializers.SerializerMethodField()
    relationship_type_display = serializers.CharField(source='get_relationship_type_display', read_only=True)

    class Meta:
        model = StudentGuardian
        fields = [
            'relationship_id',
            'guardian_id',
            'full_name',
            'mobile_number',
            'email',
            'occupation',
            'address',
            'is_active',
            'is_primary',
            'relationship_type',
            'relationship_type_display',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def get_is_primary(self, obj):
        if not obj.guardian.family_id:
            return False
        return obj.guardian.family.primary_guardian_id == obj.guardian_id
