import re
from typing import Optional, Set
from django.db.models import Q, QuerySet
from django.utils import timezone

from academics.models import AcademicYear, AcademicClass
from staff.models import ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import StudentEnrolment
from .models import Notice, NoticeRole, NoticeStatus


def get_body_preview(body_markdown: str, max_chars: int = 200) -> str:
    """Strip markdown markers and return plain-text preview up to max_chars."""
    if not body_markdown:
        return ""
    # Strip markdown headers, bold, italics, code blocks, links, images
    text = body_markdown
    text = re.sub(r'```[\s\S]*?```', '', text)  # Code blocks
    text = re.sub(r'`[^`]*`', '', text)        # Inline code
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)  # Images
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)  # Links -> text
    text = re.sub(r'[*_~#>-]', ' ', text)       # Markdown formatting chars
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) > max_chars:
        return text[:max_chars].rstrip() + "..."
    return text


def effective_status(notice: Notice, now=None) -> str:
    """Authoritative read-time status computation per spec §5."""
    if now is None:
        now = timezone.now()
    if notice.status == NoticeStatus.DRAFT:
        return NoticeStatus.DRAFT
    if notice.publish_at > now:
        return NoticeStatus.SCHEDULED
    if notice.expire_at is not None and notice.expire_at <= now:
        return NoticeStatus.EXPIRED
    return NoticeStatus.PUBLISHED


def get_current_academic_year() -> Optional[AcademicYear]:
    """Retrieve currently active academic year, falling back to latest by start_date."""
    year = AcademicYear.objects.filter(is_active=True).first()
    if not year:
        year = AcademicYear.objects.order_by('-start_date').first()
    return year


def get_teacher_assigned_classes(user, academic_year=None) -> QuerySet:
    """
    Returns AcademicClass offerings where the teacher has either a ClassTeacherAssignment
    or a SubjectTeacherAssignment for the specified (or current) academic year.
    """
    if academic_year is None:
        academic_year = get_current_academic_year()

    staff = getattr(user, 'staff_profile', None)
    if not staff:
        return AcademicClass.objects.none()

    # 1. From ClassTeacherAssignment (assigned to section)
    cta_class_ids = ClassTeacherAssignment.objects.filter(
        teacher=staff,
        academic_year=academic_year
    ).values_list('section__academic_class_id', flat=True)

    # 2. From SubjectTeacherAssignment (assigned directly to academic_class)
    sta_class_ids = SubjectTeacherAssignment.objects.filter(
        teacher=staff,
        academic_year=academic_year
    ).values_list('academic_class_id', flat=True)

    combined_class_ids = set(cta_class_ids).union(set(sta_class_ids))
    return AcademicClass.objects.filter(id__in=combined_class_ids)


def notices_for_user(user, now=None) -> QuerySet:
    """
    Authoritative targeting resolution selector per spec §3.
    Only notices whose effective status is PUBLISHED are returned.
    DRAFT, SCHEDULED, and EXPIRED notices are never returned.
    Resolves the logged-in user's role and computes class-level targeting.
    """
    if now is None:
        now = timezone.now()

    if not user or not user.is_authenticated or not user.is_active:
        return Notice.objects.none()

    # Base candidate pool: non-draft, published, not expired
    base_qs = Notice.objects.filter(
        status__in=[NoticeStatus.PUBLISHED, NoticeStatus.SCHEDULED],
        publish_at__lte=now
    ).filter(
        Q(expire_at__isnull=True) | Q(expire_at__gt=now)
    ).exclude(
        status=NoticeStatus.DRAFT
    ).prefetch_related('target_classes', 'attachments')

    current_year = get_current_academic_year()
    role_queries = []

    # Detect user identities
    user_roles: Set[str] = set()

    # 1. Student / Alumni
    student = getattr(user, 'student_profile', None)
    if student or user.groups.filter(name='Student').exists():
        is_alumni = False
        if student and hasattr(student, 'alumni_profile') and student.alumni_profile is not None:
            is_alumni = True
        elif user.groups.filter(name='Alumni').exists():
            is_alumni = True

        if is_alumni:
            user_roles.add(NoticeRole.ALUMNI)
            # Alumni visibility: target_roles has ALUMNI or ALL
            role_queries.append(
                Q(target_roles__contains=[NoticeRole.ALUMNI]) |
                Q(target_roles__contains=[NoticeRole.ALL])
            )
        else:
            user_roles.add(NoticeRole.STUDENT)
            # Student visibility: target_roles has STUDENT or ALL
            # AND (target_classes empty OR student's current class in target_classes)
            student_class_id = None
            if student and current_year:
                enr = StudentEnrolment.objects.filter(
                    student=student,
                    academic_year=current_year,
                    status=StudentEnrolment.EnrolmentStatus.ACTIVE
                ).first()
                if enr:
                    student_class_id = enr.academic_class_id

            student_role_q = Q(target_roles__contains=[NoticeRole.STUDENT]) | Q(target_roles__contains=[NoticeRole.ALL])
            if student_class_id:
                class_q = Q(target_classes__isnull=True) | Q(target_classes=student_class_id)
            else:
                class_q = Q(target_classes__isnull=True)
            role_queries.append(student_role_q & class_q)

    # 2. Parent / Guardian
    guardian = getattr(user, 'guardian_profile', None)
    if guardian or user.groups.filter(name='Parent').exists():
        user_roles.add(NoticeRole.PARENT)
        # Parent visibility: target_roles has PARENT or ALL
        # AND (target_classes empty OR ANY linked child's current class in target_classes)
        child_class_ids = set()
        if guardian and guardian.family and current_year:
            children = guardian.family.students.all()
            if children.exists():
                child_class_ids = set(
                    StudentEnrolment.objects.filter(
                        student__in=children,
                        academic_year=current_year,
                        status=StudentEnrolment.EnrolmentStatus.ACTIVE
                    ).values_list('academic_class_id', flat=True)
                )

        parent_role_q = Q(target_roles__contains=[NoticeRole.PARENT]) | Q(target_roles__contains=[NoticeRole.ALL])
        if child_class_ids:
            class_q = Q(target_classes__isnull=True) | Q(target_classes__in=child_class_ids)
        else:
            class_q = Q(target_classes__isnull=True)
        role_queries.append(parent_role_q & class_q)

    # 3. Staff / Teacher
    staff = getattr(user, 'staff_profile', None)
    is_teacher = False
    if staff:
        if staff.category and getattr(staff.category, 'is_teaching', False):
            is_teacher = True
    elif user.groups.filter(name='Teacher').exists():
        is_teacher = True

    if is_teacher:
        user_roles.add(NoticeRole.TEACHER)
        # Teacher visibility: target_roles has TEACHER or ALL
        # AND (target_classes empty OR ANY of teacher's assigned classes in target_classes)
        assigned_class_ids = set(get_teacher_assigned_classes(user, current_year).values_list('id', flat=True))
        teacher_role_q = Q(target_roles__contains=[NoticeRole.TEACHER]) | Q(target_roles__contains=[NoticeRole.ALL])
        if assigned_class_ids:
            class_q = Q(target_classes__isnull=True) | Q(target_classes__in=assigned_class_ids)
        else:
            class_q = Q(target_classes__isnull=True)
        role_queries.append(teacher_role_q & class_q)
    elif staff or user.groups.filter(name='Staff').exists():
        user_roles.add(NoticeRole.STAFF)
        # Staff (non-teaching) visibility: target_roles has STAFF or ALL (target_classes is empty)
        role_queries.append(
            (Q(target_roles__contains=[NoticeRole.STAFF]) | Q(target_roles__contains=[NoticeRole.ALL])) &
            Q(target_classes__isnull=True)
        )

    # If user has no portal role identified, return empty
    if not role_queries:
        return Notice.objects.none()

    # Combine all applicable role filters via OR
    combined_filter = role_queries[0]
    for q in role_queries[1:]:
        combined_filter |= q

    return base_qs.filter(combined_filter).distinct().order_by('-publish_at')


def list_management_notices(user, params=None, now=None) -> QuerySet:
    """
    QuerySet for Admin / Principal / Teacher management endpoints.
    - Admin & Principal see all notices (all authors).
    - Teachers only see their own notices (author=user).
    - Supports status, author, search, publish_at_from, publish_at_to filters.
    """
    if now is None:
        now = timezone.now()

    qs = Notice.objects.select_related('author', 'last_edited_by').prefetch_related(
        'target_classes__class_grade',
        'target_classes__academic_year',
        'attachments'
    )

    is_admin = user.is_superuser or user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists()
    if not is_admin:
        # Teacher view: restrict to own authored notices
        qs = qs.filter(author=user)

    if not params:
        return qs.order_by('-publish_at')

    status_filter = (params.get('status') or '').strip().upper()
    if status_filter == 'DRAFT':
        qs = qs.filter(status=NoticeStatus.DRAFT)
    elif status_filter == 'SCHEDULED':
        qs = qs.exclude(status=NoticeStatus.DRAFT).filter(publish_at__gt=now)
    elif status_filter == 'PUBLISHED':
        qs = qs.exclude(status=NoticeStatus.DRAFT).filter(
            publish_at__lte=now
        ).filter(
            Q(expire_at__isnull=True) | Q(expire_at__gt=now)
        )
    elif status_filter == 'EXPIRED':
        qs = qs.exclude(status=NoticeStatus.DRAFT).filter(
            expire_at__isnull=False,
            expire_at__lte=now
        )
    # 'ALL' or empty means no status filtering

    author_id = params.get('author')
    if author_id and is_admin:
        qs = qs.filter(author_id=author_id)

    search = (params.get('search') or '').strip()
    if search:
        qs = qs.filter(
            Q(title__icontains=search) | Q(body_markdown__icontains=search)
        )

    publish_at_from = params.get('publish_at_from')
    if publish_at_from:
        qs = qs.filter(publish_at__gte=publish_at_from)

    publish_at_to = params.get('publish_at_to')
    if publish_at_to:
        qs = qs.filter(publish_at__lte=publish_at_to)

    return qs.order_by('-publish_at')
