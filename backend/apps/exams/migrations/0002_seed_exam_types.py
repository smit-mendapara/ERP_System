from django.db import migrations


def seed_exam_types(apps, schema_editor):
    ExamType = apps.get_model('exams', 'ExamType')
    defaults = [
        {'code': 'unit-test', 'name': 'Unit Test', 'description': 'Periodic unit assessment', 'is_system': True, 'order': 1},
        {'code': 'half-yearly', 'name': 'Half-Yearly', 'description': 'Mid-session half-yearly examination', 'is_system': True, 'order': 2},
        {'code': 'annual', 'name': 'Annual', 'description': 'Final year-end annual examination', 'is_system': True, 'order': 3},
    ]
    for item in defaults:
        ExamType.objects.get_or_create(
            code=item['code'],
            defaults={
                'name': item['name'],
                'description': item['description'],
                'is_active': True,
                'is_system': item['is_system'],
                'order': item['order'],
            },
        )


def unseed_exam_types(apps, schema_editor):
    ExamType = apps.get_model('exams', 'ExamType')
    ExamType.objects.filter(code__in=['unit-test', 'half-yearly', 'annual'], is_system=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('exams', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_exam_types, reverse_code=unseed_exam_types),
    ]
