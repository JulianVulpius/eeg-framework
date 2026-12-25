import json

from django.core.files.base import ContentFile
from django.test import TestCase

from eeg_api.models import (
    Component, ComponentType, MediaAsset, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition,
    Page, PageComponent, PageGroupPage,
)
from eeg_api.services.answer_values import normalize_metadata_value
from .fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client


class QuestionTypeTests(TestCase):

    def test_scale_answers(self):
        mood = MetaDataDefinition(name='Mood', expected_data_type='SCALE', min_value=1, max_value=7)
        self.assertEqual(normalize_metadata_value(mood, '7'), '7')
        self.assertEqual(normalize_metadata_value(mood, 3), '3')
        for bad in ('8', '0', '2.5', 'good'):
            with self.assertRaises(ValueError):
                normalize_metadata_value(mood, bad)
        default = MetaDataDefinition(name='Default', expected_data_type='SCALE')
        with self.assertRaises(ValueError):
            normalize_metadata_value(default, '6')

    def test_choice_answers(self):
        colour = MetaDataDefinition(name='Colour', expected_data_type='CHOICE', choices=['red', 'green'])
        self.assertEqual(normalize_metadata_value(colour, 'green'), 'green')
        with self.assertRaises(ValueError):
            normalize_metadata_value(colour, 'blue')

    def test_ranking_answers(self):
        rank = MetaDataDefinition(name='Rank', expected_data_type='RANKING', choices=['A', 'B', 'C'])
        self.assertEqual(json.loads(normalize_metadata_value(rank, ['C', 'A', 'B'])), ['C', 'A', 'B'])
        self.assertEqual(json.loads(normalize_metadata_value(rank, '["B","C","A"]')), ['B', 'C', 'A'])
        self.assertEqual(normalize_metadata_value(rank, []), '')
        for bad in (['A', 'B'], ['A', 'A', 'B'], ['A', 'B', 'X'], 'A,B,C'):
            with self.assertRaises(ValueError):
                normalize_metadata_value(rank, bad)

    def test_definition_settings_are_validated(self):
        client = logged_in_client()
        ok = client.post('/api/metadata/definitions/', {
            'name': 'Mood', 'expected_data_type': 'SCALE', 'min_value': 0, 'max_value': 10,
            'scale_min_label': 'bad', 'scale_max_label': 'good', 'choices': ['ignored']}, format='json')
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual((ok.data['min_value'], ok.data['max_value']), (0, 10))
        self.assertEqual(ok.data['choices'], [])
        too_long = client.post('/api/metadata/definitions/', {
            'name': 'Wide', 'expected_data_type': 'SCALE', 'min_value': 1, 'max_value': 200}, format='json')
        self.assertEqual(too_long.status_code, 400)
        one_option = client.post('/api/metadata/definitions/', {
            'name': 'Pick', 'expected_data_type': 'CHOICE', 'choices': ['only']}, format='json')
        self.assertEqual(one_option.status_code, 400)
        duplicate = client.post('/api/metadata/definitions/', {
            'name': 'Rank', 'expected_data_type': 'RANKING', 'choices': ['A', 'a', 'B']}, format='json')
        self.assertEqual(duplicate.status_code, 400)
        text = client.post('/api/metadata/definitions/', {
            'name': 'Note', 'expected_data_type': 'STRING', 'scale_min_label': 'x', 'choices': ['a', 'b']}, format='json')
        self.assertEqual((text.data['scale_min_label'], text.data['choices']), ('', []))


class RankingExportTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def test_ranking_gets_one_column_per_option(self):
        form_type = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})[0]
        rank = MetaDataDefinition.objects.create(name='Rank', expected_data_type='RANKING', choices=['A', 'B', 'C'])
        form = MetaDataGroup.objects.create(name='Prefs')
        MetaDataGroupDefinition.objects.create(group=form, definition=rank, order=1)
        comp = Component.objects.create(name='Prefs', component_type=form_type, parameter={'metadata_group_id': form.id})
        page = Page.objects.create(name='P', scope='ALL')
        PageComponent.objects.create(page=page, component=comp, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        session_id = self.launch(self.group_a, self.intro).data['id']
        res = self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
            'group_id': form.id, 'component_id': comp.id,
            'values': [{'definition_id': rank.id, 'value': ['C', 'A', 'B']}]}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        text = self.client.get('/api/export/sessions/', {'layout': 'wide'}).content.decode('utf-8-sig')
        header, row = [line.split(';') for line in text.strip().splitlines()[:2]]
        self.assertEqual(row[header.index('Prefs - Rank [C]')], '1')
        self.assertEqual(row[header.index('Prefs - Rank [A]')], '2')
        self.assertEqual(row[header.index('Prefs - Rank [B]')], '3')


class MediaComponentTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.media_type, _ = ComponentType.objects.get_or_create(identifier='MEDIA', defaults={'name': 'Media'})
        self.image = MediaAsset(media_type='IMAGE', original_filename='face.png')
        self.image.file.save('face.png', ContentFile(b'png'), save=True)
        self.doc = MediaAsset(media_type='DOCUMENT', original_filename='info.pdf')
        self.doc.file.save('info.pdf', ContentFile(b'pdf'), save=True)

    def create(self, params):
        return self.client.post('/api/components/', {
            'name': 'Show face', 'component_type': self.media_type.id, 'parameter': params}, format='json')

    def test_media_parameters_are_checked_and_cleaned(self):
        ok = self.create({'media_asset_id': self.image.id, 'min_seconds': '3', 'require_complete': True, 'caption': 'Look'})
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual(ok.data['parameter'], {'media_asset_id': self.image.id, 'caption': 'Look',
                                                'min_seconds': 3, 'require_complete': False, 'autoplay': False})
        self.assertEqual(self.create({'media_asset_id': self.doc.id}).status_code, 400)
        self.assertEqual(self.create({}).status_code, 400)

    def test_used_file_cannot_be_deleted_and_is_snapshotted(self):
        comp_id = self.create({'media_asset_id': self.image.id}).data['id']
        preview = self.client.get(f'/api/media/assets/{self.image.id}/delete-preview/').data
        self.assertFalse(preview['can_delete'])
        self.assertEqual(self.client.delete(f'/api/media/assets/{self.image.id}/').status_code, 400)

        page = Page.objects.create(name='Face', scope='ALL')
        PageComponent.objects.create(page=page, component_id=comp_id, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=1)
        session_id = self.launch(self.group_a, self.intro).data['id']
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').data
        media = blueprint['pages'][0]['components'][0]['media']
        self.assertEqual((media['id'], media['media_type'], media['name']), (self.image.id, 'IMAGE', 'face.png'))
