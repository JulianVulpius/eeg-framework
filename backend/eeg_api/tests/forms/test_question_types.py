import json
from types import SimpleNamespace

from django.core.files.base import ContentFile
from django.test import SimpleTestCase, TestCase

from eeg_api.models import (
    Component, ComponentType, MediaAsset, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition, Page,
    PageComponent, PageGroupPage,
)
from eeg_api.serializers.metadata import MetaDataDefinitionSerializer
from eeg_api.server_messages import german_text
from eeg_api.services.analysis import stats
from eeg_api.services.exports import export_codebook
from eeg_api.services.forms.answer_search import value_matches
from eeg_api.services.forms.answer_values import _NORMALIZERS, normalize_metadata_value
from eeg_api.services.forms.form_columns import option_values
from eeg_api.services.imports import import_csv as ic
from eeg_api.services.participants.take_home import _question
from eeg_api.services.signals.stimulus_conditions import condition_of
from eeg_api.services.studies import templates
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin, logged_in_client, login, make_user


class QuestionTypeTests(TestCase):

    def test_every_type_is_checked_and_explained(self):
        types = set(MetaDataDefinition.DataType.values)
        self.assertEqual(set(_NORMALIZERS), types - {'STRING'})
        self.assertEqual(set(export_codebook.TYPES), types)

    def test_only_these_types_are_compared_and_summed_up_as_text(self):
        same_in_other_words = (('7.0', '7'), ('2026-11-15', '15.11.2026'), ('["7"]', '7'))
        types = MetaDataDefinition.DataType.values
        compared = {kind for kind in types if not any(value_matches(stored, 'exact', wanted, kind) for stored, wanted in same_in_other_words)}
        summed_up = {kind for kind in types if stats.summarize(kind, ['7'], [])['kind'] == 'text'}
        self.assertEqual(compared, {'STRING', 'JSON', 'BOOLEAN', 'CHOICE', 'RANKING'}, 'answer_search.py: value_matches')
        self.assertEqual(summed_up, {'STRING', 'JSON'}, 'stats.py: summarize')

    def test_every_explanation_of_the_export_has_a_german_text(self):
        explained = [text for table in export_codebook.TABLES.values() for column in table.values() for text in column]
        same_in_both = {'', 'JSON', 'Playlist', 'Text', ', '.join(export_codebook.TYPES)}
        texts = {*explained, *export_codebook.HEADER, *export_codebook.TYPES.values()} - same_in_both
        self.assertEqual([text for text in sorted(texts) if german_text(text) == text], [])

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


def definition(data_type, **extra):
    return MetaDataDefinition(name='Frage', expected_data_type=data_type, **extra)


class AnswerTypeTests(TestCase):

    def test_multiple_choice_accepts_lists_json_and_text(self):
        q = definition('MULTI_CHOICE', choices=['Rot', 'Blau', 'Grün'])
        self.assertEqual(normalize_metadata_value(q, ['Grün', 'Rot']), json.dumps(['Rot', 'Grün'], ensure_ascii=False))
        self.assertEqual(normalize_metadata_value(q, '["blau"]'), json.dumps(['Blau']))
        self.assertEqual(normalize_metadata_value(q, 'Rot; Blau'), json.dumps(['Rot', 'Blau']))
        self.assertEqual(normalize_metadata_value(q, []), '')
        with self.assertRaises(ValueError):
            normalize_metadata_value(q, ['Gelb'])

    def test_multiple_choice_limits_count_ticked_options(self):
        q = definition('MULTI_CHOICE', choices=['A', 'B', 'C'], min_value=1, max_value=2)
        self.assertEqual(normalize_metadata_value(q, ['A', 'B']), json.dumps(['A', 'B']))
        with self.assertRaisesMessage(ValueError, 'at most 2'):
            normalize_metadata_value(q, ['A', 'B', 'C'])

    def test_date_and_datetime(self):
        day = definition('DATE')
        self.assertEqual(normalize_metadata_value(day, '15.11.2026'), '2026-11-15')
        self.assertEqual(normalize_metadata_value(day, '2026-11-15'), '2026-11-15')
        for wrong in ('31.02.2026', '2026/11/15', 'morgen'):
            with self.assertRaises(ValueError):
                normalize_metadata_value(day, wrong)
        moment = definition('DATETIME')
        self.assertEqual(normalize_metadata_value(moment, '2026-11-15T14:30'), '2026-11-15T14:30')
        self.assertEqual(normalize_metadata_value(moment, '15.11.2026 14:30:05'), '2026-11-15T14:30:05')
        self.assertEqual(normalize_metadata_value(moment, '2026-11-15 08:00:00'), '2026-11-15T08:00')
        with self.assertRaises(ValueError):
            normalize_metadata_value(moment, '2026-11-15')

    def test_definition_api_checks_options_and_counts(self):
        client = logged_in_client()
        missing = client.post('/api/metadata/definitions/', {'name': 'Hobbys', 'expected_data_type': 'MULTI_CHOICE',
                                                             'choices': ['Lesen']}, format='json')
        self.assertEqual(missing.status_code, 400)
        too_many = client.post('/api/metadata/definitions/', {'name': 'Hobbys', 'expected_data_type': 'MULTI_CHOICE',
                                                              'choices': ['Lesen', 'Sport'], 'max_value': 3},
                               format='json')
        self.assertIn('max_value', too_many.data)
        ok = client.post('/api/metadata/definitions/', {'name': 'Hobbys', 'expected_data_type': 'MULTI_CHOICE',
                                                        'choices': ['Lesen', 'Sport'], 'max_value': 2,
                                                        'max_length': 9}, format='json')
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual((ok.data['max_value'], ok.data['max_length']), (2, None))
        date_q = client.post('/api/metadata/definitions/', {'name': 'Termin', 'expected_data_type': 'DATE',
                                                            'choices': ['x', 'y'], 'min_value': 1}, format='json')
        self.assertEqual((date_q.data['choices'], date_q.data['min_value']), ([], None))


class SummaryAndColumnTests(SimpleTestCase):

    def test_multiple_choice_counts_and_date_range(self):
        summary = stats.summarize('MULTI_CHOICE', ['["A","B"]', '["B"]', ''], ['A', 'B', 'C'])
        self.assertEqual((summary['kind'], summary['n'], summary['counts']), ('categories', 2, {'A': 1, 'B': 2, 'C': 0}))
        dates = stats.summarize('DATE', ['2026-11-15', '2026-01-02', ''])
        self.assertEqual((dates['kind'], dates['n'], dates['min'], dates['max']), ('dates', 2, '2026-01-02', '2026-11-15'))

    def test_option_columns_and_flags(self):
        multi = SimpleNamespace(name='Hobbys', expected_data_type='MULTI_CHOICE', choices=['Lesen', 'Sport'])
        self.assertEqual(option_values(multi, '["Sport"]'), [('Lesen', 0), ('Sport', 1)])
        ranking = SimpleNamespace(name='Farben', expected_data_type='RANKING', choices=['Rot', 'Blau'])
        self.assertEqual(option_values(ranking, '["Blau","Rot"]'), [('Blau', 1), ('Rot', 2)])
        self.assertEqual(ic.multi_from_flags({'Lesen': 'x', 'Sport': '0'}, ['Lesen', 'Sport']), ['Lesen'])
        self.assertIsNone(ic.multi_from_flags({'Lesen': '', 'Sport': ''}, ['Lesen', 'Sport']))
        with self.assertRaises(ValueError):
            ic.multi_from_flags({'Lesen': 'vielleicht'}, ['Lesen', 'Sport'])

    def test_search_compares_dates_and_ticked_options(self):
        self.assertTrue(value_matches('2026-11-15', 'gt', '01.11.2026', 'DATE'))
        self.assertFalse(value_matches('2026-11-15', 'lt', '2026-11-15', 'DATE'))
        self.assertTrue(value_matches('2026-11-15T14:30', 'exact', '2026-11-15', 'DATETIME'))
        self.assertTrue(value_matches('2026-11-15T14:30', 'lte', '15.11.2026 15:00', 'DATETIME'))
        self.assertTrue(value_matches('7.0', 'exact', '7', 'FLOAT'))
        self.assertFalse(value_matches('7.5', 'exact', '7', 'FLOAT'))
        self.assertTrue(value_matches('["Lesen","Sport"]', 'exact', 'sport', 'MULTI_CHOICE'))
        self.assertFalse(value_matches('["Lesen"]', 'exact', 'Les', 'MULTI_CHOICE'))
        self.assertTrue(value_matches('["Lesen"]', 'contains', 'Les', 'MULTI_CHOICE'))

    def test_condition_of_segment(self):
        by_name, by_code = {'bild a': 'positiv'}, {'12': 'negativ'}
        self.assertEqual(condition_of('[Trigger 11] Start: Bild A', 11, by_name, by_code), 'positiv')
        self.assertEqual(condition_of('Bild A', None, by_name, by_code), 'positiv')
        self.assertEqual(condition_of('', 12, by_name, by_code), 'negativ')
        self.assertIsNone(condition_of('Pause Start', 3, by_name, by_code))


CAFFEINE = ['Kaffee', 'Tee', 'Energydrink', 'Nichts davon']


def caffeine_question(**extra):
    return MetaDataDefinition.objects.create(name='Koffein', expected_data_type='MULTI_CHOICE', choices=CAFFEINE,
                                             exclusive_choices=['Nichts davon'], **extra)


class ExclusiveChoiceTests(TestCase):
    def test_the_question_keeps_only_options_it_has_in_their_order(self):
        data = {'name': 'Koffein', 'expected_data_type': 'MULTI_CHOICE', 'choices': CAFFEINE,
                'exclusive_choices': ['Nichts davon']}
        serializer = MetaDataDefinitionSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['exclusive_choices'], ['Nichts davon'])
        wrong = MetaDataDefinitionSerializer(data={**data, 'exclusive_choices': ['Kakao']})
        self.assertFalse(wrong.is_valid())
        self.assertIn('exclusive_choices', wrong.errors)
        everything = MetaDataDefinitionSerializer(data={**data, 'exclusive_choices': CAFFEINE})
        self.assertFalse(everything.is_valid())

    def test_other_types_drop_the_setting(self):
        serializer = MetaDataDefinitionSerializer(data={'name': 'Wahl', 'expected_data_type': 'CHOICE', 'choices': ['a', 'b'],
                                                        'exclusive_choices': ['a']})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['exclusive_choices'], [])

    def test_an_answer_that_combines_it_with_others_is_refused(self):
        question = caffeine_question()
        self.assertEqual(normalize_metadata_value(question, ['Nichts davon']), json.dumps(['Nichts davon']))
        self.assertEqual(normalize_metadata_value(question, ['Tee', 'Kaffee']), json.dumps(['Kaffee', 'Tee']))
        with self.assertRaisesMessage(ValueError, 'cannot be combined'):
            normalize_metadata_value(question, ['Kaffee', 'Nichts davon'])

    def test_the_api_returns_it_and_the_home_questionnaire_carries_it(self):
        admin = make_user('chefin', role_keys=['admin'])
        question = caffeine_question()
        answer = login(admin).get(f'/api/metadata/definitions/{question.id}/')
        self.assertEqual(answer.data['exclusive_choices'], ['Nichts davon'])
        self.assertEqual(_question({'id': 1, 'expected_data_type': 'MULTI_CHOICE', 'choices': CAFFEINE,
                                    'exclusive_choices': ['Nichts davon']})['exclusive'], ['Nichts davon'])

    def test_the_caffeine_template_sets_none_of_these_alone(self):
        templates.add_pack('day_form', 'en')
        question = MetaDataDefinition.objects.get(name='Caffeine today')
        self.assertEqual(question.exclusive_choices, ['None of these'])


class WideScaleTests(TestCase):

    def test_a_scale_may_run_from_0_to_100_but_not_further(self):
        client = login(make_user('leitung', role_keys=['study_lead']))
        wide = client.post('/api/metadata/definitions/', {'name': 'Anspannung', 'expected_data_type': 'SCALE', 'min_value': 0,
                                                          'max_value': 100, 'scale_min_label': 'gar nicht', 'scale_max_label': 'extrem'},
                           format='json')
        self.assertEqual(wide.status_code, 201, wide.data)
        self.assertEqual((wide.data['min_value'], wide.data['max_value']), (0, 100))
        too_wide = client.post('/api/metadata/definitions/', {'name': 'Zu breit', 'expected_data_type': 'SCALE', 'min_value': 0,
                                                              'max_value': 101}, format='json')
        self.assertEqual(too_wide.status_code, 400)
        self.assertIn('max_value', too_wide.data)
        question = MetaDataDefinition.objects.get(pk=wide.data['id'])
        self.assertEqual(normalize_metadata_value(question, '100'), '100')
        self.assertEqual(normalize_metadata_value(question, 37), '37')
        for wrong in ('101', '-1', '36.5'):
            with self.assertRaises(ValueError):
                normalize_metadata_value(question, wrong)
