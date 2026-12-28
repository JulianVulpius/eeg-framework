from collections import defaultdict, namedtuple

from django.conf import settings

from eeg_api.models import MetaDataDefinition, PresentationRun
from eeg_api.server_messages import translate
from eeg_api.services.analysis import stats
from eeg_api.services.analysis.analysis_cache import cached
from eeg_api.services.signals.eeg_bands import cached_band_power, events_key, meta_key
from eeg_api.services.signals.frequency_bands import BAND_KEYS
from eeg_api.services.signals.lsl_import import current_metadata, lsl_events
from eeg_api.services.signals.signal_files import has_signal, signal_path
from eeg_api.services.signals.signal_markers import Segments
from eeg_api.services.signals.stimulus_conditions import (
    CountedStimuli, StimulusAnswers, settle_repeated_runs, stimulus_questions,
)
from eeg_api.services.signals.xdf import MAX_MARKERS, XdfError
from eeg_api.services.signals.xdf_data import channel_names, stream_overview

MAX_FILES = 300
MAX_NAMES = 5
SEGMENTS_VERSION = 4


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
    return settings.ANALYSIS_CACHE_DIR


_File = namedtuple('_File', 'recording stream found counted')


class _SignalStudy:

    def __init__(self, stream_type, channel, measure, exclude, answers, runs):
        self.stream_type = stream_type
        self.channel = channel
        self.measure = measure
        self.exclude = exclude
        self.answers = answers
        self.runs = runs
        self.recorded_at = defaultdict(dict)
        self.available = {}
        self.rows = []
        self.parts_of_stimulus = defaultdict(list)
        self.warnings = []
        self.files = 0
        self.excluded_s = 0.0

    def add(self, session):
        files = []
        for recording in filter(has_signal, session.recordings.all()):
            if self.files < MAX_FILES:
                self.recorded_at[_place(session)][session.subject.identifier] = True
            meta = current_metadata(recording)
            streams = [stream for stream in meta.get('streams') or []
                       if stream.get('channel_format') != 'string' and stream.get('id') is not None]
            self._note_available(streams)
            stream = self._stream_to_use(session, streams) if self.stream_type else None
            if stream is not None:
                files += self._evaluated(session, recording, meta, stream)
        if self.answers:
            self._settle(session, [file.counted for file in files])
        for file in files:
            self._keep(session, file)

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

    def _evaluated(self, session, recording, meta, stream):
        self.files += 1
        events = lsl_events(session.id)
        if any(other.get('markers_truncated') for other in meta['streams']):
            self._warn(session, f'only the first {MAX_MARKERS} markers of the file are used')
        try:
            found, missing = self.measure.values(recording, meta, stream, self.channel, events, self.exclude)
        except (XdfError, OSError, ValueError) as exc:
            if getattr(exc, 'code', '') == 'NUMPY_MISSING':
                raise
            self._warn(session, str(exc))
            return []
        if missing:
            self._warn(session, f'{missing} values of the file could not be read (damaged file)')
        return [_File(recording, stream, found, self._counted(session, meta, events, found) if self.answers else None)]

    def _counted(self, session, meta, events, found):
        runs = [None, *(marker.get('run') for marker in Segments(meta, None, events, self.exclude).markers)]
        return CountedStimuli([segment for segment, _value, _columns in found], runs, self.answers.in_plan_of(session))

    def _settle(self, session, files):
        for note in settle_repeated_runs(files, self.runs):
            self._warn(session, note)
        for file in files:
            for name in file.unfinished():
                self._warn(session, f'“{name}” has no end marker in the recording (presentation stopped?) and does not count '
                                    'for the condition')
            if file.has_only_transitions():
                self.warnings.append(translate('for some stimuli the transition is as long as the stimulus (or somebody clicked '
                                               'on early), so the whole stimulus counts there, from start to end'))

    def _keep(self, session, file):
        for at, (segment, value, band_columns) in enumerate(file.found):
            self.excluded_s += segment.get('excluded_s') or 0.0
            condition, start = file.counted.condition_and_start(at) if file.counted else (None, at)
            row = self._row(session, file, segment, value, band_columns, condition)
            self.rows.append(row)
            self.parts_of_stimulus[(file.recording.id, start)].append((row, segment.get('weight', segment['samples'])))

    def note_missing_people(self):
        given = defaultdict(lambda: defaultdict(set))
        for row in self.rows:
            if row['condition'] and row['value'] is not None:
                given[(row['group'], row['phase_order'], row['phase'])][row['condition']].add(row['subject'])
        for place, people_with in sorted(given.items()):
            people_without = defaultdict(list)
            for name in self.recorded_at[place]:
                missing = ', '.join(condition for condition in sorted(people_with) if name not in people_with[condition])
                people_without[missing].append(name)
            for missing in sorted(filter(None, people_without)):
                names = _shortened(people_without[missing])
                self.warnings.append(translate(f'{names}: no value for “{missing}” ({place[2]}, {place[0]})'))

    def summary(self):
        if self.answers is None:
            return _summary([(row['label'], row, row['value']) for row in self.rows if row['value'] is not None])
        return _summary(_stimulus_values(self.parts_of_stimulus.values()))

    def _row(self, session, file, segment, value, band_columns, condition):
        (group, order, phase), marker = _place(session), segment['marker']
        return {
            'condition': condition if condition is not None else '',
            'session_id': session.id, 'subject': session.subject.identifier, 'group': group, 'phase_order': order, 'phase': phase,
            'file': file.recording.file.name.rsplit('/', 1)[-1], 'stream': file.stream.get('name') or '',
            'segment': segment['index'], 'marker': marker,
            'label': segment['label'] or (f'Marker {marker}' if marker is not None else ''),
            'start_s': segment['start_s'], 'end_s': segment['end_s'], 'samples': segment['samples'],
            'measure': self.measure.name, 'value': value, **band_columns,
            'channel': channel_names(file.stream)[self.channel],
        }


def _place(session):
    phase = session.phase
    return phase.event_group.name, phase.order, phase.page_group.name


def _shortened(names):
    shown = ', '.join(names[:MAX_NAMES])
    return f'{shown} and {len(names) - MAX_NAMES} more' if len(names) > MAX_NAMES else shown


def _stimulus_values(stimuli):
    for parts in stimuli:
        counted = [(row, weight) for row, weight in parts if row['condition'] and row['value'] is not None]
        if counted:
            first = counted[0][0]
            weights = sum(weight for _row, weight in counted)
            yield first['condition'], first, sum(row['value'] * weight for row, weight in counted) / weights


def _summary(named_values):
    values_of_session = defaultdict(list)
    for name, row, value in named_values:
        place = (name, row['group'], row['phase_order'], row['phase'])
        values_of_session[(place, row['session_id'])].append(value)
    means, segments = defaultdict(list), defaultdict(int)
    for (place, _session_id), values in values_of_session.items():
        means[place].append(sum(values) / len(values))
        segments[place] += len(values)
    summary = [{'label': label, 'group': group, 'phase_order': order, 'phase': phase, **stats.describe(values),
                'segments': segments[(label, group, order, phase)]}
               for (label, group, order, phase), values in means.items()]
    return sorted(summary, key=lambda entry: (entry['label'] == '', entry['label'].lower(), entry['group'].lower(),
                                              entry['phase_order']))


def _runs_of(sessions):
    fields = ('id', 'status', 'component_id', 'repeat', 'playlist_id', 'playlist_name')
    return {run.id: run for run in PresentationRun.objects.filter(session__in=sessions).only(*fields)}


def biosignal_segments(sessions, stream_type, channel=0, measure='mean', band='alpha', relative=True,
                       condition_question=None, bands=None, exclude=None):
    stream_type = str(stream_type or '').strip()
    measure = _Measure(measure, band, relative, bands)
    answers = StimulusAnswers(condition_question) if condition_question else None
    study = _SignalStudy(stream_type, channel, measure, exclude, answers, _runs_of(sessions) if condition_question else {})
    for session in sessions:
        study.add(session)
    study.note_missing_people()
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
        'rows': study.rows, 'summary': study.summary(),
        'files': study.files, 'warnings': list(dict.fromkeys(study.warnings)),
    }


BIOSIGNAL_HEADER = ['session_id', 'subject', 'group', 'phase_order', 'phase', 'file', 'stream', 'segment', 'marker',
                    'label', 'condition', 'start_s', 'end_s', 'samples', 'measure', 'value']


def biosignal_header(data):
    return [*BIOSIGNAL_HEADER, *(data.get('band_columns') or []), 'channel']


def biosignal_rows(data):
    header = biosignal_header(data)
    for row in data['rows']:
        yield [row[key] if row.get(key) is not None else '' for key in header]
