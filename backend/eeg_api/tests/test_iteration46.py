from django.test import TestCase

from eeg_api.models import AnalysisRecipe, LabGuide, Role, SubjectProfile
from eeg_api.views.lab_guides import MAX_TEXT

from .test_auth import login, make_user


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


class LabGuideTests(TestCase):
    TEXT = '## Wofür ist das?\n\nDie Hauben liegen im Schrank **B 2**.\n\n1. Schrank aufschließen\n2. Haube nehmen\n'

    def setUp(self):
        self.admin = login(make_user('chef', role_keys=['admin']))
        self.analyst = login(make_user('anna', role_keys=['analyst']))
        self.lead = login(make_user('lea', role_keys=['study_lead']))

    def test_the_administration_writes_everybody_reads(self):
        made = self.admin.post('/api/lab-guides/', {'title': ' Wo die Hauben liegen ', 'summary': 'Schrank B 2', 'text': self.TEXT}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.assertEqual(made.data['title'], 'Wo die Hauben liegen')
        self.assertTrue(made.data['published'])
        self.assertEqual(made.data['changed_by_name'], 'chef')
        listed = self.analyst.get('/api/lab-guides/')
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([guide['title'] for guide in listed.data], ['Wo die Hauben liegen'])
        self.assertEqual(listed.data[0]['text'], self.TEXT.strip())
        guide = f"/api/lab-guides/{made.data['id']}/"
        self.assertEqual(self.analyst.get(guide).status_code, 200)
        self.assertEqual(self.analyst.post('/api/lab-guides/', {'title': 'x', 'text': 'y'}, format='json').status_code, 403)
        self.assertEqual(self.analyst.patch(guide, {'title': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.analyst.delete(guide).status_code, 403)
        refused = self.analyst.post('/api/lab-guides/', {'title': 'x', 'text': 'y'}, format='json')
        self.assertEqual(refused.data.get('error_code'), 'PERMISSION_DENIED', refused.data)
        changed = self.admin.patch(guide, {'summary': 'Schrank B 2, zweites Fach'}, format='json')
        self.assertEqual(changed.status_code, 200, changed.data)
        self.assertEqual(self.admin.get(f'{guide}delete-preview/').status_code, 200)
        self.assertEqual(self.admin.delete(guide).status_code, 204)
        self.assertEqual(LabGuide.objects.count(), 0)

    def test_a_draft_is_only_seen_by_those_who_write(self):
        draft = self.admin.post('/api/lab-guides/', {'title': 'Entwurf', 'text': self.TEXT, 'published': False}, format='json')
        self.assertEqual(draft.status_code, 201, draft.data)
        self.assertEqual(len(self.admin.get('/api/lab-guides/').data), 1)
        self.assertEqual(self.analyst.get('/api/lab-guides/').data, [])
        self.assertEqual(len(self.lead.get('/api/lab-guides/').data), 1)
        self.assertEqual(self.analyst.get(f"/api/lab-guides/{draft.data['id']}/").status_code, 404)

    def test_who_writes_is_a_right_every_lab_sets_in_its_roles(self):
        self.assertEqual(Role.objects.get(key='study_lead').permissions.get('guides'), 'edit')
        made = self.lead.post('/api/lab-guides/', {'title': 'Messraum', 'text': self.TEXT}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        guide = f"/api/lab-guides/{made.data['id']}/"
        self.assertEqual(self.lead.patch(guide, {'summary': 'Raum 2.14'}, format='json').status_code, 200)
        self.assertEqual(self.lead.delete(guide).status_code, 403)
        role = Role.objects.get(key='study_lead')
        role.permissions = {**role.permissions, 'guides': 'none'}
        role.save()
        self.assertEqual(self.lead.patch(guide, {'summary': 'x'}, format='json').status_code, 403)
        self.assertEqual(self.lead.get(guide).status_code, 200)
        keeper = Role.objects.create(name='Laborpflege', permissions={'guides': 'delete'})
        client = login(make_user('lars', roles=[keeper]))
        self.assertEqual(client.patch(guide, {'summary': 'Raum 2.15'}, format='json').status_code, 200)
        self.assertEqual(client.delete(guide).status_code, 204)
        saved = self.admin.patch(f'/api/roles/{keeper.id}/', {'permissions': {'guides': 'edit'}}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(self.admin.patch(f'/api/roles/{keeper.id}/', {'permissions': {'handbuch': 'edit'}}, format='json').status_code, 400)

    def test_what_is_refused_is_said_in_words(self):
        empty = self.admin.post('/api/lab-guides/', {'title': '  ', 'text': '   '}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(set(empty.data), {'title', 'text'})
        long = self.admin.post('/api/lab-guides/', {'title': 'Lang', 'text': 'x' * (MAX_TEXT + 1)}, format='json')
        self.assertEqual(long.status_code, 400)
        self.assertIn('text', long.data)
        fits = self.admin.post('/api/lab-guides/', {'title': 'Lang', 'text': 'x' * MAX_TEXT}, format='json')
        self.assertEqual(fits.status_code, 201)
        risky = self.admin.post('/api/lab-guides/', {'title': 'HTML', 'text': '<script>alert(1)</script>\r\n**fett**'}, format='json')
        self.assertEqual(risky.status_code, 201)
        self.assertEqual(risky.data['text'], '<script>alert(1)</script>\n**fett**')

    def test_no_account_and_subject_accounts_read_nothing(self):
        from rest_framework.test import APIClient
        self.admin.post('/api/lab-guides/', {'title': 'Intern', 'text': self.TEXT}, format='json')
        self.assertIn(APIClient().get('/api/lab-guides/').status_code, (401, 403))
        subject_user = make_user('proband')
        SubjectProfile.objects.create(identifier='P-001', user=subject_user)
        self.assertEqual(login(subject_user).get('/api/lab-guides/').status_code, 403)
        self.assertEqual(login(make_user('neu')).get('/api/lab-guides/').status_code, 200)
