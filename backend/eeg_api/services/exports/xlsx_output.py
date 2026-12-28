import math
import re
import tempfile
import zipfile
from datetime import date, datetime
from decimal import Decimal
from xml.sax.saxutils import escape

from eeg_api.services.exports.csv_output import guarded_again

MAX_ROWS = 1_048_576
MAX_COLUMNS = 16_384
MAX_TEXT = 32_767
MAX_AS_TEXT = 255
CONTENT_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

_MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
_OFFICE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_PACKAGE = 'http://schemas.openxmlformats.org/package/2006'
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_FORBIDDEN = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')
_BAD_TITLE = re.compile(r"[\[\]:*?/\\']")
_FIRST_DAY = datetime(1899, 12, 30)
_FIRST_SAFE_DAY = date(1900, 3, 1)
_HEADER, _DAY, _MOMENT, _SECOND, _AS_TEXT = 1, 2, 3, 4, 5
_PART_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml'

_STYLES = (
    f'{_HEAD}<styleSheet xmlns="{_MAIN}"><numFmts count="3"><numFmt numFmtId="164" formatCode="yyyy\\-mm\\-dd"/>'
    '<numFmt numFmtId="165" formatCode="yyyy\\-mm\\-dd\\ hh:mm"/>'
    '<numFmt numFmtId="166" formatCode="yyyy\\-mm\\-dd\\ hh:mm:ss"/></numFmts>'
    '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
    '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
    '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="6">'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
    + ''.join(f'<xf numFmtId="{number}" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
              for number in (164, 165, 166, 49))
    + '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def column_letters(index):
    letters = ''
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def _attribute(text):
    return escape(text, {'"': '&quot;'})


def _text(value):
    text = _FORBIDDEN.sub('', guarded_again(str(value)))
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT - 1] + '…'


def _serial(value):
    if not isinstance(value, datetime):
        return (value - _FIRST_DAY.date()).days, _DAY
    passed = value.replace(tzinfo=None) - _FIRST_DAY
    return passed.days + passed.seconds / 86400, _SECOND if value.second else _MOMENT


def _mark(style):
    return f' s="{style}"' if style else ''


def _cell(reference, value, style=0):
    if isinstance(value, bool):
        value = 'true' if value else 'false'
    if isinstance(value, date):
        day = value.date() if isinstance(value, datetime) else value
        if day >= _FIRST_SAFE_DAY:
            value, style = _serial(value)
        else:
            value = value.isoformat()
    if isinstance(value, (int, float, Decimal)) and math.isfinite(value):
        number = repr(value) if isinstance(value, float) else value
        return f'<c r="{reference}"{_mark(style)}><v>{number}</v></c>'
    text = _text('' if value is None else value)
    if not text:
        return ''
    mark = _mark(style or (_AS_TEXT if len(text) <= MAX_AS_TEXT else 0))
    return f'<c r="{reference}"{mark} t="inlineStr"><is><t xml:space="preserve">{escape(text)}</t></is></c>'


def _row(number, values, letters, style=0):
    cells = ''.join(_cell(f'{letter}{number}', value, style) for letter, value in zip(letters, values))
    return f'<row r="{number}">{cells}</row>'


def _widths(header, letters):
    wide = ''.join(f'<col min="{at}" max="{at}" width="{min(max(len(str(name)) + 2, 10), 42)}" customWidth="1"/>'
                   for at, name in enumerate(header[:len(letters)], start=1))
    return f'<cols>{wide}</cols>' if wide else ''


def _write_sheet(out, header, rows):
    letters = [column_letters(index) for index in range(min(len(header), MAX_COLUMNS))]
    pane = ('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '</sheetView></sheetViews>')
    out.write((f'{_HEAD}<worksheet xmlns="{_MAIN}">{pane}{_widths(header, letters)}<sheetData>'
               + _row(1, header, letters, _HEADER)).encode('utf-8'))
    waiting = []
    for number, values in enumerate(rows, start=2):
        waiting.append(_row(number, values, letters))
        if len(waiting) == 500:
            out.write(''.join(waiting).encode('utf-8'))
            waiting = []
    out.write((''.join(waiting) + '</sheetData></worksheet>').encode('utf-8'))


def _titles(sheets):
    titles = []
    for title, _header, _rows in sheets:
        base = _BAD_TITLE.sub(' ', title).strip()[:31] or 'Tabelle'
        name, number = base, 2
        while name.casefold() in {taken.casefold() for taken in titles}:
            name, number = f'{base[:27]} {number}', number + 1
        titles.append(name)
    return titles


def xlsx_file(sheets):
    handle = tempfile.SpooledTemporaryFile(max_size=50 * 1024 * 1024)
    numbers = range(1, len(sheets) + 1)
    with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml', (
            f'{_HEAD}<Types xmlns="{_PACKAGE}/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/xl/workbook.xml" ContentType="{CONTENT_TYPE}.main+xml"/>'
            f'<Override PartName="/xl/styles.xml" ContentType="{_PART_TYPE}.styles+xml"/>'
            + ''.join(f'<Override PartName="/xl/worksheets/sheet{number}.xml" ContentType="{_PART_TYPE}.worksheet+xml"/>'
                      for number in numbers) + '</Types>'))
        archive.writestr('_rels/.rels', (
            f'{_HEAD}<Relationships xmlns="{_PACKAGE}/relationships"><Relationship Id="rId1" Type="{_OFFICE}/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>'))
        archive.writestr('xl/workbook.xml', (
            f'{_HEAD}<workbook xmlns="{_MAIN}" xmlns:r="{_OFFICE}"><sheets>'
            + ''.join(f'<sheet name="{_attribute(title)}" sheetId="{number}" r:id="rId{number}"/>'
                      for number, title in zip(numbers, _titles(sheets))) + '</sheets></workbook>'))
        archive.writestr('xl/_rels/workbook.xml.rels', (
            f'{_HEAD}<Relationships xmlns="{_PACKAGE}/relationships">'
            + ''.join(f'<Relationship Id="rId{number}" Type="{_OFFICE}/worksheet" Target="worksheets/sheet{number}.xml"/>'
                      for number in numbers)
            + f'<Relationship Id="rId{len(sheets) + 1}" Type="{_OFFICE}/styles" Target="styles.xml"/></Relationships>'))
        archive.writestr('xl/styles.xml', _STYLES)
        for number, (_title, header, rows) in zip(numbers, sheets):
            with archive.open(f'xl/worksheets/sheet{number}.xml', 'w', force_zip64=True) as out:
                _write_sheet(out, header, rows)
    handle.seek(0)
    return handle
