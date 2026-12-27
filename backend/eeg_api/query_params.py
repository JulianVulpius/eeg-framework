import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from rest_framework.exceptions import ValidationError

_ID = re.compile(r'[0-9]{1,18}')


def parse_id(value):
    if value is None:
        return None
    text = str(value).strip()
    return int(text) if _ID.fullmatch(text) else None


def record_by_id(model, value):
    number = parse_id(value)
    return model.objects.filter(pk=number).first() if number is not None else None


def bad_parameter(name, value, expected='the number of a record'):
    shown = str(value)[:40]
    return ValidationError({'error_code': 'BAD_PARAMETER', 'parameter': name,
                            'detail': f'"{name}" must be {expected}, not "{shown}".'})


def id_param(params, name):
    value = params.get(name)
    if value is None or str(value).strip() == '':
        return None
    number = parse_id(value)
    if number is None:
        raise bad_parameter(name, value)
    return number


def body_id(data, name, required=False):
    value = data.get(name) if hasattr(data, 'get') else None
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if required:
            raise bad_parameter(name, '', expected='given (the number of a record)')
        return None
    number = parse_id(value) if not isinstance(value, bool) else None
    if number is None:
        raise bad_parameter(name, value)
    return number


def body_ids(data, name):
    values = data.get(name) if hasattr(data, 'get') else None
    if values is None:
        return None
    if not isinstance(values, list):
        raise bad_parameter(name, values, expected='a list of record numbers')
    numbers = [parse_id(value) if not isinstance(value, bool) else None for value in values]
    if any(number is None for number in numbers):
        raise bad_parameter(name, values, expected='a list of record numbers')
    return numbers


def body_text(data, name, default=''):
    value = data.get(name) if hasattr(data, 'get') else None
    if value is None:
        return default
    if isinstance(value, (list, dict)):
        raise bad_parameter(name, value, expected='a text')
    return str(value)


def is_yes(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'ja', 'on')


def checked_email(address, field='email'):
    if address:
        try:
            validate_email(address)
        except DjangoValidationError:
            raise ValidationError({field: ['Enter a valid e-mail address.']})
    return address


def filter_by_ids(queryset, params, allowed):
    for param, lookup in allowed.items():
        number = id_param(params, param)
        if number is not None:
            queryset = queryset.filter(**{lookup: number})
    return queryset
