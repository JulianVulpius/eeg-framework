import json

OPTION_TYPES = ('RANKING', 'MULTI_CHOICE')


def key(text):
    return str(text or '').strip().casefold()


def as_entry(definition):
    return {'id': definition.pk, 'name': definition.name, 'expected_data_type': definition.expected_data_type,
            'choices': definition.choices or []}


class QuestionNames:
    def __init__(self, current=None):
        self.current = current or {}
        self.names = {}
        self.taken = set()

    def of(self, definition_id, name):
        if definition_id not in self.names:
            base = self.current.get(definition_id) or name
            unique, n = base, 2
            while key(unique) in self.taken:
                unique, n = f'{base} ({n})', n + 1
            self.taken.add(key(unique))
            self.names[definition_id] = unique
        return self.names[definition_id]


def named_columns(definitions, current=None):
    names = QuestionNames(current)
    columns = []
    for entry in definitions:
        name = names.of(entry['id'], entry['name'])
        if entry.get('expected_data_type') in OPTION_TYPES:
            columns += [(f'{name} [{choice}]', entry['id'], str(choice)) for choice in entry.get('choices') or []]
        else:
            columns.append((name, entry['id'], None))
    return columns


def column_lookup(definitions, prefixes=('',), current=None):
    plain = named_columns(definitions, current) + (named_columns(definitions) if current else [])
    plain += [(entry['name'], entry['id'], None) for entry in definitions]
    found = {}
    for prefix in prefixes:
        for name, definition_id, choice in plain:
            found.setdefault(key(prefix + name), (definition_id, choice))
    return found


def option_values(definition, raw):
    try:
        selected = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except ValueError:
        selected = []
    if not isinstance(selected, list) or not selected:
        return []
    selected = [str(item) for item in selected]
    if definition.expected_data_type == 'RANKING':
        return [(choice, position) for position, choice in enumerate(selected, start=1)]
    known = [str(choice) for choice in definition.choices or []]
    return [(choice, int(choice in selected)) for choice in (*known, *(item for item in selected if item not in known))]
