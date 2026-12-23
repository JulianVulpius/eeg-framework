import importlib.util
import io
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from eeg_api.management.commands.backup_data import write_backup
from eeg_api.models import (
    AuditLogEntry, Component, ComponentCategory, ComponentType, DocumentConfirmation, MailLogEntry, MediaAsset,
    Page, PageComponent, PageGroupPage, PresentationRun, Recording, SystemSettings, TriggerEvent,
)
from eeg_api.services.accounts import get_profile
from eeg_api.services.export import ANALYSIS_DIR
from eeg_api.services.xdf_writer import demo_recording
from .fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client
from .test_auth import PASSWORD, login, make_user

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


class CategoriesRequiredTests(TempMediaMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.client = logged_in_client()
        self.text_type, _ = ComponentType.objects.get_or_create(identifier='TEXT_BLOCK', defaults={'name': 'Text block'})

    def create(self, **extra):
        return self.client.post('/api/components/', {
            'name': 'Hello', 'component_type': self.text_type.id, 'parameter': {'text': 'Hi'}, **extra}, format='json')

    def test_new_rows_need_a_category_when_switched_on(self):
        self.assertEqual(self.create().status_code, 201)
        old = Component.objects.create(name='Old', component_type=self.text_type, parameter={})
        self.client.put('/api/admin/settings/', {'categories_required': True}, format='json')

        missing = self.create()
        self.assertEqual(missing.status_code, 400)
        self.assertIn('category', missing.data)
        category = ComponentCategory.objects.create(name='Intro')
        self.assertEqual(self.create(category=category.id).status_code, 201)

        self.assertEqual(self.client.patch(f'/api/components/{old.id}/', {'description': 'x'},
                                           format='json').status_code, 200)
        self.assertEqual(self.client.patch(f'/api/components/{old.id}/', {'description': 'y', 'category': None},
                                           format='json').status_code, 400)

        upload = self.client.post('/api/media/assets/', {
            'file': SimpleUploadedFile('a.png', b'png'), 'media_type': 'IMAGE', 'original_filename': 'a.png'},
            format='multipart')
        self.assertEqual(upload.status_code, 201, upload.data)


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
        self.assertEqual(done['result'], {'audit_entries': 1, 'mail_entries': 2, 'eml_files': 1, 'eml_errors': 0})
        self.assertFalse(AuditLogEntry.objects.filter(pk=old_audit.pk).exists())
        self.assertTrue(AuditLogEntry.objects.filter(pk=new_audit.pk).exists())
        self.assertEqual(list(MailLogEntry.objects.values_list('pk', flat=True)), [new_mail.pk])
        self.assertFalse((self.outbox / 'old.eml').exists())
        self.assertTrue((self.folder / 'evil.eml').exists())
        cleaned = AuditLogEntry.objects.get(action='logs_cleaned')
        self.assertEqual((cleaned.details['audit_entries'], cleaned.details['source']), (1, 'manual'))
        self.assertIsNotNone(done['retention']['last_cleanup_at'])

    def test_cleanup_command(self):
        out = StringIO()
        call_command('cleanup_logs', stdout=out)
        self.assertIn('no retention', out.getvalue())

        make_old(AuditLogEntry, 400, action='login')
        SystemSettings.load()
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


class BackupAndLanguageTests(TestCase):

    def test_backup_contains_database_media_and_xdf_files(self):
        folder = Path(tempfile.mkdtemp(prefix='eeg_test_backup_'))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        db = folder / 'db.sqlite3'
        connection = sqlite3.connect(db)
        connection.execute('CREATE TABLE t (x INTEGER)')
        connection.commit()
        connection.close()
        media = folder / 'media'
        (media / 'assets').mkdir(parents=True)
        (media / 'assets' / 'a.png').write_bytes(b'png')
        lsl = folder / 'lsl'
        (lsl / 'imported').mkdir(parents=True)
        (lsl / 'new.xdf').write_bytes(b'XDF:')
        (lsl / 'imported' / 'old.xdf').write_bytes(b'XDF:')
        (lsl / 'notes.txt').write_text('not a recording')

        target = folder / 'backup.zip'
        self.assertEqual(write_backup(target, db, media_root=media, lsl_root=lsl), (1, 2))
        with zipfile.ZipFile(target) as archive:
            names = set(archive.namelist())
        self.assertEqual(names, {'backend/db.sqlite3', 'media/assets/a.png', 'lsl_recordings/new.xdf',
                                 'lsl_recordings/imported/old.xdf'})
        self.assertEqual(write_backup(folder / 'db_only.zip', db), (0, 0))

    def test_django_messages_follow_the_app_language(self):
        english = APIClient().get('/api/stimuli/')
        self.assertEqual(english.data['detail'], 'Authentication credentials were not provided.')
        german = APIClient().get('/api/stimuli/', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(german.status_code, 401)
        self.assertEqual(german['Content-Language'], 'de')
        self.assertEqual(german.data['error_code'], 'NOT_AUTHENTICATED')
        self.assertNotEqual(german.data['detail'], english.data['detail'])


class DocumentGalleryTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.doc_type, _ = ComponentType.objects.get_or_create(identifier='DOCUMENT', defaults={'name': 'Document'})
        self.gallery_type, _ = ComponentType.objects.get_or_create(identifier='MEDIA', defaults={'name': 'Media'})
        self.pdf = self.asset('DOCUMENT', 'info.pdf')
        self.img1 = self.asset('IMAGE', 'a.png')
        self.img2 = self.asset('IMAGE', 'b.png')

    @staticmethod
    def asset(media_type, name):
        asset = MediaAsset(media_type=media_type, original_filename=name)
        asset.file.save(name, ContentFile(b'x'), save=True)
        return asset

    def component(self, component_type, params, name='Component'):
        return self.client.post('/api/components/', {
            'name': name, 'component_type': component_type.id, 'parameter': params}, format='json')

    def add_page(self, component_id, order, scope='ALL'):
        page = Page.objects.create(name=f'Page {order}', scope=scope)
        PageComponent.objects.create(page=page, component_id=component_id, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=order)

    def confirm(self, client, session_id, component_id):
        return client.post(f'/api/sessions/{session_id}/confirm-document/', {'component_id': component_id},
                           format='json')

    def test_parameters_are_checked_and_cleaned(self):
        doc = self.component(self.doc_type, {'media_asset_id': self.pdf.id, 'require_confirm': 1,
                                             'confirm_text': 'Gelesen', 'extra': 'dropped'})
        self.assertEqual(doc.status_code, 201, doc.data)
        self.assertEqual(doc.data['parameter'], {'media_asset_id': self.pdf.id, 'caption': '',
                                                 'require_confirm': True, 'confirm_text': 'Gelesen'})
        self.assertEqual(self.component(self.doc_type, {'media_asset_id': self.img1.id}).status_code, 400)
        self.assertEqual(self.component(self.doc_type, {}).status_code, 400)

        slideshow = self.component(self.gallery_type, {
            'media_asset_ids': [self.img2.id, str(self.img1.id), self.img2.id], 'layout': 'slideshow',
            'auto_advance_seconds': '500', 'require_all_viewed': True})
        self.assertEqual(slideshow.status_code, 201, slideshow.data)
        self.assertEqual(slideshow.data['parameter'], {
            'media_asset_ids': [self.img2.id, self.img1.id], 'caption': '', 'layout': 'slideshow',
            'auto_advance_seconds': 120, 'require_all_viewed': True})
        grid = self.component(self.gallery_type, {'media_asset_ids': [self.img1.id, self.img2.id], 'layout': 'other',
                                                  'auto_advance_seconds': 5, 'require_all_viewed': True})
        self.assertEqual(grid.data['parameter']['layout'], 'grid')
        self.assertEqual((grid.data['parameter']['auto_advance_seconds'], grid.data['parameter']['require_all_viewed']),
                         (0, False))
        for bad in ({'media_asset_ids': []}, {'media_asset_ids': [self.pdf.id]}, {'media_asset_ids': 'x'},
                    {'media_asset_ids': ['a']}, {'media_asset_ids': ['a', 'b']}, {'media_asset_ids': [999999]}):
            self.assertEqual(self.component(self.gallery_type, bad).status_code, 400, bad)

    def test_documents_may_be_framed_by_the_app_itself(self):
        viewer = login(make_user('vic', ['experimenter']))
        response = viewer.get(self.pdf.file.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b''.join(response.streaming_content), b'x')
        self.assertEqual(response['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(APIClient().get(self.pdf.file.url).status_code, 403)

    def test_files_used_by_documents_and_galleries_cannot_be_deleted(self):
        self.component(self.doc_type, {'media_asset_id': self.pdf.id})
        img3 = self.asset('IMAGE', 'c.png')
        self.component(self.gallery_type, {'media_asset_ids': [self.img1.id, img3.id]})
        for asset in (self.pdf, self.img1, img3):
            self.assertFalse(self.client.get(f'/api/media/assets/{asset.id}/delete-preview/').data['can_delete'])
        self.assertEqual(self.client.delete(f'/api/media/assets/{self.img1.id}/').status_code, 400)
        self.assertTrue(self.client.get(f'/api/media/assets/{self.img2.id}/delete-preview/').data['can_delete'])

    def test_reading_confirmation_in_runner_report_and_export(self):
        doc_id = self.component(self.doc_type, {'media_asset_id': self.pdf.id, 'require_confirm': True},
                                name='Information').data['id']
        gallery_id = self.component(self.gallery_type, {'media_asset_ids': [self.img1.id, self.img2.id]}).data['id']
        self.add_page(doc_id, 1)
        self.add_page(gallery_id, 2)
        session_id = self.launch(self.group_a, self.intro).data['id']

        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        doc = blueprint['pages'][0]['components'][0]
        gallery = blueprint['pages'][1]['components'][0]
        self.assertEqual((doc['media']['name'], doc['media']['media_type']), ('info.pdf', 'DOCUMENT'))
        self.assertIsNone(doc['confirmed_at'])
        self.assertFalse(blueprint['pages'][0]['complete'])
        self.assertEqual([image['name'] for image in gallery['gallery']], ['a.png', 'b.png'])
        self.assertNotIn('confirmed_at', gallery)
        self.assertTrue(blueprint['pages'][1]['complete'])

        self.assertEqual(self.confirm(self.client, session_id, gallery_id).status_code, 400)
        self.assertEqual(self.confirm(self.client, session_id, 'x').status_code, 400)
        first = self.confirm(self.client, session_id, doc_id)
        self.assertEqual(first.status_code, 201, first.data)
        self.assertFalse(first.data['by_subject'])
        again = self.confirm(self.client, session_id, doc_id)
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data['confirmed_at'], first.data['confirmed_at'])

        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertIsNotNone(blueprint['pages'][0]['components'][0]['confirmed_at'])
        self.assertTrue(blueprint['pages'][0]['complete'])
        self.assertEqual(blueprint['resume_page_index'], 1)

        report = self.client.get(f'/api/sessions/{session_id}/report/').data
        self.assertEqual(len(report['documents']), 1)
        item = report['documents'][0]
        self.assertEqual((item['component_name'], item['document_name'], item['require_confirm']),
                         ('Information', 'info.pdf', True))
        self.assertEqual((item['confirmed_by'], item['by_subject']), ('test-admin', False))

        self.assertEqual(self.client.post(f'/api/sessions/{session_id}/reset/', {}, format='json').status_code, 200)
        self.assertEqual(DocumentConfirmation.objects.filter(session_id=session_id).count(), 1)

        text = self.client.get('/api/export/sessions/', {'layout': 'wide'}).content.decode('utf-8-sig')
        header, row = [line.split(';') for line in text.strip().splitlines()[:2]]
        self.assertTrue(row[header.index('documents_confirmed')].startswith('info.pdf ('))

        preview = self.client.get(f'/api/sessions/{session_id}/delete-preview/').data
        self.assertIn('documentconfirmation', [entry['model'] for entry in preview['will_delete']])

    def test_subject_confirms_on_own_account_and_in_subject_mode(self):
        doc_id = self.component(self.doc_type, {'media_asset_id': self.pdf.id, 'require_confirm': True}).data['id']
        team_doc_id = self.component(self.doc_type, {'media_asset_id': self.pdf.id}, name='Team only').data['id']
        self.add_page(doc_id, 1)
        self.add_page(team_doc_id, 2, scope='ADMIN')
        own_session = self.launch(self.group_a, self.intro, subject_entry=True).data['id']
        lab_session = self.launch(self.group_b, self.intro).data['id']

        password = self.client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'new'},
                                    format='json').data['initial_password']
        subject = APIClient()
        subject.post('/api/auth/login/', {'username': 'S001', 'password': password}, format='json')
        subject.post('/api/auth/change-password/', {'old_password': password, 'new_password': PASSWORD},
                     format='json')
        mine = self.confirm(subject, own_session, doc_id)
        self.assertEqual(mine.status_code, 201, mine.data)
        self.assertTrue(mine.data['by_subject'])
        self.assertEqual(self.confirm(subject, own_session, team_doc_id).status_code, 400)
        self.assertEqual(self.confirm(subject, lab_session, doc_id).status_code, 403)

        experimenter = login(make_user('nina', ['experimenter']))
        self.assertEqual(experimenter.post('/api/auth/kiosk/start/', {'session': lab_session},
                                           format='json').status_code, 200)
        in_lab = self.confirm(experimenter, lab_session, doc_id)
        self.assertEqual(in_lab.status_code, 201, in_lab.data)
        self.assertTrue(in_lab.data['by_subject'])
        report = self.client.get(f'/api/sessions/{lab_session}/report/').data
        self.assertEqual(report['documents'][0]['confirmed_by'], 'nina')


class XdfViewerTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def upload_xdf(self, seconds=30):
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=seconds, start=1000.0),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL',
                                                         'file': upload}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def test_stream_overview_with_segment_means_and_labels(self):
        rec_id = self.upload_xdf()
        run = PresentationRun.objects.create(session=self.session, playlist_name='Faces', started_at=timezone.now())
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message='Bild A',
                                    status='confirmed', client_time=timezone.now(), lsl_time=1005.0)
        url = f'/api/recordings/{rec_id}/xdf-stream/'

        hr = self.client.get(url, {'stream': 3})
        self.assertEqual(hr.status_code, 200, hr.data)
        self.assertEqual(hr.data['series'][0]['label'], 'heart_rate')
        self.assertEqual(hr.data['marker_stream']['name'], 'EEGFramework-Markers')
        self.assertEqual([m['label'] for m in hr.data['markers']], ['Bild A', '', ''])
        segments = hr.data['segments']
        self.assertEqual(len(segments), 4)
        self.assertEqual((segments[1]['marker'], segments[1]['label'], segments[1]['start_s'], segments[1]['end_s']),
                         ('1', 'Bild A', 5.0, 15.0))
        self.assertEqual(segments[1]['samples'], 10)
        self.assertEqual(segments[1]['mean'], [72.0])

        eeg = self.client.get(url, {'stream': 1, 'channels': '0,2', 'buckets': 50}).data
        self.assertEqual(eeg['picked'], [0, 2])
        self.assertEqual([s['label'] for s in eeg['series']], ['Fz', 'Cz'])
        self.assertEqual(len(eeg['t']), 50)
        self.assertEqual(eeg['processed_samples'], 7500)
        self.assertLessEqual(max(eeg['series'][0]['max']), 10.0)

        for params in ({'stream': 2}, {'stream': 9}, {'stream': 1, 'channels': '0,99'}, {}):
            bad = self.client.get(url, params)
            self.assertEqual(bad.status_code, 400, params)
            self.assertEqual(bad.data['error_code'], 'XDF_STREAM')

        download = self.client.get(url, {'stream': 3, 'download': 1})
        self.assertIn('attachment; filename="segments_', download['Content-Disposition'])
        lines = download.content.decode('utf-8-sig').strip().splitlines()
        self.assertEqual(lines[0], 'segment;marker;label;start_s;end_s;samples;mean_heart_rate')
        self.assertEqual(lines[2], '1;1;Bild A;5.0;15.0;10;72.0')

        Recording.objects.filter(pk=rec_id).update(metadata={})
        self.assertEqual(self.client.get(url, {'stream': 3}).status_code, 200)

        csv_upload = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n', content_type='text/csv')
        other = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'EEG',
                                                      'file': csv_upload}, format='multipart').data['id']
        self.assertEqual(self.client.get(f'/api/recordings/{other}/xdf-stream/', {'stream': 1}).data['error_code'],
                         'NOT_XDF')

    def test_zip_export_contains_the_analysis_script_only_with_xdf_files(self):
        def names():
            response = self.client.get('/api/export/sessions/', {'layout': 'zip', 'event': self.event.id})
            return zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content))).namelist()
        self.assertNotIn('analysis/xdf_analysis.py', names())
        self.upload_xdf(seconds=5)
        listed = names()
        self.assertIn('analysis/xdf_analysis.py', listed)
        self.assertIn('analysis/README.txt', listed)

    def test_analysis_script_segment_means(self):
        spec = importlib.util.spec_from_file_location('xdf_analysis', ANALYSIS_DIR / 'xdf_analysis.py')
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        segments = script.segment_means([0.0, 1.0, 2.0, 3.0, 4.0], [[1.0], [3.0], [10.0], [float('nan')], [20.0]],
                                        [2.0])
        self.assertEqual([(s['samples'], s['mean']) for s in segments], [(2, [2.0]), (3, [15.0])])
        with redirect_stdout(StringIO()):
            self.assertEqual(script.main(['--out', tempfile.gettempdir(), str(ANALYSIS_DIR / 'missing')]), 1)
