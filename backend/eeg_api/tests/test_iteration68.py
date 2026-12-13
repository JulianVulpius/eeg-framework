import datetime
import inspect
import tempfile
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from eeg_api.models import (
    EventGroup,
    EventRole,
    EventStaffAssignment,
    Role,
    Session,
    SubjectProfile,
    SystemSettings,
)
from eeg_api.permissions import (
    clean_role_permissions,
    effective_permissions,
    role_level,
    role_within,
)
from eeg_api.services import test_centre
from eeg_api.services.accounts import get_profile

from .fixtures import StudyFixtureMixin
from .test_auth import login, make_user


def role(name, **permissions):
    return Role.objects.create(name=name, permissions={key.replace('__', '.'): value for key, value in permissions.items()})


class TabRightsTests(StudyFixtureMixin, TestCase):
    def test_a_tab_without_a_level_of_its_own_follows_studies(self):
        self.assertEqual(role_level({'studies': 'edit'}, 'studies.media'), 'edit')
        self.assertEqual(role_level({'studies': 'edit', 'studies.media': 'view'}, 'studies.media'), 'view')
        self.assertEqual(role_level({}, 'studies.groups'), 'none')

    def test_a_field_of_a_tab_needs_the_right_of_that_tab(self):
        media = login(make_user('media', roles=[role('Medien', studies='view', studies__media='edit')]))
        changed = media.patch(f'/api/events/{self.event.id}/', {'show_poster_in_runner': True}, format='json')
        self.assertEqual(changed.status_code, 200, changed.data)
        refused = media.patch(f'/api/events/{self.event.id}/', {'name': 'Neu'}, format='json')
        self.assertEqual(refused.status_code, 403, refused.data)

    def test_the_general_tab_can_be_closed_while_the_rest_stays_open(self):
        lead = login(make_user('lead', roles=[role('Ohne Allgemein', studies='edit', studies__general='view')]))
        self.assertEqual(lead.patch(f'/api/events/{self.event.id}/', {'name': 'Neu'}, format='json').status_code, 403)
        self.assertEqual(lead.patch(f'/api/events/{self.event.id}/', {'show_poster_in_runner': True},
                                    format='json').status_code, 200)

    def test_deleting_in_a_tab_needs_delete_of_that_tab(self):
        group = EventGroup.objects.create(event=self.event, name='Leer')
        editor = login(make_user('editor', roles=[role('Gruppen', studies='view', studies__groups='edit')]))
        self.assertEqual(editor.delete(f'/api/event-management/groups/{group.id}/').status_code, 403)
        remover = login(make_user('remover', roles=[role('Gruppen löschen', studies='view', studies__groups='delete')]))
        self.assertIn(remover.delete(f'/api/event-management/groups/{group.id}/').status_code, (200, 204))

    def test_the_order_of_appointments_of_a_group_needs_the_phases_tab(self):
        groups_only = login(make_user('groups', roles=[role('Nur Gruppen', studies='view', studies__groups='edit')]))
        url = f'/api/event-management/groups/{self.group_a.id}/'
        renamed = groups_only.patch(url, {'name': 'Placebo 2'}, format='json')
        self.assertEqual(renamed.status_code, 200, renamed.data)
        reorder = groups_only.patch(url, {'page_groups': [self.recording_a.id, self.intro.id]}, format='json')
        self.assertEqual(reorder.status_code, 403, reorder.data)

    def test_a_study_role_per_tab_works_only_in_its_study(self):
        user = make_user('helper', roles=[role('Lesen', studies='view')])
        here = EventRole.objects.create(event=self.event, name='Galerie', permissions={'studies.gallery': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=here)
        grants = effective_permissions(user)
        self.assertEqual(grants['levels']['studies.gallery'], 'view')
        self.assertIn('studies.gallery', clean_role_permissions({'studies.gallery': 'edit'}))


class EscalationTests(TestCase):
    def test_nobody_hands_out_more_than_they_have(self):
        keeper = make_user('keeper', roles=[role('Rollenpflege', roles='edit', studies='view')])
        self.assertEqual(role_within(keeper, {'studies': 'edit'}), 'studies')
        self.assertIsNone(role_within(keeper, {'studies': 'view'}))
        client = login(keeper)
        too_much = client.post('/api/roles/', {'name': 'Mehr', 'permissions': {'studies': 'edit'}}, format='json')
        self.assertIn(too_much.status_code, (400, 403), too_much.data)
        fine = client.post('/api/roles/', {'name': 'Gleich', 'permissions': {'studies': 'view'}}, format='json')
        self.assertEqual(fine.status_code, 201, fine.data)

    def test_roles_are_not_only_for_administrators(self):
        keeper = login(make_user('keeper', roles=[role('Rollenpflege', roles='delete', studies='edit')]))
        created = keeper.post('/api/roles/', {'name': 'Studien', 'permissions': {'studies': 'edit'}}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        self.assertIn(keeper.delete(f"/api/roles/{created.data['id']}/").status_code, (200, 204))

    def test_unknown_areas_and_levels_are_refused(self):
        with self.assertRaises(ValueError):
            clean_role_permissions({'studies': 'everything'})
        with self.assertRaises(ValueError):
            clean_role_permissions({'nothing': 'view'})


class OwnEntriesTests(StudyFixtureMixin, TestCase):
    def test_own_only_shows_the_sessions_one_created(self):
        mine_role = role('Eigene Sitzungen', sessions='edit', sessions__own=True, studies='view', subjects='view')
        me = make_user('me', roles=[mine_role])
        other = make_user('other', role_keys=['experimenter'])
        own = Session.objects.create(subject=self.subject, phase=self.phase_a_intro, start_datetime=timezone.now(), created_by=me)
        foreign = Session.objects.create(subject=self.subject, phase=self.phase_a_rec, start_datetime=timezone.now(),
                                         created_by=other)
        listed = login(me).get('/api/sessions/')
        self.assertEqual(listed.status_code, 200, listed.data)
        rows = listed.data['results'] if isinstance(listed.data, dict) else listed.data
        ids = {row['id'] for row in rows}
        self.assertIn(own.id, ids)
        self.assertNotIn(foreign.id, ids)
        self.assertEqual(effective_permissions(me)['own'], ['sessions'])

    def test_own_only_for_subjects(self):
        me = make_user('me', roles=[role('Eigene Probanden', subjects='edit', subjects__own=True)])
        mine = SubjectProfile.objects.create(identifier='S900', created_by=me)
        rows = login(me).get('/api/subjects/').data
        rows = rows['results'] if isinstance(rows, dict) else rows
        ids = {row['id'] for row in rows}
        self.assertIn(mine.id, ids)
        self.assertNotIn(self.subject.id, ids)


class ValidityTests(StudyFixtureMixin, TestCase):
    def test_an_ended_role_gives_nothing(self):
        stimuli = role('Stimuli', stimuli='edit')
        user = make_user('temp', roles=[stimuli])
        profile = get_profile(user)
        profile.role_valid_until = {str(stimuli.id): (datetime.date.today() - datetime.timedelta(days=1)).isoformat()}
        profile.save()
        self.assertEqual(effective_permissions(type(user).objects.get(pk=user.pk))['levels']['stimuli'], 'none')
        profile.role_valid_until = {str(stimuli.id): datetime.date.today().isoformat()}
        profile.save()
        self.assertEqual(effective_permissions(type(user).objects.get(pk=user.pk))['levels']['stimuli'], 'edit')

    def test_an_ended_study_role_gives_nothing(self):
        user = make_user('assist', roles=[role('Lesen', studies='view')])
        here = EventRole.objects.create(event=self.event, name='Leitung', permissions={'studies': 'edit'})
        EventStaffAssignment.objects.create(user=user, role=here,
                                            valid_until=datetime.date.today() - datetime.timedelta(days=1))
        client = login(user)
        self.assertEqual(client.patch(f'/api/events/{self.event.id}/', {'name': 'X'}, format='json').status_code, 403)

    def test_the_rights_overview_of_an_account(self):
        stimuli = role('Stimuli', stimuli='edit')
        person = make_user('person', roles=[stimuli])
        admin = login(make_user('admin', role_keys=['admin']))
        answer = admin.get(f'/api/users/{person.id}/rights/')
        self.assertEqual(answer.status_code, 200, answer.data)
        self.assertFalse(answer.data['is_admin'])
        self.assertEqual(answer.data['levels']['stimuli'], 'edit')
        self.assertEqual([r['name'] for r in answer.data['roles']], ['Stimuli'])


class AdministrationAreasTests(TestCase):
    def test_settings_and_areas_are_separate_rights(self):
        settings_only = login(make_user('s', roles=[role('Einstellungen', settings='edit')]))
        self.assertEqual(settings_only.put('/api/admin/settings/', {'idle_logout_minutes': 45},
                                           format='json').status_code, 200)
        self.assertEqual(settings_only.put('/api/admin/settings/', {'hidden_modules': ['biosignals']},
                                           format='json').status_code, 403)
        areas_only = login(make_user('a', roles=[role('Bereiche', areas='edit')]))
        self.assertEqual(areas_only.put('/api/admin/settings/', {'hidden_modules': ['biosignals']},
                                        format='json').status_code, 200)
        self.assertEqual(SystemSettings.load().hidden_modules, ['biosignals'])

    def test_backups_view_edit_delete(self):
        with tempfile.TemporaryDirectory() as folder, override_settings(EEG_BACKUP_DIR=folder):
            viewer = login(make_user('v', roles=[role('Sicherungen ansehen', backups='view')]))
            self.assertEqual(viewer.get('/api/admin/backups/').status_code, 200)
            self.assertEqual(viewer.get('/api/admin/backups/eeg_backup_x.zip/download/').status_code, 403)
            editor = login(make_user('e', roles=[role('Sicherungen machen', backups='edit')]))
            refused = editor.post('/api/admin/backups/eeg_backup_x.zip/restore/', {'confirm': 'eeg_backup_x.zip'},
                                  format='json')
            self.assertEqual(refused.status_code, 403)
            self.assertEqual(editor.delete('/api/admin/backups/restore/').status_code, 403)

    def test_audit_log_and_outbox_need_the_audit_right(self):
        users_only = login(make_user('u', roles=[role('Konten', users='edit')]))
        self.assertEqual(users_only.get('/api/mail-log/').status_code, 403)
        auditor = login(make_user('p', roles=[role('Protokoll', audit='view')]))
        self.assertEqual(auditor.get('/api/mail-log/').status_code, 200)
        self.assertEqual(auditor.get('/api/mail/status/').status_code, 403)

    def test_the_test_centre_is_a_right_of_its_own(self):
        checker = login(make_user('c', roles=[role('Prüfen', test_centre='view')]))
        self.assertEqual(checker.get('/api/admin/test-centre/check/').status_code, 200)
        self.assertEqual(checker.post('/api/admin/test-centre/open/', {}, format='json').status_code, 403)

    def test_the_test_page_opens_as_a_window_of_its_own_on_windows(self):
        started = []
        with mock.patch.object(test_centre, 'window_python', return_value='pythonw.exe'), \
                mock.patch.object(test_centre, 'page_url', side_effect=[None, 'http://127.0.0.1:8020/']), \
                mock.patch.object(test_centre.time, 'sleep'):
            url, window = test_centre.open_page(popen=lambda command, **options: started.append((command, options)))
        self.assertEqual((url, window), ('http://127.0.0.1:8020/', True))
        self.assertEqual(started[0][1]['creationflags'], test_centre.BREAKAWAY)
        self.assertNotIn('ohne-browser', started[0][0])


class NewAreasTests(StudyFixtureMixin, TestCase):
    def test_importing_is_a_right_of_its_own(self):
        no_import = login(make_user('n', roles=[role('Probanden', subjects='edit')]))
        answer = no_import.post('/api/import/subjects/', {}, format='multipart')
        self.assertEqual(answer.status_code, 403)
        self.assertIn('import', str(answer.data))

    def test_the_old_roles_were_split_into_the_new_areas(self):
        lead = Role.objects.get(key='study_lead')
        for area in ('analyses', 'addons', 'biosignals', 'import'):
            self.assertIn(area, lead.permissions, area)
        self.assertEqual(lead.permissions['analyses'], 'edit')
        analyst = Role.objects.get(key='analyst')
        self.assertNotIn('import', analyst.permissions)

    def test_no_development_mode_and_the_test_page_has_time_to_start(self):
        for installed in (False, True):
            with override_settings(EEG_INSTALLED=installed):
                state = login(make_user(f'x{installed}')).get('/api/auth/state/').data
                self.assertNotIn('development', state, 'the project folder runs the same framework, no mode of its own')
        from eeg_api.services import test_centre
        self.assertGreaterEqual(inspect.signature(test_centre.open_page).parameters['wait'].default, 20,
                                'a Windows computer needs time to start the test page')
