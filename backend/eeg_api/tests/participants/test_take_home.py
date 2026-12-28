import base64
import io
import json
import zipfile

from django.test import TestCase

from eeg_api.models import (
    AuditLogEntry, EventRole, EventStaffAssignment, EventSubjectAssignment, MetaDataGroupDefinition, Session,
    SubjectProfile,
)
from eeg_api.services.participants import take_home
from eeg_api.services.participants.rich_text import text_nodes
from eeg_api.services.participants.take_home import home_content
from eeg_api.services.participants.take_home_answers import MAX_ANSWER_BYTES, parse_answer
from eeg_api.tests.fixture_files import file_data
from eeg_api.tests.fixture_studies import TakeHomeFixture
from eeg_api.tests.fixtures import login, make_user


def flat(nodes):
    return ''.join(node if isinstance(node, str) else flat(node.get('c', [])) for node in nodes)


def tags(nodes):
    found = []
    for node in nodes:
        if not isinstance(node, str):
            found.append(node['t'])
            found += tags(node.get('c', []))
    return found


class FileTests(TakeHomeFixture, TestCase):

    def test_the_file_carries_the_questionnaire_and_nothing_a_subject_must_not_see(self):
        response = self.make(reply_to='studie@uni.example', note='Bitte bis Freitag.')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/html; charset=utf-8')
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="Fragebogen_S001_Termin1.html"')
        html = response.content.decode('utf-8')
        data = file_data(html)
        self.assertEqual((data['format'], data['identifier'], data['study'], data['appointment']),
                         ('eeg-framework-fragebogen', 'S001', 'Test Study', 1))
        self.assertEqual((data['reply_to'], data['note']), ('studie@uni.example', 'Bitte bis Freitag.'))
        self.assertEqual([page['name'] for page in data['pages']], ['Vorab'])
        text, form = data['pages'][0]['components']
        self.assertEqual((text['type'], flat(text['nodes'])), ('text', 'HalloDanke fürs Mitmachen.'))
        self.assertEqual((form['title'], form['description']), ('Vorabfragebogen', 'Bitte ehrlich antworten.'))
        self.assertEqual([(q['name'], q['type'], q['required']) for q in form['questions']],
                         [('Alter', 'INTEGER', True), ('Stimmung', 'SCALE', True), ('Sport', 'MULTI_CHOICE', False),
                          ('Anmerkung', 'STRING', False)])
        self.assertEqual((form['questions'][1]['min_label'], form['questions'][1]['max_label']), ('schlecht', 'gut'))
        self.assertEqual(form['questions'][2]['choices'], ['Laufen', 'Rad', 'Schwimmen'])
        for hidden in ('Erika', 'Mustermann', 'Placebo', 'Standard', 'Intro', 'Nur Team', 'Protokoll',
                       'Einschätzung der Versuchsleitung', 'EEG-Haube', 'Im Labor'):
            self.assertNotIn(hidden, html, hidden)
        self.assertIn("default-src 'none'", html)
        self.assertNotRegex(html, r'(src|href)="https?://')

    def test_making_a_file_creates_the_session_with_its_key(self):
        self.assertFalse(Session.objects.exists())
        session, data = self.made()
        self.assertTrue(session.snapshot['pages'])
        self.assertRegex(data['key'], r'^[0-9a-f]{32}$')
        self.assertEqual(session.take_home['key'], data['key'])
        self.assertEqual(session.take_home['files'], 1)
        self.assertNotIn(data['key'], data['draft'])
        _, again = self.made()
        self.assertEqual(Session.objects.count(), 1)
        self.assertEqual(again['key'], data['key'])
        self.assertEqual(Session.objects.get().take_home['files'], 2)
        self.assertTrue(AuditLogEntry.objects.filter(action='export', target_type='TakeHome').exists())

    def test_the_key_never_leaves_through_the_api(self):
        session, data = self.made()
        for address in ('/api/sessions/', f'/api/sessions/{session.id}/', f'/api/sessions/{session.id}/report/',
                        f'/api/take-home/overview/?event={self.event.id}'):
            response = self.client.get(address)
            self.assertEqual(response.status_code, 200, address)
            self.assertNotIn(data['key'], json.dumps(response.data, default=str), address)
        state = self.client.get(f'/api/sessions/{session.id}/').data['take_home']
        self.assertEqual((state['files'], state['imported_at']), (1, None))
        self.assertIsNone(self.client.get(f'/api/sessions/{self.make_session(self.phase_b_intro).id}/').data['take_home'])

    def test_an_existing_session_keeps_its_content(self):
        self.assertEqual(self.launch(self.group_a, self.intro).status_code, 201)
        self.form.name = 'Umbenannt'
        self.form.save()
        _, data = self.made()
        self.assertEqual(data['pages'][0]['components'][1]['title'], 'Vorabfragebogen')

    def test_several_subjects_get_a_zip(self):
        other = SubjectProfile.objects.create(identifier='S 002/x')
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_a)
        items = [{'subject': self.subject.id, 'phase': self.phase_a_intro.id},
                 {'subject': other.id, 'phase': self.phase_a_intro.id},
                 {'subject': other.id, 'phase': self.phase_a_intro.id}]
        response = self.client.post('/api/take-home/files/', {'items': items}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="Frageboegen_Termin1.zip"')
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(sorted(archive.namelist()), ['Fragebogen_S001_Termin1.html',
                                                          'Fragebogen_S_002_x_Termin1.html'])
            data = file_data(archive.read('Fragebogen_S_002_x_Termin1.html').decode('utf-8'))
        self.assertEqual(data['identifier'], 'S 002/x')
        self.assertEqual(Session.objects.count(), 2)

    def test_nothing_is_made_when_one_item_cannot_be_made(self):
        items = [{'subject': self.subject.id, 'phase': self.phase_a_intro.id},
                 {'subject': self.subject.id, 'phase': self.phase_a_rec.id}]
        response = self.client.post('/api/take-home/files/', {'items': items}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual((response.data['error_code'], response.data['code']), ('TAKE_HOME', 'no_questions'))
        self.assertFalse(Session.objects.exists())
        stranger = SubjectProfile.objects.create(identifier='S900')
        self.assertEqual(self.make(subject=stranger).data['code'], 'item_invalid')
        self.assertEqual(self.client.post('/api/take-home/files/', {'items': []}, format='json').data['code'],
                         'nothing_chosen')
        self.assertFalse(Session.objects.exists())

    def test_rights(self):
        analyst = login(make_user('ana', ['analyst']))
        self.assertEqual(self.make(client=analyst).status_code, 403)
        helper = make_user('helper')
        role = EventRole.objects.create(event=self.event, name='Runs A', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=helper, role=role, event_group=self.group_a)
        client = login(helper)
        self.assertEqual(self.make(client=client).status_code, 200)
        self.assertEqual(self.make(client=client, phase=self.phase_b_intro).status_code, 403)
        self.assertEqual(Session.objects.count(), 1)


class TextTests(TestCase):

    def test_formatting_stays(self):
        nodes = text_nodes('<p class="ql-align-center evil">A <strong>fett</strong> <em>kursiv</em> '
                           '<a href="https://uni.example/info" onclick="x()">Link</a></p>')
        self.assertEqual(nodes, [{'t': 'p', 'k': 'ql-align-center', 'c': [
            'A ', {'t': 'strong', 'c': ['fett']}, ' ', {'t': 'em', 'c': ['kursiv']}, ' ',
            {'t': 'a', 'h': 'https://uni.example/info', 'c': ['Link']}]}])

    def test_programs_are_dropped_with_their_content(self):
        nodes = text_nodes('<p>vor</p><script>alert("x")</script><style>p{}</style><iframe src="//x"></iframe>'
                           '<img src="https://tracker.example/pixel.png"><img src="x" onerror="alert(1)">'
                           '<svg><script>alert(2)</script></svg><form><input name="a"><button>B</button></form>'
                           '<p onclick="alert(3)">nach</p><a href="javascript:alert(4)">klick</a>'
                           '<a href=" JavaScript:alert(5)">klack</a><object data="x"></object>')
        self.assertEqual(flat(nodes), 'vornachklickklack')
        self.assertEqual(sorted(set(tags(nodes))), ['a', 'p'])
        dumped = json.dumps(nodes)
        for bad in ('alert', 'script', 'onerror', 'onclick', 'javascript', 'tracker', 'iframe'):
            self.assertNotIn(bad, dumped.lower(), bad)

    def test_unknown_elements_keep_their_text(self):
        nodes = text_nodes('<div><table><tr><td>Zelle</td></tr></table><marquee>Lauf</marquee></div>')
        self.assertEqual((flat(nodes), tags(nodes)), ('ZelleLauf', []))

    def test_lists_of_both_editors_look_the_same(self):
        old = text_nodes('<ul><li>Punkt</li></ul><ol><li class="ql-indent-1">Eins</li></ol>'
                         '<ul data-checked="true"><li>Erledigt</li></ul>')
        new = text_nodes('<ol><li data-list="bullet"><span class="ql-ui" contenteditable="false"></span>Punkt</li>'
                         '</ol><ol><li data-list="ordered" class="ql-indent-1">Eins</li></ol>'
                         '<ol><li data-list="checked">Erledigt</li></ol>')
        self.assertEqual(old, new)
        self.assertEqual([item['l'] for block in old for item in block['c']], ['bullet', 'ordered', 'checked'])

    def test_only_pictures_inside_the_text_are_kept(self):
        picture = 'data:image/png;base64,' + base64.b64encode(b'\x89PNG....').decode()
        nodes = text_nodes(f'<p><img src="{picture}" alt="Bild"><img src="data:text/html;base64,PHNjcmlwdD4="></p>')
        self.assertEqual(nodes, [{'t': 'p', 'c': [{'t': 'img', 'c': [], 's': picture, 'a': 'Bild'}]}])

    def test_broken_and_empty_text(self):
        self.assertEqual(text_nodes(''), [])
        self.assertEqual(text_nodes('<p><br></p>  '), [])
        self.assertEqual(text_nodes(None), [])
        self.assertEqual(flat(text_nodes('<p>offen <strong>fett</p></em><p>weiter')), 'offen fettweiter')
        deep = '<span>' * 500 + 'tief' + '</span>' * 500
        self.assertEqual(flat(text_nodes(deep)), 'tief')

    def test_data_cannot_leave_the_script_element(self):
        text = take_home.script_json({'a': '</script><script>alert(1)</script>', 'b': '<!-- &  '})
        self.assertNotRegex(text, r'[<>& ]')
        self.assertEqual(json.loads(text), {'a': '</script><script>alert(1)</script>', 'b': '<!-- &  '})
        html = take_home.template_text()
        self.assertEqual(html.count(take_home.PLACEHOLDER), 1)
        self.assertNotIn('innerHTML', html)
        self.assertNotIn('document.write', html)
        self.assertNotIn('eval(', html)


class ContentTests(TakeHomeFixture, TestCase):

    def test_what_is_left_for_the_lab_is_listed(self):
        self.launch(self.group_a, self.intro)
        content = home_content(Session.objects.get().snapshot)
        self.assertEqual((content['questions'], content['team_pages'], content['usable']), (4, 1, True))
        self.assertEqual(content['left_out'], [{'type': 'DEVICE_SETUP', 'name': 'EEG-Haube', 'page': 'Im Labor'}])
        self.assertEqual([form['name'] for form in content['forms']], ['Vorabfragebogen'])

    def test_overview_of_a_study(self):
        self.made()
        data = self.client.get('/api/take-home/overview/', {'event': self.event.id}).data
        phases = data['phases']
        self.assertEqual(set(phases), {str(p.id) for p in (self.phase_a_intro, self.phase_a_rec, self.phase_b_intro,
                                                           self.phase_b_rec)})
        intro = phases[str(self.phase_a_intro.id)]
        self.assertEqual((intro['usable'], intro['questions'], intro['pages'], intro['order'], intro['group_name']),
                         (True, 4, 1, 1, 'Placebo'))
        self.assertEqual(intro['left_out'], [{'type': 'DEVICE_SETUP', 'name': 'EEG-Haube', 'page': 'Im Labor'}])
        self.assertFalse(phases[str(self.phase_a_rec.id)]['usable'])
        rows = {(row['group'], row['order']): row for row in data['rows']}
        self.assertEqual(len(data['rows']), 4)
        made = rows[(self.group_a.id, 1)]
        self.assertEqual((made['identifier'], made['state'], made['take_home']['files'], made['allowed']),
                         ('S001', 'empty', 1, True))
        self.assertEqual((rows[(self.group_b.id, 1)]['session'], rows[(self.group_b.id, 1)]['take_home']), (None, None))
        self.assertEqual(self.client.get('/api/take-home/overview/').data['code'], 'study_missing')
        self.assertNotIn('Mustermann', json.dumps(data, default=str))


class AnswerTests(TakeHomeFixture, TestCase):

    def test_check_first_then_save_like_an_answer_given_in_the_lab(self):
        session, data = self.made()
        answer = self.answer(data, Anmerkung='  alles gut  ')
        check = self.read(answer)
        self.assertEqual(check.status_code, 200, check.data)
        self.assertTrue(check.data['dry_run'])
        row = check.data['rows'][0]
        self.assertEqual((row['status'], row['identifier'], row['appointment'], row['session']),
                         ('ok', 'S001', 1, session.id))
        self.assertEqual([(q['name'], q['value'], q['state']) for q in row['forms'][0]['questions']],
                         [('Alter', '31', 'new'), ('Stimmung', '5', 'new'), ('Sport', '["Rad"]', 'new'),
                          ('Anmerkung', 'alles gut', 'new')])
        self.assertEqual(check.data['summary'], {'files': 1, 'ok': 1, 'error': 0, 'skipped': 0, 'save': 4, 'kept': 0})
        self.assertEqual(self.stored(session), {})
        before = self.client.get('/api/sessions/status/', {'event': self.event.id}).data[str(session.id)]
        self.assertEqual((before['state'], before['pages_complete']), ('empty', 1))

        done = self.read(answer, dry_run=0)
        self.assertFalse(done.data['dry_run'])
        self.assertEqual(self.stored(session), {'Alter': '31', 'Stimmung': '5', 'Sport': '["Rad"]',
                                                'Anmerkung': 'alles gut'})
        session.refresh_from_db()
        self.assertEqual(session.take_home['answered_at'], '2026-11-17T09:30:00+00:00')
        self.assertTrue(session.take_home['imported_at'])
        self.assertEqual(session.take_home['imported_by'], 'test-admin')
        self.assertTrue(AuditLogEntry.objects.filter(action='import',
                                                     target_label='Import (take-home): S001').exists())
        after = self.client.get('/api/sessions/status/', {'event': self.event.id}).data[str(session.id)]
        self.assertEqual((after['state'], after['pages_complete'], after['pages_total']), ('started', 2, 3))
        again = self.read(answer).data
        self.assertEqual((again['summary']['save'], again['rows'][0]['summary']['same']), (0, 4))

    def test_answers_already_there_stay_unless_overwriting_is_chosen(self):
        session, data = self.made()
        self.read(self.answer(data), dry_run=0)
        changed = self.answer(data, Alter='40', Anmerkung='neu')
        kept = self.read(changed, dry_run=0).data
        self.assertEqual((kept['rows'][0]['summary']['kept'], kept['summary']['save'], kept['summary']['kept']),
                         (1, 1, 1))
        self.assertEqual(self.stored(session)['Alter'], '31')
        self.assertEqual(self.stored(session)['Anmerkung'], 'neu')
        over = self.read(changed, dry_run=0, mode='overwrite').data
        self.assertEqual(over['rows'][0]['forms'][0]['questions'][0]['state'], 'overwrite')
        self.assertEqual(self.stored(session)['Alter'], '40')
        before = self.stored(session)
        self.read(self.answer(data, Alter='40', Sport=[]), dry_run=0, mode='overwrite')
        self.assertEqual(self.stored(session), before)

    def test_a_kept_answer_hides_the_follow_up_question_of_a_later_file(self):
        MetaDataGroupDefinition.objects.filter(group=self.form, definition=self.note).update(
            condition={'question': self.sport.id, 'values': ['Rad']})
        session, data = self.made()
        self.read(self.answer(data, Sport=['Laufen']), dry_run=0)
        later = self.read(self.answer(data, Anmerkung='zwanzig Kilometer'), dry_run=0).data
        self.assertEqual((later['summary']['save'], later['summary']['kept']), (0, 2))
        self.assertEqual(self.stored(session), {'Alter': '31', 'Stimmung': '5', 'Sport': '["Laufen"]'})

    def test_an_answer_that_is_not_valid_is_refused_as_a_whole(self):
        session, data = self.made()
        for answers, code, state in (({'Alter': '12'}, 'answers_invalid', 'invalid'),
                                     ({'Stimmung': 9}, 'answers_invalid', 'invalid'),
                                     ({'Sport': ['Golf']}, 'answers_invalid', 'invalid'),
                                     ({'Alter': ''}, 'answers_missing', 'missing')):
            row = self.read(self.answer(data, **answers), dry_run=0).data['rows'][0]
            self.assertEqual((row['status'], row['code'], row['summary']['save']), ('error', code, 0), answers)
            name = next(iter(answers))
            question = next(q for q in row['forms'][0]['questions'] if q['name'] == name)
            self.assertEqual(question['state'], state)
            self.assertEqual(self.stored(session), {}, answers)
        extra = self.answer(data)
        extra['answers'][str(self.team.id)] = {str(self.secret.id): 'eingeschleust'}
        row = self.read(extra, dry_run=0).data['rows'][0]
        self.assertEqual((row['status'], row['code']), ('error', 'answers_unknown'))
        self.assertEqual(self.stored(session), {})

    def test_a_question_deleted_meanwhile_does_not_refuse_the_others(self):
        session, data = self.made()
        answer = self.answer(data, Anmerkung='alles gut')
        self.note.delete()
        row = self.read(answer, dry_run=0).data['rows'][0]
        self.assertEqual((row['status'], row['problems'], row['summary']['save']), ('ok', [], 3))
        self.assertEqual(self.stored(session), {'Alter': '31', 'Stimmung': '5', 'Sport': '["Rad"]'})

    def test_an_answer_only_fits_the_session_its_file_was_made_for(self):
        session, data = self.made()
        other = SubjectProfile.objects.create(identifier='S002')
        EventSubjectAssignment.objects.create(event=self.event, subject=other, group=self.group_a)
        other_data = file_data(self.make(subject=other).content.decode('utf-8'))
        swapped = {**self.answer(data), 'session': other_data['session']}
        missing = {**self.answer(data), 'session': 987654}
        no_key = {**self.answer(data), 'key': ''}
        rows = self.read(swapped, missing, no_key, dry_run=0).data['rows']
        self.assertEqual([row['code'] for row in rows], ['key_wrong', 'session_missing', 'key_wrong'])
        self.assertEqual(self.stored(Session.objects.get(pk=other_data['session'])), {})
        self.assertEqual(self.stored(session), {})

    def test_a_reset_voids_the_files_made_before(self):
        session, data = self.made()
        self.assertEqual(self.client.post(f'/api/sessions/{session.id}/reset/', {}, format='json').status_code, 200)
        row = self.read(self.answer(data), dry_run=0).data['rows'][0]
        self.assertEqual((row['status'], row['code']), ('error', 'key_void'))
        _, fresh = self.made()
        self.assertNotEqual(fresh['key'], data['key'])
        self.assertEqual(self.read(self.answer(fresh), dry_run=0).data['rows'][0]['status'], 'ok')

    def test_what_is_not_an_answer_file_is_named(self):
        _, data = self.made()
        html = self.make().content
        rows = self.read(b'Alter;Stimmung\n31;5\n', html, b'', b'\xff\xfe\x00', dry_run=0,
                         text='Hallo, anbei meine Antworten').data['rows']
        self.assertEqual([row['code'] for row in rows], ['not_answer', 'is_questionnaire', 'empty', 'not_answer',
                                                         'not_answer'])
        newer = {**self.answer(data), 'version': 2}
        self.assertEqual(self.read(newer).data['rows'][0]['code'], 'version')
        self.assertEqual(self.read().data['code'], 'nothing_given')
        with self.assertRaises(take_home.TakeHomeError) as caught:
            parse_answer(b'{' + b' ' * MAX_ANSWER_BYTES + b'}')
        self.assertEqual(caught.exception.code, 'too_large')

    def test_the_answer_code_survives_a_mail_program(self):
        session, data = self.made()
        packed = base64.urlsafe_b64encode(json.dumps(self.answer(data, Anmerkung='Grüße – ok')).encode()).decode()
        packed = packed.rstrip('=')
        lines = [packed[at:at + 64] for at in range(0, len(packed), 64)]
        mail = 'Hallo,\r\nhier mein Code:\r\n> EEG-ANTWORT:\r\n' + ''.join(f'> {line} \r\n' for line in lines) \
               + '> :ENDE\r\nViele Grüße'
        done = self.read(text=mail, dry_run=0).data
        self.assertEqual((done['rows'][0]['status'], done['rows'][0]['file']), ('ok', 'code 1'))
        self.assertEqual(self.stored(session)['Anmerkung'], 'Grüße – ok')
        cut = self.read(text='EEG-ANTWORT:\n' + packed[:40]).data['rows'][0]
        self.assertEqual(cut['code'], 'code_cut')
        damaged = self.read(text='EEG-ANTWORT:\n' + packed[:41] + '\n:ENDE').data['rows'][0]
        self.assertIn(damaged['code'], ('code_damaged', 'not_answer'))

    def test_rights(self):
        session, data = self.made()
        analyst = login(make_user('ana', ['analyst']))
        self.assertEqual(self.read(self.answer(data), client=analyst, dry_run=0).status_code, 403)
        helper = make_user('helper')
        role = EventRole.objects.create(event=self.event, name='Runs B', permissions={'sessions': 'edit'})
        EventStaffAssignment.objects.create(user=helper, role=role, event_group=self.group_b)
        row = self.read(self.answer(data), client=login(helper), dry_run=0).data['rows'][0]
        self.assertEqual((row['status'], row['code']), ('error', 'no_right'))
        self.assertEqual(self.stored(session), {})
