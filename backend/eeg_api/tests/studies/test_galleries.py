from django.core.files.base import ContentFile
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import (
    ComponentType, DocumentConfirmation, EventGallery, MediaAsset, Page, PageComponent, PageGroupPage,
)
from eeg_api.tests.fixtures import PASSWORD, StudyFixtureMixin, TempMediaMixin, login, make_user


class GalleryOrderTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def asset(self, name):
        asset = MediaAsset(media_type='IMAGE', original_filename=name)
        asset.file.save(name, ContentFile(b'img'), save=True)
        return asset

    def add(self, name):
        response = self.client.post('/api/event-gallery/', {'event': self.event.id, 'media': self.asset(name).id}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def test_new_files_go_to_the_end_and_can_be_reordered(self):
        first, second, third = self.add('a.png'), self.add('b.png'), self.add('c.png')
        listed = self.client.get('/api/event-gallery/', {'event': self.event.id}).data
        self.assertEqual([e['id'] for e in listed], [first, second, third])

        response = self.client.post('/api/event-gallery/reorder/',
                                    {'event': self.event.id, 'order': [third, first, second]}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([e['id'] for e in response.data], [third, first, second])
        self.assertEqual(EventGallery.objects.get(id=third).display_order, 1)

    def test_reorder_needs_every_file_once(self):
        first, _second = self.add('a.png'), self.add('b.png')
        incomplete = self.client.post('/api/event-gallery/reorder/', {'event': self.event.id, 'order': [first]}, format='json')
        self.assertEqual(incomplete.status_code, 400)
        twice = self.client.post('/api/event-gallery/reorder/',
                                 {'event': self.event.id, 'order': [first, first]}, format='json')
        self.assertEqual(twice.status_code, 400)


class PosterStartScreenTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_blueprint_has_poster_only_when_switched_on(self):
        poster = MediaAsset(media_type='IMAGE', original_filename='poster.png')
        poster.file.save('poster.png', ContentFile(b'img'), save=True)
        self.event.poster = poster
        self.event.save()
        session_id = self.launch(self.group_a, self.intro).data['id']

        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertIsNone(blueprint['event_poster'])

        patched = self.client.patch(f'/api/events/{self.event.id}/', {'show_poster_in_runner': True}, format='json')
        self.assertEqual(patched.status_code, 200, patched.data)
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        self.assertTrue(blueprint['event_poster'].endswith('.png'))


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
        self.assertFalse(self.confirm(self.client, lab_session, team_doc_id).data['by_subject'], 'the subject has an account, the team confirmed')

        experimenter = login(make_user('nina', ['experimenter']))
        self.assertEqual(experimenter.post('/api/auth/kiosk/start/', {'session': lab_session},
                                           format='json').status_code, 200)
        in_lab = self.confirm(experimenter, lab_session, doc_id)
        self.assertEqual(in_lab.status_code, 201, in_lab.data)
        self.assertTrue(in_lab.data['by_subject'])
        report = self.client.get(f'/api/sessions/{lab_session}/report/').data
        self.assertEqual(report['documents'][0]['confirmed_by'], 'nina')
