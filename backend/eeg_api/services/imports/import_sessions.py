from collections import defaultdict
from datetime import datetime, time

from django.utils import timezone

from eeg_api.models import EventGroupPageGroup, EventSubjectAssignment, Session, SubjectProfile
from eeg_api.permissions import can_in_scope, may_edit_session, own_row_allowed
from eeg_api.query_params import parse_id
from eeg_api.same_text import fold
from eeg_api.services.exports.bids_writer import bids_label
from eeg_api.services.imports.import_csv import parse_date, strip_prefix
from eeg_api.services.imports.import_result import RowProblem, same_name


class SessionTarget:

    def __init__(self, subject, phase, session=None, start=None):
        self.subject = subject
        self.phase = phase
        self.session = session
        self.start = start

    @classmethod
    def existing(cls, session):
        return cls(session.subject, session.phase, session=session)

    @property
    def is_new(self):
        return self.session is None

    @property
    def key(self):
        return ('new', self.subject.pk, self.phase.pk) if self.is_new else ('session', self.session.pk)

    @property
    def label(self):
        place = f'{self.phase.page_group.name} ({self.phase.event_group.name})'
        number = '' if self.is_new else f' · #{self.session.id}'
        return f'{self.subject.identifier} · {place}{number}'


class SessionMatcher:

    def __init__(self, user, event=None, page_group=''):
        self.user = user
        self.event = event
        self.page_group = page_group
        self.by_id = {}
        self.by_subject = defaultdict(list)
        for session in self._sessions():
            self.by_id[session.id] = session
            self.by_subject[session.subject_id].append(session)
        self._subjects = None
        self._phases = None

    def find(self, row, allow_create=False):
        number, identifier = row.get('session_id'), row.get('subject')
        if number.isdecimal():
            return SessionTarget.existing(self._session_by_number(number, identifier))
        if not identifier:
            raise RowProblem('row_no_key', 'no session_id and no subject in this row')
        subject = self.subject(identifier)
        if subject is None:
            raise RowProblem('subject_unknown', f"unknown subject '{identifier}'", subject=identifier)
        appointment = row.get('page_group') or self.page_group
        bids_name = strip_prefix(number, 'ses-') if number else ''
        if not bids_name and not appointment:
            raise RowProblem('phase_missing', 'the phase (column page_group) is missing')
        found = [session for session in self.by_subject.get(subject.pk, [])
                 if _named(session.phase, appointment, bids_name) and _in_group_and_study(session.phase, row)]
        if len(found) == 1:
            return SessionTarget.existing(self._allowed(found[0]))
        if len(found) > 1:
            raise RowProblem('session_ambiguous', f'{len(found)} sessions fit, add the column group', n=len(found))
        if allow_create and not bids_name:
            return self._new_session(subject, appointment, row)
        name = appointment or bids_name
        raise RowProblem('session_not_found', f'no session for {subject.identifier} / {name}',
                         subject=subject.identifier, phase=name)

    def subject(self, value):
        given = str(value or '').strip()
        text = strip_prefix(given, 'sub-')
        if not text:
            return None
        if self._subjects is None:
            self._subjects = defaultdict(list)
            for subject in SubjectProfile.objects.all().only('id', 'identifier'):
                name = subject.identifier
                for key in (_exact_key(name), fold(name), _bids_key(bids_label(name, ''))):
                    self._subjects[key].append(subject)
        names = (_exact_key(given), _exact_key(text), fold(given), fold(text), _bids_key(text))
        found = next((self._subjects[name] for name in names if name in self._subjects), [None])
        if len(found) > 1:
            raise RowProblem('subject_ambiguous', f"'{given}' fits {len(found)} subjects", subject=given, n=len(found))
        return found[0]

    def _sessions(self):
        sessions = Session.objects.select_related('subject', 'phase__event_group__event', 'phase__page_group')
        return sessions if self.event is None else sessions.filter(phase__event_group__event=self.event)

    def _all_phases(self):
        if self._phases is None:
            phases = EventGroupPageGroup.objects.select_related('event_group__event', 'page_group')
            self._phases = list(phases if self.event is None else phases.filter(event_group__event=self.event))
        return self._phases

    def _allowed(self, session):
        if not may_edit_session(self.user, session):
            raise RowProblem('no_right_session', 'no right to change sessions of this study/group')
        return session

    def _session_by_number(self, number, identifier):
        session = self.by_id.get(parse_id(number))
        if session is None:
            where = f" in study '{self.event.name}'" if self.event else ''
            raise RowProblem('session_unknown', f'session {number} does not exist{where}', id=number)
        self._allowed(session)
        if identifier:
            subject = self.subject(identifier)
            if subject is None or subject.pk != session.subject_id:
                owner = session.subject.identifier
                raise RowProblem('session_subject_mismatch', f'session {number} belongs to {owner}, not {identifier}',
                                 id=number, owner=owner, subject=identifier)
        return session

    def _new_session(self, subject, appointment, row):
        phase = self._phase_for(subject, appointment, row)
        group = phase.event_group
        if not EventSubjectAssignment.objects.filter(event_id=group.event_id, subject=subject, group=group).exists():
            raise RowProblem('not_assigned', f"{subject.identifier} is not assigned to group '{group.name}'",
                             subject=subject.identifier, group=group.name)
        if not can_in_scope(self.user, 'sessions', 'edit', (group.event_id, group.pk)):
            raise RowProblem('no_right_create', 'no right to create sessions in this study/group')
        if not own_row_allowed(self.user, subject, 'view'):
            raise RowProblem('no_right_row', 'no right to change this row')
        try:
            start = moment_of(row.get('start'))
        except ValueError as exc:
            raise RowProblem('start_invalid', f'start: {exc}', value=row.get('start'))
        return SessionTarget(subject, phase, start=start)

    def _phase_for(self, subject, appointment, row):
        phases = [phase for phase in self._all_phases()
                  if same_name(phase.page_group.name, appointment) and _in_group_and_study(phase, row)]
        if not phases:
            known = [] if self.event is None else sorted({phase.page_group.name for phase in self._all_phases()})
            raise RowProblem('phase_unknown' if known else 'phase_not_found', f"phase '{appointment}' not found",
                             phase=appointment, known=', '.join(known))
        if len(phases) > 1:
            phases = _of_own_groups(subject, phases) or phases
        if len(phases) > 1:
            raise RowProblem('phase_ambiguous', f"phase '{appointment}' exists in {len(phases)} groups/studies, "
                             'add group (and study)', phase=appointment, n=len(phases))
        return phases[0]


def _exact_key(identifier):
    return f'exact:{identifier}'


def _bids_key(label):
    return 'bids:' + fold(label)


def _named(phase, appointment, bids_name):
    if not bids_name:
        return same_name(phase.page_group.name, appointment)
    label = bids_label(phase.page_group.name, '')
    return bids_name.casefold() in (label.casefold(), f'{label}{phase.pk}'.casefold())


def _in_group_and_study(phase, row):
    group, study = row.get('group'), row.get('study')
    return ((not group or same_name(phase.event_group.name, group))
            and (not study or same_name(phase.event_group.event.name, study)))


def _of_own_groups(subject, phases):
    own_groups = set(EventSubjectAssignment.objects.filter(
        subject=subject, group__in=[phase.event_group_id for phase in phases]).values_list('group_id', flat=True))
    return [phase for phase in phases if phase.event_group_id in own_groups]


def moment_of(value):
    text = str(value or '').strip()
    if not text:
        return timezone.now()
    day_text, _, clock_text = text.replace('T', ' ').partition(' ')
    day = parse_date(day_text or text, allow_future=True)
    return timezone.make_aware(datetime.combine(day, _clock_of(clock_text)))


def _clock_of(text):
    clock = text.split(' ')[0]
    if not clock:
        return time(0, 0)
    try:
        hour, minute = [int(part) for part in f'{clock}:0'.split(':')[:2]]
        return time(hour, minute)
    except ValueError:
        raise ValueError(f"unknown time '{clock}'")
