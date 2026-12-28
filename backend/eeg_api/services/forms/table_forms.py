from collections import defaultdict

from django.contrib.contenttypes.models import ContentType

from eeg_api.models import (
    EntityMetaDataRegistry, MetaDataGroup, MetaDataGroupDefinition, MetaDataGroupInstance, Session,
)
from eeg_api.models.metadata import MANUAL_METADATA_TABLES
from eeg_api.query_params import record_by_id
from eeg_api.services.exports.bids_writer import bids_label
from eeg_api.services.exports.csv_output import number
from eeg_api.services.exports.session_export import TYPED_IN_NUMBERS
from eeg_api.services.forms.form_columns import OPTION_TYPES, QuestionNames, as_entry, named_columns, option_values
from eeg_api.services.imports.import_result import ImportOptionError
from eeg_api.services.sessions.session_selection import visible_events, visible_people

MANUAL = MetaDataGroupInstance.CreationSource.MANUAL
NAME_FIELDS = {
    'location': 'name', 'event': 'name', 'playlist': 'name', 'stimulus': 'name', 'triggergroup': 'name',
    'manufacturer': 'name', 'frequencyband': 'name', 'eegchannel': 'name', 'subjectprofile': 'identifier',
}


def table_of(model_name):
    model_name = str(model_name or '').strip().lower()
    if model_name not in NAME_FIELDS or model_name not in MANUAL_METADATA_TABLES:
        raise ImportOptionError('table_unknown', 'Choose a table.')
    return ContentType.objects.get(app_label='eeg_api', model=model_name)


def table_rows(content_type):
    rows = content_type.model_class().objects.order_by(NAME_FIELDS[content_type.model], 'pk')
    visible = {'subjectprofile': visible_people, 'event': visible_events}.get(content_type.model, list)
    return list(visible(rows))


def session_form(group_id):
    group = _chosen_form(group_id)
    if not _is_allowed(group, ContentType.objects.get_for_model(Session)):
        raise ImportOptionError('form_not_allowed', 'This form is not allowed for sessions.')
    return group


def table_form(content_type, group_id):
    group = _chosen_form(group_id)
    if not _is_allowed(group, content_type):
        raise ImportOptionError('form_not_allowed_table',
                                'This form is not allowed for this table.', table=content_type.model)
    return group


def _chosen_form(group_id):
    group = record_by_id(MetaDataGroup, group_id)
    if group is None:
        raise ImportOptionError('form_missing', 'Choose a form.')
    return group


def _is_allowed(group, content_type):
    return bool(group.category_id) and EntityMetaDataRegistry.objects.filter(
        target_table=content_type, allowed_category_id=group.category_id, is_active=True).exists()


def questions_of(group):
    links = MetaDataGroupDefinition.objects.filter(group=group).select_related('definition').order_by('order')
    return [link.definition for link in links]


def entries_of(group):
    return [as_entry(definition) for definition in questions_of(group)]


def column_names(group):
    return [name for name, _definition_id, _option in named_columns(entries_of(group))]


def locked_forms(content_type, group, object_id):
    content_type.model_class().objects.select_for_update().filter(pk=object_id).first()
    return MetaDataGroupInstance.objects.filter(
        content_type=content_type, group=group, object_id=object_id, creation_source=MANUAL)


def latest_forms(content_type, group):
    instances = MetaDataGroupInstance.objects.filter(content_type=content_type, group=group, creation_source=MANUAL)
    return {instance.object_id: instance
            for instance in instances.prefetch_related('values').order_by('created_at', 'id')}


class _FormColumns:

    def __init__(self, groups):
        self.names = {}
        self.questions = defaultdict(QuestionNames)
        for group in groups:
            for name in column_names(group):
                self.add(group, name)
            for entry in entries_of(group):
                self.questions[group.pk].of(entry['id'], entry['name'])

    def add(self, group, name):
        return self.names.setdefault(f'{group.name} - {name}', len(self.names))

    def cells_of(self, value, group):
        definition = value.definition
        question = self.questions[group.pk].of(definition.pk, definition.name)
        if definition.expected_data_type in OPTION_TYPES:
            pairs = [(f'{question} [{choice}]', cell) for choice, cell in option_values(definition, value.value)]
        else:
            is_number = definition.expected_data_type in TYPED_IN_NUMBERS
            pairs = [(question, number(value.value) if is_number else value.value)]
        return {self.add(group, name): cell for name, cell in pairs}


def export_table_forms(model_name, group_id=None):
    content_type = table_of(model_name)
    group = None if group_id in (None, '') else table_form(content_type, group_id)
    instances = MetaDataGroupInstance.objects.filter(content_type=content_type, creation_source=MANUAL).select_related(
        'group').prefetch_related('values__definition').order_by('created_at', 'id')
    instances = list(instances if group is None else instances.filter(group=group))
    groups = [group] if group else sorted({instance.group for instance in instances}, key=lambda form: form.name.lower())
    columns = _FormColumns(groups)
    cells = defaultdict(dict)
    for instance in instances:
        for value in instance.values.all():
            cells[instance.object_id].update(columns.cells_of(value, instance.group))
    name_field = NAME_FIELDS[content_type.model]
    rows = [[obj.pk, getattr(obj, name_field), *(cells[obj.pk].get(position, '') for position in columns.names.values())]
            for obj in table_rows(content_type)]
    stem = bids_label(group.name, 'form') if group else content_type.model
    return f'forms_{content_type.model}_{stem}.csv', ['id', name_field, *columns.names], rows
