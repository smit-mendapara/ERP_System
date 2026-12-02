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
    guardian_profile = serializers.SerializerMethodField()
    is_student = serializers.SerializerMethodField()
    is_class_teacher = serializers.SerializerMethodField()
    staff_profile = serializers.SerializerMethodField()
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
            'guardian_profile',
            'is_student',
            'is_class_teacher',
            'staff_profile',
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

    def get_guardian_profile(self, obj):
        try:
            g = getattr(obj, 'guardian_profile', None)
            if not g:
                return None
            return {
                'id': str(g.id),
                'full_name': g.full_name,
                'mobile_number': g.mobile_number,
                'email': g.email or obj.email,
                'occupation': g.occupation,
                'address': g.address,
                'family_label': g.family.family_label if g.family else '',
            }
        except Exception:
            return None

    def get_is_student(self, obj):
        try:
            return hasattr(obj, 'student_profile') and obj.student_profile is not None
        except Exception:
            return False

    def get_is_class_teacher(self, obj):
        try:
            staff = getattr(obj, 'staff_profile', None)
            if not staff:
                return False
            from staff.models import ClassTeacherAssignment
            return ClassTeacherAssignment.objects.filter(teacher=staff).exists()
        except Exception:
            return False

    def get_staff_profile(self, obj):
        try:
            staff = getattr(obj, 'staff_profile', None)
            if not staff:
                return None
            from staff.models import SubjectTeacherAssignment, ClassTeacherAssignment
            from timetables.models import TimetableEntry
            from academics.models import AcademicYear

            ay = AcademicYear.objects.filter(is_active=True).first()
            classes_dict = {}

            # 1. SubjectTeacherAssignment
            st_qs = SubjectTeacherAssignment.objects.filter(teacher=staff)
            if ay:
                st_qs = st_qs.filter(academic_year=ay)
            st_qs = st_qs.select_related('academic_class__class_grade', 'section', 'subject')
            for a in st_qs:
                c_name = a.academic_class.class_grade.name if a.academic_class and a.academic_class.class_grade else "Class"
                s_name = a.section.name if a.section else ""
                subj = a.subject.name if a.subject else ""
                key = (c_name, s_name)
                if key not in classes_dict:
                    classes_dict[key] = []
                if subj and subj not in classes_dict[key]:
                    classes_dict[key].append(subj)

            # 2. ClassTeacherAssignment
            ct_qs = ClassTeacherAssignment.objects.filter(teacher=staff)
            if ay:
                ct_qs = ct_qs.filter(academic_year=ay)
            ct_qs = ct_qs.select_related('section__academic_class__class_grade', 'section')
            for a in ct_qs:
                c_name = a.section.academic_class.class_grade.name if a.section and a.section.academic_class and a.section.academic_class.class_grade else "Class"
                s_name = a.section.name if a.section else ""
                key = (c_name, s_name)
                if key not in classes_dict:
                    classes_dict[key] = ["Class Teacher"]

            # 3. TimetableEntry
            tt_qs = TimetableEntry.objects.filter(teacher=staff)
            if ay:
                tt_qs = tt_qs.filter(academic_year=ay)
            tt_qs = tt_qs.select_related('academic_class__class_grade', 'section', 'subject')
            for t in tt_qs:
                c_name = t.academic_class.class_grade.name if t.academic_class and t.academic_class.class_grade else "Class"
                s_name = t.section.name if t.section else ""
                subj = t.subject.name if t.subject else ""
                key = (c_name, s_name)
                if key not in classes_dict:
                    classes_dict[key] = []
                if subj and subj not in classes_dict[key]:
                    classes_dict[key].append(subj)

            classes_list = []
            for (c_name, s_name), subjs in sorted(classes_dict.items()):
                s_str = f" - Section {s_name}" if s_name else ""
                sub_str = f" ({', '.join(subjs)})" if subjs else ""
                classes_list.append(f"{c_name}{s_str}{sub_str}")

            return {
                'id': str(staff.id),
                'employee_id': staff.employee_id,
                'full_name': staff.full_name,
                'classes_taught': classes_list,
            }
        except Exception:
            return None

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

