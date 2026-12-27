import json
import re
from pathlib import Path

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import AuditLogEntry, EventGroup
from eeg_api.services.accounts.audit_log import ACTIONS
from eeg_api.tests.fixtures import StudyFixtureMixin, login, make_user
from eeg_api.views.client_errors import REPORT_LIMIT

APP = Path(__file__).resolve().parents[2]


class AuditLogTests(StudyFixtureMixin, TestCase):

    def test_sensitive_actions_are_logged(self):
        make_user('wim', ['experimenter'])
        APIClient().post('/api/auth/login/', {'username': 'wim', 'password': 'wrong'}, format='json')
        self.assertTrue(AuditLogEntry.objects.filter(action='login_failed', target_label='wim').exists())
        group = EventGroup.objects.create(event=self.event, name='Spare')
        self.assertEqual(self.client.delete(f'/api/event-management/groups/{group.id}/').status_code, 204)
        entry = AuditLogEntry.objects.get(action='deleted', target_type='EventGroup')
        self.assertEqual((entry.target_label, entry.username), ('Spare (Test Study)', 'test-admin'))
        self.client.get('/api/export/sessions/', {'layout': 'wide'})
        self.assertTrue(AuditLogEntry.objects.filter(action='export').exists())

        listing = self.client.get('/api/audit-log/', {'action': 'deleted'}).data
        self.assertEqual(listing['count'], 1)
        self.assertIn('export', listing['actions'])
        self.assertEqual(login(make_user('xia', ['experimenter'])).get('/api/audit-log/').status_code, 403)


    def test_every_logged_action_can_be_chosen_and_has_a_name(self):
        code = '\n'.join(path.read_text(encoding='utf-8') for part in ('views', 'services') for path in (APP / part).rglob('*.py'))
        used = set(re.findall(r"log_action\((?:self\.)?request, '(\w+)'", code))
        texts = json.loads((APP.parents[1] / 'frontend' / 'src' / 'locales' / 'de.json').read_text(encoding='utf-8'))
        self.assertIn('login', used)
        self.assertEqual((used - set(ACTIONS), set(ACTIONS) - set(texts['audit']['actions'])), (set(), set()))


class ClientErrorTests(TestCase):

    def setUp(self):
        cache.clear()
        self.client = login(make_user('tablet', role_keys=['experimenter']))

    def report(self, **fields):
        return self.client.post('/api/client-errors/', fields, format='json')

    def test_a_report_becomes_one_log_line(self):
        with self.assertLogs('eeg_api.browser', level='WARNING') as logs:
            response = self.report(message='x is undefined\nERROR fake line', source='vue', info='render',
                                   path='/sessions/runner', stack='at a\n  at b', extra='ignored')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(len(logs.output), 1)
        line = logs.output[0]
        self.assertIn('Browser error (vue) at /sessions/runner, user tablet: x is undefined ERROR fake line', line)
        self.assertNotIn('\n', line)
        self.assertNotIn('ignored', line)

    def test_long_and_strange_values_are_cut_or_dropped(self):
        with self.assertLogs('eeg_api.browser', level='WARNING') as logs:
            self.report(message='m' * 5000, stack={'a': 1}, source=['x'], path=True)
        self.assertLess(len(logs.output[0]), 900)
        self.assertIn('(unknown) at ?', logs.output[0])
        with self.assertNoLogs('eeg_api.browser', level='WARNING'):
            self.assertEqual(self.report(message='').status_code, 204)
            self.assertEqual(self.report(message={'a': 1}).status_code, 204)
            self.assertEqual(self.client.post('/api/client-errors/', ['x'], format='json').status_code, 400)

    def test_only_a_limited_number_of_reports_is_written(self):
        with self.assertLogs('eeg_api.browser', level='WARNING') as logs:
            for number in range(REPORT_LIMIT + 5):
                self.assertEqual(self.report(message=f'error {number}').status_code, 204)
        self.assertEqual(len(logs.output), REPORT_LIMIT)

    def test_reporting_needs_a_login(self):
        self.assertIn(APIClient().post('/api/client-errors/', {'message': 'x'}, format='json').status_code, (401, 403))
