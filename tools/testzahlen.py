import os
import json
import re
import sys
from pathlib import Path

ROOT = Path(os.environ.get('EEG_CHECK_ROOT') or Path(__file__).resolve().parent.parent).resolve()
TESTS_MD = ROOT / 'docs' / 'TESTS.md'
MARKER = re.compile(r'<!--n:([a-z_]+)-->(\d+)<!--/n-->')
COMMAND = r'python tools\testzahlen.py --schreiben'


def _count(paths, pattern):
    regex = re.compile(pattern, re.M)
    return sum(len(regex.findall(path.read_text(encoding='utf-8', errors='replace'))) for path in paths)


def _probes(tools):
    code, listed = tools / 'sabotage.py', tools / 'sabotage_proben.json'
    written = len(re.findall(r'^    Probe\(', code.read_text(encoding='utf-8'), re.M)) if code.is_file() else 0
    return written + (len(json.loads(listed.read_text(encoding='utf-8'))) if listed.is_file() else 0)


def counts(root=ROOT):
    root = Path(root)
    backend = sorted((root / 'backend' / 'eeg_api' / 'tests').rglob('test_*.py'))
    unit = root / 'frontend' / 'tests' / 'unit'
    safety = sorted((unit / 'safety').glob('*.test.js'))
    logic = sorted(set(unit.rglob('*.test.js')) - set(safety))
    clicks = sorted((root / 'frontend' / 'e2e').glob('*.spec.js'))
    engine = sorted((root / 'engine' / 'tests').glob('test_*.py'))
    tools = [root / 'tools' / 'project_checks.py', *sorted((root / 'tools' / 'werkzeugtests').glob('test_*.py'))]
    python_test = r'^\s+(?:async )?def test_\w+\('
    js_test = r'^\s*(?:it|test)\(\s*[\'"`]'
    return {
        'backend_dateien': len(backend),
        'backend_tests': _count(backend, python_test),
        'sicherheitsnetz_tests': _count([path for path in backend if path.name == 'test_safety_net.py'], python_test),
        'rauchtest_tests': _count([path for path in backend if path.name == 'test_smoke_api.py'], python_test),
        'logik_dateien': len(logic),
        'logik_tests': _count(logic, js_test),
        'sicherheit_dateien': len(safety),
        'sicherheit_tests': _count(safety, js_test),
        'klick_dateien': len(clicks),
        'klick_tests': _count(clicks, js_test),
        'engine_dateien': len(engine),
        'engine_tests': _count(engine, python_test),
        'projekt_dateien': len([path for path in tools if path.is_file()]),
        'projekt_tests': _count([path for path in tools if path.is_file()], python_test),
        'proben': _probes(root / 'tools'),
    }


def stale(text, numbers):
    found = []
    for match in MARKER.finditer(text):
        name, written = match.group(1), int(match.group(2))
        if numbers.get(name) != written:
            found.append((name, written, numbers.get(name)))
    return found


def write(text, numbers):
    return MARKER.sub(lambda m: f'<!--n:{m.group(1)}-->{numbers.get(m.group(1), m.group(2))}<!--/n-->', text)


def main(argv):
    numbers = counts()
    text = TESTS_MD.read_bytes().decode('utf-8')
    for name, value in numbers.items():
        print(f'  {name:20} {value}')
    problems = stale(text, numbers)
    if '--schreiben' in argv:
        if problems:
            TESTS_MD.write_bytes(write(text, numbers).encode('utf-8'))
            print(f'docs/TESTS.md: {len(problems)} Zahl(en) aktualisiert.')
        else:
            print('docs/TESTS.md ist aktuell.')
        return 0
    if problems:
        for name, written, counted in problems:
            print(f'  veraltet: {name} steht mit {written} in docs/TESTS.md, gezählt: {counted}')
        print(f'Aktualisieren: {COMMAND}')
        return 1
    print('docs/TESTS.md ist aktuell.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
