import io
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError

from eeg_api.models import Event
from eeg_api.services.coded_error import CodedError

DEMO_ARGUMENTS = {'create': [], 'reset': ['--reset'], 'delete': ['--delete']}


class SupportError(CodedError):
    pass


def tools_dir():
    return Path(settings.BASE_DIR).parent / 'tools'


def help_package_module(folder=None):
    folder = Path(folder) if folder else tools_dir()
    if not (folder / 'hilfepaket.py').is_file():
        raise SupportError('NO_TOOL', 'tools/hilfepaket.py is missing in this copy.')
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
    import hilfepaket
    return hilfepaket


def build_help_package(target=None, module=None):
    module = module or help_package_module()
    folder = Path(target) if target else Path(tempfile.mkdtemp(prefix='eeg-hilfepaket-'))
    return module.build(target=folder, out=lambda text: None)


def demo_state():
    from eeg_api.management.commands.demo_data import EVENT_NAME
    return {'exists': Event.objects.filter(name=EVENT_NAME).exists(), 'name': EVENT_NAME}


def demo_action(action):
    if action not in DEMO_ARGUMENTS:
        raise SupportError('UNKNOWN_ACTION', 'action must be create, reset or delete.')
    if action == 'create' and demo_state()['exists']:
        raise SupportError('DEMO_EXISTS', 'The demo study exists already.')
    said = io.StringIO()
    try:
        call_command('demo_data', *DEMO_ARGUMENTS[action], stdout=said, stderr=said)
    except CommandError as exc:
        raise SupportError('DEMO_FAILED', str(exc) or 'DEMO_FAILED') from exc
    return said.getvalue().strip()
