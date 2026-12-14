from rest_framework import serializers
from academics.models import AcademicYear, AcademicClass, Section
from school_settings.models import CertificateTemplate
from .models import Student, StudentEnrolment, StudentDocument
from .services import create_student_with_enrolment


class StudentEnrolmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    academic_class_name = serializers.CharField(source='academic_class.class_grade.name', read_only=True)
    section_name = serializers.CharField(source='section.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = StudentEnrolment
        fields = [
            'id',
            'student',
            'student_name',
            'student_admission_number',
            'academic_year',
            'academic_year_name',
            'academic_class',
            'academic_class_name',
            'section',
            'section_name',
            'roll_number',
            'enrolment_date',
            'status',
            'status_display',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id',
            'roll_number',
            'created_at',
            'updated_at',
            'student_name',
            'student_admission_number',
            'academic_year_name',
            'academic_class_name',
            'section_name',
            'status_display'
        ]

    def validate(self, attrs):
        academic_year = attrs.get('academic_year') or (self.instance.academic_year if self.instance else None)
        academic_class = attrs.get('academic_class') or (self.instance.academic_class if self.instance else None)
        section = attrs.get('section') or (self.instance.section if self.instance else None)
        student = attrs.get('student') or (self.instance.student if self.instance else None)

        if academic_class and academic_year and academic_class.academic_year_id != academic_year.id:
            raise serializers.ValidationError({
                "academic_class": "The selected academic class does not belong to the selected academic year."
            })

        if section and academic_class and section.academic_class_id != academic_class.id:
            raise serializers.ValidationError({
                "section": "The selected section does not belong to the selected academic class."
            })

        if not self.instance and student and academic_year:
            if StudentEnrolment.objects.filter(student=student, academic_year=academic_year).exists():
                raise serializers.ValidationError({
                    "academic_year": f"Student is already enrolled in academic year '{academic_year.name}'."
                })

        return attrs


class StudentDocumentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = StudentDocument
        fields = [
            'id',
            'student',
            'document_type',
            'document_type_display',
            'title',
            'original_filename',
            'file_size',
            'mime_type',
            'description',
            'is_generated',
            'certificate_type',
            'template_version',
            'generation_metadata',
            'download_url',
            'uploaded_at'
        ]
        read_only_fields = [
            'id',
            'student',
            'document_type_display',
            'original_filename',
            'file_size',
            'mime_type',
            'is_generated',
            'certificate_type',
            'template_version',
            'generation_metadata',
            'download_url',
            'uploaded_at'
        ]

    def get_download_url(self, obj):
        path = f"/api/v1/students/{obj.student_id}/documents/{obj.id}/download/"
        request = self.context.get('request')
        return request.build_absolute_uri(path) if request else path



class StudentListSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    current_enrolment = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = [
            'id',
            'admission_number',
            'first_name',
            'middle_name',
            'last_name',
            'full_name',
            'date_of_birth',
            'gender',
            'photo',
            'status',
            'status_display',
            'current_enrolment',
            'created_at'
        ]
        read_only_fields = fields

    def get_current_enrolment(self, obj):
        # Resolve via prefetched enrolments if available
        enrolments = getattr(obj, 'prefetched_enrolments', None)
        if enrolments is None:
            enrolments = obj.enrolments.all()

        active_enrolment = next((e for e in enrolments if e.status == StudentEnrolment.EnrolmentStatus.ACTIVE), None)
        target = active_enrolment or (enrolments[0] if enrolments else None)

        if not target:
            return None

        return {
            'id': str(target.id),
            'academic_year_id': str(target.academic_year_id),
            'academic_year_name': target.academic_year.name,
            'academic_class_id': str(target.academic_class_id),
            'academic_class_name': target.academic_class.class_grade.name,
            'section_id': str(target.section_id),
            'section_name': target.section.name,
            'roll_number': target.roll_number,
            'status': target.status,
            'status_display': target.get_status_display(),
        }


class InitialEnrolmentInputSerializer(serializers.Serializer):
    academic_year = serializers.PrimaryKeyRelatedField(queryset=AcademicYear.objects.all())
    academic_class = serializers.PrimaryKeyRelatedField(queryset=AcademicClass.objects.all())
    section = serializers.PrimaryKeyRelatedField(queryset=Section.objects.all())
    roll_number = serializers.CharField(required=False, allow_blank=True, default="")
    enrolment_date = serializers.DateField(required=False)

    def validate(self, attrs):
        academic_year = attrs.get('academic_year')
        academic_class = attrs.get('academic_class')
        section = attrs.get('section')

        if academic_class.academic_year_id != academic_year.id:
            raise serializers.ValidationError({
                "academic_class": "The selected academic class does not belong to the selected academic year."
            })

        if section.academic_class_id != academic_class.id:
            raise serializers.ValidationError({
                "section": "The selected section does not belong to the selected academic class."
            })

        return attrs


class StudentCreateSerializer(serializers.ModelSerializer):
    admission_number = serializers.CharField(required=False, allow_blank=True, default="")
    enrolment = InitialEnrolmentInputSerializer(required=True, write_only=True)
    family_data = serializers.JSONField(required=False, write_only=True, default=None)

    class Meta:
        model = Student
        fields = [
            'id',
            'admission_number',
            'first_name',
            'middle_name',
            'last_name',
            'date_of_birth',
            'gender',
            'blood_group',
            'photo',
            'email',
            'mobile_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'emergency_contact_name',
            'emergency_contact_number',
            'status',
            'enrolment',
            'family_data',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def validate_admission_number(self, value):
        if not value:
            return ""
        clean_adm = value.strip().upper()
        if Student.objects.filter(admission_number__iexact=clean_adm).exists():
            raise serializers.ValidationError(f"A student with admission number '{clean_adm}' already exists.")
        return clean_adm

    def create(self, validated_data):
        family_data = validated_data.pop('family_data', None)
        enrolment_data = validated_data.pop('enrolment', None)
        adm_no = validated_data.get('admission_number')
        if not adm_no:
            validated_data['admission_number'] = ""

        student, _ = create_student_with_enrolment(
            student_data=validated_data,
            enrolment_data=enrolment_data,
            family_data=family_data
        )
        return student



class StudentDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    blood_group_display = serializers.CharField(source='get_blood_group_display', read_only=True)
    enrolments = StudentEnrolmentSerializer(many=True, read_only=True)
    documents = StudentDocumentSerializer(many=True, read_only=True)
    guardians = serializers.SerializerMethodField()
    current_enrolment = serializers.SerializerMethodField()
    family_id = serializers.UUIDField(source='family.id', read_only=True, allow_null=True)
    family_label = serializers.CharField(source='family.family_label', read_only=True, allow_null=True)
    family_display_name = serializers.CharField(source='family.display_name', read_only=True, allow_null=True)
    has_login = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    latest_invitation = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = [
            'id',
            'admission_number',
            'first_name',
            'middle_name',
            'last_name',
            'full_name',
            'date_of_birth',
            'gender',
            'gender_display',
            'blood_group',
            'blood_group_display',
            'photo',
            'email',
            'mobile_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'emergency_contact_name',
            'emergency_contact_number',
            'status',
            'status_display',
            'has_login',
            'username',
            'latest_invitation',
            'family_id',
            'family_label',
            'family_display_name',
            'current_enrolment',
            'enrolments',
            'documents',
            'guardians',
            'created_at',
            'updated_at'
        ]
        read_only_fields = fields

    def get_has_login(self, obj):
        return bool(obj.user_id)

    def get_username(self, obj):
        return obj.user.username if obj.user_id and obj.user else None

    def get_latest_invitation(self, obj):
        inv = obj.admission_invitations.first()
        if not inv:
            return None
        return {
            'id': str(inv.id),
            'status': inv.effective_status,
            'expires_at': inv.expires_at,
            'accepted_at': inv.accepted_at,
            'created_at': inv.created_at,
        }

    def get_guardians(self, obj):
        from parents.selectors import list_guardians_for_student
        from parents.serializers import StudentGuardianRelationshipSerializer
        relationships = list_guardians_for_student(obj.id)
        return StudentGuardianRelationshipSerializer(relationships, many=True).data

    def get_current_enrolment(self, obj):
        enrolments = list(obj.enrolments.all())
        active_enrolment = next((e for e in enrolments if e.status == StudentEnrolment.EnrolmentStatus.ACTIVE), None)
        target = active_enrolment or (enrolments[0] if enrolments else None)

        if not target:
            return None

        return {
            'id': str(target.id),
            'academic_year_id': str(target.academic_year_id),
            'academic_year_name': target.academic_year.name,
            'academic_class_id': str(target.academic_class_id),
            'academic_class_name': target.academic_class.class_grade.name,
            'section_id': str(target.section_id),
            'section_name': target.section.name,
            'roll_number': target.roll_number,
            'status': target.status,
            'status_display': target.get_status_display(),
        }


class StudentUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            'first_name',
            'middle_name',
            'last_name',
            'date_of_birth',
            'gender',
            'blood_group',
            'email',
            'mobile_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'emergency_contact_name',
            'emergency_contact_number',
            'status'
        ]


class StudentStatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Student.StatusChoices.choices)


class StudentDocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentDocument
        fields = [
            'document_type',
            'title',
            'file',
            'description'
        ]


class BulkRollNumberAssignInputSerializer(serializers.Serializer):
    academic_year = serializers.PrimaryKeyRelatedField(queryset=AcademicYear.objects.all())
    academic_class = serializers.PrimaryKeyRelatedField(queryset=AcademicClass.objects.all())
    section = serializers.PrimaryKeyRelatedField(queryset=Section.objects.all())

    def validate(self, attrs):
        academic_year = attrs['academic_year']
        academic_class = attrs['academic_class']
        section = attrs['section']

        if academic_class.academic_year_id != academic_year.id:
            raise serializers.ValidationError({
                "academic_class": "The selected academic class does not belong to the selected academic year."
            })

        if section.academic_class_id != academic_class.id:
            raise serializers.ValidationError({
                "section": "The selected section does not belong to the selected academic class."
            })

        return attrs


class CertificateGenerateInputSerializer(serializers.Serializer):
    certificate_type = serializers.ChoiceField(choices=CertificateTemplate.CertificateTypeChoices.choices)
    additional_data = serializers.DictField(required=False, default=dict)


class CertificatePreviewInputSerializer(serializers.Serializer):
    certificate_type = serializers.ChoiceField(choices=CertificateTemplate.CertificateTypeChoices.choices)
    additional_data = serializers.DictField(required=False, default=dict)


