import re
from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone

from eeg_api.models import (
    MetaDataDefinition, MetaDataGroupInstance, MetaDataValue, Playlist, PlaylistStimulus, PresentationRun, Recording, Stimulus,
    SubjectProfile, TriggerDefinition, TriggerEvent, TriggerGroup,
)
from eeg_api.services.sessions.session_service import ensure_snapshot
from eeg_api.services.signals.signal_statistics import biosignal_segments
from eeg_api.services.signals.xdf_writer import XdfWriter
from eeg_api.tests.fixtures import PlanMixin, TempMediaMixin

START = 1000.0
STOPPED = [(2, 'Start: Film'), (6, 'End: Film'), (7, 'Start: Lied 1')]
COMPLETED = [(2, 'Start: Film'), (6, 'End: Film'), (7, 'Start: Lied 1'), (9, 'End: Lied 1 (Playlist End)')]


class ConditionTests(TempMediaMixin, PlanMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.question = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='STRING')
        form, kind = self.form('Reize', self.question), ContentType.objects.get_for_model(Stimulus)
        for name, mood in (('Lied 1', 'froh'), ('Lied 10', 'froh'), ('Film', 'traurig'), ('Bild', 'ernst')):
            stimulus = Stimulus.objects.create(name=name, duration=1)
            instance = MetaDataGroupInstance.objects.create(group=form, content_type=kind, object_id=stimulus.id)
            MetaDataValue.objects.create(instance=instance, definition=self.question, value=mood)
        self.session = self.make_session()

    def evaluate(self, markers, pulse, status='RUNNING', start=START):
        self.log(markers, status, start)
        self.record([(at, '1') for at, _message in markers], pulse, start)
        return self.result(self.session)

    def log(self, markers, status, start=START, **place):
        began = timezone.now() + timedelta(seconds=start)
        run = PresentationRun.objects.create(session=self.session, playlist_name='P', started_at=began, status=status, **place)
        TriggerEvent.objects.bulk_create([
            TriggerEvent(run=run, sequence=sequence, kind='trigger', trigger_value='1', message=message,
                         client_time=began + timedelta(seconds=at), lsl_time=start + at)
            for sequence, (at, message) in enumerate(markers)])

    def record(self, codes, pulse, start=START):
        writer = XdfWriter()
        writer.stream(1, 'Codes', 'Markers', ['code'], 0.0, 'string')
        writer.stream(2, 'Watch', 'HeartRate', ['heart_rate'], 1.0)
        writer.samples(1, [[code] for _at, code in codes], [start + at for at, _code in codes])
        writer.samples(2, [[value] for value in pulse], [start + second for second in range(len(pulse))])
        writer.footer(1)
        writer.footer(2)
        self.upload('puls.xdf', writer.bytes(), 'LSL')

    def upload(self, name, content, kind):
        file = SimpleUploadedFile(name, content, content_type='application/octet-stream')
        saved = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': kind, 'file': file},
                                 format='multipart')
        self.assertEqual(saved.status_code, 201, saved.data)

    def result(self, *sessions, signal='HeartRate'):
        data = biosignal_segments(sessions, signal, condition_question=self.question.id)
        rows = [(row['label'], row['condition']) for row in data['rows'] if row['condition']]
        return rows, [(entry['label'], entry['mean'], entry['segments']) for entry in data['summary']], data['warnings']

    def test_only_the_fully_visible_part_counts_and_keys_or_pauses_do_not_end_it(self):
        rows, summary, warnings = self.evaluate(
            [(2, 'Start: Lied 1'), (4, 'Trans End: Lied 1'), (7, 'Manual: Husten'), (8, 'Pause Start'), (11, 'Pause End'),
             (13, 'Trans Start Next (Manual)'), (15, 'End: Lied 1'), (16, 'Start: Lied 10'), (18, 'Manual: Husten'),
             (22, 'End: Lied 10 (Playlist End)')],
            [70] * 4 + [80] * 3 + [100] + [200] * 3 + [90] * 2 + [70] * 3 + [60] * 6)
        self.assertEqual(rows, [(label, 'froh') for label in (
            'Trans End: Lied 1', 'Manual: Husten', 'Pause End', 'Start: Lied 10', 'Manual: Husten')])
        self.assertEqual((summary, warnings), ([('froh', 73.3333, 2)], []))

    def test_a_stimulus_without_its_end_is_left_out(self):
        rows, summary, warnings = self.evaluate(
            [(2, 'Start: Lied 1'), (3, 'Trans End: Lied 1'), (6, 'Start: Lied 10'), (9, 'End: Lied 10'), (10, 'Lied 1'),
             (12, 'Start: Bild'), (40, 'End: Film')],
            [70] * 6 + [60] * 3 + [70] + [62] * 2 + [70] * 30)
        self.assertEqual((rows, summary), ([('Start: Lied 10', 'froh'), ('Lied 1', 'froh')], [('froh', 61.0, 2)]))
        self.assertEqual([re.findall('“(.*)”', warning) for warning in warnings], [['Lied 1'], ['Bild']])
        self.assertIn(self.session.subject.identifier, warnings[0])

    def test_the_only_stimulus_is_left_out_as_well_and_a_name_alone_goes_to_the_next_marker(self):
        rows, summary, warnings = self.evaluate([(2, 'Start: Film'), (5, 'Bild'), (7, 'Manual: Husten')], [70] * 300)
        self.assertEqual((rows, summary), ([('Bild', 'ernst')], [('ernst', 70.0, 1)]))
        self.assertEqual([re.findall('“(.*)”', warning) for warning in warnings], [['Film']])

    def test_a_transition_as_long_as_the_stimulus_leaves_the_whole_stimulus(self):
        rows, summary, warnings = self.evaluate(
            [(2, 'Start: Film'), (4, 'Trans End: Film'), (4.01, 'Trans Start Next'), (6, 'Pause Start'), (9, 'Pause End'), (10, 'End: Film'),
             (12, 'Start: Bild'), (13, 'Trans End (Forced)'), (13.01, 'Trans Start Next (Manual)'), (16, 'End: Bild')],
            [70] * 2 + [80] * 3 + [90] + [200] * 3 + [95] + [70] * 2 + [60] * 4 + [70] * 5)
        self.assertEqual(rows, [(label, 'traurig') for label in ('Start: Film', 'Trans End: Film', 'Trans Start Next', 'Pause End')]
                         + [(label, 'ernst') for label in ('Start: Bild', 'Trans End (Forced)', 'Trans Start Next (Manual)')])
        self.assertEqual(summary, [('ernst', 60.0, 1), ('traurig', 85.0, 1)])
        self.assertEqual((len(warnings), 'the whole stimulus counts' in warnings[0]), (1, True))

    def test_the_last_stimulus_has_no_second_transition_and_still_counts_like_the_others(self):
        rows, summary, _warnings = self.evaluate(
            [(2, 'Start: Film'), (6, 'Trans End: Film'), (9.98, 'End: Film (Playlist End)'),
             (12, 'Start: Bild'), (14, 'Trans End: Bild'), (20, 'End: Bild (Playlist End)')],
            [70] * 2 + [80] * 4 + [90] * 4 + [70] * 2 + [100] * 2 + [60] * 6)
        self.assertEqual(rows, [('Start: Film', 'traurig'), ('Trans End: Film', 'traurig'), ('Trans End: Bild', 'ernst')])
        self.assertEqual([(name, round(mean)) for name, mean, _count in summary], [('ernst', 60), ('traurig', 85)])

    def test_a_stopped_run_counts_only_as_long_as_there_is_no_complete_one(self):
        _rows, summary, warnings = self.evaluate(STOPPED, [90] * 12, 'STOPPED')
        self.assertEqual((summary, len(warnings)), ([('traurig', 90.0, 1)], 1))
        _rows, summary, warnings = self.evaluate(COMPLETED, [60] * 12, 'COMPLETED', START + 100)
        self.assertEqual(summary, [('froh', 60.0, 1), ('traurig', 60.0, 1)])
        person = self.session.subject.identifier
        stopped = f'{person}: “P” was stopped and also shown completely, stopped runs do not count'
        self.assertEqual(warnings, [stopped])
        _rows, summary, warnings = self.evaluate(COMPLETED, [80] * 12, 'COMPLETED', START + 200)
        self.assertEqual(summary, [('froh', 70.0, 2), ('traurig', 70.0, 2)])
        self.assertEqual(warnings, [stopped, f'{person}: 2 complete runs of “P”, both count'])

    def test_a_stopped_run_in_the_same_file_does_not_count_either(self):
        self.log(STOPPED, 'STOPPED')
        self.log(COMPLETED, 'COMPLETED', START + 10)
        self.record([(at, '1') for at, _message in STOPPED] + [(10 + at, '1') for at, _message in COMPLETED], [90] * 10 + [60] * 12)
        _rows, summary, warnings = self.result(self.session)
        self.assertEqual((summary, len(warnings)), ([('froh', 60.0, 1), ('traurig', 60.0, 1)], 1))

    def test_a_table_of_a_stopped_run_is_not_taken_for_the_complete_one(self):
        self.log(COMPLETED, 'COMPLETED')
        self.log(STOPPED, 'STOPPED', START + 60)
        for markers, value in ((STOPPED, 90), (COMPLETED, 60)):
            starts = {at * 50 for at, _message in markers}
            lines = [f'{row / 50:.2f},{value},{int(row in starts)}' for row in range(600)]
            self.upload('unicorn.csv', '\n'.join(['Time,Fz,Trigger', *lines]).encode(), 'EEG')
        _rows, summary, warnings = self.result(self.session, signal='EEG')
        self.assertEqual((summary, len(warnings)), ([('froh', 60.0, 1), ('traurig', 60.0, 1)], 1))

    def record_runs(self, *runs):
        for number, (markers, status, place) in enumerate(runs):
            self.log(markers, status, START + 20 * number, **place)
        codes = [(20 * number + at, '1') for number, (markers, _status, _place) in enumerate(runs) for at, _message in markers]
        self.record(codes, [value for number in range(len(runs)) for value in [60 + 10 * number] * 20])
        return self.result(self.session)

    def test_a_run_that_never_ended_is_a_stopped_one(self):
        _rows, summary, warnings = self.record_runs((STOPPED, 'RUNNING', {}), (COMPLETED, 'COMPLETED', {}))
        self.assertEqual((summary, len(warnings)), ([('froh', 70.0, 1), ('traurig', 70.0, 1)], 1))
        self.assertIn('stopped runs do not count', warnings[0])

    def test_a_disturbance_that_is_cut_out_does_not_move_the_markers_to_another_run(self):
        self.record_runs(([(1, 'Manual: Husten'), *STOPPED], 'STOPPED', {}), (COMPLETED, 'COMPLETED', {}))
        data = biosignal_segments([self.session], 'HeartRate', condition_question=self.question.id,
                                  exclude={'text': 'Husten', 'buffer': 0.0})
        self.assertEqual([(entry['label'], entry['mean']) for entry in data['summary']], [('froh', 70.0), ('traurig', 70.0)])

    def test_a_code_that_is_a_stimulus_and_a_step_of_the_group_keeps_the_rule_to_the_next_marker(self):
        self.planned()
        Stimulus.objects.filter(name='Film').update(trigger_code='5')
        ensure_snapshot(self.session)
        self.record([(2, '5'), (3, '4'), (7, '3'), (8, '2'), (9, '12'), (10, '4'), (14, '2')], [70] * 3 + [60] * 4 + [100] * 3 + [90] * 9)
        self.assertEqual(self.result(self.session)[0], [('Marker 5', 'traurig'), ('Marker 12', 'froh')])

    def test_a_complete_run_without_values_in_the_recording_does_not_take_the_stopped_one_away(self):
        _rows, summary, warnings = self.record_runs((STOPPED, 'STOPPED', {}), (COMPLETED[:1], 'COMPLETED', {}))
        self.assertEqual(summary, [('traurig', 60.0, 1)])
        self.assertEqual([re.findall('“(.*?)”', warning) for warning in warnings], [['Lied 1'], ['Film']])

    def test_a_component_placed_twice_is_shown_twice_and_both_times_count_without_a_word(self):
        first, again = {'component_id': 5, 'repeat': 0}, {'component_id': 5, 'repeat': 1}
        _rows, summary, warnings = self.record_runs((COMPLETED, 'COMPLETED', first), (STOPPED, 'STOPPED', again), (COMPLETED, 'COMPLETED', again))
        self.assertEqual(summary, [('froh', 70.0, 2), ('traurig', 70.0, 2)])
        self.assertEqual([re.findall('“(.*?)”', warning) for warning in warnings], [['P']])

    def planned(self):
        codes = {'Film': '11', 'Lied 1': '12', 'Bild': '11'}
        for name, code in codes.items():
            Stimulus.objects.filter(name=name).update(trigger_code=code)
        Stimulus.objects.create(name='Fremd', trigger_code='12', duration=1)
        playlist = Playlist.objects.create(name='P')
        for order, name in enumerate(('Film', 'Lied 1')):
            PlaylistStimulus.objects.create(playlist=playlist, stimulus=Stimulus.objects.get(name=name), order=order)
        roles = {role: TriggerDefinition.objects.create(name=role, trigger_character=str(code)).id
                 for code, role in enumerate(TriggerGroup.ROLE_KEYS, start=1)}
        group = TriggerGroup.objects.create(name='G', default_roles=roles)
        self.page('Reize', self.component('PRESENTATION', 'P', {'playlist': playlist.id, 'trigger_group': group.id}))

    def test_codes_without_a_log_follow_the_playlist_and_the_marker_group_of_the_appointment(self):
        self.planned()
        ensure_snapshot(self.session)
        codes = [(2, '11'), (4, '4'), (8, '3'), (10, '2'), (11, '12'), (13, '5'), (16, '6'), (18, '2'), (19, '11')]
        self.record(codes, [70] * 2 + [100] * 2 + [60] * 4 + [100] * 2 + [70] + [90] * 2 + [200] * 3 + [90] * 2 + [70] * 9)
        rows, summary, warnings = self.result(self.session)
        self.assertEqual(rows, [('Marker 4', 'traurig'), ('Marker 12', 'froh'), ('Marker 6', 'froh')])
        self.assertEqual(summary, [('froh', 90.0, 1), ('traurig', 60.0, 1)])
        self.assertEqual([re.findall('“(.*)”', warning) for warning in warnings], [['Film']])
        self.record(codes, [70] * 30)
        self.assertIn('2 files of this session hold the same stimuli, both count', self.result(self.session)[2][0])

    def test_codes_of_another_program_without_end_markers_count_to_the_next_marker(self):
        self.planned()
        ensure_snapshot(self.session)
        self.record([(2, '11'), (5, '12'), (9, '4')], [70] * 2 + [60] * 3 + [80] * 4 + [200] * 5)
        self.assertEqual(self.result(self.session)[1:], ([('froh', 80.0, 1), ('traurig', 60.0, 1)], []))

    def test_the_start_marker_of_the_group_stands_for_every_stimulus_without_a_code_of_its_own(self):
        self.planned()
        Stimulus.objects.filter(name='Film').update(trigger_code='1')
        Stimulus.objects.filter(name='Lied 1').update(trigger_code='')
        ensure_snapshot(self.session)
        self.record([(2, '1'), (5, '2'), (6, '1'), (9, '2')], [70] * 2 + [60] * 3 + [70] + [80] * 3 + [70] * 5)
        self.assertEqual(self.result(self.session), ([], [], []))

    def test_people_without_a_value_are_named(self):
        self.evaluate(COMPLETED, [60] * 12, 'COMPLETED')
        others = [self.make_session(subject=SubjectProfile.objects.create(identifier=f'V{number}')) for number in range(7)]
        stream = {'id': 1, 'name': 'EEG', 'type': 'EEG', 'channels': ['Fz'], 'channel_count': 1, 'channel_format': 'float32'}
        elsewhere = self.make_session(self.phase_b_intro, SubjectProfile.objects.create(identifier='W1'))
        for session in (*others, elsewhere):
            Recording.objects.create(session=session, file='recordings/ohne.xdf', metadata={'format': 'xdf', 'streams': [stream]})
        place = f'({self.session.phase.page_group.name}, {self.session.phase.event_group.name})'
        self.assertEqual(self.result(self.session, *others, elsewhere)[2], [
            f'V0, V1, V2, V3, V4 and 2 more: no value for “froh, traurig” {place}'])
