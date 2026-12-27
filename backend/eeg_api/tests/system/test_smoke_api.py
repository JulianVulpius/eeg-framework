import inspect
import io
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

from django.core.management import call_command

from eeg_api.models import (
    DeviceInstance, Event, Location, MetaDataGroup, PresentationRun, Role, Session, SubjectProfile,
)
from eeg_api.tests.api_routes import send
from eeg_api.tests.fixture_studies import SECRET_BIRTHDAY, SECRET_FIRSTNAME, SECRET_LASTNAME, DemoDataCase, first_id
from eeg_api.tests.fixtures import PortableAlias, logged_in_client, login, make_user

MAX_LISTED = 40
NONSENSE_VALUES = ('undefined', '-1', '1.5', '99999999999999999999')
NONSENSE_IDS = ('undefined', '99999999999999999999')
APP = Path(__file__).resolve().parents[2]
PARAMETER_PATTERNS = (
    re.compile(r"""\b(?:query_params|params|options)\s*(?:\.get\(\s*|\[\s*)['"]([A-Za-z_]\w*)['"]"""),
    re.compile(r"""\b(?:id_param|parse_id)\(\s*[\w.]+\s*,\s*['"]([A-Za-z_]\w*)['"]"""),
    re.compile(r"""['"]([A-Za-z_]\w*)['"]\s*:\s*['"]\w*_id['"]"""),
)
IGNORED_PARAMETERS = {'format'}
NONSENSE_BODY_VALUES = ('undefined', ['x'], {'x': 1}, '99999999999999999999')
BODY_PATTERNS = (
    re.compile(r"""\bdata\.get\(\s*['"]([A-Za-z_]\w*)['"]"""),
    re.compile(r"""\bdata\[\s*['"]([A-Za-z_]\w*)['"]\s*\]"""),
    re.compile(r"""\bbody_ids?\(\s*[\w.]+\s*,\s*['"]([A-Za-z_]\w*)['"]"""),
    re.compile(r"""['"]([A-Za-z_]\w*)['"]\s+in\s+(?:request\.)?data\b"""),
)
SKIPPED_WRITES = {'/api/auth/logout/'}


def address_parameters():
    names = set()
    for folder in ('views', 'services'):
        for file in sorted((APP / folder).rglob('*.py')):
            source = file.read_text(encoding='utf-8')
            for pattern in PARAMETER_PATTERNS:
                names.update(pattern.findall(source))
    return sorted(names - IGNORED_PARAMETERS)


def body_fields(cls):
    names = set()
    for klass in getattr(cls, '__mro__', ()):
        if not klass.__module__.startswith('eeg_api.'):
            continue
        try:
            source = inspect.getsource(klass)
        except (OSError, TypeError):
            continue
        for pattern in BODY_PATTERNS:
            names.update(pattern.findall(source))
    return sorted(names)


def refused_parameters(response, candidates):
    data = getattr(response, 'data', None)
    if not isinstance(data, dict):
        return []
    named = [data.get('parameter')] + list(data.keys())
    return [name for name in named if name in candidates]


def listing(problems):
    shown = '\n'.join(f'  - {p}' for p in problems[:MAX_LISTED])
    return shown + (f'\n  ... und {len(problems) - MAX_LISTED} weitere' if len(problems) > MAX_LISTED else '')


def body_text(response):
    if getattr(response, 'streaming', False):
        content = b''.join(response.streaming_content)
    else:
        content = response.content or b''
    if isinstance(getattr(response, 'data', None), (dict, list)):
        content += json.dumps(response.data, default=str, ensure_ascii=False).encode('utf-8')
    return content.decode('utf-8', errors='replace')


class DemoDataSmokeTests(PortableAlias, DemoDataCase):

    def test_no_address_answers_with_a_server_error(self):
        client = logged_in_client()
        problems = []
        for label, path in self.reads():
            try:
                response = send(client, 'get', path)
            except Exception as exc:
                problems.append(f'{path}  ({label}) -> Programmfehler {type(exc).__name__}: {exc}')
                continue
            if response.status_code >= 500:
                problems.append(f'{path}  ({label}) -> HTTP {response.status_code}')
        self.assertEqual(problems, [], 'Diese Adressen stürzen mit den Demodaten ab (Serverfehler):\n'
                         + listing(problems) + '\nDie Seite dazu würde in der App einen Fehler zeigen. Ansicht/Serializer '
                           'der genannten Adresse prüfen (letzte Änderung rückgängig machen?).')

    def test_analysts_never_see_names_or_birthdays(self):
        client = login(make_user('smoke-analyst', ['analyst']))
        secrets = [SECRET_FIRSTNAME, SECRET_LASTNAME, SECRET_BIRTHDAY.isoformat(), SECRET_BIRTHDAY.strftime('%d.%m.%Y')]
        secrets += [s.birthday.isoformat() for s in SubjectProfile.objects.exclude(birthday=None)]
        leaks = []
        for label, path in self.reads():
            try:
                response = send(client, 'get', path)
            except Exception as exc:
                leaks.append(f'{path}  ({label}) -> Programmfehler {type(exc).__name__}: {exc}')
                continue
            if response.status_code >= 400:
                continue
            text = body_text(response)
            found = sorted({s for s in secrets if s in text})
            if found:
                leaks.append(f'{path}  ({label}) enthält {found}')
        self.assertEqual(leaks, [], 'Personenbezogene Daten für eine Rolle ohne das Recht "personal_data":\n'
                         + listing(leaks) + '\nNamen und Geburtsdatum dürfen nur mit diesem Recht erscheinen '
                           '(serializers/subject.py: PERSONAL_FIELDS; docs/datenschutz.md).')

    def _crash(self, client, path):
        try:
            response = send(client, 'get', path)
        except Exception as exc:
            return None, f'Programmfehler {type(exc).__name__}: {str(exc)[:200]}'
        if response.status_code >= 500:
            return response, f'HTTP {response.status_code}'
        return response, None

    def test_nonsense_in_the_address_never_crashes_the_server(self):
        client = logged_in_client()
        names = address_parameters()
        self.assertTrue({'event', 'subject', 'session', 'content_type'} <= set(names),
                        f'Die Filter der Ansichten wurden nicht gefunden: {names}')
        problems = []
        for label, path in self.reads():
            base, _, query = path.partition('?')
            given = dict(parse_qsl(query, keep_blank_values=True))

            def address(extra):
                return f"{base}?{urlencode({**given, **extra})}"

            for value in NONSENSE_VALUES:
                free = [name for name in names if name not in given]
                for _round in range(len(free) + 1):
                    response, crash = self._crash(client, address({name: value for name in free}))
                    if crash:
                        culprits = [name for name in free if self._crash(client, address({name: value}))[1]]
                        cause = ', '.join(f'{name}={value}' for name in culprits) or f'mehreren Angaben = {value}'
                        problems.append(f'{base}  [{label}] -> {crash}  - ausgelöst von {cause}')
                        break
                    if response.status_code != 400:
                        break
                    refused = refused_parameters(response, free)
                    if not refused:
                        if value == NONSENSE_VALUES[0]:
                            for name in free:
                                crash = self._crash(client, address({name: value}))[1]
                                if crash:
                                    problems.append(f'{base}  [{label}] -> {crash}  - ausgelöst von {name}={value}')
                        break
                    free = [name for name in free if name not in refused]
        for route in self.routes:
            if 'get' in route.methods and route.detail:
                for value in NONSENSE_IDS:
                    crash = self._crash(client, route.url(pk=value))[1]
                    if crash:
                        problems.append(f'{route.url(pk=value)}  [{route.label("get")}] -> {crash}')
        self.assertEqual(problems, [], 'Unsinn in der Adresse bringt den Server zum Absturz (statt einer Meldung):\n'
                         + listing(problems) + '\nSo eine Adresse entsteht, wenn eine Seite ohne ihre Angaben geöffnet '
                           'wird (z. B. ?event=undefined). Zahlen aus der Adresse mit eeg_api/query_params.py prüfen '
                           '(id_param / filter_by_ids): dann antwortet der Server mit 400 und einer Meldung.')

    def first_ids(self, client):
        first = {}
        for route in self.routes:
            if 'get' in route.methods and not route.detail and route.basename and route.basename not in first:
                try:
                    first[route.basename] = first_id(send(client, 'get', route.path))
                except Exception:
                    first[route.basename] = None
        return first

    def sensible_body_values(self):
        from django.contrib.auth import get_user_model
        from django.contrib.contenttypes.models import ContentType
        session = Session.objects.filter(phase__event_group__event=self.event).order_by('id').first()
        values = {
            'session': session.id, 'event': self.event.id, 'subject': session.subject_id, 'phase': session.phase_id,
            'group': session.phase.event_group_id, 'event_group': session.phase.event_group_id,
            'event_group_id': session.phase.event_group_id,
            'content_type': ContentType.objects.get_for_model(Session).id, 'object_id': session.id,
            'object_ids': [session.id], 'user': get_user_model().objects.order_by('id').values_list('id', flat=True).first(),
            'location': Location.objects.values_list('id', flat=True).first(),
            'group_id': MetaDataGroup.objects.values_list('id', flat=True).first(),
            'device_instance': DeviceInstance.objects.values_list('id', flat=True).first(),
            'run_id': PresentationRun.objects.values_list('id', flat=True).first(),
            'role': Role.objects.filter(is_admin=False).values_list('id', flat=True).first(),
            'order': [], 'values': [], 'events': [], 'rules': [], 'samples': [],
            'mode': 'link', 'match_type': 'AND',
        }
        return {name: value for name, value in values.items() if value is not None}

    def _write_crash(self, client, method, path, body):
        try:
            response = send(client, method, path, body)
        except Exception as exc:
            return f'Programmfehler {type(exc).__name__}: {str(exc)[:160]}'
        return f'HTTP {response.status_code}' if response.status_code >= 500 else None

    def test_nonsense_in_write_requests_never_crashes_the_server(self):
        first = self.first_ids(logged_in_client())
        sensible = self.sensible_body_values()
        problems, checked = [], 0
        for route in self.routes:
            client = logged_in_client()
            fields = body_fields(route.cls)
            if not fields or route.path in SKIPPED_WRITES or (route.detail and first.get(route.basename) is None):
                continue
            path = route.url(pk=first[route.basename]) if route.detail else route.path
            for method in ('post', 'put', 'patch'):
                if method not in route.methods:
                    continue
                for field in fields:
                    others = {name: sensible[name] for name in fields if name != field and name in sensible}
                    for value in NONSENSE_BODY_VALUES:
                        crash = None
                        for body in ({field: value}, {**others, field: value}):
                            checked += 1
                            crash = self._write_crash(client, method, path, body)
                            if crash:
                                problems.append(f'{method.upper()} {path}  [{route.name}] {field}={value!r} -> {crash}')
                                break
                        if crash:
                            break
        self.assertGreater(checked, 200, 'Die Felder der Schreibanfragen wurden nicht gefunden (BODY_PATTERNS)')
        self.assertEqual(problems, [], 'Unsinn im Inhalt einer Schreibanfrage bringt den Server zum Absturz (statt '
                         'einer Meldung):\n' + listing(problems) + '\nSo ein Inhalt entsteht, wenn eine Seite etwas '
                         'Falsches schickt (z. B. "undefined" statt einer Zahl). Zahlen aus dem Inhalt mit '
                         'eeg_api/query_params.py prüfen (body_id / body_ids), Texte mit str(...): dann antwortet der '
                         'Server mit 400 und einer Meldung.')

    def test_demo_data_can_be_deleted_again(self):
        out = io.StringIO()
        call_command('demo_data', '--delete', stdout=out, stderr=out)
        self.assertFalse(Event.objects.filter(name='Emotionsstudie 2026').exists(), out.getvalue())
        self.assertFalse(SubjectProfile.objects.filter(identifier__in=['P-001', 'P-008']).exists())
        self.assertTrue(SubjectProfile.objects.filter(identifier='P-SAFE').exists(),
                        'demo_data --delete hat einen Probanden gelöscht, der nicht zur Demo gehört!')
