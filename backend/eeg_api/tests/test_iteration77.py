import json
import math
import os
import tempfile
from importlib import import_module
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    Component, ComponentType, DocumentConfirmation, MediaAsset, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition,
    MetaDataGroupInstance, Page, PageComponent, PageGroupPage, Playlist, PresentationRun, Recording, Session, TriggerEvent,
)
from eeg_api.services import signal_files, templates
from eeg_api.services.conditions import ConditionError, check_circles, clean_condition, shown_questions
from eeg_api.services.export_rows import ExportRows
from eeg_api.services.presentation_flow import flow_changes
from eeg_api.services.take_home import home_content
from eeg_api.services.take_home_answers import answer_mark, plan_answer

from .fixtures import StudyFixtureMixin, TempMediaMixin


class PlanMixin(StudyFixtureMixin):

    def component(self, kind, name, parameter=None):
        return Component.objects.create(name=name, component_type=ComponentType.objects.get(identifier=kind), parameter=parameter or {})

    def page(self, name, *components, scope='ALL'):
        page = Page.objects.create(name=name, scope=scope)
        for order, component in enumerate(components, start=1):
            PageComponent.objects.create(page=page, component=component, order=order)
        PageGroupPage.objects.create(page_group=self.intro, page=page, order=self.intro.pages.count() + 1)
        return page

    def question(self, name, kind='INTEGER', **settings):
        return MetaDataDefinition.objects.create(name=name, expected_data_type=kind, **settings)

    def form(self, name, *questions, required=True):
        form = MetaDataGroup.objects.create(name=name)
        for order, question in enumerate(questions, start=1):
            MetaDataGroupDefinition.objects.create(group=form, definition=question, order=order, is_required=required)
        return form


class SameBlockTwiceTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.mood = self.question('Mood')
        self.scale = self.form('Mood scale', self.mood)
        self.asked = self.component('METADATA_FORM', 'How are you', {'metadata_group_id': self.scale.id})
        self.slot = self.component('RECORDING_UPLOAD', 'EEG file')
        self.page('Before', self.asked, self.slot)
        self.page('After', self.asked, self.slot)
        self.session_id = self.launch(self.group_a, self.intro).data['id']
        self.url = f'/api/sessions/{self.session_id}/'

    def save(self, value, repeat=0):
        return self.client.post(f'{self.url}save_metadata/', {
            'group_id': self.scale.id, 'component_id': self.asked.id, 'repeat': repeat,
            'values': [{'definition_id': self.mood.id, 'value': value}]}, format='json')

    def saved(self, repeat):
        return self.client.get(f'{self.url}saved_metadata/', {'group': self.scale.id, 'component': self.asked.id, 'repeat': repeat}).data

    def session(self):
        return Session.objects.get(id=self.session_id)

    def test_both_answers_are_kept_and_told_apart_everywhere(self):
        self.assertEqual((self.save(3).status_code, self.saved(1)), (200, {}))
        self.assertEqual(self.save(8, repeat=1).status_code, 200)
        self.assertEqual((self.saved(0)[self.mood.id], self.saved(1)[self.mood.id]), ('3', '8'))
        report = self.client.get(f'{self.url}report/').json()
        self.assertEqual([(group['group_name'], group['answers'][0]['answer']) for group in report['metadata_groups']],
                         [('Mood scale · Before', '3'), ('Mood scale · After', '8')])
        export = ExportRows([self.session()])
        self.assertEqual(export.answer_columns, [('Mood scale · Before', 'Mood'), ('Mood scale · After', 'Mood')])
        self.assertEqual([row['value'] for row in export.long], ['3', '8'])

    def test_each_page_is_done_on_its_own(self):
        self.save(3)
        pages = self.client.get(f'{self.url}blueprint/').json()['pages']
        self.assertEqual([[comp['repeat'] for comp in page['components']] for page in pages], [[0, 0], [1, 1]])
        self.assertEqual([page['has_data'] for page in pages], [True, False])

    def test_a_block_that_is_not_there_a_third_time_is_refused(self):
        self.assertEqual(self.save(3, repeat=2).status_code, 400)

    def test_both_files_are_kept(self):
        for repeat, content in ((0, b'one'), (1, b'two'), (1, b'three')):
            answer = self.client.post('/api/recordings/', {
                'file': SimpleUploadedFile('x.dat', content), 'session': self.session_id, 'component': self.slot.id,
                'repeat': repeat, 'recording_type': 'EEG'}, format='multipart')
            self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(sorted(Recording.objects.values_list('repeat', 'slot_label')),
                         [(0, 'EEG file · Before'), (1, 'EEG file · After')])
        with Recording.objects.get(repeat=1).file.open() as handle:
            self.assertEqual(handle.read(), b'three')

    def test_the_import_finds_both_columns(self):
        table = f'session_id;Mood scale · Before - Mood;Mood scale · After - Mood\n{self.session_id};4;9\n'
        answer = self.client.post('/api/import/answers/', {
            'file': SimpleUploadedFile('a.csv', table.encode()), 'mode': 'fill', 'dry_run': 'false'}, format='multipart')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertEqual((self.saved(0)[self.mood.id], self.saved(1)[self.mood.id]), ('4', '9'))

    def test_the_questionnaire_for_home_asks_twice(self):
        content = home_content(self.session().snapshot)
        self.assertEqual([form['component'] for form in content['forms']], [str(self.asked.id), f'{self.asked.id}.1'])
        self.assertEqual([form['name'] for form in content['forms']], ['Mood scale · Before', 'Mood scale · After'])
        self.save(5, repeat=1)
        Session.objects.filter(id=self.session_id).update(
            take_home={'home_answers': {f'{self.asked.id}.1': {str(self.mood.id): answer_mark('5')}}})
        self.assertEqual(ExportRows([self.session()]).long[0]['source'], 'home')

    def test_answers_from_before_belong_to_the_first_time(self):
        self.save(6)
        self.assertEqual(MetaDataGroupInstance.objects.get(component=self.asked).repeat, 0)
        report = self.client.get(f'{self.url}report/').json()
        self.assertEqual(report['metadata_groups'][0]['group_name'], 'Mood scale · Before')

    def test_a_document_is_confirmed_each_time(self):
        asset = MediaAsset.objects.create(file='x.pdf', original_filename='x.pdf', media_type='DOCUMENT')
        document = self.component('DOCUMENT', 'Info', {'media_asset_id': asset.id, 'require_confirm': True})
        self.page('One', document)
        self.page('Two', document)
        session_id = self.client.post(f'{self.url}reset/', {}, format='json') and self.session_id
        self.client.post(f'/api/sessions/{session_id}/confirm-document/', {'component_id': document.id}, format='json')
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session_id)]['documents_open'], 1)
        self.client.post(f'/api/sessions/{session_id}/confirm-document/', {'component_id': document.id, 'repeat': 1}, format='json')
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session_id)]['documents_open'], 0)
        self.assertEqual(DocumentConfirmation.objects.count(), 2)


class PlannedCourseTests(PlanMixin, TestCase):

    FLOW = {'autoTransition': True, 'transitionTimeS': 2, 'blackscreen': False, 'photodiode': True, 'pauseEnabled': False, 'shuffle': True}

    def setUp(self):
        super().setUp()
        self.playlist = Playlist.objects.create(name='Faces')

    def store(self, **parameter):
        return self.client.post('/api/components/', {
            'name': 'Show', 'component_type': ComponentType.objects.get(identifier='PRESENTATION').id,
            'parameter': {'playlist': self.playlist.id, **parameter}}, format='json')

    def run_through(self, session_id, component, repeat, settings, status='COMPLETED'):
        run = self.client.post('/api/presentation-runs/', {
            'session': session_id, 'component_id': component, 'repeat': repeat, 'playlist': self.playlist.id,
            'playlist_name': 'Faces', 'settings': settings}, format='json')
        self.assertEqual(run.status_code, 201, run.data)
        self.client.post(f"/api/presentation-runs/{run.data['id']}/finish/", {'status': status}, format='json')

    def test_the_course_is_kept_with_the_block_and_is_optional(self):
        self.assertIsNone(self.store().data['parameter']['flow'])
        self.assertEqual(self.store(flow=self.FLOW).data['parameter']['flow'], {**self.FLOW, 'transitionTimeS': 2.0})
        for wrong in ('x', {'transitionTimeS': -1}, {'transitionTimeS': 'long'}, {'transitionTimeS': 99999}):
            self.assertEqual(self.store(flow=wrong).status_code, 400, wrong)

    def test_two_showings_of_one_playlist_are_told_apart(self):
        block = Component.objects.get(id=self.store(flow=self.FLOW).data['id'])
        self.page('Before', block)
        self.page('After', block)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.run_through(session_id, block.id, 0, self.FLOW)
        planned = self.client.get(f'/api/sessions/{session_id}/presentation/').json()['planned']
        self.assertEqual([(entry['name'], entry['shown'], entry['flow']['shuffle']) for entry in planned],
                         [('Show · Before', True, True), ('Show · After', False, True)])
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').json()
        self.assertEqual([page['components'][0]['shown'] for page in blueprint['pages']], [True, False])
        self.assertEqual(self.client.get(f'/api/sessions/{session_id}/report/').json()['presentation_runs'][0]['place'], 'Show · Before')
        PresentationRun.objects.create(session_id=session_id, playlist=self.playlist, status='COMPLETED', started_at=timezone.now())
        blueprint = self.client.get(f'/api/sessions/{session_id}/blueprint/').json()
        self.assertEqual([page['components'][0]['shown'] for page in blueprint['pages']], [True, True])

    def test_the_report_names_what_was_different_and_the_order(self):
        block = Component.objects.get(id=self.store(flow=self.FLOW).data['id'])
        self.page('Show', block)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.run_through(session_id, block.id, 0, {**self.FLOW, 'photodiode': False, 'transitionTimeS': 5,
                                                   'stimuli': [{'name': 'B'}, {'name': 'A'}]})
        run = self.client.get(f'/api/sessions/{session_id}/report/').json()['presentation_runs'][0]
        self.assertEqual(run['changes'], [{'name': 'photodiode', 'planned': True, 'used': False},
                                          {'name': 'transitionTimeS', 'planned': 2.0, 'used': 5.0}])
        self.assertEqual((run['shuffled'], run['order'], run['place']), (True, ['B', 'A'], ''))

    def test_nothing_planned_is_no_difference(self):
        self.assertEqual(flow_changes(None, self.FLOW), [])
        self.assertEqual(flow_changes(self.FLOW, self.FLOW), [])


class ConditionTests(PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.smokes = self.question('Do you smoke?', 'BOOLEAN')
        self.amount = self.question('How many a day?')
        self.brand = self.question('Which brand?', 'STRING')
        self.habits = self.form('Habits', self.smokes, self.amount, self.brand)
        self.url = f'/api/metadata/groups/{self.habits.id}/'
        self.conditions = {str(self.amount.id): {'question': self.smokes.id, 'values': ['true']},
                           str(self.brand.id): {'question': self.amount.id, 'min': 10}}

    def test_the_rules(self):
        kinds = {1: 'CHOICE', 2: 'MULTI_CHOICE', 3: 'BOOLEAN', 4: 'SCALE', 5: 'STRING'}
        base = [{'id': key, 'expected_data_type': kind, 'choices': ['a', 'b', 'c']} for key, kind in kinds.items()]

        def asked(condition, answers):
            return 9 in shown_questions([*base, {'id': 9, 'expected_data_type': 'STRING', 'condition': condition}], answers)
        self.assertTrue(asked(None, {}))
        self.assertTrue(asked({'question': 1, 'values': ['a', 'b']}, {1: 'b'}))
        self.assertFalse(asked({'question': 1, 'values': ['a', 'b']}, {1: 'c'}))
        self.assertFalse(asked({'question': 1, 'values': ['a']}, {}))
        self.assertTrue(asked({'question': 2, 'values': ['a']}, {'2': '["c", "a"]'}))
        self.assertTrue(asked({'question': 2, 'values': ['a']}, {'2': ['a']}))
        self.assertFalse(asked({'question': 2, 'values': ['a']}, {'2': []}))
        self.assertTrue(asked({'question': 3, 'values': ['true']}, {3: True}))
        self.assertFalse(asked({'question': 3, 'values': ['true']}, {3: 'false'}))
        self.assertTrue(asked({'question': 4, 'min': 3}, {4: '3'}))
        self.assertFalse(asked({'question': 4, 'min': 3, 'max': 4}, {4: 5}))
        for void in ({'question': 1, 'values': ['gone']}, {'question': 77, 'values': ['a']}, {'question': 5, 'values': ['a']}, {'question': 4}):
            self.assertTrue(asked(void, {}), void)

    def test_a_hidden_question_hides_what_hangs_on_it(self):
        definitions = [{'id': 1, 'expected_data_type': 'BOOLEAN'},
                       {'id': 2, 'expected_data_type': 'INTEGER', 'condition': {'question': 1, 'values': ['true']}},
                       {'id': 3, 'expected_data_type': 'STRING', 'condition': {'question': 2, 'min': 10}}]
        self.assertEqual(shown_questions(definitions, {1: 'true', 2: '12'}), {1, 2, 3})
        self.assertEqual(shown_questions(definitions, {1: 'false', 2: '12'}), {1})
        circle = [{'id': 1, 'expected_data_type': 'BOOLEAN', 'condition': {'question': 2, 'values': ['true']}},
                  {'id': 2, 'expected_data_type': 'BOOLEAN', 'condition': {'question': 1, 'values': ['true']}}]
        self.assertEqual(shown_questions(circle, {}), set())

    def test_wrong_conditions_are_refused(self):
        by_id = {1: {'id': 1, 'expected_data_type': 'CHOICE', 'choices': ['a']}, 2: {'id': 2, 'expected_data_type': 'STRING'},
                 3: {'id': 3, 'expected_data_type': 'INTEGER'}}
        for wrong in ({'question': 9, 'values': ['a']}, {'question': 5}, {'question': 1, 'values': ['x']}, {'question': 2, 'values': ['a']},
                      {'question': 3}, {'question': 3, 'min': 5, 'max': 1}, {'question': [1], 'values': ['a']},
                      {'question': {}, 'values': ['a']}, {'question': 1, 'values': {'a': 1}}, 'x'):
            with self.assertRaises(ConditionError, msg=wrong):
                clean_condition(wrong, 5, by_id)
        with self.assertRaises(ConditionError):
            check_circles({1: {'question': 2}, 2: {'question': 1}})

    def test_the_form_keeps_them_while_it_changes(self):
        ids = [self.smokes.id, self.amount.id, self.brand.id]
        answer = self.client.patch(self.url, {'definitions': ids, 'conditions': self.conditions}, format='json')
        self.assertEqual([question['condition'] for question in answer.data['full_definitions']],
                         [None, self.conditions[str(self.amount.id)], self.conditions[str(self.brand.id)]])
        kept = self.client.patch(self.url, {'definitions': [ids[1], ids[0], ids[2]]}, format='json').data['full_definitions']
        self.assertEqual(kept[0]['condition'], self.conditions[str(self.amount.id)])
        gone = self.client.patch(self.url, {'definitions': ids[1:]}, format='json').data['full_definitions']
        self.assertEqual([question['condition'] for question in gone], [None, self.conditions[str(self.brand.id)]])
        circle = {**self.conditions, str(self.smokes.id): {'question': self.amount.id, 'min': 1}}
        self.assertEqual(self.client.patch(self.url, {'definitions': ids, 'conditions': circle}, format='json').status_code, 400)

    def test_a_session_asks_and_stores_only_what_fits(self):
        self.client.patch(self.url, {'conditions': self.conditions}, format='json')
        block = self.component('METADATA_FORM', 'Habits', {'metadata_group_id': self.habits.id})
        self.page('Start', block)
        session_id = self.launch(self.group_a, self.intro).data['id']

        def save(smokes, amount='', brand=''):
            return self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
                'group_id': self.habits.id, 'component_id': block.id, 'values': [
                    {'definition_id': question.id, 'value': value}
                    for question, value in ((self.smokes, smokes), (self.amount, amount), (self.brand, brand))]}, format='json')

        def stored():
            return self.client.get(f'/api/sessions/{session_id}/saved_metadata/', {'group': self.habits.id, 'component': block.id}).data
        self.assertEqual(set(save('true').data['values']), {str(self.amount.id)})
        self.assertEqual(set(save('true', 12).data['values']), {str(self.brand.id)})
        self.assertEqual(save('true', 12, 'X').status_code, 200)
        self.assertEqual(len(stored()), 3)
        self.assertEqual(save('false', 12, 'X').status_code, 200)
        self.assertEqual(stored(), {self.smokes.id: 'false'})
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(session_id)]['state'], 'complete')

    def test_an_answer_from_home_clears_what_is_no_longer_asked(self):
        self.client.patch(self.url, {'conditions': self.conditions}, format='json')
        block = self.component('METADATA_FORM', 'Habits', {'metadata_group_id': self.habits.id})
        self.page('Start', block)
        session = Session.objects.get(id=self.launch(self.group_a, self.intro).data['id'])
        self.client.post(f'/api/sessions/{session.id}/save_metadata/', {
            'group_id': self.habits.id, 'component_id': block.id, 'values': [
                {'definition_id': self.smokes.id, 'value': 'true'}, {'definition_id': self.amount.id, 'value': 12},
                {'definition_id': self.brand.id, 'value': 'X'}]}, format='json')
        file = {'answers': {str(block.id): {str(self.smokes.id): 'false', str(self.amount.id): '', str(self.brand.id): ''}}}
        with mock.patch('eeg_api.services.take_home_answers._session_of', return_value=session):
            kept = plan_answer(None, file)['summary']
            plan = plan_answer(None, file, 'overwrite')
        self.assertEqual((kept['kept'], kept['save']), (3, 0))
        self.assertEqual([(value['definition'], value['value']) for value in plan['_to_save'][0].values],
                         [(self.smokes.id, 'false'), (self.amount.id, ''), (self.brand.id, '')])

    def test_a_form_file_and_a_copy_carry_them(self):
        self.client.patch(self.url, {'conditions': self.conditions}, format='json')
        spec = self.client.get(f'{self.url}export/').json()
        self.assertEqual((spec['version'], spec['questions'][2]['condition']), (2, {'question': 2, 'min': 10}))
        copy = self.client.post(f'{self.url}duplicate/', {}, format='json')
        self.assertEqual(copy.status_code, 201, copy.data)
        links = list(MetaDataGroupDefinition.objects.exclude(group=self.habits).order_by('order'))
        self.assertEqual(links[1].condition, {'question': links[0].definition_id, 'values': ['true']})
        self.assertEqual(links[2].condition, {'question': links[1].definition_id, 'min': 10})

    def test_the_templates_use_them(self):
        templates.add_pack('day_form')
        link = MetaDataGroupDefinition.objects.get(definition__name='Welche Medikamente?')
        self.assertEqual(MetaDataDefinition.objects.get(id=link.condition['question']).name, 'Medikamente heute')

    def test_a_question_may_be_long(self):
        text = 'Wie sehr ' * 50
        answer = self.client.post('/api/metadata/definitions/', {'name': text.strip(), 'expected_data_type': 'STRING'}, format='json')
        self.assertEqual((answer.status_code, answer.data.get('name')), (201, text.strip()))
        self.assertEqual(self.client.post('/api/metadata/definitions/', {
            'name': 'x' * 501, 'expected_data_type': 'STRING'}, format='json').status_code, 400)


class OneMediaBlockTests(PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.images = [MediaAsset.objects.create(file=f'{n}.png', original_filename=f'{n}.png', media_type='IMAGE').id for n in range(3)]
        self.sound = MediaAsset.objects.create(file='a.mp3', original_filename='a.mp3', media_type='AUDIO').id
        self.media = ComponentType.objects.get(identifier='MEDIA')

    def store(self, **parameter):
        return self.client.post('/api/components/', {'name': 'Pictures', 'component_type': self.media.id, 'parameter': parameter}, format='json')

    def test_one_file_or_several_images(self):
        one = self.store(media_asset_ids=[self.sound], autoplay=True).data['parameter']
        self.assertEqual((one['media_asset_id'], one['autoplay']), (self.sound, True))
        many = self.store(media_asset_ids=self.images, layout='slideshow', auto_advance_seconds=5).data['parameter']
        self.assertEqual((many['media_asset_ids'], many['layout'], many['auto_advance_seconds']), (self.images, 'slideshow', 5))
        self.assertEqual(self.store(media_asset_ids=[self.images[0], self.sound]).status_code, 400)
        self.assertEqual(self.store(media_asset_ids=[]).status_code, 400)

    def test_an_image_of_a_block_cannot_be_deleted(self):
        self.store(media_asset_ids=self.images)
        self.assertEqual(self.client.delete(f'/api/media/assets/{self.images[1]}/').status_code, 400)

    def test_old_galleries_become_media_and_old_sessions_still_show_them(self):
        gallery = ComponentType.objects.create(identifier='GALLERY', name='Gallery')
        old = Component.objects.create(name='Old', component_type=gallery, parameter={'media_asset_ids': self.images, 'layout': 'grid'})
        self.page('Pictures', old)
        session_id = self.launch(self.group_a, self.intro).data['id']
        snapshot = Session.objects.get(id=session_id).snapshot
        self.assertEqual(snapshot['pages'][0]['components'][0]['type'], 'GALLERY')
        import_module('eeg_api.migrations.0008_one_media_block').merge_galleries(apps, None)
        old.refresh_from_db()
        self.assertEqual((old.component_type.identifier, ComponentType.objects.filter(identifier='GALLERY').count()), ('MEDIA', 0))
        shown = self.client.get(f'/api/sessions/{session_id}/blueprint/').json()['pages'][0]['components'][0]
        self.assertEqual((shown['type'], len(shown['gallery'])), ('MEDIA', 3))


def unicorn_csv(seconds=20, rate=250, markers=((5, 1), (10, 2), (15, 3)), lost=None, comma=False):
    codes = {int(at * rate) + step: code for at, code in markers for step in range(5)}
    lines = [[*(f'EEG {n}' for n in range(1, 9)), 'Accelerometer X', 'CNT', 'BAT', 'VALID', 'DT', 'TRIG']]
    for i in range(seconds * rate):
        if lost and lost[0] <= i < lost[1]:
            continue
        lines.append([*(f'{20 * math.sin(2 * math.pi * 10 * i / rate + n):.4f}' for n in range(8)), '0.5', i + 700, 88, 1, '4.0', codes.get(i, 0)])
    text = '\n'.join((';' if comma else ',').join(str(cell).replace('.', ',') if comma else str(cell) for cell in line) for line in lines)
    return text.encode()


def bdf(seconds=20, rate=250, width=3):
    labels = ['EEG 1', 'EEG 2', 'BAT', 'STATUS', 'BDF Annotations' if width == 3 else 'EDF Annotations']
    amounts, top = [rate, rate, rate, rate, 40], 2 ** (8 * width - 1) - 1
    scales = [(-1000, 1000), (-1000, 1000), (0, 100), (-top - 1, top), (-top - 1, top)]

    def cells(values, size):
        return ''.join(str(value).ljust(size)[:size] for value in values)
    head = (b'\xffBIOSEMI' if width == 3 else b'0       ') + (
        cells(['X'], 80) + cells(['X'], 80) + '01.01.2612.00.00' + cells([256 * 6], 8) + cells(['24BIT'], 44) + cells([seconds], 8)
        + cells([1], 8) + cells([5], 4) + cells(labels, 16) + cells([''] * 5, 80) + cells(['uV', 'mV', '%', '', ''], 8)
        + cells([low for low, _ in scales], 8) + cells([high for _, high in scales], 8) + cells([-top - 1] * 5, 8) + cells([top] * 5, 8)
        + cells([''] * 5, 80) + cells(amounts, 8) + cells([''] * 5, 32)).encode('latin-1')
    body = bytearray()
    for second in range(seconds):
        for channel in range(2):
            for i in range(rate):
                value = 20 * math.sin(2 * math.pi * 10 * (second + i / rate)) / (1 if channel == 0 else 1000)
                body += int(round((value + 1000) / 2000 * (2 * top + 1) - top - 1)).to_bytes(width, 'little', signed=True)
        body += (0).to_bytes(width, 'little') * rate
        for i in range(rate):
            body += (7 if second == 5 and i < 4 else 0).to_bytes(width, 'little')
        note = f'+{second}\x14\x14\x00' + ('+8.5\x14Eyes closed\x14\x00' if second == 8 else '')
        body += note.encode().ljust(40 * width, b'\x00')
    return head + bytes(body)


class SignalFileTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def upload(self, name, content, kind='EEG', **more):
        answer = self.client.post('/api/recordings/', {
            'file': SimpleUploadedFile(name, content), 'session': self.session.id, 'recording_type': kind, **more}, format='multipart')
        self.assertEqual(answer.status_code, 201, answer.data)
        return Recording.objects.get(id=answer.data['id'])

    def bands(self, recording):
        answer = self.client.get(f'/api/recordings/{recording.id}/xdf-bands/', {'stream': 1, 'channels': '0'})
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data

    def test_a_file_of_the_unicorn_recorder_is_read_like_an_lsl_recording(self):
        recording = self.upload('u.csv', unicorn_csv())
        eeg, motion, markers = recording.metadata['streams']
        self.assertEqual((eeg['type'], eeg['channel_count'], eeg['nominal_srate'], eeg['sample_count']), ('EEG', 8, 250.0, 5000))
        self.assertEqual((motion['channel_count'], [(marker['rel'], marker['value']) for marker in markers['markers']]),
                         (1, [(5.0, '1'), (10.0, '2'), (15.0, '3')]))
        self.assertGreater(self.bands(recording)['segments'][1]['relative'][0][2], 0.95)
        self.assertEqual(self.client.get(f'/api/recordings/{recording.id}/xdf-stream/', {'stream': 1}).status_code, 200)

    def test_lost_samples_leave_a_gap_and_german_numbers_work(self):
        recording = self.upload('u.csv', unicorn_csv(lost=(1300, 1800), comma=True) + b'\n1,5;2')
        eeg = recording.metadata['streams'][0]
        self.assertEqual((eeg['sample_count'], eeg['duration_s']), (4500, 19.996))
        self.assertEqual([marker['rel'] for marker in recording.metadata['streams'][2]['markers']], [5.0, 10.0, 15.0])

    def test_a_time_column_gives_the_rate(self):
        for factor, name in ((1, 'Time'), (1000, 'timestamp (ms)')):
            rows = [f'{name},Fz,Cz'] + [f'{(3 + i / 500) * factor:.6f},{i % 7},{i % 5}' for i in range(2000)]
            eeg = self.upload('t.csv', '\n'.join(rows).encode()).metadata['streams'][0]
            self.assertEqual((eeg['nominal_srate'], eeg['channels'], eeg['duration_s']), (500.0, ['Fz', 'Cz'], 3.998), name)

    def test_rounded_and_bundled_times_give_the_right_rate(self):
        rounded = [f'{round(i * 1000 / 256)}' for i in range(5120)]
        bundled = [f'{(i // 12 * 12 + 11) / 256:.4f}' for i in range(5120)]
        for times in (rounded, bundled):
            rows = ['time,Fz'] + [f'{moment},{20 * math.sin(2 * math.pi * 10 * i / 256):.3f}' for i, moment in enumerate(times)]
            recording = self.upload('t.csv', '\n'.join(rows).encode())
            eeg = recording.metadata['streams'][0]
            self.assertEqual((eeg['nominal_srate'], eeg['sample_count']), (256.0, 5120))
            self.assertAlmostEqual(eeg['duration_s'], 20, delta=0.05)
            self.assertGreater(self.bands(recording)['segments'][0]['relative'][0][2], 0.95)

    def test_a_clock_that_runs_a_little_off_stays_in_step(self):
        rows = ['time;Fz;TRIG'] + [f'{i / 249.2:.5f};{i % 9};{7 if i == 45000 else 0}'.replace('.', ',') for i in range(50000)]
        eeg, markers = self.upload('t.csv', '\n'.join(rows).encode()).metadata['streams']
        self.assertEqual((eeg['nominal_srate'], eeg['sample_count']), (249.0, 50000))
        self.assertAlmostEqual(eeg['duration_s'], 49999 / 249.2, delta=0.01)
        self.assertAlmostEqual(markers['markers'][0]['rel'], 45000 / 249.2, delta=0.01)

    def test_a_dead_channel_does_not_cost_the_others(self):
        rows = ['Time\tFz\tCz\tPz'] + [f'{i / 250:.3f}\t{i % 7},5\t\t{"" if i < 100 else i % 5}' for i in range(2500)]
        recording = self.upload('t.csv', '\n'.join(rows).encode())
        eeg = recording.metadata['streams'][0]
        self.assertEqual((eeg['channels'], eeg['sample_count']), (['Fz', 'Pz'], 2500))
        overview = self.client.get(f'/api/recordings/{recording.id}/xdf-stream/', {'stream': 1})
        self.assertEqual(overview.status_code, 200)
        json.loads(json.dumps(json.loads(overview.content), allow_nan=False))
        self.assertEqual(max(overview.data['series'][0]['max']), 6.5)

    def test_the_converted_copy_goes_with_the_recording(self):
        with tempfile.TemporaryDirectory() as folder, self.settings(ANALYSIS_CACHE_DIR=folder):
            recording, other = self.upload('u.csv', unicorn_csv()), self.upload('v.csv', unicorn_csv(seconds=5))
            copies = Path(folder) / 'signals'
            self.assertEqual(len(list(copies.iterdir())), 2)
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.client.delete(f'/api/recordings/{recording.id}/').status_code, 204)
            self.assertEqual([entry.name for entry in copies.iterdir()], [Path(signal_files.signal_path(other)).name])
            old = next(copies.iterdir())
            os.utime(old, (0, 0))
            signal_files._prune(copies)
            self.assertEqual(list(copies.iterdir()), [])

    def test_the_report_reads_files_from_before(self):
        recording = self.upload('u.csv', unicorn_csv(seconds=5))
        Recording.objects.filter(id=recording.id).update(metadata={})
        files = self.client.get(f'/api/sessions/{self.session.id}/report/').json()['uploaded_files']
        self.assertEqual(len(files[0]['lsl']['streams']), 3)

    def test_bdf_and_edf(self):
        for name, width in (('u.bdf', 3), ('u.edf', 2)):
            recording = self.upload(name, bdf(width=width))
            eeg, markers = recording.metadata['streams']
            self.assertEqual((eeg['channels'], eeg['nominal_srate'], eeg['sample_count']), (['EEG 1', 'EEG 2'], 250.0, 5000), name)
            self.assertEqual([(marker['rel'], marker['value']) for marker in markers['markers']], [(5.0, '7'), (8.5, 'Eyes closed')])
            overview = self.client.get(f'/api/recordings/{recording.id}/xdf-stream/', {'stream': 1}).data
            for series in overview['series']:
                self.assertAlmostEqual(max(series['max']), 20, delta=0.1 if width == 3 or series['channel'] == 0 else 35)
            self.assertGreater(self.bands(recording)['segments'][1]['relative'][0][2], 0.9)

    def test_other_files_stay_plain_files(self):
        table = self.upload('list.csv', b'name,age\nA,3\n')
        self.assertEqual(table.metadata, {'format': 'csv'})
        self.assertEqual(self.client.get(f'/api/recordings/{table.id}/xdf-stream/', {'stream': 1}).status_code, 400)
        self.assertFalse(signal_files.has_signal(self.upload('notes.pdf', b'x')))
        broken = self.upload('b.bdf', b'\xffBIOSEMI')
        self.assertIn('damaged', broken.metadata['error'])
        no_rate = self.upload('n.csv', b'Fz,Cz\n1,2\n3,4\n')
        self.assertIn('per second', no_rate.metadata['error'])
        report = self.client.get(f'/api/sessions/{self.session.id}/report/')
        self.assertEqual(report.status_code, 200)

    def test_markers_get_their_names_from_the_presentation(self):
        run = PresentationRun.objects.create(session=self.session, playlist_name='P', started_at=timezone.now(), status='COMPLETED')
        start = timezone.now().timestamp()
        for number, (at, code) in enumerate(((5, 1), (10, 2), (15, 3)), start=1):
            TriggerEvent.objects.create(run=run, sequence=number, kind='trigger', trigger_value=str(code), message=f'Start: Picture {code}',
                                        status='confirmed', client_time=timezone.now(), engine_wall_ns=str(int((start + at + 0.01) * 1e9)))
        for name, content in (('u.csv', unicorn_csv()),):
            recording = self.upload(name, content)
            self.assertEqual([marker.get('label') for marker in recording.metadata['streams'][2]['markers']],
                             ['Start: Picture 1', 'Start: Picture 2', 'Start: Picture 3'])
            check = recording.metadata['trigger_check']
            self.assertEqual((check['matched'], check['triggers_total']), (3, 3))
        self.assertEqual(self.client.get('/api/sessions/status/').json()[str(self.session.id)]['trigger_check'], 'ok')

    def test_the_marker_check_reads_bdf_too(self):
        recording = self.upload('u.bdf', bdf())
        answer = self.client.get(f'/api/recordings/{recording.id}/trigger-analysis/')
        self.assertEqual((answer.status_code, answer.data['summary']['file_triggers']), (200, 2))

    def test_files_from_before_are_read_when_they_are_needed(self):
        recording = self.upload('u.csv', unicorn_csv())
        Recording.objects.filter(id=recording.id).update(metadata={})
        listed = self.client.get('/api/analysis/recordings/', {'signal': 'eeg', 'event': self.event.id})
        self.assertEqual(listed.status_code, 200, listed.data)
        self.assertEqual([entry['file'].endswith('.csv') for entry in listed.data['recordings']], [True])

    def test_the_bids_export_takes_them(self):
        self.upload('u.csv', unicorn_csv())
        answer = self.client.get('/api/export/sessions/', {'layout': 'bids'})
        body = b''.join(answer.streaming_content) if answer.streaming else answer.content
        self.assertIn(b'_eeg.', body)
        self.assertIn(b'sourcedata', body)

    def test_the_original_file_is_untouched(self):
        content = unicorn_csv()
        recording = self.upload('u.csv', content)
        self.bands(recording)
        with recording.file.open() as handle:
            self.assertEqual(handle.read(), content)


class ExchangeFormatTests(PlanMixin, TestCase):

    def test_a_form_without_conditions_stays_readable_for_older_versions(self):
        form = self.form('Plain', self.question('Age'))
        self.assertEqual(json.loads(json.dumps(self.client.get(f'/api/metadata/groups/{form.id}/export/').json()))['version'], 1)
