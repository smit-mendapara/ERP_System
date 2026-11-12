from rest_framework import serializers
from .models import Holiday, HolidayCategory


class HolidayCategorySerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)
    holiday_count = serializers.IntegerField(source='holidays.count', read_only=True)

    class Meta:
        model = HolidayCategory
        fields = [
            'id',
            'name',
            'code',
            'description',
            'is_active',
            'holiday_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'holiday_count', 'created_at', 'updated_at']

    def validate_name(self, value):
        clean = (value or "").strip()
        if not clean:
            raise serializers.ValidationError("Category name cannot be blank.")
        return clean

    def validate_code(self, value):
        clean = (value or "").strip().upper()
        if not clean:
            raise serializers.ValidationError("Category code cannot be blank.")
        return clean


class HolidayListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_code = serializers.CharField(source='category.code', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    duration_days = serializers.IntegerField(read_only=True)
    is_multi_day = serializers.BooleanField(read_only=True)

    class Meta:
        model = Holiday
        fields = [
            'id',
            'name',
            'category',
            'category_name',
            'category_code',
            'academic_year',
            'academic_year_name',
            'start_date',
            'end_date',
            'duration_days',
            'is_multi_day',
            'description',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'duration_days', 'is_multi_day', 'created_at', 'updated_at']


class HolidayDetailSerializer(HolidayListSerializer):
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    updated_by_name = serializers.CharField(source='updated_by.get_full_name', read_only=True)

    class Meta(HolidayListSerializer.Meta):
        fields = HolidayListSerializer.Meta.fields + [
            'created_by',
            'created_by_name',
            'updated_by',
            'updated_by_name',
        ]


class HolidayCreateSerializer(serializers.Serializer):
    name = serializers.CharField(required=True, max_length=128)
    category = serializers.UUIDField(required=True)
    academic_year = serializers.UUIDField(required=True)
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    is_active = serializers.BooleanField(required=False, default=True)
    confirm_attendance_conflict = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date') or start_date
        attrs['end_date'] = end_date

        if end_date < start_date:
            raise serializers.ValidationError({"end_date": "End date cannot be earlier than start date."})
        return attrs


class HolidayUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=128)
    category = serializers.UUIDField(required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    confirm_attendance_conflict = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({"end_date": "End date cannot be earlier than start date."})
        return attrs


class CopyHolidaysPreviewInputSerializer(serializers.Serializer):
    source_year_id = serializers.UUIDField(required=True)
    destination_year_id = serializers.UUIDField(required=True)


class SelectedHolidayItemSerializer(serializers.Serializer):
    source_id = serializers.UUIDField(required=False)
    name = serializers.CharField(required=True, max_length=128)
    category_id = serializers.UUIDField(required=True)
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=False)
    description = serializers.CharField(required=False, allow_blank=True, default="")


class CopyHolidaysConfirmInputSerializer(serializers.Serializer):
    destination_year_id = serializers.UUIDField(required=True)
    selected_holidays = SelectedHolidayItemSerializer(many=True, required=True)
    confirm_attendance_conflicts = serializers.BooleanField(required=False, default=False)
