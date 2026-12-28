import logging
import os
from datetime import timedelta
from itertools import pairwise
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from eeg_api.models import AuditLogEntry, MailLogEntry, SystemSettings
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.trash import delete_folder, file_count, folders_deleted_before, trash_root

logger = logging.getLogger(__name__)

MIN_DAYS = 30
MAX_DAYS = 3650


def _cutoff(days):
    return timezone.now() - timedelta(days=days) if days else None


def _eml_files(mails):
    names = mails.exclude(file_name='').values_list('file_name', flat=True)
    paths = [Path(settings.EMAIL_FILE_PATH) / name for name in names if os.path.basename(name) == name]
    return [path for path in paths if path.is_file()]


def _days_in_use(system, today):
    if system.last_cleanup_at is None:
        return [system.trash_counts_from, today]
    return [timezone.localdate(system.last_cleanup_at), *map(timezone.localdate, _written_since(system.last_cleanup_at)), today]


def _written_since(moment):
    first = AuditLogEntry.objects.filter(created_at__gt=moment).order_by('pk').values_list('pk', flat=True).first()
    if first is None:
        return []
    written = AuditLogEntry.objects.filter(pk__gte=first, created_at__lt=timezone.now())
    return written.order_by('pk').values_list('created_at', flat=True)


def _clock_jumped(system, today):
    steps = [(later - earlier).days for earlier, later in pairwise(_days_in_use(system, today))]
    return min(steps) < -1 or max(steps) >= MIN_DAYS


def _trash_due(system):
    today = timezone.localdate()
    limit = today - timedelta(days=system.trash_retention_days)
    if not system.trash_retention_days or system.trash_counts_from >= limit or _clock_jumped(system, today):
        return []
    return folders_deleted_before(limit)


def _empty_trash(request, system, source):
    emptied = [delete_folder(folder) for folder in _trash_due(system)]
    files, left = sum(gone for gone, _left in emptied), sum(left for _gone, left in emptied)
    if files:
        log_action(request, 'trash_emptied', label='media/_trash', target_type='Trash',
                   details={'files': files, **({'left': left} if left else {}), 'source': source,
                            'trash_retention_days': system.trash_retention_days})
    return {'trash_files': files, 'trash_left': left}


def preview(system=None) -> dict:
    system = system or SystemSettings.load()
    audit_cutoff = _cutoff(system.audit_retention_days)
    mail_cutoff = _cutoff(system.mail_retention_days)
    mail_qs = MailLogEntry.objects.filter(created_at__lt=mail_cutoff) if mail_cutoff else MailLogEntry.objects.none()
    return {
        'audit_retention_days': system.audit_retention_days,
        'mail_retention_days': system.mail_retention_days,
        'trash_retention_days': system.trash_retention_days,
        'audit_cutoff': audit_cutoff.isoformat() if audit_cutoff else None,
        'mail_cutoff': mail_cutoff.isoformat() if mail_cutoff else None,
        'audit_entries': AuditLogEntry.objects.filter(created_at__lt=audit_cutoff).count() if audit_cutoff else 0,
        'mail_entries': mail_qs.count(),
        'eml_files': len(_eml_files(mail_qs)),
        'trash_files': sum(file_count(folder) for folder in _trash_due(system)),
        'trash_total': file_count(trash_root()),
        'audit_total': AuditLogEntry.objects.count(),
        'mail_total': MailLogEntry.objects.count(),
        'last_cleanup_at': system.last_cleanup_at.isoformat() if system.last_cleanup_at else None,
    }


def apply(request=None, system=None, source='manual') -> dict:
    system = system or SystemSettings.load()
    result = {'audit_entries': 0, 'mail_entries': 0, 'eml_files': 0, 'eml_errors': 0}
    trash = _empty_trash(request, system, source)
    if _clock_jumped(system, timezone.localdate()):
        system.trash_counts_from = timezone.localdate()
    mail_cutoff = _cutoff(system.mail_retention_days)
    if mail_cutoff:
        old_mail = MailLogEntry.objects.filter(created_at__lt=mail_cutoff)
        for path in _eml_files(old_mail):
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
    system.save(update_fields=['last_cleanup_at', 'trash_counts_from', 'changed_at'])
    if result['audit_entries'] or result['mail_entries']:
        log_action(request, 'logs_cleaned', label='Audit log / outbox',
                   details={**result, 'source': source, 'audit_retention_days': system.audit_retention_days,
                            'mail_retention_days': system.mail_retention_days})
    return {**result, **trash}
