from django.db import migrations


SEEDED_FEE_HEADS = [
    ('tuition', 'Tuition', 'Core academic tuition fees.'),
    ('admission', 'Admission', 'One-time admission and registration charges.'),
    ('transport', 'Transport', 'School bus and transportation charges.'),
    ('examination', 'Examination', 'Term and board examination fees.'),
    ('library', 'Library', 'Library membership and resource charges.'),
    ('lab', 'Lab', 'Science and computer laboratory charges.'),
    ('sports', 'Sports', 'Sports, athletics, and physical education charges.'),
    ('development', 'Development', 'Infrastructure and campus development charges.'),
    ('annual-charges', 'Annual Charges', 'Annual institutional and co-curricular charges.'),
    ('miscellaneous', 'Miscellaneous', 'Other miscellaneous fee charges.'),
]


def seed_fee_heads_and_group(apps, schema_editor):
    FeeHead = apps.get_model('fees', 'FeeHead')
    Group = apps.get_model('auth', 'Group')

    for code, name, desc in SEEDED_FEE_HEADS:
        FeeHead.objects.get_or_create(
            code=code,
            defaults={
                'name': name,
                'description': desc,
                'is_active': True,
                'is_system': True,
            },
        )

    Group.objects.get_or_create(name='Accountant')


def reverse_seed(apps, schema_editor):
    FeeHead = apps.get_model('fees', 'FeeHead')
    FeeHead.objects.filter(code__in=[c for c, _, _ in SEEDED_FEE_HEADS], is_system=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('fees', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(seed_fee_heads_and_group, reverse_seed),
    ]
