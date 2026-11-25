import uuid
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models


class ActionChoices(models.TextChoices):
    CREATE = 'CREATE', 'Create'
    UPDATE = 'UPDATE', 'Update'
    DELETE = 'DELETE', 'Delete'
    ACTIVATE = 'ACTIVATE', 'Activate'
    DEACTIVATE = 'DEACTIVATE', 'Deactivate'
    APPROVE = 'APPROVE', 'Approve'
    REJECT = 'REJECT', 'Reject'
    CANCEL = 'CANCEL', 'Cancel'
    ASSIGN = 'ASSIGN', 'Assign'
    UNASSIGN = 'UNASSIGN', 'Unassign'
    STATUS_CHANGE = 'STATUS_CHANGE', 'Status Change'
    LOGIN = 'LOGIN', 'Login'
    LOGOUT = 'LOGOUT', 'Logout'
    LOGIN_FAILED = 'LOGIN_FAILED', 'Login Failed'
    EXPORT = 'EXPORT', 'Export'
    OTHER = 'OTHER', 'Other'
    NOTICE_CREATED = 'notice.created', 'Notice Created'
    NOTICE_PUBLISHED = 'notice.published', 'Notice Published'
    NOTICE_SCHEDULED = 'notice.scheduled', 'Notice Scheduled'
    NOTICE_EDITED = 'notice.edited', 'Notice Edited'
    NOTICE_DELETED = 'notice.deleted', 'Notice Deleted'
    NOTICE_ATTACHMENT_ADDED = 'notice.attachment.added', 'Notice Attachment Added'
    NOTICE_ATTACHMENT_REMOVED = 'notice.attachment.removed', 'Notice Attachment Removed'
    EVENT_PUBLISHED = 'event.published', 'Event Published'
    EVENT_EDITED = 'event.edited', 'Event Edited'
    EVENT_CANCELLED = 'event.cancelled', 'Event Cancelled'
    EVENT_DELETED = 'event.deleted', 'Event Deleted'
    FEE_HEAD_CREATED = 'fee_head.created', 'Fee Head Created'
    FEE_HEAD_EDITED = 'fee_head.edited', 'Fee Head Edited'
    FEE_HEAD_DEACTIVATED = 'fee_head.deactivated', 'Fee Head Deactivated'
    FEE_STRUCTURE_CREATED = 'fee_structure.created', 'Fee Structure Created'
    FEE_STRUCTURE_NEW_VERSION = 'fee_structure.new_version', 'Fee Structure New Version'
    FEE_STRUCTURE_ACTIVATED = 'fee_structure.activated', 'Fee Structure Activated'
    STUDENT_OVERRIDE_CREATED = 'student_override.created', 'Student Fee Override Created'
    STUDENT_OVERRIDE_EDITED = 'student_override.edited', 'Student Fee Override Edited'
    LEDGER_GENERATED = 'ledger.generated', 'Fee Ledger Generated'
    INVOICE_CANCELLED = 'invoice.cancelled', 'Invoice Cancelled'
    INVOICE_LATE_FEE_ADDED = 'invoice.late_fee_added', 'Invoice Late Fee Added'
    CONCESSION_APPLIED = 'concession.applied', 'Concession Applied'
    CONCESSION_REVOKED = 'concession.revoked', 'Concession Revoked'
    WAIVER_APPLIED = 'waiver.applied', 'Waiver Applied'
    PAYMENT_MANUAL_RECORDED = 'payment.manual_recorded', 'Manual Payment Recorded'
    PAYMENT_ATTEMPT_INITIATED = 'payment_attempt.initiated', 'Payment Attempt Initiated'
    PAYMENT_ATTEMPT_COMPLETED = 'payment_attempt.completed', 'Payment Attempt Completed'
    PAYMENT_ATTEMPT_FAILED = 'payment_attempt.failed', 'Payment Attempt Failed'
    WEBHOOK_RECEIVED = 'webhook.received', 'Payment Webhook Received'
    WEBHOOK_PROCESSED = 'webhook.processed', 'Payment Webhook Processed'
    RECEIPT_ISSUED = 'receipt.issued', 'Receipt Issued'
    EXAM_TYPE_CREATED = 'exam_type.created', 'Exam Type Created'
    EXAM_TYPE_EDITED = 'exam_type.edited', 'Exam Type Edited'
    EXAM_TYPE_DEACTIVATED = 'exam_type.deactivated', 'Exam Type Deactivated'
    EXAM_CREATED = 'exam.created', 'Exam Created'
    EXAM_EDITED = 'exam.edited', 'Exam Edited'
    EXAM_CANCELLED = 'exam.cancelled', 'Exam Cancelled'
    EXAM_SCHEDULE_UPDATED = 'exam_schedule.updated', 'Exam Schedule Updated'
    GRADE_SCHEME_CREATED = 'grade_scheme.created', 'Grade Scheme Created'
    GRADE_SCHEME_NEW_VERSION = 'grade_scheme.new_version', 'Grade Scheme New Version'
    GRADE_SCHEME_ACTIVATED = 'grade_scheme.activated', 'Grade Scheme Activated'
    MARKS_ENTERED = 'marks.entered', 'Marks Entered'
    MARKS_IMPORTED = 'marks.imported', 'Marks Imported'
    MARKS_CORRECTED_BY_ADMIN = 'marks.corrected_by_admin', 'Marks Corrected By Admin'
    MARKS_CLASS_TEACHER_CROSS_SUBJECT_EDIT = 'marks.class_teacher_cross_subject_edit', 'Class Teacher Cross-Subject Edit'
    SECTION_MARKED_DONE = 'section.marked_done', 'Section Marked Done'
    SECTION_REVERTED_DONE = 'section.reverted_done', 'Section Reverted Done'
    SECTION_MARKED_DONE_ON_BEHALF = 'section.marked_done_on_behalf', 'Section Marked Done On Behalf'
    SECTION_REVERTED_DONE_ON_BEHALF = 'section.reverted_done_on_behalf', 'Section Reverted Done On Behalf'
    CLASS_PUBLISHED = 'class.published', 'Class Exam Results Published'
    CLASS_UNPUBLISHED = 'class.unpublished', 'Class Exam Results Unpublished'
    REPORT_CARD_GENERATED = 'report_card.generated', 'Report Cards Generated'
    REPORT_EXPORTED = 'report.exported', 'Report Exported'


class ModuleChoices(models.TextChoices):
    STUDENTS = 'STUDENTS', 'Student Management'
    PARENTS = 'PARENTS', 'Parent & Guardian Management'
    ACADEMICS = 'ACADEMICS', 'Academic Management'
    STAFF = 'STAFF', 'Staff Management'
    ATTENDANCE = 'ATTENDANCE', 'Attendance Management'
    HOLIDAYS = 'HOLIDAYS', 'Holiday Master'
    LEAVES = 'LEAVES', 'Leave Management'
    TIMETABLES = 'TIMETABLES', 'Timetable Management'
    SETTINGS = 'SETTINGS', 'School Settings'
    AUTH = 'AUTH', 'Authentication & Security'
    ACTIVITY_LOGS = 'ACTIVITY_LOGS', 'Activity Logs'
    ADMISSIONS = 'ADMISSIONS', 'Admission Management'
    PROMOTIONS = 'PROMOTIONS', 'Promotion Management'
    LIBRARY = 'LIBRARY', 'Library Management'
    CERTIFICATES = 'CERTIFICATES', 'Certificate Management'
    ALUMNI = 'ALUMNI', 'Alumni Management'
    NOTICES = 'NOTICES', 'Notice Board'
    EVENTS = 'EVENTS', 'Events and Calendar'
    FEES = 'FEES', 'Fee Management'
    EXAMS = 'EXAMS', 'Examination Management'
    REPORTS = 'REPORTS', 'Dashboard & Reports'


class ActivityLogQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise PermissionDenied("Activity logs are immutable audit records and cannot be bulk updated.")

    def delete(self):
        raise PermissionDenied("Activity logs are immutable audit records and cannot be bulk deleted.")


class ActivityLogManager(models.Manager.from_queryset(ActivityLogQuerySet)):
    pass


class ActivityLog(models.Model):
    """
    Centralized, immutable audit trail of critical activities performed across the School ERP.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text='Unique identifier for the activity log entry.'
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activity_logs',
        help_text='User who initiated the action. Null for unauthenticated or system events.'
    )
    actor_name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Immutable snapshot of actor's full name at the time of the event."
    )
    actor_username = models.CharField(
        max_length=150,
        blank=True,
        help_text="Immutable snapshot of actor's username at the time of the event."
    )
    action = models.CharField(
        max_length=64,
        choices=ActionChoices.choices,
        db_index=True,
        help_text='Type of operation performed.'
    )
    module = models.CharField(
        max_length=50,
        choices=ModuleChoices.choices,
        db_index=True,
        help_text='Business domain where the action originated.'
    )
    entity_type = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text='Name of affected entity/model (e.g., Student, AttendanceRecord).'
    )
    entity_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text='String representation of affected entity primary key.'
    )
    entity_display = models.CharField(
        max_length=255,
        blank=True,
        help_text='Human-readable descriptor of the entity (e.g., student name, class code).'
    )
    description = models.TextField(
        blank=True,
        help_text='Human-readable prose explaining what occurred.'
    )
    changes = models.JSONField(
        default=dict,
        blank=True,
        help_text='Structured field diff: {"field_name": {"old": ..., "new": ...}}.'
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text='Sanitized auxiliary contextual information.'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text='Client IP address from which the request was issued.'
    )
    user_agent = models.TextField(
        blank=True,
        help_text='Client user-agent string.'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text='Timestamp when the activity occurred.'
    )

    objects = ActivityLogManager()

    class Meta:
        verbose_name = 'Activity Log'
        verbose_name_plural = 'Activity Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at', 'module'], name='idx_actlog_created_module'),
            models.Index(fields=['-created_at', 'action'], name='idx_actlog_created_action'),
            models.Index(fields=['entity_type', 'entity_id'], name='idx_actlog_entity'),
            models.Index(fields=['actor', '-created_at'], name='idx_actlog_actor_created'),
        ]

    def __str__(self):
        return f"[{self.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {self.actor_username or 'system'}: {self.action} on {self.module}"

    def save(self, *args, **kwargs):
        """
        Enforce application-level immutability.
        Prevent existing logs from being updated.
        """
        if not self._state.adding and self.pk and ActivityLog.objects.filter(pk=self.pk).exists():
            raise PermissionDenied("Activity logs are immutable audit records and cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """
        Enforce application-level immutability.
        Prevent logs from being deleted.
        """
        raise PermissionDenied("Activity logs are immutable audit records and cannot be deleted.")
