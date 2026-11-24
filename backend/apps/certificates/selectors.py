from django.db.models import Q
from .models import (
    CertificateType,
    CertificateTemplate,
    CertificateTemplateVersion,
    Certificate,
    CertificateRequest,
)


def list_certificate_types(*, is_active: bool | None = None):
    qs = CertificateType.objects.all().prefetch_related('templates')
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def get_certificate_type_by_code(code: str) -> CertificateType | None:
    return CertificateType.objects.filter(code__iexact=code).first()


def list_certificate_templates(*, type_code: str | None = None, is_active: bool | None = None):
    qs = CertificateTemplate.objects.select_related('certificate_type').prefetch_related('versions')
    if type_code:
        qs = qs.filter(certificate_type__code__iexact=type_code)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def get_certificate_template_by_id(template_id: str) -> CertificateTemplate | None:
    return CertificateTemplate.objects.select_related('certificate_type').prefetch_related('versions').filter(id=template_id).first()


def list_certificates(
    *,
    student_id: str | None = None,
    type_code: str | None = None,
    academic_year_id: str | None = None,
    status: str | None = None,
    search: str | None = None,
):
    qs = Certificate.objects.select_related(
        'student',
        'certificate_type',
        'academic_year',
        'issued_by',
        'template_version',
        'reissue_of'
    )
    if student_id:
        qs = qs.filter(student_id=student_id)
    if type_code:
        qs = qs.filter(certificate_type__code__iexact=type_code)
    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
    if status:
        qs = qs.filter(status=status)
    if search:
        qs = qs.filter(
            Q(number__icontains=search) |
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(student__admission_number__icontains=search) |
            Q(verification_code__icontains=search)
        )
    return qs


def get_certificate_by_id(cert_id: str) -> Certificate | None:
    return Certificate.objects.select_related(
        'student',
        'certificate_type',
        'academic_year',
        'issued_by',
        'template_version',
        'reissue_of'
    ).filter(id=cert_id).first()


def get_certificate_by_verification_code(code: str) -> Certificate | None:
    return Certificate.objects.select_related(
        'student',
        'certificate_type',
        'academic_year',
        'template_version'
    ).filter(verification_code=code).first()


def list_certificate_requests(
    *,
    student_id: str | None = None,
    type_code: str | None = None,
    status: str | None = None,
    user=None,
    search: str | None = None
):
    qs = CertificateRequest.objects.select_related(
        'student',
        'certificate_type',
        'requested_by_user',
        'reviewed_by',
        'issued_certificate'
    )
    if student_id:
        qs = qs.filter(student_id=student_id)
    if type_code:
        qs = qs.filter(certificate_type__code__iexact=type_code)
    if status:
        qs = qs.filter(status=status)
    if user and not user.groups.filter(name__in=['School Admin', 'Admin', 'Principal']).exists() and not user.is_superuser:
        qs = qs.filter(requested_by_user=user)
    if search:
        qs = qs.filter(
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(student__admission_number__icontains=search)
        )
    return qs
