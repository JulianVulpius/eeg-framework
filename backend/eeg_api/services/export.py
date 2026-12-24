import json
import os
import re
import tempfile
import unicodedata
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.db.models import prefetch_related_objects
from django.utils import timezone, translation
from django.utils.dateparse import parse_datetime

from eeg_api.file_names import safe_name
from eeg_api.models import (BiosignalSample, MetaDataDefinition, MetaDataGroupInstance, Recording, Session,
                            TriggerEvent)
from eeg_api.query_params import parse_id
from eeg_api.services import export_codebook as codebook
from eeg_api.services.csv_output import csv_text, number
from eeg_api.services.form_columns import OPTION_TYPES, QuestionNames, as_entry
from eeg_api.services.xdf import summary_text as xdf_summary_text
from eeg_api.services.session_service import device_label, ensure_snapshot, session_statuses
from eeg_api.services.snapshots import place_key, snapshot_form_components
from eeg_api.services.take_home import answer_mark, home_answers
from eeg_api.services.utils import age_on
from eeg_api.services.xlsx_output import MAX_COLUMNS, MAX_ROWS, xlsx_file

TABLES = ('wide', 'subject', 'long')
FORMATS = (*TABLES, 'zip', 'bids')
ANALYSIS_DIR = Path(__file__).resolve().parent.parent / 'analysis'
ANALYSIS_FILES = ('xdf_analysis.py', 'README.txt')
README_DIR = Path(__file__).resolve().parent.parent / 'resources'
DELIMITERS = {'semicolon': ';', 'comma': ','}
FILE_TYPES = ('xlsx', *DELIMITERS)

BASE_COLUMNS = [
    'session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'gender', 'age_at_session',
    'start', 'location', 'notes', 'device_setups', 'recordings', 'documents_confirmed',
    'filled_at_home',
]
SUBJECT_COLUMNS = ['subject', 'study', 'group', 'gender', 'age_at_first_session', 'sessions']
NUMBER_TYPES = ('FLOAT', 'INTEGER')
MOMENTS = {'start', 'set_up_at', 'filled_at_home'}


def option_columns(definition, raw, name=None):
    name = name or definition.name
    try:
        selected = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except ValueError:
        selected = []
    if not isinstance(selected, list):
        selected = []
    if definition.expected_data_type == 'RANKING':
        return [(f"{name} [{choice}]", position) for position, choice in enumerate(selected, start=1)]
    if not selected:
        return []
    chosen = {str(item) for item in selected}
    options = [str(c) for c in (definition.choices or [])] + [str(s) for s in selected if str(s) not in (definition.choices or [])]
    return [(f"{name} [{choice}]", 1 if choice in chosen else 0) for choice in options]


LONG_COLUMNS = [
    'session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'start',
    'form', 'component', 'question', 'data_type', 'value', 'source',
]
DEVICE_COLUMNS = [
    'session_id', 'subject', 'device', 'set_up_at', 'expected_channels', 'channels_good',
    'channels_not_good', 'problem_channels', 'settings',
]
FILE_COLUMNS = ['session_id', 'subject', 'slot', 'type', 'category', 'device', 'file', 'path_in_zip', 'description',
                'lsl_streams']
BIOSIGNAL_COLUMNS = [
    'session_id', 'subject', 'stream_id', 'modality', 'unit', 'source', 'device',
    'timestamp', 'seconds_from_stream_start', 'value', 'device_timestamp',
]
MARKER_COLUMNS = [
    'session_id', 'subject', 'run_id', 'playlist', 'sequence', 'client_time', 'run_elapsed_s',
    'kind', 'trigger_value', 'message', 'status', 'lsl_time',
]


def _ids(value):
    result = []
    for part in str(value or '').split(','):
        number = parse_id(part)
        if number is not None:
            result.append(number)
    return result


def _parse_date(value):
    try:
        return date.fromisoformat(str(value)) if value else None
    except ValueError:
        return None


def _reader():
    from eeg_api.audit import get_current_user
    user = get_current_user()
    return user if user is not None and user.is_authenticated else None


def visible_rows(sessions):
    from eeg_api.permissions import visible_sessions
    from eeg_api.views.event import practice_filter
    user = _reader()
    if user is None:
        return sessions
    return practice_filter(visible_sessions(sessions, user), user, field='phase__event_group__event__is_practice',
                           owner='phase__event_group__event__created_by')


def visible_people(subjects):
    from eeg_api.permissions import visible_subjects
    user = _reader()
    return subjects if user is None else visible_subjects(subjects, user)


def filter_sessions(params):
    sessions = Session.objects.select_related(
        'subject', 'location', 'phase__event_group__event', 'phase__page_group'
    ).order_by('start_datetime', 'id')
    sessions = visible_rows(sessions)
    if not any(params.get(key) for key in ('event', 'group', 'page_group', 'subject', 'sessions')):
        sessions = sessions.filter(phase__event_group__event__is_practice=False)
    if params.get('sessions'):
        sessions = sessions.filter(pk__in=_ids(params['sessions']))

    if params.get('event'):
        sessions = sessions.filter(phase__event_group__event_id__in=_ids(params['event']))
    if params.get('group'):
        sessions = sessions.filter(phase__event_group_id__in=_ids(params['group']))
    if params.get('page_group'):
        sessions = sessions.filter(phase__page_group_id__in=_ids(params['page_group']))
    if params.get('subject'):
        sessions = sessions.filter(subject_id__in=_ids(params['subject']))
    date_from, date_to = _parse_date(params.get('date_from')), _parse_date(params.get('date_to'))
    if date_from:
        sessions = sessions.filter(start_datetime__date__gte=date_from)
    if date_to:
        sessions = sessions.filter(start_datetime__date__lte=date_to)

    age_min, age_max = parse_id(params.get('age_min')), parse_id(params.get('age_max'))
    result = []
    for session in sessions:
        if age_min is not None or age_max is not None:
            age = age_on(session.subject.birthday, timezone.localtime(session.start_datetime).date())
            if age is None or (age_min is not None and age < age_min) or (age_max is not None and age > age_max):
                continue
        result.append(session)
    if str(params.get('complete') or '') == '1' and result:
        prefetch_related_objects(result, 'recordings', 'device_instances', 'document_confirmations')
        states = session_statuses(result)
        result = [session for session in result if states[session.pk]['state'] == 'complete']
    return result


def _entry_of(definition):
    return {**as_entry(definition), 'min_value': definition.min_value, 'max_value': definition.max_value,
            'scale_min_label': definition.scale_min_label, 'scale_max_label': definition.scale_max_label,
            'description': definition.description or ''}


def _form_labels(snapshot):
    return {place: (entry['label'], entry['name'], entry['form'])
            for place, entry in snapshot_form_components(snapshot).items()}


def _local_minutes(value):
    parsed = parse_datetime(value) if isinstance(value, str) else None
    if parsed is None:
        return ''
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed)
    return timezone.localtime(parsed).strftime('%Y-%m-%d %H:%M')


def _countable(entry):
    choices = [str(choice) for choice in entry.get('choices') or []]
    return entry.get('expected_data_type') == 'SCALE' or entry.get('expected_data_type') == 'CHOICE' and bool(choices) and all(
        choice.isascii() and choice.isdigit() and choice == str(int(choice)) for choice in choices)


def _base_kind(column):
    return 'DATETIME' if column in MOMENTS else None


def _typed(value, kind):
    if kind in ('DATE', 'DATETIME') and value:
        try:
            moment = datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return value
        return moment.date() if kind == 'DATE' else moment
    return number(value) if kind in (*NUMBER_TYPES, 'SCALE', 'DIGITS') else value


class SessionExport:

    def __init__(self, sessions, forms=()):
        self.sessions = sessions
        self.only_forms = set(forms)
        self.forms = {}
        self.answer_columns = []
        self.wide_rows = []
        self.long_rows = []
        self.device_rows = []
        self.files = []
        self._build()

    def _base(self, session):
        subject = session.subject
        start = timezone.localtime(session.start_datetime)
        location_snapshot = (session.snapshot or {}).get('location') or {}
        return {
            'session_id': session.id,
            'study': session.event.name,
            'group': session.event_group.name,
            'phase_order': session.phase.order,
            'page_group': session.page_group.name,
            'subject': subject.identifier,
            'gender': getattr(subject, 'gender', '') or '',
            'age_at_session': age_on(subject.birthday, start.date()) if subject.birthday else '',
            'start': start.strftime('%Y-%m-%d %H:%M'),
            'location': session.location.name if session.location_id else location_snapshot.get('name', ''),
            'notes': session.notes,
        }

    def _add_answer_column(self, key, session):
        self._asked[session.id].add(key)
        if key not in self._seen_columns:
            self._seen_columns.add(key)
            self.answer_columns.append(key)

    def _remember(self, question, entry):
        meta = self.question_meta.setdefault(question, {
            'data_type': entry.get('expected_data_type'), 'choices': entry.get('choices') or [], 'entries': []})
        rules = {rule: entry.get(rule) for rule in codebook.RULES}
        if rules not in meta['entries']:
            meta['entries'].append(rules)

    def _add_option(self, question, choice, session):
        key = (question[0], f'{question[1]} [{choice}]')
        self._option_of[key] = (question, choice)
        self._add_answer_column(key, session)
        return key

    def _build(self):
        self._seen_columns = set()
        self._names = defaultdict(lambda: QuestionNames(self._current))
        self._current = dict(MetaDataDefinition.objects.values_list('id', 'name'))
        self.question_meta = {}
        self._option_of = {}
        self._asked = defaultdict(set)
        self._subjects = {}
        loaded = self._load()
        for session in self.sessions:
            snapshot = ensure_snapshot(session)
            labels = _form_labels(snapshot)
            base = self._base(session)
            row = dict(base)
            row['filled_at_home'] = _local_minutes((session.take_home or {}).get('answered_at'))
            from_home = home_answers(session)
            used_labels = set()

            for inst in loaded['instances'].get(session.id, []):
                label, component_name, form = labels.get((inst.component_id, inst.repeat), (inst.group.name, '', None))
                base_label, repeated = label, 2
                while label in used_labels:
                    label, repeated = f'{base_label} ({repeated})', repeated + 1
                used_labels.add(label)
                self.forms.setdefault(inst.group_id, inst.group.name)
                if self.only_forms and inst.group_id not in self.only_forms:
                    continue
                names = self._names[label]
                if inst.creation_source == MetaDataGroupInstance.CreationSource.MANUAL:
                    source = 'manual'
                else:
                    source = 'runner'
                order = {d['id']: i for i, d in enumerate((form or {}).get('definitions', []))}
                values = sorted(inst.values.all(), key=lambda v: (order.get(v.definition_id, 10_000), v.definition.name.lower()))
                for definition in (form or {}).get('definitions', []):
                    name = names.of(definition['id'], definition['name'])
                    self._remember((label, name), definition)
                    if definition.get('expected_data_type') in OPTION_TYPES:
                        for choice in definition.get('choices') or []:
                            self._add_option((label, name), str(choice), session)
                    else:
                        self._add_answer_column((label, name), session)
                for value in values:
                    name = names.of(value.definition_id, value.definition.name)
                    if (label, name) not in self.question_meta:
                        self._remember((label, name), _entry_of(value.definition))
                    if value.definition.expected_data_type in OPTION_TYPES:
                        for column, cell in option_columns(value.definition, value.value, name):
                            row[self._add_option((label, name), column[len(name) + 2:-1], session)] = cell
                    else:
                        key = (label, name)
                        self._add_answer_column(key, session)
                        row[key] = value.value
                    self.long_rows.append({
                        **{c: base[c] for c in LONG_COLUMNS if c in base},
                        'form': label, 'component': component_name, 'question': name,
                        'data_type': value.definition.expected_data_type, 'value': value.value,
                        'source': 'home' if from_home.get((place_key(inst.component_id, inst.repeat), str(value.definition_id)))
                                  == answer_mark(value.value) else source,
                    })

            setups = loaded['setups'].get(session.id, [])
            for inst in setups:
                channels = inst.final_channels or {}
                settings = []
                if inst.metadata_overwrite_instance_id:
                    settings = [f"{v.definition.name}={v.value}" for v in
                                inst.metadata_overwrite_instance.values.all()]
                self.device_rows.append({
                    'session_id': session.id, 'subject': base['subject'], 'device': device_label(inst),
                    'set_up_at': timezone.localtime(inst.created_at).strftime('%Y-%m-%d %H:%M') if inst.created_at else '',
                    'expected_channels': len((inst.device_snapshot or {}).get('expected_channels') or []),
                    'channels_good': sum(1 for s in channels.values() if s == 'GOOD'),
                    'channels_not_good': sum(1 for s in channels.values() if s != 'GOOD'),
                    'problem_channels': ', '.join(sorted(c for c, s in channels.items() if s != 'GOOD')),
                    'settings': '; '.join(settings),
                })

            recordings = loaded['recordings'].get(session.id, [])
            for rec in recordings:
                name = os.path.basename(rec.file.name) if rec.file and rec.file.name else ''
                folder = safe_name(base['subject'], 'subject')
                phase = safe_name(f"{base['phase_order']}_{base['page_group']}")
                slot = safe_name(rec.slot_label or rec.get_recording_type_display())
                path = f"files/{folder}/{phase}/{slot}_{name}" if name else ''
                self.files.append(({
                    'session_id': session.id, 'subject': base['subject'], 'slot': rec.slot_label,
                    'type': rec.recording_type, 'category': rec.category.name if rec.category_id else '',
                    'device': device_label(rec.device_instance) if rec.device_instance_id else '',
                    'file': name, 'path_in_zip': path, 'description': rec.description or '',
                    'lsl_streams': xdf_summary_text(rec.metadata),
                }, rec))

            self._subjects[session.id] = base['subject']
            row['device_setups'] = len(setups)
            row['recordings'] = len(recordings)
            row['documents_confirmed'] = '; '.join(
                f"{c.document_name or c.component_name} ({timezone.localtime(c.confirmed_at):%Y-%m-%d %H:%M})"
                for c in loaded['confirmations'].get(session.id, []))
            self.wide_rows.append(row)

    def _load(self):
        from eeg_api.models import DeviceInstance, DocumentConfirmation
        loaded = {'instances': defaultdict(list), 'setups': defaultdict(list), 'recordings': defaultdict(list),
                  'confirmations': defaultdict(list)}
        session_ct = ContentType.objects.get_for_model(Session)
        ids = [session.id for session in self.sessions]
        for start in range(0, len(ids), 500):
            chunk = ids[start:start + 500]
            for inst in (MetaDataGroupInstance.objects.filter(content_type=session_ct, object_id__in=chunk)
                         .select_related('group').prefetch_related('values__definition').order_by('created_at', 'id')):
                loaded['instances'][inst.object_id].append(inst)
            for setup in (DeviceInstance.objects.filter(session_id__in=chunk)
                          .select_related('device_model', 'metadata_overwrite_instance')
                          .prefetch_related('metadata_overwrite_instance__values__definition')
                          .order_by('created_at', 'id')):
                loaded['setups'][setup.session_id].append(setup)
            for recording in (Recording.objects.filter(session_id__in=chunk)
                              .select_related('category', 'device_instance__device_model').order_by('created_at', 'id')):
                loaded['recordings'][recording.session_id].append(recording)
            for confirmation in DocumentConfirmation.objects.filter(session_id__in=chunk).order_by('confirmed_at', 'id'):
                loaded['confirmations'][confirmation.session_id].append(confirmation)
        return loaded

    def _kind(self, key):
        question, option = self._option_of.get(key, (key, None))
        meta = self.question_meta.get(question)
        if option is not None or meta is None:
            return None
        return 'DIGITS' if meta['entries'] and all(_countable(entry) for entry in meta['entries']) else meta['data_type']

    def _wide_table(self):
        header = BASE_COLUMNS + [f"{form} - {question}" for form, question in self.answer_columns]
        kinds = [_base_kind(column) for column in BASE_COLUMNS] + [self._kind(key) for key in self.answer_columns]
        return header, kinds, ([row.get(key, '') for key in (*BASE_COLUMNS, *self.answer_columns)] for row in self.wide_rows)

    def _appointments(self):
        order, names = {}, {}
        for session in self.sessions:
            place = session.page_group
            order[place.pk] = min(order.get(place.pk, session.phase.order), session.phase.order)
            names[place.pk] = place.name
        unique = QuestionNames()
        return {pk: unique.of(pk, names[pk]) for pk in sorted(order, key=lambda pk: (order[pk], pk))}

    def _subject_columns(self):
        asked = defaultdict(set)
        for session in self.sessions:
            asked[session.page_group.pk] |= self._asked[session.id]
        return [(pk, name, key) for pk, name in self._appointments().items()
                for key in ('start', *(key for key in self.answer_columns if key in asked[pk]))]

    def _subject_table(self):
        columns = self._subject_columns()
        header = SUBJECT_COLUMNS + [self._subject_column(name, key) for _pk, name, key in columns]
        kinds = [None] * len(SUBJECT_COLUMNS) + [_base_kind(key) if key == 'start' else self._kind(key) for _pk, _name, key in columns]
        people = defaultdict(dict)
        for session, row in zip(self.sessions, self.wide_rows):
            people[(session.event_group.pk, session.subject_id)][session.page_group.pk] = row
        rows = []
        for places in people.values():
            first = min(places.values(), key=lambda row: row['start'])
            base = {**first, 'age_at_first_session': first['age_at_session'], 'sessions': len(places)}
            rows.append([base.get(column, '') for column in SUBJECT_COLUMNS]
                        + [places.get(pk, {}).get(key, '') for pk, _name, key in columns])
        return header, kinds, sorted(rows, key=lambda row: [str(row[at]).casefold() for at in (1, 2, 0)])

    @staticmethod
    def _subject_column(name, key):
        return f"{name} - {key if key == 'start' else ' - '.join(key)}"

    def _long_table(self):
        kinds = [_base_kind(column) for column in LONG_COLUMNS]
        return LONG_COLUMNS, kinds, ([row.get(column, '') for column in LONG_COLUMNS] for row in self.long_rows)

    def _devices_table(self):
        return DEVICE_COLUMNS, [_base_kind(c) for c in DEVICE_COLUMNS], ([r.get(c, '') for c in DEVICE_COLUMNS] for r in self.device_rows)

    def _files_table(self):
        return FILE_COLUMNS, [None] * len(FILE_COLUMNS), ([row.get(c, '') for c in FILE_COLUMNS] for row, _rec in self.files)

    def _biosignals_table(self):
        return BIOSIGNAL_COLUMNS, [None] * len(BIOSIGNAL_COLUMNS), self.biosignal_rows()

    def _markers_table(self):
        return MARKER_COLUMNS, [None] * len(MARKER_COLUMNS), self.marker_rows()

    def table(self, name, typed=False):
        header, kinds, rows = getattr(self, f'_{name}_table')()
        by_row = header.index('data_type') if name == 'long' else None

        def cells(row):
            own = [*kinds[:-2], row[by_row], kinds[-1]] if by_row is not None else kinds
            return [_typed(value, kind) if typed else number(value) if kind in NUMBER_TYPES else value for value, kind in zip(row, own)]
        return header, (cells(row) for row in rows)

    def csv(self, name, delimiter=';'):
        return csv_text(*self.table(name), delimiter)

    def _question_row(self, column, key, table):
        question, option = self._option_of.get(key, (key, None))
        return codebook.question_row(column, *question, option, self.question_meta[question]['entries'], table)

    def _codebook_rows(self, name):
        if name == 'wide':
            return codebook.base_rows(name, BASE_COLUMNS) + [
                self._question_row(f"{form} - {question}", (form, question), name) for form, question in self.answer_columns]
        if name == 'subject':
            return codebook.base_rows(name, SUBJECT_COLUMNS) + [
                codebook.start_row(self._subject_column(place, key)) if key == 'start'
                else self._question_row(self._subject_column(place, key), key, name) for _pk, place, key in self._subject_columns()]
        return codebook.base_rows(name, LONG_COLUMNS) + [
            codebook.question_row('value', *question, None, meta['entries'], name) for question, meta in self.question_meta.items()]

    def codebook(self, layout):
        if layout in TABLES:
            return codebook.header(), self._codebook_rows(layout)
        rows = [['sessions_wide', *row] for row in self._codebook_rows('wide')]
        rows += [['subjects_wide', *row] for row in codebook.base_rows('subject', SUBJECT_COLUMNS) + [codebook.side_by_side_row()]]
        for name, file, columns in (('long', 'answers_long', LONG_COLUMNS), ('devices', 'devices', DEVICE_COLUMNS),
                                    ('files', 'files', FILE_COLUMNS), ('biosignals', 'biosignals', BIOSIGNAL_COLUMNS),
                                    ('markers', 'markers', MARKER_COLUMNS)):
            rows += [[file, *row] for row in codebook.base_rows(name, columns)]
        return codebook.header(with_table=True), rows

    def too_large_for_excel(self, layout):
        wide = {'wide': 0, 'long': 0}.get(layout, len(self._subject_columns()))
        return max(len(self.long_rows), len(self.files)) >= MAX_ROWS or max(len(self.answer_columns), wide) + len(BASE_COLUMNS) > MAX_COLUMNS

    def codebook_file(self, layout, file_type):
        header, rows = self.codebook(layout)
        return _packed(header, rows, file_type, codebook.title())

    def file(self, layout, file_type):
        if file_type != 'xlsx':
            return self.csv(layout, DELIMITERS[file_type])
        return xlsx_file([(codebook.title(layout), *self.table(layout, typed=True)), (codebook.title(), *self.codebook(layout))])

    def biosignal_rows(self):
        samples = (BiosignalSample.objects
                   .filter(stream__session_id__in=list(self._subjects))
                   .select_related('stream__modality', 'stream__device_instance__device_model')
                   .order_by('stream__session_id', 'stream__started_at', 'stream_id', 'timestamp', 'id'))
        for sample in samples.iterator(chunk_size=5000):
            stream = sample.stream
            yield [
                stream.session_id, self._subjects.get(stream.session_id, ''), stream.id, stream.modality.name,
                stream.unit, stream.source,
                device_label(stream.device_instance) if stream.device_instance_id else '',
                _iso(sample.timestamp), round((sample.timestamp - stream.started_at).total_seconds(), 3),
                sample.value, '' if sample.device_timestamp is None else sample.device_timestamp,
            ]

    def marker_rows(self):
        events = (TriggerEvent.objects
                  .filter(run__session_id__in=list(self._subjects))
                  .select_related('run')
                  .order_by('run__session_id', 'run__started_at', 'run_id', 'sequence'))
        for event in events.iterator(chunk_size=5000):
            run = event.run
            yield [
                run.session_id, self._subjects.get(run.session_id, ''), run.id, run.playlist_name,
                event.sequence, _iso(event.client_time),
                '' if event.run_elapsed_s is None else event.run_elapsed_s,
                event.kind, event.trigger_value, event.message, event.status,
                '' if event.lsl_time is None else event.lsl_time,
            ]

    def summary(self):
        size = 0
        count = 0
        for _row, rec in self.files:
            try:
                if rec.file and os.path.isfile(rec.file.path):
                    size += os.path.getsize(rec.file.path)
                    count += 1
            except (ValueError, NotImplementedError, OSError):
                pass
        return {
            'sessions': len(self.wide_rows),
            'subjects': len({r['subject'] for r in self.wide_rows}),
            'answer_columns': len(self.answer_columns),
            'subject_rows': len({(session.event_group.pk, session.subject_id) for session in self.sessions}),
            'subject_columns': sum(key != 'start' for _pk, _name, key in self._subject_columns()),
            'answers': len(self.long_rows),
            'forms': [{'id': pk, 'name': name} for pk, name in sorted(self.forms.items(), key=lambda form: form[1].casefold())],
            'device_setups': len(self.device_rows),
            'files': count,
            'files_bytes': size,
            'biosignal_samples': BiosignalSample.objects.filter(stream__session_id__in=list(self._subjects)).count(),
        }

    def has_xdf(self):
        return any(isinstance(rec.metadata, dict) and rec.metadata.get('format') == 'xdf'
                   and not rec.metadata.get('source') for _row, rec in self.files)

    def zip_file(self, file_type='semicolon'):
        delimiter = DELIMITERS.get(file_type, ';')
        ending = 'xlsx' if file_type == 'xlsx' else 'csv'
        handle = tempfile.SpooledTemporaryFile(max_size=50 * 1024 * 1024)
        with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED) as archive:
            for name, file in (('wide', 'sessions_wide'), ('subject', 'subjects_wide'), ('long', 'answers_long'),
                               ('devices', 'devices'), ('files', 'files')):
                header, rows = self.table(name, typed=file_type == 'xlsx')
                archive.writestr(f'{file}.{ending}', _content(_packed(header, rows, file_type, file)))
            for name in ('biosignals', 'markers'):
                archive.writestr(f'{name}.csv', self.csv(name, delimiter))
            archive.writestr(f'codebook.{ending}', _content(self.codebook_file('zip', file_type)))
            archive.writestr('README.txt', _readme(self.summary(), delimiter, ending))
            if self.has_xdf():
                for name in ANALYSIS_FILES:
                    source = ANALYSIS_DIR / name
                    if source.is_file():
                        archive.write(source, f'analysis/{name}')
            used = set()
            for row, rec in self.files:
                path = row['path_in_zip']
                if not path:
                    continue
                try:
                    source = rec.file.path
                except (ValueError, NotImplementedError):
                    continue
                if not os.path.isfile(source):
                    continue
                unique, n = path, 2
                while unique in used:
                    stem, ext = os.path.splitext(path)
                    unique, n = f"{stem}_{n}{ext}", n + 1
                used.add(unique)
                archive.write(source, unique, compress_type=zipfile.ZIP_STORED)
        handle.seek(0)
        return handle


def _iso(moment):
    return timezone.localtime(moment).isoformat(timespec='milliseconds') if moment else ''


def _packed(header, rows, file_type, title):
    return xlsx_file([(title, header, rows)]) if file_type == 'xlsx' else csv_text(header, rows, DELIMITERS[file_type])


def _content(packed):
    return packed if isinstance(packed, str) else packed.read()


def german():
    return (translation.get_language() or '').lower().startswith('de')


def _readme(summary, delimiter, ending):
    text = (README_DIR / f"export_readme.{'de' if german() else 'en'}.txt").read_text(encoding='utf-8')
    decimal = {';': ('Komma', 'comma'), ',': ('Punkt', 'point')}[delimiter][0 if german() else 1]
    return text.format(created=f"{timezone.localtime():%Y-%m-%d %H:%M}", ending=ending, delimiter=delimiter, decimal=decimal, **summary)


FILE_WORDS = {
    'wide': ('Sitzungen', 'Sessions'), 'subject': ('Probanden', 'Subjects'), 'long': ('Antworten', 'Answers'),
    'zip': ('alles', 'all'), 'bids': ('BIDS', 'BIDS'), 'codebook': ('Erklaerung', 'Codebook'),
}
_UMLAUTS = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue', 'ß': 'ss'})


def file_name(sessions, layout, ending, explained=False):
    studies = {session.event.name for session in sessions}
    plain = unicodedata.normalize('NFKD', studies.pop().translate(_UMLAUTS)) if len(studies) == 1 else ''
    study = re.sub(r'[^A-Za-z0-9]+', '_', plain.encode('ascii', 'ignore').decode()).strip('_')[:60].rstrip('_')
    words = [FILE_WORDS[word][0 if german() else 1] for word in ((layout, 'codebook') if explained else (layout,))]
    return '_'.join([*([study] if study else []), *words, f"{timezone.localtime():%Y-%m-%d_%H%M}"]) + f'.{ending}'
