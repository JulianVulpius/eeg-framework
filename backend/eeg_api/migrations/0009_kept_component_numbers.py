import django.db.models.deletion
from django.db import migrations, models


def forget_missing(apps, schema_editor):
    known = apps.get_model('eeg_api', 'Component').objects.values('pk')
    for name in ('MetaDataGroupInstance', 'Recording'):
        apps.get_model('eeg_api', name).objects.exclude(component_id=None).exclude(component_id__in=known).update(
            component_id=None)


def number(related_name):
    return models.ForeignKey(
        blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING,
        related_name=related_name, to='eeg_api.component')


class Migration(migrations.Migration):

    dependencies = [('eeg_api', '0008_one_media_block')]

    operations = [
        migrations.AlterField('metadatagroupinstance', 'component', number('metadata_instances')),
        migrations.AlterField('recording', 'component', number('recordings')),
        migrations.RunPython(migrations.RunPython.noop, forget_missing),
    ]
