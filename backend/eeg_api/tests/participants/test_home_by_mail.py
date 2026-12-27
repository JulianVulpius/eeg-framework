import base64
import email
import io
import json
import zipfile
from email.message import EmailMessage
from email.policy import default
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase

from eeg_api.models import EventSubjectAssignment, Session, SubjectProfile
from eeg_api.services.imports import answer_files
from eeg_api.services.imports.answer_files import answer_sources
from eeg_api.services.participants import take_home, take_home_answers
from eeg_api.services.participants.take_home import TakeHomeError
from eeg_api.tests.fixture_files import file_data
from eeg_api.tests.fixture_studies import TakeHomeFixture

MAIL = {'subject': 'Fragebogen „Schlaf“\r\nBcc: x@example.org', 'body': 'Guten Tag,\n\nim Anhang liegt der Fragebogen.\nViele Grüße'}


def coded(raw):
    code = base64.urlsafe_b64encode(raw).decode()
    return '\n'.join([take_home_answers.CODE_START, *(code[at:at + 60] for at in range(0, len(code), 60)), take_home_answers.CODE_END])


def packed(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in files:
            archive.writestr(name, content)
    return buffer.getvalue()


def mail(text='Hallo, anbei meine Antwort.', attachments=(), page=None):
    message = EmailMessage(policy=default)
    message['From'], message['To'], message['Subject'] = 'lea@example.org', 'studie@example.org', 'Antwort'
    message['MIME-Version'] = '1.0'
    message.set_content(text)
    if page:
        message.add_alternative(page, subtype='html')
    for name, content in attachments:
        message.add_attachment(content, maintype='application', subtype='octet-stream', filename=name)
    return message.as_bytes()


class DraftTests(TakeHomeFixture, TestCase):

    def pack_of(self, response):
        self.assertEqual((response.status_code, response['Content-Type']), (200, 'application/zip'), response.content[:300])
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        return {name: archive.read(name) for name in archive.namelist()}

    def test_every_draft_carries_the_questionnaire_of_its_own_subject_and_no_receiver(self):
        other = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_a)
        items = [{'subject': subject.id, 'phase': self.phase_a_intro.id} for subject in (self.subject, other)]
        files = self.pack_of(self.client.post('/api/take-home/files/', {'items': items, 'mail': MAIL}, format='json'))
        self.assertEqual(sorted(files), ['E-Mails/E-Mail_S001_Termin1.eml', 'E-Mails/E-Mail_S002_Termin1.eml',
                                         'Fragebogen_S001_Termin1.html', 'Fragebogen_S002_Termin1.html'])
        for identifier in ('S001', 'S002'):
            draft = email.message_from_bytes(files[f'E-Mails/E-Mail_{identifier}_Termin1.eml'], policy=default)
            self.assertEqual((draft['X-Unsent'], draft['To'], draft['From'], draft['Bcc']), ('1', None, None, None))
            self.assertEqual(draft['Subject'], 'Fragebogen „Schlaf“ Bcc: x@example.org')
            self.assertEqual(draft.get_body().get_content().replace('\r\n', '\n').strip(), MAIL['body'])
            page, = draft.iter_attachments()
            self.assertEqual(page.get_filename(), f'Fragebogen_{identifier}_Termin1.html')
            self.assertEqual(page.get_payload(decode=True), files[f'Fragebogen_{identifier}_Termin1.html'])
            self.assertEqual(file_data(page.get_payload(decode=True).decode())['identifier'], identifier)

    def test_one_subject_with_a_draft_is_a_zip_too_and_without_it_the_file_alone(self):
        self.assertEqual(sorted(self.pack_of(self.make(mail=MAIL))),
                         ['E-Mails/E-Mail_S001_Termin1.eml', 'Fragebogen_S001_Termin1.html'])
        self.assertEqual(self.make()['Content-Type'], 'text/html; charset=utf-8')

    def test_a_draft_needs_a_subject_and_a_text(self):
        for given in ({'subject': 'x', 'body': ' '}, {'subject': '', 'body': 'x'}, 'x'):
            refused = self.make(mail=given)
            self.assertEqual((refused.status_code, refused.data['code']), (400, 'mail_text_missing'), given)
        self.assertEqual(Session.objects.count(), 0)

    def test_a_new_file_does_not_restart_the_waiting(self):
        session, _data = self.made()
        first = session.take_home['created_at']
        self.make()
        session.refresh_from_db()
        self.assertEqual((session.take_home['created_at'], session.take_home['files']), (first, 2))
        self.assertGreater(session.take_home['last_made_at'], first)
        row = self.client.get('/api/take-home/overview/', {'event': self.event.id}).data['rows'][0]
        self.assertEqual(row['take_home']['created_at'], first)


class AnswerPackTests(TakeHomeFixture, TestCase):

    def upload(self, *files, **options):
        body = {'files': [SimpleUploadedFile(name, content) for name, content in files], **options}
        return self.client.post('/api/take-home/answers/', body, format='multipart')

    def test_answers_come_out_of_mails_and_of_a_zip(self):
        session, data = self.made()
        raw = json.dumps(self.answer(data)).encode()
        code = coded(raw)
        quoted = 'Am 12.03. schrieb Lea:\n' + '\n'.join(f'> {line}' for line in code.splitlines())
        page = '<html><head><style>p{}</style></head><body><p>' + '<br>'.join(code.splitlines()) + '</p></body></html>'
        ways = {
            'attachment': [('Antwort.eml', mail(attachments=[('Logo.png', b'\x89PNG'), ('Antwort_S001.json', raw)]))],
            'code in the text': [('Antwort.eml', mail(quoted))],
            'code in the page': [('Antwort.eml', mail('Diese E-Mail zeigt nur ein neues Programm an.', page=page))],
            'zip': [('Antworten.zip', packed([('__MACOSX/._a', b'x'), ('Ordner/Antwort_S001.json', raw)]))],
            'mail in a zip': [('Mails.zip', packed([('lea.eml', mail(attachments=[('a.json', raw)]))]))],
            'zip in a mail': [('Antwort.eml', mail(attachments=[('Antwort.zip', packed([('a.json', raw)]))]))],
        }
        for way, files in ways.items():
            rows = self.upload(*files).data['rows']
            self.assertEqual([(row['status'], row.get('identifier')) for row in rows], [('ok', 'S001')], way)
        done = self.upload(*ways['zip'], dry_run='0').data
        self.assertEqual(done['rows'][0]['file'], 'Antworten.zip: Antwort_S001.json')
        self.assertEqual(self.stored(session)['Alter'], '31')

    def test_attachment_and_code_of_one_mail_count_once(self):
        _session, data = self.made()
        raw = json.dumps(self.answer(data)).encode()
        code = coded(raw)
        rows = self.upload(('a.eml', mail(code, [('Antwort.json', raw)]))).data['rows']
        self.assertEqual([row['status'] for row in rows], ['ok'])

    def test_every_unusable_file_says_why(self):
        html = self.make().content
        plain = packed([('a.txt', b'x')])
        locked = bytearray(plain)
        for mark, place in ((b'PK\x03\x04', 6), (b'PK\x01\x02', 8)):
            locked[plain.index(mark) + place] |= 1
        cases = [
            ('leer.eml', mail(), 'mail_empty'), ('zurueck.eml', mail(attachments=[('Fragebogen.html', html)]), 'is_questionnaire'),
            ('Antwort.msg', b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'x' * 50, 'outlook_msg'),
            ('innen.zip', packed([('b.zip', plain)]), 'zip_nested'), ('leer.zip', packed([]), 'zip_empty'),
            ('kaputt.zip', plain[:20], 'zip_damaged'), ('geschuetzt.zip', bytes(locked), 'zip_locked'),
            ('Tabelle.xlsx', packed([('[Content_Types].xml', b'<x/>'), ('xl/workbook.xml', b'<x/>')]), 'not_answer'),
            ('Notiz.txt', b'Danke!', 'not_answer'),
        ]
        response = self.upload(*[(name, content) for name, content, _code in cases])
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([row['code'] for row in response.data['rows']], [code for _name, _content, code in cases])
        self.assertEqual(response.data['summary']['error'], len(cases))


    def test_as_many_files_as_the_page_allows_get_through(self):
        files = [(f'{index}.json', b'{}') for index in range(take_home.MAX_FILES)]
        self.assertEqual(len(self.upload(*files).data['rows']), take_home.MAX_FILES)


class LimitTests(SimpleTestCase):

    def sources(self, *files):
        return answer_sources([SimpleUploadedFile(name, content) for name, content in files])

    def test_a_packed_bomb_is_stopped(self):
        bomb = packed([(f'{index}.json', b'0' * 2_000_000) for index in range(10)])
        self.assertLess(len(bomb), 50_000)
        with mock.patch.object(answer_files, 'MAX_UNPACKED_BYTES', 5_000_000), self.assertRaises(TakeHomeError) as caught:
            self.sources(('bombe.zip', bomb))
        self.assertEqual(caught.exception.code, 'pack_too_large')

    def test_too_many_files_are_refused_also_across_packs(self):
        many = packed([(f'{index}.json', b'{}') for index in range(take_home.MAX_FILES)])
        self.assertEqual(len(self.sources(('a.zip', many))), take_home.MAX_FILES)
        for files in ([('a.zip', many), ('b.json', b'{}')], [('a.zip', packed([(f'{i}', b'') for i in range(take_home.MAX_FILES + 1)]))]):
            with self.assertRaises(TakeHomeError) as caught:
                self.sources(*files)
            self.assertEqual(caught.exception.code, 'too_many')

    def test_a_page_full_of_open_tags_is_read_quickly(self):
        page = '<html><body>' + '<style' * 200_000 + '<' * 200_000
        (_name, error), = self.sources(('a.eml', mail('x', page=page)))
        self.assertEqual(error.code, 'mail_empty')
