import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower

from school_settings.models import WorkingDay
from staff.models import Staff, SubjectTeacherAssignment


class DayOfWeekChoices(models.IntegerChoices):
    MONDAY = 0, 'Monday'
    TUESDAY = 1, 'Tuesday'
    WEDNESDAY = 2, 'Wednesday'
    THURSDAY = 3, 'Thursday'
    FRIDAY = 4, 'Friday'
    SATURDAY = 5, 'Saturday'
    SUNDAY = 6, 'Sunday'


class PeriodStructure(models.Model):
    """
    Period structure defining periods, durations, and break timings for an academic year.
    Can be default for the year or assigned to specific academic classes.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(
        max_length=128,
        help_text="Name of the period structure (e.g. 'Standard Secondary Schedule')."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.CASCADE,
        related_name='period_structures',
        help_text="Academic year this structure applies to."
    )
    is_default = models.BooleanField(
        default=False,
        help_text="Whether this is the default period structure for classes without an explicit structure."
    )
    applicable_classes = models.ManyToManyField(
        'academics.AcademicClass',
        blank=True,
        related_name='period_structures',
        help_text="Specific classes using this structure (leave empty if default)."
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Active status of this period structure."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'timetables'
        verbose_name = "Period Structure"
        verbose_name_plural = "Period Structures"
        ordering = ['academic_year', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['academic_year'],
                condition=models.Q(is_default=True),
                name="unique_default_period_structure_per_academic_year"
            ),
            models.UniqueConstraint(
                fields=['academic_year', 'name'],
                name="unique_period_structure_name_per_academic_year"
            )
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs = PeriodStructure.objects.filter(
                academic_year=self.academic_year,
                name__iexact=self.name
            )
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"name": f"A period structure named '{self.name}' already exists for this academic year."})

        if self.is_default and hasattr(self, 'academic_year') and self.academic_year:
            default_qs = PeriodStructure.objects.filter(
                academic_year=self.academic_year,
                is_default=True
            )
            if self.pk:
                default_qs = default_qs.exclude(pk=self.pk)
            if default_qs.exists():
                raise ValidationError({"is_default": "Only one default period structure is allowed per academic year."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        default_badge = " (Default)" if self.is_default else ""
        return f"{self.name} - {self.academic_year.name}{default_badge}"


class Period(models.Model):
    """
    An individual period or break within a PeriodStructure.
    """
    class PeriodType(models.TextChoices):
        TEACHING = 'TEACHING', 'Teaching'
        BREAK = 'BREAK', 'Break'
        LUNCH = 'LUNCH', 'Lunch'
        ASSEMBLY = 'ASSEMBLY', 'Assembly'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    period_structure = models.ForeignKey(
        PeriodStructure,
        on_delete=models.CASCADE,
        related_name='periods',
        help_text="Parent period structure."
    )
    name = models.CharField(
        max_length=64,
        help_text="Display label (e.g. 'Period 1', 'Morning Break', 'Lunch')."
    )
    period_number = models.PositiveIntegerField(
        help_text="Sequence number of this period in the day (e.g. 1, 2, 3)."
    )
    period_type = models.CharField(
        max_length=16,
        choices=PeriodType.choices,
        default=PeriodType.TEACHING,
        help_text="Type of period."
    )
    start_time = models.TimeField(help_text="Period start time.")
    end_time = models.TimeField(help_text="Period end time.")
    is_active = models.BooleanField(default=True, help_text="Active status.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'timetables'
        verbose_name = "Period"
        verbose_name_plural = "Periods"
        ordering = ['period_structure', 'period_number', 'start_time']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F('start_time')),
                name="period_end_time_after_start_time"
            ),
            models.UniqueConstraint(
                fields=['period_structure', 'period_number'],
                name="unique_period_number_per_structure"
            )
        ]

    def clean(self):
        super().clean()
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError({"end_time": "Period end time must be strictly after start time."})

            if hasattr(self, 'period_structure') and self.period_structure:
                overlapping = Period.objects.filter(
                    period_structure=self.period_structure,
                    start_time__lt=self.end_time,
                    end_time__gt=self.start_time
                )
                if self.pk:
                    overlapping = overlapping.exclude(pk=self.pk)
                if overlapping.exists():
                    conflict = overlapping.first()
                    raise ValidationError(
                        f"Period timing ({self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}) "
                        f"overlaps with existing period '{conflict.name}' "
                        f"({conflict.start_time.strftime('%H:%M')} - {conflict.end_time.strftime('%H:%M')})."
                    )

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.period_structure.name} - #{self.period_number} {self.name} ({self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')})"


class Room(models.Model):
    """
    Physical room or laboratory available for timetable scheduling.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(
        max_length=64,
        unique=True,
        help_text="Room name or identifier, e.g. 'Room 101', 'Science Lab A'."
    )
    description = models.TextField(
        blank=True,
        default="",
        help_text="Optional room description, location or equipment notes."
    )
    capacity = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Seating capacity of the room."
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Active status of the room."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'timetables'
        verbose_name = "Room"
        verbose_name_plural = "Rooms"
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name="unique_room_name_ci")
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs = Room.objects.filter(name__iexact=self.name)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"name": f"A room named '{self.name}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        cap_str = f" (Cap: {self.capacity})" if self.capacity else ""
        return f"{self.name}{cap_str}"


class TimetableEntry(models.Model):
    """
    Individual timetable slot assigning a subject, teacher, and optional room
    to a class section for a specific day and period.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.CASCADE,
        related_name='timetable_entries',
        help_text="Academic year for this schedule."
    )
    academic_class = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.CASCADE,
        related_name='timetable_entries',
        help_text="Academic class offering."
    )
    section = models.ForeignKey(
        'academics.Section',
        on_delete=models.CASCADE,
        related_name='timetable_entries',
        help_text="Section being scheduled."
    )
    day_of_week = models.IntegerField(
        choices=DayOfWeekChoices.choices,
        help_text="Day of the week (0=Monday, 6=Sunday)."
    )
    period = models.ForeignKey(
        Period,
        on_delete=models.CASCADE,
        related_name='timetable_entries',
        help_text="Scheduled period slot."
    )
    subject = models.ForeignKey(
        'academics.Subject',
        on_delete=models.PROTECT,
        related_name='timetable_entries',
        help_text="Subject to be taught."
    )
    teacher = models.ForeignKey(
        'staff.Staff',
        on_delete=models.PROTECT,
        related_name='timetable_entries',
        help_text="Assigned teaching staff member."
    )
    room = models.ForeignKey(
        Room,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='timetable_entries',
        help_text="Optional assigned room."
    )
    remarks = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Optional notes or remarks."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_timetable_entries'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_timetable_entries'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'timetables'
        verbose_name = "Timetable Entry"
        verbose_name_plural = "Timetable Entries"
        ordering = ['academic_year', 'section', 'day_of_week', 'period__period_number']
        constraints = [
            models.UniqueConstraint(
                fields=['section', 'day_of_week', 'period'],
                name="unique_timetable_entry_per_section_period"
            )
        ]

    def clean(self):
        super().clean()

        # 1. Non-teaching periods (Break, Lunch, Assembly) cannot have scheduled timetable entries
        if hasattr(self, 'period') and self.period:
            if self.period.period_type != Period.PeriodType.TEACHING:
                raise ValidationError({
                    "period": f"Cannot schedule timetable entries during '{self.period.name}' ({self.period.get_period_type_display()})."
                })

        # 2. Check school working days
        if self.day_of_week is not None:
            working_day = WorkingDay.objects.filter(day=self.day_of_week).first()
            if working_day and not working_day.is_working_day:
                day_name = DayOfWeekChoices(self.day_of_week).label
                raise ValidationError({
                    "day_of_week": f"{day_name} is configured as a non-working day in School Settings."
                })

        # 3. Hierarchy integrity: section -> academic_class -> academic_year
        if hasattr(self, 'section') and self.section:
            if hasattr(self, 'academic_class') and self.academic_class:
                if self.section.academic_class != self.academic_class:
                    raise ValidationError({
                        "section": f"Section '{self.section.name}' does not belong to class '{self.academic_class.class_grade.name}'."
                    })
            if hasattr(self, 'academic_year') and self.academic_year:
                if self.section.academic_class.academic_year != self.academic_year:
                    raise ValidationError({
                        "academic_year": f"Section '{self.section.name}' does not belong to academic year '{self.academic_year.name}'."
                    })

        # 4. Teacher validity and category
        if hasattr(self, 'teacher') and self.teacher:
            if not self.teacher.category.is_teaching:
                raise ValidationError({
                    "teacher": f"Staff member '{self.teacher.full_name}' is not in a teaching category."
                })
            if self.teacher.employment_status != Staff.EmploymentStatus.ACTIVE:
                raise ValidationError({
                    "teacher": f"Teacher '{self.teacher.full_name}' is not an active staff member."
                })

        # 5. Teacher authorization check: SubjectTeacherAssignment
        if (
            hasattr(self, 'teacher') and self.teacher and
            hasattr(self, 'subject') and self.subject and
            hasattr(self, 'section') and self.section and
            hasattr(self, 'academic_year') and self.academic_year
        ):
            is_authorized = SubjectTeacherAssignment.objects.filter(
                academic_year=self.academic_year,
                section=self.section,
                subject=self.subject,
                teacher=self.teacher
            ).exists()
            if not is_authorized:
                raise ValidationError({
                    "teacher": f"Teacher '{self.teacher.full_name}' is not assigned to teach {self.subject.name} for Section {self.section.name}."
                })

        # 6. Teacher double-booking check across sections
        if (
            hasattr(self, 'teacher') and self.teacher and
            hasattr(self, 'period') and self.period and
            hasattr(self, 'academic_year') and self.academic_year and
            self.day_of_week is not None
        ):
            teacher_conflicts = TimetableEntry.objects.filter(
                academic_year=self.academic_year,
                day_of_week=self.day_of_week,
                period=self.period,
                teacher=self.teacher
            )
            if self.pk:
                teacher_conflicts = teacher_conflicts.exclude(pk=self.pk)
            if teacher_conflicts.exists():
                conflict = teacher_conflicts.first()
                day_name = DayOfWeekChoices(self.day_of_week).label
                raise ValidationError({
                    "teacher": f"Teacher '{self.teacher.full_name}' is already scheduled to teach {conflict.academic_class.class_grade.name}-{conflict.section.name} during {self.period.name} on {day_name}."
                })

        # 7. Room double-booking check across sections
        if (
            hasattr(self, 'room') and self.room and
            hasattr(self, 'period') and self.period and
            hasattr(self, 'academic_year') and self.academic_year and
            self.day_of_week is not None
        ):
            room_conflicts = TimetableEntry.objects.filter(
                academic_year=self.academic_year,
                day_of_week=self.day_of_week,
                period=self.period,
                room=self.room
            )
            if self.pk:
                room_conflicts = room_conflicts.exclude(pk=self.pk)
            if room_conflicts.exists():
                conflict = room_conflicts.first()
                day_name = DayOfWeekChoices(self.day_of_week).label
                raise ValidationError({
                    "room": f"Room '{self.room.name}' is already booked for {conflict.academic_class.class_grade.name}-{conflict.section.name} during {self.period.name} on {day_name}."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        day_name = DayOfWeekChoices(self.day_of_week).label
        return f"{self.section} - {day_name} {self.period.name}: {self.subject.code} ({self.teacher.full_name})"

