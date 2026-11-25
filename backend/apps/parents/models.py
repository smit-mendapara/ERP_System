import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Family(models.Model):
    """
    Represents a family unit in the school.
    Groups guardians and their children. Every student belongs to exactly one family.
    Every family has exactly one primary guardian.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    family_label = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Optional admin-defined family label / household description for search and notes (e.g. 'Agrawal Household')."
    )
    primary_guardian = models.ForeignKey(
        'parents.Guardian',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='primary_for_families',
        help_text="Direct pointer to the designated primary guardian for fast joins."
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Active status of the family unit."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'parents'
        verbose_name = "Family"
        verbose_name_plural = "Families"
        ordering = ['-created_at']

    def __str__(self):
        primary_name = self.primary_guardian.full_name if self.primary_guardian else "No Primary Guardian"
        if self.family_label:
            return f"{primary_name} ({self.family_label})"
        return primary_name

    @property
    def display_name(self):
        """
        In the Guardian Management listing and UI, display the full name
        of the primary guardian as the main title, NOT the family label or surname.
        """
        if self.primary_guardian:
            return self.primary_guardian.full_name
        if self.family_label:
            return self.family_label
        return f"Family {str(self.id)[:8]}"


class Guardian(models.Model):
    """
    Represents an individual parent or legal guardian.
    Belongs to one Family. Reused across siblings without duplicating personal records.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    family = models.ForeignKey(
        'parents.Family',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='guardians',
        help_text="Family unit to which this guardian belongs."
    )
    full_name = models.CharField(
        max_length=255,
        help_text="Full legal name of the parent or guardian."
    )
    mobile_number = models.CharField(
        max_length=32,
        help_text="Primary telephone/mobile contact number."
    )
    email = models.EmailField(
        blank=True,
        default="",
        help_text="Optional contact email address."
    )
    occupation = models.CharField(
        max_length=128,
        blank=True,
        default="",
        help_text="Optional profession / occupation."
    )
    address = models.TextField(
        blank=True,
        default="",
        help_text="Optional residential or mailing address."
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='guardian_profile',
        help_text="Optional system user account (future Parent Portal integration; never created automatically)."
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Active status of the guardian profile."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'parents'
        verbose_name = "Guardian"
        verbose_name_plural = "Guardians"
        ordering = ['full_name', 'created_at']

    def __str__(self):
        return f"{self.full_name} ({self.mobile_number})"

    def clean(self):
        super().clean()
        if self.full_name:
            self.full_name = self.full_name.strip()
            if not self.full_name:
                raise ValidationError({'full_name': "Full name cannot be blank."})
        if self.mobile_number:
            self.mobile_number = self.mobile_number.strip()
            if not self.mobile_number:
                raise ValidationError({'mobile_number': "Mobile number cannot be blank."})
        if self.email:
            self.email = self.email.strip().lower()


class FamilyGuardian(models.Model):
    """
    Connects an individual Guardian to a Family.
    Tracks which guardian is designated as the single primary guardian for the family.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    family = models.ForeignKey(
        'parents.Family',
        on_delete=models.CASCADE,
        related_name='family_guardians',
        help_text="Family unit."
    )
    guardian = models.ForeignKey(
        'parents.Guardian',
        on_delete=models.CASCADE,
        related_name='family_memberships',
        help_text="Guardian member."
    )
    is_primary = models.BooleanField(
        default=False,
        help_text="Designates this member as the primary contact for the family."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'parents'
        verbose_name = "Family Guardian"
        verbose_name_plural = "Family Guardians"
        ordering = ['-is_primary', 'created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['family', 'guardian'],
                name='unique_family_guardian_membership'
            ),
            models.UniqueConstraint(
                fields=['family'],
                condition=models.Q(is_primary=True),
                name='unique_primary_guardian_per_family'
            ),
        ]

    def __str__(self):
        role = " [Primary]" if self.is_primary else ""
        return f"{self.guardian.full_name} in {self.family}{role}"


class StudentGuardian(models.Model):
    """
    Stores student-specific relationships with each guardian.
    A guardian may be related to multiple children in the same family (e.g. Father of Aarav, Father of Ananya).
    Enforces that the guardian and student belong to the same family.
    """
    class RelationshipChoices(models.TextChoices):
        FATHER = 'FATHER', 'Father'
        MOTHER = 'MOTHER', 'Mother'
        STEP_FATHER = 'STEP_FATHER', 'Step-father'
        STEP_MOTHER = 'STEP_MOTHER', 'Step-mother'
        LEGAL_GUARDIAN = 'LEGAL_GUARDIAN', 'Legal Guardian'
        GUARDIAN = 'GUARDIAN', 'Guardian'
        GRANDFATHER = 'GRANDFATHER', 'Grandfather'
        GRANDMOTHER = 'GRANDMOTHER', 'Grandmother'
        OTHER = 'OTHER', 'Other'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='guardian_relationships',
        help_text="Student associated with this guardian."
    )
    guardian = models.ForeignKey(
        'parents.Guardian',
        on_delete=models.CASCADE,
        related_name='student_relationships',
        help_text="Guardian linked to this student."
    )
    relationship_type = models.CharField(
        max_length=32,
        choices=RelationshipChoices.choices,
        default=RelationshipChoices.OTHER,
        help_text="Specific nature of the relationship to this child."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'parents'
        verbose_name = "Student Guardian Relationship"
        verbose_name_plural = "Student Guardian Relationships"
        ordering = ['relationship_type', 'created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'guardian'],
                name='unique_student_guardian_relationship'
            ),
        ]

    def __str__(self):
        return f"{self.guardian.full_name} -> {self.student.full_name} ({self.get_relationship_type_display()})"

    def clean(self):
        super().clean()
        # Verify student and guardian belong to same family if student has a family assigned
        if hasattr(self.student, 'family') and self.student.family and self.guardian.family:
            if self.student.family != self.guardian.family:
                raise ValidationError({
                    'guardian': f"Guardian '{self.guardian.full_name}' belongs to family '{self.guardian.family}', not student '{self.student.full_name}'s family."
                })


class GuardianInvitation(models.Model):
    """
    Single-use, cryptographically secure invitation token for guardian/parent portal onboarding.
    Stores only the SHA-256 hash of the token. Expires in 24 hours.
    """
    class InvitationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        EXPIRED = 'EXPIRED', 'Expired'
        REVOKED = 'REVOKED', 'Revoked'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    guardian = models.ForeignKey(
        Guardian,
        on_delete=models.CASCADE,
        related_name='invitations',
        help_text="Guardian for whom this invitation was issued."
    )
    token_hash = models.CharField(
        max_length=128,
        unique=True,
        db_index=True,
        help_text="SHA-256 hash of the secure invitation token."
    )
    status = models.CharField(
        max_length=16,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        help_text="Current invitation status."
    )
    expires_at = models.DateTimeField(help_text="Expiry time (24 hours from generation).")
    accepted_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp of acceptance.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='issued_guardian_invitations'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'parents'
        verbose_name = "Guardian Invitation"
        verbose_name_plural = "Guardian Invitations"
        ordering = ['-created_at']

    @property
    def effective_status(self):
        """Dynamic resolution of status accounting for wall-clock expiry."""
        from django.utils import timezone
        if self.status == self.InvitationStatus.PENDING and timezone.now() > self.expires_at:
            return self.InvitationStatus.EXPIRED
        return self.status

    def is_valid(self):
        from django.utils import timezone
        return self.status == self.InvitationStatus.PENDING and timezone.now() <= self.expires_at

    def __str__(self):
        return f"Guardian Invitation for {self.guardian.full_name} [{self.effective_status}]"
