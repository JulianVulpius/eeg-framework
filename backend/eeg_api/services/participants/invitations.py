import ipaddress
import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from eeg_api.models import Invitation, SystemSettings, UserProfile
from eeg_api.query_params import parse_id
from eeg_api.services.coded_error import CodedError
from eeg_api.services.sessions.session_blueprint import generate_blueprint
from eeg_api.services.sessions.session_progress import entry_done, page_progress
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.sessions.snapshots import is_for_team, placed_pages

ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
LENGTH = 10
DAYS = (1, 90)
DEFAULT_DAYS = 14
ACCOUNT = 'einladung'


class InvitationError(CodedError):
    pass


def plain(code):
    return ''.join(char for char in str(code or '').upper() if char.isalnum())


def new_code():
    return ''.join(secrets.choice(ALPHABET) for _ in range(LENGTH))


def shown(code):
    return f'{code[:5]}-{code[5:]}'


def account():
    User = get_user_model()
    user = User.objects.filter(profile__technical=True).order_by('pk').first()
    if user is not None:
        return user
    name, number = ACCOUNT, 2
    while User.objects.filter(username__iexact=name).exists():
        name, number = f'{ACCOUNT}-{number}', number + 1
    with transaction.atomic():
        user = User.objects.create_user(username=name, password=None)
        UserProfile.objects.update_or_create(user=user, defaults={'technical': True})
    return User.objects.get(pk=user.pk)


def is_done(session):
    return entry_done(session, generate_blueprint(session, 'SUBJECT')['pages'])


def has_questions(session):
    return bool(generate_blueprint(session, 'SUBJECT')['pages'])


def checked_days(data):
    days = parse_id(data.get('days', DEFAULT_DAYS))
    low, high = DAYS
    if days is None or not low <= days <= high:
        raise ValidationError({'days': [f'Allowed: {low}-{high}.']})
    return days


def links_of(sessions, data):
    links = {}
    invitations = {row.session_id: row for row in Invitation.objects.filter(session__in=sessions)}
    for session in sessions:
        invitation = invitations.get(session.pk)
        if invitation is not None:
            links[session.pk] = {
                'created_at': invitation.created_at, 'valid_until': invitation.valid_until,
                'opened_at': invitation.first_used_at, 'ended': invitation.valid_until <= timezone.now(),
                'done': entry_done(session, page_progress(session, subject_pages(session), data[session.pk])),
            }
    return links


def subject_pages(session):
    return [{**page, 'components': [{**comp, 'repeat': repeat} for comp, repeat in placed]}
            for page, placed in placed_pages(ensure_snapshot(session)) if placed and not is_for_team(page)]


def keep_or_issue(session, user, days=DEFAULT_DAYS):
    current = valid(Invitation.objects.filter(session=session)).first()
    if current is None:
        return issue(session, user, days), False
    until = timezone.now() + timedelta(days=days)
    if until > current.valid_until:
        current.valid_until = until
        current.save(update_fields=['valid_until'])
    return current, True


def issue(session, user, days=DEFAULT_DAYS):
    if not has_questions(session):
        raise InvitationError('INVITATION_EMPTY', 'This appointment has no page for the subject to fill in.')
    until = timezone.now() + timedelta(days=days)
    code = new_code()
    with transaction.atomic():
        invitation, _created = Invitation.objects.update_or_create(
            session=session, defaults={'code': code, 'valid_until': until, 'created_by': user, 'first_used_at': None})
        if not session.subject_entry:
            session.subject_entry = True
            session.save(update_fields=['subject_entry', 'changed_at'])
    return invitation


def valid(queryset=None):
    queryset = Invitation.objects.all() if queryset is None else queryset
    return queryset.filter(valid_until__gt=timezone.now())


def redeem(code):
    code = plain(code)
    invitation = Invitation.objects.filter(code=code).select_related('session').first() if len(code) == LENGTH else None
    if invitation is None:
        raise InvitationError('INVITATION_UNKNOWN', 'This code is not known. Please check it.')
    if invitation.valid_until <= timezone.now():
        raise InvitationError('INVITATION_ENDED', 'This invitation has expired. Please ask the study team for a new one.')
    if is_done(invitation.session):
        raise InvitationError('INVITATION_DONE', 'This questionnaire has already been completed. Thank you!')
    if invitation.first_used_at is None:
        invitation.first_used_at = timezone.now()
        invitation.save(update_fields=['first_used_at'])
    return invitation


def only_in_lab_network():
    host = urlsplit(next(iter(bases()), '')).hostname or ''
    try:
        return ipaddress.ip_address(host).is_private
    except ValueError:
        return '.' not in host or host.endswith(('.local', '.lan', '.internal'))


def bases():
    system = SystemSettings.load()
    if system.invitation_address:
        return [system.invitation_address]
    if settings.EEG_PUBLIC_URL:
        return [settings.EEG_PUBLIC_URL]
    if settings.EEG_SERVER and not settings.EEG_PARTICIPANT_OPEN and system.participant_entrance and system.entrance_address:
        return [system.entrance_address]
    port = settings.EEG_PARTICIPANT_PORT if settings.EEG_PARTICIPANT_OPEN else settings.EEG_APP_PORT
    return [f'http://{address}:{port}' for address in settings.EEG_LAN_ADDRESSES]


def addresses(code):
    return [f'{base}/join/{shown(code)}' for base in bases()]


def describe(session):
    invitation = Invitation.objects.filter(session=session).first()
    if invitation is None:
        return {'exists': False, 'done': False, 'reachable': bool(bases())}
    links = addresses(invitation.code)
    return {'exists': True, 'code': shown(invitation.code), 'valid_until': invitation.valid_until,
            'ended': invitation.valid_until <= timezone.now(), 'first_used_at': invitation.first_used_at,
            'done': is_done(session), 'addresses': links, 'reachable': bool(links)}
