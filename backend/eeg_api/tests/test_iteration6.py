from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from eeg_api.models import (
    AuditLogEntry,
    Component,
    ComponentType,
    Event,
    EventGroup,
    EventRole,
    EventStaffAssignment,
    MetaDataDefinition,
    MetaDataGroup,
    MetaDataGroupDefinition,
    Page,
    PageComponent,
    PageGroupPage,
    Role,
)
from .fixtures import StudyFixtureMixin, logged_in_client
from .test_auth import PASSWORD, login, make_user

User = get_user_model()


class PersonalDataTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.subject.firstname, self.subject.lastname = 'Ada', 'Lovelace'
        self.subject.save()

    def test_names_need_the_personal_data_right(self):
        analyst = login(make_user('ana', ['analyst']))
        data = analyst.get(f'/api/subjects/{self.subject.id}/').data
        self.assertIsNone(data['firstname'])
        self.assertTrue(data['personal_hidden'])
        lead = login(make_user('leo', ['study_lead']))
        self.assertEqual(lead.get(f'/api/subjects/{self.subject.id}/').data['lastname'], 'Lovelace')

    def test_saving_without_edit_right_keeps_the_names(self):
        role = Role.objects.create(name='Subjects only', permissions={'subjects': 'edit', 'personal_data': 'view'})
        client = login(make_user('sam', roles=[role]))
        response = client.patch(f'/api/subjects/{self.subject.id}/', {'firstname': 'X', 'gender': 'F'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.subject.refresh_from_db()
        self.assertEqual((self.subject.firstname, self.subject.gender), ('Ada', 'F'))


class StudyRoleTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.other_event = Event.objects.create(name='Other Study')
        self.lead_role = EventRole.objects.create(event=self.event, name='Lead here', permissions={'studies': 'edit'})
        self.user = make_user('tom', ['experimenter'])
        EventStaffAssignment.objects.create(user=self.user, role=self.lead_role)
        self.client_tom = login(self.user)

    def test_study_role_adds_rights_only_in_its_study(self):
        ok = self.client_tom.patch(f'/api/events/{self.event.id}/', {'description': 'mine'}, format='json')
        self.assertEqual(ok.status_code, 200, ok.data)
        other = self.client_tom.patch(f'/api/events/{self.other_event.id}/', {'description': 'x'}, format='json')
        self.assertEqual(other.status_code, 403)
        new_group = self.client_tom.post('/api/event-management/groups/', {'event': self.event.id, 'name': 'C'}, format='json')
        self.assertEqual(new_group.status_code, 201, new_group.data)
        foreign = self.client_tom.post('/api/event-management/groups/', {'event': self.other_event.id, 'name': 'C'}, format='json')
        self.assertEqual(foreign.status_code, 403)
        self.assertEqual(self.client_tom.delete(f'/api/events/{self.event.id}/').status_code, 403)

    def test_group_role_only_for_its_group(self):
        runner_role = EventRole.objects.create(event=self.event, name='Runs A', permissions={'sessions': 'delete'})
        EventStaffAssignment.objects.create(user=self.user, role=runner_role, event_group=self.group_a)
        in_a = self.make_session(phase=self.phase_a_intro)
        in_b = self.make_session(phase=self.phase_b_intro)
        self.assertEqual(self.client_tom.delete(f'/api/sessions/{in_b.id}/?confirm=S001').status_code, 403)
        self.assertEqual(self.client_tom.delete(f'/api/sessions/{in_a.id}/?confirm=S001').status_code, 204)

    def test_nobody_hands_out_more_than_they_have(self):
        too_much = self.client_tom.post('/api/event-management/roles/', {
            'event': self.event.id, 'name': 'Boss', 'permissions': {'sessions': 'delete'}}, format='json')
        self.assertEqual(too_much.status_code, 400)
        fine = self.client_tom.post('/api/event-management/roles/', {
            'event': self.event.id, 'name': 'Helper', 'permissions': {'sessions': 'edit'}}, format='json')
        self.assertEqual(fine.status_code, 201, fine.data)
        wrong_area = logged_in_client().post('/api/event-management/roles/', {
            'event': self.event.id, 'name': 'X', 'permissions': {'users': 'edit'}}, format='json')
        self.assertEqual(wrong_area.status_code, 400)

    def test_me_lists_the_study_roles(self):
        me = self.client_tom.get('/api/auth/me/').data
        self.assertEqual(me['study_grants'][0]['event'], self.event.id)
        self.assertEqual(me['study_grants'][0]['levels'], {'studies': 'edit'})


class SubjectAccountTests(StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        form_type, _ = ComponentType.objects.get_or_create(identifier='METADATA_FORM', defaults={'name': 'Form'})
        self.question = MetaDataDefinition.objects.create(name='Mood', expected_data_type='STRING')
        self.form = MetaDataGroup.objects.create(name='Mood check')
        MetaDataGroupDefinition.objects.create(group=self.form, definition=self.question, order=1)
        self.subject_comp = Component.objects.create(name='Mood', component_type=form_type,
                                                     parameter={'metadata_group_id': self.form.id})
        self.team_comp = Component.objects.create(name='Team notes', component_type=form_type,
                                                  parameter={'metadata_group_id': self.form.id})
        subject_page = Page.objects.create(name='For the subject', scope='SUBJECT')
        team_page = Page.objects.create(name='For the team', scope='ADMIN')
        PageComponent.objects.create(page=subject_page, component=self.subject_comp, order=1)
        PageComponent.objects.create(page=team_page, component=self.team_comp, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=subject_page, order=1)
        PageGroupPage.objects.create(page_group=self.intro, page=team_page, order=2)

    def make_account(self):
        response = self.client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'new'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        password = response.data['initial_password']
        client = APIClient()
        client.post('/api/auth/login/', {'username': 'S001', 'password': password}, format='json')
        client.post('/api/auth/change-password/', {'old_password': password, 'new_password': PASSWORD}, format='json')
        return client

    def answer(self, client, session_id, component):
        return client.post(f'/api/sessions/{session_id}/save_metadata/', {
            'group_id': self.form.id, 'component_id': component.id,
            'values': [{'definition_id': self.question.id, 'value': 'good'}]}, format='json')

    def test_subject_fills_in_own_pages_only(self):
        session_id = self.launch(self.group_a, self.intro, subject_entry=True).data['id']
        other = self.launch(self.group_b, self.intro).data['id']
        subject = self.make_account()

        me = subject.get('/api/auth/me/').data
        self.assertTrue(me['subject_only'])
        self.assertEqual(me['subject']['identifier'], 'S001')
        my = subject.get('/api/my/data/').data
        rows = {row['id']: row for row in my['sessions']}
        self.assertEqual(rows[session_id]['status'], 'open')
        self.assertEqual(rows[other]['status'], 'team')

        blueprint = subject.get(f'/api/sessions/{session_id}/blueprint/?scope=ALL').data
        self.assertEqual([p['name'] for p in blueprint['pages']], ['For the subject'])
        self.assertIsNone(blueprint['event_group_name'])
        self.assertEqual(self.answer(subject, session_id, self.subject_comp).status_code, 200)
        self.assertEqual(self.answer(subject, session_id, self.team_comp).status_code, 400)

        self.assertEqual(subject.get(f'/api/sessions/{other}/blueprint/').status_code, 403)
        for url in ('/api/events/', '/api/subjects/', f'/api/sessions/{session_id}/'):
            denied = subject.get(url)
            self.assertEqual(denied.status_code, 403, url)
            self.assertEqual(denied.data['error_code'], 'SUBJECT_ACCOUNT')

        answers = subject.get(f'/api/my/sessions/{session_id}/answers/').data
        self.assertEqual(answers['forms'][0]['answers'][0]['answer'], 'good')
        report = self.client.get(f'/api/sessions/{session_id}/report/').data
        self.assertTrue(report['metadata_groups'][0]['entered_by_subject'])
        self.assertEqual(report['performed_by'], 'test-admin')

    def test_linking_needs_user_management(self):
        client = login(make_user('vera', ['study_lead']))
        response = client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'new'}, format='json')
        self.assertEqual(response.status_code, 403)
        account = User.objects.create_user(username='later')
        linked = self.client.post(f'/api/subjects/{self.subject.id}/account/', {'mode': 'link', 'user': account.id},
                                  format='json')
        self.assertEqual(linked.status_code, 200, linked.data)
        self.assertEqual(linked.data['subject']['account']['username'], 'later')
        self.assertEqual(self.client.patch(f'/api/subjects/{self.subject.id}/', {'user': None}, format='json')
                         .data['account']['username'], 'later')
        unlinked = self.client.post(f'/api/subjects/{self.subject.id}/account/unlink/', {'deactivate': True},
                                    format='json')
        self.assertIsNone(unlinked.data['subject']['account'])
        self.assertFalse(User.objects.get(pk=account.pk).is_active)


class AuditLogTests(StudyFixtureMixin, TestCase):

    def test_sensitive_actions_are_logged(self):
        make_user('wim', ['experimenter'])
        APIClient().post('/api/auth/login/', {'username': 'wim', 'password': 'wrong'}, format='json')
        self.assertTrue(AuditLogEntry.objects.filter(action='login_failed', target_label='wim').exists())
        group = EventGroup.objects.create(event=self.event, name='Spare')
        self.assertEqual(self.client.delete(f'/api/event-management/groups/{group.id}/').status_code, 204)
        entry = AuditLogEntry.objects.get(action='deleted', target_type='EventGroup')
        self.assertEqual((entry.target_label, entry.username), ('Spare (Test Study)', 'test-admin'))
        self.client.get('/api/export/sessions/', {'layout': 'wide'})
        self.assertTrue(AuditLogEntry.objects.filter(action='export').exists())

        listing = self.client.get('/api/audit-log/', {'action': 'deleted'}).data
        self.assertEqual(listing['count'], 1)
        self.assertIn('export', listing['actions'])
        self.assertEqual(login(make_user('xia', ['experimenter'])).get('/api/audit-log/').status_code, 403)


class ViewAsRoleTests(TestCase):

    def test_admin_sees_the_app_as_one_role(self):
        admin = make_user('yara', ['admin'])
        client = login(admin)
        role = Role.objects.get(key='experimenter')
        started = client.post('/api/auth/view-as/', {'role': role.id}, format='json')
        self.assertEqual(started.status_code, 200, started.data)
        self.assertFalse(started.data['is_admin'])
        self.assertEqual(started.data['view_as']['name'], role.name)
        self.assertEqual(client.get('/api/users/').status_code, 403)
        self.assertEqual(client.get('/api/stimuli/').status_code, 200)
        ended = client.post('/api/auth/view-as/', {'role': None}, format='json')
        self.assertTrue(ended.data['is_admin'])
        self.assertEqual(client.get('/api/users/').status_code, 200)
        self.assertEqual(AuditLogEntry.objects.filter(action__in=['view_as_started', 'view_as_ended']).count(), 2)

        other = login(make_user('zoe', ['study_lead']))
        self.assertEqual(other.post('/api/auth/view-as/', {'role': role.id}, format='json').status_code, 403)
