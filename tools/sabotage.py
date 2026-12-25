import json
import os
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPY_IGNORE = shutil.ignore_patterns(
    'node_modules', 'venv', '.venv', '__pycache__', '.git', 'dist', 'test-results', 'media', 'backups', 'outbox',
    'lsl_recordings', 'cache', 'python-paket', 'logs', 'report', 'results', '.data', '.auth', 'coverage', 'htmlcov',
    'Claude outputs',
    'LabRecorder', 'build', '*.sqlite3', '*.sqlite3-*', '.secret_key', '.env', 'media_before_restore_*', '*.zip', '*.xdf')


def replace(path, old, new):
    def apply(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        if old not in text:
            return False
        file.write_text(text.replace(old, new, 1), encoding='utf-8')
        return True
    return apply


def replace_regex(path, pattern, new):
    def apply(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        changed, count = re.subn(pattern, new, text, count=1, flags=re.M)
        if not count:
            return False
        file.write_text(changed, encoding='utf-8')
        return True
    return apply


def remove_last(path, old):
    def apply(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        index = text.rfind(old)
        if index < 0:
            return False
        file.write_text(text[:index] + text[index + len(old):], encoding='utf-8')
        return True
    return apply


def append(path, extra):
    def apply(root):
        file = root / path
        if not file.exists():
            return False
        file.write_text(file.read_text(encoding='utf-8') + extra, encoding='utf-8')
        return True
    return apply


def remove_json_key(path, dotted):
    def apply(root):
        file = root / path
        data = json.loads(file.read_text(encoding='utf-8'))
        node = data
        *parents, leaf = dotted.split('.')
        for part in parents:
            node = node.get(part) if isinstance(node, dict) else None
            if node is None:
                return False
        if leaf not in node:
            return False
        del node[leaf]
        file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return True
    return apply


def rename(path, new_name):
    def apply(root):
        file = root / path
        if not file.exists():
            return False
        file.rename(file.with_name(new_name))
        return True
    return apply


def unix_line_ends(path):
    def apply(root):
        file = root / path
        data = file.read_bytes()
        if b'\r\n' not in data:
            return False
        file.write_bytes(data.replace(b'\r\n', b'\n'))
        return True
    return apply


def into_class(path, class_name, lines):
    return replace_regex(path, rf'^(class {class_name}\(.*\):[ \t]*\r?\n)', lambda m: m.group(1) + lines)


@dataclass
class Probe:
    title: str
    layer: str
    files: tuple
    mutate: object
    expect: str
    labels: tuple = ()
    status: str = ''
    seconds: float = 0
    detail: str = field(default='')


SAFETY = 'eeg_api.tests.test_safety_net'
SMOKE = 'eeg_api.tests.test_smoke_api.DemoDataSmokeTests'
DE = 'frontend/src/locales/de.json'
EN = 'frontend/src/locales/en.json'
PIP_EXE = 'venv' + '\\Scripts\\' + 'pip install -r requirements.txt'

PROBES = [
    Probe('Ein Text wird in en.json gelöscht', 'frontend', (EN,),
          remove_json_key(EN, 'settings.backup_none'), 'settings.backup_none'),
    Probe('In de.json fehlt ein Komma', 'projekt', (DE,),
          replace_regex(DE, r'",\r?\n', '"\n'), 'de.json'),
    Probe('Ein Platzhalter wird mitübersetzt ({n} -> {anzahl})', 'frontend', (DE,),
          replace(DE, '"Filter ({n} aktiv)"', '"Filter ({anzahl} aktiv)"'), 'more_filters_active'),
    Probe('Eine E-Mail-Adresse wird in einen Text geschrieben (@)', 'frontend', (DE,),
          replace(DE, '"Noch keine Sicherung vorhanden."', '"Noch keine Sicherung vorhanden. Fragen an it@labor.de"'),
          'settings.backup_none'),
    Probe('Ein HTML-Tag wird nicht geschlossen', 'frontend', ('frontend/src/views/NotFoundView.vue',),
          remove_last('frontend/src/views/NotFoundView.vue', '</div>'), 'NotFoundView.vue'),
    Probe('Eine Variable wird nur im Script umbenannt', 'frontend', ('frontend/src/views/admin/AuditLogView.vue',),
          replace('frontend/src/views/admin/AuditLogView.vue', 'const entries = ref([])', 'const entryList = ref([])'),
          'AuditLogView.vue'),
    Probe('Eine Komponente wird umbenannt', 'frontend',
          ('frontend/src/components/ui/BaseInputError.vue', 'frontend/src/components/ui/BaseInputFehler.vue'),
          rename('frontend/src/components/ui/BaseInputError.vue', 'BaseInputFehler.vue'), 'BaseInputError'),
    Probe('Eine Tourmarkierung (data-tour) wird entfernt', 'frontend',
          ('frontend/src/components/domain/session/SessionStartCard.vue',),
          replace('frontend/src/components/domain/session/SessionStartCard.vue', ' data-tour="launcher-event"', ''),
          'launcher-event'),
    Probe('Ein Menüeintrag bekommt einen Tippfehler', 'frontend', ('frontend/src/config/menuConfig.js',),
          replace('frontend/src/config/menuConfig.js', "route: '/stimuli/items'", "route: '/stimuli/item'"), '/stimuli/item'),
    Probe('Eine API-Adresse im Frontend wird vertippt', 'frontend', ('frontend/src/composables/useSystemSettings.js',),
          replace('frontend/src/composables/useSystemSettings.js', "'admin/settings/'", "'admin/setting/'"),
          'admin/setting/'),
    Probe('In Python-Code fehlt ein Doppelpunkt', 'projekt', ('backend/eeg_api/services/stats.py',),
          append('backend/eeg_api/services/stats.py', '\n\ndef kaputt()\n    return 1\n'), 'stats.py'),
    Probe('Eine Zeile Python wird unlesbar lang', 'projekt', ('backend/eeg_api/services/stats.py',),
          append('backend/eeg_api/services/stats.py', '\n\nLANGE_LISTE = [' + '1, ' * 60 + ']\n'), 'test_lines_stay_short'),
    Probe('Eine Funktion bekommt 30 Verzweigungen', 'projekt', ('backend/eeg_api/services/stats.py',),
          append('backend/eeg_api/services/stats.py',
                 '\n\ndef alles_auf_einmal(value):\n' + '    if value:\n        value -= 1\n' * 30 + '    return value\n'),
          'test_functions_stay_small'),
    Probe('Eine Anleitung nutzt die pip.exe des venv', 'projekt', ('README.md',),
          append('README.md', f'\n{PIP_EXE}\n'), 'README.md'),
    Probe('start.bat wird mit Unix-Zeilenenden gespeichert', 'projekt', ('start.bat',),
          unix_line_ends('start.bat'), 'start.bat'),
    Probe('Eine Sprungmarke in start.bat wird umbenannt', 'projekt', ('start.bat',),
          replace_regex('start.bat', r'^:serve\b', ':server'), ':serve'),
    Probe('In requirements.txt fehlt ein "="', 'projekt', ('backend/requirements.txt',),
          replace('backend/requirements.txt', 'waitress==3.0.2', 'waitress=3.0.2'), 'requirements.txt'),
    Probe('Die Berichte der Klicktests sind nicht mehr von git ausgenommen', 'projekt', ('.gitignore',),
          replace_regex('.gitignore', r'^frontend/e2e/report/\n', ''), 'frontend/e2e/report/'),
    Probe('Eine verlinkte Anleitung wird umbenannt', 'projekt', ('docs/addons.md', 'docs/addon.md'),
          rename('docs/addons.md', 'addon.md'), 'addons.md'),
    Probe('Eine Adresse wird ohne Anmeldung geöffnet (public = True)', 'backend', ('backend/eeg_api/views/stimulus.py',),
          into_class('backend/eeg_api/views/stimulus.py', 'StimulusViewSet', '    public = True\n'), 'StimulusViewSet',
          (f'{SAFETY}.AccessRuleTests.test_only_the_login_addresses_work_without_login',
           f'{SAFETY}.AccessRuleTests.test_list_of_public_views_is_unchanged')),
    Probe('Die Rechteprüfung einer Ansicht wird abgeschaltet', 'backend', ('backend/eeg_api/views/masterdata.py',),
          into_class('backend/eeg_api/views/masterdata.py', 'LocationViewSet', '    permission_classes = []\n'),
          'LocationViewSet', (f'{SAFETY}.AccessRuleTests.test_every_view_checks_login_and_rights',)),
    Probe('Die Rolle "Nur Auswertung" bekommt ein Löschrecht', 'backend',
          ('backend/eeg_api/migrations/0002_standard_data.py',),
          replace('backend/eeg_api/migrations/0002_standard_data.py',
                  "'studies': 'view', 'reports': 'view', 'export': 'view', 'subjects': 'view',",
                  "'studies': 'delete', 'reports': 'view', 'export': 'view', 'subjects': 'view',"), 'analyst',
          (f'{SAFETY}.DefaultRoleTests', f'{SAFETY}.AccessRuleTests.test_read_only_role_changes_nothing')),
    Probe('Ein Modell bekommt ein Feld, aber keine Migration', 'backend', ('backend/eeg_api/models/masterdata.py',),
          into_class('backend/eeg_api/models/masterdata.py', 'Location',
                     "    probe_note = models.TextField(blank=True, default='')\n"),
          'makemigrations', (f'{SAFETY}.CodeHealthTests.test_no_model_change_without_migration',)),
    Probe('Eine Exportspalte wird umbenannt', 'backend', ('backend/eeg_api/services/export_columns.py',),
          replace('backend/eeg_api/services/export_columns.py',
                  "'session_id', 'study', 'group', 'phase_order', 'page_group', 'subject', 'gender'",
                  "'session_id', 'studie', 'group', 'phase_order', 'page_group', 'subject', 'gender'"),
          'BASE_COLUMNS', (f'{SAFETY}.GoldenFileTests',)),
    Probe('In einer E-Mail-Vorlage fehlt {% endif %}', 'backend',
          ('backend/eeg_api/templates/eeg_api/mail/de/test.body.txt',),
          append('backend/eeg_api/templates/eeg_api/mail/de/test.body.txt', '\n{% if empfaenger %}Hallo\n'),
          'test.body.txt', (f'{SAFETY}.MailTemplateTests',)),
    Probe('Eine Ansicht stürzt mit echten Daten ab', 'backend', ('backend/eeg_api/views/masterdata.py',),
          into_class('backend/eeg_api/views/masterdata.py', 'LocationViewSet',
                     "    def list(self, request, *args, **kwargs):\n        raise RuntimeError('Absturz zum Test')\n"),
          'locations', (f'{SMOKE}.test_no_address_answers_with_a_server_error',)),
    Probe('Vornamen erscheinen ohne das Recht "personal_data"', 'backend', ('backend/eeg_api/serializers/subject.py',),
          replace('backend/eeg_api/serializers/subject.py', "PERSONAL_FIELDS = ('firstname', 'lastname', 'birthday')",
                  "PERSONAL_FIELDS = ('lastname', 'birthday')"),
          'Vornamegeheim', (f'{SMOKE}.test_analysts_never_see_names_or_birthdays',)),
    Probe('Der Django-Admin kommt zurück auf /admin/ (verdeckt die Verwaltung der App)', 'backend',
          ('backend/core/urls.py',),
          replace('backend/core/urls.py', "DJANGO_ADMIN_PREFIX = 'django-admin/'", "DJANGO_ADMIN_PREFIX = 'admin/'"),
          '/admin/users', (f'{SAFETY}.StableServerRoutingTests',)),
    Probe('Ein neuer Filter nimmt ?subject= ungeprüft an', 'backend', ('backend/eeg_api/views/subject.py',),
          replace('backend/eeg_api/views/subject.py',
                  "return filter_by_ids(queryset, self.request.query_params, {'subject': 'subject_id'})",
                  "subject = self.request.query_params.get('subject')\n"
                  "        return queryset.filter(subject_id=subject) if subject else queryset"),
          'subject=undefined', (f'{SMOKE}.test_nonsense_in_the_address_never_crashes_the_server',)),
    Probe('Ein Knopf zeigt nur noch ein Symbol (kein Name für Screenreader)', 'frontend',
          ('frontend/src/components/tour/TourMenu.vue',),
          replace('frontend/src/components/tour/TourMenu.vue',
                  ':title="$t(\'tour.menu_title\')" :aria-label="$t(\'tour.menu_title\')" @click="toggle"',
                  '@click="toggle"'),
          'TourMenu.vue'),
    Probe('Ein Schreibendpunkt nimmt group_id ungeprüft an', 'backend', ('backend/eeg_api/views/session.py',),
          replace('backend/eeg_api/views/session.py',
                  "group = get_object_or_404(MetaDataGroup, id=body_id(request.data, 'group_id', required=True))",
                  "group = get_object_or_404(MetaDataGroup, id=request.data.get('group_id'))"),
          "group_id='undefined'", (f'{SMOKE}.test_nonsense_in_write_requests_never_crashes_the_server',)),
    Probe('Die Engine nimmt Trigger von jedem Gerät im Labornetz an', 'engine', ('engine/access.py',),
          replace('engine/access.py', 'return ALLOW_REMOTE or is_this_computer(client_host)', 'return True'),
          'may_look_but_not_trigger', ('test_iteration17',)),
    Probe('Der Editor bekommt alte Textbausteine ohne Umwandlung (Quill 2 verliert Aufzählungen)', 'frontend',
          ('frontend/src/components/domain/event/ComponentSettings.vue',),
          replace('frontend/src/components/domain/event/ComponentSettings.vue',
                  "startText.value = toQuill2Html(props.modelValue.text || '')", "startText.value = props.modelValue.text || ''"),
          'gespeicherter Text ohne toQuill2Html'),
    Probe('Der Stand der Sitzungen fragt die Datenbank wieder einmal je Sitzung', 'backend',
          ('backend/eeg_api/services/session_progress.py',),
          replace('backend/eeg_api/services/session_progress.py',
                  'return {session.id: session_status(session, progress_of[session.id]) for session in sessions}',
                  'return {session.id: session_status(session) for session in sessions}'),
          'Abfragen', ('eeg_api.tests.test_iteration18.QueryBudgetTests',)),
    Probe('Eine Studie wird samt ihren Probanden kopiert', 'backend', ('backend/eeg_api/services/copies.py',),
          replace('backend/eeg_api/services/copies.py',
                  "    counts = {'groups': 0, 'phases': 0,",
                  "    from eeg_api.models import EventSubjectAssignment\n"
                  "    for row in EventSubjectAssignment.objects.filter(event=event, group__isnull=True):\n"
                  "        EventSubjectAssignment.objects.create(event=copy, subject=row.subject)\n"
                  "    for row in EventSubjectAssignment.objects.filter(event=event).exclude(group__isnull=True):\n"
                  "        EventSubjectAssignment.objects.get_or_create(event=copy, subject=row.subject, group=None)\n"
                  "    counts = {'groups': 0, 'phases': 0,"),
          'test_study_copy_holds_the_design_but_no_subjects_or_sessions',
          ('eeg_api.tests.test_iteration18.CopyTests',)),
    Probe('start.bat startet den Server ohne die Datenbank zu aktualisieren (migrate)', 'projekt', ('start.bat',),
          replace('start.bat', 'venv\\Scripts\\python.exe manage.py migrate --no-input & venv\\Scripts\\python.exe manage.py '
                               'cleanup_logs & venv\\Scripts\\python.exe manage.py runserver',
                  'venv\\Scripts\\python.exe manage.py cleanup_logs & venv\\Scripts\\python.exe manage.py runserver'),
          'migrate'),
    Probe('Ein Dialog schließt bei Escape wieder sofort (ungespeicherte Eingaben weg)', 'frontend',
          ('frontend/src/components/ui/BaseModal.vue',),
          replace('frontend/src/components/ui/BaseModal.vue',
                  '  if (!dirty.value) {\n', '  if (true) {\n'),
          'unsavedInput'),
    Probe('Die Testseite startet Tests ohne den Schlüssel der Sitzung', 'projekt', ('tools/lokalseite.py',),
          replace('tools/lokalseite.py',
                  "        if not self.key_ok():\n"
                  "            return self.refuse(403, NO_KEY)\n"
                  "        if not self.headers.get('Content-Type', '').startswith('application/json'):\n",
                  "        if not self.headers.get('Content-Type', '').startswith('application/json'):\n"),
          'ohne Schlüssel darf niemand Tests starten'),
    Probe('Das Desktop-Symbol startet die Server, ohne die Datenbank zu aktualisieren (migrate)', 'projekt',
          ('tools/starten.py',),
          replace('tools/starten.py',
                  "             ('Datenbank auf Stand bringen', [python, 'manage.py', 'migrate', '--no-input'], rt.BACKEND, "
                  "True),\n",
                  ''),
          'ohne "migrate"'),
    Probe('Ein Kapitel des Handbuchs wird umbenannt (F1 und der Wegweiser führen ins Leere)', 'frontend',
          ('docs/HANDBUCH.md',),
          replace('docs/HANDBUCH.md', '## 7. Auswertung\n', '## 7. Auswertung der Studie\n'),
          'helpTopic'),
    Probe('Ein Bereich des Menüs verliert seine Hilfe (F1 öffnet dort nur noch den Einstieg)', 'frontend',
          ('frontend/src/config/helpTopics.js',),
          replace('frontend/src/config/helpTopics.js', "  ['/metadata', '4-formulare-und-zusatzangaben'],\n", ''),
          'Seiten des Menüs ohne eigenes Kapitel'),
    Probe('Der Wegweiser meldet die Sitzungen als erledigt, sobald eine einzige fertig ist', 'backend',
          ('backend/eeg_api/services/roadmap.py',),
          replace('backend/eeg_api/services/roadmap.py',
                  "'sessions': expected > 0 and len(complete) >= expected,", "'sessions': bool(complete),"),
          'test_the_study_grows_step_by_step', ('eeg_api.tests.test_iteration20.RoadmapTests',)),
    Probe('Das Fenster wird geschlossen, aber Backend, Engine und Oberfläche laufen weiter', 'projekt',
          ('tools/fenster.py',),
          replace('tools/fenster.py', "    finally:\n        launcher.stop_all()\n        page.close()\n",
                  "    finally:\n        page.close()\n"),
          'das Fenster ist zu, aber ein Teil läuft weiter'),
    Probe('Die Startseite des Fensters antwortet auch fremden Webseiten', 'projekt', ('tools/fenster.py',),
          replace('tools/fenster.py',
                  "        if self.headers.get('Host', '') not in (f'127.0.0.1:{port}', f'localhost:{port}'):\n"
                  "            return self.answer(403, 'text/plain; charset=utf-8', b'Nur dieser Rechner.')\n", ''),
          'eine fremde Webseite darf den Stand nicht lesen'),
    Probe('Das Desktop-Symbol öffnet wieder das Konsolenfenster mit dem Standardbrowser', 'projekt',
          ('tools/einrichten.py',),
          replace('tools/einrichten.py',
                  "            return [(name, str(pythonw), (APP_WINDOW,), APP_ICON, text)]",
                  "            return [(name, 'tools/starten.bat', (), APP_ICON, text)]"),
          'test_the_one_symbol_starts_the_app_window_without_a_batch_file_when_pythonw_is_there'),
    Probe('Die Datei für zu Hause nimmt auch die Seiten nur für das Team mit', 'backend',
          ('backend/eeg_api/services/take_home.py',),
          replace('backend/eeg_api/services/take_home.py',
                  "            team_pages += 1\n"
                  "            continue\n",
                  "            team_pages += 1\n"),
          'test_the_file_carries_the_questionnaire_and_nothing_a_subject_must_not_see',
          ('eeg_api.tests.test_iteration22.FileTests',)),
    Probe('Eine Antwortdatei wird angenommen, ohne den Schlüssel der Sitzung zu prüfen', 'backend',
          ('backend/eeg_api/services/take_home_answers.py',),
          replace('backend/eeg_api/services/take_home_answers.py',
                  "    if not hmac.compare_digest(str(data.get('key') or '').encode(), key.encode()):\n",
                  "    if False:\n"),
          'test_an_answer_only_fits_the_session_its_file_was_made_for',
          ('eeg_api.tests.test_iteration22.AnswerTests',)),
    Probe('Ein Link im Text des Fragebogens darf ein Programm starten (javascript:)', 'backend',
          ('backend/eeg_api/services/rich_text.py',),
          replace('backend/eeg_api/services/rich_text.py',
                  "            if _LINK.match(link) and len(link) <= 2000:\n", "            if link:\n"),
          'test_programs_are_dropped_with_their_content', ('eeg_api.tests.test_iteration22.TextTests',)),
    Probe('Der Fragebogen für zu Hause lässt Pflichtfragen ohne Antwort durch', 'frontend',
          ('backend/eeg_api/resources/fragebogen.html',),
          replace('backend/eeg_api/resources/fragebogen.html',
                  "      return required ? { key: 'required' } : null\n    }\n", "      return null\n    }\n"),
          'Pflichtfrage'),
    Probe('Das Setup-Programm packt die Datenbank und den Schlüssel dieses Rechners mit ein', 'projekt',
          ('tools/installer_bauen.py',),
          replace('tools/installer_bauen.py',
                  "    if is_data(path.name) or any(part.lower() in SKIP_DIRS for part in parts[:-1]):\n",
                  "    if any(part.lower() in SKIP_DIRS for part in parts[:-1]):\n"),
          'darf nicht ins Paket'),
    Probe('Das Setup verlangt Administratorrechte', 'projekt', ('tools/installer/eeg_framework.iss',),
          replace('tools/installer/eeg_framework.iss', 'PrivilegesRequired=lowest', 'PrivilegesRequired=admin'),
          'keine Administratorrechte'),
    Probe('Die installierte Fassung lauscht im Netz (die Windows-Firewall fragt beim ersten Start)', 'projekt',
          ('tools/starten.py',),
          replace('tools/starten.py', "            env['EEG_LAN'] = '0'\n", "            env['EEG_LAN'] = '1'\n"),
          'nichts lauscht im Netz'),
    Probe('Nach dem Installieren zeigen die Pakete weiter auf das Python des Baurechners', 'projekt',
          ('tools/paket.py',),
          replace('tools/paket.py',
                  "        if old.get('home') and same_folder(old['home'], python_dir(root)):\n",
                  "        if old.get('home'):\n"),
          'test_the_packages_follow_the_copy_wherever_it_is_installed'),
    Probe('Das Bauwerkzeug prüft die geladene Datei nicht mehr gegen ihre Prüfsumme', 'projekt',
          ('tools/installer_bauen.py',),
          replace('tools/installer_bauen.py',
                  "        if digest != INNO['sha256'] or not low <= size <= high:\n", "        if size > high:\n"),
          'falscher Prüfsumme'),
    Probe('Eine installierte Fassung legt die Datenbank wieder in den Programmordner', 'backend',
          ('backend/core/settings.py',),
          replace('backend/core/settings.py', "_place('db.sqlite3', BASE_DIR / 'db.sqlite3')", "(BASE_DIR / 'db.sqlite3')"),
          'test_with_a_data_folder_nothing_is_written_into_the_program', ('eeg_api.tests.test_iteration23',)),
    Probe('Ein Programm, das älter ist als seine Daten, startet trotzdem', 'projekt', ('tools/starten.py',),
          replace('tools/starten.py', "        if state == 'aelter':\n", "        if state == 'nie':\n"),
          'ein älteres Programm darf auf neueren Daten nicht starten'),
    Probe('Ein Update ändert die Datenbank, ohne sie vorher zu sichern', 'projekt', ('tools/starten.py',),
          replace('tools/starten.py', "        if state == 'update' and steps:", "        if state == 'nie' and steps:"),
          'test_an_update_backs_up_the_database_before_anything_changes_it'),
    Probe('Das Hilfepaket nimmt E-Mail-Adressen aus den Protokollen mit', 'projekt', ('tools/hilfepaket.py',),
          replace('tools/hilfepaket.py', "    text = MAIL.sub('<E-Mail>', text)\n", "    text = text.strip('\\0')\n"),
          'das gehört nicht in ein Paket'),
    Probe('Die Sicherung vor einem Update zählt als automatische und wird beim Aufräumen gelöscht', 'backend',
          ('backend/eeg_api/management/commands/backup_data.py',),
          replace('backend/eeg_api/management/commands/backup_data.py',
                  "            return _Plan.of(update_prefix(options['before_update']), with_media=False)\n",
                  "            return _Plan.of(AUTO_PREFIX, with_media=False)\n"),
          'test_the_backup_before_an_update_holds_the_database_and_is_never_cleaned_up',
          ('eeg_api.tests.test_iteration24',)),
    Probe('Die App nennt ihre Version nicht mehr (Hilfemenü, Einstellungen)', 'backend',
          ('backend/eeg_api/views/auth.py',),
          replace('backend/eeg_api/views/auth.py', "            'version': settings.EEG_VERSION,\n",
                  "            'version': '',\n"),
          'test_everybody_sees_the_version_and_only_administrators_see_the_folders', ('eeg_api.tests.test_iteration24',)),
    Probe('Ein Kapitel des englischen Handbuchs verliert seinen Anker (F1 führt auf Englisch ins Leere)', 'frontend',
          ('docs/MANUAL.md',),
          replace('docs/MANUAL.md', '## 7. Evaluation {#7-auswertung}\n', '## 7. Evaluation\n'),
          'helpTopic'),
    Probe('Das deutsche Handbuch bekommt eine Zeile, das englische nicht', 'frontend', ('docs/HANDBUCH.md',),
          replace('docs/HANDBUCH.md', '| Ein Menüpunkt fehlt. |',
                  '| Neu und nur auf Deutsch. | So geht es. |\n| Ein Menüpunkt fehlt. |'),
          'auseinandergelaufen'),
    Probe('F1 öffnet wieder das Handbuch statt der Leiste (Eingaben im offenen Dialog sind weg)', 'frontend',
          ('frontend/src/components/tour/TourMenu.vue',),
          replace('frontend/src/components/tour/TourMenu.vue', '  toggleHelp(pageHelp.value)\n',
                  "  window.location.assign('/help#' + pageHelp.value)\n"),
          'unsavedInput'),
    Probe('Die Hilfeleiste nimmt einem offenen Dialog den Fokus weg', 'frontend',
          ('frontend/src/components/help/HelpDrawer.vue',),
          replace('frontend/src/components/help/HelpDrawer.vue',
                  """  if (!document.querySelector('[role="dialog"][aria-modal="true"]')) heading.value?.focus()\n""",
                  '  heading.value?.focus()\n'),
          'unsavedInput'),
    Probe('Das Setup fragt nicht mehr nach der Sprache', 'projekt', ('tools/installer/eeg_framework.iss',),
          replace('tools/installer/eeg_framework.iss', 'ShowLanguageDialog=yes', 'ShowLanguageDialog=no'),
          'ohne die Frage entscheidet die Sprache von Windows'),
    Probe('Der Start gibt die im Setup gewählte Sprache nicht an die Anmeldeseite weiter', 'projekt', ('tools/starten.py',),
          replace('tools/starten.py', "            env.setdefault('EEG_DEFAULT_LANGUAGE', chosen)\n", '            pass\n'),
          'test_the_start_passes_the_language_on_to_the_login_page'),
    Probe('Ein Satz der Konsole bleibt in einer englischen Installation deutsch', 'projekt', ('tools/starten.py',),
          replace('tools/starten.py', "    ('Startprobe bestanden.', 'Start probe passed.'),\n", ''),
          'deutsche Wörter in der englischen Konsole'),
    Probe('Neue Konten übernehmen die Sprache der Installation nicht', 'backend', ('backend/eeg_api/signals.py',),
          replace('backend/eeg_api/signals.py',
                  "UserProfile.objects.get_or_create(user=instance, defaults={'language': default_language()})",
                  'UserProfile.objects.get_or_create(user=instance)'),
          'test_accounts_the_administration_creates_start_in_the_language_of_the_installation',
          ('eeg_api.tests.test_iteration25',)),
    Probe('Die Anmeldeseite erfährt die Sprache der Installation nicht', 'backend', ('backend/eeg_api/views/auth.py',),
          replace('backend/eeg_api/views/auth.py', "            'default_language': settings.EEG_DEFAULT_LANGUAGE,\n",
                  "            'default_language': '',\n"),
          'test_everybody_is_told_the_language_of_the_installation', ('eeg_api.tests.test_iteration25',)),
    Probe('Ein Menüpunkt heißt wieder wie in der Datenbank („Events“ statt „Studien“)', 'frontend', (DE,),
          replace(DE, '"events": "Studien"', '"events": "Events"'), 'Alte Begriffe in deutschen Texten'),
    Probe('Ein deutscher Text duzt wieder', 'frontend', (DE,),
          replace(DE, '"Sind Sie sicher?"', '"Bist du dir sicher?"'), 'Anrede'),
    Probe('Ein Suchfeld zeigt wieder das eingebaute „Search...“', 'frontend',
          ('frontend/src/components/ui/BaseSearchSelect.vue',),
          replace('frontend/src/components/ui/BaseSearchSelect.vue', "props.placeholder || t('common.search'))",
                  "props.placeholder || 'Search...')"),
          'Fest eingebautes'),
    Probe('Die blasse Textfarbe wird wieder so hell, dass Platzhalter kaum zu lesen sind', 'frontend',
          ('frontend/src/assets/styles/base/variables.css',),
          replace('frontend/src/assets/styles/base/variables.css', '  --text-faint: #626f84;', '  --text-faint: #94a3b8;'),
          'Textfarben mit zu wenig Kontrast'),
    Probe('Grüne Knöpfe bekommen wieder das helle Grün (weißer Text darauf zu schwach)', 'frontend',
          ('frontend/src/assets/styles/base/variables.css',),
          replace('frontend/src/assets/styles/base/variables.css', '  --success: #15803d;', '  --success: #16a34a;'),
          'Füllfarben'),
    Probe('Eine neue Installation bekommt ihre Geräte auch dann, wenn das Labor schon eigene hat', 'backend',
          ('backend/eeg_api/services/starter.py',),
          replace('backend/eeg_api/services/starter.py', '    if DeviceModel.objects.exists():\n        return []\n', ''),
          'test_a_database_that_has_devices_is_left_alone', ('eeg_api.tests.test_iteration26',)),
    Probe('Die Kanäle des Unicorn stehen in der falschen Reihenfolge', 'backend', ('backend/eeg_api/services/starter.py',),
          replace('backend/eeg_api/services/starter.py', "('Fz', 'C3', 'Cz', 'C4', 'Pz', 'PO7', 'Oz', 'PO8')",
                  "('Fz', 'Cz', 'C3', 'C4', 'Pz', 'PO7', 'Oz', 'PO8')"),
          'test_a_new_installation_starts_with_the_unicorn_and_a_smartwatch', ('eeg_api.tests.test_iteration26',)),
    Probe('Eine E-Mail der App duzt wieder', 'backend',
          ('backend/eeg_api/templates/eeg_api/mail/de/password_reset.body.txt',),
          replace('backend/eeg_api/templates/eeg_api/mail/de/password_reset.body.txt', 'Haben Sie das nicht veranlasst?',
                  'Hast du das nicht veranlasst?'),
          'test_german_mails_address_the_reader_formally', ('eeg_api.tests.test_iteration26',)),
    Probe('Vor den Klicktests wird nur einer ihrer zwei Ports geprüft', 'projekt', ('tools/run_tests.py',),
          replace('tools/run_tests.py', '    for port in (E2E_PORT, E2E_EMPTY_PORT):', '    for port in (E2E_PORT,):'),
          'test_the_runner_wants_both_ports_free_before_the_click_tests'),
    Probe('Der Server der neuen Installation bekommt doch die Demostudie', 'projekt',
          ('frontend/playwright.config.js', 'tools/werkzeugtests/test_klicktests.py'),
          replace('frontend/playwright.config.js', "EEG_E2E_DEMO: '0', ", ''),
          'test_config_helpers_and_runner_name_the_same_ports'),
    Probe('Eine neue Meldung des Servers bekommt keinen deutschen Text', 'backend', ('backend/eeg_api/server_messages.py',),
          replace('backend/eeg_api/server_messages.py',
                  '    "This subject already has an account.": "Dieser Proband hat schon ein Konto.",\n', ''),
          'test_every_message_of_the_server_has_a_german_text', ('eeg_api.tests.test_iteration27',)),
    Probe('Die Spalte „Ersteller“ der Seiten ist wieder leer', 'backend', ('backend/eeg_api/serializers/page.py',),
          replace('backend/eeg_api/serializers/page.py',
                  "fields = ['id', 'name', 'category', 'description', 'scope', 'components', 'creator']",
                  "fields = ['id', 'name', 'category', 'description', 'scope', 'components']"),
          'test_every_list_names_who_created_an_entry', ('eeg_api.tests.test_iteration27',)),
    Probe('Antworten von zu Hause erscheinen im Export als im Labor ausgefüllt', 'backend',
          ('backend/eeg_api/services/export_rows.py',),
          replace('backend/eeg_api/services/export_rows.py',
                  '    if place in from_home and from_home[place] == answer_mark(value.value):', '    if False:'),
          'test_answers_from_home_have_their_own_source_until_somebody_changes_them', ('eeg_api.tests.test_iteration27',)),
    Probe('Ein Spaltenkopf bekommt wieder einen fest eingebauten Namen („Session/Locations“)', 'frontend',
          ('frontend/src/views/events/EventManagementView.vue',),
          replace('frontend/src/views/events/EventManagementView.vue',
                  ':title="$t(\'views.events.session_locations\')"', 'title="Session/Locations"'),
          'Spaltenköpfe mit fest eingebautem Namen'),
    Probe('Eine Wiederherstellung wird ohne den eingetippten Namen bestellt', 'backend', ('backend/eeg_api/views/backups.py',),
          replace('backend/eeg_api/views/backups.py', "        if data.get('confirm') != name:", "        if False:"),
          'test_a_restore_is_ordered_with_the_name_typed_and_can_be_cancelled', ('eeg_api.tests.test_iteration28',)),
    Probe('Der Start führt eine bestellte Wiederherstellung nicht mehr aus', 'backend', ('start.bat',),
          replace('start.bat', 'venv\\Scripts\\python.exe manage.py restore_backup --pending\n', ''),
          'test_the_start_runs_the_order_first', ('eeg_api.tests.test_iteration28',)),
    Probe('Die Content-Security-Policy erlaubt wieder eval', 'backend', ('backend/core/settings.py',),
          replace('backend/core/settings.py', "    'script-src': [CSP.SELF, CSP.UNSAFE_INLINE],",
                  "    'script-src': [CSP.SELF, CSP.UNSAFE_INLINE, CSP.UNSAFE_EVAL],"),
          'test_the_policy_of_the_app', ('eeg_api.tests.test_iteration28',)),
    Probe('Der Rahmen der Add-ons darf ins Internet', 'backend', ('backend/core/urls.py',),
          replace('backend/core/urls.py', "'connect-src': [CSP.NONE], 'form-action'", "'connect-src': ['*'], 'form-action'"),
          'test_the_page_for_addons_is_sealed_and_the_app_stays_without_eval', ('eeg_api.tests.test_iteration73',)),
    Probe('Add-ons bekommen Aufnahmen ohne das eigene Recht', 'backend', ('backend/eeg_api/views/analysis_builder.py',),
          replace('backend/eeg_api/views/analysis_builder.py',
                  "class AnalysisRecordingDataView(APIView):\n    permission_area = RECORDING_AREA",
                  "class AnalysisRecordingDataView(APIView):\n    permission_area = 'analyses'"),
          'test_the_right_follows_the_analysis_builder_and_can_be_set_apart', ('eeg_api.tests.test_iteration73',)),
    Probe('Das Python-Paket nimmt auch veränderte Dateien', 'backend', ('backend/eeg_api/services/python_pack.py',),
          replace('backend/eeg_api/services/python_pack.py', "digest.hexdigest() != entry['sha256']", 'False'),
          'test_a_changed_file_is_never_taken', ('eeg_api.tests.test_iteration73',)),
    Probe('Hochgeladene HTML-Dateien laufen wieder als Seite der App', 'backend', ('backend/core/urls.py',),
          replace('backend/core/urls.py', 'response._csp_config = MEDIA_SANDBOX if kind in ACTIVE_CONTENT else {}',
                  'response._csp_config = {}'),
          'test_uploaded_files_a_browser_would_run_open_in_a_sandbox', ('eeg_api.tests.test_iteration28',)),
    Probe('Die Reiter einer Studie sind wieder einfache Knöpfe', 'frontend', ('frontend/src/views/events/EventDetailView.vue',),
          replace('frontend/src/views/events/EventDetailView.vue',
                  '<BaseTabs :modelValue="active" :tabs="tabs" :label="$t(\'views.events.tabs_label\')" id-prefix="study" '
                  '@update:modelValue="choose" />',
                  '<div class="tabs"><button type="button" class="tab-btn" @click="choose(\'details\')">{{ '
                  '$t(\'views.events.tabs_label\') }}</button></div>'),
          'Reiter ohne Rolle'),
    Probe('Eine Zahl in docs/TESTS.md wird von Hand geändert', 'projekt', ('docs/TESTS.md',),
          replace_regex('docs/TESTS.md', r'<!--n:klick_tests-->\d+<!--/n-->', '<!--n:klick_tests-->999<!--/n-->'),
          'test_numbers_in_tests_md_are_current'),
    Probe('Ein Knopf hängt an einem Text, der leer beginnt (immer grau)', 'frontend',
          ('frontend/src/views/admin/BackupView.vue',),
          replace('frontend/src/views/admin/BackupView.vue', ':disabled="!!busy" data-testid="backup-now"',
                  ':disabled="busy" data-testid="backup-now"'),
          'yes/no attributes are not bound to a text that starts empty'),
    Probe('Ein Werkzeug lässt sich nicht mehr laden, seine Tests fallen still weg', 'projekt', ('tools/hilfepaket.py',),
          replace('tools/hilfepaket.py', 'import zipfile\n', 'import zipfile\nimport ein_paket_das_es_nicht_gibt\n'),
          'werkzeugtests.test_update'),
    Probe('Die Passwortregeln der Einstellungen werden umgangen', 'backend', ('backend/core/settings.py',),
          replace('backend/core/settings.py', "'NAME': 'eeg_api.password_policy.PolicyPasswordValidator',",
                  "'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',"),
          'test_no_open_cross_site_access_and_strong_passwords', (SAFETY,)),
    Probe('Der erste Administrator darf einen zu kurzen Benutzernamen haben', 'backend', ('backend/eeg_api/views/auth.py',),
          replace('backend/eeg_api/views/auth.py', "        if username_problems(username):\n"
                  "            raise ValidationError({'username': username_problems(username)})\n", ''),
          'test_the_first_administrator_follows_the_rules_too', ('eeg_api.tests.test_iteration29',)),
    Probe('Persönliche Einstellungen nehmen jeden Wert an', 'backend', ('backend/eeg_api/preferences.py',),
          replace('backend/eeg_api/preferences.py', '        elif value not in CHOICES[key]:', '        elif False:'),
          'test_unknown_settings_and_values_are_refused', ('eeg_api.tests.test_iteration29',)),
    Probe('"Lernpfad aufräumen" löscht auch Fragen anderer Konten', 'backend', ('backend/eeg_api/services/learning.py',),
          replace('backend/eeg_api/services/learning.py', "MetaDataDefinition.objects.filter(_named(), created_by=user)",
                  "MetaDataDefinition.objects.filter(_named())"),
          'test_only_own_entries_with_the_prefix_go', ('eeg_api.tests.test_iteration29',)),
    Probe('Ein Rundgang springt weiter, obwohl der Schritt schon erledigt war', 'frontend', ('frontend/src/utils/tours.js',),
          replace('frontend/src/utils/tours.js', '  return Boolean(now) && !before', '  return Boolean(now)'),
          'only a change to "done" while the step is shown goes on by itself'),
    Probe('LabRecorder wird ohne Fernsteuerung gestartet', 'engine', ('engine/labrecorder_app.py',),
          replace('engine/labrecorder_app.py', '        "RCSEnabled=1",\n', ''),
          'test_the_configuration_turns_the_remote_control_on_and_names_the_folder', ('test_iteration29',)),
    Probe('Das Setup landet nicht mehr im Projektordner', 'projekt', ('tools/installer_bauen.py',),
          replace('tools/installer_bauen.py', "        goal = self.root / ROOT_INSTALLER\n",
                  "        goal = self.root / 'build' / ROOT_INSTALLER\n"),
          'test_the_finished_setup_lands_in_the_project_folder'),
    Probe('„Nichts davon“ lässt sich mit anderen Antworten mischen', 'backend', ('backend/eeg_api/services/answer_values.py',),
          replace('backend/eeg_api/services/answer_values.py', "    if alone and len(ticked) > 1:\n",
                  "    if alone and len(ticked) > 99:\n"),
          'test_an_answer_that_combines_it_with_others_is_refused', ('eeg_api.tests.test_iteration30',)),
    Probe('Der Runner wählt bei „Nichts davon“ die anderen Antworten nicht ab', 'frontend',
          ('frontend/src/utils/metadataValues.js',),
          replace('frontend/src/utils/metadataValues.js', "  else if (alone.includes(option)) next = [option]\n", ''),
          'the runner does the same'),
    Probe('Der Fragebogen für zu Hause lässt „Nichts davon“ neben anderen Antworten stehen', 'frontend',
          ('backend/eeg_api/resources/fragebogen.html',),
          replace('backend/eeg_api/resources/fragebogen.html', "    else if (alone.indexOf(option) >= 0) next = [option]\n", ''),
          'clears the others, ticking another clears it'),
    Probe('Der Laborstandard der Darstellung wird übergangen', 'backend', ('backend/eeg_api/preferences.py',),
          replace('backend/eeg_api/preferences.py', "    for layer in (base, stored):", "    for layer in (stored,):"),
          'test_accounts_without_a_choice_follow_the_standard', ('eeg_api.tests.test_iteration30',)),
    Probe('Ein importiertes Formular nimmt eine gleichnamige Frage mit anderen Einstellungen', 'backend',
          ('backend/eeg_api/services/form_exchange.py',),
          replace('backend/eeg_api/services/form_exchange.py', "        if mine != theirs:\n            return False\n", ''),
          'test_the_import_uses_equal_questions_and_renames_changed_ones', ('eeg_api.tests.test_iteration30',)),
    Probe('Die Vorschau eines Formularimports legt das Formular schon an', 'backend', ('backend/eeg_api/views/form_exchange.py',),
          replace('backend/eeg_api/views/form_exchange.py', "        if str(data.get('dry_run', '')).lower() in ('1', 'true'):",
                  "        if str(data.get('dry_run', '')).lower() in ('never',):"),
          'test_a_dry_run_writes_nothing_and_says_what_would_happen', ('eeg_api.tests.test_iteration30',)),
    Probe('Die Kopie eines Formulars macht alle Fragen zur Pflicht', 'backend', ('backend/eeg_api/services/form_exchange.py',),
          replace('backend/eeg_api/services/form_exchange.py', "'required': bool(link.is_required),", "'required': True,"),
          'test_a_copy_uses_the_same_questions_and_keeps_required', ('eeg_api.tests.test_iteration31',)),
    Probe('Die Kategorie einer Frage geht in der Formulardatei verloren', 'backend',
          ('backend/eeg_api/services/form_exchange.py',),
          replace('backend/eeg_api/services/form_exchange.py',
                  "'category': definition.category.name if definition.category_id else ''}", "'category': ''}"),
          'test_the_category_travels_by_name', ('eeg_api.tests.test_iteration31',)),
    Probe('Die Sicherungserinnerung übergeht den Abstand der automatischen Sicherung', 'backend',
          ('backend/eeg_api/services/backups.py',),
          replace('backend/eeg_api/services/backups.py', "    return max(7, 2 * int(current.auto_backup_days or 1))",
                  "    return 7"),
          'test_at_least_seven_days_and_twice_the_interval', ('eeg_api.tests.test_iteration31',)),
    Probe('Eine Aufnahme startet auch bei fast vollem Laufwerk', 'engine', ('engine/labrecorder.py',),
          replace('engine/labrecorder.py', '    level = "error" if free < SPACE_ERROR_BYTES else',
                  '    level = "error" if free < 0 else'),
          'test_levels_follow_the_free_space', ('test_iteration32',)),
    Probe('Die Kategorielisten zählen die Einträge nicht mehr', 'backend', ('backend/eeg_api/views/category.py',),
          replace('backend/eeg_api/views/category.py',
                  "        total = total + Coalesce(Subquery(count, output_field=IntegerField()), Value(0))\n", ''),
          'test_the_page_list_counts_the_entries_of_each_category', ('eeg_api.tests.test_iteration33',)),
    Probe('"Lernpfad aufräumen" löscht einen Stimulus, den eine echte Playlist braucht', 'backend',
          ('backend/eeg_api/services/learning.py',),
          replace('backend/eeg_api/services/learning.py',
                  "        return obj.playliststimulus_set.exclude(playlist__in=found['playlists']).exists()\n",
                  "        return False\n"),
          'test_what_real_work_still_uses_stays', ('eeg_api.tests.test_iteration34',)),
    Probe('Jeder darf die Analysen anderer ändern und löschen', 'backend', ('backend/eeg_api/views/analysis_builder.py',),
          replace('backend/eeg_api/views/analysis_builder.py',
                  "        if entry.created_by_id != user.id and not user_can(user, self.permission_area, 'delete'):",
                  "        if False:"),
          'test_own_analyses_with_reading_rights_only', ('eeg_api.tests.test_iteration35',)),
    Probe('Der Analysebaukasten mittelt still über weniger Fragen', 'seiten', ('frontend/src/utils/analysisBuilder/compute.js',),
          replace('frontend/src/utils/analysisBuilder/compute.js', 'return filled.length < needed ? null : calculate(filled)',
                  'return calculate(filled)'),
          'a missing value leaves the new column empty',
          ('tests/unit/safety/analysis-builder.test.js',)),
    Probe('Ein Analyse-Add-on ohne eeg.analysis wird angenommen', 'backend', ('backend/eeg_api/services/analysis_addons.py',),
          replace('backend/eeg_api/services/analysis_addons.py', "    if language == 'js' and not _ANALYSIS_CALL.search(code):",
                  "    if False:"),
          'test_what_cannot_run_is_refused', ('eeg_api.tests.test_iteration36',)),
    Probe('Der LabChart-Leser übersieht die Kommentare', 'frontend', ('frontend/src/addons/analysis/labchart-text.html',),
          replace('frontend/src/addons/analysis/labchart-text.html',
                  "    } else if (comment && byComment) {\n      start(time, comment)\n", "    } else if (false) {\n"),
          'the LabChart example reads blocks and comments'),
    Probe('Das Testzentrum startet Tests auch für fremde Rechner', 'backend', ('backend/eeg_api/views/test_centre.py',),
          replace('backend/eeg_api/views/test_centre.py', 'if not test_centre.is_this_computer(request):', 'if False:'),
          'test_only_with_the_right_and_only_from_this_computer',
          ('eeg_api.tests.test_iteration38.TestCentreTests',)),
    Probe('Ein Entwurf der Laboranleitungen ist für alle sichtbar', 'backend', ('backend/eeg_api/views/lab_guides.py',),
          replace('backend/eeg_api/views/lab_guides.py', '            guides = guides.filter(published=True)\n',
                  '            guides = guides.all()\n'),
          'test_a_draft_is_only_seen_by_those_who_write', ('eeg_api.tests.test_iteration46.LabGuideTests',)),
    Probe('Eine Störung ohne Ende lässt den ganzen Rest der Messung weg', 'backend',
          ('backend/eeg_api/services/signal_markers.py',),
          replace('backend/eeg_api/services/signal_markers.py',
                  '    if begin is not None:\n        windows.append((begin - buffer_s, begin + buffer_s))\n',
                  "    if begin is not None:\n        windows.append((begin - buffer_s, float('inf')))\n"),
          'test_start_and_end_a_moment_and_overlaps', ('eeg_api.tests.test_iteration54.DisturbanceRuleTests',)),
    Probe('Die Bandleistung rechnet über eine ausgelassene Störung hinweg', 'backend', ('backend/eeg_api/services/eeg_bands.py',),
          replace('backend/eeg_api/services/eeg_bands.py',
                  '        pieces = self._pieces(begin, end)\n',
                  '        pieces = [(begin, end)]\n'),
          'test_band_power_leaves_the_disturbance_out', ('eeg_api.tests.test_iteration54.DisturbanceFileTests',)),
    Probe('Eine Skala darf wieder beliebig viele Punkte haben', 'backend', ('backend/eeg_api/serializers/metadata.py',),
          replace('backend/eeg_api/serializers/metadata.py', '    MAX_SCALE_POINTS = 101', '    MAX_SCALE_POINTS = 100000'),
          'test_a_scale_may_run_from_0_to_100_but_not_further', ('eeg_api.tests.test_iteration54.WideScaleTests',)),
    Probe('Der Analysebaukasten speichert den Baustein „Umformen“ nicht mehr', 'backend',
          ('backend/eeg_api/views/analysis_builder.py',),
          replace('backend/eeg_api/views/analysis_builder.py', "'compute', 'reshape', 'summarize',", "'compute', 'summarize',"),
          'test_a_recipe_with_the_new_blocks_is_saved', ('eeg_api.tests.test_iteration54.BlockTests',)),
    Probe('Die Adressen des Labornetzes erscheinen auch ohne Labornetz', 'backend', ('backend/eeg_api/serializers/auth.py',),
          replace('backend/eeg_api/serializers/auth.py',
                  "    if not getattr(settings, 'EEG_LAN', False):\n        return {'on': False, 'addresses': [], "
                  "'participants': []}\n", ''),
          'test_the_app_learns_the_addresses_for_tablets_only_in_the_lab_network',
          ('eeg_api.tests.test_iteration62.LabNetworkTests',)),
    Probe('Das Hilfepaket bekommt jedes angemeldete Konto', 'backend', ('backend/eeg_api/views/support.py',),
          into_class('backend/eeg_api/views/support.py', 'HelpPackageView', '    auth_endpoint = True\n'),
          'test_a_role_without_the_administration_gets_no_package', ('eeg_api.tests.test_iteration62.HelpPackageTests',)),
    Probe('Die Beispielstudie wird ein zweites Mal angelegt', 'backend', ('backend/eeg_api/services/support.py',),
          replace('backend/eeg_api/services/support.py',
                  "    if action == 'create' and demo_state()['exists']:\n        raise SupportError('DEMO_EXISTS', 'The demo "
                  "study exists already.')\n", ''),
          'test_the_demo_study_is_made_and_removed_with_a_button', ('eeg_api.tests.test_iteration62.DemoDataTests',)),
    Probe('Gleiche Werte bekommen keinen mittleren Rang mehr (Spearman, Rangtests)', 'seiten',
          ('frontend/src/utils/analysisBuilder/numbers.js',),
          replace('frontend/src/utils/analysisBuilder/numbers.js', 'ranks[order[place].index] = (first + last) / 2 + 1\n',
                  'ranks[order[place].index] = place + 1\n'),
          'equal values share the middle rank',
          ('tests/unit/safety/analysis-statistics.test.js',)),
    Probe('Der Welch-Test rechnet mit den einfachen Freiheitsgraden', 'seiten',
          ('frontend/src/utils/analysisBuilder/significance.js',),
          replace('frontend/src/utils/analysisBuilder/significance.js',
                  '  const df = (partX + partY) ** 2 / (partX ** 2 / (x.length - 1) + partY ** 2 / (y.length - 1))\n',
                  '  const df = x.length + y.length - 2\n'),
          'Welch and the paired t test give the numbers of SciPy and R',
          ('tests/unit/safety/analysis-statistics.test.js',)),
    Probe('Mann-Whitney rechnet nie mehr exakt', 'seiten', ('frontend/src/utils/analysisBuilder/significance.js',),
          replace('frontend/src/utils/analysisBuilder/significance.js',
                  '  const exact = !ties.length && n1 < MAX_EXACT && n2 < MAX_EXACT\n', '  const exact = false\n'),
          'the rank tests are exact without ties',
          ('tests/unit/safety/analysis-statistics.test.js',)),
    Probe('Der Chi-Quadrat-Test vergisst die Korrektur nach Yates', 'seiten',
          ('frontend/src/utils/analysisBuilder/significance.js',),
          replace('frontend/src/utils/analysisBuilder/significance.js', '  const chi2 = yates ? corrected : plain\n',
                  '  const chi2 = plain\n'),
          'chi squared corrects a 2 x 2 table after Yates',
          ('tests/unit/safety/analysis-statistics.test.js',)),
    Probe('„Breit“ nimmt bei mehreren Zeilen einer Person nur die erste', 'seiten',
          ('frontend/src/utils/analysisBuilder/reshape.js',),
          replace('frontend/src/utils/analysisBuilder/reshape.js',
                  '  return numbers.length ? meanOf(numbers) : null\n',
                  '  return numbers.length ? numbers[0] : null\n'),
          '"wide" averages several rows of one person',
          ('tests/unit/safety/analysis-statistics.test.js',)),
    Probe('Eine Skala von 1 bis 5 wird zum Schieberegler', 'frontend', ('frontend/src/utils/metadataValues.js',),
          replace('frontend/src/utils/metadataValues.js', 'export const SLIDER_FROM_POINTS = 12',
                  'export const SLIDER_FROM_POINTS = 5'),
          'a scale is a slider from 12 points on'),
    Probe('Die Karte eines Rundgangs darf wieder außerhalb des Fensters stehen', 'frontend', ('frontend/src/utils/tours.js',),
          lambda root: (replace('frontend/src/utils/tours.js',
                                '    bottom: box.bottom + gap + pop.height <= view.height - margin && box.bottom + gap >= '
                                'margin,',
                                '    bottom: box.bottom + gap + pop.height <= view.height - margin,')(root)
                        and replace('frontend/src/utils/tours.js',
                                    '  const clampTop = (y) => Math.min(Math.max(margin, y), view.height - pop.height - '
                                    'margin)\n',
                                    '  const clampTop = (y) => y\n')(root)),
          'the card of a tour stays inside the window'),
    Probe('Im Labornetz wird jede Adresse ein Link und ein QR-Code (auch javascript:)', 'frontend',
          ('frontend/src/utils/support.js',),
          replace('frontend/src/utils/support.js',
                  "typeof address === 'string' && /^https?:\\/\\/[^\\s/\"'<>]+(:\\d+)?\\/?$/.test(address)",
                  "typeof address === 'string'"),
          'only http addresses of the server become links'),
    Probe('Die drei früheren Symbole bleiben auf dem Desktop liegen', 'projekt', ('tools/einrichten.py',),
          replace('tools/einrichten.py', "        return [*OLD_SHORTCUTS, *sorted(set(SHORTCUT_NAMES) - mine)]",
                  "        return []"),
          'test_a_symbol_of_an_older_version_is_replaced'),
    Probe('Das Desktop-Symbol überschreibt das Symbol des installierten Programms', 'projekt', ('tools/einrichten.py',),
          replace('tools/einrichten.py', "if other_program else SHORTCUT_NAME)", "if False else SHORTCUT_NAME)"),
          'test_the_symbol_is_called_eeg_framework_and_leaves_an_installed_program_alone'),
    Probe('Werkzeuge ohne Konsole öffnen für jedes Programm ein schwarzes Fenster', 'projekt', ('tools/starten.py',),
          replace('tools/starten.py', 'stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, close_fds=True)',
                  'stderr=subprocess.DEVNULL, creationflags=0, close_fds=True)'),
          'ohne CREATE_NO_WINDOW öffnet jedes Kind ein Fenster'),
    Probe('Das Fenster der Einrichtung antwortet ohne den Schlüssel des Starts', 'projekt', ('tools/lokalseite.py',),
          replace('tools/lokalseite.py',
                  "        if not self.key_ok():\n            return self.refuse(403, NO_KEY)\n"
                  "        return self.get(path)\n",
                  "        return self.get(path)\n"),
          'test_nobody_else_talks_to_the_window'),
    Probe('Das Labornetz startet aus dem Startmenü wieder im schwarzen Fenster', 'projekt', ('tools/installer/gemeinsam.iss',),
          replace('tools/installer/gemeinsam.iss',
                  'Filename: "{app}\\python\\pythonw.exe"; Parameters: "-E -s ""{app}\\tools\\fenster.py"" netz"',
                  'Filename: "{app}\\tools\\starten.bat"; Parameters: "netz"'),
          'startet noch eine .bat-Datei'),
    Probe('Das Labornetz öffnet ein zweites Fenster neben einem Server nur für diesen Rechner', 'projekt', ('tools/fenster.py',),
          replace('tools/fenster.py', "    if state == 'laeuft' and launcher.mode == 'netz' and not starten.http_json(",
                  "    if False and not starten.http_json("),
          'test_a_server_for_this_computer_only_gets_no_second_window_in_the_lab_network'),
    Probe('Das Hilfepaket aus dem Startmenü verschweigt sein Ergebnis', 'projekt', ('tools/hilfepaket.py',),
          replace('tools/hilfepaket.py', "    if no_console:\n        show(T(f'Das Hilfepaket ist fertig",
                  "    if False:\n        show(T(f'Das Hilfepaket ist fertig"),
          'test_without_a_console_the_result_is_a_dialog'),
    Probe('Die Liste der Vorlagen bleibt allen ohne Studienrecht verschlossen', 'backend',
          ('backend/eeg_api/views/templates.py',),
          replace('backend/eeg_api/views/templates.py', "    permission_any_areas = ('studies', 'metadata', 'triggers')\n", ''),
          'test_a_form_editor_without_studies_sees_and_adds_the_questionnaires',
          ('eeg_api.tests.test_iteration65.ReadyContentInPlaceTests',)),
    Probe('Ein fertiges Experiment nennt seinen Termin nicht', 'backend', ('backend/eeg_api/services/templates.py',),
          replace('backend/eeg_api/services/templates.py', "'page_group': page_group.id if page_group else None,",
                  "'page_group': None,"),
          'test_an_experiment_tells_the_assistant_its_appointment', ('eeg_api.tests.test_iteration65.ReadyContentInPlaceTests',)),
    Probe('Die Einstellungen nehmen unbekannte Bereiche zum Ausblenden an', 'backend',
          ('backend/eeg_api/views/system_settings.py',),
          replace('backend/eeg_api/views/system_settings.py',
                  "    if not isinstance(value, list) or any(module not in OPTIONAL_MODULES for module in value):",
                  "    if not isinstance(value, list):"),
          'test_only_known_parts_and_only_with_the_right_to_the_settings',
          ('eeg_api.tests.test_iteration65.HiddenModulesTests',)),
    Probe('Die Systemprüfung steht jedem offen, der Berichte sieht', 'backend', ('backend/eeg_api/views/test_centre.py',),
          replace('backend/eeg_api/views/test_centre.py',
                  "class SystemCheckView(APIView):\n    permission_area = 'test_centre'",
                  "class SystemCheckView(APIView):\n    permission_area = 'reports'"),
          'test_only_administrators', ('eeg_api.tests.test_iteration66.SystemCheckViewTests',)),
    Probe('Die Systemprüfung meldet fast vollen Platz als in Ordnung', 'backend', ('backend/eeg_api/services/system_check.py',),
          replace('backend/eeg_api/services/system_check.py',
                  "    return 'warn' if free < FREE_WARN else 'ok'\n", "    return 'ok'\n"),
          'test_free_space_ok_warn_error', ('eeg_api.tests.test_iteration66.SystemCheckPartsTests',)),
    Probe('Die Beispiele zeigen den Chi-Quadrat-Test nicht mehr', 'frontend', ('frontend/src/utils/analysisExamples.js',),
          replace('frontend/src/utils/analysisExamples.js',
                  "        { type: 'test', kind: 'chi2', first: 'sex', second: 'coffee' },\n", ''),
          'use every block, calculation, chart and test once'),
    Probe('Das Handbuch zeigt seine Pfeile wieder als Zeichen', 'frontend', ('frontend/src/utils/markdown.js',),
          replace('frontend/src/utils/markdown.js', '  return restore(arrowsAsIcons(emphasis(escapeHtml(source))))\n',
                  '  return restore(emphasis(escapeHtml(source)))\n'),
          'the manual and the guides draw their arrows as symbols'),
    Probe('Das Handbuch nennt einen Menüpunkt, den es in der App nicht gibt', 'frontend', ('docs/HANDBUCH.md',),
          replace('docs/HANDBUCH.md', '*Verwaltung → Sicherungen* → **Sicherung erstellen**',
                  '*Verwaltung → Datensicherung* → **Sicherung erstellen**'),
          'every bold name and every menu path is a text of the app'),
    Probe('Das Handbuch lädt ein Bild von einer fremden Adresse', 'frontend', ('frontend/src/utils/markdown.js',),
          replace('frontend/src/utils/markdown.js',
                  "  const url = match && options.image ? options.image(`${match[1]}/${match[2]}.png`) : ''\n",
                  "  const url = options.image ? target : ''\n"),
          'the app shows a picture only from docs/bilder'),
    Probe('Der Knopf „Zurück“ der Sitzung bekommt wieder einen Zeichenpfeil', 'frontend',
          ('frontend/src/views/session/SessionRunnerView.vue',),
          replace('frontend/src/views/session/SessionRunnerView.vue',
                  '<button class="btn-secondary" @click="goBackFromFinished"><AppIcon name="arrowLeft" />',
                  '<button class="btn-secondary" @click="goBackFromFinished">&larr;'),
          'pages, components and code use symbols of the app'),
]
LAYERS = ('projekt', 'frontend', 'backend', 'engine', 'seiten')


def more_probes():
    entries = json.loads((ROOT / 'tools' / 'sabotage_proben.json').read_text(encoding='utf-8'))
    return [Probe(entry['title'], entry['layer'], (entry['file'],), replace(entry['file'], entry['old'], entry['new']),
                  entry['expect'], (entry['test'],)) for entry in entries]


PROBES += more_probes()


def link_packages(copy, frontend):
    source, target = frontend / 'node_modules', copy / 'frontend' / 'node_modules'
    if not source.is_dir() or target.exists():
        return
    if os.name == 'nt':
        import _winapi
        _winapi.CreateJunction(str(source), str(target))
    else:
        target.symlink_to(source, target_is_directory=True)


def unlink_packages(copy):
    target = copy / 'frontend' / 'node_modules'
    if target.is_symlink():
        target.unlink()
    elif os.name == 'nt' and target.exists():
        try:
            os.rmdir(target)
        except OSError:
            pass


def remove_copy(copy):
    unlink_packages(copy)
    if not (copy / 'frontend' / 'node_modules').exists():
        shutil.rmtree(copy, ignore_errors=True)


def make_copy(target):
    if target.exists():
        remove_copy(target)
    target.mkdir(parents=True)
    for entry in ROOT.iterdir():
        if entry.name in ('test-results', 'node_modules', '.git', 'media', 'backups', 'outbox', 'lsl_recordings',
                          'python-paket', 'Claude outputs', 'cache', 'build') or entry.name.startswith('media_before_restore'):
            continue
        if entry.is_dir():
            shutil.copytree(entry, target / entry.name, ignore=COPY_IGNORE)
        elif entry.is_file() and not entry.name.endswith(('.zip', '.sqlite3', '.exe')):
            shutil.copy2(entry, target / entry.name)


def restore(copy, files):
    for name in files:
        original, copied = ROOT / name, copy / name
        if original.exists():
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, copied)
        elif copied.exists():
            copied.unlink()


def command_for(probe, copy, runner):
    if probe.layer == 'projekt':
        tools = not probe.files or any(name.startswith('tools/') for name in probe.files)
        return ([sys.executable, str(ROOT / 'tools' / 'project_checks.py')], ROOT,
                {'EEG_CHECK_ROOT': copy, 'EEG_SKIP_TOOL_TESTS': '0' if tools else '1'})
    if probe.layer == 'frontend':
        return ([runner.NODE or 'node', runner.node_script('vitest', 'vitest.mjs'), 'run', 'tests/unit/safety'],
                runner.FRONTEND, {'EEG_CHECK_ROOT': copy})
    if probe.layer == 'seiten':
        return ([runner.NODE or 'node', runner.node_script('vitest', 'vitest.mjs'), 'run', *probe.labels], copy / 'frontend', {})
    if probe.layer == 'engine':
        return ([str(runner.ENGINE_PY), '-m', 'unittest', *probe.labels], copy / 'engine',
                {'PYTHONPATH': copy / 'engine' / 'tests'})
    return [str(runner.BACKEND_PY), 'manage.py', 'test', *probe.labels, '--noinput'], copy / 'backend', {}


def available(layer, runner):
    if layer in ('frontend', 'seiten'):
        return runner.need_frontend()
    if layer == 'backend':
        return runner.need_backend()
    if layer == 'engine':
        return runner.need_engine()
    return True, '', None


def run(run_dir, interactive=False, runner=None):
    log = run_dir / 'selbsttest.log'
    copy = run_dir / 'selbsttest-kopie'
    print('\nSelbsttest: In eine KOPIE des Projekts werden nacheinander typische Fehler eingebaut. Nach jedem Fehler')
    print('läuft nur der Test, der ihn finden muss. Das echte Projekt wird nicht verändert.\n')
    print(f'Kopie anlegen: {copy}')
    make_copy(copy)
    link_packages(copy, runner.FRONTEND)

    baseline, red_tests = {}, set()
    for layer in LAYERS:
        ok, why, fix = available(layer, runner)
        if not ok:
            baseline[layer] = f'übersprungen: {why} {runner.fix_hint(fix)}'.strip()
            continue
        labels = sorted({label for probe in PROBES if probe.layer == layer for label in probe.labels})
        dummy = Probe('Ausgangslage', layer, (), None, '', tuple(labels))
        command, cwd, env = command_for(dummy, copy, runner)
        print(f'\nAusgangslage {layer}: läuft ...')
        with open(log, 'a', encoding='utf-8') as handle:
            handle.write(f'\n\n######## Ausgangslage {layer} ########\n')
        code, lines = runner.run_command(command, cwd, runner.child_env(**env), log, 3600, echo=False)
        if code == 0:
            baseline[layer] = ''
            print('  -> grün')
            continue
        baseline[layer] = 'rot (schon ohne eingebauten Fehler, erst die normalen Tests reparieren)'
        print(f'  -> {baseline[layer]}')
        if layer == 'backend':
            red_tests |= {m.group(1) for m in (re.match(r'^(?:FAIL|ERROR): \S+ \(([\w.]+)\)', line) for line in lines) if m}

    for number, probe in enumerate(PROBES, start=1):
        print(f'\n[{number}/{len(PROBES)}] {probe.title} ...', end=' ', flush=True)
        state = baseline.get(probe.layer, '')
        blocked = any(label.startswith(red) or red.startswith(label) for label in probe.labels for red in red_tests)
        if state.startswith('übersprungen') or blocked or (probe.layer == 'backend' and state and not red_tests):
            probe.status = 'übersprungen'
            probe.detail = state if state.startswith('übersprungen') else 'dieser Test ist schon ohne eingebauten Fehler rot'
            print(probe.status)
            continue
        restore(copy, probe.files)
        try:
            applied = probe.mutate(copy)
        except (OSError, ValueError) as exc:
            applied, probe.detail = False, str(exc)
        if not applied:
            probe.status = 'nicht anwendbar'
            probe.detail = probe.detail or 'die Stelle im Code gibt es nicht mehr, tools/sabotage.py anpassen'
            print(probe.status)
            restore(copy, probe.files)
            continue
        command, cwd, env = command_for(probe, copy, runner)
        with open(log, 'a', encoding='utf-8') as handle:
            handle.write(f'\n\n######## Probe {number}: {probe.title} ########\n')
        started = time.time()
        code, lines = runner.run_command(command, cwd, runner.child_env(**env), log, 3600, echo=False)
        probe.seconds = time.time() - started
        output = '\n'.join(lines)
        if code != 0 and probe.expect in output:
            probe.status = 'erkannt'
        elif code != 0:
            probe.status = 'rot, anderer Grund'
            probe.detail = f'Test schlug fehl, nennt aber "{probe.expect}" nicht, Protokoll prüfen'
        else:
            probe.status = 'NICHT erkannt'
            probe.detail = 'der Test blieb grün: diese Art Fehler würde niemand bemerken'
        restore(copy, probe.files)
        print(f'{probe.status} ({probe.seconds:.0f} s)')

    remove_copy(copy)
    return report(run_dir, baseline)


def report(run_dir, baseline):
    width = 78
    caught = [p for p in PROBES if p.status == 'erkannt']
    blind = [p for p in PROBES if p.status == 'NICHT erkannt']
    other = [p for p in PROBES if p.status not in ('erkannt', 'NICHT erkannt')]
    out = ['', '=' * width, ' Ergebnis: Selbsttest (absichtlich eingebaute Fehler)', '=' * width]
    for probe in PROBES:
        out.append(f' {probe.status:<20} {probe.layer:<9} {probe.title[:46]}')
        if probe.detail and probe.status != 'erkannt':
            out.append(f'{"":31}{probe.detail}')
    out.append('-' * width)
    out.append(f' {len(caught)} von {len(PROBES)} eingebauten Fehlern wurden von den Tests gefunden.')
    if blind:
        out.append(f' {len(blind)} Fehler blieben UNBEMERKT: Dort ist das Sicherheitsnetz blind. Bitte einen Test ergänzen.')
    if other:
        out.append(f' {len(other)} Probe(n) ohne Aussage (übersprungen / nicht anwendbar / anderer Grund), siehe oben.')
    for layer, state in baseline.items():
        if state:
            out.append(f' Ausgangslage {layer}: {state}')
    out.append(f' Protokoll: {run_dir / "selbsttest.log"}')
    out.append('=' * width)
    text = '\n'.join(out)
    print(text)
    (run_dir / 'zusammenfassung.txt').write_text(text + '\n', encoding='utf-8')
    try:
        (run_dir.parent / 'letzter-lauf.txt').write_text(text + '\n', encoding='utf-8')
    except OSError:
        pass
    if blind:
        return 1
    return 0 if len(caught) == len(PROBES) else 2
