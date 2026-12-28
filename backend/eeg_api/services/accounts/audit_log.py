import logging

from eeg_api.models import AuditLogEntry
from eeg_api.network import client_address

logger = logging.getLogger(__name__)

ACTIONS = [
    'setup', 'login', 'login_failed', 'account_locked', 'password_changed', 'password_reset',
    'user_created', 'user_changed', 'role_created', 'role_changed',
    'subject_account_created', 'subject_account_linked', 'subject_account_unlinked',
    'kiosk_started', 'kiosk_ended', 'view_as_started', 'view_as_ended',
    'deleted', 'export', 'import', 'study_copied', 'settings_changed', 'logs_cleaned', 'trash_emptied',
    'create', 'changed', 'backup_created', 'backup_deleted', 'backup_downloaded', 'restore_ordered', 'restore_cancelled',
    'server_ordered', 'server_order_cancelled', 'server_prepared',
    'help_package_downloaded', 'demo_data',
    'two_factor_on', 'two_factor_off', 'two_factor_reset', 'recovery_code_used', 'recovery_codes_renewed',
    'invitation_created', 'invitation_deleted', 'invitation_used', 'session_reassigned',
    'enrolment_created', 'enrolment_ended', 'registration_received', 'registration_accepted', 'registration_declined',
]


RESEARCH_FIELDS = {
    'Session': ('start_datetime', 'location_id', 'notes'),
    'SubjectProfile': ('identifier', 'gender', 'birthday', 'firstname', 'lastname'),
    'DeviceInstance': ('final_channels',),
    'EventSubjectAssignment': ('group_id',),
}
RESEARCH_FORMS = ('session', 'deviceinstance', 'subjectprofile')


def _client_ip(request):
    address = client_address(request)
    return str(address) if address is not None else None


def target_label(obj):
    if obj is None:
        return ''
    if obj.__class__.__name__ == 'SubjectProfile':
        return obj.identifier
    if hasattr(obj, 'get_username'):
        return obj.get_username()
    try:
        return str(obj)[:255]
    except Exception:
        return f'{obj.__class__.__name__} {getattr(obj, "pk", "")}'


def _signed_in(request):
    user = getattr(request, 'user', None)
    return user if user is not None and user.is_authenticated else None


def _first_known(*values):
    return next((str(value) for value in values if value is not None), '')


def log_action(request, action, target=None, details=None, user=None, label=None,
               target_type=None, target_id=None):
    try:
        actor = user if user is not None else _signed_in(request)
        entry = AuditLogEntry(
            user=actor if actor is not None and actor.pk else None,
            username=actor.get_username() if actor is not None else '',
            action=action,
            target_type=target_type or (target.__class__.__name__ if target is not None else ''),
            target_id=_first_known(target_id, getattr(target, 'pk', None)),
            target_label=(label if label is not None else target_label(target))[:255],
            details=details or {},
            ip_address=_client_ip(request) if request is not None else None,
        )
        view_as = getattr(actor, '_view_as_role', None)
        if view_as is not None:
            entry.details = {**entry.details, 'view_as_role': view_as.name}
        entry.save()
        return entry
    except Exception:
        logger.exception('Could not write the audit log entry %s', action)
        return None


def research_values(obj):
    return {field: getattr(obj, field) for field in RESEARCH_FIELDS.get(obj.__class__.__name__, ())}


def log_changed_fields(request, obj, before):
    changed = [field.removesuffix('_id') for field, value in before.items() if value and value != getattr(obj, field)]
    if changed:
        log_action(request, 'changed', target=obj, details={'fields': changed})


def log_changed_answers(request, form, questions):
    if questions and form.content_type.model in RESEARCH_FORMS:
        log_action(request, 'changed', target=form.parent_entity, details={'forms': form.group.name, 'questions': questions})
