import json

from eeg_api.models import MetaDataGroupDefinition

CHOICE_TYPES = ('CHOICE', 'MULTI_CHOICE')
NUMBER_TYPES = ('SCALE', 'INTEGER', 'FLOAT')
SOURCE_TYPES = (*CHOICE_TYPES, 'BOOLEAN', *NUMBER_TYPES)


class ConditionError(ValueError):
    pass


def _read(definition, name, default=None):
    if isinstance(definition, dict):
        return definition.get(name, default)
    return getattr(definition, name, default)


def _id(definition):
    return _read(definition, 'id')


def _number(value):
    if isinstance(value, bool) or value in (None, ''):
        return None
    try:
        number = float(str(value).replace(',', '.'))
    except ValueError:
        return None
    return number if number == number and abs(number) != float('inf') else None


def _picked(raw):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    return [str(item) for item in raw] if isinstance(raw, list) else []


def _options(source):
    if _read(source, 'expected_data_type') == 'BOOLEAN':
        return ['true', 'false']
    return [str(choice) for choice in _read(source, 'choices') or []]


def usable(condition, source):
    if not isinstance(condition, dict) or source is None:
        return False
    kind = _read(source, 'expected_data_type')
    if kind in NUMBER_TYPES:
        return _number(condition.get('min')) is not None or _number(condition.get('max')) is not None
    if kind in CHOICE_TYPES or kind == 'BOOLEAN':
        options = _options(source)
        return any(str(value) in options for value in condition.get('values') or [])
    return False


def fulfilled(condition, source, raw):
    if raw is None or raw == [] or str(raw).strip() == '':
        return False
    kind = _read(source, 'expected_data_type')
    if kind in NUMBER_TYPES:
        number, low, high = _number(raw), _number(condition.get('min')), _number(condition.get('max'))
        return number is not None and (low is None or number >= low) and (high is None or number <= high)
    wanted = {str(value) for value in condition.get('values') or []}
    if kind == 'MULTI_CHOICE':
        return any(item in wanted for item in _picked(raw))
    return (str(raw).strip().lower() if kind == 'BOOLEAN' else str(raw).strip()) in wanted


def shown_questions(definitions, answers):
    by_id = {_id(definition): definition for definition in definitions or []}
    if not any(_read(definition, 'condition') for definition in by_id.values()):
        return set(by_id)
    given = {str(key): value for key, value in (answers or {}).items()}
    known = {}

    def shown(question_id, trail):
        if question_id in known:
            return known[question_id]
        condition = _read(by_id[question_id], 'condition') or {}
        source_id = condition.get('question')
        source = by_id.get(source_id)
        if source_id in trail or not usable(condition, source):
            result = True
        else:
            result = shown(source_id, trail | {question_id}) and fulfilled(condition, source, given.get(str(source_id)))
        if not trail:
            known[question_id] = result
        return result

    return {question_id for question_id in by_id if shown(question_id, frozenset())}


def clean_condition(condition, question_id, by_id):
    if not condition:
        return None
    if not isinstance(condition, dict):
        raise ConditionError('Expected a condition with a question and an answer.')
    asked = condition.get('question')
    source = by_id.get(asked) if type(asked) is int else None
    if source is None or _id(source) == question_id:
        raise ConditionError('The condition needs another question of the same form.')
    kind = _read(source, 'expected_data_type')
    if kind not in SOURCE_TYPES:
        raise ConditionError('A condition works with choices, yes or no, scales and numbers.')
    if kind in NUMBER_TYPES:
        low, high = _number(condition.get('min')), _number(condition.get('max'))
        if low is None and high is None:
            raise ConditionError('Enter the smallest or the largest answer.')
        if low is not None and high is not None and low > high:
            raise ConditionError('The maximum must not be smaller than the minimum.')
        tidy = {name: int(value) if value == int(value) else value
                for name, value in (('min', low), ('max', high)) if value is not None}
        return {'question': condition['question'], **tidy}
    options = _options(source)
    given = condition.get('values')
    values = [str(value) for value in given] if isinstance(given, list) else []
    values = [value for value in options if value in values]
    if not values:
        raise ConditionError('Choose at least one answer.')
    return {'question': condition['question'], 'values': values}


def follow_renamed_options(definition, before):
    after = definition.choices or []
    renamed = {old: new for old, new in zip(before, after) if old not in after and new not in before}
    if len(before) != len(after) or not renamed:
        return
    for link in MetaDataGroupDefinition.objects.filter(condition__question=definition.pk):
        wanted = link.condition.get('values') or []
        link.condition = {**link.condition, 'values': [renamed.get(value, value) for value in wanted]}
        link.save(update_fields=['condition'])


def check_circles(conditions):
    for start in conditions:
        seen, current = set(), start
        while current in conditions and conditions[current]:
            if current in seen:
                raise ConditionError('The conditions of the questions refer to each other in a circle.')
            seen.add(current)
            current = conditions[current].get('question')
