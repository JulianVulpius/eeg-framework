from __future__ import annotations

import hashlib
import json
import re

from django.utils import translation

from eeg_api.models import MediaAsset, MetaDataDefinition, MetaDataGroup, MetaDataGroupDefinition
from eeg_api.query_params import parse_id
from eeg_api.services.addons.addon_manifest import (
    MAX_SETTINGS, VALUE_TYPE_ALIASES, AddonError, clean_settings, entries_of, finite_number, known_type, new_key,
    normalize_setting, note, short_text,
)

MAX_HTML_BYTES = 300_000
MAX_OUTPUTS = 30
MAX_TRIGGERS = 30
MAX_MEDIA = 30
MAX_TEXT_OUTPUT = 10_000
MIN_HEIGHT, MAX_HEIGHT, DEFAULT_HEIGHT = 200, 1600, 480

OUTPUT_TYPES = {'number': 'FLOAT', 'integer': 'INTEGER', 'text': 'STRING', 'boolean': 'BOOLEAN', 'json': 'JSON'}
OUTPUT_TYPE_ALIASES = {**VALUE_TYPE_ALIASES, 'object': 'json', 'array': 'json', 'list': 'json', 'liste': 'json'}
AUTO_OUTPUTS = (
    {'key': '_completed_at', 'de': 'Abgeschlossen um', 'en': 'Completed at', 'type': 'text'},
    {'key': '_duration_s', 'de': 'Dauer (s)', 'en': 'Duration (s)', 'type': 'number'},
)
GROUP_DESCRIPTION = ('Automatically kept for an add-on component (results of the add-on). Please do not change '
                     'the questions by hand. Edit the add-on instead.')

TRIGGER_PATTERN = re.compile(r'^[A-Za-z0-9_.:\-]{1,20}$')
_FENCE = re.compile(r'```[A-Za-z0-9_-]*[ \t]*\n(.*?)```', re.S)

_EXTERNAL = re.compile(r'''(?:\b(?:src|href)\s*=\s*["']?\s*|url\(\s*["']?|@import\s+["'])((?:https?:)?//[^\s"'<>)]+)''',
                       re.I)
STORAGE = re.compile(r'\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie')
DIALOG = re.compile(r'(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(')
NETWORK = re.compile(r'\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|\bRTCPeerConnection\b|navigator\.sendBeacon')
_COMPLETE = re.compile(r'\beeg\.complete\s*\(')
_REDEFINE = re.compile(r'\b(?:const|let|var|function)\s+eeg\b|\bwindow\.eeg\s*=(?!=)')
ENDLESS_LOOP = re.compile(r'\bwhile\s*\(\s*(?:true|1|!0)\s*\)|\bfor\s*\(\s*;\s*;\s*\)')
_BUSY_WAIT = re.compile(r'\bwhile\s*\([^()]*(?:Date\.now|performance\.now)\s*\(\s*\)[^()]*\)\s*(?:\{\s*\}|;)')
_TRIGGER_CALL = re.compile(r'''\beeg\.trigger\s*\(\s*(?:["']([^"'\n]{1,40})["']|(\d{1,20})\b)''')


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


def normalize_manifest(data):
    name = short_text(data.get('name'), 100)
    if not name:
        raise AddonError('name_missing', 'The manifest needs a "name".')
    outputs = _outputs(data)
    settings, notes = _settings(data)
    triggers = _triggers(data)
    height = finite_number(data.get('height'))
    return {
        'name': name, 'version': short_text(data.get('version'), 20), 'description': short_text(data.get('description'), 500),
        'outputs': outputs, 'settings': settings, 'triggers': triggers,
        'height': DEFAULT_HEIGHT if height is None else int(min(MAX_HEIGHT, max(MIN_HEIGHT, height))),
    }, notes


def _outputs(data):
    outputs, used = [], set()
    for entry in entries_of(data, 'outputs', MAX_OUTPUTS):
        key = new_key(entry, 'output', used)
        kind = known_type(entry.get('type'), OUTPUT_TYPES, OUTPUT_TYPE_ALIASES)
        if kind is None:
            raise AddonError('output_type_invalid', f"Output '{key}': unknown type '{entry.get('type')}' "
                             '(number, integer, text, boolean, json).', key=key, type=entry.get('type'))
        outputs.append({'key': key, 'label': short_text(entry.get('label'), 150) or key, 'type': kind,
                        'unit': short_text(entry.get('unit'), 20)})
    return outputs


def _settings(data):
    settings, notes, used = [], [], set()
    for entry in entries_of(data, 'settings', MAX_SETTINGS):
        setting, more = normalize_setting(entry, new_key(entry, 'setting', used))
        settings.append(setting)
        notes += more
    return settings, notes


def _triggers(data):
    labels = {}
    for entry in entries_of(data, 'triggers', MAX_TRIGGERS):
        entry = entry if isinstance(entry, dict) else {'code': entry}
        code = short_text(entry.get('code'), 40)
        if not TRIGGER_PATTERN.match(code):
            raise AddonError('trigger_code_invalid', f"Trigger code '{code}': 1-20 letters or digits, no spaces.", code=code)
        labels.setdefault(code, short_text(entry.get('label'), 100))
    return [{'code': code, 'label': label} for code, label in labels.items()]


def check_code(code, manifest):
    external = _EXTERNAL.search(code)
    declared = {trigger['code'] for trigger in manifest['triggers']}
    undeclared = sorted({quoted or number for quoted, number in _TRIGGER_CALL.findall(code)} - declared)
    findings = {
        'storage_used': STORAGE.search(code),
        'dialog_used': DIALOG.search(code),
        'network_used': NETWORK.search(code),
        'no_complete_call': not _COMPLETE.search(code),
        'eeg_redefined': _REDEFINE.search(code),
        'endless_loop': ENDLESS_LOOP.search(code),
        'busy_wait': _BUSY_WAIT.search(code),
    }
    return [
        *([note('external_url', url=external.group(1)[:80])] if external else []),
        *(note(name) for name, found in findings.items() if found),
        *([note('trigger_undeclared', codes=', '.join(undeclared[:10]))] if undeclared else []),
    ]


def checksum(code):
    return hashlib.sha256(code.encode('utf-8')).hexdigest()[:12]


def readable_code(text):
    code, was_cleaned = clean_code(text)
    if not code:
        raise AddonError('code_empty', 'The add-on code is empty.')
    size = len(code.encode('utf-8'))
    if size > MAX_HTML_BYTES:
        raise AddonError('code_too_large', f'The add-on is larger than {MAX_HTML_BYTES // 1000} KB.',
                         max_kb=MAX_HTML_BYTES // 1000, kb=size // 1000)
    return code, [note('cleaned')] if was_cleaned else []


def check_addon(text):
    code, cleaned = readable_code(text)
    manifest, notes = normalize_manifest(parse_manifest(code))
    return {'code': code, 'manifest': manifest, 'notes': cleaned + notes + check_code(code, manifest),
            'checksum': checksum(code), 'was_cleaned': bool(cleaned)}


def clean_addon_parameters(params, previous=None):
    params = params if isinstance(params, dict) else {}
    previous = previous if isinstance(previous, dict) else {}
    checked = check_addon(params.get('html'))
    return {
        'html': checked['code'],
        'checksum': checked['checksum'],
        'manifest': checked['manifest'],
        'settings': clean_settings(checked['manifest']['settings'], params.get('settings')),
        'media_asset_ids': _media_ids(params.get('media_asset_ids')),
        'require_complete': params.get('require_complete', True) is not False,
        'warnings': checked['notes'],
        'metadata_group_id': previous.get('metadata_group_id'),
        'outputs_map': dict(previous.get('outputs_map') or {}),
    }


def _media_ids(given):
    numbers = [parse_id(value) for value in given] if isinstance(given, list) else []
    chosen = list(dict.fromkeys(number for number in numbers if number is not None))
    if len(chosen) > MAX_MEDIA:
        raise AddonError('too_many_media', f'At most {MAX_MEDIA} media files.', max=MAX_MEDIA)
    return chosen


def check_media(media_ids):
    found = {a.pk: a for a in MediaAsset.objects.filter(pk__in=media_ids)}
    for asset_id in media_ids:
        asset = found.get(asset_id)
        if asset is None or asset.media_type not in ('IMAGE', 'AUDIO'):
            raise AddonError('media_invalid', 'Add-ons can only get images and audio files of the media library.',
                             id=asset_id)


def _free_group_name(base):
    name, n = base, 2
    while MetaDataGroup.objects.filter(name__iexact=name).exists():
        name, n = f'{base} ({n})', n + 1
    return name


def sync_output_form(component_name, cleaned):
    group = MetaDataGroup.objects.filter(pk=cleaned.get('metadata_group_id') or 0).first()
    if group is None:
        group = MetaDataGroup.objects.create(name=_free_group_name(f'Add-on: {component_name}'[:140]),
                                             description=GROUP_DESCRIPTION)
    question_ids = {key: value for key, value in (cleaned.get('outputs_map') or {}).items() if isinstance(value, int)}
    questions = MetaDataDefinition.objects.in_bulk(list(question_ids.values()))
    order_of = dict(MetaDataGroupDefinition.objects.filter(group=group).values_list('definition_id', 'order'))
    for output in [*cleaned['manifest']['outputs'], *AUTO_OUTPUTS]:
        question = _question_for(output, questions.get(question_ids.get(output['key'])), component_name)
        question_ids[output['key']] = question.pk
        if question.pk not in order_of:
            order_of[question.pk] = max(order_of.values(), default=0) + 1
            MetaDataGroupDefinition.objects.create(group=group, definition=question, order=order_of[question.pk],
                                                   is_required=False)
    cleaned['metadata_group_id'] = group.pk
    cleaned['outputs_map'] = question_ids
    return cleaned


def _label_of(output, question):
    if 'label' in output:
        return output['label'][:150]
    if question is not None:
        return question.name
    return output['de' if (translation.get_language() or '').lower().startswith('de') else 'en']


def _question_for(output, question, component_name):
    data_type, name = OUTPUT_TYPES[output['type']], _label_of(output, question)
    if question is None or question.expected_data_type != data_type:
        return MetaDataDefinition.objects.create(
            name=name, expected_data_type=data_type, description=f"Add-on '{component_name}', output '{output['key']}'",
            max_length=MAX_TEXT_OUTPUT if data_type == 'STRING' else None)
    if question.name != name:
        question.name = name
        question.save(update_fields=['name', 'changed_at'])
    return question
