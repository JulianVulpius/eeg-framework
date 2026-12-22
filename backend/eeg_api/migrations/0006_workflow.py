from django.db import migrations, models

PRESENTATION = ('PRESENTATION', 'Presentation',
                'Shows a playlist with its markers: the team opens the presentation from the session; playlist and marker group are preset.')


def add_presentation(apps, schema_editor):
    identifier, name, description = PRESENTATION
    apps.get_model('eeg_api', 'ComponentType').objects.get_or_create(
        identifier=identifier, defaults={'name': name, 'description': description})


def remove_presentation(apps, schema_editor):
    Component = apps.get_model('eeg_api', 'Component')
    if not Component.objects.filter(component_type__identifier=PRESENTATION[0]).exists():
        apps.get_model('eeg_api', 'ComponentType').objects.filter(identifier=PRESENTATION[0]).delete()


def clear_template_names(apps, schema_editor):
    Definition = apps.get_model('eeg_api', 'MetaDataDefinition')
    Group = apps.get_model('eeg_api', 'MetaDataGroup')
    for start in ('Vorlage – ', 'Template – '):
        for definition in Definition.objects.filter(description__startswith=start):
            if Group.objects.filter(name=definition.description).exists():
                Definition.objects.filter(pk=definition.pk).update(description='')


class Migration(migrations.Migration):

    dependencies = [
        ("eeg_api", "0005_recording_addons"),
    ]

    operations = [
        migrations.AddField(
            model_name="session",
            name="finished_at",
            field=models.DateTimeField(
                blank=True,
                help_text="When somebody reached the end of the session and finished it.",
                null=True,
            ),
        ),
        migrations.RunPython(add_presentation, remove_presentation),
        migrations.RunPython(clear_template_names, migrations.RunPython.noop),
    ]
