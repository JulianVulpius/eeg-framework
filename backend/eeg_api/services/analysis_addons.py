import re

from eeg_api.services.addons import (
    KEY_PATTERN, MAX_HTML_BYTES, MAX_SETTINGS, AddonError, _note, _text, checksum, clean_code, normalize_manifest,
)

KINDS = ('source', 'step')
_MANIFEST = re.compile(r'<script\b[^>]*\bid\s*=\s*["\']eeg-analysis["\'][^>]*>(.*?)</script\s*>', re.S | re.I)
_ANALYSIS_CALL = re.compile(r'\beeg\.analysis\s*\(')
_STORAGE = re.compile(r'\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie')
_DIALOG = re.compile(r'(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(')
_NETWORK = re.compile(r'\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|navigator\.sendBeacon')
_ENDLESS_LOOP = re.compile(r'\bwhile\s*\(\s*(?:true|1|!0)\s*\)|\bfor\s*\(\s*;\s*;\s*\)')
_ACCEPT = re.compile(r'^\.[A-Za-z0-9]{1,10}$')


def parse_manifest(code):
    import json
    match = _MANIFEST.search(code or '')
    if not match:
        raise AddonError('manifest_missing', 'The block <script type="application/json" id="eeg-analysis"> is missing.')
    try:
        data = json.loads(match.group(1).strip())
    except ValueError as exc:
        raise AddonError('manifest_json', f'The eeg-analysis block is no valid JSON: {exc}',
                         message=getattr(exc, 'msg', str(exc)))
    if not isinstance(data, dict):
        raise AddonError('manifest_not_object', 'The eeg-analysis block must be a JSON object {...}.')
    return data


def normalize(data):
    name = _text(data.get('name'), 100)
    if not name:
        raise AddonError('name_missing', 'The manifest needs a "name".')
    kind = _text(data.get('kind') or 'step', 20).lower()
    if kind not in KINDS:
        raise AddonError('kind_invalid', f"Unknown kind '{kind}' (source or step).", kind=kind)
    raw = data.get('settings') or []
    if not isinstance(raw, list):
        raise AddonError('settings_not_list', '"settings" must be a list [...].')
    if len(raw) > MAX_SETTINGS:
        raise AddonError('too_many_settings', f'At most {MAX_SETTINGS} settings.', max=MAX_SETTINGS)
    settings, notes, seen = [], [], set()
    for item in raw:
        if not isinstance(item, dict):
            raise AddonError('setting_not_object', 'Every setting must be an object {"key", "label", "type"}.')
        key = _text(item.get('key'), 60)
        if not KEY_PATTERN.match(key):
            raise AddonError('setting_key_invalid', f"Setting key '{key}': letters, digits and _ only.", key=key)
        if key.lower() in seen:
            raise AddonError('setting_key_twice', f"Setting key '{key}' is used twice.", key=key)
        seen.add(key.lower())
        if str(item.get('type') or '').strip().lower() == 'column':
            settings.append({'key': key, 'label': _text(item.get('label'), 150) or key, 'type': 'column',
                             'numbers': bool(item.get('numbers')), 'optional': bool(item.get('optional')),
                             'help': _text(item.get('help'), 300), 'default': ''})
            continue
        normalized, more = normalize_manifest({'name': name, 'settings': [item]})
        settings.append(normalized['settings'][0])
        notes += more
    accept = []
    if kind == 'source':
        for part in str(data.get('accept') or '').split(','):
            part = part.strip().lower()
            if _ACCEPT.match(part):
                accept.append(part)
    manifest = {'name': name, 'description': _text(data.get('description'), 500), 'kind': kind,
                'version': _text(data.get('version'), 20), 'accept': ','.join(accept[:10]), 'settings': settings}
    return manifest, notes


def check_code(code):
    notes = []
    if not _ANALYSIS_CALL.search(code):
        notes.append(_note('no_analysis_call'))
    if _STORAGE.search(code):
        notes.append(_note('storage_used'))
    if _DIALOG.search(code):
        notes.append(_note('dialog_used'))
    if _NETWORK.search(code):
        notes.append(_note('network_used'))
    if _ENDLESS_LOOP.search(code):
        notes.append(_note('endless_loop'))
    return notes


def check_analysis_addon(text):
    code, was_cleaned = clean_code(text)
    if not code:
        raise AddonError('code_empty', 'The add-on code is empty.')
    size = len(code.encode('utf-8'))
    if size > MAX_HTML_BYTES:
        raise AddonError('code_too_large', f'The add-on is larger than {MAX_HTML_BYTES // 1000} KB.',
                         max_kb=MAX_HTML_BYTES // 1000, kb=size // 1000)
    manifest, notes = normalize(parse_manifest(code))
    notes = ([_note('cleaned')] if was_cleaned else []) + notes + check_code(code)
    if any(n['code'] == 'no_analysis_call' for n in notes):
        raise AddonError('no_analysis_call', 'The file never calls eeg.analysis(...), so it would never answer.')
    return {'code': code, 'manifest': manifest, 'notes': notes, 'checksum': checksum(code)}
