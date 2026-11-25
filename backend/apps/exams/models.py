import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class ExamStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    CANCELLED = 'CANCELLED', 'Cancelled'


class SectionPublicationStatus(models.TextChoices):
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    READY = 'READY', 'Ready'
    PUBLISHED = 'PUBLISHED', 'Published'


class ExamType(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    is_system = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'exams'
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class Exam(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='exams',
    )
    exam_type = models.ForeignKey(
        ExamType,
        on_delete=models.PROTECT,
        related_name='exams',
    )
    name = models.CharField(max_length=150)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=16,
        choices=ExamStatus.choices,
        default=ExamStatus.ACTIVE,
    )
    notes = models.TextField(blank=True, default='')
    cancel_reason = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_exams',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'exams'
        ordering = ['-start_date', 'name']
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F('start_date')),
                name='exam_end_date_gte_start_date',
            ),
        ]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date must be on or after start date.'})

    def __str__(self):
        return f"{self.name} ({self.academic_year.name})"


class ExamSubjectSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.PROTECT,
        related_name='schedules',
    )
    class_obj = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='exam_schedules',
    )
    subject = models.ForeignKey(
        'academics.Subject',
        on_delete=models.PROTECT,
        related_name='exam_schedules',
    )
    is_counting = models.BooleanField(default=True)
    theory_max_marks = models.PositiveIntegerField()
    theory_pass_marks = models.PositiveIntegerField()
    practical_max_marks = models.PositiveIntegerField(null=True, blank=True)
    practical_pass_marks = models.PositiveIntegerField(null=True, blank=True)
    exam_date = models.DateField()
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'exams'
        ordering = ['order', 'exam_date', 'subject__name']
        constraints = [
            models.UniqueConstraint(
                fields=['exam', 'class_obj', 'subject'],
                name='unique_exam_class_subject_schedule',
            ),
        ]

    def clean(self):
        super().clean()
        if self.theory_pass_marks is not None and self.theory_max_marks is not None:
            if self.theory_pass_marks > self.theory_max_marks:
                raise ValidationError({'theory_pass_marks': 'Theory pass marks cannot exceed theory max marks.'})
        has_prac_max = self.practical_max_marks is not None
        has_prac_pass = self.practical_pass_marks is not None
        if has_prac_max != has_prac_pass:
            raise ValidationError('Practical max marks and practical pass marks must both be provided or both omitted.')
        if has_prac_max and has_prac_pass and self.practical_pass_marks > self.practical_max_marks:
            raise ValidationError({'practical_pass_marks': 'Practical pass marks cannot exceed practical max marks.'})

    @property
    def total_max_marks(self) -> int:
        return int(self.theory_max_marks or 0) + int(self.practical_max_marks or 0)

    def __str__(self):
        return f"{self.exam.name} - {self.class_obj} - {self.subject.name}"


class GradeScheme(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='grade_schemes',
    )
    class_obj = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='grade_schemes',
    )
    name = models.CharField(max_length=128)
    is_active = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)
    show_grades = models.BooleanField(default=True)
    show_percentage = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_grade_schemes',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'exams'
        ordering = ['-created_at', '-version']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year', 'class_obj'],
                condition=Q(is_active=True),
                name='unique_active_grade_scheme_per_year_class',
            ),
            models.UniqueConstraint(
                fields=['academic_year', 'class_obj', 'version'],
                name='unique_grade_scheme_version_per_year_class',
            ),
        ]

    def __str__(self):
        return f"{self.name} v{self.version} ({self.class_obj})"


class GradeSchemeEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grade_scheme = models.ForeignKey(
        GradeScheme,
        on_delete=models.CASCADE,
        related_name='entries',
    )
    grade_letter = models.CharField(max_length=16)
    description_label = models.CharField(max_length=64)
    min_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = 'exams'
        ordering = ['-min_percentage', 'order']
        constraints = [
            models.UniqueConstraint(
                fields=['grade_scheme', 'grade_letter'],
                name='unique_grade_letter_per_scheme',
            ),
        ]

    def __str__(self):
        return f"{self.grade_letter} (>= {self.min_percentage}%)"


class StudentMark(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.PROTECT,
        related_name='marks',
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='exam_marks',
    )
    subject = models.ForeignKey(
        'academics.Subject',
        on_delete=models.PROTECT,
        related_name='student_marks',
    )
    class_obj = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='student_marks',
    )
    theory_marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    practical_marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    is_absent = models.BooleanField(default=False)
    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='entered_exam_marks',
    )
    entered_at = models.DateTimeField(auto_now_add=True)
    last_edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='edited_exam_marks',
    )
    last_edited_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = 'exams'
        constraints = [
            models.UniqueConstraint(
                fields=['exam', 'student', 'subject'],
                name='unique_student_mark_per_exam_subject',
            ),
        ]

    def clean(self):
        super().clean()
        if self.is_absent:
            if self.theory_marks_obtained is not None or self.practical_marks_obtained is not None:
                raise ValidationError('Absent student marks must leave theory and practical obtained marks empty.')
        else:
            if self.theory_marks_obtained is None:
                raise ValidationError({'theory_marks_obtained': 'Theory marks are required when student is not absent.'})
            if self.theory_marks_obtained < 0:
                raise ValidationError({'theory_marks_obtained': 'Theory marks cannot be negative.'})
            if self.practical_marks_obtained is not None and self.practical_marks_obtained < 0:
                raise ValidationError({'practical_marks_obtained': 'Practical marks cannot be negative.'})

    def __str__(self):
        return f"{self.student} - {self.subject} ({self.exam})"


class ExamSectionPublication(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.PROTECT,
        related_name='section_publications',
    )
    section = models.ForeignKey(
        'academics.Section',
        on_delete=models.PROTECT,
        related_name='exam_publications',
    )
    class_obj = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='exam_section_publications',
    )
    status = models.CharField(
        max_length=16,
        choices=SectionPublicationStatus.choices,
        default=SectionPublicationStatus.IN_PROGRESS,
    )
    marked_done_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='marked_done_exam_sections',
    )
    marked_done_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='published_exam_sections',
    )
    published_at = models.DateTimeField(null=True, blank=True)
    unpublished_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='unpublished_exam_sections',
    )
    unpublished_at = models.DateTimeField(null=True, blank=True)
    unpublish_reason = models.TextField(blank=True, default='')

    class Meta:
        app_label = 'exams'
        ordering = ['section__name']
        constraints = [
            models.UniqueConstraint(
                fields=['exam', 'section'],
                name='unique_exam_section_publication',
            ),
        ]

    def __str__(self):
        return f"{self.exam.name} - {self.section} [{self.status}]"


class ReportCard(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.PROTECT,
        related_name='report_cards',
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='report_cards',
    )
    section_publication = models.ForeignKey(
        ExamSectionPublication,
        on_delete=models.PROTECT,
        related_name='report_cards',
    )
    rendered_html = models.TextField()
    generated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'exams'
        ordering = ['-generated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['exam', 'student'],
                name='unique_report_card_per_exam_student',
            ),
        ]

    def __str__(self):
        return f"ReportCard: {self.student} - {self.exam.name}"
