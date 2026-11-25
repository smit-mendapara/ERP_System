from rest_framework import serializers
from academics.models import AcademicClass
from .models import (
    Event,
    EventAttachment,
    EventCategory,
    EventStatus,
    AudienceRole,
    AttachmentFileType,
)


class EventAttachmentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = EventAttachment
        fields = [
            'id',
            'file',
            'file_url',
            'file_type',
            'original_filename',
            'uploaded_at',
            'order',
        ]
        read_only_fields = ['id', 'file_type', 'original_filename', 'uploaded_at']

    def get_file_url(self, obj) -> str:
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return ""


class AcademicClassSimpleSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='class_grade.name', read_only=True)
    class_grade_name = serializers.CharField(source='class_grade.name', read_only=True)

    class Meta:
        model = AcademicClass
        fields = ['id', 'name', 'class_grade_name']


class EventListAdminSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    attachment_count = serializers.IntegerField(source='attachments.count', read_only=True)
    is_edited = serializers.BooleanField(read_only=True)
    is_cancelled = serializers.BooleanField(read_only=True)
    effective_status = serializers.CharField(read_only=True)

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'category',
            'start_at',
            'end_at',
            'is_all_day',
            'location',
            'audience_roles',
            'status',
            'effective_status',
            'is_edited',
            'is_cancelled',
            'cancel_reason',
            'author',
            'author_name',
            'attachment_count',
            'created_at',
        ]

    def get_author_name(self, obj) -> str:
        if obj.author:
            return obj.author.get_full_name() or obj.author.username
        return ""


class EventDetailAdminSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    cancelled_by_name = serializers.SerializerMethodField()
    last_edited_by_name = serializers.SerializerMethodField()
    audience_classes = AcademicClassSimpleSerializer(many=True, read_only=True)
    attachments = EventAttachmentSerializer(many=True, read_only=True)
    is_edited = serializers.BooleanField(read_only=True)
    is_cancelled = serializers.BooleanField(read_only=True)
    effective_status = serializers.CharField(read_only=True)

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'description_markdown',
            'category',
            'start_at',
            'end_at',
            'is_all_day',
            'location',
            'audience_roles',
            'audience_classes',
            'status',
            'effective_status',
            'cancel_reason',
            'cancelled_at',
            'cancelled_by',
            'cancelled_by_name',
            'author',
            'author_name',
            'edited_at',
            'last_edited_by',
            'last_edited_by_name',
            'is_edited',
            'is_cancelled',
            'attachments',
            'created_at',
            'updated_at',
        ]

    def get_author_name(self, obj) -> str:
        if obj.author:
            return obj.author.get_full_name() or obj.author.username
        return ""

    def get_cancelled_by_name(self, obj) -> str:
        if obj.cancelled_by:
            return obj.cancelled_by.get_full_name() or obj.cancelled_by.username
        return ""

    def get_last_edited_by_name(self, obj) -> str:
        if obj.last_edited_by:
            return obj.last_edited_by.get_full_name() or obj.last_edited_by.username
        return ""


class EventCreateUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description_markdown = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.ChoiceField(choices=EventCategory.choices)
    start_at = serializers.DateTimeField()
    end_at = serializers.DateTimeField()
    is_all_day = serializers.BooleanField(default=False)
    location = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    audience_roles = serializers.ListField(
        child=serializers.ChoiceField(choices=AudienceRole.choices),
        allow_empty=False
    )
    audience_classes = serializers.PrimaryKeyRelatedField(
        queryset=AcademicClass.objects.all(),
        many=True,
        required=False,
        default=list
    )
    save_as_draft = serializers.BooleanField(required=False, default=False, write_only=True)

    def validate(self, attrs):
        start_at = attrs.get('start_at')
        end_at = attrs.get('end_at')
        if start_at and end_at and end_at < start_at:
            raise serializers.ValidationError({"end_at": "End date/time cannot be before start date/time."})

        roles = attrs.get('audience_roles', [])
        classes = attrs.get('audience_classes', [])
        if AudienceRole.ALL in roles and classes:
            raise serializers.ValidationError({"audience_classes": "Target classes must be empty when ALL roles are targeted."})

        if (AudienceRole.STAFF in roles or AudienceRole.ALUMNI in roles) and classes:
            raise serializers.ValidationError({"audience_classes": "Target classes must be empty when targeting Staff or Alumni."})

        allowed_class_roles = {AudienceRole.STUDENT, AudienceRole.PARENT, AudienceRole.TEACHER}
        if classes and not any(r in allowed_class_roles for r in roles):
            raise serializers.ValidationError({"audience_classes": "Target classes can only be specified when Student, Parent, or Teacher is targeted."})

        return attrs


class EventCancelSerializer(serializers.Serializer):
    cancel_reason = serializers.CharField(required=True, allow_blank=False)


class PortalEventListSerializer(serializers.ModelSerializer):
    attachment_count = serializers.IntegerField(source='attachments.count', read_only=True)
    is_edited = serializers.BooleanField(read_only=True)
    is_cancelled = serializers.BooleanField(read_only=True)

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'category',
            'start_at',
            'end_at',
            'is_all_day',
            'location',
            'status',
            'is_cancelled',
            'cancel_reason',
            'is_edited',
            'attachment_count',
        ]


class PortalEventDetailSerializer(serializers.ModelSerializer):
    attachments = EventAttachmentSerializer(many=True, read_only=True)
    is_edited = serializers.BooleanField(read_only=True)
    is_cancelled = serializers.BooleanField(read_only=True)

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'description_markdown',
            'category',
            'start_at',
            'end_at',
            'is_all_day',
            'location',
            'status',
            'is_cancelled',
            'cancel_reason',
            'is_edited',
            'edited_at',
            'attachments',
        ]


class CalendarItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    source = serializers.CharField()
    title = serializers.CharField()
    start_at = serializers.CharField()
    end_at = serializers.CharField()
    is_all_day = serializers.BooleanField()
    category = serializers.CharField()
    location = serializers.CharField(allow_null=True)
    status = serializers.CharField()
    detail_url = serializers.CharField(allow_blank=True)
