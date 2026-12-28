from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.exceptions import APIException

from eeg_api.models import EventGroup, EventGroupPageGroup, EventGroupPageGroupDevice, Invitation, Session
from eeg_api.permissions import can_in_scope, may_edit_session
from eeg_api.query_params import parse_id
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.participants import invitations, take_home
from eeg_api.services.sessions.snapshots import snapshot_in_phase

SUBJECT_HEADER = 'X-Session-Subject'


class NotPossible(Exception):

    def __init__(self, reason, **params):
        super().__init__(reason)
        self.answer = {'problem': reason, **params}


class _Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT

    def __init__(self, code, text, **more):
        super().__init__()
        self.detail = {'error_code': code, 'detail': text, **more}


def describe_reassignment(user, session, subject):
    try:
        phase, other = _place_for(user, session, subject)
    except NotPossible as exc:
        return exc.answer
    moved = [row for row in (session, other) if row is not None]
    links = invitations.valid(Invitation.objects.filter(session__in=moved))
    return {
        'problem': None,
        'group': phase.event_group.name if phase.pk != session.phase_id else None,
        'order': phase.order,
        'swap': {'id': other.pk, 'start_datetime': other.start_datetime} if other is not None else None,
        'links_end': links.exists() or any(map(take_home.is_waiting, moved)),
    }


def reassign_session(request, session, subject, expected_subject, expected_swap):
    try:
        with transaction.atomic():
            session = _locked(session.pk, expected_swap)
            phase, other = _place_for(request.user, session, subject)
            if (session.subject_id, other.pk if other else None) != (expected_subject, expected_swap):
                raise _changed_meanwhile()
            former, former_phase = session.subject, session.phase
            if other is not None:
                Session.objects.filter(pk=other.pk).update(subject_id=-other.pk)
            _give(request, session, former, subject, phase)
            if other is not None:
                _give(request, other, subject, former, former_phase)
    except (IntegrityError, NotPossible) as exc:
        raise _changed_meanwhile() from exc
    return session


def require_shown_subject(request, session):
    session_id, _colon, subject_id = request.headers.get(SUBJECT_HEADER, '').partition(':')
    if parse_id(session_id) == session.pk and parse_id(subject_id) != session.subject_id:
        raise _Conflict('SESSION_REASSIGNED', 'This session now belongs to another subject. Your last entries are not saved yet.',
                        subject=session.subject_id, identifier=session.subject.identifier)


def _changed_meanwhile():
    return _Conflict('REASSIGNMENT_OUTDATED', 'Something about these sessions has changed in the meantime. Nothing was assigned. '
                                              'Please look at the list again.')


def _locked(session_id, other_id):
    both = Session.objects.select_for_update().filter(pk__in=[session_id, other_id or session_id]).order_by('pk')
    session = next((row for row in both if row.pk == session_id), None)
    if session is None:
        raise _changed_meanwhile()
    return session


def _place_for(user, session, subject):
    if subject.pk == session.subject_id:
        raise NotPossible('same')
    groups = EventGroup.objects.filter(event=session.event_id, subjects__subject=subject).distinct()
    if not groups:
        raise NotPossible('no_group')
    phases = EventGroupPageGroup.objects.filter(event_group__in=groups, page_group=session.page_group_id)
    if not phases:
        raise NotPossible('no_appointment', group=', '.join(group.name for group in groups))
    phase = min(phases.select_related('event_group'), key=lambda place: (place.pk != session.phase_id, place.pk))
    other = Session.objects.filter(subject=subject, phase=phase).select_related('subject', 'phase__event_group').first()
    scope = (session.event_id, phase.event_group_id)
    if not (may_edit_session(user, other) if other is not None else can_in_scope(user, 'sessions', 'edit', scope)):
        raise NotPossible('no_right')
    return phase, other


def _give(request, session, former, subject, phase):
    if phase.pk != session.phase_id:
        _move_to(session, phase)
    session.subject = subject
    session.take_home = take_home.kept_for(session.take_home, former)
    session.save(update_fields=['subject', 'phase', 'snapshot', 'take_home', 'changed_at'])
    Invitation.objects.filter(session=session).delete()
    log_action(request, 'session_reassigned', target=session, details={'from': former.identifier, 'to': subject.identifier})


def _move_to(session, phase):
    plan = {entry.device_from_pool.device_model_id: entry
            for entry in EventGroupPageGroupDevice.objects.filter(phase=phase).select_related('device_from_pool')}
    for setup in session.device_instances.all():
        setup.phase_config = plan.get(setup.device_model_id)
        setup.save(update_fields=['phase_config', 'changed_at'])
    session.snapshot = snapshot_in_phase(session.snapshot, phase)
    session.phase = phase
