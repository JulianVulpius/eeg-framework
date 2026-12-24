from __future__ import annotations

import hashlib
import json
import re

from eeg_api.query_params import parse_id

MAX_HTML_BYTES = 300_000
MAX_OUTPUTS = 30
MAX_SETTINGS = 20
MAX_TRIGGERS = 30
MAX_MEDIA = 30
MAX_TEXT_OUTPUT = 10_000
MIN_HEIGHT, MAX_HEIGHT, DEFAULT_HEIGHT = 200, 1600, 480

OUTPUT_TYPES = {'number': 'FLOAT', 'integer': 'INTEGER', 'text': 'STRING', 'boolean': 'BOOLEAN', 'json': 'JSON'}
OUTPUT_TYPE_ALIASES = {
    'float': 'number', 'double': 'number', 'decimal': 'number', 'zahl': 'number', 'kommazahl': 'number',
    'int': 'integer', 'ganzzahl': 'integer', 'string': 'text', 'str': 'text', 'bool': 'boolean',
    'ja/nein': 'boolean', 'yes/no': 'boolean', 'object': 'json', 'array': 'json', 'list': 'json', 'liste': 'json',
}
SETTING_TYPES = ('integer', 'number', 'text', 'boolean', 'choice')
SETTING_TYPE_ALIASES = {**{k: v for k, v in OUTPUT_TYPE_ALIASES.items() if v != 'json'},
                        'select': 'choice', 'auswahl': 'choice', 'options': 'choice', 'enum': 'choice'}

AUTO_OUTPUTS = (
    {'key': '_completed_at', 'label': 'Abgeschlossen um', 'type': 'text'},
    {'key': '_duration_s', 'label': 'Dauer (s)', 'type': 'number'},
)
GROUP_DESCRIPTION = ('Automatically kept for an add-on component (results of the add-on). Please do not change '
                     'the questions by hand. Edit the add-on instead.')

KEY_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9_]{0,39}$')
TRIGGER_PATTERN = re.compile(r'^[A-Za-z0-9_.:\-]{1,20}$')
_FENCE = re.compile(r'```[A-Za-z0-9_-]*[ \t]*\n(.*?)```', re.S)

_EXTERNAL = re.compile(r'''(?:\b(?:src|href)\s*=\s*["']?\s*|url\(\s*["']?|@import\s+["'])((?:https?:)?//[^\s"'<>)]+)''',
                       re.I)
STORAGE = re.compile(r'\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie')
DIALOG = re.compile(r'(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(')
NETWORK = re.compile(r'\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|navigator\.sendBeacon')
_COMPLETE = re.compile(r'\beeg\.complete\s*\(')
_REDEFINE = re.compile(r'\b(?:const|let|var|function)\s+eeg\b|\bwindow\.eeg\s*=(?!=)')
ENDLESS_LOOP = re.compile(r'\bwhile\s*\(\s*(?:true|1|!0)\s*\)|\bfor\s*\(\s*;\s*;\s*\)')
_BUSY_WAIT = re.compile(r'\bwhile\s*\([^()]*(?:Date\.now|performance\.now)\s*\(\s*\)[^()]*\)\s*(?:\{\s*\}|;)')
_TRIGGER_CALL = re.compile(r'''\beeg\.trigger\s*\(\s*(?:["']([^"'\n]{1,40})["']|(\d{1,20})\b)''')


class AddonError(ValueError):

    def __init__(self, error_code, text, **params):
        super().__init__(text)
        self.code = error_code
        self.params = {key: str(value) for key, value in params.items()}


def _note(code, **params):
    return {'code': code, 'params': {key: str(value) for key, value in params.items()}}


def clean_code(text):
    raw = str(text or '').replace('\r\n', '\n').replace('\r', '\n').strip()
    code = raw
    for block in _FENCE.findall(raw):
        if '<' in block and ('eeg-addon' in block or '<html' in block.lower()):
            code = block.strip()
            break
    lower = code.lower()
    starts = [i for i in (lower.find('<!doctype'), lower.find('<html')) if i >= 0]
    if starts and min(starts) > 0:
        code = code[min(starts):]
        lower = code.lower()
    end = lower.rfind('</html>')
    if end >= 0:
        code = code[:end + len('</html>')]
    code = code.strip()
    return code, code != raw


def parse_manifest(code, block_id='eeg-addon'):
    match = re.search(rf'<script\b[^>]*\bid\s*=\s*["\']{block_id}["\'][^>]*>(.*?)</script\s*>', code or '', re.S | re.I)
    if not match:
        raise AddonError('manifest_missing', f'The block <script type="application/json" id="{block_id}"> is missing.')
    text = match.group(1).strip()
    try:
        data = json.loads(text)
    except ValueError as exc:
        line = getattr(exc, 'lineno', 0)
        raise AddonError('manifest_json', f"The {block_id} block is no valid JSON (line {line} of the block): {exc}",
                         line=line, message=getattr(exc, 'msg', str(exc)))
    if not isinstance(data, dict):
        raise AddonError('manifest_not_object', f'The {block_id} block must be a JSON object {{...}}.')
    return data


def _text(value, limit):
    return str(value if value is not None else '').strip()[:limit]


def _number(value):
    if isinstance(value, bool) or value is None or value == '':
        return None
    try:
        number = float(str(value).replace(',', '.'))
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float('inf') else None


def _type(value, allowed, aliases):
    name = str(value or '').strip().lower()
    name = aliases.get(name, name)
    return name if name in allowed else None


def normalize_manifest(data):
    notes = []
    name = _text(data.get('name'), 100)
    if not name:
        raise AddonError('name_missing', 'The manifest needs a "name".')

    outputs, seen = [], set()
    raw_outputs = data.get('outputs') or []
    if not isinstance(raw_outputs, list):
        raise AddonError('outputs_not_list', '"outputs" must be a list [...].')
    if len(raw_outputs) > MAX_OUTPUTS:
        raise AddonError('too_many_outputs', f'At most {MAX_OUTPUTS} outputs.', max=MAX_OUTPUTS)
    for item in raw_outputs:
        if not isinstance(item, dict):
            raise AddonError('output_not_object', 'Every output must be an object {"key", "label", "type"}.')
        key = _text(item.get('key'), 60)
        if not KEY_PATTERN.match(key):
            raise AddonError('output_key_invalid', f"Output key '{key}': letters, digits and _ only, starting with "
                             'a letter, at most 40 characters.', key=key)
        if key.lower() in seen:
            raise AddonError('output_key_twice', f"Output key '{key}' is used twice.", key=key)
        seen.add(key.lower())
        output_type = _type(item.get('type') or 'text', OUTPUT_TYPES, OUTPUT_TYPE_ALIASES)
        if output_type is None:
            raise AddonError('output_type_invalid', f"Output '{key}': unknown type '{item.get('type')}' "
                             '(number, integer, text, boolean, json).', key=key, type=item.get('type'))
        outputs.append({'key': key, 'label': _text(item.get('label'), 150) or key, 'type': output_type,
                        'unit': _text(item.get('unit'), 20)})

    settings, seen = [], set()
    raw_settings = data.get('settings') or []
    if not isinstance(raw_settings, list):
        raise AddonError('settings_not_list', '"settings" must be a list [...].')
    if len(raw_settings) > MAX_SETTINGS:
        raise AddonError('too_many_settings', f'At most {MAX_SETTINGS} settings.', max=MAX_SETTINGS)
    for item in raw_settings:
        if not isinstance(item, dict):
            raise AddonError('setting_not_object', 'Every setting must be an object {"key", "label", "type"}.')
        key = _text(item.get('key'), 60)
        if not KEY_PATTERN.match(key):
            raise AddonError('setting_key_invalid', f"Setting key '{key}': letters, digits and _ only, starting "
                             'with a letter.', key=key)
        if key.lower() in seen:
            raise AddonError('setting_key_twice', f"Setting key '{key}' is used twice.", key=key)
        seen.add(key.lower())
        setting_type = _type(item.get('type') or 'text', SETTING_TYPES, SETTING_TYPE_ALIASES)
        if setting_type is None:
            raise AddonError('setting_type_invalid', f"Setting '{key}': unknown type '{item.get('type')}' "
                             '(integer, number, text, boolean, choice).', key=key, type=item.get('type'))
        setting = {'key': key, 'label': _text(item.get('label'), 150) or key, 'type': setting_type,
                   'help': _text(item.get('help') or item.get('description'), 300)}
        if setting_type in ('integer', 'number'):
            low, high = _number(item.get('min')), _number(item.get('max'))
            if low is not None and high is not None and low > high:
                low, high = high, low
            if setting_type == 'integer':
                low = int(round(low)) if low is not None else None
                high = int(round(high)) if high is not None else None
            setting['min'], setting['max'] = low, high
        if setting_type == 'choice':
            given = item.get('options') if isinstance(item.get('options'), list) else []
            texts = [_text(o, 100) for o in given if isinstance(o, (str, int, float)) and not isinstance(o, bool)]
            options = list(dict.fromkeys(entry for entry in texts if entry))
            if not options:
                raise AddonError('setting_options_missing', f"Setting '{key}' (choice) needs \"options\": [...].",
                                 key=key)
            setting['options'] = options[:50]
        default, fixed = _setting_value(setting, item.get('default'), None)
        if fixed:
            notes.append(_note('setting_default_fixed', key=key))
        setting['default'] = default
        settings.append(setting)

    triggers, seen = [], set()
    raw_triggers = data.get('triggers') or []
    if not isinstance(raw_triggers, list):
        raise AddonError('triggers_not_list', '"triggers" must be a list [...].')
    if len(raw_triggers) > MAX_TRIGGERS:
        raise AddonError('too_many_triggers', f'At most {MAX_TRIGGERS} triggers.', max=MAX_TRIGGERS)
    for item in raw_triggers:
        item = item if isinstance(item, dict) else {'code': item}
        code = _text(item.get('code'), 40)
        if not TRIGGER_PATTERN.match(code):
            raise AddonError('trigger_code_invalid', f"Trigger code '{code}': 1-20 letters or digits, no spaces.",
                             code=code)
        if code in seen:
            continue
        seen.add(code)
        triggers.append({'code': code, 'label': _text(item.get('label'), 100)})

    height = _number(data.get('height'))
    height = int(min(MAX_HEIGHT, max(MIN_HEIGHT, height))) if height is not None else DEFAULT_HEIGHT
    manifest = {'name': name, 'version': _text(data.get('version'), 20),
                'description': _text(data.get('description'), 500), 'outputs': outputs, 'settings': settings,
                'triggers': triggers, 'height': height}
    return manifest, notes


def _setting_value(setting, value, fallback):
    setting_type = setting['type']
    neutral = {'integer': setting.get('min') if setting.get('min') is not None else 0,
               'number': setting.get('min') if setting.get('min') is not None else 0,
               'text': '', 'boolean': False, 'choice': (setting.get('options') or [''])[0]}[setting_type]
    if fallback is None:
        fallback = neutral
    if value is None or value == '':
        return fallback, False
    if setting_type in ('integer', 'number'):
        number = _number(value)
        if number is None or (setting_type == 'integer' and number != int(number)):
            return fallback, True
        replaced = False
        if setting.get('min') is not None and number < setting['min']:
            number, replaced = setting['min'], True
        if setting.get('max') is not None and number > setting['max']:
            number, replaced = setting['max'], True
        return (int(number) if setting_type == 'integer' else number), replaced
    if setting_type == 'boolean':
        if isinstance(value, bool):
            return value, False
        text = str(value).strip().lower()
        if text in ('true', '1', 'yes', 'ja', 'on'):
            return True, False
        if text in ('false', '0', 'no', 'nein', 'off'):
            return False, False
        return fallback, True
    if setting_type == 'choice':
        text = _text(value, 100)
        return (text, False) if text in setting.get('options', []) else (fallback, True)
    return _text(value, 500), False


def clean_settings(manifest_settings, values):
    values = values if isinstance(values, dict) else {}
    result = {}
    for setting in manifest_settings:
        result[setting['key']], _replaced = _setting_value(setting, values.get(setting['key']), setting['default'])
    return result


def check_code(code, manifest):
    notes = []
    external = _EXTERNAL.search(code)
    if external:
        notes.append(_note('external_url', url=external.group(1)[:80]))
    if STORAGE.search(code):
        notes.append(_note('storage_used'))
    if DIALOG.search(code):
        notes.append(_note('dialog_used'))
    if NETWORK.search(code):
        notes.append(_note('network_used'))
    if not _COMPLETE.search(code):
        notes.append(_note('no_complete_call'))
    if _REDEFINE.search(code):
        notes.append(_note('eeg_redefined'))
    if ENDLESS_LOOP.search(code):
        notes.append(_note('endless_loop'))
    if _BUSY_WAIT.search(code):
        notes.append(_note('busy_wait'))
    declared = {t['code'] for t in manifest['triggers']}
    used = sorted({quoted or number for quoted, number in _TRIGGER_CALL.findall(code)} - declared)
    if used:
        notes.append(_note('trigger_undeclared', codes=', '.join(used[:10])))
    return notes


def checksum(code):
    return hashlib.sha256(code.encode('utf-8')).hexdigest()[:12]


def check_addon(text):
    code, was_cleaned = clean_code(text)
    if not code:
        raise AddonError('code_empty', 'The add-on code is empty.')
    size = len(code.encode('utf-8'))
    if size > MAX_HTML_BYTES:
        raise AddonError('code_too_large', f'The add-on is larger than {MAX_HTML_BYTES // 1000} KB.',
                         max_kb=MAX_HTML_BYTES // 1000, kb=size // 1000)
    manifest, notes = normalize_manifest(parse_manifest(code))
    notes = ([_note('cleaned')] if was_cleaned else []) + notes + check_code(code, manifest)
    return {'code': code, 'manifest': manifest, 'notes': notes, 'checksum': checksum(code), 'was_cleaned': was_cleaned}


def clean_addon_parameters(params, previous=None):
    params = params if isinstance(params, dict) else {}
    previous = previous if isinstance(previous, dict) else {}
    checked = check_addon(params.get('html'))
    media_ids, given = [], params.get('media_asset_ids')
    for value in given if isinstance(given, list) else []:
        number = parse_id(value)
        if number is None:
            continue
        if number not in media_ids:
            media_ids.append(number)
    if len(media_ids) > MAX_MEDIA:
        raise AddonError('too_many_media', f'At most {MAX_MEDIA} media files.', max=MAX_MEDIA)
    return {
        'html': checked['code'],
        'checksum': checked['checksum'],
        'manifest': checked['manifest'],
        'settings': clean_settings(checked['manifest']['settings'], params.get('settings')),
        'media_asset_ids': media_ids,
        'require_complete': params.get('require_complete', True) is not False,
        'warnings': checked['notes'],
        'metadata_group_id': previous.get('metadata_group_id'),
        'outputs_map': dict(previous.get('outputs_map') or {}),
    }


def check_media(media_ids):
    from eeg_api.models import MediaAsset
    found = {a.pk: a for a in MediaAsset.objects.filter(pk__in=media_ids)}
    for asset_id in media_ids:
        asset = found.get(asset_id)
        if asset is None or asset.media_type not in ('IMAGE', 'AUDIO'):
            raise AddonError('media_invalid', 'Add-ons can only get images and audio files of the media library.',
                             id=asset_id)


def _free_group_name(base):
    from eeg_api.models import MetaDataGroup
    name, n = base, 2
    while MetaDataGroup.objects.filter(name__iexact=name).exists():
        name, n = f'{base} ({n})', n + 1
    return name


def sync_output_form(component_name, cleaned):
    from eeg_api.models import MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition
    group = MetaDataGroup.objects.filter(pk=cleaned.get('metadata_group_id') or 0).first()
    if group is None:
        group = MetaDataGroup.objects.create(name=_free_group_name(f'Add-on: {component_name}'[:140]),
                                             description=GROUP_DESCRIPTION)
    outputs_map = {key: value for key, value in (cleaned.get('outputs_map') or {}).items() if isinstance(value, int)}
    definitions = MetaDataDefinition.objects.in_bulk(list(outputs_map.values()))
    links = {link.definition_id: link for link in MetaDataGroupDefinition.objects.filter(group=group)}
    order = max((link.order for link in links.values()), default=0)
    for output in list(cleaned['manifest']['outputs']) + list(AUTO_OUTPUTS):
        data_type = OUTPUT_TYPES[output['type']]
        label = output['label'][:150]
        definition = definitions.get(outputs_map.get(output['key']))
        if definition is None or definition.expected_data_type != data_type:
            definition = MetaDataDefinition.objects.create(
                name=label, expected_data_type=data_type,
                description=f"Add-on '{component_name}', output '{output['key']}'",
                max_length=MAX_TEXT_OUTPUT if data_type == 'STRING' else None)
            outputs_map[output['key']] = definition.pk
        elif definition.name != label:
            definition.name = label
            definition.save(update_fields=['name', 'changed_at'])
        if definition.pk not in links:
            order += 1
            links[definition.pk] = MetaDataGroupDefinition.objects.create(
                group=group, definition=definition, order=order, is_required=False)
    cleaned['metadata_group_id'] = group.pk
    cleaned['outputs_map'] = outputs_map
    return cleaned
