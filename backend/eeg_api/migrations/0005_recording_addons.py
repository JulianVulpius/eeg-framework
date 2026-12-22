from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("eeg_api", "0004_enrolment"),
    ]

    operations = [
        migrations.AddField(
            model_name="analysisrecipe",
            name="pictures",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AlterField(
            model_name="analysisaddon",
            name="kind",
            field=models.CharField(
                choices=[
                    ("source", "source"),
                    ("step", "step"),
                    ("recording", "recording"),
                ],
                default="step",
                max_length=10,
            ),
        ),
    ]
