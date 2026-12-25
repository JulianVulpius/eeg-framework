import json
from collections import defaultdict

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from eeg_api.models import (
    EventGroup,
    EventGroupPageGroup,
    EventSubjectAssignment,
    MetaDataDefinition,
    MetaDataValue,
    Session,
    SubjectProfile,
)
from eeg_api.services import stats
from eeg_api.services.export_rows import ExportRows
from eeg_api.services.session_progress import session_statuses
from eeg_api.services.session_selection import filter_sessions, ids_of, visible_people, visible_rows

CONDITION_SOURCES = ('subject', 'session')
CONDITION_TYPES = ('BOOLEAN', 'CHOICE', 'MULTI_CHOICE', 'SCALE', 'STRING', 'INTEGER')
PROGRESS_HEADER = ['group', 'subject', 'phase_order', 'phase', 'state', 'session_id', 'date', 'pages_complete',
                   'recordings', 'documents_open', 'trigger_check']
QUESTION_HEADER = ['form', 'question', 'data_type', 'group', 'phase_order', 'phase', 'n', 'mean', 'sd', 'median',
                   'min', 'max', 'distribution', 'condition']
SHOWN_STATUS = ('pages_complete', 'pages_total', 'recordings', 'documents_open', 'trigger_check')


def progress(event, params):
    return _Progress(event, params).result()


class _Progress:

    def __init__(self, event, params):
        groups = EventGroup.objects.filter(event=event).order_by('name')
        if params.get('group'):
            groups = groups.filter(id__in=ids_of(params['group']))
        self.groups = list(groups)
        phases = EventGroupPageGroup.objects.filter(event_group__in=self.groups).select_related('page_group')
        if params.get('page_group'):
            phases = phases.filter(page_group_id__in=ids_of(params['page_group']))
        self.phases = list(phases.order_by('order', 'id'))
        sessions = list(visible_rows(Session.objects.filter(phase__in=self.phases))
                        .select_related('subject', 'phase__event_group', 'phase__page_group')
                        .prefetch_related('recordings', 'device_instances', 'document_confirmations'))
        self.session_of = {(session.subject_id, session.phase_id): session for session in sessions}
        self.statuses = session_statuses(sessions)
        self.subjects_of = self._subjects_by_group(event, sessions)
        self.totals = defaultdict(int)

    def result(self):
        groups = [self._group(group) for group in self.groups]
        self.totals['planned'] = sum(self.totals[state] for state in ('missing', 'empty', 'started', 'complete'))
        return {'groups': groups, 'totals': dict(self.totals)}

    def _subjects_by_group(self, event, sessions):
        people = visible_people(SubjectProfile.objects.filter(event_assignments__event=event))
        shown = {*people.values_list('pk', flat=True), *(session.subject_id for session in sessions)}
        subjects_of = defaultdict(set)
        for assignment in EventSubjectAssignment.objects.filter(event=event, group__in=self.groups).select_related('subject'):
            if assignment.subject_id in shown:
                subjects_of[assignment.group_id].add(assignment.subject)
        return {pk: sorted(subjects, key=lambda subject: subject.identifier.lower()) for pk, subjects in subjects_of.items()}

    def _group(self, group):
        phases = [phase for phase in self.phases if phase.event_group_id == group.id]
        counts = {phase.id: defaultdict(int) for phase in phases}
        rows = []
        for subject in self.subjects_of.get(group.id, []):
            cells = [self._cell(subject, phase) for phase in phases]
            for cell in cells:
                counts[cell['phase_id']][cell['state']] += 1
                self.totals[cell['state']] += 1
            rows.append({'subject_id': subject.id, 'identifier': subject.identifier, 'cells': cells})
        return {
            'id': group.id, 'name': group.name,
            'phases': [{'id': phase.id, 'order': phase.order, 'page_group_id': phase.page_group_id,
                        'name': phase.page_group.name, 'counts': dict(counts[phase.id])} for phase in phases],
            'subjects': rows,
        }

    def _cell(self, subject, phase):
        session = self.session_of.get((subject.id, phase.id))
        if session is None:
            return {'phase_id': phase.id, 'state': 'missing'}
        status = self.statuses[session.id]
        return {'phase_id': phase.id, 'state': status['state'], 'session_id': session.id,
                'date': timezone.localtime(session.start_datetime).strftime('%Y-%m-%d'),
                **{key: status[key] for key in SHOWN_STATUS}}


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


def question_stats(sessions, condition=None, subject_forms=True):
    sessions = list(sessions)
    export = ExportRows(sessions)
    answers = condition_answers(sessions, *condition) if condition else None
    values, columns = _values_by_column(export.long, answers)
    questions = [_question(form, name, meta, values[(form, name)], columns, by_condition=answers is not None)
                 for (form, name), meta in export.questions.items() if (form, name) in values]
    return {'columns': [_column_key(column, answers is not None) for column in columns], 'questions': questions,
            'sessions': len(export.wide),
            'grouped_by': _grouped_by(condition, answers, len(sessions)) if condition else None,
            'condition_questions': condition_questions(sessions, subject_forms)}


def _values_by_column(rows, answers):
    values, columns = defaultdict(lambda: defaultdict(list)), set()
    for row in rows:
        first = row['group'] if answers is None else answers.get(row['session_id'], '')
        column = (first, row['phase_order'], row['page_group'])
        columns.add(column)
        values[(row['form'], row['question'])][column].append(row['value'])
    without_answer_last = answers is not None
    return values, sorted(columns, key=lambda column: (without_answer_last and column[0] == '', column[0].lower(),
                                                       column[1], column[2].lower()))


def _column_key(column, by_condition):
    first, order, page_group = column
    return {'group': '' if by_condition else first, 'phase_order': order, 'phase': page_group,
            'condition': first if by_condition else None}


def _question(form, name, meta, values, columns, by_condition):
    data_type, choices = meta.get('data_type'), meta.get('choices') or []
    everything = [value for column_values in values.values() for value in column_values]
    return {'form': form, 'question': name, 'data_type': data_type, 'choices': choices,
            'cells': [{**_column_key(column, by_condition), **stats.summarize(data_type, values[column], choices)}
                      for column in columns if values.get(column)],
            'total': stats.summarize(data_type, everything, choices)}


def _grouped_by(condition, answers, session_count):
    definition_id, source = condition
    definition = MetaDataDefinition.objects.filter(pk=definition_id).first()
    return {'id': definition_id, 'source': source, 'name': definition.name if definition else '',
            'data_type': definition.expected_data_type if definition else '',
            'answers': len(set(answers.values())), 'without_answer': session_count - len(answers)}


def _condition_targets(sessions, source):
    if source == 'subject':
        return ContentType.objects.get_for_model(SubjectProfile), {session.subject_id for session in sessions}
    return ContentType.objects.get_for_model(Session), {session.id for session in sessions}


def condition_questions(sessions, subject_forms=True):
    found = []
    for source in CONDITION_SOURCES if subject_forms else ('session',):
        content_type, ids = _condition_targets(sessions, source)
        answered = MetaDataValue.objects.filter(instance__content_type=content_type, instance__object_id__in=ids)
        definitions = MetaDataDefinition.objects.filter(id__in=set(answered.values_list('definition_id', flat=True)),
                                                        expected_data_type__in=CONDITION_TYPES).order_by('name', 'id')
        found += [{'id': definition.id, 'name': definition.name, 'data_type': definition.expected_data_type,
                   'source': source} for definition in definitions]
    return found


def condition_answers(sessions, definition_id, source):
    content_type, ids = _condition_targets(sessions, source)
    given = MetaDataValue.objects.filter(instance__content_type=content_type, instance__object_id__in=ids,
                                         definition_id=definition_id).order_by('instance__created_at', 'instance_id')
    answers = {}
    for object_id, value in given.values_list('instance__object_id', 'value'):
        text = answer_text(value)
        if text not in (None, ''):
            answers[object_id] = str(text)
    target_of = {session.id: session.subject_id if source == 'subject' else session.id for session in sessions}
    return {session_id: answers[target] for session_id, target in target_of.items() if target in answers}


def answer_text(value):
    if isinstance(value, str) and value.startswith('['):
        try:
            items = json.loads(value)
        except ValueError:
            return value
        if isinstance(items, list):
            return ', '.join(str(item) for item in items)
    return value


def question_rows(data):
    for item in data['questions']:
        everything = {'group': '(all)', 'phase_order': '', 'phase': '', **item['total']}
        for cell in [*item['cells'], everything]:
            measured = [cell.get(key, '') for key in ('n', 'mean', 'sd', 'median', 'min', 'max')]
            condition = _condition_name(cell.get('condition')) if data.get('grouped_by') else ''
            yield [item['form'], item['question'], item['data_type'], cell['group'], cell['phase_order'], cell['phase'],
                   *measured, _distribution(cell), condition]


def _condition_name(condition):
    if condition is None:
        return ''
    return condition or '(no answer)'


def _distribution(summary):
    if summary['kind'] == 'categories':
        return '; '.join(f'{option}={count}' for option, count in summary['counts'].items())
    if summary['kind'] == 'ranking':
        return '; '.join(f'{option}={rank}' for option, rank in summary['ranks'].items() if rank is not None)
    return ''


def study_sessions(params):
    sessions = filter_sessions(params)
    ids = [session.id for session in sessions]
    prefetched = {session.id: session for session in Session.objects.filter(id__in=ids).prefetch_related('recordings')
                  .select_related('subject', 'phase__event_group__event', 'phase__page_group')}
    return [prefetched[session.id] for session in sessions if session.id in prefetched]
