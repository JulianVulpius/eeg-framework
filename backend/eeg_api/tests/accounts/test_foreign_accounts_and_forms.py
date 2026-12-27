from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from eeg_api.models import (
    AuditLogEntry, EntityMetaDataRegistry, Event, EventGroup, EventGroupPageGroup, EventRole, EventStaffAssignment, Location,
    MetaDataGroup, MetaDataGroupCategory, MetaDataGroupInstance, MetaDataValue, Recording, Role, Session, SubjectProfile,
    UserProfile,
)
from eeg_api.services.forms.answer_values import upsert_metadata_values
from eeg_api.tests.fixtures import PASSWORD, PlanMixin, TempMediaMixin, login, make_user


User = get_user_model()


class FormFixture(TempMediaMixin, PlanMixin):

    def setUp(self):
        super().setUp()
        self.note = self.question('Notiz', 'STRING')
        self.notes = self.form('Zusatz', self.note)
        self.session = self.make_session()
        self.forms = {type(owner): self.fill(owner) for owner in (self.session, self.subject, self.location)}

    def allow(self, *models):
        self.notes.category = MetaDataGroupCategory.objects.create(name='Extra')
        self.notes.save()
        kinds = {model: ContentType.objects.get_for_model(model) for model in models}
        for kind in kinds.values():
            EntityMetaDataRegistry.objects.create(target_table=kind, allowed_category=self.notes.category)
        return kinds

    def fill(self, owner):
        kind = ContentType.objects.get_for_model(owner)
        form = MetaDataGroupInstance.objects.create(group=self.notes, content_type=kind, object_id=owner.pk)
        upsert_metadata_values(form, [{'definition': self.note.id, 'value': 'vorher'}])
        return form


class ForeignFormTests(FormFixture, TestCase):

    def changes(self, client, form):
        url, location = f'/api/metadata-instances/{form.id}/', ContentType.objects.get_for_model(Location).id
        values = {'values': [{'definition': self.note.id, 'value': 'nachher'}]}
        yield client.put(f'{url}update-manual-instance/', values, format='json')
        yield client.put(f'{url}update-manual-instance/', {**values, 'content_type': location}, format='json')
        yield client.patch(url, {'group': self.notes.id}, format='json')
        yield client.patch(url, {'content_type': location, 'object_id': self.location.id}, format='json')
        yield client.delete(url)
        yield client.delete(url, {'content_type': location}, format='json')

    def test_the_right_for_forms_does_not_reach_the_answers_of_sessions_and_subjects(self):
        client = login(make_user('ina', roles=[Role.objects.create(name='Formulare', permissions={
            'metadata': 'delete', 'masterdata': 'delete', 'sessions': 'view', 'subjects': 'view'})]))
        for model in (Session, SubjectProfile):
            self.assertEqual([answer.status_code for answer in self.changes(client, self.forms[model])], [403] * 6, model)
            form = MetaDataGroupInstance.objects.get(pk=self.forms[model].pk)
            self.assertEqual((form.content_type.model_class(), form.values.get().value), (model, 'vorher'))

    def test_answers_of_sessions_are_shown_only_to_those_who_may_see_sessions(self):
        kinds = {model: ContentType.objects.get_for_model(model).id for model in self.forms}
        shown = {}
        for name in ('stimuli', 'studies', 'subjects', 'sessions', 'reports'):
            client = login(make_user(name, roles=[Role.objects.create(name=f'Nur {name}', permissions={name: 'view'})]))
            rows = client.get('/api/metadata-instances/').data
            shown[name] = {model for model, kind in kinds.items() if any(row['content_type'] == kind for row in rows)}
            opened = client.get(f'/api/metadata-instances/{self.forms[Session].id}/').status_code
            used = client.get('/api/metadata-instances/used-ids/', {'content_type': kinds[Session]}).data['definition_ids']
            self.assertEqual((opened, used), (200, [self.note.id]) if Session in shown[name] else (404, []), name)
        both = {Session, SubjectProfile, Location}
        self.assertEqual(shown, {'stimuli': {Location}, 'studies': both - {Session}, 'subjects': both - {Session},
                                 'sessions': both, 'reports': both})

    def test_the_right_for_the_table_decides(self):
        only_forms = login(make_user('ina', roles=[Role.objects.create(name='Formulare', permissions={'metadata': 'delete'})]))
        tables = login(make_user('tom', roles=[Role.objects.create(name='Stammdaten', permissions={'masterdata': 'delete'})]))
        url = f'/api/metadata-instances/{self.forms[Location].id}/'
        self.assertEqual(only_forms.delete(url).status_code, 403)
        changed = tables.put(f'{url}update-manual-instance/', {'values': [{'definition': self.note.id, 'value': 'nachher'}]}, format='json')
        self.assertEqual((changed.status_code, self.forms[Location].values.get().value), (200, 'nachher'))
        self.assertEqual(tables.delete(url).status_code, 204)
        self.assertEqual(MetaDataValue.objects.count(), 2)


class LastChangeTests(FormFixture, TestCase):

    def test_an_answer_names_who_changed_it_last(self):
        form, ina = self.forms[Session], make_user('ina', ['experimenter'])
        self.assertIsNone(form.changed_by)
        body = {'group_id': self.notes.id, 'values': [{'definition_id': self.note.id, 'value': 'nachher'}]}
        form.component = self.component('METADATA_FORM', 'Zusatz', {'metadata_group_id': self.notes.id})
        form.save()
        self.page('Seite', form.component)
        saved = login(ina).post(f'/api/sessions/{self.session.id}/save_metadata/', {**body, 'component_id': form.component_id}, format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        changed = MetaDataGroupInstance.objects.get(pk=form.pk)
        self.assertEqual((changed.values.get().value, changed.changed_by), ('nachher', ina))


class StudyRoleFormTests(FormFixture, TestCase):

    def test_a_study_role_reaches_the_forms_of_its_own_study_only(self):
        other = Event.objects.create(name='Andere Studie')
        elsewhere = self.make_session(phase=EventGroupPageGroup.objects.create(
            event_group=EventGroup.objects.create(name='Gruppe', event=other), page_group=self.intro))
        ina = make_user('ina', roles=[Role.objects.create(name='Schaut zu', permissions={'studies': 'view', 'sessions': 'view'})])
        lead = EventRole.objects.create(event=self.event, name='Leitung', permissions={'studies': 'edit', 'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=ina, role=lead)
        client, kinds = login(ina), self.allow(Event, Session)
        for own, foreign in ((self.event, other), (self.session, elsewhere)):
            for owner, expected in ((own, (201, 200)), (foreign, (403, 403))):
                added = client.post('/api/metadata-instances/', {
                    'group': self.notes.id, 'content_type': kinds[type(owner)].id, 'object_id': owner.pk}, format='json')
                form = self.fill(owner)
                changed = client.put(f'/api/metadata-instances/{form.id}/update-manual-instance/', {
                    'values': [{'definition': self.note.id, 'value': 'nachher'}]}, format='json')
                self.assertEqual((added.status_code, changed.status_code), expected, f'{owner}: {added.data} {changed.data}')


class AdministratorAccountTests(TestCase):

    def test_who_manages_accounts_cannot_take_over_an_administrator(self):
        manager = login(make_user('konten', roles=[Role.objects.create(name='Kontenpflege', permissions={'users': 'delete'})]))
        chief = make_user('chef', ['admin'])
        owner = User.objects.create_superuser('besitz', password=PASSWORD)
        helper = make_user('neu')
        for user in (chief, owner, helper):
            UserProfile.objects.update_or_create(user=user, defaults={'totp_secret': 'GEZDGNBV', 'totp_since': user.date_joined})
        for user, expected in ((chief, 403), (owner, 403), (helper, 200)):
            url = f'/api/users/{user.pk}/'
            codes = [manager.patch(url, body, format='json').status_code for body in (
                {'external_id': f'{user.pk}@uni.de'}, {'email': 'x@uni.de'}, {'username': f'anders{user.pk}'}, {'is_active': False})]
            codes += [manager.post(f'{url}{action}/').status_code for action in ('reset-password', 'reset-two-factor')]
            self.assertEqual(codes, [expected] * 6, user.username)
            after = User.objects.select_related('profile').get(pk=user.pk)
            untouched = expected == 403
            self.assertEqual((after.check_password(PASSWORD), after.is_active, after.email == '', after.username == user.username,
                              after.profile.external_id == '', bool(after.profile.totp_secret)), (untouched,) * 6, user.username)


class DeletionLogTests(FormFixture, TestCase):

    def entries(self):
        return list(AuditLogEntry.objects.filter(action='deleted').order_by('id')
                    .values_list('target_type', 'target_id', 'target_label', 'username'))

    def test_every_deletion_of_research_data_names_what_and_who(self):
        file = SimpleUploadedFile('eeg.csv', b'a,b\n1,2\n')
        self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'EEG', 'file': file}, format='multipart')
        recording, spare = Recording.objects.get(), MetaDataGroup.objects.create(name='Unbenutzt')
        client = login(make_user('lara', ['study_lead']))
        session, subject = f'/api/sessions/{self.session.id}/', f'/api/subjects/{self.subject.id}/'
        self.assertEqual([client.delete(url).status_code for url in (session, subject)], [400, 400])
        self.assertEqual(self.entries(), [])
        form = self.forms[Session]
        rows = ((f'/api/recordings/{recording.id}/', recording), (f'/api/metadata-instances/{form.id}/', form),
                (f'/api/metadata/groups/{spare.id}/', spare), (f'{session}?confirm=S001', self.session), (subject, self.subject))
        expected = [(type(row).__name__, str(row.pk), str(row), 'lara') for _url, row in rows]
        for url, _row in rows:
            answer = client.delete(url)
            self.assertEqual(answer.status_code, 204, answer.data)
        self.assertEqual(self.entries(), expected)
        self.assertEqual(expected[-1][2], 'S001')


class MovedFormTests(FormFixture, TestCase):

    def test_a_form_of_a_place_cannot_be_hung_on_a_session_or_subject(self):
        kinds = self.allow(Location, Session, SubjectProfile)
        client = login(make_user('tom', roles=[Role.objects.create(name='Stammdaten', permissions={'masterdata': 'edit'})]))
        self.assertEqual(client.get('/api/sessions/').status_code, 403)
        for owner in (self.session, self.subject):
            number = self.fill(self.location).pk
            answer = client.patch(f'/api/metadata-instances/{number}/', {
                'content_type': kinds[type(owner)].id, 'object_id': owner.pk}, format='json')
            form = MetaDataGroupInstance.objects.get(pk=number)
            with self.subTest(type(owner).__name__):
                self.assertEqual((answer.status_code, answer.data['error_code'], form.content_type), (403, 'ENTRY_STAYS', kinds[Location]))


class LinkedAccountTests(TempMediaMixin, PlanMixin, TestCase):

    def test_linking_a_subject_does_not_reach_an_account_with_more_rights(self):
        client = login(make_user('konten', roles=[Role.objects.create(name='Konten und Probanden', permissions={
            'users': 'edit', 'subjects': 'edit'})]))
        lead = make_user('leitung', ['study_lead'])
        self.assertEqual(client.patch(f'/api/users/{lead.pk}/', {'email': 'fremd@x.de'}, format='json').status_code, 403)
        url = f'/api/subjects/{self.subject.id}/account/'
        client.post(url, {'mode': 'link', 'user': lead.pk, 'email': 'fremd@x.de'}, format='json')
        client.post(f'{url}unlink/', {'deactivate': True}, format='json')
        lead.refresh_from_db()
        self.assertEqual((lead.email, lead.is_active), ('', True))
