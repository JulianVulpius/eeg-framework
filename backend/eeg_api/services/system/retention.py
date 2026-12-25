import logging
import os
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from eeg_api.models import AuditLogEntry, MailLogEntry, SystemSettings
from eeg_api.services.accounts.audit_log import log_action

logger = logging.getLogger(__name__)

MIN_DAYS = 30
MAX_DAYS = 3650


def _cutoff(days):
    return timezone.now() - timedelta(days=days) if days else None


def _eml_path(file_name):
    if not file_name or os.path.basename(file_name) != file_name:
        return None
    return Path(settings.EMAIL_FILE_PATH) / file_name


def preview(system=None) -> dict:
    system = system or SystemSettings.load()
    audit_cutoff = _cutoff(system.audit_retention_days)
    mail_cutoff = _cutoff(system.mail_retention_days)
    mail_qs = MailLogEntry.objects.filter(created_at__lt=mail_cutoff) if mail_cutoff else MailLogEntry.objects.none()
    eml_files = 0
    if mail_cutoff:
        for name in mail_qs.exclude(file_name='').values_list('file_name', flat=True):
            path = _eml_path(name)
            if path is not None and path.is_file():
                eml_files += 1
    return {
        'audit_retention_days': system.audit_retention_days,
        'mail_retention_days': system.mail_retention_days,
        'audit_cutoff': audit_cutoff.isoformat() if audit_cutoff else None,
        'mail_cutoff': mail_cutoff.isoformat() if mail_cutoff else None,
        'audit_entries': AuditLogEntry.objects.filter(created_at__lt=audit_cutoff).count() if audit_cutoff else 0,
        'mail_entries': mail_qs.count(),
        'eml_files': eml_files,
        'audit_total': AuditLogEntry.objects.count(),
        'mail_total': MailLogEntry.objects.count(),
        'last_cleanup_at': system.last_cleanup_at.isoformat() if system.last_cleanup_at else None,
    }


def apply(request=None, system=None, source='manual') -> dict:
    system = system or SystemSettings.load()
    result = {'audit_entries': 0, 'mail_entries': 0, 'eml_files': 0, 'eml_errors': 0}
    mail_cutoff = _cutoff(system.mail_retention_days)
    if mail_cutoff:
        old_mail = MailLogEntry.objects.filter(created_at__lt=mail_cutoff)
        for name in old_mail.exclude(file_name='').values_list('file_name', flat=True):
            path = _eml_path(name)
            if path is None or not path.is_file():
                continue
            try:
                path.unlink()
                result['eml_files'] += 1
            except OSError as exc:
                result['eml_errors'] += 1
                logger.warning('Could not delete %s: %s', path, exc)
        result['mail_entries'] = old_mail.delete()[0]
    audit_cutoff = _cutoff(system.audit_retention_days)
    if audit_cutoff:
        result['audit_entries'] = AuditLogEntry.objects.filter(created_at__lt=audit_cutoff).delete()[0]
    system.last_cleanup_at = timezone.now()
    system.save(update_fields=['last_cleanup_at', 'changed_at'])
    if result['audit_entries'] or result['mail_entries']:
        log_action(request, 'logs_cleaned', label='Audit log / outbox',
                   details={**result, 'source': source, 'audit_retention_days': system.audit_retention_days,
                            'mail_retention_days': system.mail_retention_days})
    return result
