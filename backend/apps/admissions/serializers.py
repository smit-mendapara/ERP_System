from rest_framework import serializers
from .models import (
    AdmissionEnquiry,
    AdmissionApplication,
    AdmissionDocument,
    AdmissionAssessment,
    ClassCapacity,
    StudentInvitation,
)


class AdmissionEnquirySerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    requested_class_name = serializers.CharField(source='requested_class.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    source_display = serializers.CharField(source='get_enquiry_source_display', read_only=True)

    class Meta:
        model = AdmissionEnquiry
        fields = [
            'id',
            'enquiry_number',
            'student_name',
            'parent_name',
            'contact_number',
            'email',
            'academic_year',
            'academic_year_name',
            'requested_class',
            'requested_class_name',
            'enquiry_source',
            'source_display',
            'enquiry_date',
            'remarks',
            'follow_up_date',
            'status',
            'status_display',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'enquiry_number', 'created_at', 'updated_at']


class AdmissionDocumentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    verification_status_display = serializers.CharField(source='get_verification_status_display', read_only=True)
    verified_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionDocument
        fields = [
            'id',
            'application',
            'document_type',
            'document_type_display',
            'title',
            'file',
            'file_size',
            'mime_type',
            'verification_status',
            'verification_status_display',
            'verification_remarks',
            'verified_by',
            'verified_by_name',
            'verified_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'file_size', 'mime_type', 'verified_at', 'created_at', 'updated_at']

    def get_verified_by_name(self, obj):
        if obj.verified_by:
            return obj.verified_by.get_full_name() or obj.verified_by.username
        return None


class AdmissionAssessmentSerializer(serializers.ModelSerializer):
    assessment_type_display = serializers.CharField(source='get_assessment_type_display', read_only=True)
    outcome_display = serializers.CharField(source='get_outcome_display', read_only=True)
    recorded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionAssessment
        fields = [
            'id',
            'application',
            'assessment_type',
            'assessment_type_display',
            'title',
            'scheduled_date',
            'scheduled_time',
            'max_marks',
            'marks_obtained',
            'qualitative_result',
            'outcome',
            'outcome_display',
            'remarks',
            'conducted_by',
            'recorded_by',
            'recorded_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_recorded_by_name(self, obj):
        if obj.recorded_by:
            return obj.recorded_by.get_full_name() or obj.recorded_by.username
        return None


class AdmissionApplicationListSerializer(serializers.ModelSerializer):
    applicant_full_name = serializers.CharField(read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    requested_class_name = serializers.CharField(source='requested_class.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    category_display = serializers.CharField(source='get_admission_category_display', read_only=True)
    student_admission_number = serializers.CharField(source='student.admission_number', read_only=True, default=None)
    documents_count = serializers.IntegerField(source='documents.count', read_only=True)
    assessments_count = serializers.IntegerField(source='assessments.count', read_only=True)

    class Meta:
        model = AdmissionApplication
        fields = [
            'id',
            'application_number',
            'applicant_full_name',
            'first_name',
            'last_name',
            'date_of_birth',
            'gender',
            'academic_year',
            'academic_year_name',
            'requested_class',
            'requested_class_name',
            'primary_guardian_name',
            'primary_guardian_phone',
            'admission_category',
            'category_display',
            'application_date',
            'status',
            'status_display',
            'capacity_overridden',
            'student',
            'student_admission_number',
            'documents_count',
            'assessments_count',
            'created_at',
        ]


class AdmissionApplicationDetailSerializer(serializers.ModelSerializer):
    applicant_full_name = serializers.CharField(read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    requested_class_name = serializers.CharField(source='requested_class.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    category_display = serializers.CharField(source='get_admission_category_display', read_only=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    student_admission_number = serializers.CharField(source='student.admission_number', read_only=True, default=None)
    documents = AdmissionDocumentSerializer(many=True, read_only=True)
    assessments = AdmissionAssessmentSerializer(many=True, read_only=True)
    invitation_status = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionApplication
        fields = [
            'id',
            'application_number',
            'enquiry',
            'first_name',
            'middle_name',
            'last_name',
            'applicant_full_name',
            'date_of_birth',
            'gender',
            'gender_display',
            'blood_group',
            'email',
            'mobile_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'previous_school',
            'previous_class',
            'primary_guardian_name',
            'primary_guardian_relation',
            'primary_guardian_phone',
            'primary_guardian_email',
            'primary_guardian_occupation',
            'secondary_guardian_name',
            'secondary_guardian_relation',
            'secondary_guardian_phone',
            'secondary_guardian_email',
            'secondary_guardian_occupation',
            'academic_year',
            'academic_year_name',
            'requested_class',
            'requested_class_name',
            'application_date',
            'admission_category',
            'category_display',
            'status',
            'status_display',
            'rejection_reason',
            'internal_remarks',
            'capacity_overridden',
            'capacity_override_reason',
            'student',
            'student_admission_number',
            'confirmed_enrolment',
            'documents',
            'assessments',
            'invitation_status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id', 'application_number', 'status', 'student', 'confirmed_enrolment',
            'capacity_overridden', 'created_at', 'updated_at'
        ]

    def get_invitation_status(self, obj):
        if not obj.student_id:
            return None
        inv = obj.student.admission_invitations.order_by('-created_at').first()
        if not inv:
            return None
        return {
            'id': str(inv.id),
            'status': inv.effective_status,
            'expires_at': inv.expires_at,
            'accepted_at': inv.accepted_at,
        }


class ClassCapacitySerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    class_grade_name = serializers.CharField(source='class_grade.name', read_only=True)
    current_enrolments = serializers.SerializerMethodField()
    available_seats = serializers.SerializerMethodField()
    is_full = serializers.SerializerMethodField()

    class Meta:
        model = ClassCapacity
        fields = [
            'id',
            'academic_year',
            'academic_year_name',
            'class_grade',
            'class_grade_name',
            'max_capacity',
            'current_enrolments',
            'available_seats',
            'is_full',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_current_enrolments(self, obj):
        from students.models import StudentEnrolment
        return StudentEnrolment.objects.filter(
            academic_year=obj.academic_year,
            academic_class__class_grade=obj.class_grade,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE
        ).count()

    def get_available_seats(self, obj):
        cur = self.get_current_enrolments(obj)
        return max(0, obj.max_capacity - cur)

    def get_is_full(self, obj):
        cur = self.get_current_enrolments(obj)
        return cur >= obj.max_capacity


class StudentInvitationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    effective_status = serializers.CharField(read_only=True)

    class Meta:
        model = StudentInvitation
        fields = [
            'id',
            'student',
            'student_name',
            'admission_number',
            'status',
            'effective_status',
            'expires_at',
            'accepted_at',
            'created_at',
        ]
        read_only_fields = ['id', 'token_hash', 'status', 'expires_at', 'accepted_at', 'created_at']


class StudentInvitationAcceptSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    username = serializers.CharField(required=True, min_length=3, max_length=150)
    password = serializers.CharField(required=True, min_length=8, write_only=True)


class PublicAdmissionEnquirySerializer(serializers.Serializer):
    student_name = serializers.CharField(required=True, max_length=255)
    parent_name = serializers.CharField(required=True, max_length=255)
    contact_number = serializers.CharField(required=True, max_length=32)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    academic_year = serializers.PrimaryKeyRelatedField(
        queryset=AdmissionEnquiry._meta.get_field('academic_year').related_model.objects.all(),
        required=True
    )
    requested_class = serializers.PrimaryKeyRelatedField(
        queryset=AdmissionEnquiry._meta.get_field('requested_class').related_model.objects.all(),
        required=True
    )
    remarks = serializers.CharField(required=False, allow_blank=True, default="")
    hp_field = serializers.CharField(required=False, allow_blank=True, default="", write_only=True)


class PublicAdmissionApplicationSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=True, max_length=128)
    middle_name = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")
    last_name = serializers.CharField(required=True, max_length=128)
    date_of_birth = serializers.DateField(required=True)
    gender = serializers.ChoiceField(
        choices=AdmissionApplication.GenderChoices.choices,
        default=AdmissionApplication.GenderChoices.NOT_SPECIFIED
    )
    blood_group = serializers.ChoiceField(
        choices=AdmissionApplication.BloodGroupChoices.choices,
        default=AdmissionApplication.BloodGroupChoices.UNKNOWN
    )
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    mobile_number = serializers.CharField(required=False, allow_blank=True, max_length=32, default="")
    address_line1 = serializers.CharField(required=False, allow_blank=True, default="")
    address_line2 = serializers.CharField(required=False, allow_blank=True, default="")
    city = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")
    state = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")
    postal_code = serializers.CharField(required=False, allow_blank=True, max_length=32, default="")
    previous_school = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    previous_class = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")

    academic_year = serializers.PrimaryKeyRelatedField(
        queryset=AdmissionApplication._meta.get_field('academic_year').related_model.objects.all(),
        required=True
    )
    requested_class = serializers.PrimaryKeyRelatedField(
        queryset=AdmissionApplication._meta.get_field('requested_class').related_model.objects.all(),
        required=True
    )
    admission_category = serializers.ChoiceField(
        choices=AdmissionApplication.CategoryChoices.choices,
        default=AdmissionApplication.CategoryChoices.GENERAL
    )

    primary_guardian_name = serializers.CharField(required=True, max_length=255)
    primary_guardian_relation = serializers.ChoiceField(
        choices=AdmissionApplication.GuardianRelationChoices.choices,
        default=AdmissionApplication.GuardianRelationChoices.FATHER
    )
    primary_guardian_phone = serializers.CharField(required=True, max_length=32)
    primary_guardian_email = serializers.EmailField(required=False, allow_blank=True, default="")
    primary_guardian_occupation = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")

    secondary_guardian_name = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")
    secondary_guardian_relation = serializers.CharField(required=False, allow_blank=True, max_length=64, default="")
    secondary_guardian_phone = serializers.CharField(required=False, allow_blank=True, max_length=32, default="")
    secondary_guardian_email = serializers.EmailField(required=False, allow_blank=True, default="")
    secondary_guardian_occupation = serializers.CharField(required=False, allow_blank=True, max_length=128, default="")

    hp_field = serializers.CharField(required=False, allow_blank=True, default="", write_only=True)

