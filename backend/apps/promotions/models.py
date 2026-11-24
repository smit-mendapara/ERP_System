import uuid
from django.conf import settings
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import models


class PromotionTransition(models.Model):
    """
    Represents an Academic-Year Promotion Transition session.
    Tracks progress, source and destination academic years, and overall completion.
    """
    class TransitionStatus(models.TextChoices):
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='source_promotion_transitions',
        help_text="Origin academic year from which students are being promoted/retained/withdrawn."
    )
    destination_academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='destination_promotion_transitions',
        help_text="Target academic year to which students are moving."
    )
    status = models.CharField(
        max_length=32,
        choices=TransitionStatus.choices,
        default=TransitionStatus.IN_PROGRESS,
        help_text="Overall transition status. Remains In Progress until all students have finalized decisions."
    )
    finalized_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when the entire transition was marked completed.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_promotion_transitions'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='updated_promotion_transitions'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'promotions'
        verbose_name = "Promotion Transition"
        verbose_name_plural = "Promotion Transitions"
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['source_academic_year', 'destination_academic_year'],
                name='unique_promotion_transition_pair'
            ),
            models.CheckConstraint(
                condition=~models.Q(destination_academic_year=models.F('source_academic_year')),
                name='promotion_destination_differs_from_source'
            )
        ]

    def clean(self):
        super().clean()
        if self.source_academic_year_id and self.destination_academic_year_id:
            if self.source_academic_year_id == self.destination_academic_year_id:
                raise ValidationError("Destination academic year must differ from the source academic year.")
            if self.destination_academic_year.start_date <= self.source_academic_year.start_date:
                raise ValidationError("Destination academic year must chronologically follow the source academic year.")

    def __str__(self):
        return f"{self.source_academic_year.name} -> {self.destination_academic_year.name} ({self.get_status_display()})"


class StudentPromotionDecision(models.Model):
    """
    Individual student placement decision within an academic year transition.
    Stores draft and finalized decisions, destination placements, and reasons.
    """
    class DecisionChoices(models.TextChoices):
        PENDING = 'PENDING', 'Pending Decision'
        PROMOTED = 'PROMOTED', 'Promoted'
        RETAINED = 'RETAINED', 'Retained'
        TRANSFERRED_OUT = 'TRANSFERRED_OUT', 'Transferred Out'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn'
        GRADUATED = 'GRADUATED', 'Graduation (Alumni)'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transition = models.ForeignKey(
        PromotionTransition,
        on_delete=models.CASCADE,
        related_name='student_decisions',
        help_text="Parent promotion transition session."
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='promotion_decisions',
        help_text="Target student being evaluated."
    )
    source_enrolment = models.ForeignKey(
        'students.StudentEnrolment',
        on_delete=models.PROTECT,
        related_name='source_promotion_decisions',
        help_text="Student's original enrolment in the source academic year."
    )
    decision = models.CharField(
        max_length=32,
        choices=DecisionChoices.choices,
        default=DecisionChoices.PENDING,
        help_text="Placement outcome decided by the School Admin."
    )
    destination_class = models.ForeignKey(
        'academics.AcademicClass',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='destination_promotion_decisions',
        help_text="Target academic class in destination year (required for Promoted/Retained)."
    )
    destination_section = models.ForeignKey(
        'academics.Section',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='destination_promotion_decisions',
        help_text="Target section in destination year (required for Promoted/Retained)."
    )
    destination_enrolment = models.ForeignKey(
        'students.StudentEnrolment',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_by_promotion_decision',
        help_text="Created enrolment in the destination academic year upon confirmation."
    )
    reason = models.TextField(
        blank=True,
        default="",
        help_text="Mandatory justification for non-standard decisions (retained, transferred, withdrawn) or post-promotion changes."
    )
    is_finalized = models.BooleanField(
        default=False,
        help_text="Indicates whether this decision has been confirmed and enacted into actual enrolments."
    )
    finalized_at = models.DateTimeField(null=True, blank=True)
    finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='finalized_promotion_decisions'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'promotions'
        verbose_name = "Student Promotion Decision"
        verbose_name_plural = "Student Promotion Decisions"
        ordering = [
            'source_enrolment__academic_class__class_grade__display_order',
            'source_enrolment__section__name',
            'student__last_name',
            'student__first_name'
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['transition', 'student'],
                name='unique_student_decision_per_transition'
            )
        ]

    def clean(self):
        super().clean()
        # Non-standard decisions require a reason
        if self.decision in [self.DecisionChoices.RETAINED, self.DecisionChoices.TRANSFERRED_OUT, self.DecisionChoices.WITHDRAWN, self.DecisionChoices.GRADUATED]:
            if not self.reason or not self.reason.strip():
                raise ValidationError({"reason": f"A reason is mandatory when selecting '{self.get_decision_display()}'."})

        # Promoted and Retained require destination class and section
        if self.decision in [self.DecisionChoices.PROMOTED, self.DecisionChoices.RETAINED]:
            if not self.destination_class:
                raise ValidationError({"destination_class": "Destination class is required for promoted and retained students."})
            if not self.destination_section:
                raise ValidationError({"destination_section": "Destination section is required for promoted and retained students."})
            if self.destination_section.academic_class_id != self.destination_class_id:
                raise ValidationError({"destination_section": "Destination section does not belong to the selected destination class."})
            if self.destination_class.academic_year_id != self.transition.destination_academic_year_id:
                raise ValidationError({"destination_class": "Destination class must belong to the destination academic year."})

        # Transferred Out, Withdrawn, and Graduated must NOT have destination class/section
        if self.decision in [self.DecisionChoices.TRANSFERRED_OUT, self.DecisionChoices.WITHDRAWN, self.DecisionChoices.GRADUATED]:
            if self.destination_class or self.destination_section:
                raise ValidationError("Destination class and section must not be set for transferred out, withdrawn, or graduated students.")

    def __str__(self):
        return f"{self.student.full_name} ({self.student.admission_number}): {self.get_decision_display()}"


class PromotionDecisionHistory(models.Model):
    """
    Permanent, append-only history of every confirmed promotion decision and subsequent post-promotion change.
    Never modified or deleted.
    """
    class ActionType(models.TextChoices):
        INITIAL_CONFIRMATION = 'INITIAL_CONFIRMATION', 'Initial Confirmation'
        POST_PROMOTION_CHANGE = 'POST_PROMOTION_CHANGE', 'Post-Promotion Change'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    decision_record = models.ForeignKey(
        StudentPromotionDecision,
        on_delete=models.CASCADE,
        related_name='history_entries',
        help_text="Reference to the live promotion decision record."
    )
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.PROTECT,
        related_name='promotion_history_entries',
        help_text="Student associated with this history event."
    )
    source_academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='source_promotion_history'
    )
    source_class_name = models.CharField(max_length=128, help_text="Snapshot of source class.")
    source_section_name = models.CharField(max_length=64, help_text="Snapshot of source section.")
    destination_academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='destination_promotion_history'
    )
    previous_decision = models.CharField(max_length=32, blank=True, default="", help_text="Previous decision state if changed.")
    new_decision = models.CharField(max_length=32, help_text="Enacted decision state.")
    previous_destination = models.CharField(max_length=255, blank=True, default="", help_text="Previous destination class & section.")
    new_destination = models.CharField(max_length=255, blank=True, default="", help_text="Enacted destination class & section.")
    reason = models.TextField(blank=True, default="", help_text="Mandatory explanation for changes or non-standard decisions.")
    action_type = models.CharField(
        max_length=32,
        choices=ActionType.choices,
        default=ActionType.INITIAL_CONFIRMATION
    )
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='performed_promotion_history'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'promotions'
        verbose_name = "Promotion Decision History"
        verbose_name_plural = "Promotion Decision Histories"
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionDenied("PromotionDecisionHistory records are immutable and cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("PromotionDecisionHistory records are immutable and cannot be deleted.")

    def __str__(self):
        return f"{self.student.full_name}: {self.new_decision} on {self.created_at.strftime('%Y-%m-%d %H:%M')}"
