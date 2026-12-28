import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('eeg_api', '0011_logout_on_close'),
    ]

    operations = [
        migrations.AddField(
            model_name='systemsettings',
            name='trash_retention_days',
            field=models.PositiveIntegerField(default=90),
        ),
        migrations.AddField(
            model_name='systemsettings',
            name='trash_counts_from',
            field=models.DateField(default=django.utils.timezone.localdate),
        ),
    ]
