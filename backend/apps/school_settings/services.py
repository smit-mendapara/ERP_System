from django.db import transaction
from .models import (
    SchoolProfile,
    WorkingDay,
    AdmissionNumberConfig,
    RollNumberConfig,
    EmployeeIDConfig,
    CertificateTemplate
)
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes


def get_or_create_school_profile():
    """Ensure at least a baseline profile exists, returning the singleton instance."""
    profile = SchoolProfile.objects.first()
    if not profile:
        profile = SchoolProfile.objects.create(
            name="My School",
            address="123 Campus Way",
            contact_number="+1 555-0199",
            email="admin@school.edu"
        )
    return profile


@transaction.atomic
def update_school_profile(data, files=None):
    """Update the single school profile."""
    profile = get_or_create_school_profile()
    for field in ['name', 'address', 'contact_number', 'email', 'website', 'description']:
        if field in data:
            setattr(profile, field, data[field])

    if files and 'logo' in files:
        profile.logo = files['logo']

    profile.full_clean()
    profile.save()

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        entity_type='SchoolProfile',
        entity_id=str(profile.id),
        entity_display=profile.name,
        description=f"Updated school profile '{profile.name}'."
    )

    return profile


@transaction.atomic
def ensure_working_days_initialized():
    """Ensure all 7 days of the week exist in the database."""
    existing_days = set(WorkingDay.objects.values_list('day', flat=True))
    to_create = []
    for day_num, _ in WorkingDay.DAYS_OF_WEEK:
        if day_num not in existing_days:
            # Default Monday-Friday to True, Saturday/Sunday to False
            is_working = day_num < 5
            to_create.append(WorkingDay(day=day_num, is_working_day=is_working))
    if to_create:
        WorkingDay.objects.bulk_create(to_create)


@transaction.atomic
def bulk_update_working_days(days_config):
    """
    Update working days status.
    days_config is a list of dicts: [{'day': 0, 'is_working_day': True}, ...]
    """
    ensure_working_days_initialized()
    updated_records = []
    for item in days_config:
        day_num = item.get('day')
        is_working = item.get('is_working_day', True)
        working_day = WorkingDay.objects.filter(day=day_num).first()
        if working_day:
            working_day.is_working_day = is_working
            working_day.save(update_fields=['is_working_day', 'updated_at'])
            updated_records.append(working_day)

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        entity_type='WorkingDay',
        entity_display="Working Days Settings",
        description=f"Updated working days configuration ({len(updated_records)} day(s) updated).",
        metadata={'days_configured': [item.get('day') for item in days_config]}
    )

    return WorkingDay.objects.all().order_by('day')


def get_or_create_admission_config():
    """Retrieve or initialize the singleton admission number configuration."""
    config = AdmissionNumberConfig.objects.first()
    if not config:
        config = AdmissionNumberConfig.objects.create(
            prefix="STU",
            sequence_length=4
        )
    return config


@transaction.atomic
def update_admission_config(*, prefix, sequence_length):
    """Update singleton admission number configuration."""
    config = get_or_create_admission_config()
    old_prefix = config.prefix
    old_seq = config.sequence_length

    config.prefix = prefix
    config.sequence_length = sequence_length
    config.full_clean()
    config.save()

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        entity_type='AdmissionNumberConfig',
        entity_id=str(config.id),
        entity_display=f"Prefix: {prefix}",
        description=f"Updated admission number configuration: prefix='{prefix}', sequence_length={sequence_length}.",
        changes={
            'prefix': {'old': old_prefix, 'new': prefix},
            'sequence_length': {'old': old_seq, 'new': sequence_length}
        }
    )

    return config


def get_or_create_roll_number_config():
    """Retrieve or initialize the singleton roll number configuration."""
    config = RollNumberConfig.objects.first()
    if not config:
        config = RollNumberConfig.objects.create(
            sort_by=RollNumberConfig.SortByChoices.FIRST_NAME
        )
    return config


@transaction.atomic
def update_roll_number_config(*, sort_by):
    """Update singleton roll number configuration."""
    config = get_or_create_roll_number_config()
    old_sort = config.sort_by

    config.sort_by = sort_by
    config.full_clean()
    config.save()

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        entity_type='RollNumberConfig',
        entity_id=str(config.id),
        entity_display=f"Sort By: {sort_by}",
        description=f"Updated roll number sorting policy to {sort_by}.",
        changes={'sort_by': {'old': old_sort, 'new': sort_by}}
    )

    return config


def get_or_create_employee_id_config():
    """Retrieve or initialize the singleton employee ID configuration."""
    config = EmployeeIDConfig.objects.first()
    if not config:
        config = EmployeeIDConfig.objects.create(
            prefix="EMP",
            sequence_length=4
        )
    return config


@transaction.atomic
def update_employee_id_config(*, prefix, sequence_length):
    """Update singleton employee ID configuration."""
    config = get_or_create_employee_id_config()
    old_prefix = config.prefix
    old_seq = config.sequence_length

    config.prefix = prefix
    config.sequence_length = sequence_length
    config.full_clean()
    config.save()

    log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        entity_type='EmployeeIDConfig',
        entity_id=str(config.id),
        entity_display=f"Prefix: {prefix}",
        description=f"Updated employee ID configuration: prefix='{prefix}', sequence_length={sequence_length}.",
        changes={
            'prefix': {'old': old_prefix, 'new': prefix},
            'sequence_length': {'old': old_seq, 'new': sequence_length}
        }
    )

    return config


def ensure_default_certificate_templates():
    """Ensure baseline active certificate templates exist for all supported types."""
    defaults = [
        {
            'certificate_type': CertificateTemplate.CertificateTypeChoices.TRANSFER_CERTIFICATE,
            'title': 'Standard School Transfer Certificate',
            'version': 1,
            'heading': 'TRANSFER CERTIFICATE',
            'subheading': 'Issued by the Board of Management',
            'body_content': (
                "This is to certify that {{ student_name }}, son/daughter of institutional records, "
                "bearing Admission Number {{ admission_number }}, was a student of {{ school_name }} "
                "enrolled in Class {{ class_name }} (Section {{ section_name }}), Roll No. {{ roll_number }}, "
                "for the academic session {{ academic_year }}.\n\n"
                "According to our official admission register, the student's date of birth is {{ date_of_birth }}.\n\n"
                "The student has cleared all institutional dues: {{ dues_cleared }}.\n"
                "Date of leaving the school: {{ date_of_leaving }}.\n"
                "Reason for leaving: {{ reason_for_leaving }}.\n"
                "General conduct and behavior during the tenure: {{ conduct_remarks }}."
            ),
            'footer_content': "Verified with official school archives. No alteration or erasure is permitted.",
            'signature_title': "Principal / Headmaster",
            'include_school_logo': True,
            'is_active': True
        },
        {
            'certificate_type': CertificateTemplate.CertificateTypeChoices.BONAFIDE_CERTIFICATE,
            'title': 'Standard Bonafide Student Certificate',
            'version': 1,
            'heading': 'BONAFIDE CERTIFICATE',
            'subheading': 'To Whomsoever It May Concern',
            'body_content': (
                "This is to certify that {{ student_name }}, bearing Admission Number {{ admission_number }}, "
                "is a bonafide student of {{ school_name }}, actively enrolled in Class {{ class_name }}, "
                "Section {{ section_name }}, Roll No. {{ roll_number }}, during the academic year {{ academic_year }}.\n\n"
                "As per school records, the student's registered date of birth is {{ date_of_birth }}.\n\n"
                "This certificate is issued upon formal request for administrative or academic purposes."
            ),
            'footer_content': "Issued without prejudice on {{ issue_date }}.",
            'signature_title': "Principal / Head of Institution",
            'include_school_logo': True,
            'is_active': True
        },
        {
            'certificate_type': CertificateTemplate.CertificateTypeChoices.CONDUCT_CERTIFICATE,
            'title': 'Student Character & Conduct Certificate',
            'version': 1,
            'heading': 'CHARACTER & CONDUCT CERTIFICATE',
            'subheading': 'Institutional Assessment',
            'body_content': (
                "This is to certify that {{ student_name }}, bearing Admission Number {{ admission_number }}, "
                "has been a student of {{ school_name }} in Class {{ class_name }} (Section {{ section_name }}) "
                "for the academic session {{ academic_year }}.\n\n"
                "During their academic stay at this institution, their character, conduct, and participation "
                "in curricular and co-curricular pursuits have been observed to be: {{ conduct_remarks }}."
            ),
            'footer_content': "We wish them continued success in all future educational endeavors.",
            'signature_title': "Principal",
            'include_school_logo': True,
            'is_active': True
        }
    ]

    for item in defaults:
        if not CertificateTemplate.objects.filter(certificate_type=item['certificate_type']).exists():
            CertificateTemplate.objects.create(**item)


@transaction.atomic
def create_certificate_template(**kwargs):
    """Create a new certificate template version and activate it if requested."""
    cert_type = kwargs['certificate_type']
    # Calculate next version
    latest = CertificateTemplate.objects.filter(certificate_type=cert_type).order_by('-version').first()
    next_version = (latest.version + 1) if latest else 1

    kwargs['version'] = next_version
    template = CertificateTemplate(**kwargs)
    template.full_clean()
    template.save()

    log_activity(
        action=ActionChoices.CREATE,
        module=ModuleChoices.SETTINGS,
        entity_type='CertificateTemplate',
        entity_id=str(template.id),
        entity_display=f"{template.title} v{template.version}",
        description=f"Created certificate template '{template.title}' v{template.version} ({cert_type})."
    )

    return template


@transaction.atomic
def update_certificate_template(template_id, **kwargs):
    """
    Update an existing template or create a new version if desired.
    Here we update the template in-place preserving its version,
    ensuring active uniqueness.
    """
    template = CertificateTemplate.objects.select_for_update().get(id=template_id)
    fields_to_track = [
        'title', 'heading', 'subheading', 'body_content',
        'footer_content', 'signature_title', 'include_school_logo', 'is_active'
    ]
    old_state = {f: getattr(template, f) for f in fields_to_track}

    for field in fields_to_track:
        if field in kwargs:
            setattr(template, field, kwargs[field])

    template.full_clean()
    template.save()

    changes = compute_field_changes(old_state, template, fields_to_track)
    if changes:
        log_activity(
            action=ActionChoices.UPDATE,
            module=ModuleChoices.SETTINGS,
            entity_type='CertificateTemplate',
            entity_id=str(template.id),
            entity_display=f"{template.title} v{template.version}",
            description=f"Updated certificate template '{template.title}' v{template.version}.",
            changes=changes
        )

    return template


@transaction.atomic
def activate_certificate_template(template_id):
    """Atomically activate a certificate template, deactivating others of same type."""
    template = CertificateTemplate.objects.select_for_update().get(id=template_id)
    CertificateTemplate.objects.filter(
        certificate_type=template.certificate_type,
        is_active=True
    ).exclude(pk=template.pk).update(is_active=False)
    template.is_active = True
    template.save(update_fields=['is_active', 'updated_at'])

    log_activity(
        action=ActionChoices.ACTIVATE,
        module=ModuleChoices.SETTINGS,
        entity_type='CertificateTemplate',
        entity_id=str(template.id),
        entity_display=f"{template.title} v{template.version}",
        description=f"Activated certificate template '{template.title}' v{template.version}."
    )

    return template


