from rest_framework import serializers
from academics.models import AcademicYear, AcademicClass, Section, Subject
from staff.models import Staff
from .models import PeriodStructure, Period, Room, TimetableEntry, DayOfWeekChoices


class PeriodSerializer(serializers.ModelSerializer):
    period_type_display = serializers.CharField(source='get_period_type_display', read_only=True)
    start_time = serializers.TimeField(format='%H:%M')
    end_time = serializers.TimeField(format='%H:%M')

    class Meta:
        model = Period
        fields = [
            'id', 'period_structure', 'name', 'period_number',
            'period_type', 'period_type_display',
            'start_time', 'end_time', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, attrs):
        instance = Period(**attrs)
        if self.instance:
            instance.pk = self.instance.pk
            instance.period_structure = attrs.get('period_structure', self.instance.period_structure)
        instance.clean()
        return attrs


class PeriodStructureSerializer(serializers.ModelSerializer):
    periods = PeriodSerializer(many=True, read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    applicable_classes_details = serializers.SerializerMethodField()
    periods_count = serializers.SerializerMethodField()

    class Meta:
        model = PeriodStructure
        fields = [
            'id', 'name', 'academic_year', 'academic_year_name',
            'is_default', 'applicable_classes', 'applicable_classes_details',
            'is_active', 'periods', 'periods_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_applicable_classes_details(self, obj):
        return [
            {
                "id": str(ac.id),
                "name": ac.class_grade.name,
                "display_order": ac.class_grade.display_order
            }
            for ac in obj.applicable_classes.select_related('class_grade').all()
        ]

    def get_periods_count(self, obj):
        return obj.periods.count()

    def validate(self, attrs):
        instance = PeriodStructure(**attrs)
        if self.instance:
            instance.pk = self.instance.pk
            instance.academic_year = attrs.get('academic_year', self.instance.academic_year)
        instance.clean()
        return attrs


class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ['id', 'name', 'description', 'capacity', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, attrs):
        instance = Room(**attrs)
        if self.instance:
            instance.pk = self.instance.pk
        instance.clean()
        return attrs


class TimetableEntrySerializer(serializers.ModelSerializer):
    day_name = serializers.CharField(source='get_day_of_week_display', read_only=True)
    period_details = serializers.SerializerMethodField()
    subject_details = serializers.SerializerMethodField()
    teacher_details = serializers.SerializerMethodField()
    room_details = serializers.SerializerMethodField()

    class Meta:
        model = TimetableEntry
        fields = [
            'id', 'academic_year', 'academic_class', 'section',
            'day_of_week', 'day_name', 'period', 'period_details',
            'subject', 'subject_details', 'teacher', 'teacher_details',
            'room', 'room_details', 'remarks',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_period_details(self, obj):
        return {
            "id": str(obj.period.id),
            "name": obj.period.name,
            "period_number": obj.period.period_number,
            "period_type": obj.period.period_type,
            "start_time": obj.period.start_time.strftime('%H:%M'),
            "end_time": obj.period.end_time.strftime('%H:%M')
        }

    def get_subject_details(self, obj):
        return {
            "id": str(obj.subject.id),
            "name": obj.subject.name,
            "code": obj.subject.code
        }

    def get_teacher_details(self, obj):
        return {
            "id": str(obj.teacher.id),
            "full_name": obj.teacher.full_name,
            "employee_id": obj.teacher.employee_id
        }

    def get_room_details(self, obj):
        if not obj.room:
            return None
        return {
            "id": str(obj.room.id),
            "name": obj.room.name,
            "capacity": obj.room.capacity
        }


class BulkEntryItemSerializer(serializers.Serializer):
    day_of_week = serializers.IntegerField(min_value=0, max_value=6)
    period_id = serializers.UUIDField()
    subject_id = serializers.UUIDField(required=False, allow_null=True)
    teacher_id = serializers.UUIDField(required=False, allow_null=True)
    room_id = serializers.UUIDField(required=False, allow_null=True)
    remarks = serializers.CharField(required=False, allow_blank=True, default="")


class BulkSaveTimetableSerializer(serializers.Serializer):
    section_id = serializers.UUIDField()
    period_structure_id = serializers.UUIDField(required=False, allow_null=True)
    entries = BulkEntryItemSerializer(many=True)


class CopyPreviewRequestSerializer(serializers.Serializer):
    source_section_id = serializers.UUIDField()
    target_section_id = serializers.UUIDField()
    target_academic_year_id = serializers.UUIDField(required=False, allow_null=True)


class CopyConfirmItemSerializer(serializers.Serializer):
    day_of_week = serializers.IntegerField(min_value=0, max_value=6)
    target_period_id = serializers.UUIDField()
    subject_id = serializers.UUIDField()
    target_teacher_id = serializers.UUIDField()
    target_room_id = serializers.UUIDField(required=False, allow_null=True)


class CopyConfirmRequestSerializer(serializers.Serializer):
    target_section_id = serializers.UUIDField()
    selected_items = CopyConfirmItemSerializer(many=True)
    overwrite = serializers.BooleanField(default=False)

