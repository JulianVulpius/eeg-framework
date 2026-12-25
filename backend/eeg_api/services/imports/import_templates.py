from collections import defaultdict
from types import SimpleNamespace

from django.utils import timezone

from eeg_api.models import EventGroupPageGroup, EventSubjectAssignment, Session
from eeg_api.permissions import can_in_scope, visible_subjects
from eeg_api.query_params import parse_id
from eeg_api.services.exports.bids_writer import bids_label
from eeg_api.services.forms.form_columns import named_columns
from eeg_api.services.forms.table_forms import NAME_FIELDS, column_names, session_form, table_form, table_of, table_rows
from eeg_api.services.imports.import_answers import is_ticked
from eeg_api.services.imports.import_forms import SESSION_COLUMNS
from eeg_api.services.imports.import_result import ImportOptionError, chosen_study
from eeg_api.services.sessions.session_selection import visible_rows
from eeg_api.services.sessions.snapshots import build_session_snapshot, form_labels

SUBJECT_COLUMNS = ['identifier', 'gender', 'birthday', 'firstname', 'lastname', 'study', 'group']


def subjects_template(options, user):
    return 'import_subjects.csv', SUBJECT_COLUMNS, []


def answers_template(options, user):
    study = chosen_study(options)
    if study is None:
        raise ImportOptionError('study_required', 'Choose a study.')
    phases = _chosen_phases(study, options)
    sessions = visible_rows(Session.objects.filter(phase__in=phases)).select_related(
        'subject', 'phase__event_group__event', 'phase__page_group').order_by('subject__identifier', 'phase__order')
    head = list(SESSION_COLUMNS)
    if is_ticked(options.get('create_sessions', '')):
        head.append('start')
        keys = _sorted_by_subject([_key(session) for session in sessions] + _planned_keys(study, phases, sessions, user), phases)
    else:
        keys = [_key(session) for session in sessions]
    questions = _question_columns(phases)
    rows = [key[:len(head)] + [''] * len(questions) for key in keys]
    return f"import_answers_{bids_label(study.name, 'study')}.csv", head + questions, rows


def session_forms_template(options, user):
    study = chosen_study(options)
    group = session_form(options.get('group_id'))
    names = column_names(group)
    sessions = Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
    sessions = sessions.filter(phase__event_group__event=study) if study else sessions.none()
    rows = [_key(session)[:len(SESSION_COLUMNS)] + [''] * len(names)
            for session in visible_rows(sessions).order_by('subject__identifier', 'phase__order')]
    return f"import_{bids_label(group.name, 'form')}.csv", SESSION_COLUMNS + names, rows


def table_forms_template(options, user):
    content_type = table_of(options.get('model'))
    group = table_form(content_type, options.get('group_id'))
    names, name_field = column_names(group), NAME_FIELDS[content_type.model]
    rows = [[obj.pk, getattr(obj, name_field)] + [''] * len(names) for obj in table_rows(content_type)]
    return f"import_{content_type.model}_{bids_label(group.name, 'form')}.csv", ['id', name_field] + names, rows


TEMPLATES = {'subjects': subjects_template, 'answers': answers_template, 'session-forms': session_forms_template,
             'table-forms': table_forms_template}


def template(kind, options, user=None):
    if kind not in TEMPLATES:
        raise ImportOptionError('kind_unknown', 'Unknown import.')
    return TEMPLATES[kind](options, user)


def _chosen_phases(study, options):
    phases = EventGroupPageGroup.objects.filter(event_group__event=study).select_related(
        'event_group__event', 'page_group').order_by('event_group__name', 'order')
    if options.get('page_group'):
        phases = phases.filter(page_group_id=_number(options['page_group'], 'page_group_unknown', 'Unknown phase.'))
    if options.get('group'):
        phases = phases.filter(event_group_id=_number(options['group'], 'group_unknown', 'Unknown group.'))
    return list(phases)


def _number(value, code, text):
    pk = parse_id(value)
    if pk is None:
        raise ImportOptionError(code, text)
    return pk


def _question_columns(phases):
    columns = {}
    for phase in phases:
        snapshot = build_session_snapshot(SimpleNamespace(phase=phase, location_id=None, location=None))
        for label, _name, form in form_labels(snapshot).values():
            for name, _definition_id, _option in named_columns(form.get('definitions', [])):
                columns[f'{label} - {name}'] = True
    return list(columns)


def _key(session):
    group = session.phase.event_group
    return [session.id, session.subject.identifier, group.event.name, group.name, session.phase.page_group.name,
            f'{timezone.localtime(session.start_datetime):%Y-%m-%d %H:%M}']


def _planned_keys(study, phases, sessions, user):
    existing = {(session.subject_id, session.phase_id) for session in sessions}
    assignments = EventSubjectAssignment.objects.filter(event=study, group__isnull=False).select_related('subject')
    subjects_of = defaultdict(list)
    for assignment in visible_subjects(assignments, user, prefix='subject__'):
        subjects_of[assignment.group_id].append(assignment.subject)
    return [['', subject.identifier, study.name, phase.event_group.name, phase.page_group.name, '']
            for phase in phases if can_in_scope(user, 'sessions', 'edit', (study.pk, phase.event_group_id))
            for subject in subjects_of[phase.event_group_id] if (subject.pk, phase.pk) not in existing]


def _sorted_by_subject(keys, phases):
    order = {(phase.event_group.name, phase.page_group.name): position for position, phase in enumerate(phases)}
    return sorted(keys, key=lambda key: (key[1].casefold(), order.get((key[3], key[4]), 0)))
