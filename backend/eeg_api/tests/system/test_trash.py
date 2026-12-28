import os
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import AuditLogEntry, SystemSettings
from eeg_api.services.system import retention
from eeg_api.tests.fixtures import TempMediaMixin, logged_in_client

TODAY = timezone.make_aware(datetime(2027, 6, 15, 9, 0))


class TrashTests(TempMediaMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.trash = Path(self.media_root) / '_trash'
        system = SystemSettings.load()
        system.trash_counts_from, system.last_cleanup_at = TODAY.date() - timedelta(days=400), TODAY - timedelta(days=1)
        system.save()

    def put(self, name, *files):
        for file in files or ('recordings/eeg/1/a.csv',):
            path = self.trash / name / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'eeg')
        return self.trash / name

    def day(self, ago):
        return self.put(f'{TODAY.date() - timedelta(days=ago)}')

    def start(self, moment=TODAY):
        with mock.patch.object(timezone, 'now', return_value=moment):
            call_command('cleanup_logs', stdout=StringIO())

    def names(self):
        return sorted(os.listdir(self.trash))

    def test_the_trash_empties_itself_after_the_period_and_the_log_counts_the_files(self):
        today, last_day, over = self.day(0), self.day(90), self.day(91)
        self.put(over.name, 'recordings/eeg/1/b.csv', 'assets/c.png')
        with mock.patch.object(timezone, 'now', return_value=TODAY):
            shown = retention.preview()
        self.assertEqual((shown['trash_retention_days'], shown['trash_files'], shown['trash_total']), (90, 3, 5))
        self.start()
        self.assertEqual(self.names(), [last_day.name, today.name])
        entry = AuditLogEntry.objects.get(action='trash_emptied')
        self.assertEqual(entry.details, {'files': 3, 'source': 'command', 'trash_retention_days': 90})
        self.start(TODAY + timedelta(days=1))
        self.assertEqual(self.names(), [today.name])

    def test_the_period_is_a_setting_and_0_keeps_everything(self):
        self.day(31), self.day(3000)
        client = logged_in_client()
        self.assertEqual(client.get('/api/admin/settings/').data['trash_retention_days'], 90)
        self.assertEqual(client.put('/api/admin/settings/', {'trash_retention_days': 29}, format='json').status_code, 400)
        self.assertEqual(client.put('/api/admin/settings/', {'trash_retention_days': 0}, format='json').status_code, 200)
        self.start()
        self.assertEqual(len(self.names()), 2)
        client.put('/api/admin/settings/', {'trash_retention_days': 30}, format='json')
        with mock.patch.object(timezone, 'now', return_value=TODAY):
            result = client.post('/api/admin/retention/').data['result']
        self.assertEqual((result['trash_files'], result['trash_left'], self.names()), (2, 0, []))

    def test_what_lay_there_before_the_update_stays_for_the_whole_period(self):
        SystemSettings.objects.update(trash_counts_from=TODAY.date(), last_cleanup_at=None)
        old = self.day(3000)
        for days in range(0, 91, 10):
            self.start(TODAY + timedelta(days=days))
            self.assertTrue(old.exists(), days)
        self.start(TODAY + timedelta(days=91))
        self.assertFalse(old.exists())

    def test_a_wrong_clock_never_empties_what_was_deleted_today(self):
        for wrong in (TODAY + timedelta(days=29), TODAY + timedelta(days=365), TODAY.replace(year=2099), TODAY.replace(year=2001)):
            with self.subTest(wrong):
                today = self.day(0)
                for moment in (TODAY, wrong, wrong + timedelta(hours=1), TODAY + timedelta(hours=2)):
                    self.start(moment)
                    self.assertTrue(today.exists(), moment)
        dated_by_the_wrong_clock = self.put('2001-06-15')
        self.start(TODAY.replace(year=2001))
        self.start(TODAY)
        self.assertTrue(dated_by_the_wrong_clock.exists())
        self.assertEqual(SystemSettings.load().trash_counts_from, TODAY.date())

    def test_the_clock_jumps_while_the_program_runs(self):
        today, wrong = self.day(0), TODAY + timedelta(days=365)
        self.start()
        AuditLogEntry.objects.filter(pk=AuditLogEntry.objects.create(action='login').pk).update(created_at=wrong)
        self.start(wrong + timedelta(hours=1))
        self.assertTrue(today.exists())

    def test_a_clock_that_was_behind_for_a_day_is_noticed_although_the_log_covers_that_time(self):
        for ago in range(364, 0, -7):
            self.logged(TODAY - timedelta(days=ago))
        wrong = TODAY - timedelta(days=200)
        self.start(wrong)
        deleted_that_day = self.put(f'{wrong.date()}')
        self.logged(wrong + timedelta(hours=1))
        self.start(TODAY + timedelta(days=1))
        self.assertTrue(deleted_that_day.exists())
        self.assertEqual(SystemSettings.load().trash_counts_from, TODAY.date() + timedelta(days=1))

    def test_a_clock_that_goes_back_while_the_program_runs_is_noticed_at_the_next_start(self):
        self.logged(TODAY - timedelta(hours=1))
        wrong = TODAY - timedelta(days=200)
        deleted_that_day = self.put(f'{wrong.date()}')
        self.logged(wrong)
        self.start(TODAY + timedelta(days=1))
        self.assertTrue(deleted_that_day.exists())

    def logged(self, moment):
        AuditLogEntry.objects.filter(pk=AuditLogEntry.objects.create(action='login').pk).update(created_at=moment)

    def test_a_program_that_runs_for_months_still_empties_its_trash(self):
        SystemSettings.objects.update(last_cleanup_at=TODAY - timedelta(days=120))
        over = self.day(100)
        for ago in range(110, 0, -20):
            AuditLogEntry.objects.filter(pk=AuditLogEntry.objects.create(action='login').pk).update(created_at=TODAY - timedelta(days=ago))
        self.start()
        self.assertFalse(over.exists())

    def test_only_folders_named_after_a_day_are_emptied(self):
        names = ['20200105', '2020-1-5', '2020-01-05 wichtig', '2020-13-01', '2020-W01-1', 'alt', '2099-01-01']
        for name in names:
            self.put(name)
        (self.trash / 'lose.csv').write_bytes(b'eeg')
        (self.trash / '2020-01-06').write_bytes(b'eine Datei')
        self.start()
        self.assertEqual(self.names(), sorted([*names, 'lose.csv', '2020-01-06']))

    def test_nothing_behind_a_link_is_deleted(self):
        outside = Path(self.media_root) / 'recordings'
        (outside / 'eeg').mkdir(parents=True)
        (outside / 'eeg' / 'bleibt.csv').write_bytes(b'eeg')
        over = self.day(200)
        os.symlink(outside, over / 'ordner')
        os.symlink(outside / 'eeg' / 'bleibt.csv', over / 'datei.csv')
        os.symlink(outside, self.trash / '2020-01-05')
        self.start()
        self.assertEqual(self.names(), ['2020-01-05'])
        self.assertTrue((outside / 'eeg' / 'bleibt.csv').exists())
        os.rename(self.trash, Path(self.media_root) / 'woanders')
        os.symlink(Path(self.media_root) / 'woanders', self.trash)
        kept = self.day(200)
        self.start(TODAY + timedelta(days=1))
        self.assertTrue(kept.exists())

    def test_an_open_file_stays_until_the_next_start(self):
        over, delete = self.put('2020-01-05', 'a.csv', 'b.csv', 'tief/c.csv'), os.unlink

        def windows_refuses(path, *args, **options):
            if os.path.basename(path) == 'b.csv':
                raise PermissionError(13, 'The process cannot access the file because it is being used by another process')
            return delete(path, *args, **options)

        with mock.patch('os.unlink', windows_refuses), self.assertLogs('eeg_api.trash', 'WARNING'):
            self.start()
        self.assertEqual([path.name for path in over.rglob('*')], ['b.csv'])
        self.assertEqual(AuditLogEntry.objects.get(action='trash_emptied').details['left'], 1)
        self.start(TODAY + timedelta(days=1))
        self.assertFalse(over.exists())
