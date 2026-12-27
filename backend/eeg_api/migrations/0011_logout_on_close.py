from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('eeg_api', '0010_answers_once_per_place'),
    ]

    operations = [
        migrations.AddField(
            model_name='systemsettings',
            name='logout_on_close',
            field=models.BooleanField(default=False),
        ),
    ]
