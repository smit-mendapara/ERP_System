import uuid
from rest_framework import serializers
from academics.models import AcademicYear, AcademicClass, Section
from students.models import Student, StudentEnrolment
from .models import PromotionTransition, StudentPromotionDecision, PromotionDecisionHistory


class DestinationAcademicYearCreateSerializer(serializers.Serializer):
    source_academic_year_id = serializers.UUIDField()
    name = serializers.CharField(max_length=64)
    start_date = serializers.DateField()
    end_date = serializers.DateField()

    def validate(self, attrs):
        if attrs['end_date'] <= attrs['start_date']:
            raise serializers.ValidationError({"end_date": "End date must be strictly after the start date."})
        return attrs


class PromotionTransitionSerializer(serializers.ModelSerializer):
    source_academic_year_name = serializers.CharField(source='source_academic_year.name', read_only=True)
    destination_academic_year_name = serializers.CharField(source='destination_academic_year.name', read_only=True)
    source_academic_year_start = serializers.DateField(source='source_academic_year.start_date', read_only=True)
    destination_academic_year_start = serializers.DateField(source='destination_academic_year.start_date', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = PromotionTransition
        fields = [
            'id',
            'source_academic_year',
            'source_academic_year_name',
            'source_academic_year_start',
            'destination_academic_year',
            'destination_academic_year_name',
            'destination_academic_year_start',
            'status',
            'finalized_at',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'status', 'finalized_at', 'created_at', 'updated_at']


class PromotionTransitionCreateSerializer(serializers.Serializer):
    source_academic_year_id = serializers.UUIDField()
    destination_academic_year_id = serializers.UUIDField()


class StudentPromotionDecisionSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(source='student.id', read_only=True)
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    
    source_class_id = serializers.UUIDField(source='source_enrolment.academic_class.id', read_only=True)
    source_class_name = serializers.CharField(source='source_enrolment.academic_class.class_grade.name', read_only=True)
    source_section_id = serializers.UUIDField(source='source_enrolment.section.id', read_only=True)
    source_section_name = serializers.CharField(source='source_enrolment.section.name', read_only=True)
    source_roll_number = serializers.CharField(source='source_enrolment.roll_number', read_only=True)
    
    destination_class_name = serializers.SerializerMethodField()
    destination_section_name = serializers.SerializerMethodField()
    destination_roll_number = serializers.SerializerMethodField()

    class Meta:
        model = StudentPromotionDecision
        fields = [
            'id',
            'transition',
            'student_id',
            'student_name',
            'admission_number',
            'source_enrolment',
            'source_class_id',
            'source_class_name',
            'source_section_id',
            'source_section_name',
            'source_roll_number',
            'decision',
            'destination_class',
            'destination_class_name',
            'destination_section',
            'destination_section_name',
            'destination_enrolment',
            'destination_roll_number',
            'reason',
            'is_finalized',
            'finalized_at'
        ]
        read_only_fields = ['id', 'transition', 'source_enrolment', 'destination_enrolment', 'is_finalized', 'finalized_at']

    def get_destination_class_name(self, obj):
        return obj.destination_class.class_grade.name if obj.destination_class else ""

    def get_destination_section_name(self, obj):
        return obj.destination_section.name if obj.destination_section else ""

    def get_destination_roll_number(self, obj):
        return obj.destination_enrolment.roll_number if obj.destination_enrolment else ""


class SingleDecisionUpdateItemSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    student_id = serializers.UUIDField(required=False)
    decision = serializers.ChoiceField(choices=StudentPromotionDecision.DecisionChoices.choices)
    destination_class_id = serializers.UUIDField(required=False, allow_null=True)
    destination_section_id = serializers.UUIDField(required=False, allow_null=True)
    source_academic_year_id = serializers.UUIDField(required=False, allow_null=True)
    source_section_id = serializers.UUIDField(required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class BatchSaveDecisionsSerializer(serializers.Serializer):
    academic_year_id = serializers.UUIDField(required=False, allow_null=True)
    academic_class_id = serializers.UUIDField(required=False, allow_null=True)
    section_id = serializers.UUIDField(required=False, allow_null=True)
    decisions = serializers.ListField(
        child=SingleDecisionUpdateItemSerializer(),
        allow_empty=False
    )


class ClassPromotionActionSerializer(serializers.Serializer):
    academic_class_id = serializers.UUIDField()


class GraduateClassActionSerializer(serializers.Serializer):
    academic_class_id = serializers.UUIDField()
    batch_name = serializers.CharField(required=False, allow_blank=True, max_length=150)


class PostPromotionChangeSerializer(serializers.Serializer):
    new_decision = serializers.ChoiceField(choices=StudentPromotionDecision.DecisionChoices.choices)
    destination_class_id = serializers.UUIDField(required=False, allow_null=True)
    destination_section_id = serializers.UUIDField(required=False, allow_null=True)
    reason = serializers.CharField(required=True, allow_blank=False)

    def validate(self, attrs):
        if not attrs.get('reason', '').strip():
            raise serializers.ValidationError({"reason": "A detailed justification reason is mandatory for post-promotion changes."})
        
        new_dec = attrs['new_decision']
        if new_dec in [StudentPromotionDecision.DecisionChoices.PROMOTED, StudentPromotionDecision.DecisionChoices.RETAINED]:
            if not attrs.get('destination_class_id'):
                raise serializers.ValidationError({"destination_class_id": "Destination class is required for promoted/retained decisions."})
            if not attrs.get('destination_section_id'):
                raise serializers.ValidationError({"destination_section_id": "Destination section is required for promoted/retained decisions."})
        return attrs


class RollNumberReshuffleActionSerializer(serializers.Serializer):
    academic_class_id = serializers.UUIDField()
    section_id = serializers.UUIDField()


class PromotionDecisionHistorySerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    source_academic_year_name = serializers.CharField(source='source_academic_year.name', read_only=True)
    destination_academic_year_name = serializers.CharField(source='destination_academic_year.name', read_only=True)
    performed_by_name = serializers.CharField(source='performed_by.get_full_name', read_only=True)

    class Meta:
        model = PromotionDecisionHistory
        fields = [
            'id',
            'decision_record',
            'student',
            'student_name',
            'admission_number',
            'source_academic_year',
            'source_academic_year_name',
            'source_class_name',
            'source_section_name',
            'destination_academic_year',
            'destination_academic_year_name',
            'previous_decision',
            'new_decision',
            'previous_destination',
            'new_destination',
            'reason',
            'action_type',
            'performed_by',
            'performed_by_name',
            'created_at'
        ]
