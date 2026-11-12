import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class HolidayCategory(models.Model):
    """
    Configurable classification for school holidays
    (e.g. National Holiday, Religious/Festival Holiday, School Holiday, Vacation, Other).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64, unique=True, help_text="Category name, e.g. 'National Holiday'.")
    code = models.CharField(max_length=32, unique=True, help_text="Unique category identifier code, e.g. 'NATIONAL'.")
    description = models.TextField(blank=True, default="", help_text="Optional category description or guidelines.")
    is_active = models.BooleanField(default=True, help_text="Safe deactivation flag.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'holidays'
        verbose_name = "Holiday Category"
        verbose_name_plural = "Holiday Categories"
        ordering = ['name']

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.holidays.exists():
            raise ValidationError("Cannot delete category because historical holiday records depend on it. Deactivate it instead.")
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Holiday(models.Model):
    """
    Single-day or multi-day holiday associated with an Academic Year.
    For single-day holidays, start_date equals end_date.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, help_text="Official name of the holiday.")
    category = models.ForeignKey(
        HolidayCategory,
        on_delete=models.PROTECT,
        related_name='holidays',
        help_text="Configurable holiday classification."
    )
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='holidays',
        help_text="Academic year session in which this holiday occurs."
    )
    start_date = models.DateField(db_index=True, help_text="Starting date of holiday (inclusive).")
    end_date = models.DateField(db_index=True, help_text="Ending date of holiday (inclusive). Equal to start_date for single-day holidays.")
    description = models.TextField(blank=True, default="", help_text="Optional background, administrative notes, or instructions.")
    is_active = models.BooleanField(default=True, help_text="Active status flag. Inactive holidays do not block attendance.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_holidays',
        help_text="User who created this holiday entry."
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_holidays',
        help_text="User who last updated this holiday entry."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'holidays'
        verbose_name = "Holiday"
        verbose_name_plural = "Holidays"
        ordering = ['start_date', 'name']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F('start_date')),
                name="holiday_end_date_gte_start_date"
            )
        ]
        indexes = [
            models.Index(fields=['academic_year', 'start_date', 'end_date']),
            models.Index(fields=['start_date', 'end_date', 'is_active']),
        ]

    @property
    def is_multi_day(self):
        return self.start_date != self.end_date

    @property
    def duration_days(self):
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return 0

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()

        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValidationError({"end_date": "End date cannot be earlier than start date."})

            # Check for overlapping active holidays within the same academic year
            if self.is_active and hasattr(self, 'academic_year') and self.academic_year:
                overlapping = Holiday.objects.filter(
                    academic_year=self.academic_year,
                    is_active=True,
                    start_date__lte=self.end_date,
                    end_date__gte=self.start_date
                )
                if self.pk:
                    overlapping = overlapping.exclude(pk=self.pk)

                if overlapping.exists():
                    conflict = overlapping.first()
                    raise ValidationError(
                        f"Holiday dates overlap with existing active holiday '{conflict.name}' "
                        f"({conflict.start_date} to {conflict.end_date})."
                    )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        dates_str = f"{self.start_date}" if self.start_date == self.end_date else f"{self.start_date} to {self.end_date}"
        return f"{self.name} ({dates_str})"

