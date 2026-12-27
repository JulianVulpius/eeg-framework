from django.db import migrations, models
from django.db.models import Count

PLACE = ('content_type', 'object_id', 'component', 'repeat', 'group')


def merge_double_answers(apps, schema_editor):
    Form = apps.get_model('eeg_api', 'MetaDataGroupInstance')
    placed = Form.objects.exclude(component=None).order_by()
    placed.filter(creation_source='MANUAL').update(creation_source='COMPONENT')
    for doubled in list(placed.values(*PLACE).annotate(amount=Count('id')).filter(amount__gt=1).values(*PLACE)):
        kept, *others = placed.filter(**doubled).order_by('id')
        for other in others:
            _take_over(apps.get_model('eeg_api', 'MetaDataValue').objects, kept, other)
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


def _take_over(values, kept, other):
    known = dict(values.filter(instance=kept).values_list('definition_id', 'value'))
    for answer in values.filter(instance=other):
        if answer.definition_id not in known:
            values.filter(pk=answer.pk).update(instance=kept)
        elif known[answer.definition_id] == answer.value:
            values.filter(pk=answer.pk).delete()
    if values.filter(instance=other).exists():
        other.component, other.creation_source = None, 'MANUAL'
        other.save(update_fields=['component', 'creation_source'])
    else:
        other.delete()


class Migration(migrations.Migration):

    dependencies = [('eeg_api', '0009_kept_component_numbers')]

    operations = [
        migrations.RunPython(merge_double_answers, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='metadatagroupinstance',
            constraint=models.UniqueConstraint(
                condition=models.Q(('component__isnull', False)),
                fields=('content_type', 'object_id', 'component', 'repeat', 'group'),
                name='unique_answers_per_place',
            ),
        ),
    ]
