import re

from eeg_api.services.addon_manifest import (
    MAX_SETTINGS,
    AddonError,
    entries_of,
    new_key,
    normalize_setting,
    note,
    short_text,
)
from eeg_api.services.addons import DIALOG, ENDLESS_LOOP, NETWORK, STORAGE, checksum, parse_manifest, readable_code
from eeg_api.services.python_pack import pack

KINDS = ('source', 'step', 'recording')
SIGNALS = ('eeg', 'pulse', 'any')
PYTHON_NAMES = ('python', 'py', 'python3')
MAX_ENDINGS = 10
_ANALYSIS_CALL = re.compile(r'\beeg\.analysis\s*\(')
_PYTHON = re.compile(r'<script\b[^>]*\btype\s*=\s*["\']text/(?:x-)?python["\'][^>]*>(.*?)</script\s*>', re.S | re.I)
_PYTHON_CALL = re.compile(r'^(?:async[ \t]+)?def[ \t]+analy[sz]e[ \t]*\(', re.M)
_PYTHON_IMPORT = re.compile(r'^[ \t]*(?:from[ \t]+([A-Za-z_]\w*)[\w.]*[ \t]+import\b|import[ \t]+([^\n#;]+))', re.M)
_PYTHON_NETWORK = re.compile(r'^[ \t]*(?:from|import)[ \t]+(?:requests|urllib|http|socket)\b', re.M)
STANDARD_MODULES = frozenset((
    '__future__ abc array ast base64 bisect cmath collections colorsys contextlib copy csv dataclasses datetime decimal '
    'enum fractions functools gc hashlib heapq html http inspect io itertools json locale logging math numbers operator '
    'os pathlib pprint queue random re socket statistics string struct sys tempfile textwrap time traceback types typing '
    'unicodedata urllib uuid warnings weakref zlib requests').split())
_PAGE = re.compile(
    r'\bdocument\b|\bDOMParser\b|\bnew\s+Image\b|\bwindow\.(?:onload|addEventListener)\b|\brequestAnimationFrame\b'
)
_SCRIPT = re.compile(r'<script\b([^>]*)>([\s\S]*?)</script\s*>', re.I)
_OTHER_TYPE = re.compile(r'\btype\s*=(?!\s*["\']?(?:text/javascript|application/javascript|module)\b)', re.I)
_ACCEPT = re.compile(r'^\.[A-Za-z0-9]{1,10}$')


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
    return {entry['import']: entry['name'] for entry in pack()['libraries']}


def _libraries(data, language, source):
    module_names = library_names()
    chosen = _chosen_libraries(data.get('libraries') or [], module_names)
    if language != 'python':
        if chosen:
            raise AddonError('library_needs_python', 'Libraries are only available in Python add-ons.')
        return [], []
    imported = imported_modules(source)
    used = [module_names[module] for module in imported if module in module_names]
    unknown = [module for module in imported if module not in module_names and module not in STANDARD_MODULES]
    return list(dict.fromkeys(chosen + used)), [note('import_unknown', name=module) for module in unknown]


def _chosen_libraries(given, module_names):
    names = {**{name.lower(): name for name in module_names.values()},
             **{module.lower(): name for module, name in module_names.items()}}
    chosen = []
    for entry in given if isinstance(given, list) else [given]:
        text = short_text(entry, 60)
        if not text:
            continue
        name = names.get(text.lower().replace('_', '-')) or names.get(text.lower())
        if name is None:
            raise AddonError('library_unknown', f"The library '{text}' is not available.", name=text,
                             known=', '.join(sorted(module_names.values())))
        chosen.append(name)
    return chosen


def normalize(data, code=''):
    name = short_text(data.get('name'), 100)
    if not name:
        raise AddonError('name_missing', 'The manifest needs a "name".')
    kind = short_text(data.get('kind') or 'step', 20).lower()
    if kind not in KINDS:
        raise AddonError('kind_invalid', f"Unknown kind '{kind}' (source, step or recording).", kind=kind)
    source = python_code(code)
    language = 'python' if source or short_text(data.get('language'), 20).lower() in PYTHON_NAMES else 'js'
    libraries, library_notes = _libraries(data, language, source)
    settings, setting_notes = _settings(data, kind)
    manifest = {'name': name, 'description': short_text(data.get('description'), 500), 'kind': kind,
                'version': short_text(data.get('version'), 20),
                'accept': _file_endings(data.get('accept')) if kind == 'source' else '', 'settings': settings}
    if kind == 'recording':
        signal = short_text(data.get('signal'), 20).lower()
        manifest['signal'] = signal if signal in SIGNALS else 'any'
    if language == 'python':
        manifest['language'] = 'python'
        manifest['libraries'] = libraries
    return manifest, library_notes + setting_notes


def _settings(data, addon_kind):
    settings, notes, used = [], [], set()
    for entry in entries_of(data, 'settings', MAX_SETTINGS):
        key = new_key(entry, 'setting', used)
        kind = str(entry.get('type') or '').strip().lower()
        if kind in ('marker', 'channel') and addon_kind != 'recording':
            raise AddonError('setting_needs_recording', f"Setting '{key}': the type '{kind}' is only for add-ons "
                             'of the kind "recording".', key=key, type=kind)
        if kind in ('marker', 'channel', 'column'):
            settings.append(_picked_from_data(entry, key, kind))
        else:
            setting, more = normalize_setting(entry, key)
            settings.append(setting)
            notes += more
    return settings, notes


def _picked_from_data(entry, key, kind):
    setting = {'key': key, 'label': short_text(entry.get('label'), 150) or key, 'type': kind,
               'optional': bool(entry.get('optional')), 'help': short_text(entry.get('help'), 300)}
    if kind == 'column':
        return {**setting, 'numbers': bool(entry.get('numbers')), 'default': ''}
    return {**setting, 'default': short_text(entry.get('default'), 150)}


def _file_endings(text):
    endings = [part.strip().lower() for part in str(text or '').split(',')]
    return ','.join([ending for ending in endings if _ACCEPT.match(ending)][:MAX_ENDINGS])


def check_code(code, language='js', kind='step'):
    if language == 'python':
        return [note('network_used')] if _PYTHON_NETWORK.search(python_code(code)) else []
    scripts = '\n'.join(match[2] for match in _SCRIPT.finditer(code) if not _OTHER_TYPE.search(match[1]))
    findings = {
        'page_in_recording': kind == 'recording' and _PAGE.search(scripts),
        'storage_used': STORAGE.search(code),
        'dialog_used': DIALOG.search(code),
        'network_used': NETWORK.search(code),
        'endless_loop': ENDLESS_LOOP.search(code),
    }
    return [note(name) for name, found in findings.items() if found]


def check_analysis_addon(text):
    code, cleaned = readable_code(text)
    manifest, notes = normalize(parse_manifest(code, 'eeg-analysis'), code)
    language = manifest.get('language', 'js')
    if language == 'python' and not _PYTHON_CALL.search(python_code(code)):
        raise AddonError('no_python_function', 'The Python part never defines def analyse(...), so it would never answer.')
    if language == 'js' and not _ANALYSIS_CALL.search(code):
        raise AddonError('no_analysis_call', 'The file never calls eeg.analysis(...), so it would never answer.')
    return {'code': code, 'manifest': manifest, 'notes': cleaned + notes + check_code(code, language, manifest['kind']),
            'checksum': checksum(code)}
