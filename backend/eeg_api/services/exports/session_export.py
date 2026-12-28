import os
import re
import tempfile
import unicodedata
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.utils import timezone, translation

from eeg_api.services.exports import export_codebook as codebook
from eeg_api.services.exports.csv_output import csv_text, number
from eeg_api.services.exports.export_columns import (
    BIOSIGNAL_COLUMNS, DEVICE_COLUMNS, FILE_COLUMNS, LONG_COLUMNS, MARKER_COLUMNS, SUBJECT_COLUMNS, WIDE_COLUMNS,
)
from eeg_api.services.exports.export_rows import ExportRows
from eeg_api.services.exports.export_samples import biosignal_rows, marker_rows, samples_of
from eeg_api.services.exports.xlsx_output import MAX_COLUMNS, MAX_ROWS, MAX_TEXT, xlsx_file
from eeg_api.services.forms.form_columns import QuestionNames
from eeg_api.services.signals.signal_files import recording_path

TABLES = ('wide', 'subject', 'long')
FORMATS = (*TABLES, 'zip', 'bids')
DELIMITERS = {'semicolon': ';', 'comma': ','}
FILE_TYPES = ('xlsx', *DELIMITERS)
SPOOL_BYTES = 50 * 1024 * 1024
ANALYSIS_DIR = Path(__file__).resolve().parents[2] / 'analysis'
ANALYSIS_FILES = ('xdf_analysis.py', 'README.txt')
README_DIR = Path(__file__).resolve().parents[2] / 'resources'
TYPED_IN_NUMBERS = ('FLOAT', 'INTEGER')
EXACT_DIGITS_IN_EXCEL = 15
MOMENTS = {'start', 'set_up_at', 'filled_at_home'}
FILES_IN_ZIP = {'wide': 'sessions_wide', 'subject': 'subjects_wide', 'long': 'answers_long', 'devices': 'devices',
                'files': 'files'}
MEASUREMENTS_IN_ZIP = ('biosignals', 'markers')
FILE_WORDS = {
    'wide': ('Sitzungen', 'Sessions'), 'subject': ('Probanden', 'Subjects'), 'long': ('Antworten', 'Answers'),
    'zip': ('alles', 'all'), 'bids': ('BIDS', 'BIDS'), 'codebook': ('Erklaerung', 'Codebook'),
}
_UMLAUTS = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue', 'ß': 'ss'})


class SessionExport:

    def __init__(self, sessions, forms=()):
        self.rows = ExportRows(sessions, forms)

    def file(self, layout, file_type):
        if file_type != 'xlsx':
            return self.csv(layout, DELIMITERS[file_type])
        return xlsx_file([(codebook.title(layout), *self.table(layout, typed=True)), (codebook.title(), *self.codebook(layout))])

    def csv(self, name, delimiter=';'):
        return csv_text(*self.table(name), delimiter)

    def table(self, name, typed=False):
        header, kinds, rows = getattr(self, f'_{name}_table')()
        convert = _typed if typed else _number_or_text

        def cells(row):
            if name == 'long':
                kinds[header.index('value')] = row[header.index('data_type')]
            return [convert(value, kind) for value, kind in zip(row, kinds)]
        return header, (cells(row) for row in rows)

    def _wide_table(self):
        answers = self.rows.answer_columns
        header = WIDE_COLUMNS + [' - '.join(key) for key in answers]
        kinds = _kinds(WIDE_COLUMNS) + [self._kind(key) for key in answers]
        return header, kinds, _picked(self.rows.wide, (*WIDE_COLUMNS, *answers))

    def _subject_table(self):
        columns = self._subject_columns()
        header = SUBJECT_COLUMNS + [_subject_column(place, key) for _pk, place, key in columns]
        kinds = _kinds(SUBJECT_COLUMNS) + ['DATETIME' if key == 'start' else self._kind(key) for _pk, _place, key in columns]
        sessions_of = defaultdict(dict)
        for session, row in zip(self.rows.sessions, self.rows.wide):
            sessions_of[(session.event_group.pk, session.subject_id)][session.page_group.pk] = row
        rows = []
        for by_place in sessions_of.values():
            first = min(by_place.values(), key=lambda row: row['start'])
            about = {**first, 'age_at_first_session': first['age_at_session'], 'sessions': len(by_place)}
            rows.append([*(about.get(column, '') for column in SUBJECT_COLUMNS),
                         *(by_place.get(pk, {}).get(key, '') for pk, _place, key in columns)])
        rows.sort(
            key=lambda row: [str(row[SUBJECT_COLUMNS.index(column)]).casefold() for column in ('study', 'group', 'subject')]
        )
        return header, kinds, rows

    def _long_table(self):
        return LONG_COLUMNS, _kinds(LONG_COLUMNS), _picked(self.rows.long, LONG_COLUMNS)

    def _devices_table(self):
        return DEVICE_COLUMNS, _kinds(DEVICE_COLUMNS), _picked(self.rows.devices, DEVICE_COLUMNS)

    def _files_table(self):
        return FILE_COLUMNS, _kinds(FILE_COLUMNS), _picked([row for row, _recording in self.rows.files], FILE_COLUMNS)

    def _biosignals_table(self):
        return BIOSIGNAL_COLUMNS, _kinds(BIOSIGNAL_COLUMNS), biosignal_rows(self.rows.subject_of)

    def _markers_table(self):
        return MARKER_COLUMNS, _kinds(MARKER_COLUMNS), marker_rows(self.rows.subject_of)

    def _kind(self, key):
        question = self.rows.questions.get(key)
        if question is None or key in self.rows.option_of:
            return None
        are_countable = question['entries'] and all(_countable(entry) for entry in question['entries'])
        return 'DIGITS' if are_countable else question['data_type']

    def _subject_columns(self):
        asked = defaultdict(set)
        for session in self.rows.sessions:
            asked[session.page_group.pk] |= self.rows.asked[session.id]
        return [(pk, name, key) for pk, name in self._appointments().items()
                for key in ('start', *(key for key in self.rows.answer_columns if key in asked[pk]))]

    def _appointments(self):
        order, names = {}, {}
        for session in self.rows.sessions:
            place = session.page_group
            order[place.pk] = min(order.get(place.pk, session.phase.order), session.phase.order)
            names[place.pk] = place.name
        unique = QuestionNames()
        return {pk: unique.of(pk, names[pk]) for pk in sorted(order, key=lambda pk: (order[pk], pk))}

    def codebook_file(self, layout, file_type):
        header, rows = self.codebook(layout)
        return _packed(header, rows, file_type, codebook.title())

    def codebook(self, layout):
        if layout in TABLES:
            return codebook.header(), self._codebook_rows(layout)
        rows = [[FILES_IN_ZIP['wide'], *row] for row in self._codebook_rows('wide')]
        side_by_side = codebook.base_rows('subject', SUBJECT_COLUMNS) + [codebook.side_by_side_row()]
        rows += [[FILES_IN_ZIP['subject'], *row] for row in side_by_side]
        for name, columns in (('long', LONG_COLUMNS), ('devices', DEVICE_COLUMNS), ('files', FILE_COLUMNS),
                              ('biosignals', BIOSIGNAL_COLUMNS), ('markers', MARKER_COLUMNS)):
            rows += [[FILES_IN_ZIP.get(name, name), *row] for row in codebook.base_rows(name, columns)]
        return codebook.header(with_table=True), rows

    def _codebook_rows(self, name):
        if name == 'long':
            return codebook.base_rows(name, LONG_COLUMNS) + [
                codebook.question_row('value', *question, None, known['entries'], name)
                for question, known in self.rows.questions.items()]
        if name == 'wide':
            return codebook.base_rows(name, WIDE_COLUMNS) + [
                self._question_row(' - '.join(key), key, name) for key in self.rows.answer_columns]
        rows = codebook.base_rows(name, SUBJECT_COLUMNS)
        for _pk, place, key in self._subject_columns():
            column = _subject_column(place, key)
            rows.append(codebook.start_row(column) if key == 'start' else self._question_row(column, key, name))
        return rows

    def _question_row(self, column, key, table):
        question, option = self.rows.option_of.get(key, (key, None))
        return codebook.question_row(column, *question, option, self.rows.questions[question]['entries'], table)

    def too_large_for_excel(self, layout):
        columns = len(self.rows.answer_columns)
        if layout in ('subject', 'zip'):
            columns = max(columns, len(self._subject_columns()))
        rows = max(len(self.rows.long), len(self.rows.files))
        longest = max((len(row['value']) for row in self.rows.long), default=0)
        return rows >= MAX_ROWS or columns + len(WIDE_COLUMNS) > MAX_COLUMNS or longest > MAX_TEXT

    def summary(self):
        sizes = [os.path.getsize(path) for path in (recording_path(recording) for _row, recording in self.rows.files) if path]
        return {
            'sessions': len(self.rows.wide),
            'subjects': len({row['subject'] for row in self.rows.wide}),
            'answer_columns': len(self.rows.answer_columns),
            'subject_rows': len({(session.event_group.pk, session.subject_id) for session in self.rows.sessions}),
            'subject_columns': sum(key != 'start' for _pk, _name, key in self._subject_columns()),
            'answers': len(self.rows.long),
            'forms': [
                {'id': pk, 'name': name} for pk, name in sorted(self.rows.forms.items(), key=lambda form: form[1].casefold())
            ],
            'device_setups': len(self.rows.devices),
            'files': len(sizes),
            'files_bytes': sum(sizes),
            'biosignal_samples': samples_of(self.rows.subject_of).count(),
        }

    def zip_file(self, file_type='semicolon'):
        delimiter = DELIMITERS.get(file_type, ';')
        ending = 'xlsx' if file_type == 'xlsx' else 'csv'
        handle = tempfile.SpooledTemporaryFile(max_size=SPOOL_BYTES)
        with zipfile.ZipFile(handle, 'w', zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
            for name, file in FILES_IN_ZIP.items():
                header, rows = self.table(name, typed=file_type == 'xlsx')
                archive.writestr(f'{file}.{ending}', _content(_packed(header, rows, file_type, file)))
            for name in MEASUREMENTS_IN_ZIP:
                archive.writestr(f'{name}.csv', self.csv(name, delimiter))
            archive.writestr(f'codebook.{ending}', _content(self.codebook_file('zip', file_type)))
            archive.writestr('README.txt', _readme(self.summary(), delimiter, ending))
            self._add_recordings(archive)
        handle.seek(0)
        return handle

    def _add_recordings(self, archive):
        if any(_is_xdf(recording) for _row, recording in self.rows.files):
            for name in ANALYSIS_FILES:
                if (ANALYSIS_DIR / name).is_file():
                    archive.write(ANALYSIS_DIR / name, f'analysis/{name}')
        used = set()
        for row, recording in self.rows.files:
            source, target = recording_path(recording), row['path_in_zip']
            if not source or not target:
                continue
            unique, count = target, 2
            while unique in used:
                stem, extension = os.path.splitext(target)
                unique, count = f'{stem}_{count}{extension}', count + 1
            used.add(unique)
            archive.write(source, unique, compress_type=zipfile.ZIP_STORED)


def _picked(rows, columns):
    return ([row.get(column, '') for column in columns] for row in rows)


def _kinds(columns):
    return ['DATETIME' if column in MOMENTS else None for column in columns]


def _subject_column(place, key):
    return f"{place} - {key if key == 'start' else ' - '.join(key)}"


def _countable(entry):
    if entry.get('expected_data_type') != 'CHOICE':
        return entry.get('expected_data_type') == 'SCALE'
    choices = [str(choice) for choice in entry.get('choices') or []]
    return bool(choices) and all(choice.isascii() and choice.isdigit() and choice == str(int(choice)) for choice in choices)


def _number_or_text(value, kind):
    return number(value) if kind in TYPED_IN_NUMBERS else value


def _typed(value, kind):
    if kind in ('DATE', 'DATETIME') and value:
        try:
            moment = datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return value
        return moment.date() if kind == 'DATE' else moment
    if kind == 'INTEGER' and len(value.lstrip('-')) > EXACT_DIGITS_IN_EXCEL:
        return value
    return number(value) if kind in (*TYPED_IN_NUMBERS, 'SCALE', 'DIGITS') else value


def _is_xdf(recording):
    known = recording.metadata if isinstance(recording.metadata, dict) else {}
    return known.get('format') == 'xdf' and not known.get('source')


def _packed(header, rows, file_type, title):
    return xlsx_file([(title, header, rows)]) if file_type == 'xlsx' else csv_text(header, rows, DELIMITERS[file_type])


def _content(packed):
    return packed if isinstance(packed, str) else packed.read()


def german():
    return (translation.get_language() or '').lower().startswith('de')


def _readme(summary, delimiter, ending):
    text = (README_DIR / f"export_readme.{'de' if german() else 'en'}.txt").read_text(encoding='utf-8')
    decimal = {';': ('Komma', 'comma'), ',': ('Punkt', 'point')}[delimiter][0 if german() else 1]
    return text.format(created=f"{timezone.localtime():%Y-%m-%d %H:%M}", ending=ending, delimiter=delimiter, decimal=decimal,
                       **summary)


def file_name(sessions, layout, ending, explained=False):
    studies = {session.event.name for session in sessions}
    plain = unicodedata.normalize('NFKD', studies.pop().translate(_UMLAUTS)) if len(studies) == 1 else ''
    study = re.sub(r'[^A-Za-z0-9]+', '_', plain.encode('ascii', 'ignore').decode()).strip('_')[:60].rstrip('_')
    words = [FILE_WORDS[word][0 if german() else 1] for word in ((layout, 'codebook') if explained else (layout,))]
    return '_'.join([*([study] if study else []), *words, f"{timezone.localtime():%Y-%m-%d_%H%M}"]) + f'.{ending}'
