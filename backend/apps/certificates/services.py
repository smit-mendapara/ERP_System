import base64
import io
import re
import secrets
from datetime import timedelta
import jinja2
import qrcode
from xhtml2pdf import pisa
from xhtml2pdf.properties import NON_INHERITED_FRAG_INITIALS

# xhtml2pdf bugfix: CSS border properties are not inherited in the CSS standard, but
# xhtml2pdf omitted border-width, border-style, and border-color from NON_INHERITED_FRAG_INITIALS.
# This causes body border definitions (such as certificate border frames) to cascade onto
# all descendant block and table elements (rendering unwanted rows and columns).
for _side in ('Top', 'Bottom', 'Left', 'Right'):
    NON_INHERITED_FRAG_INITIALS[f'border{_side}Width'] = 0
    NON_INHERITED_FRAG_INITIALS[f'border{_side}Style'] = 'none'
    NON_INHERITED_FRAG_INITIALS[f'border{_side}Color'] = None

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from academics.models import AcademicYear
from school_settings.models import SchoolProfile
from students.models import Student, StudentEnrolment
from .models import (
    CertificateType,
    CertificateTemplate,
    CertificateTemplateVersion,
    CertificateNumberSequence,
    Certificate,
    CertificateRequest,
)


def generate_verification_code(length: int = 10) -> str:
    """Generate an unguessable, non-ambiguous uppercase verification short-code."""
    chars = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    while True:
        code = "".join(secrets.choice(chars) for _ in range(length))
        if not Certificate.objects.filter(verification_code=code).exists():
            return code


def generate_qr_code_data_uri(content: str) -> str:
    """Generate a high-contrast PNG QR code as a base64 data-URI."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4,
        border=1,
    )
    qr.add_data(content)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64_data = base64.b64encode(buffer.getvalue()).decode('ascii')
    return f"data:image/png;base64,{b64_data}"


def build_academic_year_short_code(academic_year: AcademicYear) -> str:
    """e.g. 2026-2027 -> 2026-27, or preserve already short code."""
    name = (academic_year.name or "").strip()
    match = re.match(r'^(\d{4})[–\-](\d{4})$', name)
    if match:
        start_yr, end_yr = match.groups()
        return f"{start_yr}-{end_yr[-2:]}"
    return name or "YEAR"


def allocate_certificate_number(cert_type: CertificateType, academic_year: AcademicYear) -> tuple[str, int]:
    """
    Allocate the next gap-free sequential certificate number for (type, year).
    Uses select_for_update() inside an atomic transaction.
    """
    seq, _ = CertificateNumberSequence.objects.select_for_update().get_or_create(
        certificate_type=cert_type,
        academic_year=academic_year,
        defaults={'last_value': 0}
    )
    seq.last_value += 1
    seq.save(update_fields=['last_value', 'updated_at'])

    year_code = build_academic_year_short_code(academic_year)
    padded_val = str(seq.last_value).zfill(cert_type.sequence_padding)
    number = f"{cert_type.sequence_prefix}/{year_code}/{padded_val}"
    return number, seq.last_value


def build_template_context(
    *,
    student: Student,
    enrolment: StudentEnrolment | None,
    cert_type: CertificateType,
    certificate_number: str,
    verification_code: str,
    verification_url: str,
    issue_date,
    valid_until=None,
    custom_inputs: dict | None = None
) -> dict:
    """Build structured namespaced Jinja2 rendering context."""
    school = SchoolProfile.objects.first()
    school_name = school.name if school else "Institutional School"
    school_address = school.address if school else ""
    school_contact = school.contact_number if school else ""
    school_email = school.email if school else ""
    school_website = school.website if school else ""

    qr_uri = generate_qr_code_data_uri(verification_url)

    if enrolment and enrolment.academic_class:
        if hasattr(enrolment.academic_class, 'class_grade') and enrolment.academic_class.class_grade:
            class_name = enrolment.academic_class.class_grade.name
        else:
            class_name = getattr(enrolment.academic_class, 'name', 'N/A')
    else:
        class_name = "N/A"
    section_name = enrolment.section.name if enrolment and enrolment.section else "N/A"
    roll_number = str(enrolment.roll_number) if enrolment and enrolment.roll_number is not None else "N/A"
    ay_name = enrolment.academic_year.name if enrolment and enrolment.academic_year else "N/A"

    context = {
        'student': {
            'id': str(student.id),
            'first_name': student.first_name,
            'middle_name': student.middle_name or "",
            'last_name': student.last_name,
            'full_name': f"{student.first_name} {student.last_name}".strip(),
            'admission_number': student.admission_number,
            'date_of_birth': str(student.date_of_birth) if student.date_of_birth else "N/A",
            'gender': student.get_gender_display(),
            'blood_group': student.blood_group or "Unknown",
            'status': student.status,
        },
        'enrolment': {
            'class_name': class_name,
            'section_name': section_name,
            'roll_number': roll_number,
            'academic_year': ay_name,
        },
        'school': {
            'name': school_name,
            'address': school_address,
            'contact_number': school_contact,
            'email': school_email,
            'website': school_website,
        },
        'certificate': {
            'number': certificate_number,
            'issue_date': str(issue_date),
            'valid_until': str(valid_until) if valid_until else "",
            'verification_code': verification_code,
            'verification_url': verification_url,
            'qr_code_data_uri': qr_uri,
        },
        'custom': custom_inputs or {},
    }
    return context


def render_html_template(html_content: str, context: dict) -> str:
    """Render HTML with Jinja2 under strict undefined evaluation."""
    env = jinja2.Environment(
        undefined=jinja2.StrictUndefined,
        autoescape=False,
    )
    try:
        tmpl = env.from_string(html_content)
        return tmpl.render(**context)
    except jinja2.UndefinedError as e:
        raise ValidationError(f"Template rendering error: {str(e)}")
    except jinja2.TemplateSyntaxError as e:
        raise ValidationError(f"Template syntax error at line {e.lineno}: {e.message}")


def create_or_update_template_version(
    template: CertificateTemplate,
    html_content: str,
    user,
    note: str = ""
) -> CertificateTemplateVersion:
    """Add a new immutable version to a CertificateTemplate."""
    # Test render against dummy context to ensure Jinja syntax is valid
    dummy_context = {
        'student': {
            'id': '00000000-0000-0000-0000-000000000000',
            'first_name': 'Test',
            'middle_name': '',
            'last_name': 'Student',
            'full_name': 'Test Student',
            'admission_number': 'TEST0001',
            'date_of_birth': '2010-01-01',
            'gender': 'Male',
            'blood_group': 'O+',
            'status': 'ACTIVE',
        },
        'enrolment': {
            'class_name': 'Grade 10',
            'section_name': 'A',
            'roll_number': '1',
            'academic_year': '2026-2027',
        },
        'school': {
            'name': 'Sample School',
            'address': '123 Academic Way',
            'contact_number': '1234567890',
            'email': 'school@example.com',
            'website': 'https://example.com',
        },
        'certificate': {
            'number': 'TC/2026-27/0001',
            'issue_date': '2026-11-23',
            'valid_until': '2027-02-21',
            'verification_code': 'VERIF12345',
            'verification_url': 'https://example.com/verify/VERIF12345',
            'qr_code_data_uri': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
        },
        'custom': {k: 'Sample Value' for k in template.certificate_type.requires_inputs or []},
    }
    render_html_template(html_content, dummy_context)

    latest = template.versions.order_by('-version_number').first()
    next_ver = (latest.version_number + 1) if latest else 1

    version = CertificateTemplateVersion.objects.create(
        template=template,
        version_number=next_ver,
        html_content=html_content,
        created_by=user,
        note=note or f"Version {next_ver}"
    )

    log_activity(
        actor=user,
        action=ActionChoices.UPDATE if next_ver > 1 else ActionChoices.CREATE,
        module=ModuleChoices.CERTIFICATES,
        description=f"Created template version {next_ver} for '{template.name}' ({template.certificate_type.code}).",
        entity_type="CertificateTemplateVersion",
        entity_id=str(version.id)
    )
    return version


def issue_certificate(
    *,
    student: Student,
    certificate_type: CertificateType,
    custom_inputs: dict,
    issuer_user,
    template_version: CertificateTemplateVersion | None = None,
    academic_year: AcademicYear | None = None,
    reissue_of: Certificate | None = None,
    request_origin: CertificateRequest | None = None,
    site_url: str = ""
) -> Certificate:
    """
    Core atomic service to issue an official certificate.
    Enforces lifetime uniqueness, required inputs, atomic numbering, side effects, and audit logging.
    """
    if not certificate_type.is_active:
        raise ValidationError(f"Certificate type '{certificate_type.code}' is currently inactive.")

    # Validate required custom input fields
    for req_key in certificate_type.requires_inputs or []:
        val = custom_inputs.get(req_key)
        if val is None or str(val).strip() == "":
            raise ValidationError(f"Field '{req_key}' is required for {certificate_type.display_name}.")

    # Validate lifetime uniqueness
    if certificate_type.max_per_student_lifetime:
        existing = Certificate.objects.filter(
            student=student,
            certificate_type=certificate_type,
            status=Certificate.StatusChoices.ISSUED
        ).first()
        if existing:
            raise ValidationError(
                f"Student '{student.first_name} {student.last_name}' already holds an active {certificate_type.display_name} "
                f"({existing.number}). Multiple active certificates of this type are prohibited."
            )

    # Validate reissue rules
    if reissue_of:
        if not certificate_type.allow_reissue_after_expiry:
            raise ValidationError(f"Re-issuance is not allowed for {certificate_type.display_name}.")
        if not reissue_of.is_expired:
            raise ValidationError("A certificate can only be re-issued after its validity has expired.")
        if Certificate.objects.filter(reissue_of=reissue_of, status=Certificate.StatusChoices.ISSUED).exists():
            raise ValidationError("This certificate has already been re-issued.")

    # Resolve active template version
    if not template_version:
        active_template = certificate_type.templates.filter(is_active=True).first()
        if not active_template:
            raise ValidationError(f"No active template configured for certificate type '{certificate_type.code}'.")
        template_version = active_template.latest_version
        if not template_version:
            raise ValidationError(f"Template '{active_template.name}' has no template versions.")

    # Resolve Academic Year (latest enrolment or active academic year)
    latest_enrolment = student.enrolments.select_related('academic_class', 'section', 'academic_year').order_by('-academic_year__start_date', '-created_at').first()
    if not academic_year:
        if latest_enrolment and latest_enrolment.academic_year:
            academic_year = latest_enrolment.academic_year
        else:
            academic_year = AcademicYear.objects.filter(is_active=True).first() or AcademicYear.objects.order_by('-start_date').first()

    if not academic_year:
        raise ValidationError("No academic year could be resolved for certificate sequence allocation.")

    # Resolve validity
    valid_until = None
    if certificate_type.validity_days:
        valid_until = timezone.now().date() + timedelta(days=certificate_type.validity_days)

    with transaction.atomic():
        # Allocate atomic sequential number
        cert_number, seq_val = allocate_certificate_number(certificate_type, academic_year)
        verif_code = generate_verification_code()

        frontend_base = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
        base_verify_url = site_url.rstrip('/') if site_url else frontend_base
        full_verif_url = f"{base_verify_url}/verify/{verif_code}"

        context = build_template_context(
            student=student,
            enrolment=latest_enrolment,
            cert_type=certificate_type,
            certificate_number=cert_number,
            verification_code=verif_code,
            verification_url=full_verif_url,
            issue_date=timezone.now().date(),
            valid_until=valid_until,
            custom_inputs=custom_inputs
        )

        rendered_html = render_html_template(template_version.html_content, context)

        # Frozen snapshots
        student_snapshot = context['student']
        enrolment_snapshot = context['enrolment']
        custom_snapshot = custom_inputs

        certificate = Certificate.objects.create(
            student=student,
            certificate_type=certificate_type,
            template_version=template_version,
            academic_year=academic_year,
            number=cert_number,
            sequence_value=seq_val,
            status=Certificate.StatusChoices.ISSUED,
            verification_code=verif_code,
            rendered_html=rendered_html,
            student_snapshot=student_snapshot,
            enrolment_snapshot=enrolment_snapshot,
            custom_snapshot=custom_snapshot,
            valid_until=valid_until,
            issued_by=issuer_user,
            reissue_of=reissue_of
        )

        # Apply status side-effect if configured (e.g. TC flips Student.status = LEFT)
        if certificate_type.status_side_effect == CertificateType.SideEffectChoices.STUDENT_LEFT:
            student.status = Student.StatusChoices.LEFT
            student.save(update_fields=['status'])

            log_activity(
                actor=issuer_user,
                action=ActionChoices.STATUS_CHANGE,
                module=ModuleChoices.STUDENTS,
                description=f"Student '{student.first_name} {student.last_name}' status set to 'LEFT' due to issuance of {certificate_type.display_name} ({certificate.number}).",
                entity_type="Student",
                entity_id=str(student.id)
            )

        # Log certificate issue event
        log_activity(
            actor=issuer_user,
            action=ActionChoices.CREATE,
            module=ModuleChoices.CERTIFICATES,
            description=f"Issued {certificate_type.display_name} '{certificate.number}' to student '{student.first_name} {student.last_name}'.",
            entity_type="Certificate",
            entity_id=str(certificate.id)
        )

        if request_origin:
            request_origin.status = CertificateRequest.StatusChoices.APPROVED
            request_origin.reviewed_by = issuer_user
            request_origin.reviewed_at = timezone.now()
            request_origin.issued_certificate = certificate
            request_origin.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'issued_certificate', 'updated_at'])

        return certificate


def bulk_issue_certificates(
    *,
    student_ids: list[str],
    certificate_type: CertificateType,
    custom_inputs_by_student: dict | None,
    issuer_user,
    site_url: str = ""
) -> dict:
    """
    Bulk certificate issuance for eligible types.
    TC is strictly prohibited from bulk issue.
    """
    if not certificate_type.allow_bulk_issue:
        raise ValidationError(f"Bulk issuance is not permitted for certificate type '{certificate_type.code}'.")

    students = list(Student.objects.filter(id__in=student_ids).order_by('first_name', 'last_name'))
    results = []
    issued_count = 0
    failed_count = 0

    custom_inputs_by_student = custom_inputs_by_student or {}

    for stu in students:
        stu_inputs = custom_inputs_by_student.get(str(stu.id), {})
        try:
            cert = issue_certificate(
                student=stu,
                certificate_type=certificate_type,
                custom_inputs=stu_inputs,
                issuer_user=issuer_user,
                site_url=site_url
            )
            results.append({
                'student_id': str(stu.id),
                'student_name': f"{stu.first_name} {stu.last_name}".strip(),
                'status': 'SUCCESS',
                'certificate_id': str(cert.id),
                'certificate_number': cert.number,
            })
            issued_count += 1
        except Exception as e:
            results.append({
                'student_id': str(stu.id),
                'student_name': f"{stu.first_name} {stu.last_name}".strip(),
                'status': 'FAILED',
                'error': str(e),
            })
            failed_count += 1

    log_activity(
        actor=issuer_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.CERTIFICATES,
        description=f"Bulk issued {issued_count} {certificate_type.display_name}(s) ({failed_count} failed).",
        entity_type="CertificateType",
        entity_id=str(certificate_type.id)
    )

    return {
        'total': len(students),
        'issued_count': issued_count,
        'failed_count': failed_count,
        'results': results,
    }


def cancel_certificate(certificate: Certificate, reason: str, user) -> Certificate:
    """Cancel an issued certificate with mandatory rationale."""
    if certificate.status != Certificate.StatusChoices.ISSUED:
        raise ValidationError("Only active, issued certificates may be cancelled.")

    if not reason or not reason.strip():
        raise ValidationError("A cancellation reason is required.")

    certificate.status = Certificate.StatusChoices.CANCELLED
    certificate.cancelled_reason = reason.strip()
    certificate.cancelled_by = user
    certificate.cancelled_at = timezone.now()
    certificate.save(update_fields=['status', 'cancelled_reason', 'cancelled_by', 'cancelled_at', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.CANCEL,
        module=ModuleChoices.CERTIFICATES,
        description=f"Cancelled {certificate.certificate_type.display_name} '{certificate.number}'. Reason: {reason.strip()}",
        entity_type="Certificate",
        entity_id=str(certificate.id)
    )
    return certificate


def reissue_certificate(old_certificate: Certificate, custom_inputs: dict, user, site_url: str = "") -> Certificate:
    """Reissue an expired certificate with a new sequential number and reissue_of pointer."""
    new_cert = issue_certificate(
        student=old_certificate.student,
        certificate_type=old_certificate.certificate_type,
        custom_inputs=custom_inputs,
        issuer_user=user,
        reissue_of=old_certificate,
        site_url=site_url
    )
    return new_cert


def submit_certificate_request(
    *,
    student: Student,
    certificate_type: CertificateType,
    requested_by_user,
    requested_by_role: str,
    input_values: dict
) -> CertificateRequest:
    """Self-service portal request submission with active status check and duplicate guard."""
    if student.status != Student.StatusChoices.ACTIVE:
        raise ValidationError(f"Requests may only be submitted for Active students. Student is '{student.status}'.")

    if not certificate_type.is_active:
        raise ValidationError(f"Certificate type '{certificate_type.code}' is currently unavailable for requests.")

    # Guard against pending duplicates
    if CertificateRequest.objects.filter(
        student=student,
        certificate_type=certificate_type,
        status=CertificateRequest.StatusChoices.PENDING
    ).exists():
        raise ValidationError("A pending request for this certificate type is already undergoing review.")

    # Check lifetime constraint
    if certificate_type.max_per_student_lifetime:
        if Certificate.objects.filter(student=student, certificate_type=certificate_type, status=Certificate.StatusChoices.ISSUED).exists():
            raise ValidationError(f"An issued {certificate_type.display_name} already exists for this student.")

    req = CertificateRequest.objects.create(
        student=student,
        certificate_type=certificate_type,
        requested_by_user=requested_by_user,
        requested_by_role=requested_by_role,
        input_values=input_values or {},
        status=CertificateRequest.StatusChoices.PENDING
    )

    log_activity(
        actor=requested_by_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.CERTIFICATES,
        description=f"Submitted request for {certificate_type.display_name} for student '{student.first_name} {student.last_name}'.",
        entity_type="CertificateRequest",
        entity_id=str(req.id)
    )
    return req


def approve_certificate_request(request_instance: CertificateRequest, user, site_url: str = "") -> Certificate:
    """Approve a portal request and atomically issue the certificate."""
    if request_instance.status != CertificateRequest.StatusChoices.PENDING:
        raise ValidationError(f"Request is '{request_instance.status}' and cannot be approved.")

    cert = issue_certificate(
        student=request_instance.student,
        certificate_type=request_instance.certificate_type,
        custom_inputs=request_instance.input_values,
        issuer_user=user,
        request_origin=request_instance,
        site_url=site_url
    )
    return cert


def reject_certificate_request(request_instance: CertificateRequest, reason: str, user) -> CertificateRequest:
    """Reject a portal request with mandatory explanation."""
    if request_instance.status != CertificateRequest.StatusChoices.PENDING:
        raise ValidationError(f"Request is '{request_instance.status}' and cannot be rejected.")

    if not reason or not reason.strip():
        raise ValidationError("A rejection reason is required.")

    request_instance.status = CertificateRequest.StatusChoices.REJECTED
    request_instance.rejection_reason = reason.strip()
    request_instance.reviewed_by = user
    request_instance.reviewed_at = timezone.now()
    request_instance.save(update_fields=['status', 'rejection_reason', 'reviewed_by', 'reviewed_at', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.REJECT,
        module=ModuleChoices.CERTIFICATES,
        description=f"Rejected request for {request_instance.certificate_type.display_name} for student '{request_instance.student.first_name}'. Reason: {reason.strip()}",
        entity_type="CertificateRequest",
        entity_id=str(request_instance.id)
    )
    return request_instance


def withdraw_certificate_request(request_instance: CertificateRequest, user) -> CertificateRequest:
    """Requester withdrawal of pending request."""
    if request_instance.status != CertificateRequest.StatusChoices.PENDING:
        raise ValidationError(f"Only pending requests can be withdrawn. Status is '{request_instance.status}'.")

    request_instance.status = CertificateRequest.StatusChoices.WITHDRAWN
    request_instance.save(update_fields=['status', 'updated_at'])

    log_activity(
        actor=user,
        action=ActionChoices.CANCEL,
        module=ModuleChoices.CERTIFICATES,
        description=f"Withdrew request for {request_instance.certificate_type.display_name}.",
        entity_type="CertificateRequest",
        entity_id=str(request_instance.id)
    )
    return request_instance


def generate_certificate_pdf_bytes(certificate: Certificate) -> bytes:
    """
    On-demand PDF compilation strictly from immutable rendered_html via xhtml2pdf.
    PDFs are never stored in database or on disk.
    """
    buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(
        src=certificate.rendered_html,
        dest=buffer,
        encoding='utf-8'
    )
    if pisa_status.err:
        raise ValidationError("An error occurred during PDF compilation.")
    return buffer.getvalue()
