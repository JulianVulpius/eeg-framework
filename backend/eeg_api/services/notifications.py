import logging

from django.conf import settings
from django.core.mail import EmailMessage, get_connection
from django.template.loader import render_to_string
from django.utils.http import urlencode

from eeg_api.mail_backends import message_bytes
from eeg_api.models import MailLogEntry
from eeg_api.services.accounts import display_name, get_profile

logger = logging.getLogger(__name__)

TEMPLATES = ['account_created', 'questionnaire_released', 'password_reset', 'test']
LANGUAGES = ('de', 'en')
STATUS_BY_MODE = {'file': 'saved', 'smtp': 'sent', 'console': 'printed'}


def app_url():
    return settings.EEG_APP_URL.rstrip('/')


def login_url(username=''):
    query = f"?{urlencode({'username': username})}" if username else ''
    return f"{app_url()}/login{query}"


def mail_status():
    mode = settings.EEG_EMAIL_MODE
    return {
        'mode': mode,
        'from_address': settings.DEFAULT_FROM_EMAIL,
        'folder': settings.EMAIL_FILE_PATH if mode == 'file' else '',
        'smtp_host': f'{settings.EMAIL_HOST}:{settings.EMAIL_PORT}' if mode == 'smtp' else '',
        'smtp_user': settings.EMAIL_HOST_USER if mode == 'smtp' else '',
        'app_url': app_url(),
        'app_url_is_local': 'localhost' in app_url() or '127.0.0.1' in app_url(),
        'lan': bool(getattr(settings, 'EEG_LAN', False)),
        'lan_addresses': list(getattr(settings, 'EEG_LAN_ADDRESSES', [])),
    }


def render_mail(template, language, context):
    language = language if language in LANGUAGES else 'de'
    base = f'eeg_api/mail/{language}/{template}'
    subject = ' '.join(render_to_string(f'{base}.subject.txt', context).split())
    body = render_to_string(f'{base}.body.txt', context).replace('\r\n', '\n').strip() + '\n'
    return subject, body


def notify(user, template, context=None, request=None, address=None):
    if template not in TEMPLATES:
        raise ValueError(f'Unknown mail template {template}')
    actor = getattr(request, 'user', None) if request is not None else None
    if actor is not None and not actor.is_authenticated:
        actor = None
    language = get_profile(user).language if user is not None else (
        get_profile(actor).language if actor is not None else 'de')
    to_address = (address or (user.email if user is not None else '') or '').strip()
    ctx = {
        'name': display_name(user) if user is not None else '',
        'username': user.get_username() if user is not None else '',
        'app_url': app_url(),
        'login_url': login_url(user.get_username() if user is not None else ''),
        'my_data_url': f'{app_url()}/my-data',
        'sender': display_name(actor) if actor is not None else '',
        **(context or {}),
    }
    entry = MailLogEntry(recipient=user, to_address=to_address, template=template, language=language,
                         triggered_by=actor)
    try:
        entry.subject, entry.body = render_mail(template, language, ctx)
    except Exception as exc:
        logger.exception('Mail template %s could not be rendered', template)
        entry.status, entry.error = MailLogEntry.Status.FAILED, f'Template error: {exc}'
        entry.save()
        return entry

    mode = settings.EEG_EMAIL_MODE
    if mode == 'off':
        entry.status = MailLogEntry.Status.DISABLED
    elif not to_address:
        entry.status = MailLogEntry.Status.NO_ADDRESS
    else:
        try:
            connection = get_connection(fail_silently=False)
            message = EmailMessage(entry.subject, entry.body, settings.DEFAULT_FROM_EMAIL, [to_address],
                                   connection=connection)
            message.send()
            entry.status = STATUS_BY_MODE.get(mode, MailLogEntry.Status.SENT)
            files = getattr(connection, 'last_files', None)
            if files:
                entry.file_name = files[-1]
        except Exception as exc:
            logger.warning('Mail %s to %s failed: %s', template, to_address, exc)
            entry.status, entry.error = MailLogEntry.Status.FAILED, str(exc)[:2000]
    entry.save()
    return entry


def as_eml(entry):
    message = EmailMessage(entry.subject, entry.body, settings.DEFAULT_FROM_EMAIL,
                           [entry.to_address] if entry.to_address else [])
    return message_bytes(message)


def entry_summary(entry):
    if entry is None:
        return None
    return {'id': entry.id, 'status': entry.status, 'to': entry.to_address, 'error': entry.error}
