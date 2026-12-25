import re
from collections import defaultdict

from django.conf import settings
from django.contrib.contenttypes.models import ContentType

from eeg_api.models import MetaDataDefinition, MetaDataValue, Stimulus
from eeg_api.server_messages import translate
from eeg_api.services import stats
from eeg_api.services.analysis_cache import cached
from eeg_api.services.eeg_bands import cached_band_power, events_key, meta_key
from eeg_api.services.frequency_bands import BAND_KEYS
from eeg_api.services.lsl_import import current_metadata, lsl_events
from eeg_api.services.signal_files import has_signal, signal_path
from eeg_api.services.study_analysis import answer_text
from eeg_api.services.xdf import MAX_MARKERS, XdfError
from eeg_api.services.xdf_data import stream_overview

MAX_FILES = 300
SEGMENTS_VERSION = 2
_STIMULUS_START = re.compile(r'(?:^|\]\s*)Start:\s*(.+?)\s*$')


def stimulus_questions():
    stimulus_ct = ContentType.objects.get_for_model(Stimulus)
    ids = set(MetaDataValue.objects.filter(instance__content_type=stimulus_ct).values_list('definition_id', flat=True))
    return [{'id': definition.id, 'name': definition.name, 'data_type': definition.expected_data_type}
            for definition in MetaDataDefinition.objects.filter(id__in=ids).order_by('name', 'id')]


def stimulus_conditions(definition_id):
    stimulus_ct = ContentType.objects.get_for_model(Stimulus)
    given = MetaDataValue.objects.filter(instance__content_type=stimulus_ct, definition_id=definition_id)
    answers = {stimulus_id: answer_text(value) for stimulus_id, value in given.order_by(
        'instance__created_at', 'instance_id').values_list('instance__object_id', 'value')}
    by_name, by_code = defaultdict(set), defaultdict(set)
    for stimulus in Stimulus.objects.values('id', 'name', 'trigger_code'):
        answer = answers.get(stimulus['id'])
        by_name[stimulus['name'].casefold()].add(answer)
        if stimulus['trigger_code']:
            by_code[str(stimulus['trigger_code']).strip()].add(answer)
    return _unambiguous(by_name), _unambiguous(by_code)


def _unambiguous(answers_of):
    return {key: next(iter(answers)) for key, answers in answers_of.items() if len(answers) == 1 and None not in answers}


def condition_of(label, marker, by_name, by_code):
    text = str(label or '').strip()
    start = _STIMULUS_START.search(text)
    names = [start.group(1), text] if start else [text]
    found = next((by_name[name.casefold()] for name in names if name and name.casefold() in by_name), None)
    if found is None and marker is not None:
        found = by_code.get(str(marker).strip())
    return found


class _Measure:

    def __init__(self, kind, band, relative, bands):
        self.kind = kind if kind in ('band', 'bands') else 'mean'
        self.relative = relative
        self.bands = bands
        self.keys = [entry['key'] for entry in bands] if bands else list(BAND_KEYS)
        if band not in self.keys:
            band = 'alpha' if 'alpha' in self.keys else self.keys[0]
        self.band = band

    @property
    def name(self):
        return 'mean' if self.kind == 'mean' else f"{self.band}_{'rel' if self.relative else 'abs'}"

    @property
    def columns(self):
        return [f'band_{key}' for key in self.keys] if self.kind == 'bands' else []

    def values(self, recording, meta, stream, channel, events, exclude):
        read = self._means if self.kind == 'mean' else self._band_powers
        return read(signal_path(recording), meta, stream['id'], channel, events, exclude)

    def _means(self, path, meta, stream_id, channel, events, exclude):
        params = {'v': SEGMENTS_VERSION, 'stream': stream_id, 'channel': channel, 'events': events_key(events),
                  'meta': meta_key(meta)}
        if exclude:
            params['exclude'] = [exclude['text'].casefold(), float(exclude['buffer'])]
        overview = cached(_cache_dir(), 'segments', path, params, lambda: stream_overview(
            path, meta, stream_id, channels=[channel], buckets=20, events=events, exclude=exclude))
        found = [(segment, segment['mean'][0] if segment['mean'] else None, {}) for segment in overview['segments']]
        return found, overview['missing_samples']

    def _band_powers(self, path, meta, stream_id, channel, events, exclude):
        result = cached_band_power(_cache_dir(), path, meta, stream_id, channels=[channel], events=events,
                                   bands=self.bands, exclude=exclude)
        found = []
        for segment in result['segments']:
            powers = segment['relative' if self.relative else 'absolute'][0] or [None] * len(self.keys)
            by_key = dict(zip(self.keys, powers))
            columns = {f'band_{key}': power for key, power in by_key.items()} if self.kind == 'bands' else {}
            found.append((segment, by_key[self.band], columns))
        return found, result['missing_samples']


def _cache_dir():
    return getattr(settings, 'ANALYSIS_CACHE_DIR', None)


class _SignalStudy:

    def __init__(self, stream_type, channel, measure, conditions, exclude):
        self.stream_type = stream_type
        self.channel = channel
        self.measure = measure
        self.conditions = conditions
        self.exclude = exclude
        self.available = {}
        self.rows = []
        self.warnings = []
        self.files = 0
        self.excluded_s = 0.0

    def add(self, session):
        recordings = [recording for recording in session.recordings.all() if has_signal(recording)]
        events = lsl_events(session.id) if recordings else []
        for recording in recordings:
            meta = current_metadata(recording)
            streams = [stream for stream in meta.get('streams') or []
                       if stream.get('channel_format') != 'string' and stream.get('id') is not None]
            self._note_available(streams)
            stream = self._stream_to_use(session, streams) if self.stream_type else None
            if stream is not None:
                self._evaluate(session, recording, meta, stream, events)

    def _warn(self, session, text):
        self.warnings.append(f'{session.subject.identifier}: {translate(text)}')

    def _note_available(self, streams):
        for stream in streams:
            kind = stream.get('type') or ''
            entry = self.available.setdefault(str(kind), {'type': kind, 'channels': stream.get('channels') or [],
                                                          'files': 0, 'srate': 0.0})
            entry['files'] += 1
            entry['srate'] = max(entry['srate'], float(stream.get('nominal_srate') or 0.0))

    def _stream_to_use(self, session, streams):
        fitting = [stream for stream in streams if str(stream.get('type') or '').casefold() == self.stream_type.casefold()]
        if not fitting:
            return None
        if self.files >= MAX_FILES:
            self.warnings.append(translate(f'only the first {MAX_FILES} files were evaluated'))
            return None
        stream, *others = fitting
        if others:
            unused = ', '.join(str(other.get('name') or other.get('id')) for other in others)
            self._warn(session, f"the file holds {len(fitting)} streams of this type; {stream.get('name')} was evaluated, "
                                f"not {unused}")
        if self.channel >= int(stream.get('channel_count') or 0):
            self._warn(session, f"{stream.get('name')} has no channel {self.channel + 1}")
            return None
        return stream

    def _evaluate(self, session, recording, meta, stream, events):
        self.files += 1
        if any(other.get('markers_truncated') for other in meta['streams']):
            self._warn(session, f'only the first {MAX_MARKERS} markers of the file are used')
        try:
            found, missing = self.measure.values(recording, meta, stream, self.channel, events, self.exclude)
        except (XdfError, OSError, ValueError) as exc:
            if getattr(exc, 'code', '') == 'NUMPY_MISSING':
                raise
            self._warn(session, str(exc))
            return
        if missing:
            self._warn(session, f'{missing} values of the file could not be read (damaged file)')
        for segment, value, band_columns in found:
            self.excluded_s += segment.get('excluded_s') or 0.0
            self.rows.append(self._row(session, recording, stream, segment, value, band_columns))

    def _row(self, session, recording, stream, segment, value, band_columns):
        phase, marker = session.phase, segment['marker']
        condition = condition_of(segment['label'], marker, *self.conditions) if self.conditions else None
        return {
            'condition': condition if condition is not None else '',
            'session_id': session.id, 'subject': session.subject.identifier, 'group': phase.event_group.name,
            'phase_order': phase.order, 'phase': phase.page_group.name,
            'file': recording.file.name.rsplit('/', 1)[-1], 'stream': stream.get('name') or '',
            'segment': segment['index'], 'marker': marker,
            'label': segment['label'] or (f'Marker {marker}' if marker is not None else ''),
            'start_s': segment['start_s'], 'end_s': segment['end_s'], 'samples': segment['samples'],
            'measure': self.measure.name, 'value': value, **band_columns,
        }


def _summary(rows, by):
    values_of_session = defaultdict(list)
    for row in rows:
        if row['value'] is not None and (by == 'label' or row['condition']):
            place = (row[by], row['group'], row['phase_order'], row['phase'])
            values_of_session[(place, row['session_id'])].append(row['value'])
    means, segments = defaultdict(list), defaultdict(int)
    for (place, _session_id), values in values_of_session.items():
        means[place].append(sum(values) / len(values))
        segments[place] += len(values)
    summary = [{'label': label, 'group': group, 'phase_order': order, 'phase': phase, **stats.describe(values),
                'segments': segments[(label, group, order, phase)]}
               for (label, group, order, phase), values in means.items()]
    return sorted(summary, key=lambda entry: (entry['label'] == '', entry['label'].lower(), entry['group'].lower(),
                                              entry['phase_order']))


def biosignal_segments(sessions, stream_type, channel=0, measure='mean', band='alpha', relative=True,
                       condition_question=None, bands=None, exclude=None):
    stream_type = str(stream_type or '').strip()
    measure = _Measure(measure, band, relative, bands)
    conditions = stimulus_conditions(condition_question) if condition_question else None
    study = _SignalStudy(stream_type, channel, measure, conditions, exclude)
    for session in sessions:
        study.add(session)
    question = MetaDataDefinition.objects.filter(pk=condition_question) if condition_question else None
    return {
        'stream_type': stream_type, 'channel': channel, 'measure': measure.kind, 'band': measure.band,
        'relative': relative, 'measure_name': measure.name,
        'grouped_by': question.values('id', 'name').first() if question else None,
        'stimulus_questions': stimulus_questions(),
        'available': sorted(study.available.values(), key=lambda entry: entry['type']),
        'band_columns': measure.columns,
        'excluded': None if not exclude else {'text': exclude['text'], 'buffer_s': exclude['buffer'],
                                              'seconds': round(study.excluded_s, 2)},
        'rows': study.rows, 'summary': _summary(study.rows, 'condition' if conditions is not None else 'label'),
        'files': study.files, 'warnings': list(dict.fromkeys(study.warnings)),
    }


BIOSIGNAL_HEADER = ['session_id', 'subject', 'group', 'phase_order', 'phase', 'file', 'stream', 'segment', 'marker',
                    'label', 'condition', 'start_s', 'end_s', 'samples', 'measure', 'value']


def biosignal_header(data):
    return BIOSIGNAL_HEADER + list(data.get('band_columns') or [])


def biosignal_rows(data):
    header = biosignal_header(data)
    for row in data['rows']:
        yield [row[key] if row.get(key) is not None else '' for key in header]
