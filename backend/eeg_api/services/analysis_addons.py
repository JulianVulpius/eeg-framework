import re

from eeg_api.services.addons import (
    KEY_PATTERN, MAX_HTML_BYTES, MAX_SETTINGS, AddonError, _note, _text, checksum, clean_code, normalize_manifest,
)

KINDS = ('source', 'step', 'recording')
SIGNALS = ('eeg', 'pulse', 'any')
_MANIFEST = re.compile(r'<script\b[^>]*\bid\s*=\s*["\']eeg-analysis["\'][^>]*>(.*?)</script\s*>', re.S | re.I)
_ANALYSIS_CALL = re.compile(r'\beeg\.analysis\s*\(')
_STORAGE = re.compile(r'\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie')
_DIALOG = re.compile(r'(?<![\w.$])(?:window\.)?(?:alert|confirm|prompt)\s*\(')
_NETWORK = re.compile(r'\bfetch\s*\(|\bXMLHttpRequest\b|\bWebSocket\b|navigator\.sendBeacon')
_ENDLESS_LOOP = re.compile(r'\bwhile\s*\(\s*(?:true|1|!0)\s*\)|\bfor\s*\(\s*;\s*;\s*\)')
_PYTHON = re.compile(r'<script\b[^>]*\btype\s*=\s*["\']text/(?:x-)?python["\'][^>]*>(.*?)</script\s*>', re.S | re.I)
_PYTHON_CALL = re.compile(r'^(?:async[ \t]+)?def[ \t]+analy[sz]e[ \t]*\(', re.M)
_PYTHON_IMPORT = re.compile(r'^[ \t]*(?:from[ \t]+([A-Za-z_]\w*)[\w.]*[ \t]+import\b|import[ \t]+([^\n#;]+))', re.M)
_PYTHON_NETWORK = re.compile(r'^[ \t]*(?:from|import)[ \t]+(?:requests|urllib|http|socket)\b', re.M)
STANDARD_MODULES = frozenset((
    '__future__ abc array ast base64 bisect cmath collections colorsys contextlib copy csv dataclasses datetime decimal '
    'enum fractions functools gc hashlib heapq html http inspect io itertools json locale logging math numbers operator '
    'os pathlib pprint queue random re socket statistics string struct sys tempfile textwrap time traceback types typing '
    'unicodedata urllib uuid warnings weakref zlib requests').split())
_PAGE = re.compile(r'\bdocument\b|\bDOMParser\b|\bnew\s+Image\b|\bwindow\.(?:onload|addEventListener)\b|\brequestAnimationFrame\b')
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


def python_code(code):
    return '\n'.join(match.group(1) for match in _PYTHON.finditer(code or ''))


def imported_modules(source):
    names = []
    for match in _PYTHON_IMPORT.finditer(source):
        parts = [match.group(1)] if match.group(1) else match.group(2).split(',')
        for part in parts:
            words = part.strip().split()
            name = words[0].split('.')[0] if words else ''
            if name and name not in names:
                names.append(name)
    return names


def library_names():
    from eeg_api.services.python_pack import pack
    return {entry['import']: entry['name'] for entry in pack()['libraries']}


def _libraries(data, language, source):
    raw = data.get('libraries') or []
    if not isinstance(raw, list):
        raw = [raw]
    by_import = library_names()
    aliases = {**{name.lower(): name for name in by_import.values()},
               **{module.lower(): name for module, name in by_import.items()}}
    wanted, notes = [], []
    for item in raw:
        text = _text(item, 60)
        if not text:
            continue
        name = aliases.get(text.lower().replace('_', '-')) or aliases.get(text.lower())
        if name is None:
            raise AddonError('library_unknown', f"The library '{text}' is not available.", name=text,
                             known=', '.join(sorted(by_import.values())))
        if name not in wanted:
            wanted.append(name)
    if language != 'python':
        if wanted:
            raise AddonError('library_needs_python', 'Libraries are only available in Python add-ons.')
        return [], []
    for module in imported_modules(source):
        if module in by_import:
            if by_import[module] not in wanted:
                wanted.append(by_import[module])
        elif module not in STANDARD_MODULES:
            notes.append(_note('import_unknown', name=module))
    return wanted, notes


def normalize(data, code=''):
    name = _text(data.get('name'), 100)
    if not name:
        raise AddonError('name_missing', 'The manifest needs a "name".')
    kind = _text(data.get('kind') or 'step', 20).lower()
    if kind not in KINDS:
        raise AddonError('kind_invalid', f"Unknown kind '{kind}' (source, step or recording).", kind=kind)
    source = python_code(code)
    language = _text(data.get('language'), 20).lower()
    language = 'python' if language in ('python', 'py', 'python3') or source else 'js'
    libraries, library_notes = _libraries(data, language, source)
    raw = data.get('settings') or []
    if not isinstance(raw, list):
        raise AddonError('settings_not_list', '"settings" must be a list [...].')
    if len(raw) > MAX_SETTINGS:
        raise AddonError('too_many_settings', f'At most {MAX_SETTINGS} settings.', max=MAX_SETTINGS)
    settings, notes, seen = [], list(library_notes), set()
    for item in raw:
        if not isinstance(item, dict):
            raise AddonError('setting_not_object', 'Every setting must be an object {"key", "label", "type"}.')
        key = _text(item.get('key'), 60)
        if not KEY_PATTERN.match(key):
            raise AddonError('setting_key_invalid', f"Setting key '{key}': letters, digits and _ only.", key=key)
        if key.lower() in seen:
            raise AddonError('setting_key_twice', f"Setting key '{key}' is used twice.", key=key)
        seen.add(key.lower())
        special = str(item.get('type') or '').strip().lower()
        if special in ('marker', 'channel'):
            if kind != 'recording':
                raise AddonError('setting_needs_recording', f"Setting '{key}': the type '{special}' is only for add-ons "
                                 'of the kind "recording".', key=key, type=special)
            settings.append({'key': key, 'label': _text(item.get('label'), 150) or key, 'type': special,
                             'optional': bool(item.get('optional')), 'help': _text(item.get('help'), 300),
                             'default': _text(item.get('default'), 150)})
            continue
        if special == 'column':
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
    if kind == 'recording':
        signal = _text(data.get('signal'), 20).lower()
        manifest['signal'] = signal if signal in SIGNALS else 'any'
    if language == 'python':
        manifest['language'] = 'python'
        manifest['libraries'] = libraries
    return manifest, notes


def check_code(code, language='js', kind='step'):
    notes = []
    if language == 'python':
        source = python_code(code)
        if not _PYTHON_CALL.search(source):
            notes.append(_note('no_python_function'))
        if _PYTHON_NETWORK.search(source):
            notes.append(_note('network_used'))
        return notes
    if not _ANALYSIS_CALL.search(code):
        notes.append(_note('no_analysis_call'))
    if kind == 'recording' and _PAGE.search(code):
        notes.append(_note('page_in_recording'))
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
    manifest, notes = normalize(parse_manifest(code), code)
    notes = ([_note('cleaned')] if was_cleaned else []) + notes + \
        check_code(code, manifest.get('language', 'js'), manifest['kind'])
    if any(n['code'] == 'no_python_function' for n in notes):
        raise AddonError('no_python_function', 'The Python part never defines def analyse(...), so it would never answer.')
    if any(n['code'] == 'no_analysis_call' for n in notes):
        raise AddonError('no_analysis_call', 'The file never calls eeg.analysis(...), so it would never answer.')
    return {'code': code, 'manifest': manifest, 'notes': notes, 'checksum': checksum(code)}
