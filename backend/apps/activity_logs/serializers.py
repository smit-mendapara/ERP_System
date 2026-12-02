from rest_framework import serializers
from .models import ActivityLog


class ActivityLogListSerializer(serializers.ModelSerializer):
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    module_display = serializers.CharField(source='get_module_display', read_only=True)
    timestamp = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = ActivityLog
        fields = [
            'id',
            'actor_name',
            'actor_username',
            'action',
            'action_display',
            'module',
            'module_display',
            'entity_type',
            'entity_id',
            'entity_display',
            'description',
            'created_at',
            'timestamp',
        ]
        read_only_fields = fields


class ActivityLogDetailSerializer(serializers.ModelSerializer):
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    module_display = serializers.CharField(source='get_module_display', read_only=True)
    timestamp = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = ActivityLog
        fields = [
            'id',
            'actor_name',
            'actor_username',
            'action',
            'action_display',
            'module',
            'module_display',
            'entity_type',
            'entity_id',
            'entity_display',
            'description',
            'changes',
            'metadata',
            'ip_address',
            'user_agent',
            'created_at',
            'timestamp',
        ]
        read_only_fields = fields
