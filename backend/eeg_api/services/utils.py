import json
import lzma
import math
import re
import zipfile
import zlib
from datetime import date, datetime
from types import SimpleNamespace

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import RequestDataTooBig
from django.db.models import ProtectedError, RestrictedError
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from eeg_api.models import MetaDataDefinition, MetaDataGroupInstance, MetaDataValue
from eeg_api.query_params import parse_id
from eeg_api.server_errors import UNREACHABLE, server_lost


def custom_exception_handler(exc, context):
    if server_lost(exc):
        return Response(dict(UNREACHABLE), status=status.HTTP_503_SERVICE_UNAVAILABLE)
    if isinstance(exc, RequestDataTooBig):
        return Response({'detail': 'The request is too large.'}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

    response = exception_handler(exc, context)

    if isinstance(exc, NotAuthenticated):
        return Response({'error_code': 'NOT_AUTHENTICATED', 'detail': str(exc.detail)},
                        status=status.HTTP_401_UNAUTHORIZED)
    if isinstance(exc, PermissionDenied) and response is not None:
        response.data = {'error_code': getattr(exc, 'error_code', 'PERMISSION_DENIED'), 'detail': str(exc.detail)}

    if isinstance(exc, (ProtectedError, RestrictedError)):
        blocking_models = set()
        blocking = exc.protected_objects if isinstance(exc, ProtectedError) else exc.restricted_objects
        for obj in blocking:
            blocking_models.add(obj._meta.verbose_name.title())

        models_str = ", ".join(sorted(blocking_models))

        return Response({
            "error_code": "PROTECTED_ERROR",
            "blocking_models": models_str,
            "detail": f"Locked by: {models_str}"
        }, status=status.HTTP_400_BAD_REQUEST)

    return response


_TRUE_STRINGS = {'true', '1', 'yes', 'ja', 'on', 'wahr'}
_FALSE_STRINGS = {'false', '0', 'no', 'nein', 'off', 'falsch'}


def scale_range(definition):
    low = definition.min_value if definition.min_value is not None else 1
    high = definition.max_value if definition.max_value is not None else 5
    return int(round(low)), int(round(high))


def _format_limit(number):
    return str(int(number)) if float(number).is_integer() else str(number)


def check_metadata_limits(definition, value):
    DataType = MetaDataDefinition.DataType
    if value == '':
        return
    if definition.expected_data_type in (DataType.INTEGER, DataType.FLOAT):
        number = float(value)
        if definition.min_value is not None and number < definition.min_value:
            raise ValueError(f"'{definition.name}' must be at least {_format_limit(definition.min_value)}.")
        if definition.max_value is not None and number > definition.max_value:
            raise ValueError(f"'{definition.name}' must be at most {_format_limit(definition.max_value)}.")
    elif definition.expected_data_type == DataType.STRING and definition.max_length:
        if len(value) > definition.max_length:
            raise ValueError(f"'{definition.name}' allows at most {definition.max_length} characters.")
    elif definition.expected_data_type == DataType.MULTI_CHOICE:
        picked = json.loads(value)
        ticked = len(picked)
        alone = [c for c in (getattr(definition, 'exclusive_choices', None) or []) if c in picked]
        if alone and ticked > 1:
            raise ValueError(f"'{definition.name}': '{alone[0]}' cannot be combined with other options.")
        if definition.min_value is not None and ticked < definition.min_value:
            raise ValueError(f"'{definition.name}': choose at least {_format_limit(definition.min_value)}.")
        if definition.max_value is not None and ticked > definition.max_value:
            raise ValueError(f"'{definition.name}': choose at most {_format_limit(definition.max_value)}.")


def normalize_metadata_value(definition, raw_value):
    value = _normalize_type(definition, raw_value)
    check_metadata_limits(definition, value)
    return value


def _normalize_type(definition, raw_value):
    if raw_value is None:
        return ''

    data_type = definition.expected_data_type
    DataType = MetaDataDefinition.DataType

    if isinstance(raw_value, str):
        text = raw_value.strip()
        if text == '':
            return ''
    else:
        text = raw_value

    if data_type == DataType.BOOLEAN:
        if isinstance(text, bool):
            return 'true' if text else 'false'
        lowered = str(text).lower()
        if lowered in _TRUE_STRINGS:
            return 'true'
        if lowered in _FALSE_STRINGS:
            return 'false'
        raise ValueError(f"'{definition.name}' expects true/false, got '{raw_value}'.")

    if data_type == DataType.INTEGER:
        error = ValueError(f"'{definition.name}' expects a whole number, got '{raw_value}'.")
        if isinstance(text, bool):
            raise error
        if isinstance(text, int):
            return str(text)
        if isinstance(text, float):
            if not text.is_integer():
                raise error
            return str(int(text))
        try:
            return str(int(str(text)))
        except ValueError:
            pass
        try:
            as_float = float(str(text).replace(',', '.'))
        except ValueError:
            raise error
        if not math.isfinite(as_float) or not as_float.is_integer():
            raise error
        return str(int(as_float))

    if data_type == DataType.FLOAT:
        if isinstance(text, bool):
            raise ValueError(f"'{definition.name}' expects a number, got '{raw_value}'.")
        try:
            number = float(str(text).replace(',', '.'))
        except ValueError:
            raise ValueError(f"'{definition.name}' expects a number, got '{raw_value}'.")
        if not math.isfinite(number):
            raise ValueError(f"'{definition.name}' expects a finite number, got '{raw_value}'.")
        return repr(number)

    if data_type == DataType.SCALE:
        low, high = scale_range(definition)
        try:
            number = float(str(text).replace(',', '.'))
        except ValueError:
            number = None
        if isinstance(text, bool) or number is None or not number.is_integer() or not low <= number <= high:
            raise ValueError(f"'{definition.name}' expects a whole number from {low} to {high}, got '{raw_value}'.")
        return str(int(number))

    if data_type == DataType.CHOICE:
        choices = [str(c) for c in (definition.choices or [])]
        if str(text) not in choices:
            raise ValueError(f"'{definition.name}' expects one of: {', '.join(choices)}.")
        return str(text)

    if data_type == DataType.MULTI_CHOICE:
        return normalize_multi_choice(definition, text, raw_value)

    if data_type == DataType.DATE:
        parsed = parse_date_value(text)
        if parsed is None:
            raise ValueError(f"'{definition.name}' expects a date (YYYY-MM-DD or DD.MM.YYYY), got '{raw_value}'.")
        return parsed.isoformat()

    if data_type == DataType.DATETIME:
        parsed = parse_datetime_value(text)
        if parsed is None:
            raise ValueError(f"'{definition.name}' expects a date and time (YYYY-MM-DD HH:MM), got '{raw_value}'.")
        return format_datetime_value(parsed)

    if data_type == DataType.RANKING:
        ranking = text
        if isinstance(text, str):
            try:
                ranking = json.loads(text)
            except ValueError:
                raise ValueError(f"'{definition.name}' expects a ranking (list of all options).")
        if not isinstance(ranking, list):
            raise ValueError(f"'{definition.name}' expects a ranking (list of all options).")
        if not ranking:
            return ''
        choices = [str(c) for c in (definition.choices or [])]
        ranking = [str(item) for item in ranking]
        if sorted(ranking) != sorted(choices):
            raise ValueError(f"'{definition.name}' must rank every option exactly once: {', '.join(choices)}.")
        return json.dumps(ranking, ensure_ascii=False)

    if data_type == DataType.JSON:
        if not isinstance(text, str):
            return json.dumps(text, ensure_ascii=False)
        try:
            json.loads(text)
        except (TypeError, ValueError):
            raise ValueError(f"'{definition.name}' expects valid JSON.")
        return text

    return str(text)


RECORDING_SUFFIXES = ('.xdf', '.csv', '.bdf', '.edf')
ZIP_PROBLEMS = (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, RuntimeError, ValueError)

_GERMAN_DATE = re.compile(r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$')
_TIME = re.compile(r'^(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?$')


def age_on(birthday, day):
    if not birthday or not day:
        return None
    return day.year - birthday.year - ((day.month, day.day) < (birthday.month, birthday.day))


def parse_date_value(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or '').strip()
    match = _GERMAN_DATE.match(text)
    try:
        if match:
            return date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
        if re.match(r'^\d{4}-\d{2}-\d{2}$', text):
            return date.fromisoformat(text)
    except ValueError:
        return None
    return None


def parse_datetime_value(value):
    if isinstance(value, datetime):
        parsed = value
    else:
        text = str(value or '').strip()
        if not text:
            return None
        parsed = None
        match = re.match(r'^(\d{1,2}\.\d{1,2}\.\d{4})[ T](.+)$', text)
        if match:
            day, clock = parse_date_value(match.group(1)), _TIME.match(match.group(2).strip())
            if day is None or clock is None:
                return None
            try:
                parsed = datetime(day.year, day.month, day.day, int(clock.group(1)), int(clock.group(2)),
                                  int(clock.group(3) or 0))
            except ValueError:
                return None
        else:
            if not re.match(r'^\d{4}-\d{2}-\d{2}[ T]\d{1,2}:\d{2}', text):
                return None
            try:
                parsed = datetime.fromisoformat(text.replace('Z', '+00:00'))
            except ValueError:
                return None
    if parsed.tzinfo is not None:
        from django.utils import timezone
        try:
            parsed = timezone.localtime(parsed).replace(tzinfo=None)
        except OverflowError:
            return None
    return parsed.replace(microsecond=0)


def format_datetime_value(value):
    return value.strftime('%Y-%m-%dT%H:%M:%S' if value.second else '%Y-%m-%dT%H:%M')


_MULTI_SEPARATORS = re.compile(r'\s*[;|\n]\s*')


def normalize_multi_choice(definition, text, raw_value=None):
    choices = [str(c) for c in (definition.choices or [])]
    selected = text
    if isinstance(text, str):
        stripped = text.strip()
        if stripped.startswith('['):
            try:
                selected = json.loads(stripped)
            except ValueError:
                raise ValueError(f"'{definition.name}' expects a list of options.")
        else:
            selected = [part for part in _MULTI_SEPARATORS.split(stripped) if part]
    if not isinstance(selected, (list, tuple)):
        raise ValueError(f"'{definition.name}' expects a list of options.")
    selected = [str(item).strip() for item in selected if str(item).strip()]
    if not selected:
        return ''
    by_lower = {c.lower(): c for c in choices}
    unknown = [item for item in selected if item not in choices and item.lower() not in by_lower]
    if unknown:
        raise ValueError(f"'{definition.name}' expects options out of: {', '.join(choices)} (unknown: {', '.join(unknown)}).")
    picked = {item if item in choices else by_lower[item.lower()] for item in selected}
    return json.dumps([c for c in choices if c in picked], ensure_ascii=False)


def frozen_definition(entry):
    keys = ('name', 'expected_data_type', 'min_value', 'max_value', 'max_length', 'choices', 'exclusive_choices')
    return SimpleNamespace(pk=entry['id'], id=entry['id'], **{key: entry.get(key) for key in keys})


def upsert_metadata_values(instance, values, definition_key='definition', frozen=None):
    if not isinstance(values, list):
        raise ValidationError({"values": "Expected a list of values."})

    definition_ids = []
    for item in values:
        def_id = item.get(definition_key) if isinstance(item, dict) else None
        number = parse_id(getattr(def_id, 'pk', def_id))
        if number is None:
            raise ValidationError({"values": f"Every value needs a numeric '{definition_key}'."})
        definition_ids.append(number)

    definitions = MetaDataDefinition.objects.in_bulk(definition_ids)
    errors = {}
    normalized = []

    for item, def_id in zip(values, definition_ids):
        definition = definitions.get(def_id)
        if definition is None:
            errors[str(def_id)] = "Unknown metadata definition."
            continue
        try:
            rules = frozen_definition(frozen[def_id]) if def_id in (frozen or {}) else definition
            normalized.append((definition, normalize_metadata_value(rules, item.get('value'))))
        except ValueError as exc:
            errors[str(definition.id)] = str(exc)

    if errors:
        raise ValidationError({"values": errors})

    for definition, value in normalized:
        if value == '':
            MetaDataValue.objects.filter(instance=instance, definition=definition).delete()
            continue
        MetaDataValue.objects.update_or_create(
            instance=instance,
            definition=definition,
            defaults={'value': value},
        )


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
