import gzip
import io
import json
import zipfile
from datetime import datetime, timedelta, timezone as dt_timezone
from functools import wraps

from django.core.files.base import ContentFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
import numpy as np

from eeg_api.models import PresentationRun, Recording, TriggerEvent
from eeg_api.services.analysis.analysis_recordings import load_recording
from eeg_api.services.analysis.trigger_analysis import session_log_triggers
from eeg_api.services.exports.bids import BidsExport
from eeg_api.services.signals.eeg_bands import band_power
from eeg_api.services.signals.lsl_import import current_metadata
from eeg_api.services.signals.marker_alignment import align
from eeg_api.services.signals.signal_writer import SignalWriter
from eeg_api.services.signals.xdf import read_xdf
from eeg_api.services.signals.xdf_data import stream_overview
from eeg_api.tests.fixture_files import bdf
from eeg_api.tests.fixtures import StudyFixtureMixin, TempMediaMixin

RATE = 250.0
START = 1000.0
STEPS = (37_500, 75_000, 112_500)
SAMPLES = 150_000
JUST_BEFORE = 0.001


class Clock:

    def __init__(self, offset=0.0, ppm=0.0):
        self.offset, self.slope = offset, ppm * 1e-6

    def device(self, moment):
        return (moment - self.offset) / (1 + self.slope)

    def common(self, stamp):
        return stamp * (1 + self.slope) + self.offset

    def write(self, writer, stream_id, begin, end):
        for collected in np.arange(self.device(begin), self.device(end) + 5, 5.0):
            writer.clock_offset(stream_id, float(collected), float(self.common(collected) - collected))


SAME = Clock()
CLOCKS = {
    'the markers come from another computer': (SAME, Clock(500.0)),
    'the other clock is ahead': (SAME, Clock(-300.0)),
    'the EEG comes from another computer': (Clock(500.0), SAME),
    'the clock of the markers drifts': (SAME, Clock(500.0, 100.0)),
    'the clock of the EEG drifts': (Clock(500.0, 100.0), SAME),
}


def measurement(eeg_clock, marker_clock, pulse_clock=SAME):
    output = io.BytesIO()
    writer = SignalWriter(output)
    first = eeg_clock.device(START)
    stamps = first + np.arange(SAMPLES) / RATE
    moments = eeg_clock.common(stamps)
    level = np.searchsorted(STEPS, np.arange(SAMPLES), side='right')
    rhythm = np.where(level % 2 == 0, 10.0, 20.0)
    values = np.stack([10.0 * level, 30 * np.sin(2 * np.pi * rhythm * (stamps - first))], axis=-1)
    writer.stream(1, 'Cap', 'EEG', ['Cz', 'Pz'], RATE)
    writer.run(1, first, values)
    eeg_clock.write(writer, 1, moments[0], moments[-1])
    markers = [float(moments[at]) - JUST_BEFORE for at in STEPS]
    writer.stream(2, 'Marker', 'Markers', ['m'], 0.0, 'string')
    writer.samples(2, [['1'], ['2'], ['3']], [float(marker_clock.device(moment)) for moment in markers])
    marker_clock.write(writer, 2, moments[0], moments[-1])
    beats = START + np.arange(5, 595)
    writer.stream(3, 'Watch', 'HeartRate', ['bpm'], 0.0)
    writer.samples(3, [[90.0 if beat > markers[0] else 60.0] for beat in beats], [float(pulse_clock.device(beat)) for beat in beats])
    pulse_clock.write(writer, 3, moments[0], moments[-1])
    for stream_id in (1, 2, 3):
        writer.footer(stream_id)
    return output.getvalue(), [moment - START for moment in markers]


class RecordingCase(TempMediaMixin, StudyFixtureMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.session = self.make_session()

    def store(self, content, name='messung.xdf', kind='LSL'):
        self.session.recordings.all().delete()
        recording = Recording(session=self.session, recording_type=kind)
        recording.file.save(name, ContentFile(content), save=True)
        return recording


def on_every_clock(test):
    @wraps(test)
    def run(self):
        for name, (content, markers) in self.files.items():
            with self.subTest(name):
                test(self, self.store(content), markers)
    return run


class TwoClocksTests(RecordingCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.files = {name: measurement(*clocks) for name, clocks in CLOCKS.items()}

    @on_every_clock
    def test_the_view_cuts_the_signal_at_the_true_marker(self, recording, markers):
        path = recording.file.path
        meta = read_xdf(path)
        found = [marker['rel'] for marker in meta['streams'][1]['markers']]
        for rel, expected in zip(found, markers, strict=True):
            self.assertAlmostEqual(rel, expected, delta=0.0005)
        overview = stream_overview(path, meta, 1, channels=[0])
        self.assertEqual([segment['mean'] for segment in overview['segments']], [[0.0], [10.0], [20.0], [30.0]])
        self.assertEqual([segment['samples'] for segment in overview['segments']], [37_500] * 4)
        pulse = stream_overview(path, meta, 3)
        self.assertEqual([segment['mean'] for segment in pulse['segments']][:3], [[60.0], [90.0], [90.0]])

    @on_every_clock
    def test_the_curve_jumps_where_the_marker_stands(self, recording, markers):
        path = recording.file.path
        overview = stream_overview(path, read_xdf(path), 1, channels=[0], start=markers[1] - 0.05, end=markers[1] + 0.05)
        before = [value for t, value in zip(overview['t'], overview['series'][0]['max']) if t < markers[1] and value is not None]
        after = [value for t, value in zip(overview['t'], overview['series'][0]['min']) if t > markers[1] + 0.005 and value is not None]
        self.assertEqual((set(before), set(after)), ({10.0}, {20.0}))

    @on_every_clock
    def test_band_power_uses_the_same_sections(self, recording, _markers):
        path = recording.file.path
        segments = band_power(path, read_xdf(path), 1, channels=[1])['segments']
        self.assertEqual([segment['samples'] for segment in segments], [37_500] * 4)
        alpha = [segment['relative'][0][2] for segment in segments]
        self.assertEqual([round(share, 3) for share in alpha], [1.0, 0.0, 1.0, 0.0])

    @on_every_clock
    def test_the_bids_events_point_at_the_right_samples(self, recording, _markers):
        with zipfile.ZipFile(BidsExport([recording.session]).zip_file()) as archive:
            content = {name.rsplit('_', 1)[-1]: archive.read(name) for name in archive.namelist() if '/eeg/' in name}
            readme = archive.read('README.md').decode()
        events = [line.split('\t') for line in content['events.tsv'].decode().splitlines()[1:]]
        self.assertEqual([(float(row[0]), row[3], int(row[4])) for row in events],
                         [(150.0, '1', 37_500), (300.0, '2', 75_000), (450.0, '3', 112_500)])
        marks = [line for line in content['eeg.vmrk'].decode().splitlines() if '=Stimulus' in line]
        self.assertEqual(marks, ['Mk2=Stimulus,1,37501,1,0', 'Mk3=Stimulus,2,75001,1,0', 'Mk4=Stimulus,3,112501,1,0'])
        steps = np.frombuffer(content['eeg.eeg'], dtype='<f4').reshape(-1, 2)[:, 0]
        self.assertEqual([(steps[int(row[4]) - 1], steps[int(row[4])]) for row in events], [(0, 10), (10, 20), (20, 30)])
        self.assertNotIn('## Problems', readme)

    def test_the_bids_pulse_starts_relative_to_the_eeg(self):
        content, _markers = measurement(Clock(500.0), SAME, pulse_clock=Clock(-200.0))
        recording = self.store(content)
        with zipfile.ZipFile(BidsExport([recording.session]).zip_file()) as archive:
            names = {name.rsplit('_', 1)[-1]: name for name in archive.namelist()}
            start = json.loads(archive.read(names['physio.json']))['StartTime']
            pulse = [float(line) for line in gzip.decompress(archive.read(names['physio.tsv.gz'])).decode().split()]
        self.assertAlmostEqual(start, 5.0, places=3)
        self.assertEqual((pulse.index(90.0) + start, set(pulse)), (150.0, {60.0, 90.0}))

    @on_every_clock
    def test_add_ons_get_markers_and_values_on_one_axis(self, recording, markers):
        header, times, values = load_recording(f'x{recording.id}-1')
        self.assertEqual([marker['value'] for marker in header['markers']], ['1', '2', '3'])
        self.assertAlmostEqual(times[0], 0.0, places=6)
        for marker, expected, step in zip(header['markers'], markers, STEPS, strict=True):
            self.assertAlmostEqual(marker['time'], expected, delta=0.0005)
            self.assertEqual(int(np.searchsorted(times, marker['time'])), step)
            self.assertEqual(values[step][0] - values[step - 1][0], 10.0)

    @on_every_clock
    def test_the_log_is_compared_on_the_clock_of_the_markers(self, recording, _markers):
        self.session.presentation_runs.all().delete()
        run = PresentationRun.objects.create(session=self.session, playlist_name='P', started_at=timezone.now())
        stamps = [marker['t'] for marker in read_xdf(recording.file.path)['streams'][1]['markers']]
        for sequence, (value, moment) in enumerate([('9', stamps[0] - 200), *zip('123', stamps), ('9', stamps[-1] + 200)]):
            TriggerEvent.objects.create(run=run, sequence=sequence, kind='trigger', trigger_value=value, message=f'Reiz {value}',
                                        status='confirmed', client_time=timezone.now(), lsl_time=moment)
        check = current_metadata(recording)['trigger_check']
        self.assertEqual((check['triggers_total'], check['triggers_in_file_window'], check['matched']), (5, 3, 3))
        labels = [marker['label'] for marker in load_recording(f'x{recording.id}-1')[0]['markers']]
        self.assertEqual(labels, ['Reiz 1', 'Reiz 2', 'Reiz 3'])

    def test_columns_that_hold_no_brain_signal_stay_out_of_the_evaluation(self):
        electrodes = ['Fz', 'C3', 'T7', 'O2', 'EEG 1']
        others = ['TRIG', 'BAT', 'CNT', 'VALID', 'Status', 'STI 014']
        names = [name for pair in zip(others, [*electrodes, '']) for name in pair if name]
        output = io.BytesIO()
        writer = SignalWriter(output)
        writer.stream(1, 'Cap', 'EEG', names, RATE)
        writer.run(1, 0.0, np.random.default_rng(1).normal(size=(2000, len(names))))
        writer.footer(1)
        recording = self.store(output.getvalue())
        path = recording.file.path
        self.assertEqual(band_power(path, read_xdf(path), 1)['labels'], electrodes)
        header, _times, values = load_recording(f'x{recording.id}-1')
        self.assertEqual((header['channels'], values.shape), (electrodes, (2000, 5)))


class GapsAndEdgesTests(RecordingCase):

    def events(self, recording):
        with zipfile.ZipFile(BidsExport([recording.session]).zip_file()) as archive:
            name = next(entry for entry in archive.namelist() if entry.endswith('_events.tsv'))
            rows = [line.split('\t') for line in archive.read(name).decode().splitlines()[1:]]
            return [(row[3], int(row[4])) for row in rows], archive.read('README.md').decode()

    def with_a_gap(self):
        content = bdf(12, width=2).replace(b'24BIT', b'EDF+D', 1)
        content = content.replace(b'+8\x14\x14\x00+8.5\x14Eyes closed\x14' + bytes(3), b'+18\x14\x14\x00+18.5\x14Eyes closed\x14\x00')
        for second in (5, 6, 7, 9):
            content = content.replace(f'+{second}\x14\x14\0\0'.encode(), f'+{second + 10}\x14\x14\0'.encode())
        return content.replace(b'+10\x14\x14', b'+20\x14\x14').replace(b'+11\x14\x14', b'+21\x14\x14')

    def test_a_gap_in_an_edf_file_keeps_the_time_after_it(self):
        recording = self.store(self.with_a_gap(), 'pause.edf', 'EEG')
        url = f'/api/recordings/{recording.id}/'
        view = self.client.get(f'{url}xdf-stream/', {'stream': 1}).data
        self.assertEqual([(marker['rel'], marker['value']) for marker in view['markers']], [(15.0, '7'), (18.5, 'Eyes closed')])
        self.assertEqual((view['end_s'], view['stream']['sample_count']), (21.996, 3000))
        self.assertEqual([segment['samples'] for segment in view['segments']], [1250, 875, 875])
        events, readme = self.events(recording)
        self.assertEqual(events, [('7', 1250), ('Eyes closed', 2125)])
        self.assertIn('1 gap(s) in the recording, together 10 s', readme)

    def test_markers_before_and_after_the_measurement_are_left_out_and_counted(self):
        output = io.BytesIO()
        writer = SignalWriter(output)
        writer.stream(1, 'Cap', 'EEG', ['Cz'], RATE)
        writer.run(1, 100.0, np.zeros((2500, 1)))
        writer.stream(2, 'Marker', 'Markers', ['m'], 0.0, 'string')
        writer.samples(2, [['vor'], ['drin'], ['nach']], [97.0, 105.0, 111.0])
        for stream_id in (1, 2):
            writer.footer(stream_id)
        events, readme = self.events(self.store(output.getvalue()))
        self.assertEqual(events, [('drin', 1250)])
        self.assertIn('2 marker(s) outside the EEG recording left out of events.tsv', readme)


class MarkerDriftTests(SimpleTestCase):

    def test_an_hour_of_drift_loses_no_marker(self):
        sent = [30.0 * index + index % 7 for index in range(120)]
        log = [{'t': moment, 'value': str(index % 4 + 1), 'status': 'confirmed', 'run_id': 1, 'playlist': 'P', 'sequence': index,
                'message': f'Reiz {index}'} for index, moment in enumerate(sent)]
        in_file = [(round((7 + moment * 1.00005) * RATE), str(index % 4 + 1)) for index, moment in enumerate(sent)]
        rows, summary = align(in_file, log, RATE)
        self.assertEqual((summary['matched'], summary['missing'], summary['extra']), (120, 0, 0))
        self.assertAlmostEqual(summary['drift_ppm'], 50, delta=2)
        self.assertLess(summary['deviation_max_ms'], 5)
        self.assertEqual([row['message'] for row in rows], [f'Reiz {index}' for index in range(120)])


class LaptopTimeTests(StudyFixtureMixin, TestCase):

    def test_the_time_of_the_engine_counts_and_not_that_of_the_browser(self):
        base = datetime(2026, 3, 5, 9, 0, tzinfo=dt_timezone.utc)
        session = self.make_session()
        run = PresentationRun.objects.create(session=session, playlist_name='P', started_at=base)
        for index in range(12):
            sent = base + timedelta(seconds=5 * index)
            late = timedelta(milliseconds=300 if index % 2 else 0)
            TriggerEvent.objects.create(run=run, sequence=index, kind='trigger', trigger_value=str(index % 3 + 1), status='confirmed',
                                        client_time=sent + late, engine_wall_ns=str(int(sent.timestamp()) * 10 ** 9))
        in_file = [(round((2 + 5 * index) * RATE), str(index % 3 + 1)) for index in range(12)]
        _rows, summary = align(in_file, session_log_triggers(session), RATE)
        self.assertEqual((summary['matched'], summary['missing'], summary['deviation_max_ms']), (12, 0, 0.0))
