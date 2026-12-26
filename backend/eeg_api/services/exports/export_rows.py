import os
from collections import defaultdict
from typing import NamedTuple

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from eeg_api.file_names import safe_name
from eeg_api.models import (
    DeviceInstance, DocumentConfirmation, MetaDataDefinition, MetaDataGroupInstance, MetaDataValue, Recording, Session,
)
from eeg_api.services.dates import age_on
from eeg_api.services.exports.export_codebook import RULES
from eeg_api.services.exports.export_columns import LONG_COLUMNS
from eeg_api.services.forms.answer_values import frozen_definition
from eeg_api.services.forms.form_columns import OPTION_TYPES, QuestionNames, as_entry, option_values
from eeg_api.services.participants.take_home_answers import answer_mark, home_answers
from eeg_api.services.sessions.session_service import device_label, ensure_snapshot
from eeg_api.services.sessions.snapshots import form_labels, place_key
from eeg_api.services.signals.xdf import summary_text

SESSIONS_PER_QUERY = 500
MINUTES = '%Y-%m-%d %H:%M'
LAST = 10_000


class ExportRows:

    def __init__(self, sessions, forms=()):
        self.sessions = sessions
        self.only_forms = set(forms)
        self.forms = {}
        self.wide, self.long, self.devices, self.files = [], [], [], []
        self.subject_of = {}
        self.questions = {}
        self.option_of = {}
        self.asked = defaultdict(set)
        self._answer_columns = {}
        current_names = dict(MetaDataDefinition.objects.values_list('id', 'name'))
        self._names = defaultdict(lambda: QuestionNames(current_names))
        loaded = _Loaded.of([session.id for session in sessions])
        for session in sessions:
            self._add_session(session, loaded)

    @property
    def answer_columns(self):
        return list(self._answer_columns)

    def _add_session(self, session, loaded):
        base = _base_cells(session)
        setups, recordings = loaded.setups[session.id], loaded.recordings[session.id]
        self.subject_of[session.id] = base['subject']
        self.wide.append({
            **base,
            'filled_at_home': _local_minutes((session.take_home or {}).get('answered_at')),
            'device_setups': len(setups),
            'recordings': len(recordings),
            'documents_confirmed': '; '.join(_confirmation(entry) for entry in loaded.confirmations[session.id]),
            **self._answers(session, loaded, base),
        })
        self.devices += [_device_row(base, setup) for setup in setups]
        self.files += [(_file_row(base, recording), recording) for recording in recordings]

    def _answers(self, session, loaded, base):
        labels, from_home = form_labels(ensure_snapshot(session)), home_answers(session)
        cells, used_labels = {}, set()
        for instance in loaded.instances[session.id]:
            label, component, form = labels.get((instance.component_id, instance.repeat), (instance.group.name, '', None))
            label = _unused(label, used_labels)
            self.forms.setdefault(instance.group_id, instance.group.name)
            if self.only_forms and instance.group_id not in self.only_forms:
                continue
            definitions = (form or {}).get('definitions', [])
            for definition in definitions:
                self._add_question(session, label, definition)
            for value in _in_order(_as_asked(loaded.answers[instance.id], definitions), definitions):
                question = (label, self._names[label].of(value.definition.id, value.definition.name))
                if question not in self.questions:
                    self._remember(question, _entry_of(value.definition))
                cells.update(self._answer_cells(session, question, value))
                self.long.append({
                    **{column: base[column] for column in LONG_COLUMNS if column in base},
                    'form': label, 'component': component, 'question': question[1],
                    'data_type': value.definition.expected_data_type, 'value': value.value,
                    'source': _source(instance, value, from_home),
                })
        return cells

    def _add_question(self, session, label, definition):
        question = (label, self._names[label].of(definition['id'], definition['name']))
        self._remember(question, definition)
        if definition.get('expected_data_type') in OPTION_TYPES:
            for choice in definition.get('choices') or []:
                self._option_column(session, question, str(choice))
        else:
            self._answer_column(session, question)

    def _answer_cells(self, session, question, value):
        if value.definition.expected_data_type not in OPTION_TYPES:
            return {self._answer_column(session, question): value.value}
        return {self._option_column(session, question, choice): cell
                for choice, cell in option_values(value.definition, value.value)}

    def _answer_column(self, session, key):
        self.asked[session.id].add(key)
        self._answer_columns.setdefault(key)
        return key

    def _option_column(self, session, question, choice):
        form, name = question
        key = (form, f'{name} [{choice}]')
        self.option_of[key] = (question, choice)
        return self._answer_column(session, key)

    def _remember(self, question, entry):
        known = self.questions.setdefault(question, {
            'data_type': entry.get('expected_data_type'), 'choices': entry.get('choices') or [], 'entries': []})
        rules = {rule: entry.get(rule) for rule in RULES}
        if rules not in known['entries']:
            known['entries'].append(rules)


class _Answer(NamedTuple):
    definition: MetaDataDefinition
    value: str


class _Loaded(NamedTuple):
    instances: dict
    answers: dict
    setups: dict
    recordings: dict
    confirmations: dict

    @classmethod
    def of(cls, ids):
        loaded = cls(*(defaultdict(list) for _name in cls._fields))
        session_type = ContentType.objects.get_for_model(Session)
        for start in range(0, len(ids), SESSIONS_PER_QUERY):
            chunk = ids[start:start + SESSIONS_PER_QUERY]
            for instance in (MetaDataGroupInstance.objects.filter(content_type=session_type, object_id__in=chunk)
                             .prefetch_related('group').order_by('created_at', 'id')):
                loaded.instances[instance.object_id].append(instance)
            answers = list(MetaDataValue.objects.filter(instance__content_type=session_type, instance__object_id__in=chunk)
                           .order_by('id').values_list('instance_id', 'definition_id', 'value'))
            definitions = MetaDataDefinition.objects.in_bulk()
            for instance_id, definition_id, value in answers:
                if definition_id in definitions:
                    loaded.answers[instance_id].append(_Answer(definitions[definition_id], value))
            for setup in (DeviceInstance.objects.filter(session_id__in=chunk)
                          .select_related('device_model', 'metadata_overwrite_instance')
                          .prefetch_related('metadata_overwrite_instance__values__definition').order_by('created_at', 'id')):
                loaded.setups[setup.session_id].append(setup)
            for recording in (Recording.objects.filter(session_id__in=chunk)
                              .select_related('category', 'device_instance__device_model').order_by('created_at', 'id')):
                loaded.recordings[recording.session_id].append(recording)
            for confirmation in DocumentConfirmation.objects.filter(session_id__in=chunk).order_by('confirmed_at', 'id'):
                loaded.confirmations[confirmation.session_id].append(confirmation)
        return loaded


def _base_cells(session):
    subject, start = session.subject, timezone.localtime(session.start_datetime)
    location = session.location if session.location_id else None
    snapshot = session.snapshot or {}
    former_location = snapshot.get('location') or {}
    return {
        'session_id': session.id,
        'study': session.event.name,
        'group': session.event_group.name,
        'phase_order': (snapshot.get('phase') or {}).get('order') or session.phase.order,
        'page_group': session.page_group.name,
        'subject': subject.identifier,
        'gender': subject.gender or '',
        'age_at_session': age_on(subject.birthday, start.date()) if subject.birthday else '',
        'start': start.strftime(MINUTES),
        'location': location.name if location else former_location.get('name', ''),
        'notes': session.notes,
    }


def _device_row(base, setup):
    channels = setup.final_channels or {}
    other = sorted(name for name, state in channels.items() if state != 'GOOD')
    settings = setup.metadata_overwrite_instance.values.all() if setup.metadata_overwrite_instance_id else []
    return {
        'session_id': base['session_id'], 'subject': base['subject'], 'device': device_label(setup),
        'set_up_at': timezone.localtime(setup.created_at).strftime(MINUTES) if setup.created_at else '',
        'expected_channels': len((setup.device_snapshot or {}).get('expected_channels') or []),
        'channels_good': len(channels) - len(other),
        'channels_not_good': len(other),
        'problem_channels': ', '.join(other),
        'settings': '; '.join(f'{value.definition.name}={value.value}' for value in settings),
    }


def _file_row(base, recording):
    name = os.path.basename(recording.file.name) if recording.file and recording.file.name else ''
    subject, phase = safe_name(base['subject'], 'subject'), safe_name(f"{base['phase_order']}_{base['page_group']}")
    slot = safe_name(recording.slot_label or recording.get_recording_type_display())
    return {
        'session_id': base['session_id'], 'subject': base['subject'], 'slot': recording.slot_label,
        'type': recording.recording_type, 'category': recording.category.name if recording.category_id else '',
        'device': device_label(recording.device_instance) if recording.device_instance_id else '',
        'file': name, 'path_in_zip': f'files/{subject}/{phase}/{slot}_{name}' if name else '',
        'description': recording.description or '', 'lsl_streams': summary_text(recording.metadata),
    }


def _confirmation(entry):
    return f'{entry.document_name or entry.component_name} ({timezone.localtime(entry.confirmed_at):{MINUTES}})'


def _local_minutes(value):
    parsed = parse_datetime(value) if isinstance(value, str) else None
    if parsed is None:
        return ''
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed)
    return timezone.localtime(parsed).strftime(MINUTES)


def _unused(label, used):
    unique, number = label, 2
    while unique in used:
        unique, number = f'{label} ({number})', number + 1
    used.add(unique)
    return unique


def _as_asked(answers, definitions):
    asked = {entry['id']: frozen_definition(entry) for entry in definitions if entry.get('expected_data_type')}
    return [answer._replace(definition=asked.get(answer.definition.id, answer.definition)) for answer in answers]


def _in_order(values, definitions):
    place = {definition['id']: index for index, definition in enumerate(definitions)}
    return sorted(values, key=lambda value: (place.get(value.definition.id, LAST), value.definition.name.lower()))


def _source(instance, value, from_home):
    place = (place_key(instance.component_id, instance.repeat), str(value.definition.id))
    if place in from_home and from_home[place] == answer_mark(value.value):
        return 'home'
    return 'manual' if instance.creation_source == MetaDataGroupInstance.CreationSource.MANUAL else 'runner'


def _entry_of(definition):
    return {**as_entry(definition), 'min_value': definition.min_value, 'max_value': definition.max_value,
            'scale_min_label': definition.scale_min_label, 'scale_max_label': definition.scale_max_label,
            'description': definition.description or ''}
