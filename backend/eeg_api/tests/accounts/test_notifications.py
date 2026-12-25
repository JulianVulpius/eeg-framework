import os
import re
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings

from eeg_api.mail_backends import EmlFileBackend
from eeg_api.models import MailLogEntry
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.services.accounts.notifications import notify, render_mail
from eeg_api.tests.fixtures import StudyFixtureMixin, login, make_user


User = get_user_model()


@override_settings(EEG_EMAIL_MODE='file')
class NotificationServiceTests(TestCase):

    def test_mail_in_the_recipients_language_without_password(self):
        user = make_user('emma', ['experimenter'])
        user.email = 'emma@example.org'
        user.save()
        profile = get_profile(user)
        profile.language = 'en'
        profile.save()
        entry = notify(user, 'account_created', {'is_subject': True})
        self.assertEqual(entry.status, 'saved')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['emma@example.org'])
        self.assertIn('Your access', mail.outbox[0].subject)
        self.assertIn('emma', mail.outbox[0].body)
        self.assertIn('/login?username=emma', mail.outbox[0].body)
        self.assertNotIn('&#x27;', mail.outbox[0].body)

    def test_no_address_and_switched_off_are_recorded(self):
        user = make_user('finn', ['experimenter'])
        self.assertEqual(notify(user, 'password_reset').status, 'no_address')
        user.email = 'finn@example.org'
        user.save()
        with override_settings(EEG_EMAIL_MODE='off'):
            entry = notify(user, 'password_reset')
        self.assertEqual(entry.status, 'disabled')
        self.assertIn('Passwort', entry.body)
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(MailLogEntry.objects.count(), 2)

    def test_eml_file_backend_writes_one_file_per_mail(self):
        folder = tempfile.mkdtemp()
        try:
            from django.core.mail import EmailMessage
            backend = EmlFileBackend(file_path=folder)
            sent = backend.send_messages([EmailMessage('Hallo Ü', 'Text äöü', 'a@b.c', ['x@y.z']),
                                          EmailMessage('Zwei', 'Text', 'a@b.c', ['q@y.z'])])
            self.assertEqual(sent, 2)
            files = sorted(os.listdir(folder))
            self.assertEqual(len(files), 2)
            self.assertTrue(all(name.endswith('.eml') for name in files))
            with open(os.path.join(folder, files[0]), 'rb') as handle:
                self.assertIn(b'Subject:', handle.read())
        finally:
            shutil.rmtree(folder)


@override_settings(EEG_EMAIL_MODE='file')
class NotificationEndpointTests(StudyFixtureMixin, TestCase):

    def test_subject_account_mail_and_questionnaire_notice(self):
        bad = self.client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'new', 'email': 'x'},
                               format='json')
        self.assertEqual(bad.status_code, 400)
        self.assertFalse(User.objects.filter(username='S001').exists())
        created = self.client.post(f'/api/subjects/{self.subject.id}/account/', {
            'mode': 'new', 'email': 'S001@example.org', 'notify': True}, format='json')
        self.assertEqual(created.status_code, 200, created.data)
        self.assertEqual(created.data['mail']['status'], 'saved')
        self.assertNotIn(created.data['initial_password'], mail.outbox[0].body)
        self.assertTrue(created.data['subject']['account']['has_email'])

        session_id = self.launch(self.group_a, self.intro, subject_entry=True).data['id']
        notice = self.client.post(f'/api/sessions/{session_id}/notify-subject/')
        self.assertEqual(notice.status_code, 200, notice.data)
        self.assertIn('Test Study', mail.outbox[-1].body)
        self.assertNotIn('Placebo', mail.outbox[-1].body)
        other = self.launch(self.group_b, self.intro).data['id']
        self.assertEqual(self.client.post(f'/api/sessions/{other}/notify-subject/').status_code, 400)

    def test_user_created_and_reset_notifications(self):
        created = self.client.post('/api/users/', {'username': 'gina', 'email': 'gina@example.org',
                                                   'roles': [], 'notify': True}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data['email'], 'gina@example.org')
        self.assertEqual(created.data['mail']['status'], 'saved')
        reset = self.client.post(f"/api/users/{created.data['id']}/reset-password/")
        self.assertEqual(reset.data['mail']['status'], 'saved')
        self.assertNotIn(reset.data['initial_password'], mail.outbox[-1].body)

    def test_outbox_list_test_mail_and_eml_download(self):
        status = self.client.get('/api/mail/status/').data
        self.assertEqual(status['mode'], 'file')
        self.assertIn('app_url', status)
        self.assertEqual(self.client.post('/api/mail/test/', {}, format='json').status_code, 400)
        sent = self.client.post('/api/mail/test/', {'to': 'lab@example.org'}, format='json')
        self.assertEqual(sent.data['mail']['status'], 'saved')
        listing = self.client.get('/api/mail-log/').data
        self.assertEqual(listing['count'], 1)
        eml = self.client.get(f"/api/mail-log/{listing['results'][0]['id']}/eml/")
        self.assertEqual(eml['Content-Type'], 'message/rfc822')
        self.assertIn(b'lab@example.org', eml.content)
        self.assertEqual(login(make_user('hugo', ['experimenter'])).get('/api/mail-log/').status_code, 403)

    def test_own_address_in_my_account(self):
        client = login(make_user('ida', ['experimenter']))
        self.assertEqual(client.patch('/api/auth/me/', {'email': 'nope'}, format='json').status_code, 400)
        me = client.patch('/api/auth/me/', {'email': 'ida@example.org'}, format='json').data
        self.assertEqual(me['email'], 'ida@example.org')
        self.assertTrue(me['app_url'].startswith('http'))


class MailWordingTests(TestCase):

    INFORMAL = re.compile(r'\b(du|dich|dir|dein\w*|euch|euer\w*)\b', re.IGNORECASE)
    CONTEXT = {'name': 'Anna Beispiel', 'username': 'anna', 'login_url': 'http://lab/login', 'is_subject': True,
               'sender': 'Ben', 'appointment': 'Messung A', 'study': 'Studie X', 'my_data_url': 'http://lab/my-data',
               'app_url': 'http://lab/'}

    def test_german_mails_address_the_reader_formally(self):
        for template in ('account_created', 'password_reset', 'questionnaire_released', 'test'):
            subject, body = render_mail(template, 'de', self.CONTEXT)
            for text in (subject, body):
                self.assertIsNone(self.INFORMAL.search(text), f'{template}: {text[:80]}')
            self.assertRegex(subject + body, r'\b(Sie|Ihr\w*)\b', template)
        subject, body = render_mail('questionnaire_released', 'de', self.CONTEXT)
        self.assertEqual(subject, 'Ein Fragebogen wartet auf Sie')
        self.assertIn('Guten Tag Anna Beispiel,', body)
        self.assertIn('Messung A', body)

    def test_the_english_mails_are_untouched_by_this(self):
        subject, body = render_mail('account_created', 'en', self.CONTEXT)
        self.assertIn('anna', body)
        self.assertNotIn('Guten Tag', body)
