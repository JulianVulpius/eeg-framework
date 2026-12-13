from django.test import TestCase

from eeg_api.models import AnalysisRecipe
from eeg_api.services import learning

from .test_auth import login, make_user
from .test_iteration11 import ImportFixture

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
