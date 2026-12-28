import hashlib
import re
import secrets
from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from eeg_api.models import Enrolment, EventGroupPageGroup, EventSubjectAssignment, Registration, Session, SubjectProfile
from eeg_api.same_text import is_taken
from eeg_api.services.participants import invitations
from eeg_api.services.sessions.snapshots import build_session_snapshot, is_for_team

FIELDS = ('firstname', 'lastname', 'birthday', 'gender')
MAX_WAITING = 200
KEEP_DAYS = 30
MAX_TEXT = 20000
FIRST_IDENTIFIER = ('P-', 3)
WAITING, ACCEPTED = Registration.State.WAITING, Registration.State.ACCEPTED


class EnrolmentError(Exception):

    def __init__(self, code, message, field=None):
        super().__init__(message)
        self.code = code
        self.field = field


def create(event, group, days, fields, consent_text):
    return Enrolment.objects.create(
        event=event, group=group, code=invitations.new_code(), fields=[name for name in FIELDS if name in fields],
        consent_text=consent_text, valid_until=timezone.now() + timedelta(days=days))


def valid():
    return Enrolment.objects.filter(valid_until__gt=timezone.now())


def find(code):
    code = invitations.plain(code)
    enrolment = Enrolment.objects.filter(code=code).select_related('event').first() \
        if len(code) == invitations.LENGTH else None
    if enrolment is None:
        raise EnrolmentError('INVITATION_UNKNOWN', 'This code is not known. Please check it.')
    if enrolment.valid_until <= timezone.now():
        raise EnrolmentError('INVITATION_ENDED', 'This invitation has expired. Please ask the study team for a new one.')
    return enrolment


def public(enrolment):
    return {'study': enrolment.event.name, 'fields': enrolment.fields, 'consent_text': enrolment.consent_text}


def _birthday(value):
    try:
        day = date.fromisoformat(str(value or ''))
    except ValueError:
        day = None
    if day is None or not date(1900, 1, 1) <= day <= timezone.localdate():
        raise EnrolmentError('FIELD', 'Please enter a valid date.', 'birthday')
    return day


def _details(enrolment, data):
    details = {}
    for name in enrolment.fields:
        value = data.get(name)
        if name == 'birthday':
            details[name] = _birthday(value)
        elif name == 'gender':
            details[name] = value if value in SubjectProfile.Gender.values else ''
        else:
            text = ' '.join(str(value or '').split())[:150]
            if not text:
                raise EnrolmentError('FIELD', 'Required.', name)
            details[name] = text
    return details


def _hash(token):
    return hashlib.sha256(str(token or '').encode()).hexdigest()


def register(enrolment, data):
    if data.get('consent') is not True:
        raise EnrolmentError('FIELD', 'Taking part needs your consent.', 'consent')
    details = _details(enrolment, data)
    token = secrets.token_urlsafe(24)
    with transaction.atomic():
        Enrolment.objects.filter(pk=enrolment.pk).update(last_number=F('last_number') + 1)
        if enrolment.registrations.filter(state=WAITING).count() >= MAX_WAITING:
            raise EnrolmentError('ENROLMENT_FULL', 'Too many people are waiting right now. Please tell the study team.')
        number = Enrolment.objects.values_list('last_number', flat=True).get(pk=enrolment.pk)
        registration = Registration.objects.create(
            enrolment=enrolment, number=number, token_hash=_hash(token), **details)
    return registration, token


def progress(token):
    row = Registration.objects.filter(token_hash=_hash(token)).select_related(
        'enrolment__event', 'session', 'subject').first()
    if row is None:
        return {'state': 'gone'}
    answer = {'state': row.state, 'number': row.number, 'study': row.enrolment.event.name}
    if row.state == ACCEPTED:
        invitation = invitations.valid().filter(session=row.own_session).first() if row.own_session else None
        answer.update(code=invitations.shown(invitation.code) if invitation else None, identifier=row.subject.identifier)
    return answer


def next_identifier(event):
    prefix, width = FIRST_IDENTIFIER
    used = EventSubjectAssignment.objects.filter(event=event).order_by('-pk')
    for identifier in used.values_list('subject__identifier', flat=True)[:50]:
        match = re.fullmatch(r'(.*?)(\d{1,9})', identifier)
        if match:
            prefix, width = match[1], len(match[2])
            break
    return _next_free(prefix, width)


def _next_free(prefix, width):
    numbers = [int(rest) for rest in (
        identifier[len(prefix):] for identifier in
        SubjectProfile.objects.filter(identifier__istartswith=prefix).values_list('identifier', flat=True))
        if re.fullmatch(r'\d{1,9}', rest)]
    return f'{prefix}{max(numbers, default=0) + 1:0{width}d}'


def next_like(identifier):
    match = re.fullmatch(r'(.*?)(\d{1,9})', identifier)
    return _next_free(match[1], len(match[2])) if match else _next_free(*FIRST_IDENTIFIER)


def following(identifier, count):
    if not identifier:
        return [''] * count
    if count == 1:
        return [identifier]
    match = re.fullmatch(r'(.*?)(\d{1,9})', identifier)
    if match is None:
        raise EnrolmentError('FIELD', 'For several people the identifier must end with a number.', 'identifier')
    return [f'{match[1]}{int(match[2]) + step:0{len(match[2])}d}' for step in range(count)]


def first_appointment(group):
    if group is None:
        return None
    return EventGroupPageGroup.objects.filter(event_group=group).order_by('order', 'pk').first()


def _open_first_appointment(subject, group, user):
    phase = first_appointment(group)
    if phase is None:
        return None
    session = Session(subject=subject, phase=phase, start_datetime=timezone.now())
    session.snapshot = build_session_snapshot(session)
    if all(is_for_team(page) for page in session.snapshot['pages']):
        return None
    session.save()
    invitations.issue(session, user)
    return session


def accept(registration, group, user, identifier=''):
    for _attempt in range(5):
        name = identifier or next_identifier(registration.enrolment.event)
        try:
            with transaction.atomic():
                return _accept(registration, group, user, name)
        except IntegrityError:
            if identifier or not SubjectProfile.objects.filter(identifier=name).exists():
                raise
    raise EnrolmentError('FIELD', 'This identifier is already taken.', 'identifier')


def _accept(registration, group, user, identifier):
    waiting = Registration.objects.filter(pk=registration.pk, state=WAITING)
    if not waiting.update(state=ACCEPTED, accepted_at=timezone.now()):
        raise EnrolmentError('REGISTRATION_GONE', 'Someone from the team has already dealt with this registration.')
    if is_taken(SubjectProfile, 'identifier', identifier):
        raise EnrolmentError('FIELD', 'This identifier is already taken.', 'identifier')
    registration.refresh_from_db()
    details = {name: getattr(registration, name) or None for name in FIELDS}
    subject = SubjectProfile.objects.create(identifier=identifier, **details)
    EventSubjectAssignment.objects.create(event=registration.enrolment.event, subject=subject, group=group)
    registration.subject = subject
    registration.session = _open_first_appointment(subject, group, user)
    registration.firstname = registration.lastname = registration.gender = ''
    registration.birthday = None
    registration.save()
    return registration


def forget_old():
    limit = timezone.now() - timedelta(days=KEEP_DAYS)
    return Registration.objects.filter(state=WAITING, enrolment__valid_until__lt=limit).delete()[0]
