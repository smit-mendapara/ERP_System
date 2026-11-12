from rest_framework import serializers

from .models import (
    StudentAttendance,
    StudentAttendanceCorrection,
    StaffAttendance,
    StaffAttendanceCorrection,
)


class StudentAttendanceItemInputSerializer(serializers.Serializer):
    student = serializers.UUIDField(required=True)
    status = serializers.ChoiceField(
        choices=StudentAttendance.StatusChoices.choices,
        default=StudentAttendance.StatusChoices.PRESENT
    )
    remarks = serializers.CharField(required=False, allow_blank=True, default="")


class StudentAttendanceBulkInputSerializer(serializers.Serializer):
    academic_year = serializers.UUIDField(required=True)
    academic_class = serializers.UUIDField(required=True)
    section = serializers.UUIDField(required=True)
    date = serializers.DateField(required=True)
    is_override = serializers.BooleanField(required=False, default=False)
    override_reason = serializers.CharField(required=False, allow_blank=True, default="")
    records = StudentAttendanceItemInputSerializer(many=True, required=True)


class StudentAttendanceCorrectionInputSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=StudentAttendance.StatusChoices.choices,
        required=True
    )
    reason = serializers.CharField(required=True, min_length=3)


class StaffAttendanceItemInputSerializer(serializers.Serializer):
    staff = serializers.UUIDField(required=True)
    status = serializers.ChoiceField(
        choices=StaffAttendance.StatusChoices.choices,
        default=StaffAttendance.StatusChoices.PRESENT
    )
    remarks = serializers.CharField(required=False, allow_blank=True, default="")


class StaffAttendanceBulkInputSerializer(serializers.Serializer):
    date = serializers.DateField(required=True)
    is_override = serializers.BooleanField(required=False, default=False)
    override_reason = serializers.CharField(required=False, allow_blank=True, default="")
    records = StaffAttendanceItemInputSerializer(many=True, required=True)


class StaffAttendanceCorrectionInputSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=StaffAttendance.StatusChoices.choices,
        required=True
    )
    reason = serializers.CharField(required=True, min_length=3)


class StudentAttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    class_name = serializers.CharField(source='academic_class.class_grade.name', read_only=True)
    section_name = serializers.CharField(source='section.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    updated_by_name = serializers.CharField(source='updated_by.get_full_name', read_only=True)

    class Meta:
        model = StudentAttendance
        fields = [
            'id',
            'student',
            'student_name',
            'admission_number',
            'academic_year',
            'academic_class',
            'class_name',
            'section',
            'section_name',
            'date',
            'status',
            'remarks',
            'is_override',
            'override_reason',
            'created_by',
            'created_by_name',
            'updated_by',
            'updated_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StaffAttendanceRecordSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    employee_id = serializers.CharField(source='staff.employee_id', read_only=True)
    department_name = serializers.CharField(source='staff.department.name', read_only=True)
    designation_name = serializers.CharField(source='staff.designation.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    updated_by_name = serializers.CharField(source='updated_by.get_full_name', read_only=True)

    class Meta:
        model = StaffAttendance
        fields = [
            'id',
            'staff',
            'staff_name',
            'employee_id',
            'department_name',
            'designation_name',
            'date',
            'status',
            'remarks',
            'is_override',
            'override_reason',
            'created_by',
            'created_by_name',
            'updated_by',
            'updated_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

