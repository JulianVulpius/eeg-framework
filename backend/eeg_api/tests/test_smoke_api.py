import inspect
import io
import json
import os
import re
import shutil
import tempfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from eeg_api.models import (DeviceInstance, Event, EventGroupPageGroup, EventSubjectAssignment, Location,
                             MetaDataGroup, PresentationRun, Role, Session, SubjectProfile)
from eeg_api.services.snapshots import build_session_snapshot

from .api_routes import api_routes, send
from .fixtures import logged_in_client
from .test_auth import login, make_user

MAX_LISTED = 40
SECRET_FIRSTNAME = 'Vornamegeheim'
SECRET_LASTNAME = 'Nachnamegeheim'
SECRET_BIRTHDAY = date(1901, 2, 3)

EXTRA_READS = [
    '/api/export/sessions/?layout=wide',
    '/api/export/sessions/?layout=long',
    '/api/export/sessions/?layout=wide&preview=1',
    '/api/export/sessions/?layout=zip&preview=1',
    '/api/export/sessions/?layout=bids&preview=1',
    '/api/export/sessions/?layout=long&delimiter=comma&event={event}',
    '/api/analysis/study/?event={event}',
    '/api/analysis/biosignals/?event={event}',
    '/api/import/subjects/template/',
    '/api/import/answers/template/?event={event}',
    '/api/metadata/table-forms/?model=stimulus',
    '/api/metadata/table-forms/?model=subjectprofile',
    '/api/sessions/?event={event}',
    '/api/event-management/subject-assignments/?event={event}',
    '/api/take-home/overview/?event={event}',
]


NONSENSE_VALUES = ('undefined', '-1', '1.5', '99999999999999999999')
NONSENSE_IDS = ('undefined', '99999999999999999999')
APP = Path(__file__).resolve().parent.parent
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
        for file in sorted((APP / folder).glob('*.py')):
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


def first_id(response):
    data = getattr(response, 'data', None)
    if isinstance(data, dict):
        data = data.get('results')
    if isinstance(data, list) and data and isinstance(data[0], dict) and 'id' in data[0]:
        return data[0]['id']
    return None


def body_text(response):
    if getattr(response, 'streaming', False):
        content = b''.join(response.streaming_content)
    else:
        content = response.content or b''
    if isinstance(getattr(response, 'data', None), (dict, list)):
        content += json.dumps(response.data, default=str, ensure_ascii=False).encode('utf-8')
    return content.decode('utf-8', errors='replace')


class DemoDataCase(TestCase):

    @classmethod
    def setUpClass(cls):
        cls.media_root = tempfile.mkdtemp(prefix='eeg_smoke_media_')
        cls.work_root = tempfile.mkdtemp(prefix='eeg_smoke_work_')
        cls._settings = override_settings(
            MEDIA_ROOT=cls.media_root,
            ANALYSIS_CACHE_DIR=os.path.join(cls.work_root, 'cache'),
            EEG_LSL_INCOMING_DIR=os.path.join(cls.work_root, 'lsl'),
            EEG_BACKUP_DIR=os.path.join(cls.work_root, 'backups'),
            EMAIL_FILE_PATH=os.path.join(cls.work_root, 'outbox'),
        )
        cls._settings.enable()
        try:
            super().setUpClass()
            cls.routes = api_routes()
        except Exception:
            cls._settings.disable()
            shutil.rmtree(cls.media_root, ignore_errors=True)
            shutil.rmtree(cls.work_root, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._settings.disable()
            shutil.rmtree(cls.media_root, ignore_errors=True)
            shutil.rmtree(cls.work_root, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        out = io.StringIO()
        try:
            call_command('demo_data', stdout=out, stderr=out)
        except Exception as exc:
            raise AssertionError(f'Die Demo-Daten (demo_data.bat / manage.py demo_data) lassen sich nicht mehr '
                                 f'anlegen: {type(exc).__name__}: {exc}\n{out.getvalue()[-2000:]}') from exc
        cls.event = Event.objects.get(name='Emotionsstudie 2026')
        phase = EventGroupPageGroup.objects.filter(event_group__event=cls.event).order_by('event_group__name', 'order').first()
        secret = SubjectProfile.objects.create(identifier='P-SAFE', firstname=SECRET_FIRSTNAME,
                                               lastname=SECRET_LASTNAME, birthday=SECRET_BIRTHDAY, gender='F')
        EventSubjectAssignment.objects.create(event=cls.event, subject=secret, group=phase.event_group)
        session = Session.objects.create(subject=secret, phase=phase, start_datetime=timezone.now() - timedelta(days=1))
        session.snapshot = build_session_snapshot(session)
        session.save(update_fields=['snapshot'])

    def reads(self):
        client = logged_in_client()
        first = {}
        reads = []
        for route in self.routes:
            if 'get' not in route.methods or route.detail:
                continue
            reads.append((route.label('get'), route.path))
            if route.basename and route.basename not in first:
                try:
                    first[route.basename] = first_id(send(client, 'get', route.path))
                except Exception:
                    first[route.basename] = None
        for route in self.routes:
            if 'get' in route.methods and route.detail and first.get(route.basename) is not None:
                reads.append((route.label('get'), route.url(pk=first[route.basename])))
        reads += [(f'GET {path}', path.format(event=self.event.id)) for path in EXTRA_READS]
        return reads


class DemoDataSmokeTests(DemoDataCase):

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
        self.assertEqual(problems, [], 'Diese Adressen stürzen mit den Demo-Daten ab (Serverfehler):\n'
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
        client = logged_in_client()
        first = self.first_ids(client)
        sensible = self.sensible_body_values()
        problems, checked = [], 0
        for route in self.routes:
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
        self.assertGreater(checked, 200, 'Die Felder der Schreib-Anfragen wurden nicht gefunden (BODY_PATTERNS)')
        self.assertEqual(problems, [], 'Unsinn im Inhalt einer Schreib-Anfrage bringt den Server zum Absturz (statt '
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
