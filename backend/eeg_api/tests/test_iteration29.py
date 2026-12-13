from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import (
    Component,
    MetaDataDefinition,
    MetaDataGroup,
    MetaDataValue,
    Role,
    SubjectProfile,
    SystemSettings,
    TriggerGroup,
)
from eeg_api.password_policy import password_problems, username_problems
from eeg_api.services import learning, templates
from eeg_api.services.accounts import generate_password, get_profile

from .test_auth import PASSWORD, login, make_user

User = get_user_model()


def rules(**changes):
    settings = SystemSettings.load()
    for key, value in changes.items():
        setattr(settings, key, value)
    settings.save()


class PasswordRuleTests(TestCase):

    def setUp(self):
        self.admin = make_user('chefin', role_keys=['admin'])

    def test_the_default_keeps_the_rule_of_before(self):
        self.assertEqual(password_problems('kurz'), ['The password needs at least 8 characters.'])
        self.assertEqual(password_problems('achtlang'), [])
        self.assertEqual(username_problems('ab'), ['The user name needs at least 3 characters.'])
        state = APIClient().get('/api/auth/state/').data
        self.assertEqual(state['password_rules'], {'min_length': 8, 'require_digit': False, 'require_mixed_case': False,
                                                   'require_special': False, 'username_min_length': 3})

    def test_stricter_rules_apply_to_a_new_password_with_a_message_in_the_page_language(self):
        rules(password_min_length=12, password_require_digit=True, password_require_mixed_case=True,
              password_require_special=True)
        client = login(self.admin)
        answer = client.post('/api/auth/change-password/', {'old_password': PASSWORD, 'new_password': 'nurkleinbuchstaben'},
                             format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(answer.status_code, 400)
        text = ' '.join(answer.data['new_password'])
        for part in ('mindestens eine Ziffer', 'Groß- und Kleinbuchstaben', 'Sonderzeichen'):
            self.assertIn(part, text)
        good = client.post('/api/auth/change-password/', {'old_password': PASSWORD, 'new_password': 'Labor-EEG-2026!'},
                           format='json')
        self.assertEqual(good.status_code, 200, good.data)
        me = client.get('/api/auth/me/').data
        self.assertTrue(me['password_rules']['require_special'])

    def test_an_existing_password_stays_valid_under_new_rules(self):
        rules(password_min_length=40)
        self.assertTrue(APIClient().login(username='chefin', password=PASSWORD))

    def test_user_names_follow_the_rule_for_staff_subjects_and_the_first_account(self):
        rules(username_min_length=5)
        client = login(self.admin)
        short = client.post('/api/users/', {'username': 'abc', 'roles': []}, format='json', HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(short.status_code, 400)
        self.assertIn('mindestens 5 Zeichen', ' '.join(short.data['username']))
        self.assertEqual(client.post('/api/users/', {'username': 'abcde', 'roles': []}, format='json').status_code, 201)
        subject = SubjectProfile.objects.create(identifier='P-1')
        answer = client.post(f'/api/subjects/{subject.id}/account/', {'mode': 'new'}, format='json')
        self.assertEqual(answer.status_code, 400)
        self.assertIn('username', answer.data)
        old = User.objects.create_user(username='ab', password=PASSWORD)
        changed = client.patch(f'/api/users/{old.id}/', {'first_name': 'Al'}, format='json')
        self.assertEqual(changed.status_code, 200, changed.data)

    def test_the_first_administrator_follows_the_rules_too(self):
        User.objects.all().delete()
        rules(username_min_length=4, password_min_length=10)
        client = APIClient()
        self.assertEqual(client.post('/api/auth/setup/', {'username': 'ann', 'password': 'Lang-genug-1'}, format='json').status_code, 400)
        self.assertEqual(client.post('/api/auth/setup/', {'username': 'anna', 'password': 'zu-kurz'}, format='json').status_code, 400)
        self.assertEqual(client.post('/api/auth/setup/', {'username': 'anna', 'password': 'Lang-genug-1'}, format='json').status_code, 201)

    def test_start_passwords_follow_the_rules(self):
        rules(password_min_length=20, password_require_special=True)
        for _ in range(20):
            password = generate_password()
            self.assertGreaterEqual(len(password), 20)
            self.assertEqual(password_problems(password), [])
        rules(password_min_length=8, password_require_special=False)
        self.assertEqual(len(generate_password()), 12)

    def test_the_settings_page_changes_the_rules_within_their_limits(self):
        client = login(self.admin)
        page = client.get('/api/admin/settings/').data
        self.assertEqual(page['password_min_length'], 8)
        too_short = client.put('/api/admin/settings/', {'password_min_length': 5}, format='json')
        self.assertEqual(too_short.status_code, 400)
        self.assertIn('password_min_length', too_short.data)
        saved = client.put('/api/admin/settings/', {'password_min_length': 10, 'password_require_digit': True,
                                                     'username_min_length': 4}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(SystemSettings.load().password_rules()['min_length'], 10)
        helper = make_user('helfer', role_keys=['experimenter'])
        self.assertEqual(login(helper).put('/api/admin/settings/', {'password_min_length': 6}, format='json').status_code, 403)


class PreferenceTests(TestCase):
    def setUp(self):
        self.user = make_user('anna', role_keys=['experimenter'])
        self.client = login(self.user)

    def test_defaults_come_with_auth_me_and_only_differences_are_stored(self):
        me = self.client.get('/api/auth/me/').data
        self.assertEqual(me['preferences'], {'toast_position': 'top-right', 'toast_duration': 'normal',
                                             'font_scale': 'normal', 'density': 'comfortable', 'motion': 'system',
                                             'id_column': 'hidden'})
        answer = self.client.patch('/api/auth/me/', {'preferences': {'toast_position': 'bottom-center', 'font_scale': 'large'}},
                                   format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data['preferences']['toast_position'], 'bottom-center')
        self.assertEqual(get_profile(self.user).preferences, {'toast_position': 'bottom-center', 'font_scale': 'large'})
        back = self.client.patch('/api/auth/me/', {'preferences': {'toast_position': 'top-right'}}, format='json')
        self.assertEqual(back.data['preferences']['toast_position'], 'top-right')
        self.assertEqual(get_profile(self.user).preferences, {'font_scale': 'large'})

    def test_unknown_settings_and_values_are_refused(self):
        for bad in ({'colour': 'pink'}, {'density': 'tiny'}, 'large'):
            answer = self.client.patch('/api/auth/me/', {'preferences': bad}, format='json', HTTP_ACCEPT_LANGUAGE='de')
            self.assertEqual(answer.status_code, 400, bad)
        self.assertEqual(get_profile(self.user).preferences, {})

    def test_preferences_belong_to_the_account(self):
        self.client.patch('/api/auth/me/', {'preferences': {'density': 'compact'}}, format='json')
        other = make_user('bert', role_keys=['experimenter'])
        self.assertEqual(login(other).get('/api/auth/me/').data['preferences']['density'], 'comfortable')


class TutorialStateTests(TestCase):
    def setUp(self):
        self.user = make_user('anna', role_keys=['study_lead'])
        self.client = login(self.user)

    def test_the_hint_is_kept_per_account(self):
        state = self.client.get('/api/tutorial/').data['tutorial']
        self.assertEqual(sorted(state), ['dismissed', 'done', 'help_hint_seen', 'welcome_seen'])
        self.assertFalse(state['help_hint_seen'])
        answer = self.client.patch('/api/tutorial/', {'help_hint_seen': True}, format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertTrue(self.client.get('/api/auth/me/').data['tutorial']['help_hint_seen'])

    def test_the_old_way_and_version_are_ignored(self):
        answer = self.client.patch('/api/tutorial/', {'mode': 'guided', 'seen_version': '0.29.0'}, format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertNotIn('mode', answer.data['tutorial'])
        self.assertNotIn('seen_version', answer.data['tutorial'])

    def test_nonsense_is_refused(self):
        self.assertEqual(self.client.patch('/api/tutorial/', {'done': ['Nicht erlaubt!']}, format='json').status_code, 400)


class LearningPathTests(TestCase):

    def setUp(self):
        self.anna = make_user('anna', role_keys=['study_lead'])
        self.bert = make_user('bert', role_keys=['study_lead'])

    def make(self, user, prefix):
        client = login(user)
        definition = client.post('/api/metadata/definitions/', {'name': f'{prefix}: Müdigkeit', 'expected_data_type': 'STRING'},
                                 format='json')
        self.assertEqual(definition.status_code, 201, definition.data)
        page = client.post('/api/pages/', {'name': f'{prefix}: Seite 1', 'scope': 'ALL'}, format='json')
        self.assertIn(page.status_code, (200, 201), page.data)
        subject = client.post('/api/subjects/', {'identifier': f'LP-{user.username}'}, format='json')
        self.assertEqual(subject.status_code, 201, subject.data)
        return client

    def test_only_own_entries_with_the_prefix_go(self):
        client = self.make(self.anna, 'Lernpfad')
        self.make(self.bert, 'Lernpfad')
        login(self.anna).post('/api/metadata/definitions/', {'name': 'Echte Frage', 'expected_data_type': 'STRING'}, format='json')
        preview = client.get('/api/tutorial/learning/').data
        self.assertEqual(preview['counts']['questions'], 1)
        self.assertEqual(preview['counts']['pages'], 1)
        self.assertEqual(preview['counts']['subjects'], 1)
        self.assertEqual(preview['counts']['roles'], 0)
        answer = client.delete('/api/tutorial/learning/')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data['deleted'], 3)
        self.assertEqual(answer.data['total'], 0)
        self.assertTrue(MetaDataDefinition.objects.filter(name='Echte Frage').exists())
        self.assertTrue(MetaDataDefinition.objects.filter(name='Lernpfad: Müdigkeit', created_by=self.bert).exists())
        self.assertTrue(SubjectProfile.objects.filter(identifier='LP-bert').exists())
        self.assertFalse(SubjectProfile.objects.filter(identifier='LP-anna').exists())

    def test_english_names_count_as_well_and_roles_go_for_administrators(self):
        admin = make_user('chefin', role_keys=['admin'])
        client = login(admin)
        client.post('/api/metadata/definitions/', {'name': 'Learning path: tiredness', 'expected_data_type': 'STRING'}, format='json')
        Role.objects.create(name='Lernpfad: Hilfskraft', permissions={'sessions': 'edit'})
        counts = learning.preview(admin)['counts']
        self.assertEqual((counts['questions'], counts['roles']), (1, 1))
        learning.remove(admin)
        self.assertFalse(Role.objects.filter(name='Lernpfad: Hilfskraft').exists())

    def test_a_form_still_used_elsewhere_is_kept_and_named(self):
        client = login(self.anna)
        form = client.post('/api/metadata/groups/', {'name': 'Lernpfad: Tagesform'}, format='json')
        self.assertEqual(form.status_code, 201, form.data)
        text_type = templates._component_type('METADATA_FORM')
        Component.objects.create(name='Echter Fragebogen', component_type=text_type, parameter={'metadata_group_id': form.data['id']})
        deleted, kept = learning.remove(self.anna)
        self.assertEqual(deleted, 0)
        self.assertEqual(len(kept), 1)
        self.assertTrue(MetaDataGroup.objects.filter(name='Lernpfad: Tagesform').exists())


class TemplateTests(TestCase):
    def setUp(self):
        self.lead = make_user('leitung', role_keys=['study_lead'])
        self.client = login(self.lead)

    def test_the_page_lists_the_packs_and_adds_them_once(self):
        listing = self.client.get('/api/templates/').data
        self.assertEqual({p['id'] for p in listing}, set(templates.PACKS))
        self.assertTrue(all(p['allowed'] and not p['added'] for p in listing))
        answer = self.client.post('/api/templates/', {'packs': ['demographics', 'day_form', 'consent', 'texts', 'markers']},
                                  format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        self.assertEqual(set(answer.data['created']), {'demographics', 'day_form', 'consent', 'texts', 'markers'})
        day = MetaDataGroup.objects.get(name='Vorlage – Tagesform vor der Messung')
        caffeine = day.definitions.get(name='Koffein heute') if hasattr(day, 'definitions') else \
            MetaDataDefinition.objects.get(name='Koffein heute')
        self.assertEqual(caffeine.expected_data_type, 'MULTI_CHOICE')
        self.assertIn('Energydrink', caffeine.choices)
        consent = Component.objects.get(name='Vorlage – Einverständnis – Zustimmung')
        self.assertEqual(MetaDataGroup.objects.get(pk=consent.parameter['metadata_group_id']).name, 'Vorlage – Einverständnis')
        markers = TriggerGroup.objects.get(name='Vorlage – Standard-Marker')
        self.assertEqual(set(markers.default_roles), set(TriggerGroup.ROLE_KEYS))
        self.assertEqual(markers.hotkey_mappings.get().key_code, 'm')
        again = self.client.post('/api/templates/', {'packs': ['demographics']}, format='json')
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data['skipped'], {'demographics': 'exists'})
        self.assertEqual(MetaDataGroup.objects.filter(name='Vorlage – Soziodemografie').count(), 1)

    def test_names_come_in_the_language_of_the_account_and_existing_questions_are_not_touched(self):
        MetaDataDefinition.objects.create(name='Age (years)', expected_data_type='STRING')
        profile = get_profile(self.lead)
        profile.language = 'en'
        profile.save()
        self.client.post('/api/templates/', {'packs': ['demographics']}, format='json')
        self.assertTrue(MetaDataGroup.objects.filter(name='Template – Demographics').exists())
        self.assertEqual(MetaDataDefinition.objects.get(name='Age (years)').expected_data_type, 'STRING')
        self.assertTrue(MetaDataDefinition.objects.filter(name='Age (years) (2)', expected_data_type='INTEGER').exists())
        self.assertTrue(templates.is_added('demographics'))

    def test_rights_of_the_areas_decide(self):
        role = Role.objects.create(name='Nur Studien', permissions={'studies': 'edit', 'metadata': 'edit'})
        user = make_user('studien', roles=[role])
        answer = login(user).post('/api/templates/', {'packs': ['markers', 'after_form']}, format='json')
        self.assertEqual(answer.data['skipped'], {'markers': 'no_right'})
        self.assertIn('after_form', answer.data['created'])
        reader = make_user('leser', role_keys=['analyst'])
        self.assertEqual(login(reader).post('/api/templates/', {'packs': ['texts']}, format='json').status_code, 403)
        self.assertEqual(self.client.post('/api/templates/', {'packs': ['nonsense']}, format='json').status_code, 400)


class PracticeCaffeineTests(TestCase):
    def test_the_practice_study_asks_for_caffeine_as_a_multiple_choice(self):
        user = make_user('anna', role_keys=['experimenter'])
        answer = login(user).post('/api/tutorial/practice/', {}, format='json')
        self.assertEqual(answer.status_code, 201, answer.data)
        question = MetaDataDefinition.objects.get(name__startswith='Übung – Koffein heute')
        self.assertEqual(question.expected_data_type, 'MULTI_CHOICE')
        self.assertIn('Grüner Tee', question.choices)
        stored = MetaDataValue.objects.get(definition=question)
        self.assertIn('Kaffee', stored.value)
