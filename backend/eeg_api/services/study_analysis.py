import json
import re
from collections import defaultdict

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from eeg_api.models import (EventGroup, EventGroupPageGroup, EventSubjectAssignment, MetaDataDefinition,
                            MetaDataValue, Session, Stimulus, SubjectProfile)
from eeg_api.server_messages import translate
from eeg_api.services import stats
from eeg_api.services.analysis_cache import cached
from eeg_api.services.eeg_bands import BAND_KEYS, BandPowerError, cached_band_power, events_key, meta_key
from eeg_api.services.export import SessionExport, _ids, filter_sessions
from eeg_api.services.lsl_import import current_metadata, lsl_events
from eeg_api.services.session_service import session_statuses
from eeg_api.services.signal_files import has_signal, signal_path
from eeg_api.services.xdf import MAX_MARKERS, XdfError
from eeg_api.services.xdf_data import stream_overview

MAX_BIOSIGNAL_FILES = 300
SEGMENTS_VERSION = 2


def _phase_key(group_name, order, page_group):
    return {'group': group_name, 'phase_order': order, 'phase': page_group}


def _column_key(column, by_condition):
    first, order, page_group = column
    if by_condition:
        return {**_phase_key('', order, page_group), 'condition': first}
    return {**_phase_key(first, order, page_group), 'condition': None}


def progress(event, params):
    groups = EventGroup.objects.filter(event=event).order_by('name')
    if params.get('group'):
        groups = groups.filter(id__in=_ids(params['group']))
    groups = list(groups)
    phases = EventGroupPageGroup.objects.filter(event_group__in=groups).select_related('page_group').order_by('order', 'id')
    if params.get('page_group'):
        phases = phases.filter(page_group_id__in=_ids(params['page_group']))
    phases = list(phases)
    from eeg_api.services.export import visible_people, visible_rows
    sessions = list(visible_rows(Session.objects.filter(phase__in=phases))
                    .select_related('subject', 'phase__event_group', 'phase__page_group')
                    .prefetch_related('recordings', 'device_instances', 'document_confirmations'))
    by_key = {(s.subject_id, s.phase_id): s for s in sessions}
    statuses = session_statuses(sessions)
    assignments = EventSubjectAssignment.objects.filter(event=event, group__in=groups).select_related('subject')
    shown = set(visible_people(SubjectProfile.objects.filter(event_assignments__event=event)).values_list('pk', flat=True))
    shown.update(session.subject_id for session in sessions)
    result, totals = [], defaultdict(int)
    for group in groups:
        group_phases = [p for p in phases if p.event_group_id == group.id]
        subjects = sorted({a.subject for a in assignments if a.group_id == group.id and a.subject_id in shown}, key=lambda s: s.identifier.lower())
        counts = {p.id: defaultdict(int) for p in group_phases}
        rows = []
        for subject in subjects:
            cells = []
            for phase in group_phases:
                session = by_key.get((subject.id, phase.id))
                if session is None:
                    cell = {'phase_id': phase.id, 'state': 'missing'}
                else:
                    status = statuses[session.id]
                    cell = {'phase_id': phase.id, 'state': status['state'], 'session_id': session.id,
                            'date': timezone.localtime(session.start_datetime).strftime('%Y-%m-%d'),
                            'pages_complete': status['pages_complete'], 'pages_total': status['pages_total'],
                            'recordings': status['recordings'], 'documents_open': status['documents_open'],
                            'trigger_check': status['trigger_check']}
                counts[phase.id][cell['state']] += 1
                totals[cell['state']] += 1
                cells.append(cell)
            rows.append({'subject_id': subject.id, 'identifier': subject.identifier, 'cells': cells})
        result.append({
            'id': group.id, 'name': group.name,
            'phases': [{'id': p.id, 'order': p.order, 'page_group_id': p.page_group_id, 'name': p.page_group.name,
                        'counts': dict(counts[p.id])} for p in group_phases],
            'subjects': rows,
        })
    totals['planned'] = sum(totals[state] for state in ('missing', 'empty', 'started', 'complete'))
    return {'groups': result, 'totals': dict(totals)}


def progress_rows(data):
    for group in data['groups']:
        phases = {p['id']: p for p in group['phases']}
        for subject in group['subjects']:
            for cell in subject['cells']:
                phase = phases[cell['phase_id']]
                yield [group['name'], subject['identifier'], phase['order'], phase['name'], cell['state'],
                       cell.get('session_id', ''), cell.get('date', ''),
                       f"{cell['pages_complete']}/{cell['pages_total']}" if 'pages_total' in cell else '',
                       cell.get('recordings', ''), cell.get('documents_open', ''), cell.get('trigger_check') or '']


PROGRESS_HEADER = ['group', 'subject', 'phase_order', 'phase', 'state', 'session_id', 'date', 'pages_complete',
                   'recordings', 'documents_open', 'trigger_check']


def question_stats(sessions, condition=None, subject_forms=True):
    sessions = list(sessions)
    export = SessionExport(sessions)
    answers = condition_answers(sessions, *condition) if condition else None
    values = defaultdict(lambda: defaultdict(list))
    columns = {}
    for row in export.long_rows:
        first = row['group'] if answers is None else answers.get(row['session_id'], '')
        column = (first, row['phase_order'], row['page_group'])
        columns[column] = True
        values[(row['form'], row['question'])][column].append(row['value'])
    ordered_columns = sorted(columns, key=lambda c: (c[0] == '' if answers is not None else False, c[0].lower(),
                                                     c[1], c[2].lower()))
    questions = []
    for key, meta in export.question_meta.items():
        if key not in values:
            continue
        form, question = key
        data_type, choices = meta.get('data_type'), meta.get('choices') or []
        cells = []
        for column in ordered_columns:
            given = values[key].get(column)
            if given:
                cells.append({**_column_key(column, answers is not None), **stats.summarize(data_type, given, choices)})
        everything = [v for column_values in values[key].values() for v in column_values]
        questions.append({'form': form, 'question': question, 'data_type': data_type, 'choices': choices,
                          'cells': cells, 'total': stats.summarize(data_type, everything, choices)})
    grouped_by = None
    if condition:
        definition = MetaDataDefinition.objects.filter(pk=condition[0]).first()
        grouped_by = {'id': condition[0], 'source': condition[1], 'name': definition.name if definition else '',
                      'data_type': definition.expected_data_type if definition else '',
                      'answers': len(set(answers.values())), 'without_answer': len(sessions) - len(answers)}
    return {'columns': [_column_key(c, answers is not None) for c in ordered_columns], 'questions': questions,
            'sessions': len(export.wide_rows), 'grouped_by': grouped_by,
            'condition_questions': condition_questions(sessions, subject_forms)}


CONDITION_SOURCES = ('subject', 'session')
CONDITION_TYPES = ('BOOLEAN', 'CHOICE', 'MULTI_CHOICE', 'SCALE', 'STRING', 'INTEGER')


def _condition_targets(sessions, source):
    if source == 'subject':
        return ContentType.objects.get_for_model(SubjectProfile), {s.subject_id for s in sessions}
    return ContentType.objects.get_for_model(Session), {s.id for s in sessions}


def condition_questions(sessions, subject_forms=True):
    found = []
    for source in CONDITION_SOURCES:
        if source == 'subject' and not subject_forms:
            continue
        content_type, ids = _condition_targets(sessions, source)
        definition_ids = set(MetaDataValue.objects.filter(instance__content_type=content_type,
                                                          instance__object_id__in=ids)
                             .values_list('definition_id', flat=True))
        for definition in (MetaDataDefinition.objects.filter(id__in=definition_ids,
                                                             expected_data_type__in=CONDITION_TYPES)
                           .order_by('name', 'id')):
            found.append({'id': definition.id, 'name': definition.name, 'data_type': definition.expected_data_type,
                          'source': source})
    return found


def condition_answers(sessions, definition_id, source):
    content_type, ids = _condition_targets(sessions, source)
    answers = {}
    for object_id, value in (MetaDataValue.objects.filter(instance__content_type=content_type,
                                                          instance__object_id__in=ids, definition_id=definition_id)
                             .order_by('instance__created_at', 'instance_id')
                             .values_list('instance__object_id', 'value')):
        text = _answer_text(value)
        if text not in (None, ''):
            answers[object_id] = str(text)
    key = (lambda s: s.subject_id) if source == 'subject' else (lambda s: s.id)
    return {s.id: answers[key(s)] for s in sessions if key(s) in answers}


QUESTION_HEADER = ['form', 'question', 'data_type', 'group', 'phase_order', 'phase', 'n', 'mean', 'sd', 'median',
                   'min', 'max', 'distribution', 'condition']


def _distribution(summary):
    if summary['kind'] == 'categories':
        return '; '.join(f"{option}={count}" for option, count in summary['counts'].items())
    if summary['kind'] == 'ranking':
        return '; '.join(f"{option}={rank}" for option, rank in summary['ranks'].items() if rank is not None)
    return ''


def question_rows(data):
    grouped = bool(data.get('grouped_by'))
    for item in data['questions']:
        for cell in item['cells'] + [{'group': '(all)', 'phase_order': '', 'phase': '', **item['total']}]:
            condition = cell.get('condition')
            if condition is None or not grouped:
                condition = ''
            elif condition == '':
                condition = '(no answer)'
            yield [item['form'], item['question'], item['data_type'], cell['group'], cell['phase_order'], cell['phase'],
                   cell.get('n', ''), cell.get('mean', ''), cell.get('sd', ''), cell.get('median', ''),
                   cell.get('min', ''), cell.get('max', ''), _distribution(cell), condition]


def _xdf_recordings(session):
    return [recording for recording in session.recordings.all() if has_signal(recording)]


def _numeric_streams(meta):
    return [s for s in meta.get('streams') or [] if s.get('channel_format') != 'string' and s.get('id') is not None]


def measure_name(measure='mean', band='alpha', relative=True):
    return 'mean' if measure not in ('band', 'bands') else f"{band}_{'rel' if relative else 'abs'}"


def band_column(key):
    return f"band_{key}"


def _segment_values(recording, meta, stream, channel, events, measure, band, relative, bands=None, exclude=None):
    path = signal_path(recording)
    cache_dir = getattr(settings, 'ANALYSIS_CACHE_DIR', None)
    if measure in ('band', 'bands'):
        result = cached_band_power(cache_dir, path, meta, stream['id'], channels=[channel], events=events, bands=bands,
                                   exclude=exclude)
        keys = [entry['key'] for entry in result['bands']]
        position = keys.index(band)
        key = 'relative' if relative else 'absolute'
        values = []
        for segment in result['segments']:
            powers = segment[key][0] or [None] * len(keys)
            values.append((segment, powers[position], dict(zip(keys, powers)) if measure == 'bands' else None))
        return values, result['missing_samples']
    params = {'v': SEGMENTS_VERSION, 'stream': stream['id'], 'channel': channel, 'events': events_key(events),
              'meta': meta_key(meta)}
    if exclude:
        params['exclude'] = [exclude['text'].casefold(), float(exclude['buffer'])]
    overview = cached(cache_dir, 'segments', path, params,
                      lambda: stream_overview(path, meta, stream['id'], channels=[channel], buckets=20, events=events,
                                              exclude=exclude))
    return ([(segment, segment['mean'][0] if segment['mean'] else None, None) for segment in overview['segments']],
            overview['missing_samples'])


_STIMULUS_START = re.compile(r'(?:^|\]\s*)Start:\s*(.+?)\s*$')


def stimulus_questions():
    stimulus_ct = ContentType.objects.get_for_model(Stimulus)
    ids = set(MetaDataValue.objects.filter(instance__content_type=stimulus_ct).values_list('definition_id', flat=True))
    return [{'id': d.id, 'name': d.name, 'data_type': d.expected_data_type}
            for d in MetaDataDefinition.objects.filter(id__in=ids).order_by('name', 'id')]


def _answer_text(value):
    if isinstance(value, str) and value.startswith('['):
        try:
            items = json.loads(value)
        except ValueError:
            return value
        if isinstance(items, list):
            return ', '.join(str(item) for item in items)
    return value


def stimulus_conditions(definition_id):
    stimulus_ct = ContentType.objects.get_for_model(Stimulus)
    answers = {}
    for object_id, value in (MetaDataValue.objects.filter(instance__content_type=stimulus_ct, definition_id=definition_id)
                             .order_by('instance__created_at', 'instance_id').values_list('instance__object_id', 'value')):
        answers[object_id] = _answer_text(value)
    names, codes = defaultdict(set), defaultdict(set)
    for stimulus in Stimulus.objects.values('id', 'name', 'trigger_code'):
        answer = answers.get(stimulus['id'])
        names[stimulus['name'].casefold()].add(answer)
        if stimulus['trigger_code']:
            codes[str(stimulus['trigger_code']).strip()].add(answer)
    return tuple({key: next(iter(given)) for key, given in found.items() if len(given) == 1 and None not in given}
                 for found in (names, codes))


def condition_of(label, marker, by_name, by_code):
    text = str(label or '').strip()
    match = _STIMULUS_START.search(text)
    for name in ((match.group(1),) if match else ()) + (text,):
        if name and name.casefold() in by_name:
            return by_name[name.casefold()]
    if marker is not None and str(marker).strip() in by_code:
        return by_code[str(marker).strip()]
    return None


def biosignal_segments(sessions, stream_type, channel=0, measure='mean', band='alpha', relative=True,
                       condition_question=None, bands=None, exclude=None):
    conditions = stimulus_conditions(condition_question) if condition_question else None
    available, rows, warnings = {}, [], []
    stream_type = str(stream_type or '').strip()
    measure = measure if measure in ('band', 'bands') else 'mean'
    excluded_s = 0.0
    known = [entry['key'] for entry in bands] if bands else list(BAND_KEYS)
    if band not in known:
        band = 'alpha' if 'alpha' in known else known[0]
    files = 0
    for session in sessions:
        recordings = _xdf_recordings(session)
        if not recordings:
            continue
        events = lsl_events(session.id)

        def warn(text, who=session.subject.identifier):
            warnings.append(f'{who}: {translate(text)}')

        for recording in recordings:
            meta = current_metadata(recording)
            for stream in _numeric_streams(meta):
                entry = available.setdefault(str(stream.get('type') or ''), {'type': stream.get('type') or '',
                                                                             'channels': stream.get('channels') or [],
                                                                             'files': 0, 'srate': 0.0})
                entry['files'] += 1
                entry['srate'] = max(entry['srate'], float(stream.get('nominal_srate') or 0.0))
            if not stream_type:
                continue
            fitting = [s for s in _numeric_streams(meta) if str(s.get('type') or '').casefold() == stream_type.casefold()]
            if not fitting:
                continue
            if files >= MAX_BIOSIGNAL_FILES:
                warnings.append(translate(f"only the first {MAX_BIOSIGNAL_FILES} files were evaluated"))
                continue
            stream = fitting[0]
            if len(fitting) > 1:
                unused = ', '.join(str(s.get('name') or s.get('id')) for s in fitting[1:])
                warn(f"the file holds {len(fitting)} streams of this type; {stream.get('name')} was evaluated, not {unused}")
            if channel >= int(stream.get('channel_count') or 0):
                warn(f"{stream.get('name')} has no channel {channel + 1}")
                continue
            files += 1
            if any(s.get('markers_truncated') for s in meta['streams']):
                warn(f"only the first {MAX_MARKERS} markers of the file are used")
            try:
                values, missing = _segment_values(recording, meta, stream, channel, events, measure, band, relative, bands,
                                         exclude)
            except BandPowerError as exc:
                if exc.code == 'NUMPY_MISSING':
                    raise
                warn(str(exc))
                continue
            except (XdfError, OSError, ValueError) as exc:
                warn(str(exc))
                continue
            if missing:
                warn(f"{missing} values of the file could not be read (damaged file)")
            for segment, value, powers in values:
                excluded_s += segment.get('excluded_s') or 0.0
                label = segment['label'] or (f"Marker {segment['marker']}" if segment['marker'] is not None else '')
                condition = condition_of(segment['label'], segment['marker'], *conditions) if conditions else None
                rows.append({
                    'condition': condition if condition is not None else '',
                    'session_id': session.id, 'subject': session.subject.identifier,
                    'group': session.phase.event_group.name, 'phase_order': session.phase.order,
                    'phase': session.phase.page_group.name, 'file': recording.file.name.rsplit('/', 1)[-1],
                    'stream': stream.get('name') or '', 'segment': segment['index'], 'marker': segment['marker'], 'label': label,
                    'start_s': segment['start_s'], 'end_s': segment['end_s'], 'samples': segment['samples'],
                    'measure': measure_name(measure, band, relative), 'value': value,
                    **({band_column(key): power for key, power in powers.items()} if powers is not None else {}),
                })
    per_session = defaultdict(list)
    for row in rows:
        if row['value'] is not None:
            if conditions is not None and not row['condition']:
                continue
            key = row['condition'] if conditions is not None else row['label']
            per_session[(key, row['group'], row['phase_order'], row['phase'], row['session_id'])].append(row['value'])
    groups, segment_counts = defaultdict(list), defaultdict(int)
    for (label, group, order, phase, _session), values in per_session.items():
        groups[(label, group, order, phase)].append(sum(values) / len(values))
        segment_counts[(label, group, order, phase)] += len(values)
    summary = [{'label': label, **_phase_key(group, order, phase), **stats.describe(values),
                'segments': segment_counts[(label, group, order, phase)]}
               for (label, group, order, phase), values in groups.items()]
    summary.sort(key=lambda s: (s['label'] == '', s['label'].lower(), s['group'].lower(), s['phase_order']))
    question = MetaDataDefinition.objects.filter(pk=condition_question).values('id', 'name').first() \
        if condition_question else None
    return {'stream_type': stream_type, 'channel': channel, 'measure': measure, 'band': band, 'relative': relative,
            'measure_name': measure_name(measure, band, relative),
            'grouped_by': question, 'stimulus_questions': stimulus_questions(),
            'available': sorted(available.values(), key=lambda a: a['type']),
            'band_columns': [band_column(key) for key in known] if measure == 'bands' else [],
            'excluded': {'text': exclude['text'], 'buffer_s': exclude['buffer'], 'seconds': round(excluded_s, 2)}
            if exclude else None,
            'rows': rows, 'summary': summary, 'files': files, 'warnings': list(dict.fromkeys(warnings))}


BIOSIGNAL_HEADER = ['session_id', 'subject', 'group', 'phase_order', 'phase', 'file', 'stream', 'segment', 'marker',
                    'label', 'condition', 'start_s', 'end_s', 'samples', 'measure', 'value']


def biosignal_header(data):
    return BIOSIGNAL_HEADER + list(data.get('band_columns') or [])


def biosignal_rows(data):
    header = biosignal_header(data)
    for row in data['rows']:
        yield [row[key] if row.get(key) is not None else '' for key in header]


def study_sessions(params):
    sessions = filter_sessions(params)
    ids = [s.id for s in sessions]
    prefetched = {s.id: s for s in Session.objects.filter(id__in=ids).prefetch_related('recordings')
                  .select_related('subject', 'phase__event_group__event', 'phase__page_group')}
    return [prefetched[s.id] for s in sessions if s.id in prefetched]
