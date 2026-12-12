from django.db import migrations


def create_clearance_offices(apps, schema_editor):

    ClearanceOffice = apps.get_model(
        'clearance',
        'ClearanceOffice'
    )

    offices = [
        {
            'office_name': 'Department / HOD',
            'office_description': 'Responsible for departmental clearance of graduating students.'
        },
        {
            'office_name': 'Dean of School',
            'office_description': 'Responsible for school-level clearance of graduating students.'
        },
        {
            'office_name': 'Dean of Students',
            'office_description': 'Responsible for student affairs clearance.'
        },
        {
            'office_name': 'Library',
            'office_description': 'Responsible for confirming library clearance.'
        },
        {
            'office_name': 'Finance',
            'office_description': 'Responsible for confirming financial clearance.'
        }
    ]

    for office in offices:
        ClearanceOffice.objects.get_or_create(
            office_name=office['office_name'],
            defaults={
                'office_description': office['office_description'],
                'is_active': True
            }
        )


class Migration(migrations.Migration):

    dependencies = [
        ('clearance', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_clearance_offices),
    ]



