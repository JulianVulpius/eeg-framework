import re
from datetime import date, datetime
from functools import cached_property

from django.utils import timezone

from eeg_api.models import EventGroupPageGroup, Session, SubjectProfile
from eeg_api.permissions import (
    _session_scope, can_in_scope, own_row_allowed, practice_filter, visible_sessions, visible_subjects,
)

START, END = r'(?<![^\W_])', r'(?![^\W_])'
RECORDER = re.compile(r'_session(\d+)_(?:.*_)?\d{8}-\d{6}\b')
NUMBERED = re.compile(START + r'(?:termin|t)[\W_]*0*(\d{1,2})' + END)


def _pattern(text):
    parts = re.findall(r'[^\W_]+', str(text or '').casefold())
    return re.compile(START + r'[\W_]*'.join(map(re.escape, parts)) + END) if parts else None


def _telling(identifier):
    plain = re.sub(r'[\W_]+', '', identifier)
    return len(plain) >= (4 if plain.isdigit() else 3)


def _longest(spans):
    return {key: span for key, span in spans.items()
            if not any(other != span and other[0] <= span[0] and span[1] <= other[1] for other in spans.values())}


def _named(patterns, text):
    found = {}
    for key, pattern in patterns.items():
        hit = pattern.search(text) if pattern else None
        if hit:
            found[key] = hit.span()
    return _longest(found)


def day_of(value):
    text = str(value or '')
    try:
        if len(text) == 10:
            return date.fromisoformat(text)
        moment = datetime.fromisoformat(text)
        return timezone.localtime(moment).date() if timezone.is_aware(moment) else moment.date()
    except (ValueError, OverflowError):
        return None


class RecordingMatcher:

    def __init__(self, user):
        self.user, self.scopes = user, {}

    @cached_property
    def sessions(self):
        found = {}
        for session in practice_filter(visible_sessions(
                Session.objects.select_related('subject').prefetch_related('phase__event_group__event', 'phase__page_group'),
                self.user), self.user,
                field='phase__event_group__event__is_practice', owner='phase__event_group__event__created_by'):
            found.setdefault(session.subject_id, []).append(session)
        return found

    @cached_property
    def identifiers(self):
        return dict(visible_subjects(SubjectProfile.objects.all(), self.user).values_list('id', 'identifier'))

    @cached_property
    def subjects(self):
        return {pk: _pattern(identifier) for pk, identifier in self.identifiers.items()}

    @cached_property
    def phases(self):
        events = {session.phase.event_group.event_id for sessions in self.sessions.values() for session in sessions}
        return {name: _pattern(name) for name in EventGroupPageGroup.objects.filter(
            event_group__event_id__in=events).values_list('page_group__name', flat=True).distinct()}

    def identifier_of(self, session_id):
        return next((session.subject.identifier for sessions in self.sessions.values() for session in sessions
                     if session.pk == session_id), '')

    def _may_edit(self, session):
        scope = _session_scope(session)
        if scope not in self.scopes:
            self.scopes[scope] = can_in_scope(self.user, 'sessions', 'edit', scope)
        return self.scopes[scope] and own_row_allowed(self.user, session, 'edit')

    def _session(self, subject, span, text, day):
        options = [session for session in self.sessions.get(subject, []) if self._may_edit(session)]
        recorder = RECORDER.search(text)
        if recorder:
            return next((session for session in options if session.pk == int(recorder.group(1))), None)
        rest = f'{text[:span[0]]} {text[span[1]:]}'
        names, number = _named(self.phases, rest), NUMBERED.search(rest)
        same_day = [session for session in options if day and timezone.localtime(session.start_datetime).date() == day]
        if names:
            options = [session for session in options if session.phase.page_group.name in names]
        elif number:
            options = [session for session in options if session.phase.order == int(number.group(1))]
        else:
            options = same_day
        if len(options) > 1:
            options = [session for session in options if session in same_day]
        return options[0] if len(options) == 1 else None

    def match(self, name, day=None):
        text = str(name or '').rsplit('.', 1)[0].casefold()
        found = _named(self.subjects, text)
        session = self._session(*next(iter(found.items())), text, day) if len(found) == 1 else None
        return {'session': session.pk if session else None,
                'named': sorted(self.identifiers[pk] for pk in found if _telling(self.identifiers[pk]))}
