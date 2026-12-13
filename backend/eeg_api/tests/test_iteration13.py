import io
import math
import os
import shutil
import tempfile
import time
import zipfile
from datetime import date, datetime
from unittest import mock, skipIf
from xml.sax.saxutils import escape

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from eeg_api.models import PresentationRun, SubjectProfile, TriggerEvent
from eeg_api.services import addons, analysis_cache, eeg_bands, import_csv, xlsx_reader
from eeg_api.services.xdf import read_xdf
from eeg_api.services.xdf_writer import demo_recording

from .test_iteration11 import ImportFixture

np = eeg_bands.np
NEEDS_NUMPY = skipIf(np is None, 'numpy is not installed (backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)')
UNICORN = ["Fz", "C3", "Cz", "C4", "Pz", "PO7", "Oz", "PO8", "AccX", "AccY", "AccZ", "GyrX", "GyrY", "GyrZ",
           "Battery", "Counter", "Validation"]


def excel_serial(moment):
    if isinstance(moment, datetime):
        delta = moment - datetime(1899, 12, 30)
        return delta.days + delta.seconds / 86400
    return (moment - date(1899, 12, 30)).days


def make_xlsx(rows, hidden_first_sheet=False):
    strings = []

    def cell(ref, value):
        if value is None:
            return ''
        if isinstance(value, bool):
            return f'<c r="{ref}" t="b"><v>{int(value)}</v></c>'
        if isinstance(value, (int, float)):
            return f'<c r="{ref}"><v>{value}</v></c>'
        if isinstance(value, tuple):
            kind, content = value
            if kind == 'date':
                return f'<c r="{ref}" s="1"><v>{content}</v></c>'
            if kind == 'datetime':
                return f'<c r="{ref}" s="2"><v>{content}</v></c>'
            if kind == 'inline':
                return f'<c r="{ref}" t="inlineStr"><is><t>{escape(content)}</t></is></c>'
            if kind == 'formula_text':
                return f'<c r="{ref}" t="str"><f>A1&amp;"x"</f><v>{escape(content)}</v></c>'
        if value not in strings:
            strings.append(value)
        return f'<c r="{ref}" t="s"><v>{strings.index(value)}</v></c>'

    body = []
    for row_number, values in rows:
        cells = ''.join(cell(f'{chr(65 + i)}{row_number}', v) for i, v in enumerate(values))
        body.append(f'<row r="{row_number}">{cells}</row>')
    main = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    sheet = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{main}">'
             f'<sheetData>{"".join(body)}</sheetData></worksheet>')
    hidden = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{main}"><sheetData>'
              '<row r="1"><c r="A1" t="inlineStr"><is><t>hidden</t></is></c></row></sheetData></worksheet>')
    sheets = ('<sheet name="Alt" sheetId="1" state="hidden" r:id="rId9"/>' if hidden_first_sheet else '') + \
             '<sheet name="Daten" sheetId="2" r:id="rId1"/>'
    workbook = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="{main}" xmlns:r="{rel}">'
                f'<workbookPr/><sheets>{sheets}</sheets></workbook>')
    relations = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 f'<Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/>'
                 f'<Relationship Id="rId9" Type="{rel}/worksheet" Target="/xl/worksheets/sheet9.xml"/>'
                 f'<Relationship Id="rId2" Type="{rel}/styles" Target="styles.xml"/>'
                 f'<Relationship Id="rId3" Type="{rel}/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="{main}">'
              '<numFmts count="1"><numFmt numFmtId="164" formatCode="dd/mm/yyyy\\ hh:mm"/></numFmts>'
              '<cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="14" applyNumberFormat="1"/>'
              '<xf numFmtId="164" applyNumberFormat="1"/></cellXfs></styleSheet>')
    shared = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><sst xmlns="{main}" count="{len(strings)}">'
              + ''.join(f'<si><t>{escape(s)}</t></si>' for s in strings) + '</sst>')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types/>')
        archive.writestr('xl/workbook.xml', workbook)
        archive.writestr('xl/_rels/workbook.xml.rels', relations)
        archive.writestr('xl/worksheets/sheet1.xml', sheet)
        archive.writestr('xl/worksheets/sheet9.xml', hidden)
        archive.writestr('xl/styles.xml', styles)
        archive.writestr('xl/sharedStrings.xml', shared)
    return buffer.getvalue()


@NEEDS_NUMPY
class BandPowerTests(SimpleTestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='eeg_test_bands_')
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.path = os.path.join(self.folder, 'demo.xdf')
        with open(self.path, 'wb') as handle:
            handle.write(demo_recording(seconds=60, start=1000.0))
        self.meta = read_xdf(self.path)

    def test_a_sine_wave_lands_in_its_band(self):
        srate = 250.0
        t = np.arange(int(30 * srate)) / srate
        masks = eeg_bands.band_masks(srate, 500)
        psd, windows = eeg_bands.welch(10 * np.sin(2 * math.pi * 10 * t), srate, 500)
        absolute, relative = eeg_bands.band_values(psd, masks, srate / 500)
        self.assertEqual(windows, 29)
        self.assertAlmostEqual(absolute[2], 50.0, delta=0.5)
        self.assertGreater(relative[2], 0.99)
        psd, _ = eeg_bands.welch(4 * np.sin(2 * math.pi * 20 * t), srate, 500)
        absolute, relative = eeg_bands.band_values(psd, masks, srate / 500)
        self.assertEqual(max(range(5), key=lambda i: relative[i]), 3)
        self.assertAlmostEqual(absolute[3], 8.0, delta=0.1)

    def test_windows_with_a_gap_are_left_out_and_short_segments_have_no_value(self):
        signal = np.sin(np.arange(7500) / 10.0)
        _, complete = eeg_bands.welch(signal, 250.0, 500)
        signal[1000:1010] = np.nan
        _, with_gap = eeg_bands.welch(signal, 250.0, 500)
        self.assertEqual((complete, with_gap), (29, 27))
        self.assertEqual(eeg_bands.welch(signal[:400], 250.0, 500), (None, 0))

    def test_segments_between_the_markers(self):
        events = [{'lsl_time': 1005.0, 'trigger_value': '1', 'message': 'Bild A'}]
        result = eeg_bands.band_power(self.path, self.meta, 1, events=events)
        self.assertEqual(result['labels'], UNICORN[:8])
        self.assertEqual(len(result['segments']), 7)
        first, second = result['segments'][0], result['segments'][1]
        self.assertEqual((first['marker'], first['start_s'], first['end_s']), (None, 0.0, 5.0))
        self.assertEqual((second['label'], second['samples'], second['windows']), ('Bild A', 2500, 9))
        self.assertEqual(second['relative'][0][2], 1.0)
        self.assertAlmostEqual(second['absolute'][0][2], 50.0, delta=0.5)
        self.assertEqual(result['whole']['windows'], 59)
        self.assertEqual((result['unit'], result['window_s'], result['resolution_hz']), ('µV²', 2.0, 0.5))
        one_second = eeg_bands.band_power(self.path, self.meta, 1, channels=['2'], window_s='1')
        self.assertEqual((one_second['labels'], one_second['resolution_hz']), (['Cz'], 1.0))

    def test_what_cannot_be_computed(self):
        cases = {'SRATE': {'stream_id': 3}, 'MARKERS': {'stream_id': 2}, 'WINDOW': {'stream_id': 1, 'window_s': 3}}
        for code, kwargs in cases.items():
            with self.assertRaises(eeg_bands.BandPowerError) as raised:
                eeg_bands.band_power(self.path, self.meta, **kwargs)
            self.assertEqual(raised.exception.code, code)
        stream = next(s for s in self.meta['streams'] if s['id'] == 1)
        with self.assertRaises(eeg_bands.BandPowerError) as raised:
            eeg_bands.read_channels(self.path, stream, [0], max_samples=100)
        self.assertEqual(raised.exception.code, 'TOO_LONG')
        with mock.patch.object(eeg_bands, 'np', None):
            with self.assertRaises(eeg_bands.BandPowerError) as raised:
                eeg_bands.band_power(self.path, self.meta, 1)
        self.assertEqual(raised.exception.code, 'NUMPY_MISSING')

    def test_csv_and_default_channels(self):
        result = eeg_bands.band_power(self.path, self.meta, 1)
        lines = eeg_bands.bands_csv(result).lstrip('﻿').splitlines()
        self.assertTrue(lines[0].startswith('segment;marker;label;start_s;end_s;samples;windows;channel;abs_delta'))
        self.assertEqual(len(lines), 1 + (len(result['segments']) + 1) * 8)
        self.assertTrue(lines[-1].startswith('all;;;'))
        self.assertEqual(eeg_bands.default_channels({'channel_count': 17, 'channels': UNICORN}), list(range(8)))
        self.assertEqual(eeg_bands.default_channels({'channel_count': 3, 'channels': []}), [0, 1, 2])


class AnalysisCacheTests(SimpleTestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix='eeg_test_cache_')
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.file = os.path.join(self.folder, 'rec.xdf')
        with open(self.file, 'wb') as handle:
            handle.write(b'XDF:data')
        self.calls = []

    def compute(self):
        self.calls.append(1)
        return {'value': len(self.calls), 'list': [1, None]}

    def test_a_result_is_reused_until_file_or_parameters_change(self):
        cache = os.path.join(self.folder, 'cache')
        first = analysis_cache.cached(cache, 'bands', self.file, {'a': 1}, self.compute)
        again = analysis_cache.cached(cache, 'bands', self.file, {'a': 1}, self.compute)
        self.assertEqual((first, again, len(self.calls)), ({'value': 1, 'list': [1, None]}, first, 1))
        analysis_cache.cached(cache, 'bands', self.file, {'a': 2}, self.compute)
        later = time.time() + 10
        os.utime(self.file, (later, later))
        analysis_cache.cached(cache, 'bands', self.file, {'a': 1}, self.compute)
        self.assertEqual(len(self.calls), 3)
        analysis_cache.cached(None, 'bands', self.file, {'a': 1}, self.compute)
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(analysis_cache.clear(cache), 3)

    def test_errors_are_not_cached_and_old_entries_are_removed(self):
        cache = os.path.join(self.folder, 'cache')

        def broken():
            raise ValueError('no')
        with self.assertRaises(ValueError):
            analysis_cache.cached(cache, 'bands', self.file, {}, broken)
        self.assertFalse(os.path.isdir(os.path.join(cache, 'bands')))
        folder = os.path.join(cache, 'segments')
        os.makedirs(folder)
        for i in range(5):
            with open(os.path.join(folder, f'{i}.json'), 'w') as handle:
                handle.write('{}')
            os.utime(os.path.join(folder, f'{i}.json'), (time.time() - i, time.time() - i))
        old = time.time() - 100 * 86400
        os.utime(os.path.join(folder, '1.json'), (old, old))
        self.assertEqual(analysis_cache.prune(folder, max_entries=3), 2)
        self.assertEqual(sorted(os.listdir(folder)), ['0.json', '2.json', '3.json'])


@NEEDS_NUMPY
class BandPowerApiTests(ImportFixture, TestCase):

    def setUp(self):
        super().setUp()
        run = PresentationRun.objects.create(session=self.session, playlist_name='Faces', started_at=timezone.now())
        TriggerEvent.objects.create(run=run, sequence=1, kind='trigger', trigger_value='1', message='Bild A',
                                    status='confirmed', client_time=timezone.now(), lsl_time=1005.0)
        upload = SimpleUploadedFile('rec.xdf', demo_recording(seconds=30, start=1000.0),
                                    content_type='application/octet-stream')
        response = self.client.post('/api/recordings/', {'session': self.session.id, 'recording_type': 'LSL',
                                                         'file': upload}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        self.recording_id = response.data['id']

    def bands(self, **params):
        return self.client.get(f'/api/recordings/{self.recording_id}/xdf-bands/', {'stream': 1, **params})

    def test_band_power_in_the_viewer(self):
        response = self.bands()
        self.assertEqual(response.status_code, 200, response.data)
        segment = next(s for s in response.data['segments'] if s['label'] == 'Bild A')
        self.assertEqual(segment['relative'][0][2], 1.0)
        self.assertEqual(len(response.data['labels']), 8)
        cached = os.listdir(os.path.join(settings.ANALYSIS_CACHE_DIR, 'bands'))
        self.assertEqual(len(cached), 1)
        self.assertEqual(self.bands().data, response.data)
        self.assertEqual(self.bands(window=3).data['error_code'], 'WINDOW')
        self.assertEqual(self.bands(stream=3).data['error_code'], 'SRATE')
        download = self.bands(download=1)
        self.assertIn('bandpower_rec', download['Content-Disposition'])
        self.assertIn('rel_alpha', download.content.decode('utf-8-sig'))
        with mock.patch.object(eeg_bands, 'np', None):
            self.assertEqual(self.bands(channels='1').data['error_code'], 'NUMPY_MISSING')

    def test_band_power_in_the_study_evaluation(self):
        params = {'event': self.event.id, 'stream_type': 'EEG', 'measure': 'band', 'band': 'alpha'}
        data = self.client.get('/api/analysis/biosignals/', params).data
        eeg = next(a for a in data['available'] if a['type'] == 'EEG')
        self.assertEqual(eeg['srate'], 250.0)
        bild = next(s for s in data['summary'] if s['label'] == 'Bild A')
        self.assertEqual((bild['n'], bild['mean'], data['measure_name']), (1, 1.0, 'alpha_rel'))
        absolute = self.client.get('/api/analysis/biosignals/', {**params, 'relative': 0}).data
        bild = next(s for s in absolute['summary'] if s['label'] == 'Bild A')
        self.assertAlmostEqual(bild['mean'], 50.0, delta=0.5)
        self.assertEqual(self.client.get('/api/analysis/biosignals/', {**params, 'band': 'kappa'}).status_code, 400)
        text = self.client.get('/api/analysis/biosignals/', {**params, 'download': 1}).content.decode('utf-8-sig')
        self.assertIn(';measure;value', text.splitlines()[0])
        self.assertIn('alpha_rel', text)
        heart = self.client.get('/api/analysis/biosignals/', {'event': self.event.id, 'stream_type': 'HeartRate'}).data
        self.assertEqual({row['measure'] for row in heart['rows']}, {'mean'})


class XlsxReaderTests(SimpleTestCase):

    def test_values_types_and_row_numbers(self):
        raw = make_xlsx([
            (1, ['identifier', 'birthday', 'start', 'age', 'smoker', 'note']),
            (2, ['S001', ('date', excel_serial(date(1990, 5, 1))), ('datetime', excel_serial(datetime(2026, 11, 10, 9, 30))),
                 36, True, ('inline', 'Erster & bester')]),
            (4, ['S002', None, None, 41.5, False, ('formula_text', '0042')]),
        ], hidden_first_sheet=True)
        header, rows, kind = import_csv.read_table(raw)
        self.assertEqual((header, kind), (['identifier', 'birthday', 'start', 'age', 'smoker', 'note'], 'xlsx'))
        self.assertEqual(rows[0], (2, {'identifier': 'S001', 'birthday': '1990-05-01', 'start': '2026-11-10 09:30',
                                       'age': '36', 'smoker': 'true', 'note': 'Erster & bester'}))
        self.assertEqual(rows[1], (4, {'identifier': 'S002', 'birthday': '', 'start': '', 'age': '41.5',
                                       'smoker': 'false', 'note': '0042'}))

    def test_helpers(self):
        self.assertEqual(xlsx_reader.column_index('AB7'), 27)
        self.assertEqual(xlsx_reader.number_text(str(0.1 + 0.2)), '0.3')
        self.assertEqual(xlsx_reader.number_text('25.0'), '25')
        self.assertEqual(xlsx_reader.excel_date(0.5, 'time'), '12:00')
        self.assertEqual(xlsx_reader.excel_date(0, 'date', date1904=True), '1904-01-01')
        self.assertEqual(xlsx_reader.format_kind(14), 'date')
        self.assertEqual(xlsx_reader.format_kind(164, '[$-407]dddd, d. mmmm yyyy'), 'date')
        self.assertEqual(xlsx_reader.format_kind(165, '[h]:mm:ss'), 'time')
        self.assertIsNone(xlsx_reader.format_kind(166, '#,##0.00 "€"'))

    def test_files_that_cannot_be_read(self):
        cases = {
            b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\x00' * 64: 'xls_unsupported',
            b'PK\x03\x04 not really a zip': 'xlsx_invalid',
        }
        for raw, code in cases.items():
            with self.assertRaises(import_csv.ImportFileError) as raised:
                import_csv.read_table(raw)
            self.assertEqual(raised.exception.code, code)
        bomb = io.BytesIO()
        with zipfile.ZipFile(bomb, 'w') as archive:
            archive.writestr('xl/workbook.xml', '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaa">]><workbook/>')
        with self.assertRaises(import_csv.ImportFileError) as raised:
            import_csv.read_table(bomb.getvalue())
        self.assertEqual(raised.exception.code, 'xlsx_invalid')
        self.assertEqual(import_csv.read_table(b'identifier;age\nS1;30\n')[1], [(2, {'identifier': 'S1', 'age': '30'})])


class XlsxImportTests(ImportFixture, TestCase):

    def test_subjects_from_an_excel_file(self):
        raw = make_xlsx([(1, ['Kennung', 'Geschlecht', 'Geburtsdatum', 'study', 'group']),
                         (2, ['P20', 'w', ('date', excel_serial(date(1991, 3, 4))), 'Test Study', 'Placebo'])])
        upload = SimpleUploadedFile('Probanden.xlsx', raw,
                                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        result = self.client.post('/api/import/subjects/', {'file': upload, 'dry_run': '0'}, format='multipart').data
        self.assertEqual(result['summary']['ok'], 1, result)
        self.assertEqual(result['file']['delimiter'], 'xlsx')
        subject = SubjectProfile.objects.get(identifier='P20')
        self.assertEqual((subject.gender, str(subject.birthday)), ('F', '1991-03-04'))


class AddonLoopHintTests(SimpleTestCase):
    BASE = ('<!DOCTYPE html><html><head><script type="application/json" id="eeg-addon">{{"name": "Test"}}</script>'
            '</head><body><script>{body} eeg.complete({{}});</script></body></html>')

    def notes(self, body):
        return [n['code'] for n in addons.check_addon(self.BASE.format(body=body))['notes']]

    def test_endless_loops_and_busy_waiting_are_named(self):
        self.assertEqual(self.notes('var n = 0;'), [])
        self.assertIn('endless_loop', self.notes('while (true) { n++; }'))
        self.assertIn('endless_loop', self.notes('for (;;) { }'))
        self.assertIn('busy_wait', self.notes('var end = performance.now() + 500; while (performance.now() < end) {}'))
        self.assertIn('busy_wait', self.notes('while (Date.now() - start < 1000);'))
        self.assertNotIn('busy_wait', self.notes('while (i < 10) { i++; }'))
