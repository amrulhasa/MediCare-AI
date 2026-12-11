
from django.db import migrations, models


def approve_existing_pharmacies(apps, schema_editor):
    Pharmacy = apps.get_model('pharmacy', 'Pharmacy')

    Pharmacy.objects.all().update(status='approved')


class Migration(migrations.Migration):

    dependencies = [
        ('pharmacy', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='pharmacy',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending Approval'),
                    ('approved', 'Approved'),
                    ('rejected', 'Rejected'),
                    ('suspended', 'Suspended'),
                ],
                default='pending',
                max_length=20,
            ),
        ),

        migrations.RunPython(
            approve_existing_pharmacies,
            migrations.RunPython.noop,
        ),
    ]
