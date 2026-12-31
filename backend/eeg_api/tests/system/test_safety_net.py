import importlib.util
import io
import json
import os
import pkgutil
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.template.loader import get_template
from django.test import SimpleTestCase, TestCase
from rest_framework.authentication import SessionAuthentication
from rest_framework.test import APIClient
from rest_framework.views import APIView

from eeg_api import permission_check as check, permissions as perm
from eeg_api.management.commands import backup_data, restore_backup
from eeg_api.models import Role, SubjectProfile
from eeg_api.tests.api_routes import MISSING_PK, WRITE_METHODS, api_routes, error_code, send
from eeg_api.tests.fixtures import login, make_user

BACKEND = Path(settings.BASE_DIR)
GOLDEN = Path(__file__).resolve().parents[1] / 'golden'
MAX_LISTED = 40
ADMIN_AREAS = {'users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre'}
PUBLIC_VIEWS = {'StateView': {'get'}, 'SetupView': {'post'}, 'LoginView': {'post'}, 'LoginCodeView': {'post', 'delete'},
                'SsoView': {'get'}, 'JoinView': {'post'}, 'EnrolView': {'post'}, 'EnrolStatusView': {'post'}}
DEFAULT_ROLES = {
    'admin': {'is_admin': True, 'permissions': {}},
    'study_lead': {'is_admin': False, 'permissions': {
        'studies': 'delete', 'sessions': 'delete', 'reports': 'view', 'export': 'view', 'subjects': 'delete',
        'stimuli': 'delete', 'triggers': 'delete', 'metadata': 'delete', 'masterdata': 'edit', 'categories': 'edit',
        'personal_data': 'edit', 'guides': 'edit', 'analyses': 'edit', 'addons': 'delete', 'biosignals': 'delete',
        'import': 'edit'}},
    'experimenter': {'is_admin': False, 'permissions': {
        'studies': 'view', 'sessions': 'edit', 'reports': 'view', 'subjects': 'edit', 'stimuli': 'view',
        'triggers': 'view', 'metadata': 'view', 'masterdata': 'view', 'categories': 'view', 'personal_data': 'edit',
        'analyses': 'edit', 'addons': 'view', 'biosignals': 'edit', 'import': 'edit'}},
    'analyst': {'is_admin': False, 'permissions': {
        'studies': 'view', 'reports': 'view', 'export': 'view', 'subjects': 'view', 'stimuli': 'view',
        'triggers': 'view', 'metadata': 'view', 'masterdata': 'view', 'categories': 'view', 'analyses': 'edit',
        'addons': 'view'}},
}
PIP_HINT = ('In the folder backend run:  venv\\Scripts\\python.exe -m pip install -r requirements.txt  '
            '(or start setup.bat again).')


def listing(problems):
    shown = '\n'.join(f'  - {p}' for p in problems[:MAX_LISTED])
    more = f'\n  ... and {len(problems) - MAX_LISTED} more' if len(problems) > MAX_LISTED else ''
    return shown + more


def violations(client, routes, expect, skip=lambda route, method: False):
    found = []
    for route in routes:
        for method in route.methods:
            if skip(route, method):
                continue
            try:
                response = send(client, method, route.path)
            except Exception as exc:
                found.append(f'{route.label(method)} -> Programmfehler {type(exc).__name__}: {exc}')
                continue
            if not expect(response):
                found.append(f'{route.label(method)} -> HTTP {response.status_code} {error_code(response) or ""}'.rstrip())
    return found


def own_account_or_public(route, method):
    return (route.flag('public') or route.flag('auth_endpoint') or route.flag('tutorial_endpoint')
            or route.flag('own_work_endpoint'))


def static_area(route):
    area = getattr(route.cls, 'permission_area', None)
    if isinstance(area, str):
        return area
    if isinstance(area, property):
        return None
    config = check.BASENAME_AREAS.get(route.basename)
    return config['area'] if config else None


class CodeHealthTests(TestCase):

    def test_every_module_can_be_imported(self):
        problems = []
        for package_name in ('core', 'eeg_api'):
            package = importlib.import_module(package_name)
            for info in pkgutil.walk_packages(package.__path__, prefix=f'{package_name}.', onerror=lambda name: None):
                if info.name.startswith('eeg_api.tests'):
                    continue
                try:
                    importlib.import_module(info.name)
                except Exception as exc:
                    problems.append(f'{info.name}: {type(exc).__name__}: {exc}')
        spec = importlib.util.spec_from_file_location('eeg_serve_script', BACKEND / 'serve.py')
        try:
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
        except Exception as exc:
            problems.append(f'serve.py: {type(exc).__name__}: {exc}')
        self.assertEqual(problems, [], 'These Python files cannot be loaded (typing error, missing import?):\n'
                         + listing(problems) + '\nCheck the named file and line; if a package is missing: ' + PIP_HINT)

    def test_system_check_has_no_errors(self):
        out = io.StringIO()
        try:
            call_command('check', stdout=out, stderr=out)
        except Exception as exc:
            self.fail(f'The system check of Django reports errors:\n{exc}\n{out.getvalue()}')

    def test_no_model_change_without_migration(self):
        out = io.StringIO()
        try:
            call_command('makemigrations', '--check', '--dry-run', stdout=out, stderr=out, verbosity=1)
        except SystemExit:
            self.fail(f'A model (eeg_api/models) was changed, but there is no migration for it:\n{out.getvalue()}\nIn the '
                      'folder backend run  venv\\Scripts\\python.exe manage.py makemigrations  and hand in the new file in '
                      'eeg_api/migrations, too - or take back the change of the model.')

    def test_migrations_form_one_line(self):
        loader = MigrationLoader(connection, ignore_no_migrations=True)
        conflicts = loader.detect_conflicts()
        self.assertEqual(conflicts, {}, f'Migrations with the same predecessor (conflict): {conflicts}. Rename/adapt one of '
                                        'them or use  manage.py makemigrations --merge .')
        numbers = [name[:4] for app, name in loader.disk_migrations if app == 'eeg_api']
        doubled = sorted({n for n in numbers if numbers.count(n) > 1})
        self.assertEqual(doubled, [], f'Migrationsnummern doppelt vergeben: {doubled}')


class AccessRuleTests(TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.routes = api_routes()

    def test_addresses_are_found(self):
        names = {route.name for route in self.routes}
        for expected in ('SessionViewSet', 'UserViewSet', 'LoginView', 'SessionExportView', 'TutorialView'):
            self.assertIn(expected, names, 'The address list of the tests is incomplete (check api_routes.py).')
        self.assertGreater(len(self.routes), 100)

    def test_only_the_login_addresses_work_without_login(self):
        def allowed(route, method):
            return method in PUBLIC_VIEWS.get(route.name, set())
        found = violations(APIClient(), self.routes,
                           lambda r: r.status_code == 401 and error_code(r) == 'NOT_AUTHENTICATED', skip=allowed)
        self.assertEqual(found, [], 'These addresses answer WITHOUT a login (expected: 401):\n' + listing(found)
                         + '\nEvery address of the API needs a login. Only the login state, the first administrator, the '
                           'login and the invitation are open (PUBLIC_VIEWS in test_safety_net.py).')

    def test_list_of_public_views_is_unchanged(self):
        public = {route.name for route in self.routes if route.flag('public')}
        self.assertEqual(public, set(PUBLIC_VIEWS),
                         'The list of addresses without a login has changed. Newly open: '
                         f'{sorted(public - set(PUBLIC_VIEWS))}, no longer open: {sorted(set(PUBLIC_VIEWS) - public)}. If '
                         'this is really wanted, adapt PUBLIC_VIEWS in test_safety_net.py and write the reason into '
                         'docs/privacy.md.')

    def test_every_view_checks_login_and_rights(self):
        problems = []
        for route in self.routes:
            cls = route.cls
            if cls is None:
                problems.append(f'{route.path}: no DRF view (login and rights are not checked)')
                continue
            if check.AreaPermission not in list(cls.permission_classes):
                problems.append(f'{route.path} [{cls.__name__}]: permission_classes = {cls.permission_classes}')
            if route.name not in PUBLIC_VIEWS and SessionAuthentication not in list(cls.authentication_classes):
                problems.append(f'{route.path} [{cls.__name__}]: authentication_classes without SessionAuthentication')
            for hook in ('get_permissions', 'check_permissions', 'initial'):
                if getattr(cls, hook) is not getattr(APIView, hook) and hook in _own_methods(cls):
                    problems.append(f'{route.path} [{cls.__name__}]: overrides {hook}() - please check')
        self.assertEqual(problems, [], 'These views go around the rights check (AreaPermission):\n'
                         + listing(problems) + '\nRemove the line permission_classes / authentication_classes; rights are '
                                               'given through permission_area or BASENAME_AREAS '
                                               '(eeg_api/permission_check.py).')

    def test_every_router_address_has_an_area(self):
        from eeg_api.urls import router
        registered = {basename for _prefix, _viewset, basename in router.registry}
        missing = sorted(b for _p, viewset, b in router.registry
                         if b not in check.BASENAME_AREAS and not isinstance(getattr(viewset, 'permission_area', None), str))
        self.assertEqual(missing, [], f'These router addresses have no area in BASENAME_AREAS: {missing}. Add an entry in '
                                      f'eeg_api/permission_check.py (for example {{"area": "studies"}}).')
        stale = sorted(set(check.BASENAME_AREAS) - registered)
        self.assertEqual(stale, [], f'BASENAME_AREAS names addresses that do not exist (any more): {stale} (renamed? Then '
                                    'rename them in eeg_api/permission_check.py, too).')
        for name, values in (('KIOSK_READ_BASENAMES', check.KIOSK_READ_BASENAMES),
                             ('KIOSK_WRITE_BASENAMES', check.KIOSK_WRITE_BASENAMES)):
            self.assertEqual(sorted(set(values) - registered), [],
                             f'{name} names unknown addresses - subject mode/subject accounts would be broken.')

    def test_permission_tables_only_name_known_areas(self):
        areas = set(perm.ALL_AREAS)
        self.assertEqual(set(perm.IMPLIED_READ), areas, 'IMPLIED_READ needs exactly one entry per area.')
        problems = [f'IMPLIED_READ[{a}]: {v}' for a, values in perm.IMPLIED_READ.items() for v in values if v not in areas]
        problems += [f'BASENAME_AREAS[{b}]: {c}' for b, c in check.BASENAME_AREAS.items()
                     if c['area'] not in areas or any(o not in areas for o in c.get('create_also', []))]
        problems += [f'MODEL_AREAS[{m}]: {a}' for m, a in perm.MODEL_AREAS.items() if a not in areas]
        problems += [f'PRIVATE_FORM_TABLES[{m}]: {a}' for m, a in perm.PRIVATE_FORM_TABLES.items() if a not in areas]
        problems += [f'STUDY_AREAS: {a}' for a in perm.STUDY_AREAS if a not in areas]
        problems += [f'{route.label(m)}: permission_area {static_area(route)!r}' for route in self.routes
                     for m in route.methods if static_area(route) not in (None, *areas)]
        self.assertEqual(problems, [], 'Unbekannte Bereichsnamen (Tippfehler?):\n' + listing(problems))

    def test_read_only_role_changes_nothing(self):
        client = login(make_user('safety-analyst', ['analyst']))

        def reading(route, method):
            return (method not in WRITE_METHODS or route.action(method) in check.READ_ACTIONS
                    or own_account_or_public(route, method))
        found = violations(client, self.routes, lambda r: r.status_code == 403, skip=reading)
        self.assertEqual(found, [], 'The role for analysis only (analyst) may change something here (expected: 403):\n'
                         + listing(found) + '\nCheck the area of the address in eeg_api/permission_check.py.')

    def test_experimenter_deletes_nothing_except_an_empty_session(self):
        client = login(make_user('safety-experimenter', ['experimenter']))

        def allowed(route, method):
            return method != 'delete' or route.action(method) == 'discard' or own_account_or_public(route, method)
        found = violations(client, self.routes, lambda r: r.status_code == 403, skip=allowed)
        self.assertEqual(found, [], 'The role experimenter may delete here (expected: 403):\n' + listing(found))

    def test_administration_only_for_administrators(self):
        admin_routes = [route for route in self.routes if static_area(route) in ADMIN_AREAS]
        self.assertGreaterEqual(len(admin_routes), 6)
        for key in ('study_lead', 'experimenter', 'analyst'):
            client = login(make_user(f'safety-{key}', [key]))
            found = violations(client, admin_routes, lambda r: r.status_code == 403)
            self.assertEqual(found, [], f'The role {key} reaches the administration (expected: 403):\n' + listing(found))

    def test_subject_account_reaches_only_its_own_data(self):
        user = make_user('safety-subject')
        SubjectProfile.objects.create(identifier='SAFETY-01', user=user)
        client = login(user)

        def own(route, method):
            return own_account_or_public(route, method) or route.flag('subject_endpoint')
        found = violations(client, self.routes, lambda r: r.status_code == 403, skip=own)
        self.assertEqual(found, [], 'A subject account reaches these addresses (expected: 403):\n' + listing(found))

    def test_start_password_must_be_changed_first(self):
        client = login(make_user('safety-new', ['study_lead'], must_change=True))
        found = violations(client, self.routes,
                           lambda r: r.status_code == 403 and error_code(r) == 'PASSWORD_CHANGE_REQUIRED',
                           skip=lambda route, method: route.flag('public') or route.flag('auth_endpoint'))
        self.assertEqual(found, [], 'With a start password these addresses can be reached (expected: 403):\n' + listing(found))

    def test_subject_mode_locks_the_browser_to_the_runner(self):
        client = login(make_user('safety-kiosk', ['study_lead']))
        session = client.session
        session['kiosk_session'] = int(MISSING_PK)
        session.save()
        runner = check.KIOSK_READ_BASENAMES | check.KIOSK_WRITE_BASENAMES
        found = violations(client, self.routes,
                           lambda r: r.status_code == 403 and error_code(r) == 'KIOSK_ACTIVE',
                           skip=lambda route, method: (route.flag('public') or route.flag('auth_endpoint')
                                                       or route.basename in runner))
        self.assertEqual(found, [], 'In subject mode these addresses can be reached (expected: 403):\n' + listing(found))


def _own_methods(cls):
    names = set()
    for klass in cls.__mro__:
        if klass.__module__.startswith('eeg_api'):
            names.update(vars(klass))
    return names


class DefaultRoleTests(TestCase):

    def test_default_roles_have_the_documented_rights(self):
        actual = {role.key: {'is_admin': role.is_admin, 'permissions': role.permissions}
                  for role in Role.objects.filter(key__in=DEFAULT_ROLES)}
        self.assertEqual(actual, DEFAULT_ROLES,
                         'The standard roles of a new installation have other rights than documented (docs/DESIGN.md, '
                         'section "3. Rights"). If this was on purpose, adapt DEFAULT_ROLES in test_safety_net.py and the '
                         'documentation.')


class SecuritySettingTests(SimpleTestCase):

    def test_api_needs_login_and_rights_by_default(self):
        rest = settings.REST_FRAMEWORK
        self.assertEqual(rest.get('DEFAULT_PERMISSION_CLASSES'), ['eeg_api.permission_check.AreaPermission'],
                         'REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] in core/settings.py was changed.')
        self.assertEqual(rest.get('DEFAULT_AUTHENTICATION_CLASSES'),
                         ['rest_framework.authentication.SessionAuthentication'])

    def test_protective_middleware_is_on(self):
        for name in ('django.middleware.security.SecurityMiddleware',
                     'django.contrib.sessions.middleware.SessionMiddleware',
                     'django.middleware.csrf.CsrfViewMiddleware',
                     'django.contrib.auth.middleware.AuthenticationMiddleware',
                     'django.middleware.clickjacking.XFrameOptionsMiddleware'):
            self.assertIn(name, settings.MIDDLEWARE, f'{name} is missing in MIDDLEWARE (core/settings.py): without it a '
                                                     'protection is missing (login, CSRF, embedding in foreign pages).')

    def test_no_open_cross_site_access_and_strong_passwords(self):
        self.assertFalse(getattr(settings, 'CORS_ALLOW_ALL_ORIGINS', False) or getattr(settings, 'CORS_ORIGIN_ALLOW_ALL', False),
                         'CORS_ALLOW_ALL_ORIGINS gives every website access with the login - do not switch it on.')
        self.assertNotIn('*', settings.CSRF_TRUSTED_ORIGINS)
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        validators = {v['NAME'].rsplit('.', 1)[-1] for v in settings.AUTH_PASSWORD_VALIDATORS}
        self.assertTrue({'PolicyPasswordValidator', 'CommonPasswordValidator', 'NumericPasswordValidator'} <= validators,
                        'The password rules (AUTH_PASSWORD_VALIDATORS) were weakened.')
        from eeg_api.password_policy import LIMITS
        self.assertGreaterEqual(LIMITS['password_min_length'][0], 6, 'Passwords under 6 characters may never be allowed.')
        self.assertGreaterEqual(len(settings.SECRET_KEY), 40)
        self.assertFalse(settings.SECRET_KEY.startswith('django-insecure'),
                         'The fixed example key is in core/settings.py again (see _secret_key, iteration 14).')

    def test_stable_server_runs_without_debug_pages(self):
        spec = importlib.util.spec_from_file_location('eeg_serve_script', BACKEND / 'serve.py')
        serve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(serve)
        environ = {}
        serve.configure_environment(environ)
        self.assertEqual(environ.get('DJANGO_DEBUG'), '0')
        self.assertEqual(environ.get('EEG_SERVE'), '1')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('DJANGO_', 'EEG_'))}
        env.update(environ, EEG_LAN='0', PYTHONIOENCODING='utf-8')
        code = ('import django, json; django.setup(); from django.conf import settings as s; '
                'print(json.dumps({"debug": s.DEBUG, "hosts": s.ALLOWED_HOSTS, "serve": s.EEG_SERVE, '
                '"passwords": s.PASSWORD_HASHERS[0]}))')
        result = subprocess.run([sys.executable, '-c', code, 'test'], cwd=BACKEND, env=env, capture_output=True,
                                text=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        values = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertTrue(values['serve'])
        self.assertFalse(values['debug'], 'In lab network mode (serve.py) the debug pages are on: check DEBUG in '
                                          'core/settings.py.')
        self.assertNotIn('*', values['hosts'])
        self.assertIn('PBKDF2', values['passwords'], 'The fast password method is for tests only (core/settings.py).')

    def test_a_command_ends_well_when_its_output_file_cannot_hold_a_name(self):
        spec = importlib.util.spec_from_file_location('eeg_manage_script', BACKEND / 'manage.py')
        manage = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(manage)
        output = io.TextIOWrapper(io.BytesIO(), encoding='cp1252')
        with mock.patch('django.core.management.execute_from_command_line', lambda _argv: print('C:/Jörg/Łukasz')), \
                mock.patch('sys.stdout', output):
            manage.main()
        output.flush()
        self.assertEqual(output.buffer.getvalue().decode('cp1252').strip(), 'C:/Jörg/?ukasz')


def frontend_pages():
    source = (BACKEND.parent / 'frontend' / 'src' / 'router' / 'index.js').read_text(encoding='utf-8')
    pages = []
    for value in re.findall(r"\bpath:\s*'([^']*)'", source):
        if 'pathMatch' in value:
            continue
        page = re.sub(r':\w+', '1', value if value.startswith('/') else '/' + value)
        if page not in pages:
            pages.append(page)
    return pages


class StableServerRoutingTests(SimpleTestCase):

    def test_every_page_of_the_app_opens_the_app(self):
        pages = frontend_pages()
        self.assertGreater(len(pages), 20, 'The pages in frontend/src/router/index.js were not found.')
        server = {'/api/auth/state/': 'server', '/media/probe.png': 'server', '/static/admin/css/base.css': 'server',
                  '/django-admin/': 'django-admin'}
        environ = {}
        serve_script = importlib.util.spec_from_file_location('eeg_serve_script_routes', BACKEND / 'serve.py')
        serve = importlib.util.module_from_spec(serve_script)
        serve_script.loader.exec_module(serve)
        serve.configure_environment(environ)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('DJANGO_', 'EEG_'))}
        env.update(environ, EEG_LAN='0', PYTHONIOENCODING='utf-8',
                   EEG_CHECK_ADDRESSES=json.dumps(pages + list(server)))
        code = '\n'.join([
            'import json, os, django',
            'django.setup()',
            'from django.urls import Resolver404, resolve',
            'from core import urls',
            'result = {}',
            'for address in json.loads(os.environ["EEG_CHECK_ADDRESSES"]):',
            '    try:',
            '        match = resolve(address)',
            '    except Resolver404:',
            '        result[address] = "not found"',
            '        continue',
            '    if match.func is urls.frontend:',
            '        result[address] = "app"',
            '    elif match.namespace == "admin":',
            '        result[address] = "django-admin"',
            '    else:',
            '        result[address] = "server"',
            'print(json.dumps(result))',
        ])
        result = subprocess.run([sys.executable, '-c', code], cwd=BACKEND, env=env, capture_output=True,
                                text=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        answered = json.loads(result.stdout.strip().splitlines()[-1])
        wrong = [f'{page} -> {answered.get(page)}' for page in pages if answered.get(page) != 'app']
        self.assertEqual(wrong, [], 'In lab network mode (start.bat lan) these pages of the app show something else than '
                                    'the app after a reload:\n' + listing(wrong) + '\nTheir address starts like an address '
                                                                                    'of the server (SERVER_PREFIXES in '
                                                                                    'backend/core/urls.py: api/, media/, '
                                                                                    'static/, django-admin/). Name the page '
                                                                                    'in frontend/src/router/index.js '
                                                                                    'differently or change the address of '
                                                                                    'the server in backend/core/urls.py.')
        mixed = [f'{address} -> {answered.get(address)} (erwartet: {kind})' for address, kind in server.items()
                 if answered.get(address) != kind]
        self.assertEqual(mixed, [], 'In lab network mode addresses of the server end up at the wrong place:\n'
                         + listing(mixed) + '\nCheck the order and the patterns in backend/core/urls.py.')


class RequirementTests(SimpleTestCase):

    def test_installed_packages_match_requirements(self):
        problems = []
        for line in (BACKEND / 'requirements.txt').read_text(encoding='utf-8').splitlines():
            line = line.split('#', 1)[0].strip()
            if not line:
                continue
            match = re.match(r'^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*==\s*([\w.+\-]+)$', line)
            if not match:
                continue
            name, wanted = match.groups()
            try:
                installed = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                problems.append(f'{name} {wanted}: not installed')
                continue
            if installed != wanted:
                problems.append(f'{name}: installiert {installed}, verlangt {wanted}')
        self.assertEqual(problems, [], 'The packages of the Python environment do not match backend/requirements.txt:\n'
                         + listing(problems) + '\n' + PIP_HINT)


class GoldenFileTests(SimpleTestCase):

    def test_columns_of_exported_files_are_unchanged(self):
        path = GOLDEN / 'export_columns.json'
        golden = json.loads(path.read_text(encoding='utf-8'))
        current = {}
        for dotted in [key for key in golden if not key.startswith('_')]:
            module_name, attribute = dotted.rsplit('.', 1)
            try:
                current[dotted] = list(getattr(importlib.import_module(module_name), attribute))
            except (ImportError, AttributeError) as exc:
                current[dotted] = f'FEHLT ({exc})'
        if os.environ.get('EEG_UPDATE_GOLDEN') == '1':
            updated = {'_info': golden.get('_info', [])}
            updated.update({k: v for k, v in current.items() if isinstance(v, list)})
            path.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            return
        problems = []
        for dotted, columns in current.items():
            expected = golden[dotted]
            if columns != expected:
                if isinstance(columns, str):
                    problems.append(f'{dotted}: {columns}')
                    continue
                gone = [c for c in expected if c not in columns]
                new = [c for c in columns if c not in expected]
                detail = ', '.join(filter(None, [f'removed/renamed: {gone}' if gone else '',
                                                 f'new: {new}' if new else '',
                                                 'the order has changed' if not gone and not new else '']))
                problems.append(f'{dotted}: {detail}')
        self.assertEqual(problems, [], 'Columns of exported files have changed:\n' + listing(problems)
                         + '\nAnalysis scripts and Excel tables rely on these names. By mistake? Take the change back. On '
                           'purpose? Run test.bat golden and document the change.')


class MailTemplateTests(SimpleTestCase):

    def test_every_mail_template_compiles_in_both_languages(self):
        base = BACKEND / 'eeg_api' / 'templates'
        names = sorted(p.relative_to(base).as_posix() for p in base.rglob('*.txt'))
        problems = []
        for name in names:
            try:
                get_template(name)
            except Exception as exc:
                problems.append(f'{name}: {exc}')
        self.assertEqual(problems, [], 'These e-mail templates have an error (check {% %} / {{ }}):\n'
                         + listing(problems))
        languages = {}
        for name in names:
            match = re.match(r'eeg_api/mail/(\w+)/(.+)$', name)
            if match:
                languages.setdefault(match.group(1), set()).add(match.group(2))
        self.assertEqual(languages.get('de'), languages.get('en'),
                         'German and English e-mail templates do not match (a file is missing).')


class BackupRoundtripTests(SimpleTestCase):

    def test_backup_written_by_the_app_can_be_restored(self):
        folder = Path(tempfile.mkdtemp(prefix='eeg_roundtrip_'))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        db = folder / 'live.sqlite3'
        self._database(db, "insert into t values ('Stand der Sicherung')")
        media = folder / 'media'
        (media / 'stimuli').mkdir(parents=True)
        (media / 'stimuli' / 'bild.png').write_bytes(b'png-data')
        lsl = folder / 'lsl'
        lsl.mkdir()
        (lsl / 'aufnahme.xdf').write_bytes(b'xdf-data')
        archive = folder / 'eeg_backup_roundtrip.zip'
        self.assertEqual(backup_data.write_backup(archive, db, media_root=media, lsl_root=lsl), (1, 1))

        self._database(db, "update t set v = 'später geändert'")
        shutil.rmtree(media)
        media.mkdir()
        (media / 'neu.txt').write_text('nach der Sicherung', encoding='utf-8')
        (lsl / 'aufnahme.xdf').unlink()

        result = restore_backup.restore(archive, db, media, lsl, stamp='T', log=lambda *_: None)
        connection_ = sqlite3.connect(db)
        try:
            self.assertEqual(connection_.execute('select v from t').fetchone()[0], 'Stand der Sicherung')
        finally:
            connection_.close()
        self.assertEqual((media / 'stimuli' / 'bild.png').read_bytes(), b'png-data')
        self.assertEqual((lsl / 'aufnahme.xdf').read_bytes(), b'xdf-data')
        self.assertEqual((result['media_files'], result['xdf_files']), (1, 1))
        self.assertTrue((folder / 'db_before_restore_T.sqlite3').is_file(), 'The old state has to be kept.')
        self.assertTrue((folder / 'media_before_restore_T' / 'neu.txt').is_file())

    @staticmethod
    def _database(path, statement):
        connection_ = sqlite3.connect(path)
        try:
            connection_.execute('create table if not exists t (v text)')
            connection_.execute(statement)
            connection_.commit()
        finally:
            connection_.close()
