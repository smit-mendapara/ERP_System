from rest_framework import serializers
from certificates.models import Certificate
from students.models import Student
from .models import PassingOutBatch, AlumniProfile


class PassingOutBatchSerializer(serializers.ModelSerializer):
    graduating_academic_year_name = serializers.CharField(source='graduating_academic_year.name', read_only=True)
    graduating_class_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    alumni_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = PassingOutBatch
        fields = [
            'id',
            'name',
            'graduating_academic_year',
            'graduating_academic_year_name',
            'graduating_class',
            'graduating_class_name',
            'is_active',
            'created_by',
            'created_by_name',
            'alumni_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_by']

    def get_graduating_class_name(self, obj):
        if obj.graduating_class and obj.graduating_class.class_grade:
            return obj.graduating_class.class_grade.name
        return "N/A"

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return "System"


class PassingOutBatchCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PassingOutBatch
        fields = [
            'name',
            'graduating_academic_year',
            'graduating_class',
            'is_active',
        ]


class AlumniProfileListSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    batch_name = serializers.CharField(source='batch.name', read_only=True)
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = AlumniProfile
        fields = [
            'id',
            'student_id',
            'student_name',
            'admission_number',
            'batch',
            'batch_name',
            'current_city',
            'current_country',
            'occupation_title',
            'occupation_organisation',
            'higher_education_institution',
            'higher_education_degree',
            'contact_email',
            'contact_mobile',
            'photo_url',
            'hide_from_directory',
            'do_not_contact',
            'promoted_at',
        ]

    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()

    def get_photo_url(self, obj):
        photo = obj.display_photo
        if photo and hasattr(photo, 'url'):
            return photo.url
        return None


class AlumniProfileDetailSerializer(serializers.ModelSerializer):
    student_id = serializers.UUIDField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    date_of_birth = serializers.DateField(source='student.date_of_birth', read_only=True)
    gender = serializers.CharField(source='student.get_gender_display', read_only=True)
    blood_group = serializers.CharField(source='student.blood_group', read_only=True)
    batch_name = serializers.CharField(source='batch.name', read_only=True)
    graduating_academic_year_name = serializers.CharField(source='batch.graduating_academic_year.name', read_only=True)
    graduating_class_name = serializers.SerializerMethodField()
    promoted_by_name = serializers.SerializerMethodField()
    photo_url = serializers.SerializerMethodField()
    certificates = serializers.SerializerMethodField()

    class Meta:
        model = AlumniProfile
        fields = [
            'id',
            'student_id',
            'student_name',
            'admission_number',
            'date_of_birth',
            'gender',
            'blood_group',
            'batch',
            'batch_name',
            'graduating_academic_year_name',
            'graduating_class_name',
            'contact_mobile',
            'contact_email',
            'current_address',
            'current_city',
            'current_country',
            'higher_education_institution',
            'higher_education_degree',
            'higher_education_field',
            'higher_education_year',
            'occupation_title',
            'occupation_organisation',
            'linkedin_url',
            'personal_website',
            'bio',
            'achievements',
            'photo_override',
            'photo_url',
            'hide_from_directory',
            'do_not_contact',
            'promoted_by',
            'promoted_by_name',
            'promoted_at',
            'created_at',
            'updated_at',
            'certificates',
        ]
        read_only_fields = ['student', 'batch', 'promoted_by', 'promoted_at']

    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()

    def get_graduating_class_name(self, obj):
        if obj.batch.graduating_class and obj.batch.graduating_class.class_grade:
            return obj.batch.graduating_class.class_grade.name
        return "N/A"

    def get_promoted_by_name(self, obj):
        if obj.promoted_by:
            return obj.promoted_by.get_full_name() or obj.promoted_by.username
        return "System"

    def get_photo_url(self, obj):
        photo = obj.display_photo
        if photo and hasattr(photo, 'url'):
            return photo.url
        return None

    def get_certificates(self, obj):
        """Read-only certificate records from the Certificate module."""
        certs = Certificate.objects.filter(student=obj.student).select_related('certificate_type').order_by('-issued_at')
        return [
            {
                'id': str(c.id),
                'number': c.number,
                'certificate_type_name': c.certificate_type.display_name,
                'certificate_type_code': c.certificate_type.code,
                'status': c.status,
                'is_expired': c.is_expired,
                'valid_until': str(c.valid_until) if c.valid_until else None,
                'issued_at': str(c.issued_at.date()) if c.issued_at else None,
                'verification_code': c.verification_code,
            }
            for c in certs
        ]


class AlumniProfileAdminUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlumniProfile
        fields = [
            'batch',
            'contact_mobile',
            'contact_email',
            'current_address',
            'current_city',
            'current_country',
            'higher_education_institution',
            'higher_education_degree',
            'higher_education_field',
            'higher_education_year',
            'occupation_title',
            'occupation_organisation',
            'linkedin_url',
            'personal_website',
            'bio',
            'achievements',
            'photo_override',
            'hide_from_directory',
            'do_not_contact',
        ]


class AlumniProfileSelfUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlumniProfile
        fields = [
            'contact_mobile',
            'contact_email',
            'current_address',
            'current_city',
            'current_country',
            'higher_education_institution',
            'higher_education_degree',
            'higher_education_field',
            'higher_education_year',
            'occupation_title',
            'occupation_organisation',
            'linkedin_url',
            'personal_website',
            'bio',
            'achievements',
            'photo_override',
            'hide_from_directory',
        ]


class BatchmateSerializer(serializers.ModelSerializer):
    """
    Representation of peers in same batch.
    Omit empty/null fields as per Section 6.
    """
    class Meta:
        model = AlumniProfile
        fields = '__all__'

    def to_representation(self, instance):
        photo = instance.display_photo
        photo_url = photo.url if photo and hasattr(photo, 'url') else None

        raw = {
            'id': str(instance.id),
            'full_name': f"{instance.student.first_name} {instance.student.last_name}".strip(),
            'batch_name': instance.batch.name,
            'current_city': instance.current_city,
            'current_country': instance.current_country,
            'occupation_title': instance.occupation_title,
            'occupation_organisation': instance.occupation_organisation,
            'higher_education_institution': instance.higher_education_institution,
            'higher_education_degree': instance.higher_education_degree,
            'contact_email': instance.contact_email,
            'contact_mobile': instance.contact_mobile,
            'linkedin_url': instance.linkedin_url,
            'personal_website': instance.personal_website,
            'photo_url': photo_url,
            'bio': instance.bio,
        }
        # Only return non-empty fields
        return {k: v for k, v in raw.items() if v is not None and str(v).strip() != ""}


class PromoteInputSerializer(serializers.Serializer):
    student_id = serializers.UUIDField()
    batch_id = serializers.UUIDField()


class BulkPromoteInputSerializer(serializers.Serializer):
    batch_id = serializers.UUIDField()
    student_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)


class EligibleStudentSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    last_enrolment_class = serializers.SerializerMethodField()
    last_enrolment_section = serializers.SerializerMethodField()
    last_enrolment_year = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'admission_number',
            'status',
            'last_enrolment_class',
            'last_enrolment_section',
            'last_enrolment_year',
        ]

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

    def _get_last_enrolment(self, obj):
        if not hasattr(self, '_enrolments_cache'):
            self._enrolments_cache = {}
        if obj.id not in self._enrolments_cache:
            self._enrolments_cache[obj.id] = obj.enrolments.order_by('-academic_year__start_date', '-created_at').first()
        return self._enrolments_cache[obj.id]

    def get_last_enrolment_class(self, obj):
        e = self._get_last_enrolment(obj)
        if e and e.academic_class and hasattr(e.academic_class, 'class_grade'):
            return e.academic_class.class_grade.name
        return "N/A"

    def get_last_enrolment_section(self, obj):
        e = self._get_last_enrolment(obj)
        return e.section.name if e and e.section else "N/A"

    def get_last_enrolment_year(self, obj):
        e = self._get_last_enrolment(obj)
        return e.academic_year.name if e and e.academic_year else "N/A"

