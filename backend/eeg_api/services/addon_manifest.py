import re

MAX_SETTINGS = 20
MAX_OPTIONS = 50
KEY_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_]{0,39}$')
VALUE_TYPE_ALIASES = {
    'float': 'number', 'double': 'number', 'decimal': 'number', 'zahl': 'number', 'kommazahl': 'number',
    'int': 'integer', 'ganzzahl': 'integer', 'string': 'text', 'str': 'text', 'bool': 'boolean',
    'ja/nein': 'boolean', 'yes/no': 'boolean',
}
SETTING_TYPES = ('integer', 'number', 'text', 'boolean', 'choice')
SETTING_TYPE_ALIASES = {**VALUE_TYPE_ALIASES, 'select': 'choice', 'auswahl': 'choice', 'options': 'choice', 'enum': 'choice'}
YES = ('true', '1', 'yes', 'ja', 'on')
NO = ('false', '0', 'no', 'nein', 'off')


class AddonError(ValueError):

    def __init__(self, error_code, text, **params):
        super().__init__(text)
        self.code = error_code
        self.params = {key: str(value) for key, value in params.items()}


def note(code, **params):
    return {'code': code, 'params': {key: str(value) for key, value in params.items()}}


def short_text(value, limit):
    return str(value if value is not None else '').strip()[:limit]


def finite_number(value):
    if isinstance(value, bool) or value is None or value == '':
        return None
    try:
        number = float(str(value).replace(',', '.'))
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float('inf') else None


def known_type(value, allowed, aliases):
    name = str(value or 'text').strip().lower()
    name = aliases.get(name, name)
    return name if name in allowed else None


def entries_of(data, name, limit):
    entries = data.get(name) or []
    if not isinstance(entries, list):
        raise AddonError(f'{name}_not_list', f'"{name}" must be a list [...].')
    if len(entries) > limit:
        raise AddonError(f'too_many_{name}', f'At most {limit} {name}.', max=limit)
    return entries


def new_key(entry, kind, used):
    if not isinstance(entry, dict):
        raise AddonError(f'{kind}_not_object', f'Every {kind} must be an object {{"key", "label", "type"}}.')
    key = short_text(entry.get('key'), 60)
    title = f"{kind.capitalize()} key '{key}'"
    if not KEY_PATTERN.match(key):
        raise AddonError(f'{kind}_key_invalid', f'{title}: letters, digits and _ only, starting with a letter, '
                         'at most 40 characters.', key=key)
    if key.lower() in used:
        raise AddonError(f'{kind}_key_twice', f'{title} is used twice.', key=key)
    used.add(key.lower())
    return key


def normalize_setting(entry, key):
    kind = known_type(entry.get('type'), SETTING_TYPES, SETTING_TYPE_ALIASES)
    if kind is None:
        raise AddonError('setting_type_invalid', f"Setting '{key}': unknown type '{entry.get('type')}' "
                         '(integer, number, text, boolean, choice).', key=key, type=entry.get('type'))
    setting = {'key': key, 'label': short_text(entry.get('label'), 150) or key, 'type': kind,
               'help': short_text(entry.get('help') or entry.get('description'), 300)}
    if kind in ('integer', 'number'):
        setting['min'], setting['max'] = _limits(entry, whole=kind == 'integer')
    if kind == 'choice':
        setting['options'] = _options(entry, key)
    setting['default'], replaced = _setting_value(setting, entry.get('default'), _neutral(setting))
    return setting, [note('setting_default_fixed', key=key)] if replaced else []


def _limits(entry, whole):
    low, high = finite_number(entry.get('min')), finite_number(entry.get('max'))
    if low is not None and high is not None and low > high:
        low, high = high, low
    return [round(limit) if whole and limit is not None else limit for limit in (low, high)]


def _options(entry, key):
    given = entry.get('options') if isinstance(entry.get('options'), list) else []
    texts = [
        short_text(option, 100) for option in given if isinstance(option, (str, int, float)) and not isinstance(option, bool)
    ]
    options = list(dict.fromkeys(text for text in texts if text))
    if not options:
        raise AddonError('setting_options_missing', f"Setting '{key}' (choice) needs \"options\": [...].", key=key)
    return options[:MAX_OPTIONS]


def clean_settings(manifest_settings, values):
    values = values if isinstance(values, dict) else {}
    result = {}
    for setting in manifest_settings:
        fallback = setting['default'] if setting['default'] is not None else _neutral(setting)
        result[setting['key']], _replaced = _setting_value(setting, values.get(setting['key']), fallback)
    return result


def _neutral(setting):
    if setting['type'] in ('integer', 'number'):
        return setting['min'] if setting.get('min') is not None else 0
    if setting['type'] == 'choice':
        return (setting.get('options') or [''])[0]
    return False if setting['type'] == 'boolean' else ''


def _setting_value(setting, value, fallback):
    if value is None or value == '':
        return fallback, False
    if setting['type'] in ('integer', 'number'):
        return _number_within(setting, value, fallback)
    if setting['type'] == 'boolean':
        text = str(value).strip().lower()
        return (text in YES, False) if text in (*YES, *NO) else (fallback, True)
    if setting['type'] == 'choice':
        text = short_text(value, 100)
        return (text, False) if text in setting.get('options', []) else (fallback, True)
    return short_text(value, 500), False


def _number_within(setting, value, fallback):
    number = finite_number(value)
    whole = setting['type'] == 'integer'
    if number is None or (whole and number != int(number)):
        return fallback, True
    allowed = number
    if setting.get('min') is not None:
        allowed = max(allowed, setting['min'])
    if setting.get('max') is not None:
        allowed = min(allowed, setting['max'])
    return int(allowed) if whole else allowed, allowed != number
