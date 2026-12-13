import importlib.metadata
import re
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
PIP_HINT = ('Im Ordner engine ausführen:  venv\\Scripts\\python.exe -m pip install -r requirements.txt  '
            '(oder setup.bat erneut starten).')


class RequirementTests(unittest.TestCase):

    def test_installed_packages_match_requirements(self):
        problems = []
        for raw in (ENGINE / 'requirements.txt').read_text(encoding='utf-8').splitlines():
            line = raw.split('#', 1)[0].strip()
            match = re.match(r'^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*==\s*([\w.+\-]+)$', line)
            if not match:
                continue
            name, wanted = match.groups()
            try:
                installed = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                problems.append(f'{name} {wanted}: nicht installiert')
                continue
            if installed != wanted:
                problems.append(f'{name}: installiert {installed}, verlangt {wanted}')
        self.assertEqual(problems, [], 'Die Pakete der Engine passen nicht zu engine/requirements.txt:\n'
                         + '\n'.join(f'  - {p}' for p in problems) + '\n' + PIP_HINT)


if __name__ == '__main__':
    unittest.main()
