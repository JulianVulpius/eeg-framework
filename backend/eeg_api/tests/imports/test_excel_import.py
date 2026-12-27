import io
import zipfile
from datetime import date, datetime
from xml.sax.saxutils import escape

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase

from eeg_api.models import SubjectProfile
from eeg_api.services.imports import import_csv, xlsx_reader
from eeg_api.tests.fixture_studies import ImportFixture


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
        entity = '<!DOCTYPE x [<!ENTITY a "aaa">]><workbook/>'
        for workbook in (entity, f'<!--{"x" * 5000}-->{entity}', entity.encode('utf-16')):
            bomb = io.BytesIO()
            with zipfile.ZipFile(bomb, 'w') as archive:
                archive.writestr('xl/workbook.xml', workbook)
            with self.assertRaises(import_csv.ImportFileError) as raised:
                import_csv.read_table(bomb.getvalue())
            self.assertIn('DOCTYPE', raised.exception.params['message'])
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
