import csv
import io
import json
import os
import tempfile
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.text import get_valid_filename

from eeg_api.models import BiosignalSample, MetaDataGroupInstance, Recording, Session, TriggerEvent
from eeg_api.query_params import parse_id
from eeg_api.services.xdf import summary_text as xdf_summary_text
from eeg_api.services.session_service import device_label, ensure_snapshot
from eeg_api.services.snapshots import snapshot_form_components
from eeg_api.services.take_home import answer_mark, home_answers

FORMATS = ('wide', 'long', 'zip', 'bids')
ANALYSIS_DIR = Path(__file__).resolve().parent.parent / 'analysis'
ANALYSIS_FILES = ('xdf_analysis.py', 'README.txt')
DELIMITERS = {'semicolon': ';', 'comma': ','}

BASE_COLUMNS = [
    'session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'gender', 'age_at_session',
    'start', 'location', 'notes', 'device_setups', 'recordings', 'documents_confirmed',
    'filled_at_home',
]
OPTION_COLUMN_TYPES = ('RANKING', 'MULTI_CHOICE')


def option_columns(definition, raw):
    try:
        selected = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except ValueError:
        selected = []
    if not isinstance(selected, list):
        selected = []
    if definition.expected_data_type == 'RANKING':
        return [(f"{definition.name} [{choice}]", position) for position, choice in enumerate(selected, start=1)]
    if not selected:
        return []
    chosen = {str(item) for item in selected}
    options = [str(c) for c in (definition.choices or [])] + [str(s) for s in selected if str(s) not in (definition.choices or [])]
    return [(f"{definition.name} [{choice}]", 1 if choice in chosen else 0) for choice in options]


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


def _age_on(birthday, day):
    if not birthday or not day:
        return None
    return day.year - birthday.year - ((day.month, day.day) < (birthday.month, birthday.day))


def _visible(sessions):
    from eeg_api.audit import get_current_user
    from eeg_api.permissions import visible_sessions
    user = get_current_user()
    return visible_sessions(sessions, user) if user is not None and user.is_authenticated else sessions


def filter_sessions(params):
    sessions = Session.objects.select_related(
        'subject', 'location', 'phase__event_group__event', 'phase__page_group'
    ).order_by('start_datetime', 'id')
    sessions = _visible(sessions)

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
            age = _age_on(session.subject.birthday, timezone.localtime(session.start_datetime).date())
            if age is None or (age_min is not None and age < age_min) or (age_max is not None and age > age_max):
                continue
        result.append(session)
    return result


def _form_labels(snapshot):
    components = snapshot_form_components(snapshot)
    uses = {}
    for entry in components.values():
        uses[entry['form'].get('group_id')] = uses.get(entry['form'].get('group_id'), 0) + 1
    labels = {}
    for comp_id, entry in components.items():
        name = entry['form'].get('group_name') or ''
        if uses.get(entry['form'].get('group_id'), 0) > 1:
            name = f"{name} · {entry['name']}"
        labels[comp_id] = (name, entry['name'], entry['form'])
    return labels


def _local_minutes(value):
    parsed = parse_datetime(value) if isinstance(value, str) else None
    if parsed is None:
        return ''
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed)
    return timezone.localtime(parsed).strftime('%Y-%m-%d %H:%M')


class SessionExport:

    def __init__(self, sessions):
        self.sessions = sessions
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
            'age_at_session': _age_on(subject.birthday, start.date()) if subject.birthday else '',
            'start': start.strftime('%Y-%m-%d %H:%M'),
            'location': session.location.name if session.location_id else location_snapshot.get('name', ''),
            'notes': session.notes,
        }

    def _add_answer_column(self, key):
        if key not in self._seen_columns:
            self._seen_columns.add(key)
            self.answer_columns.append(key)

    def _build(self):
        self._seen_columns = set()
        self.question_meta = {}
        self._subjects = {}
        loaded = self._load()
        for session in self.sessions:
            snapshot = ensure_snapshot(session)
            labels = _form_labels(snapshot)
            base = self._base(session)
            row = dict(base)
            row['filled_at_home'] = _local_minutes((session.take_home or {}).get('answered_at'))
            from_home = home_answers(session)

            for inst in loaded['instances'].get(session.id, []):
                label, component_name, form = labels.get(inst.component_id, (inst.group.name, '', None))
                if inst.creation_source == MetaDataGroupInstance.CreationSource.MANUAL:
                    source = 'manual'
                else:
                    source = 'runner'
                order = {d['id']: i for i, d in enumerate((form or {}).get('definitions', []))}
                values = sorted(inst.values.all(), key=lambda v: (order.get(v.definition_id, 10_000), v.definition.name.lower()))
                for definition in (form or {}).get('definitions', []):
                    self.question_meta.setdefault((label, definition['name']), {
                        'data_type': definition.get('expected_data_type'), 'choices': definition.get('choices') or []})
                    if definition.get('expected_data_type') in OPTION_COLUMN_TYPES:
                        for choice in definition.get('choices') or []:
                            self._add_answer_column((label, f"{definition['name']} [{choice}]"))
                    else:
                        self._add_answer_column((label, definition['name']))
                for value in values:
                    self.question_meta.setdefault((label, value.definition.name), {
                        'data_type': value.definition.expected_data_type, 'choices': value.definition.choices or []})
                    if value.definition.expected_data_type in OPTION_COLUMN_TYPES:
                        for column, cell in option_columns(value.definition, value.value):
                            key = (label, column)
                            self._add_answer_column(key)
                            row[key] = cell
                    else:
                        key = (label, value.definition.name)
                        self._add_answer_column(key)
                        row[key] = value.value
                    self.long_rows.append({
                        **{c: base[c] for c in LONG_COLUMNS if c in base},
                        'form': label, 'component': component_name, 'question': value.definition.name,
                        'data_type': value.definition.expected_data_type, 'value': value.value,
                        'source': 'home' if from_home.get((str(inst.component_id), str(value.definition_id)))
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
                folder = get_valid_filename(f"{base['subject']}") or 'subject'
                phase = get_valid_filename(f"{base['phase_order']}_{base['page_group']}") or 'phase'
                slot = get_valid_filename(rec.slot_label or rec.get_recording_type_display()) or 'file'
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

    def wide_header(self):
        return BASE_COLUMNS + [f"{form} - {question}" for form, question in self.answer_columns]

    def wide_csv(self, delimiter=';'):
        def values(row):
            return [row.get(c, '') for c in BASE_COLUMNS] + [row.get(key, '') for key in self.answer_columns]
        return _csv(self.wide_header(), (values(r) for r in self.wide_rows), delimiter)

    def long_csv(self, delimiter=';'):
        return _csv(LONG_COLUMNS, ([r.get(c, '') for c in LONG_COLUMNS] for r in self.long_rows), delimiter)

    def devices_csv(self, delimiter=';'):
        return _csv(DEVICE_COLUMNS, ([r.get(c, '') for c in DEVICE_COLUMNS] for r in self.device_rows), delimiter)

    def files_csv(self, delimiter=';'):
        return _csv(FILE_COLUMNS, ([row.get(c, '') for c in FILE_COLUMNS] for row, _rec in self.files), delimiter)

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

    def biosignals_csv(self, delimiter=';'):
        return _csv(BIOSIGNAL_COLUMNS, self.biosignal_rows(), delimiter)

    def markers_csv(self, delimiter=';'):
        return _csv(MARKER_COLUMNS, self.marker_rows(), delimiter)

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
            'answers': len(self.long_rows),
            'device_setups': len(self.device_rows),
            'files': count,
            'files_bytes': size,
            'biosignal_samples': BiosignalSample.objects.filter(stream__session_id__in=list(self._subjects)).count(),
        }

    def has_xdf(self):
        return any(isinstance(rec.metadata, dict) and rec.metadata.get('format') == 'xdf' for _row, rec in self.files)

    def zip_file(self, delimiter=';'):
        handle = tempfile.SpooledTemporaryFile(max_size=50 * 1024 * 1024)
        with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('sessions_wide.csv', self.wide_csv(delimiter))
            archive.writestr('answers_long.csv', self.long_csv(delimiter))
            archive.writestr('devices.csv', self.devices_csv(delimiter))
            archive.writestr('files.csv', self.files_csv(delimiter))
            archive.writestr('biosignals.csv', self.biosignals_csv(delimiter))
            archive.writestr('markers.csv', self.markers_csv(delimiter))
            archive.writestr('README.txt', _readme(self.summary(), delimiter))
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


def _csv(header, rows, delimiter):
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter)
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    return '﻿' + buffer.getvalue()


def _iso(moment):
    return timezone.localtime(moment).isoformat(timespec='milliseconds') if moment else ''


def _readme(summary, delimiter):
    lines = [
        'EEG Framework - session export',
        f"Created: {timezone.localtime():%Y-%m-%d %H:%M}",
        '',
        f"Sessions: {summary['sessions']}   Subjects: {summary['subjects']}   Answers: {summary['answers']}",
        f"Device setups: {summary['device_setups']}   Files: {summary['files']}",
        f"Biosignal samples: {summary.get('biosignal_samples', 0)}",
        '',
        'sessions_wide.csv  one row per session; answer columns are "Form - Question".',
        '                   A ranking has one column per option ("Question [Option]") with its rank (1 = first).',
        '                   A form used twice in one phase appears as "Form · Component - Question".',
        'answers_long.csv   one row per answer (source: runner = questionnaire in the lab, manual = added by hand,',
        '                   home = questionnaire for at home, read back and not changed since).',
        'devices.csv        device setups with channel quality and settings.',
        'files.csv          all recordings; path_in_zip points into the files/ folder.',
        '                   lsl_streams: the streams of an XDF file (LabRecorder: EEG, markers, smartwatch',
        '                   on one LSL time base; open with pyxdf, MNE-Python or EEGLAB).',
        'biosignals.csv     every biosignal sample (e.g. heart rate), one row per sample.',
        'analysis/          only with LSL recordings (XDF): xdf_analysis.py computes segment means between',
        '                   the markers (e.g. heart rate per stimulus) with pyxdf - see analysis/README.txt.',
        'markers.csv        presentation log (triggers and events) of all runs. lsl_time = timestamp of',
        '                   the same marker in the XDF file (LSL recordings).',
        '                   Both use the clock of the lab laptop (timestamp / client_time), so they can',
        '                   be aligned directly; precision is that of the device link (about 10-100 ms).',
        '',
        f"Delimiter: '{delimiter}'   Encoding: UTF-8 with BOM   Booleans: true/false",
        'age_at_session is computed from the birthday and the session date.',
        'documents_confirmed lists the documents (e.g. participant information) confirmed as read, with time.',
        'filled_at_home is the time the subject filled the questionnaire for at home (empty: not at home).',
    ]
    return '\n'.join(lines) + '\n'
