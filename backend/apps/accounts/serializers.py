from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import User


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True, trim_whitespace=True)
    password = serializers.CharField(required=True, write_only=True, style={'input_type': 'password'})


class UserMeSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    has_borrower_profile = serializers.SerializerMethodField()
    is_alumni = serializers.SerializerMethodField()
    is_guardian = serializers.SerializerMethodField()
    is_student = serializers.SerializerMethodField()
    portal_children = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'roles',
            'has_borrower_profile',
            'is_alumni',
            'is_guardian',
            'is_student',
            'portal_children',
            'is_active',
            'date_joined'
        ]
        read_only_fields = fields

    def get_roles(self, obj):
        return list(obj.groups.values_list('name', flat=True))

    def get_full_name(self, obj):
        name = f"{obj.first_name} {obj.last_name}".strip()
        return name if name else obj.username

    def get_has_borrower_profile(self, obj):
        try:
            return hasattr(obj, 'student_profile') or hasattr(obj, 'staff_profile')
        except Exception:
            return False

    def get_is_alumni(self, obj):
        try:
            student = getattr(obj, 'student_profile', None)
            return bool(student and hasattr(student, 'alumni_profile') and student.alumni_profile is not None)
        except Exception:
            return False

    def get_is_guardian(self, obj):
        try:
            return hasattr(obj, 'guardian_profile') and obj.guardian_profile is not None
        except Exception:
            return False

    def get_is_student(self, obj):
        try:
            return hasattr(obj, 'student_profile') and obj.student_profile is not None
        except Exception:
            return False

    def get_portal_children(self, obj):
        try:
            from students.models import StudentEnrolment
            students = []
            student_profile = getattr(obj, 'student_profile', None)
            guardian_profile = getattr(obj, 'guardian_profile', None)

            if student_profile:
                students = [student_profile]
            elif guardian_profile and guardian_profile.family:
                students = list(
                    guardian_profile.family.students.order_by('first_name', 'last_name')
                )

            results = []
            for s in students:
                enr = (
                    StudentEnrolment.objects.filter(student=s)
                    .select_related('academic_class__class_grade', 'section', 'academic_year')
                    .order_by('-academic_year__start_date')
                    .first()
                )
                class_label = ""
                if enr and enr.academic_class:
                    class_label = enr.academic_class.class_grade.name
                    if enr.section:
                        class_label = f"{class_label} - {enr.section.name}"
                results.append({
                    'id': str(s.id),
                    'full_name': s.full_name,
                    'admission_number': s.admission_number,
                    'status': s.status,
                    'current_class_name': class_label,
                })
            return results
        except Exception:
            return []


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only=True, style={'input_type': 'password'})
    new_password = serializers.CharField(required=True, write_only=True, style={'input_type': 'password'})
    confirm_password = serializers.CharField(required=True, write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['old_password']):
            raise serializers.ValidationError({'old_password': 'The current password entered is incorrect.'})

        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'New password confirmation does not match.'})

        if attrs['old_password'] == attrs['new_password']:
            raise serializers.ValidationError({'new_password': 'New password cannot be identical to the old password.'})

        try:
            password_validation.validate_password(attrs['new_password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'new_password': list(exc.messages)})

        return attrs

