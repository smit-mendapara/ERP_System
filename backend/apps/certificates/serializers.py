from rest_framework import serializers
from .models import (
    CertificateType,
    CertificateTemplate,
    CertificateTemplateVersion,
    Certificate,
    CertificateRequest,
)


class CertificateTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateType
        fields = [
            'id',
            'code',
            'display_name',
            'validity_days',
            'max_per_student_lifetime',
            'allow_reissue_after_expiry',
            'allow_bulk_issue',
            'status_side_effect',
            'requires_inputs',
            'is_active',
            'sequence_prefix',
            'sequence_padding',
            'created_at',
            'updated_at',
        ]


class CertificateTemplateVersionSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = CertificateTemplateVersion
        fields = [
            'id',
            'template',
            'version_number',
            'html_content',
            'created_by',
            'created_by_name',
            'note',
            'created_at',
        ]
        read_only_fields = ['version_number', 'created_by']

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return "System"


class CertificateTemplateSerializer(serializers.ModelSerializer):
    certificate_type_code = serializers.CharField(source='certificate_type.code', read_only=True)
    certificate_type_name = serializers.CharField(source='certificate_type.display_name', read_only=True)
    requires_inputs = serializers.JSONField(source='certificate_type.requires_inputs', read_only=True)
    latest_version = serializers.SerializerMethodField()
    versions_count = serializers.SerializerMethodField()

    class Meta:
        model = CertificateTemplate
        fields = [
            'id',
            'certificate_type',
            'certificate_type_code',
            'certificate_type_name',
            'requires_inputs',
            'name',
            'is_active',
            'latest_version',
            'versions_count',
            'created_at',
            'updated_at',
        ]

    def get_latest_version(self, obj):
        latest = obj.latest_version
        if latest:
            return CertificateTemplateVersionSerializer(latest).data
        return None

    def get_versions_count(self, obj):
        return obj.versions.count()


class CertificateTemplateCreateUpdateSerializer(serializers.ModelSerializer):
    html_content = serializers.CharField(write_only=True, required=False)
    version_note = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = CertificateTemplate
        fields = [
            'id',
            'certificate_type',
            'name',
            'is_active',
            'html_content',
            'version_note',
        ]


class CertificateListSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    certificate_type_code = serializers.CharField(source='certificate_type.code', read_only=True)
    certificate_type_name = serializers.CharField(source='certificate_type.display_name', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    issued_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            'id',
            'number',
            'student_id',
            'student_name',
            'admission_number',
            'certificate_type_code',
            'certificate_type_name',
            'academic_year_name',
            'status',
            'verification_code',
            'valid_until',
            'is_expired',
            'issued_at',
            'issued_by_name',
            'reissue_of',
        ]

    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()

    def get_issued_by_name(self, obj):
        if obj.issued_by:
            return obj.issued_by.get_full_name() or obj.issued_by.username
        return "Unknown"


class CertificateDetailSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    certificate_type_code = serializers.CharField(source='certificate_type.code', read_only=True)
    certificate_type_name = serializers.CharField(source='certificate_type.display_name', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    issued_by_name = serializers.SerializerMethodField()
    cancelled_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            'id',
            'number',
            'sequence_value',
            'student_id',
            'student_name',
            'admission_number',
            'certificate_type_code',
            'certificate_type_name',
            'academic_year_name',
            'status',
            'verification_code',
            'rendered_html',
            'student_snapshot',
            'enrolment_snapshot',
            'custom_snapshot',
            'valid_until',
            'is_expired',
            'issued_at',
            'issued_by_name',
            'reissue_of',
            'cancelled_reason',
            'cancelled_by_name',
            'cancelled_at',
            'created_at',
        ]

    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()

    def get_issued_by_name(self, obj):
        if obj.issued_by:
            return obj.issued_by.get_full_name() or obj.issued_by.username
        return "Unknown"

    def get_cancelled_by_name(self, obj):
        if obj.cancelled_by:
            return obj.cancelled_by.get_full_name() or obj.cancelled_by.username
        return None


class CertificateIssueInputSerializer(serializers.Serializer):
    student_id = serializers.UUIDField()
    certificate_type_code = serializers.CharField()
    custom_inputs = serializers.DictField(required=False, default=dict)


class CertificateBulkIssueInputSerializer(serializers.Serializer):
    student_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)
    certificate_type_code = serializers.CharField()
    custom_inputs_by_student = serializers.DictField(required=False, default=dict)


class CertificateCancelInputSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=3)


class CertificateReissueInputSerializer(serializers.Serializer):
    custom_inputs = serializers.DictField(required=False, default=dict)


class CertificateRequestSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    certificate_type_code = serializers.CharField(source='certificate_type.code', read_only=True)
    certificate_type_name = serializers.CharField(source='certificate_type.display_name', read_only=True)
    requires_inputs = serializers.JSONField(source='certificate_type.requires_inputs', read_only=True)
    requested_by_name = serializers.SerializerMethodField()
    reviewed_by_name = serializers.SerializerMethodField()
    issued_certificate_number = serializers.CharField(source='issued_certificate.number', read_only=True)

    class Meta:
        model = CertificateRequest
        fields = [
            'id',
            'student_id',
            'student_name',
            'admission_number',
            'certificate_type_code',
            'certificate_type_name',
            'requires_inputs',
            'requested_by_role',
            'requested_by_name',
            'input_values',
            'status',
            'reviewed_by_name',
            'reviewed_at',
            'rejection_reason',
            'issued_certificate',
            'issued_certificate_number',
            'viewed_by_requester',
            'created_at',
            'updated_at',
        ]

    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()

    def get_requested_by_name(self, obj):
        if obj.requested_by_user:
            return obj.requested_by_user.get_full_name() or obj.requested_by_user.username
        return "Unknown"

    def get_reviewed_by_name(self, obj):
        if obj.reviewed_by:
            return obj.reviewed_by.get_full_name() or obj.reviewed_by.username
        return None


class CertificateRequestCreateInputSerializer(serializers.Serializer):
    student_id = serializers.UUIDField()
    certificate_type_code = serializers.CharField()
    input_values = serializers.DictField(required=False, default=dict)


class CertificateRequestRejectInputSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=3)


class PublicVerificationSerializer(serializers.Serializer):
    is_valid = serializers.BooleanField()
    status = serializers.CharField()
    certificate_number = serializers.CharField()
    certificate_type = serializers.CharField()
    student_name = serializers.CharField()
    admission_number = serializers.CharField()
    issue_date = serializers.CharField()
    valid_until = serializers.CharField(allow_null=True)
    is_expired = serializers.BooleanField()
    school_name = serializers.CharField()
    message = serializers.CharField()
