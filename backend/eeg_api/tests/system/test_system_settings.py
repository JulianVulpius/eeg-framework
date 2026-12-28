import shutil
import tempfile
from datetime import timedelta
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api.models import AuditLogEntry, MailLogEntry, SystemSettings
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.tests.fixtures import PASSWORD, logged_in_client, login, make_user


User = get_user_model()


def make_old(model, days, **fields):
    row = model.objects.create(**fields)
    model.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(days=days))
    return row


class SystemSettingsTests(TestCase):

    def setUp(self):
        self.client = logged_in_client()

    def test_settings_are_validated_logged_and_public_part_is_in_me(self):
        data = self.client.get('/api/admin/settings/').data
        self.assertEqual((data['idle_logout_minutes'], data['max_failed_logins'], data['lock_minutes']), (30, 5, 5))
        self.assertFalse(data['categories_required'])
        self.assertEqual(data['retention']['audit_entries'], 0)

        bad = self.client.put('/api/admin/settings/', {
            'idle_logout_minutes': 2, 'max_failed_logins': 50, 'audit_retention_days': 10}, format='json')
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(set(bad.data), {'idle_logout_minutes', 'max_failed_logins', 'audit_retention_days'})

        ok = self.client.put('/api/admin/settings/', {'idle_logout_minutes': 15, 'audit_retention_days': 90},
                             format='json')
        self.assertEqual(ok.status_code, 200, ok.data)
        self.assertEqual((ok.data['idle_logout_minutes'], ok.data['audit_retention_days']), (15, 90))
        self.assertEqual(ok.data['changed_by_name'], 'test-admin')
        entry = AuditLogEntry.objects.get(action='settings_changed')
        self.assertEqual(entry.details, {'idle_logout_minutes': [30, 15], 'audit_retention_days': [0, 90]})
        self.client.put('/api/admin/settings/', {'idle_logout_minutes': 15}, format='json')
        self.assertEqual(AuditLogEntry.objects.filter(action='settings_changed').count(), 1)

        experimenter = login(make_user('erik', ['experimenter']))
        self.assertEqual(experimenter.get('/api/admin/settings/').status_code, 403)
        self.assertEqual(experimenter.post('/api/admin/retention/').status_code, 403)
        self.assertEqual(experimenter.get('/api/auth/me/').data['app_settings'],
                         {'categories_required': False, 'idle_logout_minutes': 15, 'hidden_modules': []})

    def test_lockout_follows_the_settings(self):
        self.client.put('/api/admin/settings/', {'max_failed_logins': 3, 'lock_minutes': 10}, format='json')
        make_user('lars', ['experimenter'])
        client = APIClient()
        for _ in range(3):
            client.post('/api/auth/login/', {'username': 'lars', 'password': 'falsch'}, format='json')
        locked = client.post('/api/auth/login/', {'username': 'lars', 'password': PASSWORD}, format='json')
        self.assertEqual(locked.status_code, 403)
        self.assertEqual(locked.data['error_code'], 'ACCOUNT_LOCKED')
        remaining = (get_profile(User.objects.get(username='lars')).locked_until - timezone.now()).total_seconds()
        self.assertTrue(9 * 60 < remaining <= 10 * 60, remaining)


@override_settings(EEG_EMAIL_MODE='file')
class RetentionTests(TestCase):

    def setUp(self):
        self.client = logged_in_client()
        self.folder = Path(tempfile.mkdtemp(prefix='eeg_test_outbox_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.outbox = self.folder / 'outbox'
        self.outbox.mkdir()
        override = override_settings(EMAIL_FILE_PATH=str(self.outbox))
        override.enable()
        self.addCleanup(override.disable)

    def test_preview_and_clean_up(self):
        old_audit = make_old(AuditLogEntry, 100, action='login')
        new_audit = AuditLogEntry.objects.create(action='login')
        (self.outbox / 'old.eml').write_bytes(b'mail')
        (self.folder / 'evil.eml').write_bytes(b'not in the outbox')
        make_old(MailLogEntry, 100, template='test_mail', status='saved', file_name='old.eml')
        make_old(MailLogEntry, 100, template='test_mail', status='saved', file_name='../evil.eml')
        new_mail = MailLogEntry.objects.create(template='test_mail', status='saved')

        self.assertEqual(self.client.get('/api/admin/retention/').data['audit_entries'], 0)
        self.client.put('/api/admin/settings/', {'audit_retention_days': 30, 'mail_retention_days': 60}, format='json')
        preview = self.client.get('/api/admin/retention/').data
        self.assertEqual((preview['audit_entries'], preview['mail_entries'], preview['eml_files']), (1, 2, 1))

        done = self.client.post('/api/admin/retention/').data
        self.assertEqual(done['result'], {'audit_entries': 1, 'mail_entries': 2, 'eml_files': 1, 'eml_errors': 0,
                                          'trash_files': 0, 'trash_left': 0})
        self.assertFalse(AuditLogEntry.objects.filter(pk=old_audit.pk).exists())
        self.assertTrue(AuditLogEntry.objects.filter(pk=new_audit.pk).exists())
        self.assertEqual(list(MailLogEntry.objects.values_list('pk', flat=True)), [new_mail.pk])
        self.assertFalse((self.outbox / 'old.eml').exists())
        self.assertTrue((self.folder / 'evil.eml').exists())
        cleaned = AuditLogEntry.objects.get(action='logs_cleaned')
        self.assertEqual((cleaned.details['audit_entries'], cleaned.details['source']), (1, 'manual'))
        self.assertIsNotNone(done['retention']['last_cleanup_at'])

    def test_cleanup_command(self):
        SystemSettings.load()
        SystemSettings.objects.update(trash_retention_days=0)
        out = StringIO()
        call_command('cleanup_logs', stdout=out)
        self.assertIn('no retention', out.getvalue())

        make_old(AuditLogEntry, 400, action='login')
        make_old(MailLogEntry, 400, template='test_mail', status='saved')
        SystemSettings.objects.update(audit_retention_days=365)
        out = StringIO()
        call_command('cleanup_logs', '--dry-run', stdout=out)
        self.assertIn('Would remove 1 audit log entries', out.getvalue())
        self.assertEqual(AuditLogEntry.objects.filter(action='login').count(), 1)

        out = StringIO()
        call_command('cleanup_logs', stdout=out)
        self.assertIn('removed 1 audit log entries', out.getvalue())
        self.assertFalse(AuditLogEntry.objects.filter(action='login').exists())
        self.assertEqual(AuditLogEntry.objects.get(action='logs_cleaned').details['source'], 'command')
        self.assertEqual(MailLogEntry.objects.count(), 1, 'the outbox has no time limit')

    def test_audit_log_export(self):
        AuditLogEntry.objects.create(action='login', username='zoe', target_label='Zoë', details={'n': 1})
        AuditLogEntry.objects.create(action='login', username='max')
        response = self.client.get('/api/audit-log/export/', {'q': 'zoe'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/csv'))
        self.assertIn('attachment; filename="audit_log_', response['Content-Disposition'])
        text = response.content.decode('utf-8')
        self.assertTrue(text.startswith('﻿'))
        lines = text.lstrip('﻿').strip().splitlines()
        self.assertEqual(lines[0].split(';')[:3], ['created_at', 'username', 'action'])
        self.assertEqual(len(lines), 2)
        self.assertIn('Zoë', lines[1])
        self.assertEqual(AuditLogEntry.objects.get(action='export').details, {'rows': 1})
        self.assertEqual(login(make_user('fritz', ['experimenter'])).get('/api/audit-log/export/').status_code, 403)
