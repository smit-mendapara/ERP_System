from .models import (
    SchoolProfile,
    WorkingDay,
    AdmissionNumberConfig,
    RollNumberConfig,
    EmployeeIDConfig,
    CertificateTemplate
)
from .services import (
    ensure_working_days_initialized,
    get_or_create_admission_config,
    get_or_create_roll_number_config,
    get_or_create_employee_id_config,
    ensure_default_certificate_templates
)


def get_school_profile():
    """Retrieve the single school profile."""
    return SchoolProfile.objects.first()


def list_working_days():
    """Retrieve all 7 working days, ensuring they are initialized."""
    ensure_working_days_initialized()
    return WorkingDay.objects.all().order_by('day')


def get_admission_config():
    """Retrieve the singleton admission number configuration."""
    return get_or_create_admission_config()


def get_roll_number_config():
    """Retrieve the singleton roll number configuration."""
    return get_or_create_roll_number_config()


def get_employee_id_config():
    """Retrieve the singleton employee ID configuration."""
    return get_or_create_employee_id_config()


def list_certificate_templates(*, certificate_type=None, is_active=None):
    """List certificate templates with optional filtering, ensuring default templates are seeded."""
    ensure_default_certificate_templates()
    qs = CertificateTemplate.objects.all()
    if certificate_type:
        qs = qs.filter(certificate_type=certificate_type)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs.order_by('certificate_type', '-version')


def get_active_certificate_template(certificate_type):
    """Retrieve the active template for a given certificate type."""
    ensure_default_certificate_templates()
    return CertificateTemplate.objects.filter(certificate_type=certificate_type, is_active=True).first()


def get_certificate_template_detail(template_id):
    """Retrieve template by primary key."""
    return CertificateTemplate.objects.get(id=template_id)


