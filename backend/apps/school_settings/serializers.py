from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from .models import (
    SchoolProfile,
    WorkingDay,
    AdmissionNumberConfig,
    RollNumberConfig,
    EmployeeIDConfig,
    CertificateTemplate,
    SUPPORTED_CERTIFICATE_PLACEHOLDERS,
    validate_template_placeholders
)


class SchoolProfileSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = SchoolProfile
        fields = [
            'id',
            'name',
            'logo',
            'logo_url',
            'address',
            'contact_number',
            'email',
            'website',
            'description',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'logo_url']

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_logo_url(self, obj):
        if obj.logo and hasattr(obj.logo, 'url'):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.logo.url)
            return obj.logo.url
        return None


class WorkingDaySerializer(serializers.ModelSerializer):
    day_name = serializers.CharField(source='get_day_display', read_only=True)

    class Meta:
        model = WorkingDay
        fields = ['id', 'day', 'day_name', 'is_working_day', 'updated_at']
        read_only_fields = ['id', 'day_name', 'updated_at']


class BulkWorkingDayUpdateSerializer(serializers.Serializer):
    days = serializers.ListField(
        child=serializers.DictField(
            child=serializers.JSONField()
        ),
        help_text="List of day updates: [{'day': 0, 'is_working_day': true}, ...]"
    )

    def validate_days(self, value):
        for item in value:
            if 'day' not in item or 'is_working_day' not in item:
                raise serializers.ValidationError("Each item must include 'day' (int 0-6) and 'is_working_day' (bool).")
            if not isinstance(item['day'], int) or item['day'] < 0 or item['day'] > 6:
                raise serializers.ValidationError(f"Invalid day: {item.get('day')}. Must be 0 through 6.")
            if not isinstance(item['is_working_day'], bool):
                raise serializers.ValidationError("Field 'is_working_day' must be a boolean.")
        return value


class AdmissionNumberConfigSerializer(serializers.ModelSerializer):
    sample_preview = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionNumberConfig
        fields = ['id', 'prefix', 'sequence_length', 'sample_preview', 'updated_at']
        read_only_fields = ['id', 'sample_preview', 'updated_at']

    def get_sample_preview(self, obj):
        seq = "1".zfill(obj.sequence_length)
        return f"{obj.prefix}2026{seq}"

    def validate_prefix(self, value):
        clean = (value or "").strip().upper()
        if not clean:
            raise serializers.ValidationError("Prefix is required.")
        if not clean.isalnum():
            raise serializers.ValidationError("Prefix must be alphanumeric (letters and digits only).")
        return clean

    def validate_sequence_length(self, value):
        if value < 3 or value > 8:
            raise serializers.ValidationError("Sequence length must be between 3 and 8 digits.")
        return value


class EmployeeIDConfigSerializer(serializers.ModelSerializer):
    sample_preview = serializers.SerializerMethodField()

    class Meta:
        model = EmployeeIDConfig
        fields = ['id', 'prefix', 'sequence_length', 'sample_preview', 'updated_at']
        read_only_fields = ['id', 'sample_preview', 'updated_at']

    def get_sample_preview(self, obj):
        seq = "1".zfill(obj.sequence_length)
        return f"{obj.prefix}2026{seq}"

    def validate_prefix(self, value):
        clean = (value or "").strip().upper()
        if not clean:
            raise serializers.ValidationError("Prefix is required.")
        if not clean.isalnum():
            raise serializers.ValidationError("Prefix must be alphanumeric (letters and digits only).")
        return clean

    def validate_sequence_length(self, value):
        if value < 3 or value > 8:
            raise serializers.ValidationError("Sequence length must be between 3 and 8 digits.")
        return value


class RollNumberConfigSerializer(serializers.ModelSerializer):
    sort_by_display = serializers.CharField(source='get_sort_by_display', read_only=True)

    class Meta:
        model = RollNumberConfig
        fields = ['id', 'sort_by', 'sort_by_display', 'updated_at']
        read_only_fields = ['id', 'sort_by_display', 'updated_at']


class CertificateTemplateSerializer(serializers.ModelSerializer):
    certificate_type_display = serializers.CharField(source='get_certificate_type_display', read_only=True)

    class Meta:
        model = CertificateTemplate
        fields = [
            'id',
            'certificate_type',
            'certificate_type_display',
            'title',
            'version',
            'heading',
            'subheading',
            'body_content',
            'footer_content',
            'signature_title',
            'include_school_logo',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'version', 'certificate_type_display', 'created_at', 'updated_at']

    def validate(self, attrs):
        for field in ['heading', 'subheading', 'body_content', 'footer_content']:
            if field in attrs:
                validate_template_placeholders(attrs[field])
        return attrs


class CertificateTemplateCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateTemplate
        fields = [
            'id',
            'certificate_type',
            'title',
            'version',
            'heading',
            'subheading',
            'body_content',
            'footer_content',
            'signature_title',
            'include_school_logo',
            'is_active'
        ]
        read_only_fields = ['id', 'version']

    def validate(self, attrs):
        for field in ['heading', 'subheading', 'body_content', 'footer_content']:
            if field in attrs:
                validate_template_placeholders(attrs[field])
        return attrs

        return value
