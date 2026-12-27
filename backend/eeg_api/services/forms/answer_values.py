import json
import math
import re
from types import SimpleNamespace

from django.contrib.contenttypes.models import ContentType
from rest_framework.exceptions import ValidationError

from eeg_api.models import MetaDataDefinition, MetaDataGroupDefinition, MetaDataGroupInstance, MetaDataValue
from eeg_api.query_params import parse_id
from eeg_api.services.dates import format_datetime_value, parse_date_value, parse_datetime_value

DataType = MetaDataDefinition.DataType
_TRUE_WORDS = {'true', '1', 'yes', 'ja', 'on', 'wahr'}
_FALSE_WORDS = {'false', '0', 'no', 'nein', 'off', 'falsch'}
_THOUSANDS = re.compile(r'^\s*[+-]?\d{1,3}([.,]\d{3})+\s*$')
_OPTION_SEPARATORS = re.compile(r'\s*[;|\n]\s*')


def normalize_metadata_value(definition, raw_value):
    given = raw_value.strip() if isinstance(raw_value, str) else raw_value
    if given is None or given == '':
        return ''
    normalize = _NORMALIZERS.get(definition.expected_data_type, lambda _definition, value: str(value))
    value = normalize(definition, given)
    if value != '':
        _check_limits(definition, value)
    return value


def _as_float(given):
    if '_' in str(given):
        return None
    try:
        return float(str(given).replace(',', '.'))
    except ValueError:
        return None


def _as_whole(text):
    if '_' in text or _THOUSANDS.match(text):
        return None
    try:
        return int(text)
    except ValueError:
        number = _as_float(text)
        return int(number) if number is not None and number.is_integer() else None


def _boolean(definition, given):
    word = str(given).lower()
    if word in _TRUE_WORDS:
        return 'true'
    if word in _FALSE_WORDS:
        return 'false'
    raise ValueError(f"'{definition.name}' expects true/false, got '{given}'.")


def _whole_number(definition, given):
    number = None if isinstance(given, bool) else _as_whole(str(given))
    if number is None:
        raise ValueError(f"'{definition.name}' expects a whole number, got '{given}'.")
    return str(number)


def _number(definition, given):
    number = None if isinstance(given, bool) else _as_float(given)
    if number is None:
        raise ValueError(f"'{definition.name}' expects a number, got '{given}'.")
    if not math.isfinite(number):
        raise ValueError(f"'{definition.name}' expects a finite number, got '{given}'.")
    return repr(number)


def _scale(definition, given):
    low = int(round(definition.min_value if definition.min_value is not None else 1))
    high = int(round(definition.max_value if definition.max_value is not None else 5))
    number = None if isinstance(given, bool) else _as_float(given)
    if number is None or not number.is_integer() or not low <= number <= high:
        raise ValueError(f"'{definition.name}' expects a whole number from {low} to {high}, got '{given}'.")
    return str(int(number))


def _options(definition):
    return [str(option) for option in definition.choices or []]


def _choice(definition, given):
    options = _options(definition)
    if str(given) not in options:
        raise ValueError(f"'{definition.name}' expects one of: {', '.join(options)}.")
    return str(given)


def _multi_choice(definition, given):
    options = _options(definition)
    picked = [str(item).strip() for item in _picked_options(definition, given) if str(item).strip()]
    if not picked:
        return ''
    by_lower = {option.lower(): option for option in options}
    unknown = [item for item in picked if item not in options and item.lower() not in by_lower]
    if unknown:
        raise ValueError(f"'{definition.name}' expects options out of: {', '.join(options)} (unknown: {', '.join(unknown)}).")
    ticked = {item if item in options else by_lower[item.lower()] for item in picked}
    return json.dumps([option for option in options if option in ticked], ensure_ascii=False)


def _picked_options(definition, given):
    if isinstance(given, str) and not given.startswith('['):
        return _OPTION_SEPARATORS.split(given)
    picked = _list_in(given)
    if picked is None:
        raise ValueError(f"'{definition.name}' expects a list of options.")
    return picked


def _list_in(given):
    if isinstance(given, str):
        try:
            given = json.loads(given)
        except ValueError:
            return None
    return given if isinstance(given, (list, tuple)) else None


def _ranking(definition, given):
    ranking = _list_in(given)
    if ranking is None:
        raise ValueError(f"'{definition.name}' expects a ranking (list of all options).")
    if not ranking:
        return ''
    options, ranking = _options(definition), [str(item) for item in ranking]
    if sorted(ranking) != sorted(options):
        raise ValueError(f"'{definition.name}' must rank every option exactly once: {', '.join(options)}.")
    return json.dumps(ranking, ensure_ascii=False)


def _date(definition, given):
    parsed = parse_date_value(given)
    if parsed is None:
        raise ValueError(f"'{definition.name}' expects a date (YYYY-MM-DD or DD.MM.YYYY), got '{given}'.")
    return parsed.isoformat()


def _date_and_time(definition, given):
    parsed = parse_datetime_value(given)
    if parsed is None:
        raise ValueError(f"'{definition.name}' expects a date and time (YYYY-MM-DD HH:MM), got '{given}'.")
    return format_datetime_value(parsed)


def _json(definition, given):
    if not isinstance(given, str):
        return json.dumps(given, ensure_ascii=False)
    try:
        json.loads(given)
    except ValueError:
        raise ValueError(f"'{definition.name}' expects valid JSON.")
    return given


_NORMALIZERS = {
    DataType.BOOLEAN: _boolean, DataType.INTEGER: _whole_number, DataType.FLOAT: _number, DataType.SCALE: _scale,
    DataType.CHOICE: _choice, DataType.MULTI_CHOICE: _multi_choice, DataType.RANKING: _ranking,
    DataType.DATE: _date, DataType.DATETIME: _date_and_time, DataType.JSON: _json,
}


def _check_limits(definition, value):
    kind = definition.expected_data_type
    if kind in (DataType.INTEGER, DataType.FLOAT):
        _check_size(definition, float(value))
    elif kind == DataType.MULTI_CHOICE:
        _check_ticked_options(definition, json.loads(value))
    elif kind == DataType.STRING and definition.max_length and len(value) > definition.max_length:
        raise ValueError(f"'{definition.name}' allows at most {definition.max_length} characters.")


def _check_size(definition, number):
    low, high = definition.min_value, definition.max_value
    if low is not None and number < low:
        raise ValueError(f"'{definition.name}' must be at least {_limit(low)}.")
    if high is not None and number > high:
        raise ValueError(f"'{definition.name}' must be at most {_limit(high)}.")


def _check_ticked_options(definition, ticked):
    low, high = definition.min_value, definition.max_value
    alone = [option for option in getattr(definition, 'exclusive_choices', None) or [] if option in ticked]
    if alone and len(ticked) > 1:
        raise ValueError(f"'{definition.name}': '{alone[0]}' cannot be combined with other options.")
    if low is not None and len(ticked) < low:
        raise ValueError(f"'{definition.name}': choose at least {_limit(low)}.")
    if high is not None and len(ticked) > high:
        raise ValueError(f"'{definition.name}': choose at most {_limit(high)}.")


def _limit(number):
    return str(int(number)) if float(number).is_integer() else str(number)


def frozen_definition(entry):
    keys = ('name', 'expected_data_type', 'min_value', 'max_value', 'max_length', 'choices', 'exclusive_choices')
    return SimpleNamespace(pk=entry['id'], id=entry['id'], **{key: entry.get(key) for key in keys})


def upsert_metadata_values(instance, values, definition_key='definition', frozen=None):
    definition_ids = _question_ids(values, definition_key)
    stored = dict(MetaDataValue.objects.filter(instance=instance).values_list('definition_id', 'value'))
    checked = _checked_values(values, definition_ids, frozen, _questions_of(instance, frozen).union(stored))
    changed = [(definition, value) for definition, value in checked if value != stored.get(definition.pk, '')]
    for definition, value in changed:
        if value == '':
            MetaDataValue.objects.filter(instance=instance, definition=definition).delete()
        else:
            MetaDataValue.objects.update_or_create(instance=instance, definition=definition, defaults={'value': value})
    if changed and stored:
        instance.save(update_fields=['changed_at'])
    return [definition.name for definition, _value in changed if definition.pk in stored]


def _questions_of(instance, frozen):
    if frozen is not None:
        return set(frozen)
    return set(MetaDataGroupDefinition.objects.filter(group=instance.group_id).values_list('definition_id', flat=True))


def _question_ids(values, definition_key):
    if not isinstance(values, list):
        raise ValidationError({"values": "Expected a list of values."})

    definition_ids = []
    for item in values:
        def_id = item.get(definition_key) if isinstance(item, dict) else None
        number = parse_id(getattr(def_id, 'pk', def_id))
        if number is None:
            raise ValidationError({"values": f"Every value needs a numeric '{definition_key}'."})
        definition_ids.append(number)
    return definition_ids


def _checked_values(values, definition_ids, frozen, allowed):
    definitions = MetaDataDefinition.objects.in_bulk(definition_ids)
    errors, checked = {}, {}

    for item, def_id in zip(values, definition_ids):
        definition = definitions.get(def_id)
        if definition is None:
            errors[str(def_id)] = "This question no longer exists."
            continue
        if def_id not in allowed and item.get('value') not in (None, '', []):
            errors[str(def_id)] = "This question is not part of the form."
            continue
        try:
            rules = frozen_definition(frozen[def_id]) if def_id in (frozen or {}) else definition
            checked[def_id] = definition, normalize_metadata_value(rules, item.get('value'))
        except ValueError as exc:
            errors[str(definition.id)] = str(exc)

    if errors:
        raise ValidationError({"values": errors})
    return list(checked.values())


def clone_metadata_group_instance(source_instance, target_object, creation_source=None):
    if not source_instance:
        return None

    new_instance = MetaDataGroupInstance.objects.create(
        group=source_instance.group,
        creation_source=creation_source or MetaDataGroupInstance.CreationSource.COMPONENT,
        content_type=ContentType.objects.get_for_model(target_object),
        object_id=target_object.id
    )

    MetaDataValue.objects.bulk_create([
        MetaDataValue(instance=new_instance, definition=val.definition, value=val.value)
        for val in source_instance.values.all()
        if val.value not in ('', None)
    ])

    return new_instance
