import csv
import io
import json
import os
import struct
import tempfile
import zipfile
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
import numpy as np

from eeg_api.analysis import xdf_analysis
from eeg_api.models import (
    MetaDataDefinition, MetaDataGroupInstance, MetaDataValue, Recording, Session, Stimulus, SubjectProfile,
)
from eeg_api.services.analysis import stats
from eeg_api.services.analysis.analysis_table import answers_table
from eeg_api.services.exports.bids import BidsExport
from eeg_api.services.exports.csv_output import cell, csv_text, unguarded
from eeg_api.services.exports.session_export import SessionExport
from eeg_api.services.forms.answer_values import normalize_metadata_value
from eeg_api.services.imports import import_csv, xlsx_reader
from eeg_api.services.imports.import_sessions import SessionMatcher
from eeg_api.services.signals import signal_writer, xdf_data
from eeg_api.services.signals.eeg_bands import band_power
from eeg_api.services.signals.lsl_import import current_metadata
from eeg_api.services.signals.marker_alignment import align
from eeg_api.services.signals.signal_statistics import biosignal_segments
from eeg_api.services.signals.stimulus_conditions import StimulusAnswers, condition_of
from eeg_api.services.signals.xdf import common_time, read_xdf
from eeg_api.services.signals.xdf_writer import XdfWriter
from eeg_api.tests.fixtures import PlanMixin, StudyFixtureMixin, TempMediaMixin


def written(writer):
    handle, path = tempfile.mkstemp(suffix='.xdf')
    os.close(handle)
    Path(path).write_bytes(writer.bytes())
    return path


def log_entry(moment, value, name, run=1, sequence=1):
    return {'t': moment, 'value': value, 'status': 'confirmed', 'run_id': run, 'playlist': 'P', 'sequence': sequence,
            'message': name}


class FileCase(SimpleTestCase):
    def path_of(self, writer):
        path = written(writer)
        self.addCleanup(os.unlink, path)
        return path

    def long_stream(self, values, rate, start=0.0, parts=None, unit=''):
        handle, path = tempfile.mkstemp(suffix='.xdf')
        self.addCleanup(os.unlink, path)
        with os.fdopen(handle, 'wb') as output:
            writer = signal_writer.SignalWriter(output)
            writer.stream(1, 'EEG', 'EEG', [f'C{index + 1}' for index in range(values.shape[1])], rate)
            for begin, end, moment in parts or [(0, len(values), start)]:
                writer.run(1, moment, values[begin:end])
            writer.footer(1)
        return path


class ReadingTests(FileCase):

    def test_segment_means_count_every_sample_of_a_long_recording(self):
        rate, n = 250.0, 210_000
        t = np.arange(n) / rate
        path = self.long_stream((10 + 15 * np.cos(2 * np.pi * 50 * t)).reshape(-1, 1), rate)
        overview = xdf_data.stream_overview(path, read_xdf(path), 1, channels=[0], buckets=50)
        self.assertEqual(overview['segments'][0]['samples'], n)
        self.assertAlmostEqual(overview['segments'][0]['mean'][0], 10.0, places=2)
        self.assertEqual(overview['missing_samples'], 0)

    def test_every_segment_is_evaluated_and_only_the_screen_is_limited(self):
        writer = XdfWriter()
        writer.stream(1, 'HR', 'HeartRate', ['bpm'], 0.0)
        writer.stream(2, 'M', 'Markers', ['m'], 0.0, 'string')
        writer.samples(1, [[70 + index % 2] for index in range(2600)], [index * 1.0 for index in range(2600)])
        writer.samples(2, [['1' if index < 1300 else '2'] for index in range(2500)], [index + 0.5 for index in range(2500)])
        for stream_id in (1, 2):
            writer.footer(stream_id)
        path = self.path_of(writer)
        meta = read_xdf(path)
        overview = xdf_data.stream_overview(path, meta, 1)
        self.assertEqual(len(overview['segments']), 2501)
        self.assertEqual({segment['marker'] for segment in overview['segments'][1:]}, {'1', '2'})
        shown = xdf_data.for_display(overview)
        self.assertEqual((len(shown['segments']), shown['segments_truncated']), (xdf_data.MAX_SEGMENTS, True))
        self.assertEqual(len(xdf_data.segments_csv(overview).splitlines()), 2502)

    def test_volts_become_microvolts_and_small_values_survive(self):
        writer = XdfWriter()
        writer.stream(1, 'Cap', 'EEG', ['Cz', 'Pz'], 250.0)
        head = writer.parts[-1].replace(b'<label>Cz</label>', b'<label>Cz</label><unit>volts</unit>')
        writer.parts[-1] = signal_writer.chunk(2, head[head.index(b'<?xml') - 4:])
        writer.samples(1, [[50e-6, 3.0]] * 500, [0.0] + [None] * 499)
        writer.footer(1)
        path = self.path_of(writer)
        meta = read_xdf(path)
        self.assertEqual(meta['streams'][0]['units'], ['volts', ''])
        means = xdf_data.stream_overview(path, meta, 1)['segments'][0]['mean']
        self.assertAlmostEqual(means[0], 50.0, places=3)
        self.assertAlmostEqual(means[1], 3.0, places=3)
        self.assertEqual(xdf_data._shortened(0.00004567891), 0.00004568)

    def test_the_clock_offset_follows_the_drift(self):
        writer = XdfWriter()
        writer.stream(1, 'Far', 'Markers', ['m'], 0.0, 'string')
        writer.samples(1, [['1'], ['2'], ['3']], [0.0, 1800.0, 3600.0])
        for second in range(0, 3601, 5):
            writer.clock_offset(1, float(second), 100.0 + 50e-6 * second)
        writer.clock_offset(1, 1000.0, 140.0)
        writer.footer(1)
        stream = read_xdf(self.path_of(writer))['streams'][0]
        for moment in (0.0, 1800.0, 3600.0):
            self.assertAlmostEqual(common_time(stream, moment), moment + 100 + 50e-6 * moment, places=4)
        self.assertAlmostEqual(stream['markers'][2]['rel'], 3600.18, places=3)

    def test_a_constant_offset_stays_a_plain_mean(self):
        writer = XdfWriter()
        writer.stream(1, 'Far', 'Markers', ['m'], 0.0, 'string')
        writer.samples(1, [['1']], [5.0])
        for second in range(20):
            writer.clock_offset(1, float(second), 2.0 + (second % 2) * 1e-4)
        stream = read_xdf(self.path_of(writer))['streams'][0]
        self.assertNotIn('clock_slope', stream)
        self.assertAlmostEqual(stream['clock_offset_mean'], 2.00005)

    def test_the_mean_of_an_irregular_stream_goes_over_the_time(self):
        def segments(beats, markers=(), rate=0.0):
            writer = XdfWriter()
            writer.stream(1, 'Belt', 'HeartRate', ['heart_rate'], rate)
            writer.stream(2, 'Codes', 'Markers', ['code'], 0.0, 'string')
            for block in beats:
                writer.samples(1, [[value] for _moment, value in block], [moment for moment, _value in block])
            writer.samples(2, [['1']] * len(markers), list(markers))
            for stream_id in (1, 2):
                writer.footer(stream_id)
            path = self.path_of(writer)
            return [(part['samples'], part['mean'][0]) for part in xdf_data.stream_overview(path, read_xdf(path), 1)['segments']]

        slow, fast = [(float(i), 60.0) for i in range(60)], [(60 + i / 2, 120.0) for i in range(120)]
        self.assertEqual(segments([slow, fast], [30.0]), [(30, 60.0), (150, 100.0)])
        self.assertEqual(segments([slow[:20], fast, slow[20:]]), [(180, 90.0)])
        self.assertEqual(segments([[(0.0, 60.0), (1.0, 60.0), (100.0, 90.0), (101.0, 0.0), (102.0, 100.0)]]), [(4, 71.6667)])
        self.assertEqual(segments([[(5.0, 60.0), (5.0, 80.0)]]), [(2, 70.0)])
        steady = [(i * 1.5, 60.0 + i % 7) for i in range(40)]
        plain = [sum(value for _moment, value in part) / len(part) for part in (steady[:14], steady[14:])]
        self.assertEqual(segments([steady], [20.0]), [(14, round(plain[0], 4)), (26, round(plain[1], 4))])
        self.assertEqual(segments([slow, fast], rate=2.0), [(180, 100.0)])

    def test_band_power_leaves_out_windows_with_a_gap(self):
        rate = 250.0
        t = np.arange(int(60 * rate)) / rate
        size = int(3 * rate)
        parts = [(at, at + size, at / rate + (at // size) * 0.33) for at in range(0, len(t), size)]
        values = np.concatenate([30 * np.sin(2 * np.pi * 10 * (moment + np.arange(end - begin) / rate))
                                 for begin, end, moment in parts]).reshape(-1, 1)
        path = self.long_stream(values, rate, parts=parts)
        whole = band_power(path, read_xdf(path), 1)['whole']
        theta, alpha = whole['absolute'][0][1], whole['absolute'][0][2]
        self.assertLess(theta, 0.01)
        self.assertAlmostEqual(alpha, 450.0, delta=1.0)

    def test_a_damaged_block_is_reported(self):
        writer = XdfWriter()
        writer.stream(1, 'EEG', 'EEG', ['Cz'], 250.0)
        for block in range(10):
            writer.samples(1, [[1.0]] * 250, [block * 1.0] + [None] * 249)
        writer.footer(1)
        damaged = bytearray(writer.parts[7])
        damaged[-1200:] = b'\x07' * 1200
        writer.parts[7] = bytes(damaged)
        path = self.path_of(writer)
        meta = read_xdf(path)
        try:
            missing = xdf_data.stream_overview(path, meta, 1)['missing_samples']
        except xdf_data.XdfError as exc:
            missing = str(exc)
        self.assertTrue(missing)


class MarkerNameTests(SimpleTestCase):

    def test_two_runs_with_the_same_codes_get_no_wrong_names(self):
        first = [log_entry(2.0 * i, '1', f'Lied {i % 5}', 1, i) for i in range(16)]
        second = [log_entry(100 + 2.0 * i, '1', f'Lied {(i * 3 + 1) % 5}', 2, i) for i in range(16)]
        rows, summary = align([(int((3 + 2.0 * i) * 250), '1') for i in range(16)], first + second, 250.0)
        found = [row for row in rows if row['result'] == 'ok']
        self.assertEqual((len(found), summary['matched']), (16, 16))
        named = [row for row in found if row['message']]
        self.assertGreater(summary['unclear'], 0)
        self.assertEqual(len(named) + summary['unclear'], 16)
        for row in named:
            position = round((row['file_time_s'] - 3) / 2)
            self.assertEqual({first[position]['message'], second[position]['message']}, {row['message']})

    def test_one_lost_trigger_in_a_fast_sequence_does_not_blur_the_others(self):
        late = (0, 0.003, -0.004, 0.002, -0.002, 0.005, -0.001)
        log = [log_entry(0.5 * i, '1', '', 1, i) for i in range(60)]
        in_file = [(round((2 + 0.5 * i + late[i % 7]) * 250), '1') for i in range(60) if i != 8]
        _rows, summary = align(in_file, log, 250.0)
        self.assertEqual((summary['matched'], summary['missing'], summary['extra']), (59, 1, 0))
        self.assertLess(abs(summary['drift_ppm']), 10)
        self.assertLess(summary['deviation_max_ms'], 6)

    def test_a_late_start_with_equal_distances_is_unclear(self):
        log = [log_entry(2.0 * i, '1', f'Reiz {i + 1}', 1, i) for i in range(10)]
        rows, summary = align([(int((1 + 2.0 * i) * 250), '1') for i in range(8)], log, 250.0)
        self.assertEqual((summary['matched'], summary['unclear']), (8, 8))
        self.assertFalse([row for row in rows if row['result'] == 'ok' and row['message']])

    def test_a_complete_run_and_own_codes_stay_clear(self):
        log = [log_entry(2.0 * i, '1', f'Reiz {i + 1}', 1, i) for i in range(10)]
        rows, summary = align([(int((1 + 2.0 * i) * 250), '1') for i in range(10)], log, 250.0)
        self.assertEqual((summary['matched'], summary['unclear']), (10, 0))
        self.assertEqual([row['message'] for row in rows], [f'Reiz {i + 1}' for i in range(10)])
        coded = [log_entry(2.0 * i, str(i + 1), f'Reiz {i + 1}', 1, i) for i in range(10)]
        rows, summary = align([(int((1 + 2.0 * i) * 250), str(i + 3)) for i in range(8)], coded, 250.0)
        self.assertEqual((summary['matched'], summary['unclear'], rows[2]['message']), (8, 0, 'Reiz 3'))


def bdf(labels, records, there, rate=250, seconds=1):
    count = len(labels)
    head = b'0       ' + b' ' * 160 + b'01.01.2600.00.00' + str(256 * (count + 1)).encode().ljust(8) + b' ' * 44
    head += str(records).encode().ljust(8) + str(seconds).encode().ljust(8) + str(count).encode().ljust(4)
    for width, values in ((16, labels), (80, [''] * count), (8, ['uV'] * count), (8, ['-100'] * count), (8, ['100'] * count),
                          (8, ['-32768'] * count), (8, ['32767'] * count), (80, [''] * count), (8, [str(rate)] * count),
                          (32, [''] * count)):
        head += b''.join(value.encode().ljust(width) for value in values)
    return head + struct.pack(f'<{rate * count}h', *([0] * rate * count)) * there


class ConvertedFileTests(TempMediaMixin, StudyFixtureMixin, TestCase):

    def upload(self, name, content, kind='EEG'):
        file = SimpleUploadedFile(name, content, content_type='application/octet-stream')
        session = getattr(self, 'session', None) or self.make_session()
        self.session = session
        answer = self.client.post('/api/recordings/', {'session': session.id, 'recording_type': kind, 'file': file},
                                  format='multipart')
        self.assertEqual(answer.status_code, 201, answer.data)
        return Recording.objects.get(pk=answer.data['id'])

    def table(self, rate, seconds, extra=None):
        lines = ['Time,Fz,Cz,EKG,ACC X,Trigger']
        for index in range(int(rate * seconds)):
            mark = (extra or {}).get(index, '')
            motion = '' if index % 2 else '2'
            lines.append(f'{index / rate:.4f},{index % 7},{index % 5},{index % 3},{motion},{mark}')
        return '\n'.join(lines).encode()

    def test_text_markers_body_signals_and_missing_values_of_a_csv(self):
        recording = self.upload('unicorn.csv', self.table(250, 8, {250: 'S 11', 251: 'S 11', 1000: '"S 12"'}))
        streams = {stream['type']: stream for stream in recording.metadata['streams']}
        self.assertEqual([marker['value'] for marker in streams['Markers']['markers']], ['S 11', 'S 12'])
        self.assertEqual(sorted(streams), ['ECG', 'EEG', 'Markers', 'Motion'])
        self.assertEqual(recording.metadata['warnings'], [])
        url = f'/api/recordings/{recording.id}/xdf-stream/'
        motion = self.client.get(url, {'stream': streams['Motion']['id']}).data
        self.assertEqual(motion['segments'][0]['mean'], [2.0])

    def test_no_marker_in_the_column_is_no_warning(self):
        recording = self.upload('unicorn.csv', self.table(250, 4))
        self.assertEqual(recording.metadata['warnings'], [])
        self.assertEqual(recording.metadata['trigger_check']['markers'], 0)

    def test_the_marker_check_uses_the_rate_of_the_file(self):
        recording = self.upload('schnell.csv', self.table(500, 10, {1000: '1', 3000: '2'}))
        summary = self.client.get(f'/api/recordings/{recording.id}/trigger-analysis/').data['summary']
        self.assertEqual((summary['sampling_rate'], summary['duration_s'], summary['file_triggers']), (500.0, 10.0, 2))
        slow = self.client.get(f'/api/recordings/{recording.id}/trigger-analysis/', {'sampling_rate': 250}).data['summary']
        self.assertEqual(slow['duration_s'], 20.0)

    def test_a_file_cut_off_while_copying_says_so(self):
        recording = self.upload('kurz.edf', bdf(['EEG Cz', 'EEG Pz'], 60, 25))
        self.assertTrue(recording.metadata['truncated'])
        self.assertIn('35 of 60', recording.metadata['warnings'][-1])
        self.assertFalse(self.upload('ganz.edf', bdf(['EEG Cz', 'EEG Pz'], 25, 25)).metadata['warnings'])

    def test_metadata_of_an_older_version_is_read_again_while_the_file_exists(self):
        recording = self.upload('unicorn.csv', self.table(250, 4, {250: '7'}))
        old = {**recording.metadata, 'parser': 1, 'streams': [{**recording.metadata['streams'][0], 'channels': ['alt']}]}
        Recording.objects.filter(pk=recording.pk).update(metadata=old)
        recording.refresh_from_db()
        self.assertNotIn('alt', current_metadata(recording)['streams'][0]['channels'])
        shown = self.client.get(f'/api/recordings/{recording.id}/').data['metadata']['streams']
        self.assertFalse([stream for stream in shown if 'markers' in stream])
        self.assertTrue(Recording.objects.get(pk=recording.pk).metadata['streams'][-1]['markers'])
        Recording.objects.filter(pk=recording.pk).update(metadata=old)
        os.remove(recording.file.path)
        self.assertEqual(current_metadata(Recording.objects.get(pk=recording.pk))['streams'][0]['channels'], ['alt'])

    def test_bids_counts_events_in_samples_and_names_the_gap(self):
        writer = XdfWriter()
        writer.stream(1, 'EEG', 'EEG', ['Cz'], 250.0)
        writer.stream(2, 'M', 'Markers', ['m'], 0.0, 'string')
        writer.samples(1, [[1.0]] * 2500, [0.0] + [None] * 2499)
        writer.samples(1, [[2.0]] * 2500, [15.0] + [None] * 2499)
        writer.samples(2, [['1'], ['2']], [5.0, 20.0])
        for stream_id in (1, 2):
            writer.footer(stream_id)
        recording = self.upload('luecke.xdf', writer.bytes(), 'LSL')
        with zipfile.ZipFile(BidsExport([recording.session]).zip_file()) as archive:
            name = next(entry for entry in archive.namelist() if entry.endswith('_events.tsv'))
            rows = [line.split('\t') for line in archive.read(name).decode().splitlines()[1:]]
            readme = archive.read('README.md').decode()
        self.assertEqual([(float(row[0]), int(row[4])) for row in rows], [(5.0, 1250), (15.0, 3750)])
        self.assertIn('1 gap(s) in the recording, together 5 s', readme)

    def test_the_study_evaluation_names_unused_streams(self):
        writer = XdfWriter()
        for stream_id, name in ((1, 'Kappe A'), (2, 'Kappe B')):
            writer.stream(stream_id, name, 'EEG', ['Cz'], 250.0)
            writer.samples(stream_id, [[float(stream_id)]] * 500, [0.0] + [None] * 499)
            writer.footer(stream_id)
        recording = self.upload('zwei.xdf', writer.bytes(), 'LSL')
        data = biosignal_segments([recording.session], 'EEG')
        self.assertEqual({row['stream'] for row in data['rows']}, {'Kappe A'})
        self.assertEqual(len(data['warnings']), 1)
        self.assertIn('Kappe B', data['warnings'][0])

    def test_a_code_shared_by_stimuli_gives_no_condition(self):
        kind = ContentType.objects.get_for_model(Stimulus)
        question = MetaDataDefinition.objects.create(name='Stimmung', expected_data_type='STRING')
        form = self.make_form(question)
        for name, code, mood in (('Lied A', '1', 'froh'), ('Lied B', '1', 'traurig'), ('Lied C', '2', 'froh'), ('Lied D', '3', None),
                                 ('Lied E', '3', 'froh')):
            stimulus = Stimulus.objects.create(name=name, trigger_code=code, duration=1)
            if mood:
                instance = MetaDataGroupInstance.objects.create(group=form, content_type=kind, object_id=stimulus.id)
                MetaDataValue.objects.create(instance=instance, definition=question, value=mood)
        answers = StimulusAnswers(question.id)
        by_name, by_code = answers.by_name, answers.by_code
        self.assertEqual(by_code, {'2': 'froh', '3': 'froh'})
        self.assertIsNone(condition_of('Start: Lied D', '3', by_name, by_code))
        self.assertEqual(condition_of('Start: Lied B', '1', by_name, by_code), 'traurig')
        self.assertIsNone(condition_of('', '1', by_name, by_code))

    def make_form(self, *questions):
        return PlanMixin.form(self, 'Reize', *questions)


class CsvTests(SimpleTestCase):

    def test_decimal_comma_goes_with_the_semicolon(self):
        self.assertEqual(csv_text(['a', 'b'], [[1.5, 'x']], ';'), '\ufeffa;b\r\n1,5;x\r\n')
        self.assertEqual(csv_text(['a', 'b'], [[1.5, 'x']], ','), '\ufeffa,b\r\n1.5,x\r\n')

    def test_formulas_get_an_apostrophe_and_lose_it_on_the_way_back(self):
        for text in ('=1+1', '+49 170', '- nichts', '@home', "'=x"):
            self.assertEqual(cell(text), "'" + text)
            self.assertEqual(unguarded(cell(text)), text)
        for text in ('-5', '+1,5', '-', "it's", '', '1.5'):
            self.assertEqual(cell(text), text)
            self.assertEqual(unguarded(text), text)

    def test_the_delimiter_is_the_one_that_gives_known_columns(self):
        question = 'Ich fühle mich, insgesamt gesehen, wach, frisch und erholt'
        header, _rows, delimiter = import_csv.read_table(f'session_id;subject;{question}\n1;S001;3\n'.encode())
        self.assertEqual((delimiter, header[2]), (';', question))

    def test_german_truth_values_and_long_durations(self):
        question = MetaDataDefinition(name='Ja nein', expected_data_type='BOOLEAN')
        self.assertEqual([normalize_metadata_value(question, text) for text in ('WAHR', 'FALSCH')], ['true', 'false'])
        self.assertEqual(xlsx_reader.excel_date(25.5 / 24, 'time'), '25:30')
        self.assertEqual(xlsx_reader.excel_date(0.5, 'time'), '12:00')

    def test_only_plain_numbers_are_numbers(self):
        self.assertEqual([stats.to_number(text) for text in ('1_0', 'nan', '1,5', ' 7 ', '1e3')], [None, None, 1.5, 7.0, 1000.0])

    def test_the_exported_script_reads_decimal_commas(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'markers.csv').write_text('﻿lsl_time;trigger_value;message\n1005,25;1;\'=Bild\n', encoding='utf-8')
            self.assertEqual(xdf_analysis.presentation_labels(Path(folder)), [(1005.25, '1', '=Bild')])
        self.assertEqual((xdf_analysis._time(2700.1234), xdf_analysis._fmt(2.5)), ('2700,1234', '2,5'))


class ExportAndBackTests(TempMediaMixin, PlanMixin, TestCase):

    def place(self, *questions, name='Fragen'):
        form = self.form(name, *questions, required=False)
        component = self.component('METADATA_FORM', name, {'metadata_group_id': form.id})
        self.page(name, component)
        return form, component

    def answer(self, session_id, form, component, values):
        answer = self.client.post(f'/api/sessions/{session_id}/save_metadata/', {
            'group_id': form.id, 'component_id': component.id,
            'values': [{'definition_id': question.id, 'value': value} for question, value in values]}, format='json')
        self.assertEqual(answer.status_code, 200, answer.data)

    def wide(self, session_id, delimiter=';'):
        text = SessionExport([Session.objects.get(pk=session_id)]).csv('wide', delimiter)
        return text, next(csv.DictReader(io.StringIO(text.lstrip('﻿')), delimiter=delimiter))

    def read_back(self, text, kind='answers', **options):
        file = SimpleUploadedFile('export.csv', text.encode('utf-8'), content_type='text/csv')
        answer = self.client.post(f'/api/import/{kind}/', {'file': file, 'dry_run': '0', 'mode': 'overwrite', **options}, format='multipart')
        self.assertEqual(answer.status_code, 200, answer.data)
        return answer.data

    def test_equal_names_brackets_and_formulas_survive_the_round_trip(self):
        first, second = self.question('Kommentar', 'STRING'), self.question('Kommentar', 'STRING')
        weight = self.question('Gewicht', 'FLOAT')
        drinks = self.question('Getränk', 'MULTI_CHOICE', choices=['Tee', 'Sonstiges [bitte angeben]'])
        order = self.question('Rang', 'RANKING', choices=['A [1]', 'B'])
        form, component = self.place(first, second, weight, drinks, order)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.answer(session_id, form, component, [
            (first, 'erster'), (second, '=1+1'), (weight, '72.125'), (drinks, ['Tee', 'Sonstiges [bitte angeben]']), (order, ['B', 'A [1]'])])
        text, row = self.wide(session_id)
        self.assertEqual((row['Fragen - Kommentar'], row['Fragen - Kommentar (2)']), ('erster', "'=1+1"))
        self.assertEqual(row['Fragen - Gewicht'], '72,125')
        self.assertEqual(self.wide(session_id, ',')[1]['Fragen - Gewicht'], '72.125')
        before = dict(MetaDataValue.objects.values_list('definition_id', 'value'))
        MetaDataValue.objects.all().delete()
        result = self.read_back(text)
        self.assertEqual((result['summary']['error'], result['ignored_columns']), (0, []))
        self.assertEqual(dict(MetaDataValue.objects.values_list('definition_id', 'value')), before)

    def test_a_renamed_question_has_one_column_and_both_names_are_read(self):
        awake = self.question('Wach?', 'STRING')
        form, component = self.place(awake)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.answer(session_id, form, component, [(awake, 'sehr')])
        old = self.wide(session_id)[0]
        MetaDataDefinition.objects.filter(pk=awake.pk).update(name='Wie wach?')
        text, row = self.wide(session_id)
        self.assertNotIn('Fragen - Wach?', row)
        self.assertEqual(row['Fragen - Wie wach?'], 'sehr')
        for version in (old, text):
            MetaDataValue.objects.all().delete()
            self.assertEqual(self.read_back(version)['ignored_columns'], [])
            self.assertEqual(MetaDataValue.objects.get().value, 'sehr')

    def test_leading_zeros_stay_text_in_the_builder(self):
        code, age = self.question('Code', 'STRING'), self.question('Alter')
        form, component = self.place(code, age)
        session_id = self.launch(self.group_a, self.intro).data['id']
        self.answer(session_id, form, component, [(code, '007'), (age, 30)])
        self.answer(self.launch(self.group_b, self.intro).data['id'], form, component, [(code, '12')])
        table = answers_table(Session.objects.order_by('pk'))
        by_label = {column['label']: (column['type'], table['rows'][0][column['key']]) for column in table['columns']}
        self.assertEqual((by_label['Code'], by_label['Alter']), (('text', '007'), ('number', 30.0)))

    def test_questions_named_like_base_columns_are_kept(self):
        note, sex, drinks = (self.question('Bemerkung', 'STRING'), self.question('Geschlecht', 'STRING'),
                             self.question('Beschwerden', 'MULTI_CHOICE', choices=['Müde', 'Kopfweh']))
        form = self.extra_form(note, sex, drinks)
        session = self.make_session()
        template = self.client.get('/api/import/session-forms/template/', {'group_id': form.id, 'event': self.event.id})
        header = template.content.decode('utf-8-sig').splitlines()[0]
        self.assertTrue(header.endswith('Bemerkung;Geschlecht;Beschwerden [Müde];Beschwerden [Kopfweh]'), header)
        result = self.read_back(f'{header}\n{session.id};S001;Test Study;Placebo;Intro;kühl;x;0;1\n', 'session-forms', group_id=form.id)
        self.assertEqual((result['summary']['error'], result['ignored_columns']), (0, []))
        self.assertEqual(dict(MetaDataValue.objects.values_list('definition__name', 'value')),
                         {'Bemerkung': 'kühl', 'Geschlecht': 'x', 'Beschwerden': json.dumps(['Kopfweh'], ensure_ascii=False)})
        text, row = self.wide(session.id)
        self.assertEqual(row['Raum - Beschwerden [Kopfweh]'], '1')
        again = self.read_back(text.replace('kühl', 'warm'), 'session-forms', group_id=form.id)
        self.assertEqual(again['summary']['changes'], 1)
        self.assertEqual(MetaDataValue.objects.get(definition=note).value, 'warm')

    def test_an_identifier_is_first_taken_as_it_is_written(self):
        plain, prefixed = SubjectProfile.objects.create(identifier='01'), SubjectProfile.objects.create(identifier='sub-01')
        matcher = SessionMatcher(None)
        self.assertEqual((matcher.subject('sub-01'), matcher.subject('01')), (prefixed, plain))
        plain.delete()
        self.read_back('identifier;gender\nsub-01;F\nsub-77;M\n', 'subjects')
        self.assertEqual(SubjectProfile.objects.get(identifier='sub-01').gender, 'F')
        self.assertFalse(SubjectProfile.objects.filter(identifier='01').exists())
        self.assertTrue(SubjectProfile.objects.filter(identifier='77').exists())

    def test_two_forms_with_the_same_label_keep_both_values(self):
        note = self.question('Notiz', 'STRING')
        form = self.extra_form(note)
        session = self.make_session()
        for text in ('eins', 'zwei'):
            instance = MetaDataGroupInstance.objects.create(group=form, content_type=ContentType.objects.get_for_model(Session),
                                                            object_id=session.id, creation_source='MANUAL')
            MetaDataValue.objects.create(instance=instance, definition=note, value=text)
        row = self.wide(session.id)[1]
        self.assertEqual((row['Raum - Notiz'], row['Raum (2) - Notiz']), ('eins', 'zwei'))
