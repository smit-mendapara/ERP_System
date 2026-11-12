import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class StudentAttendance(models.Model):
    """
    Daily attendance record for a student in a specific section and academic year.
    Restricted to PRESENT or ABSENT only.
    """
    class StatusChoices(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='attendance_records',
        help_text="Enrolled student."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='student_attendance_records',
        help_text="Academic year context."
    )
    academic_class = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='student_attendance_records',
        help_text="Academic class context."
    )
    section = models.ForeignKey(
        'academics.Section',
        on_delete=models.PROTECT,
        related_name='student_attendance_records',
        help_text="Class section context."
    )
    date = models.DateField(db_index=True, help_text="Calendar date of attendance.")
    status = models.CharField(
        max_length=16,
        choices=StatusChoices.choices,
        default=StatusChoices.PRESENT,
        help_text="Attendance status (Present or Absent only)."
    )
    remarks = models.TextField(blank=True, default="", help_text="Optional notes or reason for absence.")
    is_override = models.BooleanField(
        default=False,
        help_text="True if attendance was recorded on a non-working day via override."
    )
    override_reason = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Mandatory recorded justification when is_override is True."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_student_attendances',
        help_text="User who initially marked this record."
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_student_attendances',
        help_text="User who last modified this record."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'attendance'
        verbose_name = "Student Attendance"
        verbose_name_plural = "Student Attendances"
        ordering = ['-date', 'section', 'student__last_name', 'student__first_name']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'date'],
                name='unique_student_attendance_per_date'
            )
        ]
        indexes = [
            models.Index(fields=['section', 'date']),
            models.Index(fields=['academic_year', 'section', 'date']),
            models.Index(fields=['student', 'date']),
        ]

    def clean(self):
        super().clean()
        if self.date and self.date > timezone.localdate():
            raise ValidationError({"date": "Future date attendance is not allowed."})

        if self.is_override and not self.override_reason.strip():
            raise ValidationError({"override_reason": "An override reason is required when marking attendance on a non-working day."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.full_name} - {self.date}: {self.get_status_display()}"


class StudentAttendanceCorrection(models.Model):
    """
    Audit log of any status modification to a student attendance record.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attendance = models.ForeignKey(
        StudentAttendance,
        on_delete=models.CASCADE,
        related_name='corrections',
        help_text="Parent student attendance record."
    )
    previous_status = models.CharField(max_length=16, help_text="Status before correction.")
    new_status = models.CharField(max_length=16, help_text="Status after correction.")
    reason = models.TextField(blank=True, default="", help_text="Stated reason for the correction.")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="User who made the correction."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'attendance'
        verbose_name = "Student Attendance Correction"
        verbose_name_plural = "Student Attendance Corrections"
        ordering = ['-created_at']

    def __str__(self):
        return f"Correction for {self.attendance}: {self.previous_status} -> {self.new_status}"


class StaffAttendance(models.Model):
    """
    Daily attendance record for active staff members.
    Supports PRESENT, ABSENT, HALF_DAY, and ON_LEAVE.
    """
    class StatusChoices(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'
        HALF_DAY = 'HALF_DAY', 'Half Day'
        ON_LEAVE = 'ON_LEAVE', 'On Leave'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        'staff.Staff',
        on_delete=models.PROTECT,
        related_name='attendance_records',
        help_text="Active staff member."
    )
    date = models.DateField(db_index=True, help_text="Calendar date of attendance.")
    status = models.CharField(
        max_length=16,
        choices=StatusChoices.choices,
        default=StatusChoices.PRESENT,
        help_text="Attendance status."
    )
    remarks = models.TextField(blank=True, default="", help_text="Optional remarks or notes.")
    is_override = models.BooleanField(
        default=False,
        help_text="True if recorded on a non-working day via override."
    )
    override_reason = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Mandatory recorded justification when is_override is True."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_staff_attendances',
        help_text="User who recorded this record."
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_staff_attendances',
        help_text="User who last updated this record."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'attendance'
        verbose_name = "Staff Attendance"
        verbose_name_plural = "Staff Attendances"
        ordering = ['-date', 'staff__full_name']
        constraints = [
            models.UniqueConstraint(
                fields=['staff', 'date'],
                name='unique_staff_attendance_per_date'
            )
        ]
        indexes = [
            models.Index(fields=['date', 'status']),
            models.Index(fields=['staff', 'date']),
        ]

    def clean(self):
        super().clean()
        if self.date and self.date > timezone.localdate() and self.status != self.StatusChoices.ON_LEAVE:
            raise ValidationError({"date": "Future date attendance is not allowed."})

        if self.is_override and not self.override_reason.strip():
            raise ValidationError({"override_reason": "An override reason is required when marking attendance on a non-working day."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.staff.full_name} - {self.date}: {self.get_status_display()}"


class StaffAttendanceCorrection(models.Model):
    """
    Audit log of any status modification to a staff attendance record.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attendance = models.ForeignKey(
        StaffAttendance,
        on_delete=models.CASCADE,
        related_name='corrections',
        help_text="Parent staff attendance record."
    )
    previous_status = models.CharField(max_length=16, help_text="Status before correction.")
    new_status = models.CharField(max_length=16, help_text="Status after correction.")
    reason = models.TextField(blank=True, default="", help_text="Stated reason for the correction.")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="User who made the correction."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'attendance'
        verbose_name = "Staff Attendance Correction"
        verbose_name_plural = "Staff Attendance Corrections"
        ordering = ['-created_at']

    def __str__(self):
        return f"Correction for {self.attendance}: {self.previous_status} -> {self.new_status}"
