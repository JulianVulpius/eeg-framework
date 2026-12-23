from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("eeg_api", "0006_workflow"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="documentconfirmation",
            name="unique_document_confirmation",
        ),
        migrations.RemoveConstraint(
            model_name="recording",
            name="unique_recording_per_slot",
        ),
        migrations.AddField(
            model_name="documentconfirmation",
            name="repeat",
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text="0 for the first time the component appears in the appointment, 1 for the second ...",
            ),
        ),
        migrations.AddField(
            model_name="metadatagroupdefinition",
            name="condition",
            field=models.JSONField(
                blank=True,
                help_text="Asked only if an earlier question of the form has this answer; empty: always asked.",
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="metadatagroupinstance",
            name="repeat",
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text="0 for the first time the component appears in the appointment, 1 for the second ...",
            ),
        ),
        migrations.AddField(
            model_name="presentationrun",
            name="component_id",
            field=models.PositiveIntegerField(
                blank=True,
                help_text="Component id in the session snapshot; empty: started without a plan.",
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="presentationrun",
            name="repeat",
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text="0 for the first time the component appears in the appointment, 1 for the second ...",
            ),
        ),
        migrations.AddField(
            model_name="recording",
            name="repeat",
            field=models.PositiveSmallIntegerField(
                default=0,
                help_text="0 for the first time the component appears in the appointment, 1 for the second ...",
            ),
        ),
        migrations.AlterField(
            model_name="metadatadefinition",
            name="name",
            field=models.CharField(max_length=500),
        ),
        migrations.AddConstraint(
            model_name="documentconfirmation",
            constraint=models.UniqueConstraint(
                fields=("session", "component_id", "repeat"),
                name="unique_document_confirmation",
            ),
        ),
        migrations.AddConstraint(
            model_name="recording",
            constraint=models.UniqueConstraint(
                condition=models.Q(("component__isnull", False)),
                fields=("session", "component", "repeat"),
                name="unique_recording_per_slot",
            ),
        ),
    ]
