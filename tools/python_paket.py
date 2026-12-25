import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / 'backend' / 'eeg_api' / 'resources' / 'python_pack.json'
LIBRARIES = ('numpy', 'scipy', 'pandas', 'matplotlib', 'scikit-learn', 'statsmodels', 'pywavelets', 'mne', 'neurokit2')
IMPORT_NAMES = {'scikit-learn': 'sklearn', 'pywavelets': 'pywt'}
CORE = ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip')
FROM_PYPI = {
    'mne': ('1.13.2', ['decorator', 'jinja2', 'lazy-loader', 'matplotlib', 'numpy', 'packaging', 'pooch', 'scipy', 'tqdm']),
    'neurokit2': ('0.3.0', ['matplotlib', 'numpy', 'pandas', 'pywavelets', 'requests', 'scikit-learn', 'scipy', 'setuptools']),
    'pooch': ('1.9.0', ['platformdirs', 'packaging', 'requests']),
    'platformdirs': ('4.16.0', []),
}
CDN = 'https://cdn.jsdelivr.net/pyodide/v{version}/full/'


def normal(name):
    return name.lower().replace('_', '-')


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def from_pypi(name, version):
    with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{version}/json', timeout=60) as answer:
        data = json.load(answer)
    wheel = next(entry for entry in data['urls'] if entry['filename'].endswith('-py3-none-any.whl'))
    return {'name': wheel['filename'], 'url': wheel['url'], 'size': wheel['size'], 'sha256': wheel['digests']['sha256']}


def closure(packages, names):
    found, waiting = [], [normal(name) for name in names]
    while waiting:
        name = waiting.pop(0)
        if name in found:
            continue
        found.append(name)
        waiting += [normal(part) for part in packages[name].get('depends', [])]
    return sorted(found)


def build(folder, number):
    lock = json.loads((folder / 'pyodide-lock.json').read_text(encoding='utf-8'))
    version = json.loads((folder / 'package.json').read_text(encoding='utf-8'))['version']
    cdn = CDN.format(version=version)
    packages = lock['packages']
    files = {}
    for name, (wanted, depends) in FROM_PYPI.items():
        entry = from_pypi(name, wanted)
        files[entry['name']] = entry
        packages[name] = {'depends': depends, 'file_name': entry['name'], 'imports': [name], 'install_dir': 'site',
                          'name': name, 'package_type': 'package', 'sha256': entry['sha256'], 'tool': {},
                          'unvendored_tests': False, 'version': wanted}
    needed = closure(packages, LIBRARIES)
    for name in CORE + tuple(packages[key]['file_name'] for key in needed):
        if name not in files:
            files[name] = {'name': name, 'url': cdn + name, 'size': (folder / name).stat().st_size,
                           'sha256': sha256(folder / name)}
            expected = next((packages[key]['sha256'] for key in needed if packages[key]['file_name'] == name), None)
            if expected and expected != files[name]['sha256']:
                raise SystemExit(f'{name}: the checksum differs from the lock file')
    order = [name for name in CORE] + sorted(name for name in files if name not in CORE)
    return {
        'number': number, 'pyodide': version, 'python': lock['info']['python'],
        'libraries': [{'name': name, 'import': IMPORT_NAMES.get(name, name), 'version': packages[name]['version'],
                       'files': sorted(packages[key]['file_name'] for key in closure(packages, [name]))}
                      for name in LIBRARIES],
        'core': list(CORE), 'files': [files[name] for name in order],
        'lock': {**lock, 'packages': {name: packages[name] for name in needed}},
    }


def main():
    parser = argparse.ArgumentParser(
        description='Schreibt die Liste des Python-Pakets für Add-ons (Dateien, Prüfsummen, Versionen).'
    )
    parser.add_argument('ordner', type=Path, help='entpacktes Pyodide-Archiv (pyodide-<Version>.tar.bz2 von GitHub)')
    parser.add_argument('--nummer', type=int, required=True, help='Nummer des Pakets, bei jeder Änderung eins höher')
    options = parser.parse_args()
    pack = build(options.ordner, options.nummer)
    TARGET.write_text(json.dumps(pack, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    total = sum(entry['size'] for entry in pack['files'])
    print(f"{TARGET.relative_to(ROOT)}: {len(pack['files'])} Dateien, {total / 1e6:.1f} MB, Python {pack['python']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
