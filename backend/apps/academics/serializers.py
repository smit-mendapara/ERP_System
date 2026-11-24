from rest_framework import serializers
from .models import AcademicYear, AcademicTerm, ClassGrade, AcademicClass, Section, Subject, ClassSubject


class AcademicYearSerializer(serializers.ModelSerializer):
    term_count = serializers.IntegerField(source='terms.count', read_only=True)
    class_count = serializers.IntegerField(source='academic_classes.count', read_only=True)

    class Meta:
        model = AcademicYear
        fields = [
            'id',
            'name',
            'start_date',
            'end_date',
            'is_active',
            'term_count',
            'class_count',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'term_count', 'class_count']

    def validate(self, attrs):
        start_date = attrs.get('start_date') or (self.instance.start_date if self.instance else None)
        end_date = attrs.get('end_date') or (self.instance.end_date if self.instance else None)
        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({"end_date": "End date must be strictly after the start date."})
        return attrs


class AcademicTermSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)

    class Meta:
        model = AcademicTerm
        fields = [
            'id',
            'academic_year',
            'academic_year_name',
            'name',
            'start_date',
            'end_date',
            'display_order',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'academic_year_name']

    def validate(self, attrs):
        academic_year = attrs.get('academic_year') or (self.instance.academic_year if self.instance else None)
        start_date = attrs.get('start_date') or (self.instance.start_date if self.instance else None)
        end_date = attrs.get('end_date') or (self.instance.end_date if self.instance else None)

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({"end_date": "Term end date must be strictly after start date."})

        if academic_year and start_date and end_date:
            if start_date < academic_year.start_date or end_date > academic_year.end_date:
                raise serializers.ValidationError("Term dates must fall entirely within the parent Academic Year dates.")

            # Check overlap
            overlap_qs = AcademicTerm.objects.filter(
                academic_year=academic_year,
                start_date__lt=end_date,
                end_date__gt=start_date
            )
            if self.instance:
                overlap_qs = overlap_qs.exclude(pk=self.instance.pk)
            if overlap_qs.exists():
                raise serializers.ValidationError(f"Term dates overlap with existing term '{overlap_qs.first().name}'.")

        return attrs


class ClassGradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassGrade
        fields = [
            'id',
            'name',
            'display_order',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_name(self, value):
        clean_name = value.strip()
        if not clean_name:
            raise serializers.ValidationError("Class/Grade name cannot be empty.")
        qs = ClassGrade.objects.filter(name__iexact=clean_name)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"Class/Grade '{clean_name}' already exists.")
        return clean_name


class SectionSerializer(serializers.ModelSerializer):
    academic_class_name = serializers.CharField(source='academic_class.class_grade.name', read_only=True)

    class Meta:
        model = Section
        fields = [
            'id',
            'academic_class',
            'academic_class_name',
            'name',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'academic_class_name']

    def validate_name(self, value):
        clean_name = value.strip()
        if not clean_name:
            raise serializers.ValidationError("Section name cannot be empty.")
        return clean_name


class AcademicClassSerializer(serializers.ModelSerializer):
    class_grade_name = serializers.CharField(source='class_grade.name', read_only=True)
    class_grade_display_order = serializers.IntegerField(source='class_grade.display_order', read_only=True)
    academic_year_name = serializers.CharField(source='academic_year.name', read_only=True)
    sections = SectionSerializer(many=True, read_only=True)

    class Meta:
        model = AcademicClass
        fields = [
            'id',
            'academic_year',
            'academic_year_name',
            'class_grade',
            'class_grade_name',
            'class_grade_display_order',
            'sections',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'class_grade_name', 'class_grade_display_order', 'academic_year_name', 'sections']


class SubjectSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)
    allocation_count = serializers.IntegerField(source='class_allocations.count', read_only=True)

    class Meta:
        model = Subject
        fields = [
            'id',
            'name',
            'code',
            'description',
            'is_active',
            'allocation_count',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'allocation_count']

    def validate_name(self, value):
        clean_name = value.strip()
        if not clean_name:
            raise serializers.ValidationError("Subject name cannot be empty.")
        qs = Subject.objects.filter(name__iexact=clean_name)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"A subject with the name '{clean_name}' already exists.")
        return clean_name

    def validate_code(self, value):
        clean_code = value.strip().upper()
        if not clean_code:
            raise serializers.ValidationError("Subject code cannot be empty.")
        qs = Subject.objects.filter(code__iexact=clean_code)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f"A subject with the code '{clean_code}' already exists.")
        return clean_code


class ClassSubjectSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)
    academic_class_name = serializers.CharField(source='academic_class.class_grade.name', read_only=True)
    academic_year_id = serializers.UUIDField(source='academic_class.academic_year.id', read_only=True)
    academic_year_name = serializers.CharField(source='academic_class.academic_year.name', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    subject_code = serializers.CharField(source='subject.code', read_only=True)
    subject_type_display = serializers.CharField(source='get_subject_type_display', read_only=True)

    class Meta:
        model = ClassSubject
        fields = [
            'id',
            'academic_class',
            'academic_class_name',
            'academic_year_id',
            'academic_year_name',
            'subject',
            'subject_name',
            'subject_code',
            'subject_type',
            'subject_type_display',
            'display_order',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
            'academic_class_name',
            'academic_year_id',
            'academic_year_name',
            'subject_name',
            'subject_code',
            'subject_type_display'
        ]

    def validate(self, attrs):
        academic_class = attrs.get('academic_class') or (self.instance.academic_class if self.instance else None)
        subject = attrs.get('subject') or (self.instance.subject if self.instance else None)

        if not self.instance:
            # During creation, verify subject is active
            if subject and not subject.is_active:
                raise serializers.ValidationError({"subject": f"Subject '{subject.name}' is inactive and cannot be allocated."})

            # Check duplicate allocation
            if academic_class and subject:
                if ClassSubject.objects.filter(academic_class=academic_class, subject=subject).exists():
                    raise serializers.ValidationError({"subject": f"Subject '{subject.name}' is already allocated to this class."})

        return attrs


