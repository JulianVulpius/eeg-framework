from __future__ import annotations

import io
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timedelta

from eeg_api.services.coded_error import TextParamsError
from eeg_api.services.file_kinds import ZIP_PROBLEMS

MAIN = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PACKAGE_REL = '{http://schemas.openxmlformats.org/package/2006/relationships}'
MAX_XML_BYTES = 40 * 1024 * 1024
MAX_COLUMNS = 1000
OLE_SIGNATURE = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
ZIP_SIGNATURE = b'PK\x03\x04'

_BUILTIN_KINDS = {14: 'date', 15: 'date', 16: 'date', 17: 'date', 22: 'datetime',
                  18: 'time', 19: 'time', 20: 'time', 21: 'time', 45: 'time', 46: 'time', 47: 'time',
                  **dict.fromkeys(range(27, 37), 'date'), **dict.fromkeys(range(50, 59), 'date')}
_QUOTED = re.compile(r'"[^"]*"|\\.')
_COLUMN = re.compile(r'^([A-Z]{1,3})')


class XlsxError(TextParamsError):
    pass


def is_xlsx(raw: bytes) -> bool:
    return bool(raw) and raw[:4] == ZIP_SIGNATURE


def is_ole(raw: bytes) -> bool:
    return bool(raw) and raw[:8] == OLE_SIGNATURE


def _xml(archive: zipfile.ZipFile, name: str):
    try:
        with archive.open(name) as handle:
            data = handle.read(MAX_XML_BYTES + 1)
    except KeyError:
        raise XlsxError('xlsx_invalid', f'part {name} is missing', message=f'{name} fehlt')
    except (*ZIP_PROBLEMS, OSError) as exc:
        raise XlsxError('xlsx_invalid', f'part {name} cannot be unpacked: {exc}', message=exc)
    if len(data) > MAX_XML_BYTES:
        raise XlsxError('xlsx_too_large', 'the worksheet is too large', mb=MAX_XML_BYTES // (1024 * 1024))
    if re.search(rb'<!DOCTYPE', data[:4096], re.I):
        raise XlsxError('xlsx_invalid', 'unexpected DOCTYPE', message='DOCTYPE')
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise XlsxError('xlsx_invalid', f'{name}: {exc}', message=exc)


def _first_sheet(archive: zipfile.ZipFile):
    workbook = _xml(archive, 'xl/workbook.xml')
    properties = workbook.find(f'{MAIN}workbookPr')
    date1904 = properties is not None and str(properties.get('date1904', '')).lower() in ('1', 'true')
    sheets = workbook.find(f'{MAIN}sheets')
    candidates = list(sheets) if sheets is not None else []
    if not candidates:
        raise XlsxError('xlsx_no_sheet', 'the workbook has no worksheet')
    sheet = next((candidate for candidate in candidates if candidate.get('state', 'visible') == 'visible'), candidates[0])
    rel_id = sheet.get(f'{REL}id')
    relations = _xml(archive, 'xl/_rels/workbook.xml.rels')
    target = next((relation.get('Target') for relation in relations.iter(f'{PACKAGE_REL}Relationship')
                   if relation.get('Id') == rel_id), None)
    if not target:
        raise XlsxError('xlsx_invalid', 'the worksheet is not linked', message='workbook.xml.rels')
    path = target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('xl', target))
    return path, date1904


def _string_of(node) -> str:
    parts = []
    for child in node:
        if child.tag == f'{MAIN}t':
            parts.append(child.text or '')
        elif child.tag == f'{MAIN}r':
            text = child.find(f'{MAIN}t')
            parts.append((text.text or '') if text is not None else '')
    return ''.join(parts)


def _shared_strings(archive: zipfile.ZipFile) -> list[str]:
    if 'xl/sharedStrings.xml' not in archive.namelist():
        return []
    return [_string_of(item) for item in _xml(archive, 'xl/sharedStrings.xml').iter(f'{MAIN}si')]


def format_kind(format_id: int, code: str | None = None):
    if code is None:
        return _BUILTIN_KINDS.get(format_id)
    text = code.lower()
    elapsed = bool(re.search(r'\[(h+|m+|s+)\]', text))
    text = _QUOTED.sub('', text)
    text = re.sub(r'\[[^\]]*\]', '', text)
    text = text.split(';')[0]
    has_date = 'y' in text or 'd' in text
    has_time = elapsed or 'h' in text or 's' in text
    if has_date and has_time:
        return 'datetime'
    if has_date:
        return 'date'
    if has_time:
        return 'time'
    return None


def _style_kinds(archive: zipfile.ZipFile) -> list:
    if 'xl/styles.xml' not in archive.namelist():
        return []
    styles = _xml(archive, 'xl/styles.xml')
    own = {}
    formats = styles.find(f'{MAIN}numFmts')
    for item in (formats if formats is not None else []):
        try:
            own[int(item.get('numFmtId'))] = item.get('formatCode') or ''
        except (TypeError, ValueError):
            continue
    kinds = []
    cell_formats = styles.find(f'{MAIN}cellXfs')
    for xf in (cell_formats if cell_formats is not None else []):
        try:
            format_id = int(xf.get('numFmtId', 0))
        except ValueError:
            format_id = 0
        kinds.append(format_kind(format_id, own[format_id]) if format_id in own else format_kind(format_id))
    return kinds


def column_index(reference: str) -> int | None:
    match = _COLUMN.match(reference or '')
    if not match:
        return None
    index = 0
    for letter in match.group(1):
        index = index * 26 + (ord(letter) - 64)
    return index - 1


def number_text(text: str) -> str:
    try:
        number = float(text)
    except (TypeError, ValueError):
        return str(text or '')
    if number != number or number in (float('inf'), float('-inf')):
        return str(text)
    if number.is_integer() and abs(number) < 1e15:
        return str(int(number))
    return format(number, '.15g')


def excel_date(serial: float, kind: str, date1904: bool = False) -> str:
    seconds = round(serial * 86400)
    if kind == 'time' and serial >= 0:
        hours, rest = divmod(seconds, 3600)
        minutes, secs = divmod(rest, 60)
        return f'{hours:02d}:{minutes:02d}' + (f':{secs:02d}' if secs else '')
    base = datetime(1904, 1, 1) if date1904 else datetime(1899, 12, 30)
    try:
        moment = base + timedelta(seconds=seconds)
    except OverflowError:
        return number_text(str(serial))
    if kind == 'date' or (kind != 'datetime' and not (moment.hour or moment.minute or moment.second)):
        return moment.strftime('%Y-%m-%d')
    return moment.strftime('%Y-%m-%d %H:%M' if not moment.second else '%Y-%m-%d %H:%M:%S')


def _cell_value(cell, strings: list[str], kinds: list, date1904: bool) -> str:
    kind = cell.get('t', 'n')
    value_node = cell.find(f'{MAIN}v')
    text = value_node.text if value_node is not None else None
    if kind == 's':
        try:
            return strings[int(text)]
        except (TypeError, ValueError, IndexError):
            return ''
    if kind == 'inlineStr':
        inline = cell.find(f'{MAIN}is')
        return _string_of(inline) if inline is not None else ''
    if kind in ('str', 'e'):
        return text or ''
    if kind == 'b':
        return 'true' if text in ('1', 'true') else 'false'
    if kind == 'd':
        return (text or '').replace('T00:00:00', '').replace('T', ' ')
    if text is None:
        return ''
    try:
        style = int(cell.get('s', 0))
    except ValueError:
        style = 0
    date_kind = kinds[style] if 0 <= style < len(kinds) else None
    if date_kind:
        try:
            return excel_date(float(text), date_kind, date1904)
        except (ValueError, OverflowError):
            return text
    return number_text(text)


def _filled_cells(row, strings: list[str], kinds: list, date1904: bool) -> dict[int, str]:
    cells = {}
    next_column = 0
    for cell in row.findall(f'{MAIN}c'):
        column = column_index(cell.get('r', ''))
        column = next_column if column is None else column
        next_column = column + 1
        if column >= MAX_COLUMNS:
            raise XlsxError('xlsx_too_wide', f'more than {MAX_COLUMNS} columns', max=MAX_COLUMNS)
        value = _cell_value(cell, strings, kinds, date1904)
        if value != '':
            cells[column] = value
    return cells


def read_xlsx(raw: bytes) -> list[tuple[int, list[str]]]:
    if is_ole(raw):
        raise XlsxError('xls_unsupported', 'old .xls files and files with a password cannot be read')
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except (*ZIP_PROBLEMS, OSError) as exc:
        raise XlsxError('xlsx_invalid', f'not a valid .xlsx file: {exc}', message=exc)
    with archive:
        path, date1904 = _first_sheet(archive)
        strings = _shared_strings(archive)
        kinds = _style_kinds(archive)
        sheet = _xml(archive, path)
    data = sheet.find(f'{MAIN}sheetData')
    rows = []
    previous = 0
    for row in (data.iter(f'{MAIN}row') if data is not None else []):
        try:
            number = int(row.get('r'))
        except (TypeError, ValueError):
            number = previous + 1
        previous = number
        cells = _filled_cells(row, strings, kinds, date1904)
        if cells:
            rows.append((number, [cells.get(column, '') for column in range(max(cells) + 1)]))
    return rows
