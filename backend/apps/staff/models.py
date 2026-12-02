import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


def validate_image_file_extension_and_size(file):
    """Validate uploaded image size (max 2MB) and supported extensions."""
    max_size_mb = 2
    if file.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"Image file size cannot exceed {max_size_mb} MB.")

    valid_extensions = ('.png', '.jpg', '.jpeg', '.webp')
    name = file.name.lower()
    if not any(name.endswith(ext) for ext in valid_extensions):
        raise ValidationError("Only .png, .jpg, .jpeg, and .webp images are supported.")


def staff_photo_upload_path(instance, filename):
    """Generate safe unique storage path for staff profile photo."""
    ext = filename.split('.')[-1].lower() if '.' in filename else 'jpg'
    return f"staff/photos/{instance.id}_{uuid.uuid4().hex[:8]}.{ext}"


class StaffCategory(models.Model):
    """
    Configurable Staff Category (e.g. Teacher, Principal, Accountant, Librarian, Receptionist, Support Staff).
    Allows school admin to define roles and classify staff as teaching or non-teaching.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True, help_text="Category name, e.g. 'Teacher', 'Principal'.")
    code = models.CharField(max_length=64, unique=True, help_text="Unique category identifier code, e.g. 'TEACHER'.")
    is_teaching = models.BooleanField(
        default=False,
        help_text="Flag indicating if staff in this category are teaching staff eligible for class/subject assignments."
    )
    description = models.TextField(blank=True, default="", help_text="Optional description of the category responsibilities.")
    is_active = models.BooleanField(default=True, help_text="Active status flag for safe deactivation.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Staff Category"
        verbose_name_plural = "Staff Categories"
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name="unique_staff_category_name_ci"),
            models.UniqueConstraint(Lower('code'), name="unique_staff_category_code_ci"),
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs_name = StaffCategory.objects.filter(name__iexact=self.name)
            if self.pk:
                qs_name = qs_name.exclude(pk=self.pk)
            if qs_name.exists():
                raise ValidationError({"name": f"A staff category with the name '{self.name}' already exists."})

        if self.code:
            self.code = self.code.strip().upper()
            qs_code = StaffCategory.objects.filter(code__iexact=self.code)
            if self.pk:
                qs_code = qs_code.exclude(pk=self.pk)
            if qs_code.exists():
                raise ValidationError({"code": f"A staff category with the code '{self.code}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.staff_members.exists():
            raise ValidationError("Cannot delete staff category because staff records are assigned to it. Deactivate it instead.")
        super().delete(*args, **kwargs)

    def __str__(self):
        type_str = "Teaching" if self.is_teaching else "Non-Teaching"
        return f"{self.name} ({type_str})"


class Department(models.Model):
    """
    School Department (e.g. Mathematics, Science, Humanities, Administration, Sports, Accounts).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True, help_text="Department name, e.g. 'Mathematics', 'Science'.")
    code = models.CharField(max_length=64, unique=True, help_text="Unique departmental code, e.g. 'MATH', 'SCI'.")
    description = models.TextField(blank=True, default="", help_text="Optional description of the department.")
    is_active = models.BooleanField(default=True, help_text="Active status flag for safe deactivation.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name="unique_staff_department_name_ci"),
            models.UniqueConstraint(Lower('code'), name="unique_staff_department_code_ci"),
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs_name = Department.objects.filter(name__iexact=self.name)
            if self.pk:
                qs_name = qs_name.exclude(pk=self.pk)
            if qs_name.exists():
                raise ValidationError({"name": f"A department with the name '{self.name}' already exists."})

        if self.code:
            self.code = self.code.strip().upper()
            qs_code = Department.objects.filter(code__iexact=self.code)
            if self.pk:
                qs_code = qs_code.exclude(pk=self.pk)
            if qs_code.exists():
                raise ValidationError({"code": f"A department with the code '{self.code}' already exists."})

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.staff_members.exists() or self.designations.exists():
            raise ValidationError("Cannot delete department because historical staff records or designations depend on it. Deactivate it instead.")
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Designation(models.Model):
    """
    Staff Designation / Job Title (e.g. Senior Teacher, Head of Department, Accountant, Librarian).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True, help_text="Designation title, e.g. 'Senior Teacher'.")
    code = models.CharField(max_length=64, blank=True, default="", help_text="Optional designation code, e.g. 'SR-TCH'.")
    department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='designations',
        help_text="Optional parent department for this designation."
    )
    description = models.TextField(blank=True, default="", help_text="Optional job description or notes.")
    is_active = models.BooleanField(default=True, help_text="Active status flag for safe deactivation.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Designation"
        verbose_name_plural = "Designations"
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name="unique_staff_designation_name_ci"),
        ]

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
            qs_name = Designation.objects.filter(name__iexact=self.name)
            if self.pk:
                qs_name = qs_name.exclude(pk=self.pk)
            if qs_name.exists():
                raise ValidationError({"name": f"A designation with the title '{self.name}' already exists."})

        if self.code:
            self.code = self.code.strip().upper()

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        if self.code:
            self.code = self.code.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.staff_members.exists():
            raise ValidationError("Cannot delete designation because staff records depend on it. Deactivate it instead.")
        super().delete(*args, **kwargs)

    def __str__(self):
        dept_str = f" - {self.department.name}" if self.department else ""
        return f"{self.name}{dept_str}"


class EmployeeIDSequence(models.Model):
    """
    Concurrency-safe sequence counter for employee IDs per calendar year.
    Utilizes select_for_update() to prevent race conditions during staff onboarding.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    year = models.PositiveIntegerField(unique=True, help_text="Calendar year for this sequence counter.")
    last_sequence = models.PositiveIntegerField(default=0, help_text="Highest sequence allocated for this calendar year.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Employee ID Sequence"
        verbose_name_plural = "Employee ID Sequences"

    def __str__(self):
        return f"Year {self.year}: Last Sequence {self.last_sequence}"


class Staff(models.Model):
    """
    Independent profile for teaching and non-teaching staff members.
    Decoupled from authentication User model.
    """
    class GenderChoices(models.TextChoices):
        MALE = 'MALE', 'Male'
        FEMALE = 'FEMALE', 'Female'
        OTHER = 'OTHER', 'Other'
        NOT_SPECIFIED = 'NOT_SPECIFIED', 'Not Specified'

    class EmploymentType(models.TextChoices):
        PERMANENT = 'PERMANENT', 'Permanent'
        CONTRACT = 'CONTRACT', 'Contract'
        PART_TIME = 'PART_TIME', 'Part-time'
        TEMPORARY = 'TEMPORARY', 'Temporary'

    class EmploymentStatus(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        ON_LEAVE = 'ON_LEAVE', 'On Leave'
        RESIGNED = 'RESIGNED', 'Resigned'
        TERMINATED = 'TERMINATED', 'Terminated'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee_id = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Automatically generated unique Employee ID (e.g. EMP20260001)."
    )
    full_name = models.CharField(max_length=255, help_text="Full legal name of the staff member.")
    category = models.ForeignKey(
        StaffCategory,
        on_delete=models.PROTECT,
        related_name='staff_members',
        help_text="Configurable staff category (Teaching or Non-teaching)."
    )
    department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='staff_members',
        help_text="Assigned department."
    )
    designation = models.ForeignKey(
        Designation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='staff_members',
        help_text="Official designation / job title."
    )
    gender = models.CharField(
        max_length=16,
        choices=GenderChoices.choices,
        default=GenderChoices.NOT_SPECIFIED,
        help_text="Gender identity."
    )
    date_of_birth = models.DateField(null=True, blank=True, help_text="Date of birth.")
    joining_date = models.DateField(help_text="Official joining date at the institution.")
    employment_type = models.CharField(
        max_length=32,
        choices=EmploymentType.choices,
        default=EmploymentType.PERMANENT,
        help_text="Employment classification."
    )
    employment_status = models.CharField(
        max_length=32,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.ACTIVE,
        help_text="Current lifecycle employment status."
    )
    qualification = models.CharField(max_length=255, blank=True, default="", help_text="Academic qualifications and degrees.")
    experience = models.CharField(max_length=255, blank=True, default="", help_text="Prior work experience details.")
    mobile_number = models.CharField(max_length=32, help_text="Primary contact telephone / mobile number.")
    email = models.EmailField(blank=True, default="", help_text="Official or personal email address.")
    address = models.TextField(blank=True, default="", help_text="Residential or mailing address.")
    photo = models.ImageField(
        upload_to=staff_photo_upload_path,
        null=True,
        blank=True,
        validators=[validate_image_file_extension_and_size],
        help_text="Profile photograph (max 2MB, .jpg, .jpeg, .png, .webp)."
    )
    emergency_contact_name = models.CharField(max_length=255, blank=True, default="", help_text="Optional emergency contact person name.")
    emergency_contact_number = models.CharField(max_length=32, blank=True, default="", help_text="Optional emergency contact phone number.")
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='staff_profile',
        help_text="Optional linked authentication User account created upon invitation acceptance."
    )
    is_active = models.BooleanField(default=True, help_text="Safe deactivation flag.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Staff Member"
        verbose_name_plural = "Staff Members"
        ordering = ['employee_id', 'full_name']
        constraints = [
            models.UniqueConstraint(Lower('employee_id'), name="unique_staff_employee_id_ci"),
        ]

    def clean(self):
        super().clean()
        if self.employee_id:
            self.employee_id = self.employee_id.strip().upper()
            qs = Staff.objects.filter(employee_id__iexact=self.employee_id)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"employee_id": f"Employee ID '{self.employee_id}' is already registered."})

        # Validate designation department compatibility if both are specified
        if self.designation and self.designation.department and self.department:
            if self.designation.department != self.department:
                raise ValidationError({"designation": f"Designation '{self.designation.name}' belongs to department '{self.designation.department.name}', which does not match the selected department '{self.department.name}'."})

    def sync_librarian_role(self):
        """
        If staff member is assigned to Department = 'Library' and Designation = 'Librarian',
        automatically activate them as a Librarian by ensuring they have an active User account
        in the 'Librarian' Group.
        If reassigned away from Library/Librarian, revoke the 'Librarian' Group.
        """
        is_library_dept = bool(
            self.department and (
                'library' in self.department.name.strip().lower() or
                self.department.code.strip().upper() in ('LIB', 'LIBRARY', 'LIBRARY_DEPT')
            )
        )
        is_librarian_desig = bool(
            self.designation and (
                'librarian' in self.designation.name.strip().lower() or
                self.designation.code.strip().upper() in ('LIB', 'LIBRARIAN')
            )
        )

        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Group
        User = get_user_model()
        librarian_group, _ = Group.objects.get_or_create(name='Librarian')
        staff_group, _ = Group.objects.get_or_create(name='Staff')

        user = self.user
        if not user and self.pk:
            user_id = Staff.objects.filter(pk=self.pk).values_list('user_id', flat=True).first()
            if user_id:
                user = User.objects.filter(pk=user_id).first()

        if is_library_dept and is_librarian_desig:
            if not user:
                # Auto-generate a user account for the librarian
                base_username = (self.employee_id or "").strip().lower()
                if not base_username and self.email:
                    base_username = self.email.split('@')[0].lower()
                if not base_username:
                    base_username = f"lib_{self.id.hex[:8]}"

                username = base_username
                counter = 1
                while User.objects.filter(username__iexact=username).exists():
                    username = f"{base_username}_{counter}"
                    counter += 1

                name_parts = (self.full_name or "").strip().split()
                first_name = name_parts[0] if name_parts else "Librarian"
                last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

                user = User.objects.create_user(
                    username=username,
                    email=self.email or "",
                    first_name=first_name,
                    last_name=last_name,
                    is_active=True,
                    is_staff=False,
                    is_superuser=False
                )
                user.set_unusable_password()
                user.save()

                self.user = user
                Staff.objects.filter(pk=self.pk).update(user=user)

            user.groups.add(librarian_group)
            user.groups.add(staff_group)
        else:
            if user and not user.is_superuser:
                if not user.groups.filter(name__in=['School Admin', 'Admin']).exists():
                    user.groups.remove(librarian_group)

    def save(self, *args, **kwargs):
        if self.employee_id:
            self.employee_id = self.employee_id.strip().upper()
        if self.full_name:
            self.full_name = self.full_name.strip()
        super().save(*args, **kwargs)
        self.sync_librarian_role()

    @property
    def is_teaching(self):
        return bool(self.category and self.category.is_teaching)

    @property
    def has_account(self):
        return self.user is not None

    def get_latest_invitation(self):
        return self.invitations.order_by('-created_at').first()

    def __str__(self):
        return f"{self.full_name} ({self.employee_id})"


class StaffInvitation(models.Model):
    """
    Single-use, cryptographically secure invitation token for staff login onboarding.
    Stores only the SHA-256 hash of the token. Expires in 24 hours.
    """
    class InvitationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        EXPIRED = 'EXPIRED', 'Expired'
        REVOKED = 'REVOKED', 'Revoked'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        Staff,
        on_delete=models.CASCADE,
        related_name='invitations',
        help_text="Staff member to whom this invitation was issued."
    )
    token_hash = models.CharField(
        max_length=128,
        unique=True,
        db_index=True,
        help_text="SHA-256 hash of the cryptographically secure single-use invitation token."
    )
    role_group_name = models.CharField(
        max_length=64,
        default="Staff",
        help_text="Pre-configured role / group name assigned on acceptance (e.g. 'Teacher' or 'Staff'). Never School Admin."
    )
    status = models.CharField(
        max_length=16,
        choices=InvitationStatus.choices,
        default=InvitationStatus.PENDING,
        help_text="Invitation status."
    )
    expires_at = models.DateTimeField(help_text="Expiration timestamp (strictly 24 hours from issuance).")
    accepted_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when the staff member accepted the invitation.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Staff Invitation"
        verbose_name_plural = "Staff Invitations"
        ordering = ['-created_at']

    @property
    def effective_status(self):
        """Dynamic resolution of status accounting for wall-clock expiry."""
        if self.status == self.InvitationStatus.PENDING and timezone.now() > self.expires_at:
            return self.InvitationStatus.EXPIRED
        return self.status

    def is_valid(self):
        return self.status == self.InvitationStatus.PENDING and timezone.now() <= self.expires_at

    def __str__(self):
        return f"Invitation for {self.staff.full_name} [{self.effective_status}]"


class ClassTeacherAssignment(models.Model):
    """
    Academic-year-specific Class Teacher assignment for an offered section.
    Enforces at most one Class Teacher per section per academic year.
    Restricted strictly to teaching staff.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='class_teacher_assignments',
        help_text="Academic year for this assignment."
    )
    section = models.ForeignKey(
        'academics.Section',
        on_delete=models.PROTECT,
        related_name='class_teacher_assignments',
        help_text="Assigned academic section."
    )
    teacher = models.ForeignKey(
        Staff,
        on_delete=models.PROTECT,
        related_name='class_teacher_assignments',
        help_text="Assigned teaching staff member."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Class Teacher Assignment"
        verbose_name_plural = "Class Teacher Assignments"
        ordering = ['academic_year', 'section']
        constraints = [
            models.UniqueConstraint(
                fields=['section'],
                name="unique_class_teacher_per_section"
            )
        ]

    def clean(self):
        super().clean()
        if hasattr(self, 'teacher') and self.teacher:
            if not self.teacher.category.is_teaching:
                raise ValidationError({"teacher": "Only teaching staff can receive teacher assignments."})
            if self.teacher.employment_status != Staff.EmploymentStatus.ACTIVE:
                raise ValidationError({"teacher": "Only active staff can receive teacher assignments."})

        if hasattr(self, 'section') and self.section and hasattr(self, 'academic_year') and self.academic_year:
            section_year = self.section.academic_class.academic_year
            if section_year != self.academic_year:
                raise ValidationError({"academic_year": f"Section '{self.section.name}' belongs to academic year '{section_year.name}', which does not match selected year '{self.academic_year.name}'."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.teacher.full_name} - Class Teacher for {self.section} ({self.academic_year.name})"


class SubjectTeacherAssignment(models.Model):
    """
    Academic-year-specific Subject Teacher assignment for a class and section.
    A teacher may teach multiple subjects and sections.
    The same subject may have different teachers in different sections.
    Prevents duplicate assignments and conflicting assignments per section & subject.
    Restricted strictly to teaching staff.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(
        'academics.AcademicYear',
        on_delete=models.PROTECT,
        related_name='subject_teacher_assignments',
        help_text="Academic year for this curriculum assignment."
    )
    academic_class = models.ForeignKey(
        'academics.AcademicClass',
        on_delete=models.PROTECT,
        related_name='subject_teacher_assignments',
        help_text="Academic class offering."
    )
    section = models.ForeignKey(
        'academics.Section',
        on_delete=models.PROTECT,
        related_name='subject_teacher_assignments',
        help_text="Class section."
    )
    subject = models.ForeignKey(
        'academics.Subject',
        on_delete=models.PROTECT,
        related_name='subject_teacher_assignments',
        help_text="Subject from the catalogue."
    )
    teacher = models.ForeignKey(
        Staff,
        on_delete=models.PROTECT,
        related_name='subject_teacher_assignments',
        help_text="Assigned teaching staff member."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'staff'
        verbose_name = "Subject Teacher Assignment"
        verbose_name_plural = "Subject Teacher Assignments"
        ordering = ['academic_year', 'academic_class', 'section', 'subject']
        constraints = [
            models.UniqueConstraint(
                fields=['section', 'subject'],
                name="unique_teacher_per_section_subject"
            )
        ]

    def clean(self):
        super().clean()
        from academics.models import ClassSubject

        if hasattr(self, 'teacher') and self.teacher:
            if not self.teacher.category.is_teaching:
                raise ValidationError({"teacher": "Only teaching staff can receive teacher assignments."})
            if self.teacher.employment_status != Staff.EmploymentStatus.ACTIVE:
                raise ValidationError({"teacher": "Only active staff can receive teacher assignments."})

        if hasattr(self, 'section') and self.section and hasattr(self, 'academic_class') and self.academic_class:
            if self.section.academic_class != self.academic_class:
                raise ValidationError({"section": f"Section '{self.section.name}' does not belong to class '{self.academic_class.class_grade.name}'."})

        if hasattr(self, 'academic_class') and self.academic_class and hasattr(self, 'academic_year') and self.academic_year:
            if self.academic_class.academic_year != self.academic_year:
                raise ValidationError({"academic_year": f"Class '{self.academic_class.class_grade.name}' belongs to academic year '{self.academic_class.academic_year.name}', which does not match '{self.academic_year.name}'."})

        if hasattr(self, 'academic_class') and self.academic_class and hasattr(self, 'subject') and self.subject:
            is_offered = ClassSubject.objects.filter(
                academic_class=self.academic_class,
                subject=self.subject,
                is_active=True
            ).exists()
            if not is_offered:
                raise ValidationError({"subject": f"Subject '{self.subject.name}' is not allocated to class '{self.academic_class.class_grade.name}'."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.teacher.full_name} teaches {self.subject.name} in {self.section} ({self.academic_year.name})"

