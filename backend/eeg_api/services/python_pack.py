from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import threading
import urllib.request
import zipfile
from functools import lru_cache
from pathlib import Path

from django.conf import settings

from eeg_api.services.file_kinds import ZIP_PROBLEMS

RESOURCE = Path(__file__).resolve().parent.parent / 'resources' / 'python_pack.json'
LOCK_NAME = 'pyodide-lock.json'
BLOCK = 1 << 18
TIMEOUT_S = 30
_guard = threading.Lock()
_job = {'state': 'idle', 'done': 0, 'total': 0, 'error': '', 'file': ''}
_stop = threading.Event()


class PythonPackError(Exception):
    def __init__(self, code, text, **params):
        super().__init__(text)
        self.code = code
        self.params = params


@lru_cache(maxsize=1)
def pack():
    return json.loads(RESOURCE.read_text(encoding='utf-8'))


def _entries():
    return {entry['name']: entry for entry in pack()['files']}


def root():
    return Path(settings.EEG_PYTHON_DIR)


def folder():
    return root() / f"paket-{pack()['number']}"


def _complete(entry):
    try:
        return (folder() / entry['name']).stat().st_size == entry['size']
    except OSError:
        return False


def missing():
    return [entry for entry in pack()['files'] if not _complete(entry)]


def installed():
    return not missing()


def status():
    data = pack()
    with _guard:
        job = dict(_job)
    open_files = missing()
    return {
        'installed': not open_files, 'number': data['number'], 'python': data['python'], 'pyodide': data['pyodide'],
        'size': sum(entry['size'] for entry in data['files']), 'missing_size': sum(entry['size'] for entry in open_files),
        'libraries': [{'name': entry['name'], 'import': entry['import'], 'version': entry['version']}
                      for entry in data['libraries']],
        'job': job,
    }


def files_for(libraries):
    data = pack()
    sizes = {entry['name']: entry['size'] for entry in data['files']}
    wanted = list(data['core'])
    known = {entry['name']: entry for entry in data['libraries']}
    for name in libraries:
        entry = known.get(name)
        if entry is None:
            raise PythonPackError('library_unknown', f"The library '{name}' is not part of the Python package.", name=name)
        wanted += [name for name in entry['files'] if name not in wanted]
    return [{'name': name, 'size': sizes[name]} for name in wanted]


def file_path(name):
    entry = _entries().get(name)
    if entry is None or not _complete(entry):
        return None
    return folder() / entry['name']


def _checked_copy(source, entry, progress=None):
    folder().mkdir(parents=True, exist_ok=True)
    target = folder() / entry['name']
    part = target.with_name(target.name + '.part')
    digest, size = hashlib.sha256(), 0
    try:
        with open(part, 'wb') as handle:
            while True:
                if _stop.is_set():
                    raise PythonPackError('cancelled', 'Cancelled.')
                block = source.read(BLOCK)
                if not block:
                    break
                size += len(block)
                if size > entry['size']:
                    break
                digest.update(block)
                handle.write(block)
                if progress:
                    progress(len(block))
        if size != entry['size'] or digest.hexdigest() != entry['sha256']:
            raise PythonPackError('checksum', f"{entry['name']} is not the expected file.", name=entry['name'])
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)


def _remove_packs(keep=None):
    if not root().is_dir():
        return
    for entry in root().iterdir():
        if entry.is_dir() and entry.name.startswith('paket-') and entry != keep:
            shutil.rmtree(entry, ignore_errors=True)


def _open(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'EEG-Framework'})
    return urllib.request.urlopen(request, timeout=TIMEOUT_S)


def _download():
    def progress(count):
        with _guard:
            _job['done'] += count

    try:
        for entry in missing():
            with _guard:
                _job['file'] = entry['name']
            with _open(entry['url']) as answer:
                _checked_copy(answer, entry, progress)
        _remove_packs(folder())
        result = {'state': 'idle', 'error': ''}
    except PythonPackError as exc:
        result = {'state': 'idle' if exc.code == 'cancelled' else 'failed', 'error': '' if exc.code == 'cancelled' else exc.code}
    except OSError as exc:
        result = {'state': 'failed', 'error': 'disk_full' if getattr(exc, 'errno', None) == 28 else 'no_connection'}
    except Exception:
        result = {'state': 'failed', 'error': 'no_connection'}
    with _guard:
        _job.update(result, file='')


def start_download():
    with _guard:
        if _job['state'] == 'running':
            return
        _stop.clear()
        _job.update(state='running', done=0, total=sum(entry['size'] for entry in missing()), error='', file='')
    threading.Thread(target=_download, name='python-paket', daemon=True).start()


def cancel():
    _stop.set()


def _busy():
    with _guard:
        return _job['state'] == 'running'


def install_from(upload):
    if _busy():
        raise PythonPackError('busy', 'The package is being downloaded right now.')
    _stop.clear()
    try:
        archive = zipfile.ZipFile(upload)
    except (*ZIP_PROBLEMS, OSError):
        raise PythonPackError('not_a_pack', 'This file is not a Python package of the EEG Framework.')
    with archive:
        inside = {Path(name).name: name for name in archive.namelist() if not name.endswith('/')}
        lacking = [entry['name'] for entry in pack()['files'] if entry['name'] not in inside]
        if len(lacking) == len(pack()['files']):
            raise PythonPackError('not_a_pack', 'This file is not a Python package of the EEG Framework.')
        if lacking:
            raise PythonPackError('other_version', 'The package belongs to another version of the EEG Framework.',
                                  n=len(lacking))
        for entry in pack()['files']:
            try:
                with archive.open(inside[entry['name']]) as source:
                    _checked_copy(source, entry)
            except ZIP_PROBLEMS:
                raise PythonPackError('checksum', f"{entry['name']} is damaged.", name=entry['name'])
    with _guard:
        _job.update(state='idle', error='')
    _remove_packs(folder())


def notice():
    data = pack()
    lines = ['EEG Framework - Python-Paket / Python package', '',
             f"Python {data['python']} (Pyodide {data['pyodide']}, MPL-2.0, https://pyodide.org)", '',
             'Jede Bibliothek ist freie Software; ihre Lizenz liegt in der jeweiligen .whl-Datei (*.dist-info).',
             'Every library is free software; its licence is inside its .whl file (*.dist-info).', '']
    lines += [f"{entry['name']}\n  {entry['url']}\n  sha256 {entry['sha256']}" for entry in data['files']]
    return '\n'.join(lines) + '\n'


def export_file():
    if not installed():
        raise PythonPackError('not_installed', 'The Python package is not installed.')
    handle = tempfile.TemporaryFile()
    with zipfile.ZipFile(handle, 'w', zipfile.ZIP_STORED) as archive:
        for entry in pack()['files']:
            archive.write(folder() / entry['name'], entry['name'])
        archive.writestr('LIESMICH.txt', notice())
    handle.seek(0)
    return handle, f"EEG-Framework-Python-Paket-{pack()['number']}.zip"


def remove():
    if _busy():
        raise PythonPackError('busy', 'The package is being downloaded right now.')
    _remove_packs()
