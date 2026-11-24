from django.db import migrations
from certificates.default_templates import SEEDED_TYPES


def seed_certificate_types_and_templates(apps, schema_editor):
    CertificateType = apps.get_model('certificates', 'CertificateType')
    CertificateTemplate = apps.get_model('certificates', 'CertificateTemplate')
    CertificateTemplateVersion = apps.get_model('certificates', 'CertificateTemplateVersion')

    for item in SEEDED_TYPES:
        cert_type, _ = CertificateType.objects.get_or_create(
            code=item['code'],
            defaults={
                'display_name': item['display_name'],
                'validity_days': item['validity_days'],
                'max_per_student_lifetime': item['max_per_student_lifetime'],
                'allow_reissue_after_expiry': item['allow_reissue_after_expiry'],
                'allow_bulk_issue': item['allow_bulk_issue'],
                'status_side_effect': item['status_side_effect'],
                'requires_inputs': item['requires_inputs'],
                'sequence_prefix': item['sequence_prefix'],
                'sequence_padding': item['sequence_padding'],
                'is_active': True,
            }
        )

        template, tmpl_created = CertificateTemplate.objects.get_or_create(
            certificate_type=cert_type,
            name=item['template_name'],
            defaults={'is_active': True}
        )

        if tmpl_created or not CertificateTemplateVersion.objects.filter(template=template).exists():
            CertificateTemplateVersion.objects.create(
                template=template,
                version_number=1,
                html_content=item['html'],
                note="Initial default system template"
            )


def reverse_seed(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('certificates', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_certificate_types_and_templates, reverse_seed),
    ]
