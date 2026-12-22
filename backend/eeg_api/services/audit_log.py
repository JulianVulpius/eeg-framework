import logging

from eeg_api.models import AuditLogEntry
from eeg_api.network import client_address

logger = logging.getLogger(__name__)

ACTIONS = [
    'setup', 'login', 'login_failed', 'account_locked', 'password_changed', 'password_reset',
    'user_created', 'user_changed', 'role_created', 'role_changed',
    'subject_account_created', 'subject_account_linked', 'subject_account_unlinked',
    'kiosk_started', 'kiosk_ended', 'view_as_started', 'view_as_ended',
    'deleted', 'export', 'import', 'settings_changed', 'logs_cleaned',
    'create', 'backup_created', 'backup_deleted', 'backup_downloaded', 'restore_ordered', 'restore_cancelled',
    'server_ordered', 'server_order_cancelled', 'server_prepared',
    'help_package_downloaded', 'demo_data',
    'two_factor_on', 'two_factor_off', 'two_factor_reset', 'recovery_code_used', 'recovery_codes_renewed',
    'invitation_created', 'invitation_deleted', 'invitation_used',
    'enrolment_created', 'enrolment_ended', 'registration_received', 'registration_accepted', 'registration_declined',
]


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


def log_action(request, action, target=None, details=None, user=None, label=None,
               target_type=None, target_id=None):
    try:
        actor = user
        if actor is None and request is not None:
            candidate = getattr(request, 'user', None)
            if candidate is not None and candidate.is_authenticated:
                actor = candidate
        entry = AuditLogEntry(
            user=actor if actor is not None and actor.pk else None,
            username=actor.get_username() if actor is not None else '',
            action=action,
            target_type=target_type or (target.__class__.__name__ if target is not None else ''),
            target_id=str(target_id if target_id is not None else
                          (target.pk if target is not None and getattr(target, 'pk', None) is not None else '')),
            target_label=(label if label is not None else target_label(target))[:255],
            details=details or {},
            ip_address=_client_ip(request) if request is not None else None,
        )
        view_as = getattr(actor, '_view_as_role', None) if actor is not None else None
        if view_as is not None:
            entry.details = {**entry.details, 'view_as_role': view_as.name}
        entry.save()
        return entry
    except Exception:
        logger.exception('Could not write the audit log entry %s', action)
        return None
