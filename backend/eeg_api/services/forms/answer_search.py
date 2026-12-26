import json
from collections import defaultdict

from eeg_api.models import MetaDataDefinition, MetaDataValue
from eeg_api.services.dates import format_datetime_value, parse_date_value, parse_datetime_value
from eeg_api.services.forms.conditions import NUMBER_TYPES

COMPARISONS = {
    'gt': lambda stored, wanted: stored > wanted,
    'gte': lambda stored, wanted: stored >= wanted,
    'lt': lambda stored, wanted: stored < wanted,
    'lte': lambda stored, wanted: stored <= wanted,
}
NUMBER_COMPARISONS = {**COMPARISONS, 'exact': lambda stored, wanted: stored == wanted}


def records_with_answers(instances, content_type_id, rules, match_type):
    records = set(instances.values_list('object_id', flat=True))
    if not rules:
        return records
    questions = {rule['definition'] for rule in rules}
    types = dict(MetaDataDefinition.objects.filter(id__in=questions).values_list('id', 'expected_data_type'))
    answers = _answers(content_type_id, questions)

    def fulfilled(record, rule):
        question = rule['definition']
        return any(value_matches(value, str(rule.get('operator', 'exact')), rule.get('value', ''), types.get(question, 'STRING'))
                   for value in answers[record][question])

    if match_type == 'AND':
        return {record for record in records if all(fulfilled(record, rule) for rule in rules)}
    if match_type == 'OR':
        return {record for record in records if any(fulfilled(record, rule) for rule in rules)}
    return set()


def _answers(content_type_id, questions):
    answers = defaultdict(lambda: defaultdict(list))
    values = MetaDataValue.objects.filter(instance__content_type_id=content_type_id, definition_id__in=questions)
    for record, question, value in values.values_list('instance__object_id', 'definition_id', 'value'):
        answers[record][question].append(value)
    return answers


def value_matches(stored, operator, wanted, data_type='STRING'):
    if data_type in ('DATE', 'DATETIME'):
        return _date_matches(stored, operator, wanted, data_type)
    if data_type == 'MULTI_CHOICE' and operator in ('exact', 'contains'):
        return _choice_matches(stored, operator, wanted)
    if operator in COMPARISONS or operator == 'exact' and data_type in NUMBER_TYPES:
        return _number_matches(stored, operator, wanted)
    stored, wanted = str(stored).lower(), str(wanted).lower()
    return wanted in stored if operator == 'contains' else wanted == stored


def _date_matches(stored, operator, wanted, data_type):
    only_a_day = len(str(wanted).strip()) <= 10
    stored, wanted = _comparable_date(stored, data_type), _comparable_date(wanted, data_type)
    if not stored or not wanted:
        return False
    if operator in COMPARISONS:
        return COMPARISONS[operator](stored, wanted)
    if data_type == 'DATETIME' and operator == 'exact' and only_a_day:
        return stored[:10] == wanted[:10]
    return stored == wanted


def _comparable_date(value, data_type):
    day, moment = parse_date_value(value), parse_datetime_value(value)
    if data_type == 'DATE':
        day = day or (moment.date() if moment else None)
        return day.isoformat() if day else ''
    if moment:
        return format_datetime_value(moment)
    return f"{day.isoformat()}T00:00" if day else ''


def _choice_matches(stored, operator, wanted):
    try:
        chosen = [str(option).lower() for option in json.loads(stored)]
    except (ValueError, TypeError):
        chosen = [str(stored).lower()]
    wanted = str(wanted).strip().lower()
    return wanted in chosen if operator == 'exact' else any(wanted in option for option in chosen)


def _number_matches(stored, operator, wanted):
    try:
        stored, wanted = float(str(stored).replace(',', '.')), float(str(wanted).replace(',', '.'))
    except (ValueError, TypeError):
        return False
    return NUMBER_COMPARISONS[operator](stored, wanted)
