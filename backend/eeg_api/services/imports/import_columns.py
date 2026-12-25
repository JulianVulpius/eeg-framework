from __future__ import annotations

import json
import re
from collections import Counter
from types import SimpleNamespace

from eeg_api.models import EventGroupPageGroup
from eeg_api.permissions import can_in_scope, user_can
from eeg_api.query_params import parse_id
from eeg_api.services.exports.export_columns import BASE_COLUMNS
from eeg_api.services.forms.form_columns import OPTION_TYPES, named_columns
from eeg_api.services.imports import import_csv as ic
from eeg_api.services.sessions.snapshots import build_session_snapshot, form_labels

ERROR_COLUMNS = ('hinweis vom import', 'note from the import')
EXPORT_COLUMNS = {*BASE_COLUMNS, 'phase_order'}
FIELDS = {
    'subjects': ('subject', 'gender', 'birthday', 'firstname', 'lastname', 'study', 'group'),
    'answers': ('subject', 'session_id', 'page_group', 'group', 'study', 'start', 'notes'),
    'session-forms': ('subject', 'session_id', 'page_group', 'group', 'study'),
    'table-forms': (),
}
PERSONAL = ('birthday', 'firstname', 'lastname')
MAX_EXAMPLE = 60
_SUBJECT_WORDS = ('kennung', 'pseudonym', 'code', 'proband', 'versuchsperson', 'teilnehmer', 'participant', 'subject',
                  'identifier')


class Table:

    def __init__(self, raw, options):
        self.original, records, self.delimiter = ic.read_table(raw)
        self.records = dict(records)
        self.mapping = _mapping(options.get('columns'), self.original)
        names = {column: self.mapping.get(column, column) for column in self.original
                 if column and ic.plain(column) not in ERROR_COLUMNS}
        twice = [name for name, n in Counter(name for name in names.values() if name).items() if n > 1]
        if twice:
            raise ic.ImportFileError('column_twice', f"The column '{twice[0]}' appears twice.", column=twice[0])
        self.header = [name for name in names.values() if name]
        self.source = {name: column for column, name in names.items() if name}
        self.rows = [(line, {name: values.get(column, '') for name, column in self.source.items()}) for line, values in records]

    def example(self, column):
        return next((values[column][:MAX_EXAMPLE] for values in self.records.values() if values.get(column, '').strip()), '')


def _mapping(raw, header):
    if not raw:
        return {}
    try:
        given = json.loads(raw)
    except ValueError:
        given = None
    if not isinstance(given, dict):
        raise ic.ImportFileError('mapping_invalid', 'The assignment of the columns could not be read.')
    return {str(column): str(target or '').strip() for column, target in given.items() if column in header}


def _phases(event, options, user):
    if event is None:
        return []
    phases = EventGroupPageGroup.objects.filter(event_group__event=event).select_related(
        'event_group__event', 'page_group').order_by('event_group__name', 'order', 'id')
    chosen = parse_id(options.get('page_group')) if options.get('page_group') else None
    return [phase for phase in phases if (chosen is None or phase.page_group_id == chosen)
            and can_in_scope(user, 'sessions', 'edit', (event.pk, phase.event_group_id))]


def _question_targets(form, label, entries, prefix=''):
    targets = []
    for entry in entries:
        if entry.get('expected_data_type') in OPTION_TYPES:
            targets.append({'value': f"{prefix}{entry['name']}", 'label': entry['name'], 'form': label, 'whole': True})
        for name, definition_id, choice in named_columns([entry]):
            targets.append({'value': f'{prefix}{name}', 'label': name, 'form': label, 'whole': False})
    return targets


def answer_targets(event, options, user):
    found = {}
    for phase in _phases(event, options, user):
        snapshot = build_session_snapshot(SimpleNamespace(phase=phase, location_id=None, location=None))
        for label, _name, form in form_labels(snapshot).values():
            for target in _question_targets(form, label, form.get('definitions', []), f'{label} - '):
                found.setdefault(ic.plain(target['value']), target)
    return list(found.values())


def _fields(kind, user, key=''):
    if kind == 'table-forms':
        return ['id', key]
    personal = user_can(user, 'personal_data', 'edit')
    return [field for field in FIELDS[kind] if personal or field not in PERSONAL]


def _suggestion(column, targets, taken, kind):
    name = ic.plain(column)
    wording = [target['value'] for target in targets if ic.plain(target['label']) == name]
    if len(wording) == 1 and wording[0] not in taken:
        return wording[0]
    if kind != 'table-forms' and not {'subject', 'session_id'} & taken and any(word in name for word in _SUBJECT_WORDS):
        return 'subject'
    return ''


def describe(kind, user, table, options, event=None, entries=None, form='', key='', unused=None):
    found = ic.find_columns(table.header)
    targets = answer_targets(event, options, user) if kind == 'answers' else _question_targets(form, form, entries or [])
    if unused is None:
        unused = _unused_columns(table, targets, {*found.values(), 'id', key})
    asks_for_phase = kind in ('answers', 'session-forms') and event is not None and not {'session_id', 'page_group'} & set(found)
    if kind == 'table-forms':
        missing = not {'id', key, 'name'} & {str(name).casefold() for name in table.header}
    else:
        missing = not {'session_id', 'subject'} & set(found)
    return {'columns': _columns_to_assign(kind, table, targets, found, unused), 'fields': _fields(kind, user, key),
            'questions': targets, 'phases': _phase_choices(event, user) if asks_for_phase else [],
            'study_needed': kind == 'answers' and event is None, 'missing': missing}


def _unused_columns(table, targets, known):
    questions = {ic.plain(target['value']) for target in targets}
    return [name for name in table.header
            if name not in known and name not in EXPORT_COLUMNS and ic.plain(name) not in questions]


def _columns_to_assign(kind, table, targets, found, unused):
    unknown = {table.source[name] for name in unused if name in table.source and name not in EXPORT_COLUMNS}
    taken = {*found, *(name for name in table.header if name not in unused)}
    columns = []
    for name in table.original:
        chosen = name in table.mapping
        if not name or not (chosen or name in unknown):
            continue
        suggestion = '' if chosen else _suggestion(name, targets, taken, kind)
        if suggestion:
            taken.add(suggestion)
        columns.append({'name': name, 'example': table.example(name), 'target': table.mapping.get(name, '') or suggestion,
                        'chosen': chosen, 'suggested': bool(suggestion)})
    return columns


def _phase_choices(event, user):
    names = {phase.page_group_id: phase.page_group.name for phase in _phases(event, {}, user)}
    return [{'id': pk, 'name': name} for pk, name in names.items()]


_SPLIT = re.compile(r'\s*[,;|>\n]\s*')


def options_in(text, choices):
    left = {ic.plain(choice): choice for choice in choices}
    rest, picked = str(text or '').strip(), []
    longest = sorted(choices, key=len, reverse=True)
    while rest:
        for choice in longest:
            if rest[:len(choice)].casefold() == choice.casefold():
                after = rest[len(choice):]
                match = _SPLIT.match(after)
                if not after.strip() or match:
                    picked.append(choice)
                    rest = after[match.end():].strip() if match else ''
                    break
        else:
            return None
    return picked if picked and len(set(picked)) == len(picked) and left else None


def friendly(entry, raw):
    text = str(raw or '').strip()
    kind = entry.get('expected_data_type')
    choices = [str(choice) for choice in entry.get('choices') or []]
    if not text:
        return raw
    if kind == 'BOOLEAN':
        word = text.casefold()
        if word in ic.TICKED:
            return 'true'
        return 'false' if word in ic.NOT_TICKED else raw
    if kind == 'CHOICE' and text not in choices:
        same = [choice for choice in choices if ic.plain(choice) == ic.plain(text)]
        return same[0] if len(same) == 1 else raw
    if kind in OPTION_TYPES and not text.startswith('['):
        picked = options_in(text, choices)
        if picked is not None:
            return json.dumps(picked, ensure_ascii=False)
    return raw
