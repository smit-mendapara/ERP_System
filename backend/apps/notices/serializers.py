from rest_framework import serializers
from academics.models import AcademicClass
from .models import Notice, NoticeAttachment, NoticeRole, NoticeStatus
from .selectors import get_body_preview, effective_status


class NoticeAttachmentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = NoticeAttachment
        fields = [
            'id',
            'file',
            'download_url',
            'file_type',
            'original_filename',
            'uploaded_at',
            'order',
        ]
        read_only_fields = ['id', 'file_type', 'original_filename', 'uploaded_at']

    def get_download_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None


class ClassTargetSerializer(serializers.ModelSerializer):
    class_name = serializers.CharField(source='class_grade.name', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)

    class Meta:
        model = AcademicClass
        fields = ['id', 'class_name', 'academic_year_name']


class NoticeListAdminSerializer(serializers.ModelSerializer):
    body_preview = serializers.SerializerMethodField()
    effective_status = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    last_edited_by_name = serializers.SerializerMethodField()
    target_classes_detail = ClassTargetSerializer(source='target_classes', many=True, read_only=True)
    attachment_count = serializers.SerializerMethodField()

    class Meta:
        model = Notice
        fields = [
            'id',
            'title',
            'body_preview',
            'target_roles',
            'target_classes',
            'target_classes_detail',
            'publish_at',
            'expire_at',
            'status',
            'effective_status',
            'is_edited',
            'author',
            'author_name',
            'edited_at',
            'last_edited_by',
            'last_edited_by_name',
            'attachment_count',
            'created_at',
            'updated_at',
        ]

    def get_body_preview(self, obj) -> str:
        return get_body_preview(obj.body_markdown, 200)

    def get_effective_status(self, obj) -> str:
        return effective_status(obj)

    def get_author_name(self, obj) -> str:
        if obj.author:
            return obj.author.get_full_name() or obj.author.username
        return ""

    def get_last_edited_by_name(self, obj) -> str:
        if obj.last_edited_by:
            return obj.last_edited_by.get_full_name() or obj.last_edited_by.username
        return ""

    def get_attachment_count(self, obj) -> int:
        return obj.attachments.count()


class NoticeDetailAdminSerializer(NoticeListAdminSerializer):
    attachments = NoticeAttachmentSerializer(many=True, read_only=True)

    class Meta(NoticeListAdminSerializer.Meta):
        fields = NoticeListAdminSerializer.Meta.fields + ['body_markdown', 'attachments']


class NoticeCreateUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    body_markdown = serializers.CharField()
    target_roles = serializers.ListField(
        child=serializers.ChoiceField(choices=NoticeRole.choices),
        allow_empty=False
    )
    target_classes = serializers.PrimaryKeyRelatedField(
        queryset=AcademicClass.objects.all(),
        many=True,
        required=False,
        default=list
    )
    publish_at = serializers.DateTimeField()
    expire_at = serializers.DateTimeField(required=False, allow_null=True, default=None)
    save_as_draft = serializers.BooleanField(required=False, default=False)


class NoticeAttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    order = serializers.IntegerField(required=False, default=0)


class PortalNoticeListSerializer(serializers.ModelSerializer):
    body_preview = serializers.SerializerMethodField()
    attachment_count = serializers.SerializerMethodField()

    class Meta:
        model = Notice
        fields = [
            'id',
            'title',
            'body_preview',
            'publish_at',
            'expire_at',
            'is_edited',
            'attachment_count',
        ]

    def get_body_preview(self, obj) -> str:
        return get_body_preview(obj.body_markdown, 200)

    def get_attachment_count(self, obj) -> int:
        return obj.attachments.count()


class PortalNoticeDetailSerializer(serializers.ModelSerializer):
    attachments = NoticeAttachmentSerializer(many=True, read_only=True)
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = Notice
        fields = [
            'id',
            'title',
            'body_markdown',
            'attachments',
            'publish_at',
            'expire_at',
            'is_edited',
            'author_name',
        ]

    def get_author_name(self, obj) -> str:
        if obj.author:
            return obj.author.get_full_name() or obj.author.username
        return "School Administration"
