import uuid
from django.core.exceptions import ValidationError
from django.db import models


class AcademicYear(models.Model):
    """
    Academic year configuration (e.g., 2026–2027).
    Guarantees at most one active academic year via conditional database constraints.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True, help_text="Academic year label, e.g. '2026–2027'.")
    start_date = models.DateField(help_text="Starting date of the academic year.")
    end_date = models.DateField(help_text="Ending date of the academic year.")
    is_active = models.BooleanField(default=False, help_text="Indicates whether this academic year is currently active.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Academic Year"
        verbose_name_plural = "Academic Years"
        ordering = ['-start_date']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gt=models.F('start_date')),
                name="academic_year_end_date_after_start_date"
            ),
            models.UniqueConstraint(
                fields=['is_active'],
                condition=models.Q(is_active=True),
                name="unique_active_academic_year"
            )
        ]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date:
            if self.end_date <= self.start_date:
                raise ValidationError({"end_date": "Academic year end date must be strictly after the start date."})

    def __str__(self):
        active_badge = " (Active)" if self.is_active else ""
        return f"{self.name}{active_badge}"


class AcademicTerm(models.Model):
    """
    Academic term within an Academic Year (e.g., Term 1, Semester 1).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.PROTECT,
        related_name="terms",
        help_text="Parent academic year."
    )
    name = models.CharField(max_length=64, help_text="Term name, e.g. 'Term 1'.")
    start_date = models.DateField(help_text="Term start date.")
    end_date = models.DateField(help_text="Term end date.")
    display_order = models.PositiveIntegerField(default=1, help_text="Display ordering sequence.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Academic Term"
        verbose_name_plural = "Academic Terms"
        ordering = ['academic_year', 'display_order', 'start_date']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year', 'name'],
                name="unique_term_name_per_academic_year"
            ),
            models.CheckConstraint(
                condition=models.Q(end_date__gt=models.F('start_date')),
                name="academic_term_end_date_after_start_date"
            )
        ]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date:
            if self.end_date <= self.start_date:
                raise ValidationError({"end_date": "Term end date must be strictly after start date."})

        if hasattr(self, 'academic_year') and self.academic_year:
            year = self.academic_year
            if self.start_date < year.start_date or self.end_date > year.end_date:
                raise ValidationError("Term dates must fall entirely within the parent Academic Year's duration.")

            # Validate non-overlapping terms within the same academic year
            overlapping = AcademicTerm.objects.filter(
                academic_year=year,
                start_date__lt=self.end_date,
                end_date__gt=self.start_date
            )
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            if overlapping.exists():
                conflict_term = overlapping.first()
                raise ValidationError(f"Term dates overlap with existing term '{conflict_term.name}'.")

    def __str__(self):
        return f"{self.name} ({self.academic_year.name})"


class ClassGrade(models.Model):
    """
    Reusable grade/class definition (e.g. Nursery, LKG, UKG, Class 1 ... Class 12).
    Requires only a name on creation.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True, help_text="Class/Grade name, e.g. 'Class 5', 'UKG'.")
    display_order = models.PositiveIntegerField(default=0, help_text="Visual ordering in listings and dropdowns.")
    is_active = models.BooleanField(default=True, help_text="Whether this grade definition is actively available.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Class / Grade"
        verbose_name_plural = "Classes / Grades"
        ordering = ['display_order', 'name']

    def __str__(self):
        return self.name


class AcademicClass(models.Model):
    """
    Offering of a ClassGrade in a specific AcademicYear.
    Decouples reusable class names from year-specific offerings.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.PROTECT,
        related_name="academic_classes",
        help_text="Academic year offering this class."
    )
    class_grade = models.ForeignKey(
        ClassGrade,
        on_delete=models.PROTECT,
        related_name="academic_offerings",
        help_text="Underlying reusable Class / Grade."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Academic Class Offering"
        verbose_name_plural = "Academic Class Offerings"
        ordering = ['academic_year', 'class_grade__display_order', 'class_grade__name']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year', 'class_grade'],
                name="unique_class_grade_per_academic_year"
            )
        ]

    def __str__(self):
        return f"{self.class_grade.name} ({self.academic_year.name})"


class Section(models.Model):
    """
    A section belonging to a specific AcademicClass offering (e.g. Section A, Section B).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_class = models.ForeignKey(
        AcademicClass,
        on_delete=models.PROTECT,
        related_name="sections",
        help_text="Parent academic class offering."
    )
    name = models.CharField(max_length=32, help_text="Section name/code, e.g. 'A', 'B', 'Rose'.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Section"
        verbose_name_plural = "Sections"
        ordering = ['academic_class', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_class', 'name'],
                name="unique_section_name_per_academic_class"
            )
        ]

    def __str__(self):
        return f"{self.academic_class.class_grade.name} - Section {self.name} ({self.academic_class.academic_year.name})"


class Subject(models.Model):
    """
    Reusable global Subject Catalogue definition (e.g., Mathematics, English, Science).
    Case-insensitive unique code and name enforcement.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, help_text="Subject name, e.g. 'Mathematics', 'English Language'.")
    code = models.CharField(max_length=32, unique=True, help_text="Unique subject code, e.g. 'MATH', 'ENG'.")
    description = models.TextField(blank=True, default="", help_text="Optional syllabus description or notes.")
    is_active = models.BooleanField(default=True, help_text="Whether this subject is currently active in the catalogue.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Subject"
        verbose_name_plural = "Subjects"
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower('code'),
                name="unique_subject_code_ci"
            ),
            models.UniqueConstraint(
                models.functions.Lower('name'),
                name="unique_subject_name_ci"
            )
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            # Case-insensitive duplicate check for name
            qs_name = Subject.objects.filter(name__iexact=self.name)
            if self.pk:
                qs_name = qs_name.exclude(pk=self.pk)
            if qs_name.exists():
                raise ValidationError({"name": f"A subject with the name '{self.name}' already exists."})

        if self.code:
            self.code = self.code.strip().upper()
            # Case-insensitive duplicate check for code
            qs_code = Subject.objects.filter(code__iexact=self.code)
            if self.pk:
                qs_code = qs_code.exclude(pk=self.pk)
            if qs_code.exists():
                raise ValidationError({"code": f"A subject with the code '{self.code}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


class ClassSubject(models.Model):
    """
    Connects a Subject to an AcademicClass offering in a specific AcademicYear.
    Enforces Core vs Elective classification and visual ordering.
    """
    class SubjectType(models.TextChoices):
        CORE = 'CORE', 'Compulsory / Core'
        ELECTIVE = 'ELECTIVE', 'Elective / Optional'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_class = models.ForeignKey(
        AcademicClass,
        on_delete=models.PROTECT,
        related_name="class_subjects",
        help_text="Academic class offering this subject."
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="class_allocations",
        help_text="Subject from the reusable catalogue."
    )
    subject_type = models.CharField(
        max_length=16,
        choices=SubjectType.choices,
        default=SubjectType.CORE,
        help_text="Classification: Core (compulsory) or Elective (optional)."
    )
    display_order = models.PositiveIntegerField(default=0, help_text="Display sequence for schedules and reports.")
    is_active = models.BooleanField(default=True, help_text="Whether this subject allocation is currently active.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'academics'
        verbose_name = "Class Subject Allocation"
        verbose_name_plural = "Class Subject Allocations"
        ordering = ['academic_class', 'display_order', 'subject__name']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_class', 'subject'],
                name="unique_subject_per_academic_class"
            )
        ]

    def __str__(self):
        return f"{self.academic_class.class_grade.name} - {self.subject.name} ({self.get_subject_type_display()}) [{self.academic_class.academic_year.name}]"

