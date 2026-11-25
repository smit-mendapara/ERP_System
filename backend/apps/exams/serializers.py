from rest_framework import serializers
from .models import (
    Exam,
    ExamSectionPublication,
    ExamSubjectSchedule,
    ExamType,
    GradeScheme,
    GradeSchemeEntry,
    ReportCard,
    StudentMark,
)


class ExamTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamType
        fields = ['id', 'code', 'name', 'description', 'is_active', 'is_system', 'order', 'created_at', 'updated_at']
        read_only_fields = ['id', 'is_system', 'created_at', 'updated_at']
        extra_kwargs = {'code': {'required': False, 'allow_blank': True}}


class ExamSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    exam_type_name = serializers.CharField(source='exam_type.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Exam
        fields = [
            'id', 'academic_year', 'academic_year_name', 'exam_type', 'exam_type_name',
            'name', 'start_date', 'end_date', 'status', 'notes', 'cancel_reason',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'status', 'cancel_reason', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() or obj.created_by.username


class ExamSubjectScheduleSerializer(serializers.ModelSerializer):
    class_name = serializers.CharField(source='class_obj.class_grade.name', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    subject_code = serializers.CharField(source='subject.code', read_only=True)
    total_max_marks = serializers.IntegerField(read_only=True)

    class Meta:
        model = ExamSubjectSchedule
        fields = [
            'id', 'exam', 'class_obj', 'class_name', 'subject', 'subject_name', 'subject_code',
            'is_counting', 'theory_max_marks', 'theory_pass_marks',
            'practical_max_marks', 'practical_pass_marks', 'total_max_marks',
            'exam_date', 'duration_minutes', 'order',
        ]
        read_only_fields = ['id', 'exam']


class GradeSchemeEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = GradeSchemeEntry
        fields = ['id', 'grade_scheme', 'grade_letter', 'description_label', 'min_percentage', 'order']
        read_only_fields = ['id', 'grade_scheme']


class GradeSchemeSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    class_name = serializers.CharField(source='class_obj.class_grade.name', read_only=True)
    entries = GradeSchemeEntrySerializer(many=True, read_only=True)

    class Meta:
        model = GradeScheme
        fields = [
            'id', 'academic_year', 'academic_year_name', 'class_obj', 'class_name',
            'name', 'is_active', 'version', 'show_grades', 'show_percentage',
            'entries', 'created_by', 'created_at',
        ]
        read_only_fields = ['id', 'is_active', 'version', 'created_by', 'created_at']


class GradeSchemeWriteSerializer(serializers.Serializer):
    academic_year = serializers.UUIDField(required=False)
    class_obj = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=128)
    show_grades = serializers.BooleanField(default=True)
    show_percentage = serializers.BooleanField(default=True)
    entries = serializers.ListField(child=serializers.DictField(), required=False)


class MarkEntryRowSerializer(serializers.Serializer):
    student_id = serializers.UUIDField()
    is_absent = serializers.BooleanField(default=False)
    theory_marks_obtained = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    practical_marks_obtained = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)


class BulkMarksInputSerializer(serializers.Serializer):
    rows = MarkEntryRowSerializer(many=True)


class AdminMarkCorrectSerializer(serializers.Serializer):
    is_absent = serializers.BooleanField(required=False)
    theory_marks_obtained = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    practical_marks_obtained = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    reason = serializers.CharField()


class ReasonInputSerializer(serializers.Serializer):
    reason = serializers.CharField()


class ApplyToClassesSerializer(serializers.Serializer):
    class_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)
    default_max = serializers.IntegerField(required=False, default=100, min_value=1)
    default_pass = serializers.IntegerField(required=False, default=33, min_value=0)
