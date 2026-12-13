import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def suite(areas=()):
    loader = unittest.TestLoader()
    if not areas:
        return loader.discover(str(HERE), pattern='test_*.py', top_level_dir=str(HERE.parent))
    unknown = [area for area in areas if not (HERE / f'test_{area}.py').is_file()]
    if unknown:
        known = sorted(path.stem[5:] for path in HERE.glob('test_*.py'))
        sys.exit(f'Unbekannt: {", ".join(unknown)}. Bereiche: {", ".join(known)}')
    sys.path.insert(0, str(HERE.parent))
    return loader.loadTestsFromNames([f'{HERE.name}.test_{area}' for area in areas])


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
        sys.stderr.reconfigure(errors='replace')
    result = unittest.TextTestRunner(verbosity=2).run(suite(sys.argv[1:]))
    sys.exit(0 if result.wasSuccessful() else 1)
