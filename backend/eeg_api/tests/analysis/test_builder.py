from django.test import TestCase

from eeg_api.models import AnalysisRecipe, FrequencyBand, SystemSettings
from eeg_api.services.studies import learning
from eeg_api.tests.fixture_studies import ImportFixture
from eeg_api.tests.fixtures import login, make_user

STEPS = [{'type': 'source', 'kind': 'answers'}, {'type': 'summarize', 'by': ['group'], 'value': 'a1'}]


class AnswersTableTests(ImportFixture, TestCase):

    def test_one_row_per_session_and_numbers_as_numbers(self):
        self.post('answers', f'session_id;Fragebogen - Alter;Fragebogen - Stimmung\n{self.session.id};30;gut\n',
                  dry_run=0)
        data = self.client.get('/api/analysis/table/', {'event': self.event.id}).data
        self.assertEqual(data['sessions'], 1)
        age = next(c for c in data['columns'] if c.get('question') == 'Alter')
        mood = next(c for c in data['columns'] if c.get('question') == 'Stimmung')
        self.assertEqual((age['type'], age['form'], mood['type']), ('number', 'Fragebogen', 'text'))
        row = data['rows'][0]
        self.assertEqual((row[age['key']], row[mood['key']], row['group'], row['subject']), (30.0, 'gut', 'Placebo', 'S001'))
        self.assertEqual(self.client.get('/api/analysis/table/').status_code, 400)


class RecipeTests(TestCase):

    def setUp(self):
        self.anna = make_user('anna', ['analyst'])
        self.ben = make_user('ben', ['experimenter'])

    def test_own_analyses_with_reading_rights_only(self):
        anna = login(self.anna)
        made = anna.post('/api/analysis/recipes/', {'name': 'Stimmung', 'steps': STEPS}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.assertTrue(made.data['mine'])
        recipe = made.data['id']
        self.assertEqual(anna.patch(f'/api/analysis/recipes/{recipe}/', {'name': 'Stimmung 2'}, format='json').status_code, 200)

        ben = login(self.ben)
        listed = ben.get('/api/analysis/recipes/').data
        rows = listed['results'] if isinstance(listed, dict) else listed
        self.assertEqual([(r['name'], r['mine']) for r in rows], [('Stimmung 2', False)])
        refused = ben.patch(f'/api/analysis/recipes/{recipe}/', {'name': 'Meins'}, format='json')
        self.assertEqual((refused.status_code, refused.data.get('error_code')), (403, 'OWN_RECIPES_ONLY'))
        self.assertEqual(ben.delete(f'/api/analysis/recipes/{recipe}/').status_code, 403)
        self.assertEqual(anna.delete(f'/api/analysis/recipes/{recipe}/').status_code, 204)

        nobody = login(make_user('carl'))
        self.assertEqual(nobody.get('/api/analysis/recipes/').status_code, 403)
        self.assertEqual(nobody.post('/api/analysis/recipes/', {'name': 'x', 'steps': STEPS}, format='json').status_code, 403)

    def test_outline_of_the_steps_is_checked(self):
        anna = login(self.anna)
        for steps in ([{'type': 'filter'}], [{'type': 'source'}, {'type': 'magic'}],
                      [{'type': 'source'}, {'type': 'source'}], 'abc', [{'type': 'source'}] * 41):
            answer = anna.post('/api/analysis/recipes/', {'name': 'x', 'steps': steps}, format='json')
            self.assertEqual(answer.status_code, 400, steps)
        self.assertEqual(anna.post('/api/analysis/recipes/', {'name': ' ', 'steps': STEPS}, format='json').status_code, 400)

    def test_learning_path_removes_the_analysis_of_tour_19(self):
        login(self.anna).post('/api/analysis/recipes/', {'name': 'Lernpfad: Meine Analyse', 'steps': STEPS}, format='json')
        login(self.anna).post('/api/analysis/recipes/', {'name': 'Echte Analyse', 'steps': STEPS}, format='json')
        self.assertEqual(learning.preview(self.anna)['counts']['analyses'], 1)
        learning.remove(self.anna)
        self.assertEqual(list(AnalysisRecipe.objects.values_list('name', flat=True)), ['Echte Analyse'])


class JoinBlockTests(TestCase):
    def test_a_recipe_with_a_join_block_is_saved(self):
        client = login(make_user('anna', role_keys=['analyst']))
        steps = [{'id': 'a', 'type': 'source', 'kind': 'heartrate'},
                 {'id': 'b', 'type': 'join', 'kind': 'answers', 'on': [{'left': 'session_id', 'right': 'session_id'}], 'how': 'left'},
                 {'id': 'c', 'type': 'chart', 'kind': 'box', 'x': 'group', 'y': 'value'}]
        response = client.post('/api/analysis/recipes/', {'name': 'Puls und Fragebogen', 'steps': steps}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(AnalysisRecipe.objects.get().steps[1]['type'], 'join')
        bad = client.post('/api/analysis/recipes/', {'name': 'x', 'steps': [steps[0], {'type': 'merge'}]}, format='json')
        self.assertEqual(bad.status_code, 400)


class BandSettingTests(TestCase):
    def setUp(self):
        self.admin = login(make_user('chef', role_keys=['admin']))
        self.analyst = login(make_user('anna', role_keys=['analyst']))

    def test_the_classic_bands_until_an_administrator_decides(self):
        FrequencyBand.objects.create(name='SMR', low_hz=12, high_hz=15)
        data = self.analyst.get('/api/analysis/bands/').data
        self.assertEqual((data['custom'], data['wanted'], [b['key'] for b in data['bands']]),
                         (False, False, ['delta', 'theta', 'alpha', 'beta', 'gamma']))
        self.assertEqual(self.analyst.patch('/api/admin/settings/', {'bands_from_masterdata': True}, format='json').status_code, 403)
        response = self.admin.patch('/api/admin/settings/', {'bands_from_masterdata': True}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(SystemSettings.load().bands_from_masterdata)
        data = self.analyst.get('/api/analysis/bands/').data
        self.assertEqual((data['custom'], data['bands']), (True, [{'key': 'smr', 'name': 'SMR', 'low': 12.0, 'high': 15.0}]))
        self.assertEqual(self.admin.get('/api/frequency-bands/in-use/').data['custom'], True)

    def test_switched_on_without_a_usable_band_the_classic_ones_stay(self):
        SystemSettings.objects.update_or_create(pk=1, defaults={'bands_from_masterdata': True})
        FrequencyBand.objects.create(name='Verkehrt', low_hz=30, high_hz=13)
        data = self.analyst.get('/api/analysis/bands/').data
        self.assertEqual((data['custom'], data['wanted'], data['left_out'], len(data['bands'])), (False, True, ['Verkehrt'], 5))


class NewBlocksTests(TestCase):
    def test_a_recipe_with_a_test_block_and_a_join_with_an_analysis_is_saved(self):
        client = login(make_user('anna', role_keys=['analyst']))
        first = client.post('/api/analysis/recipes/', {'name': 'Puls pro Person', 'steps': [{'id': 'a', 'type': 'source', 'kind': 'heartrate'}]},
                            format='json')
        self.assertEqual(first.status_code, 201, first.data)
        steps = [{'id': 'a', 'type': 'source', 'kind': 'answers'},
                 {'id': 'b', 'type': 'join', 'kind': 'analysis', 'recipe': str(first.data['id']), 'on': [{'left': 'subject', 'right': 'subject'}]},
                 {'id': 'c', 'type': 'chart', 'kind': 'scatter', 'x': 'mean', 'y': 'q1'},
                 {'id': 'd', 'type': 'test', 'kind': 'welch', 'value': 'q1', 'group': 'group', 'a': '', 'b': ''}]
        response = client.post('/api/analysis/recipes/', {'name': 'Fragebogen und Puls', 'steps': steps}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        saved = AnalysisRecipe.objects.get(pk=response.data['id']).steps
        self.assertEqual([step['type'] for step in saved], ['source', 'join', 'chart', 'test'])
        self.assertEqual(saved[1]['recipe'], str(first.data['id']))


class BlockTests(TestCase):
    def test_a_recipe_with_the_new_blocks_is_saved(self):
        client = login(make_user('anna', role_keys=['analyst']))
        steps = [{'id': 'a', 'type': 'source', 'kind': 'eeg', 'band': '__all', 'exclude': 'Störung', 'exclude_buffer': 1},
                 {'id': 'b', 'type': 'reshape', 'kind': 'wide', 'by': ['subject'], 'names': 'label', 'value': 'value'},
                 {'id': 'c', 'type': 'compute', 'kind': 'baseline', 'columns': ['value'], 'condition': 'label', 'reference': 'Ruhe'},
                 {'id': 'd', 'type': 'test', 'kind': 'wilcoxon', 'first': 'w_b_ruhe', 'second': 'w_b_lied_a'},
                 {'id': 'e', 'type': 'chart', 'kind': 'means', 'x': 'label', 'y': 'value', 'error': 'ci'}]
        response = client.post('/api/analysis/recipes/', {'name': 'Reize vergleichen', 'steps': steps}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual([step['type'] for step in response.data['steps']], ['source', 'reshape', 'compute', 'test', 'chart'])
        unknown = client.post('/api/analysis/recipes/', {'name': 'x', 'steps': [steps[0], {'id': 'z', 'type': 'pivot'}]}, format='json')
        self.assertEqual(unknown.status_code, 400)
