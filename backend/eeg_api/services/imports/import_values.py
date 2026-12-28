import json
from collections import Counter, defaultdict

from eeg_api.same_text import fold
from eeg_api.server_messages import translate
from eeg_api.services.forms.answer_values import frozen_definition, normalize_metadata_value
from eeg_api.services.forms.form_columns import OPTION_TYPES
from eeg_api.services.imports.import_csv import multi_from_flags, ranking_from_ranks, ranking_part
from eeg_api.services.imports.import_columns import friendly
from eeg_api.services.imports.import_result import MAX_SHOWN, issue
from eeg_api.services.imports.xlsx_reader import number_text


def find_question(lookup, entries, text):
    found = lookup.get(fold(text))
    if found is not None:
        return found
    question_and_option = ranking_part(text)
    if question_and_option is None:
        return None
    question, option = question_and_option
    base = lookup.get(fold(question))
    if base and entries[base[0]]['expected_data_type'] in OPTION_TYPES:
        return base[0], option
    return None


def answers_in(row, matched_columns, entries):
    raw, names, options = {}, {}, defaultdict(dict)
    for column, (definition_id, option) in matched_columns.items():
        if option is not None:
            options[definition_id][option] = row.values.get(column, '')
            continue
        names.setdefault(definition_id, column)
        if row.values.get(column, '').strip():
            raw[definition_id] = friendly(entries[definition_id], row.values[column])
    for definition_id, cells in options.items():
        entry = entries[definition_id]
        names[definition_id] = f"{entry['name']} [...]"
        combined = _combined(row, entry, cells)
        if combined is not None:
            raw[definition_id] = json.dumps(combined, ensure_ascii=False) if combined else ''
    return raw, names


def _combined(row, entry, cells):
    is_ranking = entry['expected_data_type'] == 'RANKING'
    combine = ranking_from_ranks if is_ranking else multi_from_flags
    try:
        return combine(cells, entry.get('choices') or [])
    except ValueError as exc:
        row.errors.append(issue('ranking_invalid' if is_ranking else 'multi_invalid', f"{entry['name']}: {exc}",
                                question=entry['name'], message=translate(str(exc))))
        return None


class ValuePlan:

    def __init__(self, row, mode, existing, name_of):
        self.row = row
        self.mode = mode
        self.existing = existing
        self.name_of = name_of
        self.to_save = []
        self.counts = Counter()

    def read(self, raw_values, definitions, frozen=None):
        for definition_id, raw in raw_values.items():
            value = self._checked(definition_id, raw, definitions.get(definition_id), (frozen or {}).get(definition_id))
            if not value:
                continue
            current = self.existing.get(definition_id, '')
            fate = _fate(current, value, self.mode)
            self.counts[fate] += 1
            if fate in ('new', 'changed'):
                self.to_save.append({'definition': definition_id, 'value': value, 'old': current})
        return self

    def details(self):
        return [{'name': self.name_of(entry['definition']), 'old': str(entry['old'])[:MAX_SHOWN],
                 'new': str(entry['value'])[:MAX_SHOWN]} for entry in self.to_save]

    def _checked(self, definition_id, raw, definition, frozen_entry):
        column = self.name_of(definition_id)
        if definition is None:
            self.row.errors.append(issue('question_gone', f'{column}: question no longer exists', column=column))
            return ''
        asked = frozen_definition(frozen_entry) if frozen_entry else definition
        try:
            value = normalize_metadata_value(asked, raw)
        except ValueError as exc:
            self.row.errors.append(issue('value_invalid', f'{column}: {exc}', column=column, value=raw,
                                         message=translate(str(exc))))
            return ''
        saved = self.existing.get(definition_id, '')
        return saved if asked.expected_data_type == 'FLOAT' and _is_same_in_excel(saved, value) else value


def _is_same_in_excel(saved, value):
    try:
        return float(number_text(saved)) == float(value)
    except ValueError:
        return False


def _fate(current, value, mode):
    if current == value:
        return 'unchanged'
    if not current:
        return 'new'
    return 'kept' if mode == 'fill' else 'changed'
