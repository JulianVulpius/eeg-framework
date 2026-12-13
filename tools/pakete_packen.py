import json
import platform
import re
import sys
import zipfile
from datetime import datetime
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = [ROOT / 'backend' / 'requirements.txt', ROOT / 'backend' / 'requirements-test.txt']
TARGET = ROOT / 'test-results' / 'backend-pakete.zip'
COMPILED = ('.pyd', '.dll', '.so', '.dylib')
NAME = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)')


def requirement_names():
    names = {}
    for needed, path in zip((True, False), REQUIREMENTS):
        if not path.exists():
            continue
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.split('#', 1)[0].strip()
            match = NAME.match(line)
            if line and not line.startswith('-') and match and match.group(1) not in names:
                names[match.group(1)] = needed
    return names


def package_files(dist):
    for entry in dist.files or []:
        name = str(entry).replace('\\', '/')
        if name.startswith('../') or '__pycache__' in name or name.endswith('.pyc'):
            continue
        path = Path(dist.locate_file(entry))
        if path.is_file():
            yield path, name


def main():
    packed, skipped, missing = [], [], []
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    temporary = TARGET.with_suffix('.tmp')
    with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, needed in requirement_names().items():
            try:
                dist = metadata.distribution(name)
            except metadata.PackageNotFoundError:
                missing.append(name if needed else f'{name} (optional)')
                continue
            files = list(package_files(dist))
            compiled = sorted({path.suffix for path, _ in files if path.suffix.lower() in COMPILED})
            if compiled:
                skipped.append({'name': dist.metadata['Name'], 'version': dist.version,
                                'reason': f'compiled parts ({", ".join(compiled)}) - only for this operating system'})
                continue
            for path, arcname in files:
                archive.write(path, arcname)
            packed.append({'name': dist.metadata['Name'], 'version': dist.version, 'files': len(files)})
        archive.writestr('paket-liste.json', json.dumps({
            'created': datetime.now().isoformat(timespec='seconds'),
            'python': platform.python_version(), 'system': platform.platform(),
            'packed': packed, 'not_packed': skipped, 'not_installed': missing,
        }, indent=2, ensure_ascii=False))
    temporary.replace(TARGET)
    print(f'Gepackt: {TARGET.relative_to(ROOT)}  ({TARGET.stat().st_size / 1024 / 1024:.1f} MB, Python '
          f'{platform.python_version()})')
    for item in packed:
        print(f'  + {item["name"]} {item["version"]} ({item["files"]} Dateien)')
    for item in skipped:
        print(f'  - {item["name"]} {item["version"]}: nicht gepackt ({item["reason"]})')
    for name in missing:
        print(f'  ! {name}: nicht installiert')
    return 1 if any(not name.endswith('(optional)') for name in missing) else 0


if __name__ == '__main__':
    sys.exit(main())
