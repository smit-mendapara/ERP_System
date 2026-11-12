from rest_framework import serializers
from .models import (
    StaffCategory,
    Department,
    Designation,
    Staff,
    StaffInvitation,
    ClassTeacherAssignment,
    SubjectTeacherAssignment
)


class StaffCategorySerializer(serializers.ModelSerializer):
    staff_count = serializers.SerializerMethodField()

    class Meta:
        model = StaffCategory
        fields = [
            'id',
            'name',
            'code',
            'is_teaching',
            'description',
            'is_active',
            'staff_count',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'staff_count', 'created_at', 'updated_at']

    def get_staff_count(self, obj):
        return obj.staff_members.count()

    def validate_code(self, value):
        return value.strip().upper()

    def validate_name(self, value):
        return value.strip()


class DepartmentSerializer(serializers.ModelSerializer):
    staff_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = [
            'id',
            'name',
            'code',
            'description',
            'is_active',
            'staff_count',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'staff_count', 'created_at', 'updated_at']

    def get_staff_count(self, obj):
        return obj.staff_members.count()

    def validate_code(self, value):
        return value.strip().upper()

    def validate_name(self, value):
        return value.strip()


class DesignationSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True, default=None)
    staff_count = serializers.SerializerMethodField()

    class Meta:
        model = Designation
        fields = [
            'id',
            'name',
            'code',
            'department',
            'department_name',
            'description',
            'is_active',
            'staff_count',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'department_name', 'staff_count', 'created_at', 'updated_at']

    def get_staff_count(self, obj):
        return obj.staff_members.count()

    def validate_code(self, value):
        return (value or "").strip().upper()

    def validate_name(self, value):
        return value.strip()


class StaffListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    is_teaching = serializers.BooleanField(source='category.is_teaching', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True, default=None)
    designation_name = serializers.CharField(source='designation.name', read_only=True, default=None)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)
    employment_status_display = serializers.CharField(source='get_employment_status_display', read_only=True)
    photo_url = serializers.SerializerMethodField()
    has_account = serializers.BooleanField(read_only=True)
    invitation_status = serializers.SerializerMethodField()

    class Meta:
        model = Staff
        fields = [
            'id',
            'employee_id',
            'full_name',
            'category',
            'category_name',
            'is_teaching',
            'department',
            'department_name',
            'designation',
            'designation_name',
            'gender',
            'gender_display',
            'joining_date',
            'employment_type',
            'employment_type_display',
            'employment_status',
            'employment_status_display',
            'mobile_number',
            'email',
            'photo',
            'photo_url',
            'is_active',
            'has_account',
            'invitation_status',
            'created_at',
            'updated_at'
        ]

    def get_photo_url(self, obj):
        if obj.photo:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.photo.url) if request else obj.photo.url
        return None

    def get_invitation_status(self, obj):
        if obj.user is not None:
            return 'ACCEPTED'
        latest = obj.get_latest_invitation()
        if latest:
            return latest.effective_status
        return 'NONE'


class StaffDetailSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    is_teaching = serializers.BooleanField(source='category.is_teaching', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True, default=None)
    designation_name = serializers.CharField(source='designation.name', read_only=True, default=None)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)
    employment_status_display = serializers.CharField(source='get_employment_status_display', read_only=True)
    photo_url = serializers.SerializerMethodField()
    has_account = serializers.BooleanField(read_only=True)
    user_details = serializers.SerializerMethodField()
    latest_invitation = serializers.SerializerMethodField()

    class Meta:
        model = Staff
        fields = [
            'id',
            'employee_id',
            'full_name',
            'category',
            'category_name',
            'is_teaching',
            'department',
            'department_name',
            'designation',
            'designation_name',
            'gender',
            'gender_display',
            'date_of_birth',
            'joining_date',
            'employment_type',
            'employment_type_display',
            'employment_status',
            'employment_status_display',
            'qualification',
            'experience',
            'mobile_number',
            'email',
            'address',
            'photo',
            'photo_url',
            'emergency_contact_name',
            'emergency_contact_number',
            'is_active',
            'has_account',
            'user_details',
            'latest_invitation',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'employee_id', 'created_at', 'updated_at']

    def get_photo_url(self, obj):
        if obj.photo:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.photo.url) if request else obj.photo.url
        return None

    def get_user_details(self, obj):
        if obj.user:
            return {
                'id': str(obj.user.id),
                'username': obj.user.username,
                'email': obj.user.email,
                'is_active': obj.user.is_active,
                'date_joined': obj.user.date_joined,
                'roles': list(obj.user.groups.values_list('name', flat=True))
            }
        return None

    def get_latest_invitation(self, obj):
        latest = obj.get_latest_invitation()
        if latest:
            return {
                'id': str(latest.id),
                'status': latest.effective_status,
                'role_group_name': latest.role_group_name,
                'expires_at': latest.expires_at,
                'accepted_at': latest.accepted_at,
                'created_at': latest.created_at,
                'is_valid': latest.is_valid()
            }
        return None


class StaffCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Staff
        fields = [
            'id',
            'employee_id',
            'full_name',
            'category',
            'department',
            'designation',
            'gender',
            'date_of_birth',
            'joining_date',
            'employment_type',
            'employment_status',
            'qualification',
            'experience',
            'mobile_number',
            'email',
            'address',
            'photo',
            'emergency_contact_name',
            'emergency_contact_number',
            'is_active'
        ]
        read_only_fields = ['id', 'employee_id']

    def validate_full_name(self, value):
        clean = (value or "").strip()
        if not clean:
            raise serializers.ValidationError("Full name is required.")
        return clean

    def validate_mobile_number(self, value):
        clean = (value or "").strip()
        if not clean:
            raise serializers.ValidationError("Mobile number is required.")
        return clean


class StaffInvitationSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source='staff.full_name', read_only=True)
    employee_id = serializers.CharField(source='staff.employee_id', read_only=True)
    effective_status = serializers.CharField(read_only=True)
    is_valid = serializers.BooleanField(read_only=True)

    class Meta:
        model = StaffInvitation
        fields = [
            'id',
            'staff',
            'staff_name',
            'employee_id',
            'role_group_name',
            'status',
            'effective_status',
            'is_valid',
            'expires_at',
            'accepted_at',
            'created_at'
        ]
        read_only_fields = ['id', 'status', 'effective_status', 'is_valid', 'expires_at', 'accepted_at', 'created_at']


class StaffInvitationAcceptSerializer(serializers.Serializer):
    token = serializers.CharField(required=True, write_only=True)
    username = serializers.CharField(min_length=3, max_length=150, required=True)
    password = serializers.CharField(min_length=8, required=True, write_only=True)
    confirm_password = serializers.CharField(min_length=8, required=True, write_only=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        return attrs


class ClassTeacherAssignmentSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    section_name = serializers.CharField(source='section.name', read_only=True)
    class_name = serializers.CharField(source='section.academic_class.class_grade.name', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    teacher_employee_id = serializers.CharField(source='teacher.employee_id', read_only=True)

    class Meta:
        model = ClassTeacherAssignment
        fields = [
            'id',
            'academic_year',
            'academic_year_name',
            'section',
            'section_name',
            'class_name',
            'teacher',
            'teacher_name',
            'teacher_employee_id',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id',
            'academic_year_name',
            'section_name',
            'class_name',
            'teacher_name',
            'teacher_employee_id',
            'created_at',
            'updated_at'
        ]


class SubjectTeacherAssignmentSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    class_name = serializers.CharField(source='academic_class.class_grade.name', read_only=True)
    section_name = serializers.CharField(source='section.name', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    subject_code = serializers.CharField(source='subject.code', read_only=True)
    teacher_name = serializers.CharField(source='teacher.full_name', read_only=True)
    teacher_employee_id = serializers.CharField(source='teacher.employee_id', read_only=True)

    class Meta:
        model = SubjectTeacherAssignment
        fields = [
            'id',
            'academic_year',
            'academic_year_name',
            'academic_class',
            'class_name',
            'section',
            'section_name',
            'subject',
            'subject_name',
            'subject_code',
            'teacher',
            'teacher_name',
            'teacher_employee_id',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id',
            'academic_year_name',
            'class_name',
            'section_name',
            'subject_name',
            'subject_code',
            'teacher_name',
            'teacher_employee_id',
            'created_at',
            'updated_at'
        ]

