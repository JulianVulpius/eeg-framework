# Development guide (ENTWICKLUNG)

This guide is for people who work on the code of the EEG Framework. It explains how the parts fit together and,
above all, **why** they are built the way they are. The code itself carries no comments (only a few switches for
checking tools such as `noqa`, without any text behind them): the reasons live here, the steps for users in the manuals
([`HANDBUCH.md`](HANDBUCH.md), [`MANUAL.md`](MANUAL.md)), how to get a copy running in
[`DEVELOPER.md`](DEVELOPER.md), the tests in [`TESTS.md`](TESTS.md), the data model in
[`datamodel.md`](datamodel.md).

When you change a part, change its entry here as well - this file is the comment of the code.

## 1. The parts

| Part | Folder | Technique | Port | Job |
|---|---|---|---|---|
| Backend | `backend/` | Django 6 + Django REST framework, SQLite or PostgreSQL | 8000 | data, rights, reports, exports, backups; in an installed copy and in lab network mode it also serves the built web app (waitress, `serve.py`) |
| Engine | `engine/` | FastAPI + uvicorn | 8001 | everything with timing and devices: markers, LSL (Lab Streaming Layer), LabRecorder, Unicorn EEG, smartwatch and heart rate sources, live view |
| Web app | `frontend/` | Vue 3, vue-i18n, Chart.js, Vite | 5173 (development) | the whole user interface; in an installed copy it is built (`frontend/dist`) and served by the backend |
| Tools | `tools/` | Python standard library only | 8010-8039 | start in a window of its own, setup, tests, help package, setup programs |

Why three parts: the engine has to answer within milliseconds while a session runs (markers to LSL), and it must
keep running when the backend is busy with an export. Devices and LSL need native libraries (liblsl) that the
backend should not depend on. The web app talks to both; the backend never waits for the engine.

Why SQLite is the default: most labs have one computer that runs the sessions. SQLite needs no installation, no
service and no administrator rights, a backup is a copy of one file, and the whole program can be installed per user.
Tablets join over the lab network (`start.bat lan`, waitress) instead of a central server.

Several lab computers share a PostgreSQL server. Every one of them runs the whole program (backend, engine, web app);
only the backend talks to the database, and uploaded files lie in a shared folder. The browser has to stay on
`localhost`: a page served by another computer may not talk to the engine of this one without a secure context
(Local Network Access of Chrome and Edge), and markers must not travel through the network. The same code runs on both
databases; what differs is in `core/server_mode.py`, `services/portable.py` and `services/server_link.py`.

Why only the standard library in `tools/`: these programs must run when nothing else works yet - before the setup,
with missing packages, in a fresh installation - so they can say what is missing.

## 2. Working on the code

* **Setup:** `setup.bat` (or `EEG-Framework-Dev-Installer.exe` without a project folder). It creates the Python
  environments, installs the packages, migrates the database, installs the test browser and puts one symbol on the
  desktop, *EEG Framework*, with the logo of the app (`tools/symbole/app.ico`); when an installed copy already
  owns that name it is called *EEG Framework (Projektordner)*, so neither overwrites the other. The symbol opens the app window; when the setup is not complete
  (environments or packages do not match `requirements.txt` / `package-lock.json`) it opens the setup window first
  and starts the app afterwards (`tools/fenster.py`, `einrichten.quick_missing`). The symbol points to
  `pythonw.exe` of the Python installation, not of `backend\venv`: it starts even when the environments are missing,
  and the check through `test.bat` (which runs in the venv) expects the same target as the setup.
* **Start:** the symbol or `start.bat` (development servers with reload), `start.bat lan` for tablets.
* **Tests:** in the app *Verwaltung → Testzentrum → Testseite öffnen*, or `test.bat`. After every change the
  quick test, before a release everything. [`TESTS.md`](TESTS.md) says what each suite checks.
* **Git stays clean:** everything a test run, a build or the running app writes is in `.gitignore`
  (`test-results/`, `build/`, the reports of the click tests, coverage, database, media, backups, logs, setup
  files). A project check, which also runs before every commit (`tools/githooks/pre-commit`), lists every file
  `git add -A` would take that looks generated (`.sqlite3`, `.log`, `.exe`, `.zip`, `.xdf`, such folders) and stops.
* **One framework, no development mode:** the project folder runs exactly the app that gets installed - no label in
  title or header. Developers work on it and extend it; only the tests exist just in the project folder. The test page
  and the setup window carry their own symbols (`testen.ico`, `einrichten.ico`) so they are told apart in the taskbar.
* **No comments, only switches:** what is left in the code are switches for checking tools - `# noqa: E402`
  (imports after `sys.path` is set), `# noqa: F401` (imports for their effect), `# noqa: E731`, `# pragma: no cover`
  and `# type: ignore` - and markers a tool reads (`/*EEG-DATEN*/` in `resources/fragebogen.html`, the number markers
  in `TESTS.md`). The lines of `.env.example` are the manual of that file and stay. A broad `except Exception` is
  always on purpose: the app has to start even when the automatic backup fails (`services/backups.py`); every
  problem of the database is the answer of the check (`services/system_check.py`); the help package must be written
  even when a table is missing (`management/commands/support_info.py`); a tool without a console has to say an
  error on its page or in its window and must still stop (`tools/fenster.py`, `starten.py`, `hilfepaket.py`,
  `einrichtfenster.py`); the language falls back to the environment (`tools/paket.py`); a broken tool shows up as a
  red check, not as a crash (`tools/project_checks.py`).
* **Languages:** every text of the app is in `frontend/src/locales/de.json` and `en.json` (same keys). The tools
  (setup window, test page) follow the language of Windows (`tools/paket.py: german`); an installed copy follows the
  language chosen in its setup. Steps and logs of the test runner stay German because the test page and the test
  centre read them.
* **Symbols:** the app draws its own symbols (`frontend/src/utils/icons.js`, on the grid of the logo). No emoji and
  no characters as symbols (arrows, ticks, crosses) in code; texts may contain arrows (`Verwaltung → Einstellungen`)
  - `IconText`, the manual and the guides draw them as symbols.
* **Files:** batch files keep Windows line endings; `.json`, `.bat`, `.js`, `.vue`, `.css` and `.html` are UTF-8
  without BOM; Inno Setup scripts and PowerShell scripts are UTF-8 with BOM (both read umlauts only then).
  `tools/project_checks.py` checks this before every commit (git hook) and in every test run.
  Research data and keys never go into git (`.gitignore`): media, recordings, backups, the outbox of e-mails,
  databases, `backend/.secret_key`, logs and test results. `.gitattributes` keeps batch files, PowerShell and Inno
  Setup scripts on Windows line endings and the git hook on Unix line endings.
* **Packages:** the versions are pinned in `backend/requirements.txt`, `engine/requirements.txt` and
  `frontend/package-lock.json`; backend and engine use the same numpy. The Windows wheel of `pylsl` contains liblsl -
  without it the engine still runs with LSL switched off. Optional: `bleak` for heart rate over Bluetooth (source
  *Herzfrequenz über Bluetooth*; `engine\venv\Scripts\python.exe -m pip install bleak`) and `coverage` for the
  coverage report of the tests (`backend\requirements-test.txt`, test.bat offers to install it).
* **Nothing that costs money:** every dependency, service and tool is free (GitHub Actions is free for public
  repositories). Paid code signing is left out on purpose; the manuals explain the Windows SmartScreen notice.
* **The front page of the repository:** `README.md` is English, because GitHub shows this file and most visitors of
  a public repository read English; `README.de.md` says the same in German, and each links to the other in its
  first line. Both are written for someone who only wants to use the program: the direct download link first
  (`releases/latest/download/<file>`, so nobody has to find the *Assets* of a release), six steps including the
  warnings of the browser and of Windows, then where the program explains itself; the part for developers comes
  last. The download links name no version, so they keep working after every release; a release marked
  *pre-release* is not the latest one, so releases are published as normal releases.
* **One document per reader:** what the program can do stands in `docs/FEATURES.md` / `FUNKTIONEN.md` (ordered by
  what somebody wants to do, one picture per function), how to install it in `INSTALLATION.en.md` /
  `INSTALLATION.md`, how to use it in `MANUAL.md` / `HANDBUCH.md`, how to work on it in `DEVELOPER.md` (short:
  commands and rules) and why it is built this way in this file. Every main folder has a `README.md` and a
  `README.de.md` (what it is, and that nothing has to be done there to use the program) because GitHub shows the
  file under the file list. The folders are not renamed for readability: start files, setup, installer, tests and
  manuals refer to these paths, and a rename would touch all of them for a cosmetic gain.
* **How the documents are written:** for the reader who has never seen the program. One term per thing, the name
  of a button exactly as on the screen, one step per sentence. No notes about earlier versions: a new reader cannot
  use them, and the history is in git. No sentence that only announces or sums up the next one. A word such as
  "only" or "first" stays where it changes what the reader does. `frontend/tests/unit/safety/doc-labels.test.js`
  checks that every menu path and button name in the user documents exists in the locale files;
  `tools/project_checks.py` checks every link and picture of the READMEs and of `docs/`.

## 3. Rights

The backend decides every request; the web app only hides what a user may not use. One place holds the rules:
`backend/eeg_api/permissions.py`.

* **Areas and levels.** A role gives a level per area: none < view < edit < delete. Reading needs *view*,
  creating and changing *edit*, deleting *delete*. With several roles the highest level per area counts. Every API
  view belongs to an area (`permission_area`, else `BASENAME_AREAS` by its router basename).
* **Work and administration.** The areas of the lab's work (studies, sessions, reports, export, subjects, personal
  data, stimuli, markers, forms, master data, categories, lab guides, analysis builder, add-ons, biosignals, import)
  and the administration, split into accounts, roles, settings, show/hide areas, backups, audit log and outbox, and
  the test centre. Why split: a lab hands out single duties (somebody makes backups, somebody else manages
  accounts) without making everybody an administrator. Nothing is hard-wired to "administrators only" - the
  administrator role simply has every right, and every right can be given to any role.
* **Add-ons with access to recordings** (`recording_addons`) is an area of its own because values of an EEG are more than a
  table. A role without an entry follows *analyses* (`FOLLOWS`), so existing roles keep working; *none* is stored
  explicitly. *view* runs such add-ons, *edit* adds them. Changing the Python package needs *settings*.
* **Parts of a study.** Every part of a study is an area of its own (`studies.general`, `studies.media`,
  `studies.gallery`, `studies.flow`, `studies.devices`, `studies.groups`, `studies.phases`, `studies.subjects`,
  `studies.staff`, `studies.roles`). The page shows them in five tabs (`views/events/EventDetailView.vue`: overview,
  design, subjects, team, details); a tab appears when at least one of its parts may be seen. A role without an entry for a part follows *studies*. The backend checks which
  fields a change touches (`require_field_rights`, `EVENT_FIELD_TABS`): changing the logo needs the media tab, the
  order of appointments the flow tab, and so on.
* **Own entries only.** For sessions and subjects a role can be limited to the rows the person created
  (`sessions.own`, `subjects.own`; `visible_sessions`, `visible_subjects`, `own_row_allowed`). Lists, exports and
  the study analysis use the same filter, so a limited person never sees the others' rows anywhere.
* **Dependent reading** (`IMPLIED_READ`): who uses an area may read what it needs (a session reads its study, its
  subject and its forms). Changing and deleting are never implied.
* **Study roles** give rights for one study or one group (areas *studies*, *sessions* and the tabs), on top of the
  global roles. Staff assignments and roles of an account can end on a date (`valid_until`, `role_valid_until`);
  after it they give nothing.
* **Nobody hands out more than they have** (`role_within`): a role, a study role or an assignment above the
  editor's own levels is refused, so the right to edit roles cannot be used to gain rights.
* **Roles of a new installation** (`migrations/0002_standard_data.py`, checked by `test_safety_net.py`):

  | Role | Rights |
  |---|---|
  | Administrator | everything; only the sign-in rules can be changed |
  | Studienleitung | delete: studies, sessions, subjects, stimuli, markers, forms, add-ons, biosignals; edit: master data, categories, personal data, lab guides, analysis builder, import; view: reports, export |
  | Versuchsleitung | edit: sessions, subjects, personal data, analysis builder, biosignals, import; view: studies, reports, stimuli, markers, forms, master data, categories, add-ons |
  | Nur Auswertung | edit: analysis builder (own analyses); view: studies, reports, export, subjects, stimuli, markers, forms, master data, categories, add-ons |

* Further rules: a start password must be changed before anything else; the kiosk (subject mode) may only do what
  the runner needs for one session; subject accounts only see *Meine Daten*; an administrator can look at the app
  with the rights of one role (*view as*) - that stays an administrator tool, because it is about checking roles.

## 4. Data that must not change afterwards

A session freezes what it shows when it starts (`services/snapshots.py`): pages, texts, forms and device settings
are copied into the session. Templates can then be changed or deleted, and every report still shows what the
subject really saw. The skeleton (study, group, appointment, subject) stays linked with `PROTECT`. Every snapshot
carries a `schema_version`. Deleting goes through a trash with retention (`services/trash.py`,
`services/retention.py`), and every change of research data is written to the audit log (`audit.py`,
`services/audit_log.py`; `created_by` / `changed_by` are filled by middleware).

## 5. Start, window and installed copy

* `tools/fenster.py` starts backend, engine and web app hidden and shows them in an app window of Edge or Chrome
  (app mode, its own browser profile). Closing the window stops everything; a Windows job object ends the parts
  even if the starter crashes. The test window is the one process allowed to leave that job (it must survive the
  app, because the start probe needs a closed app).
* An installed copy (`installation.json` in its folder) brings its own Python and keeps its data in
  `%LOCALAPPDATA%\EEG Framework\Daten`, never in the program folder. `tools/paket.py` repairs the paths of the
  environments at every start, so the folder may move. Before an update changes the database it is backed up; an
  older program refuses a newer database.
* Setup programs (`tools/installer`, built by `tools/installer_bauen.py`): the offline setup carries everything;
  `EEG-Framework-Installer.exe` downloads the package of its own release and checks its SHA-256 before it changes
  anything; `EEG-Framework-Dev-Installer.exe` installs Git, Python and Node.js with winget, clones the project and
  runs its setup. Both setups share one identity, so each can update the other. A release is built by
  `.github/workflows/release.yml` for a tag `v<version>` (the version is the file `VERSION`).

## 6. Decisions

The full list of decisions with their pros and cons is part of the project report. The ones that shape the code:

| Decision | Why | Given up |
|---|---|---|
| One lab computer: SQLite, per-user installation | no server, no administrator, backup = one file | – |
| Several lab computers: PostgreSQL beside SQLite, not instead of it | the single computer stays as simple as before | two databases to test, own ways for backup and restore |
| Every lab computer runs the whole program, only the database is shared | engine and markers stay local, no secure context needed | all computers need the same version |
| A backup always holds a SQLite file, also from the server | one format for backup, move to the server and back | a backup from the server takes longer than `pg_dump` |
| Changes between computer and server are ordered in the app and carried out at the next start | nothing writes to the database while it moves | one restart |
| Engine as a process of its own | marker timing independent of exports and reports | one more process to start (the starter does it) |
| LSL and LabRecorder for recordings | the standard of EEG labs, XDF files open everywhere | depends on liblsl (switched off cleanly when missing) |
| Devices: Unicorn EEG and smartwatches only for now | what the lab has; sources are plugins (`engine/sources`) | other devices need a new source |
| Frozen sessions (snapshots) | reports stay true when templates change | more data per session |
| Rights in the backend only, per area and level, with study roles and tabs | one place to check, configurable per lab | a larger role editor |
| App window (Edge/Chrome app mode) instead of a desktop toolkit | the same web app for the lab PC and the tablets | needs Edge or Chrome (always there on Windows 10/11) |
| Questionnaire for at home as one HTML file | no account, no internet, no server for subjects | answers come back as a file or code |
| Presentation and devices as a desk: clean at first, panels on demand | the page was cluttered; whoever wants everything open gets it with one click, and the browser remembers it | panels are narrow, long texts wrap |
| One page for devices and recording instead of two | whoever measures does not have to know beforehand whether a watch comes over LSL or not | old addresses are redirected |
| Participant window as an option, off by default, in the same browser process | no second program, no second login, the run survives when it is closed | both windows share one thread: the marker comes about 7 ms later and less evenly |
| Add-ons in sealed frames | studies can bring their own tasks and analyses safely | add-ons talk to the app only through messages |
| Add-ons may read recordings, one after the other, without a name | the questions of a thesis (ERP, HRV, quality) need the values; before, only exports could answer them | values of an EEG can identify a person: a right of its own, a visible badge |
| Libraries only as Python (Pyodide), as an optional package with fixed versions | one way for everything research uses (MNE, SciPy); works offline and sealed off; results can be repeated | 69 MB once per computer, 10-20 s for the first run |
| No Python directly on the computer and no internet for add-ons | code from an AI must not reach files or send data | what needs the disk or a GPU stays outside the app |
| No upload of own libraries for now | checking version, licence and safety costs more than it brings | a missing library needs a new package (`tools/python_paket.py`) |
| An example recording with a known solution instead of several practice recordings | the app can tell whether an AI calculated correctly | the example covers only the five topics |
| Three ways to save, each visible: builders at once, settings with a bar, dialogs with their button | nobody has to guess whether something is saved; leaving a page with open changes asks | three patterns instead of one |
| One search field per list, a click on the name opens, rare actions behind a menu | 20 lists work the same; before, every column had its own filter and every row up to seven icons | combining several exact filters needs the choice fields or a sorted column |
| Appointments, pages and forms are built on pages of their own, not in dialogs | room for the preview, an address to share, F1 and browser back work | one more page change |
| The design of a study shows groups as columns | order and crossover are visible at a glance; one place instead of four tabs | with more than four groups the page scrolls sideways |
| Settings stand where they act (backups, retention, frequency bands, categories) | whoever changes them is already there | no single page with everything |
| No charts on the start page, no drag and drop as the only way, no wizard | nothing a lab asked for; every function stays reachable with the keyboard | – |
| No comments in code, reasons in this guide | code stays short; one place to read why | the reason is not next to the line |
| AGPL-3.0-or-later | every further development, also as a web service, stays free | nobody may build a closed product on it |
| Releases on GitHub with a web, an offline and a developer setup | one small download for labs with internet, USB for the others | the release has to be built per version |

## 7. Configuration

All settings have defaults for a single laptop; override them with environment variables. The backend also
reads `backend/.env` (template with explanations: `backend/.env.example`; not committed).

| Variable | Where | Default | Meaning |
|---|---|---|---|
| `TRIGGER_UDP_HOST` / `TRIGGER_UDP_PORT` | engine | `127.0.0.1` / `1000` | Where trigger values are sent via UDP as long as no target was saved in the app (presentation, *Ziel ändern*) |
| `TRIGGER_LOG_DIR` | engine | `engine/logs` | Folder for the trigger CSV logs |
| `ENGINE_ALLOWED_ORIGINS` | engine | `http://localhost:5173`, `:8000` (also `127.0.0.1`) | Web pages allowed to talk to the engine; in lab network mode the addresses of this computer are added automatically (`engine/access.py`) |
| `ENGINE_ALLOW_REMOTE_TRIGGERS` | engine | `0` | `1` = accept trigger connections from other computers (not needed for the status pages on tablets) |
| `ENGINE_HOST` / `ENGINE_PORT` | engine | `0.0.0.0` / `8001` | Engine address (0.0.0.0 so a watch can reach the heart-rate hub) |
| `TRIGGER_LSL` | engine | `1` | `0` = do not push triggers into the LSL marker stream |
| `ENGINE_LSL` | engine | `1` | `0` = do not load pylsl at all (engine without LSL) |
| `LSL_RECORDING_DIR` | engine | `lsl_recordings` | Default folder LabRecorder writes to (the page *Geräte & Aufnahme* can override it) |
| `EEG_LSL_INCOMING_DIR` | backend | `lsl_recordings` | Folder the import reads XDF files from (same folder as above) |
| `LABRECORDER_EXE` | `start.bat lsl` | `tools\LabRecorder\LabRecorder.exe` | Where LabRecorder is installed |
| `ENGINE_RELOAD` | engine | `0` | `1` = restart the engine when its code changes (development only: a restart cuts the trigger connection) |
| `VITE_API_URL` / `VITE_ENGINE_URL` | frontend `.env` | API: unset (Vite proxy), engine: `http://localhost:8001/` | Only set the API URL if Django runs elsewhere |
| `DJANGO_SECRET_KEY` | backend | own random key per installation in `backend/.secret_key` | Only set it to use a key of your own |
| `DJANGO_DEBUG` | backend | on for the development servers, off for `serve.py` (`start.bat lan`) | Debug pages with details of errors; never on in a network |
| `DJANGO_ALLOWED_HOSTS` | backend | `localhost,127.0.0.1` | Host names the backend answers to (needed when `DJANGO_DEBUG=0`) |
| `EEG_EMAIL_MODE` | backend | `file` | `off` / `file` (.eml files in `outbox/`) / `console` / `smtp` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | backend | – | Mail server for `EEG_EMAIL_MODE=smtp` |
| `DEFAULT_FROM_EMAIL` / `EEG_EMAIL_DIR` | backend | `EEG Framework <noreply@localhost>` / `outbox` | Sender and folder of the .eml files |
| `EEG_APP_URL` | backend | network address in lab mode, else `http://localhost:5173` | Address in e-mails and on access sheets |
| `EEG_LAN` | backend + frontend | `0` | `1` = lab network mode (set by `start.bat lan`) |
| `EEG_PORT` | `serve.py` | `8000` | Port of the stable server (`start.bat lan`) |
| `EEG_BACKUP_DIR` | backend | `backups` | Folder of the backups (backup.bat, automatic backup, restore.bat) |
| `EEG_PYTHON_DIR` | backend | `python-paket` | Folder of the optional Python package for add-ons (`services/python_pack.py`) |
| `EEG_LOG_DIR` | backend | `backend/logs` | Error log `backend.log` (2 MB, 3 old files kept) |
| `EEG_DB_PATH` / `EEG_MEDIA_ROOT` | backend | `backend/db.sqlite3` / `media` | Other database / media folder (used by the click tests) |
| `EEG_FRONTEND_DIST` | backend | `frontend/dist` | Built frontend served by `serve.py` |
| `EEG_DB_HOST`, `EEG_DB_PORT`, `EEG_DB_NAME`, `EEG_DB_USER`, `EEG_DB_PASSWORD`, `EEG_DB_SSLMODE` | backend | – / `5432` / `eeg` / `eeg` / – / `prefer` | PostgreSQL server; wins over `server.json` (written by *Verwaltung → Server & Rechner*). `EEG_DB_PATH` wins over both |
| `EEG_SERVER_MEDIA_ROOT` | backend | – | Shared folder for uploaded files, used with `EEG_DB_HOST` |
| `EEG_PARTICIPANT_PORT` | `serve.py` | `8002` | Port of the entrance for participants (switched on under *Verwaltung → Einstellungen*) |
| `EEG_PUBLIC_URL` | backend | – | Address of a web server with https in front; used for invitations, e-mails, CSRF |
| `EEG_PROXY_ADDRESSES` | backend | – | Addresses or networks of that web server; forwarded headers count only from there |
| `EEG_SSO_HEADER`, `EEG_SSO_LABEL`, `EEG_SSO_SECOND_FACTOR` | backend | – / – / `0` | Sign-in with the university account, see [hochschul-login.en.md](hochschul-login.en.md) |

## 8. Trigger timing

* The browser sends each trigger over a persistent WebSocket; the engine forwards it via UDP immediately,
  timestamps it (wall clock + monotonic, ns) and writes it to `engine/logs/triggers_<date>.csv`.
  This CSV is the ground truth of what was sent and when.
* The engine acknowledges each trigger; the round-trip time is shown in the log. No confirmation within
  1 s → the trigger is flagged.
* A stimulus can have its own trigger code (*Stimuli → Trigger code*, e.g. 11 = happy, 12 = sad). It is sent
  instead of the generic start value, so the EEG file itself shows which condition began; the pre-flight list
  warns if such a code equals another role or hotkey value. Inside a trigger group every value must be unique.
* Stimulus durations are stored with millisecond precision. Audio/video use the media element's own
  clock and end event; image/text start triggers are sent after the frame has been painted, together
  with the photodiode square (if enabled). Use the photodiode to measure the remaining display latency
  of your setup.
* Everything that has to do with a frame goes through `useStageWindow` (`frame`, `later`, `cancel`), never through
  `requestAnimationFrame` directly: with the participant window the clock is that of the other window.
* Nothing else is redrawn in the frame in which a stimulus appears. The film strip, the sentence in the bar and the
  small view of the participant window follow `progress`, which is set 60 ms after the marker. That took 9 ms off the
  delay with the participant window. Keep it that way when you add something to the page.
* Measured in December 2026 in a container with two cores and a picture drawn by the processor (35 stimuli per run,
  time from the first frame with the stimulus to the marker; compare the rows, do not take the numbers as those of your
  lab):

  | Page | Panels | Mean | Spread (SD) |
  |---|---|---|---|
  | before the redesign | all | 20.0 ms | 4.2 ms |
  | main window | recording only | 18.4 ms | 3.3 ms |
  | main window | all open, EEG and pulse live | 20.1 ms | 3.4 ms |
  | participant window | recording only | 25.8 ms | 7.2 ms |
  | participant window | all open, EEG and pulse live | 31.1 ms | 6.1 ms |

  No marker was lost in any run. Both windows share one thread, so the participant window is no way to get a more exact
  marker.

## 9. Styling

All colours, font sizes, spacing, radii and shadows are defined once as CSS variables in
`frontend/src/assets/styles/base/variables.css`, for the light theme and the dark theme
(`<html data-theme="dark">`, switched in the menu under the user name; the choice is stored per browser).

- In components use the variables, never hard-coded colours: `color: var(--text-muted)`,
  `background: var(--surface-2)`, `border: 1px solid var(--border)`; status colours come as
  `--success` (fill), `--success-text`, `--success-subtle` (background) and `--success-border`.
- Shared building blocks live in `assets/styles/components/`: buttons (`btn-primary`, `btn-secondary`,
  `btn-ghost`, `btn-danger`, `btn-sm`, `btn-icon`), forms, tables and column filters, cards/panels/tabs,
  badges (`badge badge-success` ...), modals and toasts. Scoped `<style>` blocks only hold what is
  specific to one component.
- Pages that work like a desk (route `meta.fill`: presentation, devices) fill the window: no page margin, the menu becomes
  a narrow bar with icons, and `components/desk.css` gives the frame (`desk-head`, `desk-stage`, `desk-bar`). Their
  title stands in the row of the choices, so the rule of the title below does not apply to them. The panels at the right
  are `components/ui/PanelDock.vue`.
- The stimulus area of the presentation page stays black and the photodiode square pure white in
  both themes (hard-coded on purpose).
- Every page starts the same way (`layout/page.css`): the title is an `h1` (`page-title`, in a `page-header`
  when buttons stand beside it; lists get both from `CrudHeader`), the text under it is a `page-lead`, and the
  content follows 20 px below. No page centres itself, so the title stands at the same place on every page.
  The test `safety/appearance.test.js` keeps it that way.
- Hints and notes look the same everywhere (`components/notes.css`): `view-hint` for a notice inside a page,
  `hint` for small help text, `note note-info|success|warning|danger` for boxed messages.
- One filled button per area shows the main action (`btn-primary`); buttons in rows of a list are
  `btn-secondary btn-sm`. There is no second fill colour for buttons.
- A list wider than the window grows its frame (`table-container`) and the page scrolls sideways; the column
  with the row buttons stays at the right edge (`position: sticky`), so edit and delete are always in reach.
  The frame cannot scroll by itself: the filters of the column heads open below the table and would be cut off.
- Dates are written by `useFormatters()` (`formatDate`, `formatDay`, `formatTime`, from `utils/dates.js`) in
  the language of the app, never by `toLocaleString()` of the browser.
- A file is chosen with `components/ui/FileField.vue`; the file field of the browser is labelled in the
  language of Windows.
- The button of a list and the title of its dialog name the record ("New study", "Edit study"); the names come
  from `utils/recordNames.js`, not from the view.
- A column that says the same in every row is left out (`utils/creators.js` for the creator).
- Texts the app ships in the database are translated on display as long as nobody changed them
  (`utils/standardTexts.js`, `utils/modalities.js`).
- Pages a participant sees (route `meta.calm`: the running session, *Meine Daten → ausfüllen*) carry no menu and no top
  bar. What only the team needs, group and identifier included, stands in `RunnerMenu.vue`.
- A date or time is typed with `components/ui/DateInput.vue`, never with the date field of the browser: that one follows
  the language of Windows, so a German page showed mm/dd/yyyy. `iteration74.test.js` keeps it that way.
- An answer nobody gave is stored as empty, never as "no" or as the order in which the options happen to stand.
- The buttons of a dialog (`modal-actions`) stick to its lower edge, so *Speichern* is in reach in long dialogs too.
- Less important columns carry `col-extra` and disappear below 1100 px.
- Accessibility: form labels are linked to their fields automatically (`utils/a11yLabels.js`; write
  `for`/`id` yourself where a label belongs to several fields), icon-only buttons need an `aria-label`,
  search selects work with the keyboard (arrow keys, Enter, Escape), *Zum Inhalt springen* skips the menu.

## 10. Deleting data

Every delete opens the same dialog, which first asks the backend what would happen
(`GET <resource>/<id>/delete-preview/`): what is deleted with it, which entries only lose their link,
what blocks the delete, and how many files are affected. Study skeleton (event, group, phase, subject)
with sessions is protected; templates (pages, forms, devices, ...) can always be deleted because sessions
and device setups keep their snapshot. Files of deleted or replaced recordings go to `media/_trash/`
(empty it with `python manage.py cleanup_orphans --empty-trash`). Details: [`docs/datamodel.md`](datamodel.md).

## 11. Known limitations

* **Subject accounts** can fill in forms, text and media pages; uploads and device setups on subject pages
  stay with the study team. Study roles add rights but cannot take rights away (no "deny").
* **Subjects at home**: questionnaires travel as a file by e-mail (see above). There is no public
  web address where subjects register or take part - the framework is a program on the lab computer, not a web
  service. Media, documents with reading confirmation and add-ons are not part of the file.
* **E-mail**: mails are written in the request (no queue: with `smtp` a slow server delays the click); subjects
  cannot reset a forgotten password themselves (the study team resets it). Lab network mode has no HTTPS.
* **Heart-rate hub**: the live values can be recorded into a session (laptop clock, about 10-100 ms precision).
  For exact synchronisation use the LSL workflow (smartwatch bridge + LabRecorder).
* **LSL**: the app shows an overview of the values (thinned out for long streams, zoom for details), segment
  means and EEG band power (no filter, no artefact rejection, at most about 3 hours per stream at 250 Hz); real
  analyses (filtering, epochs, ERPs) are done outside the app with the exported script / BIDS dataset
  and pyxdf, MNE-Python or EEGLAB. The signal quality in the live view is a rough estimate, not an impedance
  measurement. The BIDS export sets the power line frequency to 50 Hz and leaves the EEG reference `n/a`. Without *Kopplungscode* the smartwatch bridge accepts values from any device in the network while it
  runs. A change of the LSL mode needs a restart of engine and LabRecorder (liblsl reads its configuration once).
* **Documents**: PDFs are shown inside the runner by the browser's own viewer; other formats (Word ...) only as
  download. A reading confirmation cannot be withdrawn in the app (it documents that the information was shown).
* **Add-ons** run in a sandboxed frame without network (no libraries from the internet, no browser storage, no
  dialogs); at most 300 KB of code and 15 MB of images/sounds. A faulty add-on cannot reach any data, but an
  endless loop can freeze the page: in Chrome and Edge the frame runs in the same process as the app, so the
  watchdog ("does not respond") cannot step in there - the check warns about `while(true)`, `for(;;)`
  and busy waiting, test new add-ons in the test run first, reload the runner if it happens (the session resumes).
  Results are stored as answers of the add-on's own form; changing an output's type adds a new question
  (old answers stay).
* **Add-ons of the analysis builder** run in a worker, so an endless loop does not freeze the page and *Abbrechen* always
  works. Only an add-on that touches `document` still runs in a frame of its own on the main thread. Limits: 40 million values per
  recording, 500 recordings, 5 minutes per recording, 30 s for a block (Python 3 minutes). Python in the browser has
  no threads and about 2-4 GB of memory at most. Results of an add-on are as good as its method: the app checks the sums only
  against the example recording.
* **Import / evaluation**: CSV and Excel .xlsx (not the old .xls, no password-protected files; only the first
  visible worksheet); no import of a whole database of another installation (use the backup for that; it replaces the data, two filled
  databases cannot be merged). The evaluation is descriptive (no tests, no plots); the state of the
  sessions is computed on every call of the session list, which takes a few seconds with thousands of sessions.
* **Analysis builder**: the ANOVA has no post-hoc comparisons, Kendall's tau is worked out up to 2000
  rows, disturbances are left out in the data source of the builder only (not in a join, not on the older
  evaluation page). **Ready tasks**: their markers are made in the browser (screen and sound delay are not
  measured - fine for sections, not for ERPs to the millisecond); the keys for disturbances work in the stimulus
  presentation, not while an add-on runs; "taking turns" is a rotation by the session number, not a Williams
  design; the settings of the tasks are labelled in German only.
* **Multi-modal synchronisation**: see [`docs/biomarker-sync-design.md`](biomarker-sync-design.md).
* **Tours** explain the app on the pages themselves; they need the elements they point at - when a
  page changes, a step is shown in the middle with a note instead of failing. The practice study is personal (other
  accounts do not see it, administrators do). The click tests start their own server; they need `npm install` and
  the test browser once.
* **Hands-on tours** create real entries; they wait for "dialog open" and "saved", not for the
  content typed. *Lernpfad aufräumen* removes only entries with the suggested prefix that the account created
  itself. LabRecorder is started by the app only on this computer; on another computer it is started there.
* **Several lab computers**: no work without the server (nothing is kept on the lab computer meanwhile, except the
  markers and pulse values of a running presentation). JSON fields come back from PostgreSQL with their keys in another
  order; nothing in the app depends on it. The connection is only encrypted when the server has a certificate.
* **Stable server**: plain HTTP like the development servers; one server process (waitress, 12 threads) is plenty
  for a lab, but not meant for the internet. From outside only behind a web server with https
  ([hochschul-login.en.md](hochschul-login.en.md)).
* **Access**: the TOTP secret of the second factor lies readable in the database, as with every TOTP server: it has to be
  calculated with. A backup therefore holds it too. A phone whose clock is off by more than 30 seconds gets no valid code.
  The lab network is told apart by addresses only; whoever is in the lab network counts as being in the lab.

## 12. Modules

What each module does and why, taken from the code when its comments moved here. Paths are relative to the
project folder.

### Backend

#### `backend/serve.py`

```text
Stable server of the lab network mode: Django under waitress (free, pure Python, made for
Windows) serves the API, the media files and the built frontend (frontend/dist) from one address.
start.bat lan starts it; the other computers and tablets open http://<this computer>:8000.

    venv\Scripts\python.exe serve.py              port 8000, reachable in the network
    set EEG_PORT=8080 & venv\Scripts\python.exe serve.py
    set EEG_LAN=0 & venv\Scripts\python.exe serve.py     only this computer (http://localhost:8000)

Debug pages are off (DJANGO_DEBUG=0); errors are written to this window and to backend/logs/backend.log.
The development servers (start.bat, start.bat lan dev) stay available for changes to the code.
```


### Backend: eeg_api

#### `backend/core/server_mode.py`

```text
Which database this computer uses. settings.py asks active() before Django is set up, so nothing here imports Django.

Order: EEG_DB_PATH (always the SQLite file: click tests, temporary copies) - EEG_DB_HOST - server.json, unless the
command is "test" (tests must never run against the server of a lab) - otherwise SQLite. server.json lies next to the
database file, in the data folder of an installed copy; it holds the password in plain text, readable for this account
only. It is ignored by git, left out of the setup programs and refused by the help package.

application_name carries version and computer name ("EEG Framework 1.1.0 LAB-A", at most 63 characters). That is how
the server knows who is connected without a table and without heartbeats. For this the connections of the stable
server stay open (CONN_MAX_AGE None, checked before use): an idle but open program must stay visible. The development
server opens a thread per request, there connections close after each request.
```

#### `backend/eeg_api/analysis/xdf_analysis.py`

```text
Analysis of the XDF recordings (LabRecorder) of an EEG Framework export.

Free tools only: Python 3.10+, pyxdf and numpy; MNE-Python is optional (EEG as.fif with markers).

    pip install pyxdf numpy                       (optional: pip install mne)
    python analysis/xdf_analysis.py               all.xdf files below files/ of the export
    python analysis/xdf_analysis.py files/S001    single files or folders
    python analysis/xdf_analysis.py --fif         also save every EEG stream as MNE.fif with the markers

Results (folder analysis/results/, CSV with ';' like the rest of the export):
    streams.csv        every stream of every file: type, channels, rate, samples, duration
    markers.csv        every marker: seconds from the start of the file, value and - when the export
                       contains markers.csv (presentation log) - the text of the stimulus
    segment_means.csv  mean of every channel of every numeric stream between the markers (segment 0 =
                       before the first marker), e.g. the mean heart rate while each stimulus was shown
    <file>_<stream>_raw.fif   (--fif) EEG as MNE Raw, markers as annotations

pyxdf puts all streams on one time axis (clock offsets of LabRecorder), so markers, EEG and heart rate
can be compared directly. The app itself shows a quick overview of the same numbers in the session
report ("Inhalt ansehen" next to an XDF file).
```

#### `backend/eeg_api/audit.py`

```text
Who is doing the current request: set by CurrentUserMiddleware, read by AuditBaseModel.save
to fill created_by / changed_by automatically - also for rows that services create on the side
(e.g. the snapshot rows of a session launch).
```

#### `backend/eeg_api/entrance.py`

```text
AccessMiddleware decides before every view whether this place may be used at all: at the entrance for participants
(port EEG_PARTICIPANT_PORT) only invitations, self-registration and subject accounts, elsewhere the login_place of the roles. A middleware
and not AreaPermission, because /media/ and /django-admin/ need the same rule. Sign-in state, sign-in and logout stay
reachable, so the page can say what is wrong.

At the entrance a team account is treated like an unknown name: no hint that the password is right, no counted attempt -
otherwise the guest network could test passwords or lock the team out. Elsewhere the place is checked before the
password; that shows that an account exists, but never that a password is right.

SecureCookieMiddleware marks cookies as secure when the request came by https. Not a setting, because the same server
answers by http in the lab network.
```

#### `backend/eeg_api/network.py`

```text
Where a request comes from. Forwarded headers count only from EEG_PROXY_ADDRESSES; if the web server in front sends no
X-Forwarded-For, the address is unknown and never "this computer". Without SystemSettings.lab_networks every private
network counts as the lab.
```

#### `backend/eeg_api/mail_backends.py`

```text
E-mail backend for EEG_EMAIL_MODE=file: every message becomes its own.eml file.

Django's built-in file backend appends all mails of a connection into one.log file; an.eml
file per mail can be opened directly in Outlook, Thunderbird or Windows Mail, checked and
forwarded by hand. Folder: settings.EMAIL_FILE_PATH (default <project>/outbox).
```

#### `backend/eeg_api/management/commands/backup_data.py`

```text
Creates a backup of all study data: the database and (optionally) the media folder.

    python manage.py backup_data                 # -> <project>/backups/eeg_backup_YYYY-MM-DD_HH-MM-SS.zip
    python manage.py backup_data --no-media      # database only (fast)
    python manage.py backup_data --output D:\Backups
    python manage.py backup_data --auto          # Only if automatic backups are on
                                                 # and the last automatic one is older than the set interval;
                                                 # keeps the newest N automatic backups (eeg_backup_auto_*.zip)

Besides media/ the zip contains the LSL folder (XDF files of LabRecorder that were not imported yet,
and the originals in lsl_recordings/imported); --no-media leaves both out.

The database is copied with SQLite's backup function, so the copy is consistent even while
the backend is running. With a PostgreSQL server the zip holds a SQLite file as well (services/portable.py), so
every backup fits every setup. Restore: restore.bat / manage.py restore_backup <zip>.

Free disk space: before writing, the size of the backup is estimated (database + media + XDF files,
media are stored uncompressed) and compared with the free space of the target drive. Without enough room (plus a
reserve of 500 MB for the database, the logs and Windows) nothing is written: the automatic backup only reports it,
so the app still starts; a backup by hand stops with an explanation.
```

#### `backend/eeg_api/management/commands/cleanup_logs.py`

```text
Removes audit log and outbox entries older than the retention set under
Administration -> Einstellungen. Nothing happens while both retentions are 0 (keep for ever).
Self-registrations that nobody accepted go 30 days after their link ended, whatever the retention says: these
are names of people who never became subjects.

    python manage.py cleanup_logs              # apply the retention (start.bat runs this at every start)
    python manage.py cleanup_logs --dry-run    # only show what would be removed
```

#### `backend/eeg_api/management/commands/cleanup_orphans.py`

```text
Finds (and optionally removes) data left behind by earlier versions of the app:

  * metadata instances whose parent row no longer exists
  * files in MEDIA_ROOT that no database row points to (incl. "*.replaced-*" leftovers)
  * empty folders in MEDIA_ROOT
  * device metadata whose direct link (e.g. DeviceModel.default_settings) and generic link
    (content_type/object_id) point to different rows (report only, should never happen)
  * the trash folder (media/_trash/) with files of deleted/replaced recordings

Usage:
    python manage.py cleanup_orphans                # report only (nothing is changed)
    python manage.py cleanup_orphans --delete       # delete orphaned metadata, files and empty folders
    python manage.py cleanup_orphans --empty-trash  # also empty media/_trash/ (files are gone for good)
```

#### `backend/eeg_api/management/commands/create_admin.py`

```text
Creates an administrator account, or makes an existing account administrator and sets a new
password - the emergency exit if nobody can log in any more.

    python manage.py create_admin                 # asks for user name and password
    python manage.py create_admin --username anna    # also: new password, unlocked, second factor off

Normally the first administrator is created on the login page ("create first administrator").
```

#### `backend/eeg_api/management/commands/demo_data.py`

```text
Fills the database with a complete demo study ("Emotionsstudie 2026") for presentations and
for trying the app out: study with two crossover groups, questionnaire, pages, devices,
stimuli with generated image/audio files, trigger group, subjects and a few sessions that
have already been carried out (with answers, device setup, an EEG file and a presentation log).

Usage: double-click demo_data.bat in the project folder, or in the backend folder with the venv active:
    python manage.py demo_data            # create the demo data (stops if it already exists)
    python manage.py demo_data --reset    # delete the demo data and create it again
    python manage.py demo_data --delete   # only delete the demo data

Only demo objects are deleted (found by their names). The demo is only created if none of
its names exist yet, so these names never belong to the user's own data. Shared master data
that is reused (component types, the Unicorn device model, EEG channels, existing categories)
is never deleted. If creating fails, the database is rolled back and the generated files are
removed again.

All rows are created through the ORM, the same way the API creates them: the same helpers
(upsert_metadata_values, clone_metadata_group_instance) and the same conventions
(ordering starts at 1, pool rows only for subjects without a group,...).
```

#### `backend/eeg_api/management/commands/make_test_xdf.py`

```text
Writes a synthetic XDF file into the LSL folder, to try out the import without
LabRecorder and without devices:

    python manage.py make_test_xdf                     60 s EEG (8 channels) + heart rate + 6 markers
    python manage.py make_test_xdf --seconds 120
    python manage.py make_test_xdf --session 12        the markers are the triggers of session 12 that
                                                       have an LSL time -> the sync check finds all of them
    python manage.py make_test_xdf --no-footer         like a recording that was not stopped properly
```

#### `backend/eeg_api/management/commands/restore_backup.py`

```text
Restores a backup of backup_data: database, media folder and XDF files of the LSL folder.

    python manage.py restore_backup                    shows the backups and the folder they lie in
    python manage.py restore_backup..\backups\eeg_backup_2026-11-15_08-00-00.zip
    python manage.py restore_backup eeg_backup_2026-11-15_08-00-00.zip      a name from the list is enough: the
                                                       backup folder is known (an installed copy keeps it with its data)
    python manage.py restore_backup <zip> --yes        without the question (restore.bat asks itself)
    python manage.py restore_backup --pending          Carries out a restore ordered in the app
                                                       (Verwaltung -> Sicherungen); the start of the app runs it
                                                       before anything else, without an order it does nothing

Stop the app first (close the backend window). Nothing is lost on the way:
* the current database is copied (with SQLite's backup function) to backend/db_before_restore_<time>.sqlite3,
  then db.sqlite3 and its write-ahead files (-wal, -shm) are replaced by the database of the zip;
* the current media folder is renamed to media_before_restore_<time> before the media of the zip are unpacked
  (only if the zip contains media);
* XDF files of the zip are added to the LSL folder (existing files with the same name are kept).
After a check (python manage.py migrate) the app can be started again.

With a PostgreSQL server the database of the zip is brought up to date in a temporary copy, checked for values the
server would refuse, and then copied in one transaction; before that the current state is written as
eeg_backup_vor_einspielen_<time>.zip. It is refused while other computers are connected.
```

#### `backend/eeg_api/management/commands/server_check.py`

```text
First step of a start in server mode (tools/starten.py, start.bat): connection, shared folder and version. A problem is
told in both languages and stops the start, because working on without the server would split the data. Before an update
it writes the backup. --pending carries out a change ordered in the app, --local goes back to the database file when
the server is lost.
```

#### `backend/eeg_api/management/commands/support_info.py`

```text
Technical state of the installation for the help package (tools/hilfepaket.py,): versions, the state
of the database and how many rows every table has. Numbers and names of tables only - never a row, a name of a
person, an answer or a setting's value.

    python manage.py support_info
```

#### `backend/eeg_api/password_policy.py`

```text
Rules for passwords and user names: Administration -> Einstellungen -> Sicherheit.

Before, the rules were Django's fixed defaults (8 characters, not too common, not only digits, not like the user
name) and user names were not checked at all. Now an administrator sets:

    password_min_length          6 - 64 (default 8, as before)
    password_require_digit       at least one digit
    password_require_mixed_case  upper and lower case letters
    password_require_special     at least one character that is neither letter nor digit
    username_min_length          1 - 30 (default 3)

The rules apply to every new password (first administrator, own change) and every new user name (accounts of staff
and of subjects). Passwords that exist stay valid until they are changed - nobody is locked out by a stricter rule.
Start passwords the app makes itself follow the rules (services/accounts.py generate_password).

PolicyPasswordValidator stands in AUTH_PASSWORD_VALIDATORS (core/settings.py) instead of Django's
MinimumLengthValidator; the other three validators of Django stay. The page shows the same rules while a password is
typed (frontend: utils/passwordRules.js) - the server stays the one that decides.
```

#### `backend/eeg_api/permissions.py`

```text
Rights: roles give each user a level per area (none < view < edit < delete).

* Every API view belongs to an area: `permission_area` on the view, else BASENAME_AREAS by its
  router basename. Reading needs "view", creating/changing "edit", deleting "delete".
* Several roles: per area the highest level counts. The admin role (or a Django superuser)
  may do everything.
* Dependent reading (IMPLIED_READ): whoever uses an area may read the data it needs (a session
  needs studies, subjects, forms...). Editing and deleting are never implied.
* A user who still has to change the start password may only use the auth endpoints.
* Subject mode (kiosk): the browser may only do what the runner needs for that one session.
* Study roles (EventRole + EventStaffAssignment) add rights for one study or one group:
  "studies" and "sessions" up to delete, only for objects of that study/group. Everybody may
  still read every study (global "view" comes with any study role).
* Subject accounts (an account linked to a SubjectProfile, without any role) may only use
  "Meine Daten" and fill in the subject pages of their own sessions marked for self entry.
* "View as role": an administrator can look at the app with the rights of one role
  (session key 'view_as_role'); while it is on, the administrator has only those rights.
* Forms of subjects are only readable with "subjects: view" (PRIVATE_FORM_TABLES), although
  reading forms otherwise only needs "metadata: view".
* Own work (`own_work_endpoint` on the view): saved analyses change no research data, so reading
  the view's area is enough to create them; only the author or an administrator may change or delete one.
* Guides of the lab (area "guides"): everybody reads them, the level decides who writes ("edit")
  and who deletes ("delete") - like every right, a lab sets it per role.
```

#### `backend/eeg_api/preferences.py`

```text
Personal settings of an account: "Mein Konto" -> Darstellung.

Stored in UserProfile.preferences, sent to the browser with auth/me (merged with the defaults), changed with
PATCH auth/me/ {"preferences": {...}}. Only the keys below with one of their values are accepted; a value equal to
the default is not stored (the defaults may get better later without migrating anybody).

    toast_position   where messages ("Gespeichert") appear: top-right (default), top-center, top-left,
                     bottom-right, bottom-center, bottom-left
    toast_duration   how long they stay: short (2.5 s), normal (4.5 s), long (8 s)
    font_scale       text size: normal, large (112.5 %), larger (125 %)
    density          comfortable (default) or compact (less space in tables, forms and cards)
    motion           system (follows Windows) or reduced (no animations)

A lab standard (SystemSettings.display_defaults, Administration -> Einstellungen -> Darstellung für
alle). An account follows it for every setting it has not chosen itself; a personal choice equal to the lab standard
is not stored (the account goes on following the standard when the lab changes it). Order: built-in defaults <
lab standard < personal choice.
```

#### `backend/eeg_api/query_params.py`

```text
Record numbers from the address (?event=7&subject=3) checked before they reach the database -
and, record numbers in the body of write requests ({"group_id": 7}, body_id / body_ids).

A page opened without its parameters sends ?event=undefined, a mistyped bookmark ?subject=abc. Handed to the
database layer as they are, such values raise ValueError and the API answers with a server error (HTTP 500,
"Interner Serverfehler") - the click tests found exactly that on the report pages. Checked here, the answer is
HTTP 400 naming the parameter: the page can show a normal message, and the tests (test_smoke_api.py: every
address with nonsense values) can tell a wrong request from a broken program.
```

#### `backend/eeg_api/server_guard.py`

```text
Protects the shared database, whatever starts the migration (starter, start.bat, by hand): before migrate it refuses an
older program and an update while other computers are connected; after migrate it notes the version. The note is the
table eeg_framework_server, made with plain SQL and outside the migrations, so that every older program can read it.
```

#### `backend/eeg_api/server_errors.py`

```text
A server that does not answer is no programming error: OperationalError and InterfaceError become 503 with the code
DATABASE_UNREACHABLE and a sentence a user understands. Only in server mode; with SQLite they stay real errors.
```

#### `backend/eeg_api/server_messages.py`

```text
Messages of the server in the language of the page.

The server writes its own messages in English ("This subject already has an account."). Django and Django REST
framework translate their messages themselves - the page sends its language (Accept-Language, services/api.js),
LocaleMiddleware switches to it. Our own messages were the "rare English errors in German pages". They are
translated here, in one place, without touching the hundreds of places that raise them:

  * GERMAN holds every message the server can send to a page, written as a template: {0}, {1}... stand for the
    parts that change (a name, a number), {{ and }} for a real brace - the same rules as str.format.
  * ServerMessageMiddleware translates the texts of every error answer (status 400 and above) of the API while
    German is active. Field names, error codes and parameters stay as they are; only texts are translated.
  * A part that changes may itself be a message ("The file cannot be read as XDF: truncated samples chunk"):
    it is translated as well.
  * tests/test_iteration27.py reads the sources and fails for a message that has no German text here, with the
    file and line - so a new message cannot slip into German pages in English.

Answers that are not errors are never changed: a name a user gave something might look like a message.
```

#### `backend/eeg_api/services/accounts.py`

```text
Login accounts: profiles, start passwords, lockout after failed logins.
```

#### `backend/eeg_api/services/addons.py`

```text
Add-on components: an own page building block written as ONE html file - typically by an AI
from the template in the app (frontend/src/addons/aiTemplate.js) - and run sealed off in the session runner
(sandboxed iframe without network, frontend/src/utils/addons.js). The frontend mirrors the checks below for
the live check in the editor; the backend has the final word.

The file describes itself in a JSON block:

    <script type="application/json" id="eeg-addon">
    {"name": "Reaktionstest", "description": "...",
     "outputs":  [{"key": "rt_mean", "label": "Mittlere Reaktionszeit (ms)", "type": "number"}],
     "settings": [{"key": "trials", "label": "Durchgaenge", "type": "integer", "default": 20, "min": 1, "max": 200}],
     "triggers": [{"code": "1", "label": "Kreis erscheint"}],
     "height": 480}
    </script>

Outputs are stored like questionnaire answers: every add-on component gets its own form ("Add-on: <name>")
with one question per output plus "Abgeschlossen um" and "Dauer (s)", so results appear in report, export,
import and study evaluation without extra code. The component keeps {output key: definition id} in its
parameters (`outputs_map`); a changed output type gets a new question (old answers stay untouched).

Component parameters (after `clean_addon_parameters` + `sync_output_form`):
    html, checksum (first 12 hex digits of sha256), manifest (normalized), settings (chosen values),
    media_asset_ids (images/audio given to the add-on), require_complete, warnings, metadata_group_id,
    outputs_map
```

#### `backend/eeg_api/services/analysis_addons.py`

```text
Analysis add-ons: an own building block of the analysis builder written as ONE html file - typically
by an AI from the template in the app (frontend/src/addons/analysisTemplate.js) - and run sealed off in the browser
(sandboxed iframe without network, frontend/src/utils/analysisAddons.js). Like the add-on components,
but the file gets a table (or files) and gives a table back.

The file describes itself in a JSON block:

    <script type="application/json" id="eeg-analysis">
    {"name": "LabChart-Text einlesen", "description": "...",
     "kind": "source",                  "source": reads files the user picks (e.g. a LabChart export) - the first
                                        block of an analysis; "step": gets the table of the block above
     "accept": ".txt",                  source only: file types offered in the file dialog
     "settings": [{"key": "channels", "label": "Kanäle", "type": "text", "default": ""},
                  {"key": "value", "label": "Spalte", "type": "column", "numbers": true}]}
    </script>

and hands its function to `eeg.analysis(function (input) {... return {columns, rows} })`. Settings are the types of
the add-on components (integer, number, text, boolean, choice) plus "column": the user chooses a column of the table
above (numbers: only number columns; optional: may stay empty).

The server checks the file (size, the JSON block, `eeg.analysis(`) and keeps it (models.AnalysisAddon); it never
runs it. Things that cannot work in the frame (network, storage, dialogs) are notes, as for the components.
```

#### `backend/eeg_api/services/analysis_cache.py`

```text
Cache for evaluations of recording files.

The band power (services/eeg_bands.py) and the segment means of the study evaluation read whole XDF files; for
a study with many sessions that takes a while. The result is kept as a small JSON file in
<ANALYSIS_CACHE_DIR>/<kind>/ (settings: cache/analysis/ next to media/) and used again as long as the file
(path, size, modification time) and the parameters are the same - a replaced file or a new presentation log
gives a new key, so nothing outdated is shown.

Holds only computed values (numbers, marker texts), no names. At most MAX_ENTRIES files per kind; entries that
were not used for MAX_AGE_DAYS days are removed whenever a new one is written. Deleting the folder is always
safe (it only costs time). A cache that cannot be read or written is ignored. No Django here.
```

#### `backend/eeg_api/services/analysis_recordings.py`

```text
Recordings for add-ons of the analysis builder: the list of signals in the sessions of a study and the values of one signal as a
binary block (header, float64 times, float32 values per channel) - JSON would be ten times as large. The header carries
signal, rate, unit, channels and markers, never whose recording it is. Times are seconds since the start of the file, with the
clock offsets of LSL. Extra channels of the Unicorn (movement, battery, counter) are left out of an EEG.
Pulse can lie in two places: in the XDF file and in the database (live recording of the app). A session counts once - the file wins,
because it has beat intervals and the exact clock.
The name of a marker is the text of the presentation log without the part in brackets and "Start:".
```

#### `backend/eeg_api/services/analysis_table.py`

```text
The data source "Fragebogen" of the analysis builder: the answers of the sessions as ONE table -
one row per session, a column per question - the wide format of the export (services/export.SessionExport), as
JSON for the browser. The builder then filters, calculates and summarises it (frontend/src/utils/analysisBuilder.js).

A column is "number" when every answer given in it is a number (scales, numbers, the 0/1 columns of a multiple
choice, the ranks of a ranking), otherwise "text". Numbers are sent as numbers ("2,5" -> 2.5), empty answers as None.
The heart rate and EEG sources need no own code: the browser takes the rows of /api/analysis/biosignals/.
```

#### `backend/eeg_api/services/audit_log.py`

```text
Audit log: who did what, for sensitive actions only (not every change).

    log_action(request, 'password_reset', target=user)
    log_action(request, 'export', details={'sessions': 12})

Logged actions (ACTIONS): logins and lockouts, first setup, password changes and resets,
accounts and roles, subject accounts, subject mode, "view as role", deletions, exports,
changed system settings and the clean-up of old log entries.
```

#### `backend/eeg_api/services/backups.py`

```text
Backups in the app: Verwaltung -> Sicherungen.

Earlier a backup was made with backup.bat (or automatically at the start) and restored with restore.bat - both in
a console window, outside the app. Now the administration does it on a page:

  * list the backups of the backup folder (made by hand, automatic, before an update) with size and time;
  * make a backup now (database, optionally with media and XDF files) - the same zip as backup.bat;
  * download a backup (to keep a copy on another drive) or delete one made by hand;
  * order a restore. A database cannot be replaced while the server uses it, so the page only leaves an order in
    the backup folder (restore_pending.json); the next start of the app carries it out before anything else
    (manage.py restore_backup --pending: tools/starten.py, start.bat) and leaves restore_last.json, which the page
    shows. The current state is kept, as with restore.bat (db_before_restore_..., media_before_restore_...).

Everything here is for administrators (area "users") and written to the audit log; a name always has to be one
of the listed backups, never a path.
```

#### `backend/eeg_api/services/bids.py`

```text
BIDS export of many sessions: GET /api/export/sessions/?layout=bids&<filters>.

Only LSL recordings (XDF files from LabRecorder) are converted: they contain the EEG, the markers and the
smartwatch on one time axis. Sessions without an XDF file are left out (the preview counts them).

Dataset layout (EEG-BIDS 1.10):
    dataset_description.json, README.md, participants.tsv/.json
    sub-<pseudonym>/sub-<pseudonym>_sessions.tsv/.json
    sub-<pseudonym>/ses-<phase>/eeg/sub-<pseudonym>_ses-<phase>_task-<study>[_acq-<stream>][_run-<n>]_...
        _eeg.vhdr/.vmrk/.eeg, _channels.tsv, _eeg.json, _events.tsv/.json, _recording-<stream>_physio.tsv.gz/.json
    sourcedata/sub-<pseudonym>/ses-<phase>/<original file>.xdf

Labels: the pseudonym of the subject (letters and digits only), the phase name as session, the study name
as task. Names, birthdays and other personal data are not exported; participants.tsv holds sex and age.
The file writers are in services/bids_writer.py.
```

#### `backend/eeg_api/services/bids_writer.py`

```text
File writers of the BIDS export, without Django so they can be tested on their own.

EEG-BIDS (https://bids-specification.readthedocs.io, "Electroencephalography"):
  * EEG stream of an XDF file -> BrainVision core format (.vhdr header,.vmrk markers,.eeg data as
    32-bit floats, multiplexed). Float32 streams (Unicorn LSL) are copied value by value without any
    conversion; other number formats are converted to float32.
  * *_channels.tsv  name, type, units, status (from the channel check of the device setup)
  * *_eeg.json      sampling rate, reference, power line frequency, device...
  * *_events.tsv    the markers of the marker stream(s): onset in seconds from the first EEG sample,
                    sample = index of the nearest EEG sample (0 = first), label from the presentation log
  * *_physio.tsv.gz other numeric streams (smartwatch heart rate...). BIDS needs a fixed sampling rate,
                    so irregular streams are interpolated linearly onto a 1 Hz grid; the original XDF file
                    is part of the dataset (sourcedata/), so nothing is lost.

All times use the common time axis of the XDF file (stream clock + mean clock offset), like the viewer
(services/xdf_data.py) and the trigger check.
```

#### `backend/eeg_api/services/biosignal.py`

```text
Biosignals (heart rate etc.) recorded during a session, without LSL.

Time base: the lab laptop. The browser stamps every sample when it arrives from the device hub,
and the presentation stamps every trigger (TriggerEvent.client_time) with the same clock.
Both can therefore be put on one time axis: seconds since the stream started.
Precision is that of the device link (Bluetooth / WebSocket, typically 10-100 ms) - good enough
for heart rate per stimulus block, not for EEG-level timing.
```

#### `backend/eeg_api/services/copies.py`

```text
Copies: a building block, a page, a group of pages (appointment) or the design of a whole study
as a new record - the starting point for a variant, without rebuilding it by hand.

What a copy holds:
  component    type, settings, category, description. An add-on gets its own results form (the answers of the
               original and of the copy stay apart); media stay the same files of the media library.
  page         name, scope, category, description and the same building blocks in the same order (the building
               blocks themselves are shared, not copied - change one and both pages change).
  page group   name, category, description and the same pages in the same order (the pages are shared).
  study        the design: description, category, place, dates, logo, poster, gallery, appointments, groups with
               their appointments in order, the device pool with the settings of every appointment, the study
               roles and the hand-added forms of the study. Never subjects, sessions, recordings or who works
               in the study: a copy starts empty.

The name of a copy: "<name> (Kopie)", "<name> (Kopie 2)"... - the first that is free (cut to the length of the
field). Everything happens in one transaction (the views are AtomicModelViewSets).
```

#### `backend/eeg_api/services/deletion.py`

```text
Delete preview: what would happen if a row were deleted.

Used by GET /<resource>/<id>/delete-preview/ (DeletePreviewMixin) so the frontend can show,
before anything is deleted:
  * what is deleted together with the row (CASCADE, incl. metadata linked generically),
  * which links are only cut (SET_NULL; the facts keep their snapshot),
  * what blocks the delete (PROTECT / RESTRICT, or an extra rule of the view),
  * how many files (and bytes) go to the trash or are deleted,
  * whether research data is affected (`severity: high`) and, for sessions, the phrase
    the user has to type to confirm.

Django's own deletion Collector computes the cascade, so the preview always matches
what a real delete does.
```

#### `backend/eeg_api/services/eeg_bands.py`

```text
EEG band power per segment.

For up to 8 channels of one regularly sampled stream of an XDF file (e.g. the Unicorn EEG): the power in the
classic frequency bands between two markers - the same segments as the viewer (services/xdf_data.py: from the
start to the first marker, then marker to marker, the last one up to the end) - and over the whole recording.
Shown in the viewer of the report (recordings/<id>/xdf-bands/) and used by the study evaluation
(services/study_analysis.py, measure "band").

Method (Welch): every segment is cut into windows of `window_s` seconds (default 2 s = 0.5 Hz resolution) that
overlap by half; each window loses its mean, is weighted with a Hann window and transformed (FFT); the power
spectra of the windows are averaged. Band power = area under the spectrum between the band edges (absolute, in
the squared unit of the signal - µV² for the Unicorn); relative = share of the power between 1 and 45 Hz (the
five bands together). Windows that contain a missing value (NaN, signal lost) are left out; a segment shorter
than one window has no value.

A description for the overview, like the segment means: no filter besides the mean removal, no rejection of
artefacts (blinks, movement). Published analyses use the analysis script of the export (MNE-Python).

Needs numpy (free, backend/requirements.txt); without it BandPowerError('NUMPY_MISSING').
No Django here, so the functions can be tested on their own.
```

#### `backend/eeg_api/services/export.py`

```text
Export of many sessions at once (GET /api/export/sessions/).

Formats (chosen by the user):
  * wide  - one row per session, one column per question ("Form - Question"); for Excel, SPSS, R
  * long  - one row per answer (session, form, question, value); for R/Python (tidy data)
  * zip   - both CSV files, a device CSV, a file list, all recording files and a README,
            plus biosignal samples and the presentation markers (laptop time)
  * bids  - the LSL recordings (XDF) as EEG-BIDS dataset (services/bids.py)

Answers are labelled with the form name as it was frozen in the session snapshot. When a session
uses the same form twice (e.g. before and after a task), the component name is added to the label,
so both answer sets get their own columns.
```

#### `backend/eeg_api/services/form_exchange.py`

```text
A form as a file: pass a questionnaire with all its questions to another lab or installation.

    export_form(group)          -> dict, saved by the page as "<name>.eeg-form.json"
    read_file(data)             -> the checked content of such a file (FormFileError when it is none)
    plan(spec)                  -> what an import would do, nothing written (the page shows it first)
    import_form(spec)           -> the same, written in one transaction
    duplicate_form(group)       -> a copy "<name> (2)" in this installation, with the same questions

The file holds only the form: name, description and per question its name, type, settings (limits, options, options
that stand alone, scale labels) and whether it is required in this form - no answers, no people, no ids of this
installation. Rules of an import:
  * a question that exists here with the same name and the same settings is used again (forms share questions);
  * a question with the same name but other settings is created as "<name> (2)" - nothing of this lab changes;
  * the form gets "<name> (2)" when the name is taken;
  * every question goes through the same checks as one typed on the page (MetaDataDefinitionSerializer);
  * The category of each question travels by name - a new question lands in the category of that
    name (created when missing); files without one use "Aus Datei" / "From file". The category of the form travels
    the same way (a form without one stays without one), so a copy stays in the category of its original.
```

#### `backend/eeg_api/services/import_csv.py`

```text
Reading and interpreting CSV files for the imports, without Django so it can be tested on
its own. The imports themselves are in services/imports.py.

Files from Excel come in many flavours: UTF-8 with or without BOM or Windows-1252, separated by ";", ","
or tabs. read_table accepts all of them; the column names are matched case-insensitively and with a few
German/English aliases (see COLUMN_ALIASES), so the export of the app, a typed list and a BIDS table
(participant_id, session_id) can all be read back. Excel workbooks (.xlsx, first worksheet) are
read directly as well (services/xlsx_reader.py, no extra package).
```

#### `backend/eeg_api/services/imports.py`

```text
CSV imports: POST /api/import/<kind>/ (views/imports.py), the counterpart of the export.

  subjects       subjects (pseudonym, sex, birthday, names) and their study / group, e.g. a recruitment list
  answers        questionnaire answers in the wide format of the export: one row per session, columns
                 "Form - Question" (a form used twice: "Form · Component - Question", a ranking: one column per
                 option "Question [Option]" with its rank). For paper questionnaires typed into Excel, an online
                 survey, or an export that was corrected. Optionally creates missing sessions.
  session-forms  values of one hand-added form ("Zusatzangaben") per session, e.g. results of an external
                 analysis (MNE, EEGLAB, R); columns = the questions of the form.
  table-forms    The same for the hand-added forms of every other table of the registry (stimuli,
                 places, studies, subjects...): one row per row of the table, found by its id or name
                 (subjects: pseudonym); the counterpart of the CSV of GET /api/metadata/table-forms/.

Rows are matched to sessions by session_id, by subject + phase (+ group, + study), or by BIDS labels
(participant_id "sub-S001" + session_id "ses-Intro"), so the app's own exports can be read back.

Every import is checked first (dry run, nothing is saved): the answer lists each row with what would happen
and its problems. Rows with a problem are skipped as a whole; the others are saved in one transaction.
Empty cells never delete anything. mode "fill" only fills empty fields / unanswered questions,
mode "overwrite" replaces existing values with those of the file. Every import is written to the audit log.
```

#### `backend/eeg_api/services/enrolment.py`

```text
Self-registration: one code per study (Enrolment), any number of people (Registration). Consent text and fields of a link
never change, so the registration only stores when somebody agreed, not a copy of the text.

The number is counted up in the database before it is read (last_number = last_number + 1). That takes the write lock first,
so forty phones at the same moment get forty numbers on SQLite and on PostgreSQL. A declined registration leaves a gap; a
number is never used twice, the person in the room still has it on the phone.

The phone keeps a random token and asks with POST (a token in the address would end up in log files); the database holds
only its hash. Accepting switches the state with an UPDATE ... WHERE state = waiting: if two people of the team press at the
same moment, one of them gets a message and no second subject appears.

After accepting, the phone uses an ordinary invitation. Only the FIRST appointment of the group is opened; if it has no page
for the subject, no session is created and the team starts as usual. Opening a later appointment would show questions too
early. The next identifier continues the newest identifier of the study (P-012 -> P-013), otherwise it starts with P-001.
```

#### `backend/eeg_api/services/invitations.py`

```text
A code opens the questionnaire of one session without an account. Behind it is one technical account without a password
(UserProfile.technical), shared by all invitations and hidden everywhere; which session may be used is in the browser
session (invitation) and is looked up again for every request, so a withdrawn or ended invitation stops at once. Ten
characters out of 31 (about 50 bits): guessing is hopeless, no lock needed. The code lies readable in the database so
the team can show it again; whoever reads the database has the answers anyway. A completed questionnaire is closed: the
paper with the code could be found.
```

#### `backend/eeg_api/services/learning.py`

```text
What the hands-on tours made: the learning path (frontend utils/tours.js, LEARNING_PATH and
ADMIN_PATH). The user builds real entries there - a question, a form, a component, a page, an appointment,
a study, a subject, a role. The tours suggest names that start with "Lernpfad" (English: "Learning path") and
identifiers of subjects that start with "LP-"; Hilfe -> "Lernpfad aufräumen" removes exactly these entries again:

  * only entries this account created itself (created_by) - nobody cleans up somebody else's work;
  * only names with the prefix - an entry the user named otherwise stays as a real entry;
  * roles (no created_by) only for administrators, only with the prefix and only without accounts;
  * whatever something outside the learning path still uses stays and is reported (like the practice study).

The way goes on (tours 9-18) - also stimuli, playlists, the practice runs of the presentation, the
additional data filled in at an LP subject, the registry rows of the account, form categories and locations.
Form categories and locations have no creator: they go only with the prefix, only when nothing else uses them and
only for accounts that may edit that area.

Tour 19 builds an analysis in the analysis builder ("Lernpfad: Meine Analyse") - it goes as well.

GET lists the counts (the help menu asks before it deletes), DELETE removes them.
```

#### `backend/eeg_api/services/lsl_import.py`

```text
LSL recordings: XDF files of LabRecorder in the incoming folder -> Recording of a session.

* incoming folder: settings.EEG_LSL_INCOMING_DIR (default <project>/lsl_recordings); the engine tells
  LabRecorder to write there. Imported files are moved to <incoming>/imported/ (never deleted), so the
  list only shows what is new and the original stays as backup until somebody removes it by hand.
* metadata: stream list etc. from services/xdf.py, plus a synchronisation check: every trigger of the
  session that the engine also pushed as LSL marker (TriggerEvent.lsl_time) must be in the XDF file
  with the same value and the same timestamp.
```

#### `backend/eeg_api/services/notifications.py`

```text
Notifications by e-mail.

    notify(user, 'questionnaire_released', {'study': 'Sleep', 'appointment': 2}, request=request)

* Texts: templates/eeg_api/mail/<de|en>/<template>.subject.txt and.body.txt, in the recipient's
  language (UserProfile.language). Passwords never go into a mail.
* Where the mail goes is decided by settings.EEG_EMAIL_MODE (off / file / console / smtp), see
  core/settings.py and backend/.env.example. The code here stays the same for every mode.
* Every attempt is recorded as MailLogEntry (Administration -> E-mails); sending never raises,
  a broken mail server must not stop the action that triggered the mail.
```

#### `backend/eeg_api/services/participant_media.py`

```text
Files for subjects: only what appears in a questionnaire released for them (blueprint of the session). Team accounts see
every file as before.
```

#### `backend/eeg_api/services/portable.py`

```text
Copies the whole database between SQLite and PostgreSQL in either direction.

* Tables are emptied and filled in one transaction, constraints are checked at the end, and every table is counted
  before and after. Any difference rolls everything back.
* Rows are inserted "raw": no signals, no auto_now, keys unchanged. Afterwards the counters of PostgreSQL are set.
* Reading from PostgreSQL happens in one snapshot (REPEATABLE READ), so others can go on working during a backup.
* SQLite does not enforce lengths, PostgreSQL does, and it refuses the character NUL. problems_for_server() finds such
  values before anything is changed and names table and field.
* The tables of the SQLite side are made by "manage.py migrate" in a process of its own with EEG_DB_PATH. Data
  migrations use the default database; a second alias in the same process would write into the wrong one.
* The backup before an update has to read a database that is OLDER than the program: migration_targets() takes the
  models from the history of the migrations and brings the SQLite file to the same state.
```

#### `backend/eeg_api/services/python_pack.py`

```text
The optional Python for add-ons: which files belong to it (resources/python_pack.json: address, size, SHA-256, written by
tools/python_paket.py), fetching them on a click, taking them from a file, handing them to the browser. Every file is
compared with its checksum before it gets its name, whatever way it came; an interrupted download goes on with what
is missing. The files lie in EEG_PYTHON_DIR/paket-<number>; a new number replaces the old folder. The server never runs any of it.
Why from the official addresses and not from a release of this project: nothing to host, nothing to forget.
```

#### `backend/eeg_api/services/practice.py`

```text
Practice study of the interactive tours: Hilfe -> Rundgänge -> "Übungsstudie anlegen"
(views/tutorial.py). One per account, so several people can practise at the same time.

Everything it creates carries the account name ("Übung – Fragebogen (anna)", pseudonyms "UEB-anna-1") and is
remembered in UserProfile.tutorial['practice'], so "Übungsstudie löschen" removes exactly these rows again
(including sessions done while practising, their answers, recordings and logs). Real data is never touched:
the practice study only uses its own form, pages, phase, group and subjects. Shared things it may create once
(component types, the categories "Fragebogen" / "Probandenangabe") are kept.

The study has one group with one phase (welcome text + a short questionnaire), two subjects and one session
that is already done (answers filled in), so the evaluation has something to show. The account gets a study role
in it (studies + sessions up to delete), so also an experimenter whose rights are limited to other studies can
practise starting a session.
```

#### `backend/eeg_api/services/retention.py`

```text
Retention of the audit log and the outbox.

Administration -> Einstellungen sets how many days entries are kept (0 = for ever). Older entries are
removed by `python manage.py cleanup_logs` (start.bat runs it whenever the app starts) or the button
on the settings page. For outbox entries the saved.eml file in the outbox folder is removed as well.
The clean-up itself is written to the audit log (after the deletion, so that entry is kept).
```

#### `backend/eeg_api/services/my_studies.py`

```text
GET /api/events/mine/ for the start page. Own = created by me or a study role that is still valid; without any own study
all visible ones, so nobody faces an empty page. Newest activity first: the study itself, its sessions, recordings,
presentation runs and saved answers - the date of creation would put a study of last year to the end while it is being
measured today. The progress is not part of this answer: the page asks the roadmap of each study one after the other, so
the list is there at once however large the studies are.
```

#### `tools/installer/entfernen.iss`

```text
Part of both setups: the window that asks about the data when the program is removed. The [Dirs] entry keeps
uninsneveruninstall; only the code here may delete the data folder, after a tick and a second question whose default is No.
It asks in InitializeUninstallProgressForm, before the first file goes and before the progress window is visible.
A silent removal (/SILENT, /VERYSILENT) never deletes data.
```

#### `backend/eeg_api/services/roadmap.py`

```text
The signpost of a study: which steps towards a finished study are done, which comes next?

    GET /api/events/<id>/roadmap/   ->   {'event': {...}, 'next': 'subjects', 'steps': [{'key', 'state', numbers}]}

Steps in the order somebody without experience needs them:
    design     groups (study arms) with appointments that have pages
    subjects   subjects assigned to the study
    devices    devices in the device pool - optional, a study with questionnaires only needs none
    sessions   one finished session per subject and appointment of its group
    evaluate   evaluation and export - possible as soon as one session is finished
state: 'done' | 'next' (the one to do now) | 'open' | 'optional' | 'ready'
Everything is read in a fixed number of queries, however many sessions the study has (query budget,).
```

#### `backend/eeg_api/services/server_link.py`

```text
Verwaltung -> Server & Rechner: test a connection, create database and user, order the change, carry it out.

The change is an order (server_pending.json) like a restore: it runs at the next start, before anything uses the
database (carry_out_pending). transfer = backup, migrate on the server, restore the backup there; connect = only
switch; local = back to the file, optionally with a copy. server.json is written last, so a failure leaves everything
as it was; server_last.json tells the page what happened. The steps on "the other" database run in a process of their
own whose environment points there.

transfer only goes to a server without studies, subjects, sessions, forms and stimuli. The password never leaves the
backend; the page only learns that there is one, and a stored password is only reused for the same address and user.
Errors carry a code, the texts are in the web app (locales, server.problem) and in server_check.py for the console.
```

#### `backend/eeg_api/services/snapshots.py`

```text
Snapshots: frozen copies of template data, stored on the rows that represent facts.

Rule of the data model (see docs/datamodel.md):
  * Skeleton (event, group, phase, subject) stays linked with PROTECT; no copy needed.
  * Content templates (pages, components, forms, device models) are copied into the fact
    when the fact is created. Afterwards the templates may be edited or deleted.

Session.snapshot        -> what the runner shows and the report uses (pages, texts, forms)
DeviceInstance.device_snapshot -> device name, manufacturer and channels at setup time

Every snapshot carries a `schema_version`, so a later format change can still read old rows.

The builders take an optional `models` namespace so data migrations can call them with the
historical models (apps.get_model); by default the real models are used.
```

#### `backend/eeg_api/services/starter.py`

```text
Starter devices of a new installation.

A fresh database knows roles, component types and biosignal types (migrations) but no device: before the first
study with a measurement somebody had to enter manufacturer, model and eight channel names by hand - and get their
order right, because the order is the order of the columns in a recording. The framework is built for the Unicorn
EEG and for smartwatches, so a new installation starts with exactly these two.

They are added once, with the first administrator (views/auth.py: SetupView) - not by a migration:
  * a migration would also put them into every test database and into databases of labs that have their devices
    under names of their own;
  * here the rule is simple: only a database without any device model gets them. They are ordinary entries
    afterwards (master data, device models): rename, change or delete them.
```

#### `backend/eeg_api/services/stats.py`

```text
Descriptive statistics for the study evaluation, plain Python (no numpy needed).

Only description - mean, standard deviation (sample, n-1), median, range, counts (multiple choice: how many
ticked each option), earliest/latest date. Tests (t-test, ANOVA,
mixed models) belong in R, SPSS, JASP or Python; the evaluation offers its tables as CSV for that.
```

#### `backend/eeg_api/services/study_analysis.py`

```text
Study evaluation over many sessions: GET /api/analysis/study/ and /api/analysis/biosignals/
(views/analysis.py). Filters as in the export (services/export.filter_sessions): event (required), group,
page_group, subject, date_from/date_to, age_min/age_max.

  progress    per group: subjects (assigned to the group) x phases, each cell missing / empty (session
              created, nothing saved) / started / complete - always over all sessions of the chosen groups and
              phases, so the date filter does not hide planned sessions
  questions   per question of the forms (runner and hand-added, e.g. imported analysis results): a summary per
              group x phase - numbers: n, mean, SD, median, min, max; choices/yes-no: counts; rankings: mean
              rank; text: number of answers (services/stats.py)
  biosignals  for one stream type of the XDF files (e.g. HeartRate) and one channel: the mean between two
              markers of every session (services/xdf_data.py), summarised per stimulus text x group x phase
              (a stimulus shown several times in one session counts once: the mean of its segments).
              For EEG streams the measure can be the band power of one band instead
              (services/eeg_bands.py, absolute or relative, 2 s windows); every file is read only once per
              parameter set (services/analysis_cache.py).
              Instead of per stimulus, the summary can be per answer of a question of the
              stimuli's hand-added forms (e.g. "Valenz": positiv / neutral / negativ = the condition).
The question summary can be split by a condition as well - the answer to one question of the
subject's hand-added forms (e.g. "Händigkeit") or of a form of the session itself (e.g. "Bedingung" noted by the
experimenter). Groups are pooled then, phases stay apart; sessions without an answer form their own column.

Only description; tests belong in R, SPSS, JASP or Python - every table is also offered as CSV.
```

#### `backend/eeg_api/services/support.py`

```text
Help and practice in the app - two things that used to need a black console window:

  * the help package (tools/hilfepaket.py,): built here and downloaded from
    Administration -> Einstellungen. The tool and its Start menu entry stay - the package is needed most when the
    app does not start at all.
  * the demo study (manage.py demo_data, the old demo_data.bat): create, create again, remove.

Both run nothing that comes from the request: the help package is the fixed tool, the demo study one of three fixed
calls of the command.
```

#### `backend/eeg_api/services/system_check.py`

```text
System check - the part of the test centre that works in every copy, also in an installed one.

The tests of the project (test.bat, tools/testfenster.py) belong to the project folder: an installed copy brings no
tests, no Node.js and no test browser. But every lab wants to know whether its own installation is in order - so the
test centre now first checks the installation itself: program and version, database, data folder and free space,
backups, the engine with LSL, the LabRecorder. Nothing is changed, nothing is started; each check says ok, warn,
error, note or skipped and the numbers it found (the page words them in both languages).
```

#### `backend/eeg_api/services/take_home.py`

```text
Questionnaire for at home.

A subject fills in the questionnaire of an appointment at home - without an account, without the app, without
internet. Three steps:

  1. make  -> build_file: one HTML file that works on its own. It carries the texts and questions of the
              session's subject pages (as frozen in the session snapshot), the subject's identifier (never the
              name, never the group), the study name and the number of the appointment.
  2. send  -> the study team mails the file. The subject opens it in a browser, answers and gets an answer file
              (JSON) to send back - or an answer code (the same content as text) where attachments are refused.
  3. read  -> read_answer: checks the answer against the session (key), validates every answer like the runner
              and saves it into the session's forms, exactly as if it had been entered in the lab.

What goes into the file: TEXT_BLOCK and METADATA_FORM components of pages the subject may see (scope ALL or
SUBJECT). Everything else (media, documents, galleries, add-ons, recordings, device setup) needs the lab computer;
home_content lists it as left out, so the study team sees what stays for the appointment in the lab.

The key: a session gets a random key (Session.take_home['key']) with its first file; an answer must carry it. It is
kept in the database and not derived from SECRET_KEY, so a backup restored on another computer still accepts the
answers. Resetting a session deletes its answers and the key: files made before the reset are void.

Text blocks are written by the study team in the editor (HTML). They never reach the file as HTML: text_nodes
turns them into a tree of the few allowed elements, and the file builds its page from that tree element by element.
```

#### `backend/eeg_api/services/templates.py`

```text
Templates: optional starter content a lab adds with one click ("Aus Vorlage" on the pages since 65,
views/templates.py). A new installation has no question, no form and no text; until now people built the same
questionnaires of every EEG study by hand - or loaded the whole demo study and deleted most of it again.

Each pack is a set of ordinary entries afterwards: rename, change or delete them. Rules:
  * nothing is added twice - a pack whose main entry exists (same name, German or English) counts as "added" and is
    skipped; adding again never changes what a lab made of a template;
  * the names come in the language of the account that adds them (German or English);
  * the rights are those of the pages: forms need "Fragen & Formulare: Bearbeiten", texts and the consent need
    "Studien: Bearbeiten" as well, the trigger markers "Trigger: Bearbeiten".

The questions are general and written for this project - no published questionnaire (those have authors and
licences; a lab enters its instruments itself).

Three more forms (what an EEG measurement asks beforehand, the sleep of the last night, how somebody
feels right now on three scales from 1 to 10) and a second set of markers with keys for disturbances - the
analysis can leave those times out (services/xdf_data.split_disturbances; the word it looks for is "Störung" /
"Disturbance", the end marker says "Ende" / "end").

Whole experiments (EXPERIMENTS). An experiment is ONE appointment with everything a measurement needs -
a welcome text, the short form "Befinden jetzt", the device setup, a ready task (an add-on of the app,
frontend/src/addons/tasks) and the page where the team uploads the recording. It is offered on the page
"Termine" (the study assistant that made a study of it was removed - it was one more way to build a study and
confused more than it helped); groups, devices and subjects are set in the study as usual. The code of the task comes from the page - the server checks it like every add-on
(services/addons.py) - because the tasks live with the other add-ons in the frontend.
```

#### `backend/eeg_api/services/test_centre.py`

```text
Test centre - the tests of the project, reachable from the app (Administration -> Testzentrum) instead
of the command prompt. Nothing new runs tests: the page shows the last runs (the folders tools/run_tests.py writes to
test-results/) and opens the test page (tools/testfenster.py) without its black window. On Windows the test page opens as an application window of its own (Edge or Chrome in app mode) that stays open when
the app is closed - so the start probe, which needs a closed app, runs from it too. Elsewhere it opens in a tab.

Safety - the server starts a program here, so:
  * only the fixed command "pythonw tools/testfenster.py" (no parameter comes from the request),
  * only with the right "test_centre: edit" and only for requests from this computer (the view checks both),
  * only in the project folder: an installed copy brings no tests (installation.json marks it).
The test page itself listens on 127.0.0.1 only and asks for the key of its start (see tools/testfenster.py).
```

#### `backend/eeg_api/services/trash.py`

```text
Trash folder for research data files.

Files of deleted or replaced recordings are not removed right away but moved to
MEDIA_ROOT/_trash/<date>/<original path>. A wrong delete or a wrong upload can then be undone
by hand (move the file back and re-upload it). The trash is emptied explicitly:

    python manage.py cleanup_orphans --empty-trash

No model imports here: the module is used by models and signals.
```

#### `backend/eeg_api/services/trigger_analysis.py`

```text
Trigger analysis: compares the trigger column of an uploaded EEG file with the presentation log
of the session (GET /api/recordings/<id>/trigger-analysis/).

Questions it answers:
  * Did every trigger the presentation sent arrive in the EEG file?  (matched / missing)
  * Are there triggers in the file the presentation did not send?    (extra)
  * How regular is the timing?  (deviation of each trigger from the fitted line, in ms)

The EEG file and the log have different clocks (sample counter of the amplifier vs. the laptop).
They are aligned in three steps:
  1. the most frequent time difference between equal trigger values gives a first offset,
  2. triggers are paired with that offset (coarse window),
  3. a straight line  file_time = a + b * laptop_time  is fitted through the pairs (offset + clock
     drift) and the triggers are paired again with the chosen tolerance.
Absolute latency (how long a trigger takes from the laptop into the file) cannot be measured
without a common clock; the analysis checks completeness and relative timing (jitter).

File format: CSV/TSV with a header row (g.tec Unicorn Recorder: "... CNT, VALID, DT, TRIG").
A trigger is a sample whose trigger value is not 0 and differs from the previous sample.
```

#### `backend/eeg_api/services/two_factor.py`

```text
Second factor by TOTP (RFC 6238, SHA-1, 6 digits, 30 seconds), 30 lines with the standard library, so no further package.
A code is valid one step earlier and later and only once (totp_last_step, changed with one conditional UPDATE). Wrong
codes count like wrong passwords; the counter is only reset after the second step, otherwise somebody with the password
could try codes for ever. Between the two steps the browser session holds only the account number, for five minutes.
Recovery codes are stored as hashes. must_set_up() is what AreaPermission asks when a role requires the second factor.
```

#### `backend/eeg_api/services/xdf.py`

```text
Reader for XDF files (Extensible Data Format, written by LabRecorder).

Only what the framework needs for its metadata, without extra packages: the stream list (name, type,
channels, rate, source), sample counts, first/last timestamps, clock offsets and the values of string
(marker) streams. Numeric samples are not loaded; they are only walked through when a stream footer is
missing (recording interrupted). Format: https://github.com/sccn/xdf/wiki/Specifications

File layout: "XDF:" then chunks [NumLengthBytes (1|4|8)][Length][Tag uint16][Content (Length-2 bytes)]
  1 FileHeader (XML)            2 StreamHeader (uint32 StreamID + XML)
  3 Samples (StreamID + data)   4 ClockOffset (StreamID + double collection time + double offset)
  5 Boundary                    6 StreamFooter (StreamID + XML)
```

#### `backend/eeg_api/services/xdf_data.py`

```text
Content of one stream of an XDF file for the viewer in the session report.

The samples of one numeric stream are read in a single pass and reduced to a fixed number of time
buckets (min / max / mean per channel), so even a long EEG recording becomes a small JSON answer.
Very long streams are thinned out (every n-th sample is used, `stride`); the viewer is an overview,
exact analyses are done with the analysis script of the export (analysis/xdf_analysis.py, pyxdf/MNE).

Segment means: the mean of every shown channel between two markers of a marker stream (from the start
of the stream to the first marker, then marker i to marker i+1, the last one up to the end), e.g. the
mean heart rate while each stimulus was shown.

All times are seconds on the common time axis of the file (0 = first sample of any stream; the same
axis as the "rel" times of the markers in the recording metadata, see services/xdf.py).

Time window: with `start` / `end` only that part of the stream is drawn, with the same number
of buckets (zoom). The segment means always cover the whole stream, so the table does not change while
zooming.

Disturbances: with `exclude` = {'text', 'buffer'} the markers whose text contains `text` (e.g. the
keys of the template "Störungs-Marker": "Störung: Bewegung"... "Störung Ende") start no segment; the time from
such a marker to the next one that says "Ende" / "end" - and `buffer` seconds before and after - is left out of
the segment it lies in. A disturbance marker without an end leaves out only the buffer around its moment.
```

#### `backend/eeg_api/services/xdf_writer.py`

```text
Minimal XDF writer: synthetic files for the tests and for `manage.py make_test_xdf`
(trying out the import without LabRecorder). Real recordings are written by LabRecorder.
```

#### `backend/eeg_api/services/xlsx_reader.py`

```text
Reading the first worksheet of an Excel file (.xlsx) for the imports, without extra packages.

An.xlsx file is a ZIP archive of XML files (Office Open XML, ECMA-376). Read are the cell values of the first
visible worksheet: numbers, text (shared and inline strings), TRUE/FALSE, the saved results of formulas and dates
(numbers with a date format, written as YYYY-MM-DD, YYYY-MM-DD HH:MM or HH:MM). Formatting, further sheets,
merged cells and the formulas themselves are ignored. Rows keep their Excel row number, so the check of the
import names the same line as Excel.

Old.xls files and files protected by a password are no ZIP archives; they are refused with a clear message.
Limits against "bombs": every XML part at most MAX_XML_BYTES after unpacking, no DOCTYPE (no entity tricks).
No Django here, so it can be tested on its own (services/import_csv.read_table uses it).
```

#### `backend/eeg_api/signals.py`

```text
Cleanup that has to happen whenever rows disappear, no matter how they were deleted
(API call, cascade from a parent, admin, shell):

1. Uploaded files are removed from disk when the row that owns them is deleted,
   or when the row's file is replaced by a new upload. Recording files are moved to
   media/_trash/ instead (research data; see services/trash.py).
2. Metadata (MetaDataGroupInstance + values) attached to a row through the generic
   content_type/object_id link is deleted together with that row. A GenericForeignKey
   has no database-level cascade, so without this the metadata would be left behind.

File removal is deferred with transaction.on_commit, so a rolled-back delete never
loses a file.
```

#### `backend/eeg_api/views/analysis.py`

```text
Study evaluation (services/study_analysis.py), right "reports: view":
    GET /api/analysis/study/?event=<id>&group=&page_group=&subject=&date_from=&date_to=&age_min=&age_max=
        -> {event, progress, questions}; &download=progress|questions -> CSV
    GET /api/analysis/biosignals/?event=<id>&stream_type=HeartRate&channel=0 (+ the same filters)
        -> segment means per session and their summary; &download=1 -> CSV (one row per session and segment)
        &measure=band&band=alpha&relative=1|0 -> band power of one band instead of the mean (EEG)
        &condition_question=<question id> -> summary per answer of that question of the stimuli's
        forms (condition) instead of per stimulus; the response lists the questions (stimulus_questions)
        &measure=bands -> the same as "band" and every band as a column of its own (band_<key>);
        &exclude=<text>&exclude_buffer=<seconds> -> markers whose text contains <text> (e.g. "Störung") start no
        row, and the time from such a marker to the next one that says "Ende"/"end" - plus the buffer before and
        after (default 1 s) - is left out of the value of the stimulus it falls into
    /api/analysis/study/?...&condition_question=<question id>&condition_from=subject|session
        -> question summary per answer to that question (subject's hand-added forms, or a form of the session)
        x phase instead of per group; the answer lists the possible questions (questions.condition_questions).
        Conditions from the subjects' forms need the right to read them ("subjects", as in the forms themselves).
```

#### `backend/eeg_api/views/analysis_builder.py`

```text
Analysis builder, right "reports: view":

    /api/analysis/recipes/          saved analyses (AnalysisRecipe): everybody who may read reports sees all of them
                                    and may build own ones (own_work_endpoint, eeg_api/permissions.py); only the
                                    author or an administrator changes or deletes one (403 OWN_RECIPES_ONLY)
    GET /api/analysis/table/?event=<id>&group=&page_group=&subject=&date_from=&date_to=&age_min=&age_max=
                                    the source "Fragebogen": one row per session, a column per question
                                    (services/analysis_table.py)

/api/analysis/addons/           add-ons of the builder (AnalysisAddon, services/analysis_addons.py): POST/PATCH
                                    {html} - the server checks the file and takes name, kind and settings from it;
                                    same rights as the recipes (own work, only the author changes or deletes)

The steps of a recipe are run in the browser (frontend/src/utils/analysisBuilder.js); the server checks only their
outline: a list of at most MAX_STEPS objects with a known "type", the data source first, at most MAX_JSON characters.
```

#### `backend/eeg_api/views/auth.py`

```text
Login, own account, subject mode (user and role management: views/users.py, split off).

auth/state/            GET  public   login state + "no account yet" (first start); sets the CSRF cookie
auth/setup/            POST public   create the first administrator (only while there is no account)
auth/login/            POST public   {username, password}; 5 failed attempts -> locked for 5 minutes
auth/logout/           POST
auth/me/               GET/PATCH     own data (first/last name, language; Preferences)
auth/change-password/  POST          {old_password, new_password}
auth/pin/              POST          {password, pin} PIN to leave the subject mode ('' removes it)
auth/meta/             GET           areas and levels for the role editor
auth/kiosk/start/      POST          {session} lock this browser to the runner of one session
auth/kiosk/exit/       POST          {secret} PIN or password of the logged-in user
auth/view-as/          POST          {role: <id> | null} administrators: look at the app as one role
auth/directory/        GET           active staff accounts (id, name) for the study staff list
```

#### `backend/eeg_api/views/backups.py`

```text
Backups in the app (services/backups.py), area "backups":
view = the list, edit = make and download a backup (the zip holds all data of the lab), delete = delete a backup
and order or cancel a restore (a restore replaces every entry).

    GET    admin/backups/                      the backups, free space, an ordered restore, the last restore
    POST   admin/backups/                      {media: true|false} -> a backup now (201)
    GET    admin/backups/<name>/download/      the zip (to keep a copy elsewhere)
    DELETE admin/backups/<name>/               a backup made by hand
    POST   admin/backups/<name>/restore/       {confirm: <name>} -> order the restore for the next start
    DELETE admin/backups/restore/              cancel the order

Errors: 400/404 with {error_code: 'BACKUP', code, params, detail} - the page translates `code` (backups.problem.*).
Every action is written to the audit log (download too: the zip holds all data of the lab).
```

#### `backend/eeg_api/views/client_errors.py`

```text
Errors of the app in the browser, written to the log of the server.

A page that breaks on a tablet in the lab shows a message there - but nobody sees it afterwards. The app reports
unexpected JavaScript errors here (frontend/src/utils/errorReport.js); they appear in backend/logs/backend.log
(and in the server window) as lines starting with "Browser error", next to the errors of the server.

POST /api/client-errors/  {message, source, info, path, stack}
  -> 204, always (reporting must never cause another error message in the browser).
Every logged-in browser may report, also in subject mode. No personal data is taken from the report: only the
five fields above, cut to a fixed length, without line breaks (a report cannot fake further log lines). At most
REPORT_LIMIT reports per account within REPORT_WINDOW seconds are written.
```

#### `backend/eeg_api/views/form_exchange.py`

```text
A form as a file (services/form_exchange.py):

    GET  /api/metadata/groups/<id>/export/   the form with its questions as "<name>.eeg-form.json" (right: reading
                                             "Fragen & Formulare")
    POST /api/metadata/groups/<id>/duplicate/ a copy "<name> (2)" with the same questions (right:
                                             editing "Fragen & Formulare")
    POST /api/metadata/form-import/          {"content": <the file's JSON, object or text>, "dry_run": true|false}
                                             dry_run -> what would be created; else it is created (right: editing
                                             "Fragen & Formulare")
```

#### `backend/eeg_api/views/imports.py`

```text
CSV imports (services/imports.py):
    POST /api/import/<kind>/            file + mode=fill|overwrite, dry_run=1 (default: only check),
                                        event, group (subjects: default study/group), group_id (session-forms),
                                        create_sessions=1 (answers)
    GET  /api/import/<kind>/template/   empty CSV template (answers: ?event=&group=&page_group=,
                                        session-forms: ?group_id=&event=)
kind = subjects | answers | session-forms | table-forms. Rights: subjects -> "subjects: edit" (names/birthday also
need "personal_data: edit", assignments "studies: edit"); answers and session-forms -> "sessions: edit" for the
study/group of every session; table-forms (model=stimulus|location|...|subjectprofile, group_id) ->
"edit" of the table's area (permissions.MODEL_AREAS), studies per row.
```

#### `backend/eeg_api/views/lab_guides.py`

```text
Guides of the lab:

    /api/lab-guides/        the lab's own short guides (LabGuide): everybody who works with the app reads the
                            published ones (eeg_api/permissions.py, BASENAME_AREAS: public_read). Writing is a
                            right of its own, set per role like every other: "guides: edit" creates
                            and changes guides and sees the drafts, "guides: delete" deletes them.

The text is Markdown kept as plain text. The server never renders it; the browser does, with the renderer of the
manual (frontend/src/utils/markdown.js escapes everything, DOMPurify cleans the result).
```

#### `backend/eeg_api/views/lsl.py`

```text
LSL recordings, area "sessions":

lsl/incoming/   GET   XDF files of LabRecorder waiting in the LSL folder (with their streams)
lsl/import/     POST  {session, file, description?, device_instance?} -> Recording of type LSL
                      (study roles: only for sessions of their study/group)
recordings/<id>/xdf/  POST  read the XDF file again (stream list + check against the session's triggers)
```

#### `backend/eeg_api/views/mail.py`

```text
E-mail administration, area "users":

mail/status/            GET   mode (off/file/console/smtp), sender, folder, app address
mail/test/              POST  {to?} test mail (default: own address)
mail-log/               GET   every notification with its status (?status=&template=&q=&page=)
mail-log/<id>/eml/      GET   the recorded mail as.eml file (also when mail is switched off)
```

#### `backend/eeg_api/views/my_data.py`

```text
"Meine Daten": what a subject account may see of itself.

my/data/                    GET  own profile, studies, sessions (open/done for self entry), forms attached to the
                                 subject
my/sessions/<id>/answers/   GET  own answers of one session (subject pages only)

The pages to fill in are opened in the normal runner (sessions/<id>/blueprint|saved_metadata|
save_metadata); AreaPermission lets a subject account use these only for its own sessions that
are marked for self entry (Session.subject_entry), and only the subject pages.
```

#### `backend/eeg_api/views/preview.py`

```text
GET /api/preview/?component=<id> | ?page=<id> | ?page_group=<id> - the pages and components of ONE of
the three in the shape the session runner reads (services/snapshots.preview_pages, built by the same
functions as the snapshot of a session, so preview and session cannot drift apart). Read-only, for everybody
who may see the study setup (area "studies"). Exactly one of the three has to be named; anything else, also an
id that does not exist, is "not found" - no new message to translate. The web app uses it for the eye in the
lists (RunnerPreview) and for the builder of an appointment (PageBuilder), which reads the structure here
and writes with PATCH on pages/ and page-groups/.
```

#### `backend/eeg_api/views/server.py`

```text
Right "server": view = state, edit = test a connection, delete = order a change. Changes only from this computer: a
tablet must not switch the database of the lab computer, and the password must not travel through a network without
encryption.
```

#### `backend/eeg_api/views/support.py`

```text
Help and practice in the app (services/support.py) - area "users" like the backups, so every role
that may see the administration gets it, and the roles decide (view = help package, edit = demo study):

    GET  admin/help-package/   the help package as a download (EEG-Framework-Hilfepaket_<date>.zip)
    GET  admin/demo-data/      is the demo study there?
    POST admin/demo-data/      {"action": "create" | "reset" | "delete"}
```

#### `backend/eeg_api/views/system_settings.py`

```text
System settings and retention, area "users" (administration):

admin/settings/     GET   settings + what a clean-up would remove now + state of the backups
                    PUT   change settings (partial); every change is written to the audit log
admin/retention/    GET   preview of the clean-up
                    POST  remove audit log / outbox entries older than the retention (and their.eml files)
```

#### `backend/eeg_api/views/take_home.py`

```text
Questionnaire for at home (services/take_home.py):
    GET  /api/take-home/overview/?event=<id>   every subject of the study with every appointment: is there a
                                               questionnaire for at home, was a file made, is the answer back?
    POST /api/take-home/files/                 {items: [{subject, phase}], reply_to, note} -> the file (one item:
                                               .html, several:.zip). Creates the sessions that do not exist yet.
    POST /api/take-home/answers/               answer files (files) and/or answer codes (text), mode=fill|overwrite,
                                               dry_run=1 (default: only check) -> one row per answer
Rights: "sessions: view" for the overview, "sessions: edit" in the study/group of every session for the rest
(a study role is enough: every item / answer is checked on its own).
```

#### `backend/eeg_api/views/templates.py`

```text
Templates (services/templates.py). Since offered where they are needed: "Aus Vorlage" on
the pages Formulare, Bausteine and Marker-Gruppen, the experiments on the page Termine.

templates/   GET   [{id, kind, areas, added, count, allowed}] - what can be added and what is there already
             POST  {packs: [ids]} adds the packs not there yet, in the language of the account
                   -> {created: {id: [names]}, skipped: {id: reason}, templates: [...]}

The page lies under Studienaufbau (area "studies"); a pack also needs "edit" in its own areas (forms: "metadata",
markers: "triggers").

templates/experiments/: whole experiments - one appointment with a ready task in it.
             GET   [{id, areas, added, page_group, tasks, forms, pages, allowed}]
             POST  {experiment: id, tasks: {task key: {name, html}}} - the code of the tasks comes from the page
                   -> {created: [names], templates: [...]} (201) or {created: [],...} when it was there (200)
```

#### `backend/eeg_api/views/test_centre.py`

```text
Test centre in the app (services/test_centre.py), area "test_centre":

    GET  admin/test-centre/         is there a test page (project folder)? the last runs with their results
    POST admin/test-centre/open/    opens the test page (edit) -> {url, window}: window = in an application window of
                                    its own (Windows); only from this computer
    GET  admin/test-centre/check/   The system check - works in every copy, also an installed one
```

#### `backend/eeg_api/views/tutorial.py`

```text
Interactive tours (frontend: components/tour, utils/tours.js):

    GET    /api/tutorial/            {tutorial: {done, dismissed, welcome_seen}, practice: {...} or null}
    PATCH  /api/tutorial/            merges {done: [tour ids], dismissed, welcome_seen, help_hint_seen}; reset=1
                                     forgets "done". Earlier it also kept a way (compact | guided) and the
                                     version last seen; both went with the two ways and the list of functions,
                                     old values in the stored state are simply not sent any more.
    DELETE /api/tutorial/learning/   removes what the account made in the hands-on tours (services/learning.py)
    POST   /api/tutorial/practice/   creates the practice study of this account (services/practice.py)
    DELETE /api/tutorial/practice/   deletes it again (with everything done in it)

Every logged-in account may use these (also subject accounts for the tour "Meine Daten", but they get no
practice study). The state is per account, so a lab computer shared by several people keeps each one's progress.
```

#### `backend/eeg_api/views/users.py`

```text
User and role management (area "users") - earlier part of views/auth.py.

users/                 CRUD (no delete: deactivate), POST users/<id>/reset-password/
roles/                 CRUD (administrator role read-only, used roles cannot be deleted)
```


### Engine

#### `engine/access.py`

```text
Who may use which part of the engine.

Two levels:
  control  triggers (/ws), LSL settings and recording, starting and stopping sources: only the app on this computer
           (the lab PC). The browser's Origin must be one of ALLOWED_ORIGINS and the connection must come from this
           computer - 127.0.0.1,::1 or, in lab network mode, one of its own network addresses (the app opened as
           http://<this computer>:8000 on the lab PC itself). ENGINE_ALLOW_REMOTE_TRIGGERS=1 lifts the second condition.
  view     status pages (LSL status, visible streams, sources, live view): in lab network mode (start.bat lan sets
           EEG_LAN=1) also tablets and PCs of the lab network - when the page comes from the app on this computer
           (Origin http://<this computer>:8000 or:5173, or another address of ENGINE_ALLOWED_ORIGINS that is not
           "localhost") and the device has a private network address. Read only: pairing codes of the smartwatch
           bridge are left out (lsl_api.py).
Devices (smartwatch bridge /ws/biomarker, /ws/heartrate) are not affected: they have their own pairing code.

Configuration (environment variables):
  ENGINE_ALLOWED_ORIGINS        comma separated, default: the development servers (:5173) and the stable server
                                (:8000) as localhost and 127.0.0.1; in lab network mode this computer's addresses are
                                added automatically
  ENGINE_ALLOW_REMOTE_TRIGGERS  1 = control from other computers too (not needed for status pages)
  EEG_LAN                       1 = lab network mode (set by start.bat lan)
```

#### `engine/labrecorder.py`

```text
Remote control of LabRecorder.

LabRecorder (https://github.com/labstreaminglayer/App-LabRecorder, free, MIT licence) writes every
selected LSL stream - EEG, smartwatch, the engine's markers - into one XDF file with a common time base.
With "EnableRCS" ticked it listens on TCP port 22345 for text commands, one per line:

    update                     refresh the stream list
    select all | select none   tick all / no streams
    filename {root:C:\data} {template:S001_session12.xdf} {participant:S001} {session:12} {task:run1}
    start | stop

RCS has no status query, so the engine remembers what it started itself and checks that the file
appears (start) and is complete (stop). Everything here is blocking; the API calls it in a thread.

Space_check - the free space of the recording folder, part of the checks before a recording. A full
drive stops LabRecorder in the middle of a session; below 1 GB the check warns, below 100 MB it blocks the start.
```

#### `engine/labrecorder_app.py`

```text
Finding and starting LabRecorder.

Earlier the presentation page said "LabRecorder not reachable - start it and tick EnableRCS" in red, and people had
to know where LabRecorder was, start it by hand and find the tick box. Now the engine does that:

  * find:  where LabRecorder.exe is - the path in the LSL settings ("labrecorder_path"), ENGINE_LABRECORDER /
             LABRECORDER_EXE (start.bat lsl), the folder tools\LabRecorder\ of the program (where DEVELOPER.md
             says to unzip it, and where the setup puts it), or the usual places
             of a manual installation (Program Files, %LOCALAPPDATA%\Programs, Desktop, Downloads, Documents).
  * write_config: a configuration of its own (labrecorder.cfg next to lsl_settings.json): RCSEnabled=1 (remote
             control on from the start - nobody has to tick "EnableRCS"), RCSPort as in the settings, StudyRoot =
             the recording folder the backend imports from. Keys as documented in LabRecorder.cfg of
             github.com/labstreaminglayer/App-LabRecorder.
  * start: starts "LabRecorder.exe -c labrecorder.cfg" (only for an address on this computer) and waits until
             the remote control answers.

LabRecorder is free software (MIT licence). Nothing is downloaded here.
```

#### `engine/live.py`

```text
Live view of running biomarker sources, WebSocket /ws/live.

Only for looking at the signal: fast streams (EEG 250 Hz) are reduced to one min/max pair per channel
and 20 ms bucket (envelope, so spikes stay visible), slow ones (heart rate) are sent as they are.
The recording itself never goes through here: it runs LSL outlet -> LabRecorder (XDF), so a slow or
closed browser cannot lose recorded data.

Signal quality: for EEG streams the engine estimates once per second, per EEG channel and
over the last 2 seconds, whether the signal looks usable - a rough guide while putting on the electrodes
(the Unicorn has no impedance measurement), not a measurement:
    flat   RMS below 0.3 uV            no signal (electrode not connected, amplifier saturated)
    noisy  RMS above 50 / 100 uV       poor contact or movement ("check" / "bad")
    line   > 50 % of the power at 50 Hz  mains hum (electrode loose, cable near a power supply)
The RMS is taken after a 1 Hz high-pass filter (the raw Unicorn signal has a large DC offset). The battery
channel of the Unicorn (percent) is passed on as well.
```

#### `engine/lsl_api.py`

```text
HTTP/WebSocket endpoints for LSL, LabRecorder and biomarker sources.

Status (view: the frontend on this computer; in lab network mode also the app on tablets and PCs of the lab
network, See access.py; the answers say with "control" whether this client may also control):
  GET  /lsl/status                 LSL availability, mode, marker stream, LabRecorder, recording
  GET  /lsl/streams?wait=1         every visible LSL stream
  GET  /sources                    registered biomarker sources and their state (pairing codes only for control)
  WS   /ws/live                    reduced live data of running sources (display only)
Control (only the frontend on this computer, like the trigger channel; ENGINE_ALLOW_REMOTE_TRIGGERS=1
opens it for other computers):
  PUT  /lsl/settings               mode (local/lab), known computers, LabRecorder address, folder...
  POST /lsl/preflight              checks before a recording (pylsl, markers visible, LabRecorder, EEG, free space...)
  POST /lsl/recording/start        {session_id, participant, task}: LabRecorder records into one XDF file
  POST /lsl/recording/stop         stops and waits until the file is complete
  POST /lsl/recording/forget       LabRecorder was stopped by hand: forget the remembered recording
  POST /lsl/labrecorder/start      Start LabRecorder with remote control on (labrecorder_app.py)
  GET  /sources/{kind}/discover    devices / streams the source could use (scans, so it counts as control)
  POST /sources/{kind}/start       {config}
  POST /sources/{kind}/stop
  POST /sources/smartwatch/pairing new pairing code for watches (bridge started with "Kopplungscode")
Devices (any computer in the network):
  WS   /ws/biomarker               smartwatch bridge (protocol: sources/smartwatch.py)
```

#### `engine/lsl_support.py`

```text
Lab Streaming Layer (LSL) support of the engine.

* pylsl is optional. Without it (or without its bundled liblsl) the engine runs exactly as before:
  LSL_AVAILABLE is False and GET /lsl/status says why.
* Network mode (engine/lsl_settings.json, page "Geräte & Aufnahme" in the app):
    local  ResolveScope = machine: only streams of this computer. Works without any network and in
           networks that block multicast (KnownPeers 127.0.0.1 asks this computer directly).
    lab    default scope plus KnownPeers: the listed computers are asked directly (unicast), so their
           streams are found even where multicast is blocked (university Wi-Fi, managed switches).
  The mode is written to engine/lsl_api.cfg and LSLAPICFG points liblsl to it BEFORE pylsl is imported.
  liblsl reads its configuration once per process: after a change of mode the engine and LabRecorder
  (and every other LSL program that uses the file) have to be restarted.
* Optionally the same file is installed user-wide (%USERPROFILE%\lsl_api\lsl_api.cfg), so LSL programs
  that are started by hand (Unicorn LSL, LabRecorder from the start menu) use the same mode.
```

#### `engine/poc_heartrate.py`

```text
Heart-rate hub (proof of concept): every message of one client (watch/phone) is relayed to all other
clients (page "Geräte & Aufnahme"). Since the values are also recorded as LSL stream while
the smartwatch bridge runs (page "Geräte & Aufnahme"); new watch apps use /ws/biomarker (sources/smartwatch.py).
```

#### `engine/stimuli_player_sync.py`

```text
Trigger relay: browser (SessionControlView) --WebSocket--> this engine --UDP--> recorder.

Every trigger is
  * sent as UDP datagram to the recording software (udp_markers.py; default: Unicorn Recorder on 127.0.0.1:1000),
  * pushed into the LSL marker stream "EEGFramework-Markers" (if pylsl is installed;
    LabRecorder records it into the XDF file next to the EEG), its LSL time goes into log and ack,
  * timestamped by the engine (wall clock + monotonic clock, nanoseconds),
  * written to a CSV log (engine/logs/triggers_YYYY-MM-DD.csv) as ground truth,
  * acknowledged back to the browser, so the UI knows the trigger really left the engine.

Message format (browser -> engine):
  {"type": "trigger", "id": "<client id>", "trigger_value": "1", "description": "Start: Song A",
   "client_ts": <epoch ms, float>, "session_id": <optional>, "run_id": <optional>}
  {"type": "ping", "client_ts": <epoch ms>}
The legacy format {"trigger_value":..., "description":...} is still accepted.

Configuration (environment variables):
  TRIGGER_UDP_HOST            default 127.0.0.1 (until a target is saved in the app)
  TRIGGER_UDP_PORT            default 1000
  TRIGGER_LOG_DIR             default <engine>/logs
  ENGINE_ALLOWED_ORIGINS      comma separated, default http://localhost:5173,http://127.0.0.1:5173 (development
                              servers) and http://localhost:8000,http://127.0.0.1:8000 (stable server,);
                              in lab network mode (EEG_LAN=1) this computer's addresses are added
  ENGINE_ALLOW_REMOTE_TRIGGERS set to 1 to accept trigger connections from other machines
                              (also opens the LSL/source control endpoints, see lsl_api.py)
  Who may do what (triggers and control: this computer; status pages: also the lab network): access.py
  TRIGGER_LSL                 set to 0 to switch the LSL marker stream off (default on)
```


#### `engine/udp_markers.py`

```text
The UDP target of the markers: on or off, computer, port. Set on the page of the presentation, stored with the LSL
settings (lsl_settings.json), used at once without a restart.

The name of the computer is looked up when the target is saved or a page connects, never while a marker is sent: a
name that does not answer would hold the marker for seconds. UDP has no receipt. "ok" means the marker left this
computer, so the test button says "must be visible in the Unicorn Recorder" and not "arrived". With UDP switched off,
ok depends on the LSL stream; without both the marker is only in the log, which is fine for pulse without EEG.
```

### Engine: sources

#### `engine/sources/__init__.py`

```text
Biomarker sources of the engine.

Every module in this folder whose name does not start with "_" is imported at start-up; every
BiomarkerSource subclass in it with a `kind` is registered. A new device = a new file here
(copy _template.py), then restart the engine. A module that fails to import (missing driver)
does not stop the engine: it is listed with its error in GET /sources.
```

#### `engine/sources/_template.py`

```text
TEMPLATE for a new biomarker source - copy this file, e.g. to sources/my_eda_sensor.py
(file names starting with "_" are ignored), adapt the marked places and restart the engine.
The source then appears on the page "Geräte & Aufnahme" and can be started there; its samples go into
an LSL stream (LabRecorder records it with EEG and markers) and into the live view.

Step-by-step guide: docs/biomarker-adapter.md

Three typical cases:
  A) The device has its own LSL app (e.g. Unicorn LSL, many eye trackers):
     do not copy this file - subclass LslInletSource in a few lines (see unicorn.py).
  B) The device sends to the engine over the network (watch/phone app):
     use the smartwatch bridge (/ws/biomarker) - no code needed, or copy smartwatch.py.
  C) The engine reads the device itself (serial port, Bluetooth, vendor SDK): this template.
```

#### `engine/sources/base.py`

```text
Interface every biomarker source implements. How to add a new device: sources/_template.py
and docs/biomarker-adapter.md.

A source delivers samples by calling emit(samples, timestamps=None) from its run coroutine:
    samples     list of samples, each a list with one value per channel ([[72.0]] for one heart rate)
    timestamps  LSL times (lsl_support.local_clock) per sample, or None = "just now"
                (for a chunk the last sample gets "now", the ones before are spaced by 1/nominal_srate)
The engine then
    * pushes them into the source's LSL outlet (publishes_lsl = True), from where LabRecorder records them
      into the XDF file together with the markers and the EEG,
    * passes them to the live view (/ws/live, reduced for display only).
Sources whose device already sends LSL itself (publishes_lsl = False, e.g. the Unicorn via its LSL app)
are only read for the live view; LabRecorder records the device's own stream.
```

#### `engine/sources/ble_heartrate.py`

```text
Heart rate over Bluetooth Low Energy - the standard "Heart Rate" profile.

Many sports watches and chest straps send their heart rate with this profile, without any app:
Garmin ("Herzfrequenz senden" / Broadcast heart rate), Polar ("HF mit anderen Geräten teilen"), Coros,
Suunto, many Amazfit/Huawei models, chest straps (Polar H10, Garmin HRM, Wahoo...). Apple Watch and
Wear OS watches do not do this by themselves (they need an app, see docs/biomarker-adapter.md).

The engine connects directly (no phone needed), publishes an LSL stream "BLE-HeartRate" (LabRecorder
records it with the EEG and the markers) and shows it in the live view. Chest straps and some watches
also send RR intervals (time between two heart beats, 1/1024 s resolution) - the basis of heart rate
variability. With RR intervals every beat becomes one sample [heart_rate, rr_interval_ms] whose time
stamp is the estimated time of that beat; without them every notification (about 1 per second) is one
sample [heart_rate, NaN].

Needs the free package bleak (venv\Scripts\python.exe -m pip install bleak) and Bluetooth on the
laptop (Windows 10/11: built in). bleak is optional - without it the source is listed as "not
available" with the install hint. If the connection drops, the source reconnects by itself; the LSL
stream stays open, so the recording just has a gap.
```

#### `engine/sources/lsl_inlet.py`

```text
Base class for devices that already publish LSL themselves.

The engine only reads such a stream for the live view (publishes_lsl = False); LabRecorder records the
device's own stream directly, so nothing is copied and nothing can get lost on the way.
A device that speaks LSL needs only a few lines: subclass LslInletSource, set kind/label/modality and
optionally match (which streams to suggest) and default_labels (if the stream has no channel names).
See unicorn.py.
```

#### `engine/sources/manager.py`

```text
Starts and stops biomarker sources and routes their samples:
source.run --emit--> LSL outlet (recorded by LabRecorder) + live view (/ws/live).
```

#### `engine/sources/smartwatch.py`

```text
Smartwatch bridge: a watch or phone app sends its values to the engine over the network,
the engine publishes them as an LSL stream (LabRecorder records them with the EEG and the markers)
and shows them in the live view.

Endpoint: ws://<address of the recording laptop>:8001/ws/biomarker  (address: page "Geräte & Aufnahme")

Watch -> engine (JSON, one message per frame):
    {"type": "hello", "device": "Galaxy Watch 6", "code": "482913"}        names the device; "code" = the
                                                   pairing code shown on the recording laptop (only needed
                                                   when the bridge was started with "Kopplungscode")
    {"type": "sample", "value": 72, "ts": 1731650000123}                   ts optional: device time,
    {"type": "sample", "values": [72, 0.98], "ts": 1731650000.123}         epoch milliseconds or seconds
    {"type": "samples", "items": [{"value": 72, "ts":...},...]}          several at once (after a gap)
    {"type": "pong", "t0": <t0 from the ping>, "t1": <device time ms when the ping arrived>}
    {"bpm": 72, "timestamp":...}                                           old /ws/heartrate format
Engine -> watch:
    {"type": "welcome", "bridge_active": true, "engine_ms":..., "pairing_required": false, "paired": false}
    {"type": "ping", "t0": <engine time ms>}       every 5 s; answering it lets the engine convert the
                                                   device times exactly (offset + network delay)
    {"type": "error", "error": "...", "code": "PAIRING_REQUIRED" | "WRONG_CODE" | "TOO_MANY_ATTEMPTS"}

Pairing (optional): with "Kopplungscode verlangen" the bridge only records devices that sent
the 6-digit code of the "Geräte & Aufnahme" page in their hello message, so a stranger's phone in the lab
network cannot add values. After 5 wrong codes an address is blocked until a new code is generated.
Devices that were paired stay paired when a new code is generated.

Time base: with ping/pong the device time of each value is converted to engine time (NTP-style offset,
measurement with the shortest round trip wins) and then to the LSL clock. Without pong, or without a
device time, the arrival time at the engine is used (minus half the round trip if known).
```

#### `engine/sources/test_signal.py`

```text
Test signal: an artificial EEG-like stream, to try out the whole chain without any device
(live view, LabRecorder, XDF import). Also works without pylsl (then only the live view).
```

#### `engine/sources/unicorn.py`

```text
g.tec Unicorn Hybrid Black via the "Unicorn LSL" app of the Unicorn Suite.

The app publishes the EEG as an LSL stream; LabRecorder records it into the XDF file together with the
engine's markers and the smartwatch. The engine only reads it for the live view.
Note: the Bluetooth connection belongs to one program at a time - while Unicorn LSL streams, the
Unicorn Recorder cannot record (and the other way round). Classic workflow (Unicorn Recorder + UDP
triggers) and LSL workflow (Unicorn LSL + LabRecorder) are therefore alternatives per session.
```


### Web app

#### `frontend/src/addons/aiTemplate.js`

```text
The template people without programming experience give to any AI: rules, the skeleton of
an add-on file and a complete example. Written for weak AIs too: short rules, one fixed structure, one
example to copy from. The editor copies it (button "KI-Vorlage kopieren"); docs/addons.md explains the steps.
```

#### `frontend/src/addons/analysis/index.js`

```text
Example add-ons of the analysis builder: offered with one click on the builder page and part of
the AI template. "LabChart-Text einlesen" reads the text exports of LabChart Lightning (the program of the EMG
practical course that inspired the builder); "Prozent vom Maximum" turns a column into % of its maximum (% MVC).
```

#### `frontend/src/addons/analysisTemplate.js`

```text
The template for an AI that writes an add-on of the analysis builder. Same idea as the template of
the add-on components (aiTemplate.js): short rules, one fixed skeleton, one complete example to copy from - written
for weak AIs too. The builder page copies it (button "KI-Vorlage kopieren"); docs/addons.md explains the steps.
```

#### `frontend/src/addons/recordingTemplate.js`

```text
The prompts for add-ons on recordings: five topics (heart rate, bands, response to markers, quality, something else), each in
German and English, with and without Python - and Python for the other two kinds. Every topic names the exact
columns the add-on has to return and what the example recording contains, so checkAgainstSample can say whether
the AI calculated correctly ("about 300 ms, the add-on says 312 ms"). Why fixed columns: without them the app cannot know
which number is the answer. A result with other columns is simply not judged.
```

#### `frontend/src/addons/worker/js-bridge.js`

```text
Runs inside the worker before an add-on in JavaScript: the object `eeg`, the helpers of a recording (channel, markersOf,
indexAt, between) and the way back. The code of the add-on is started with __load, one <script> after the other.
```

#### `frontend/src/addons/worker/python-host.js`

```text
Starts Pyodide inside the worker without a network: the files come with the message "boot", fetch is replaced by a look into
them, the loader and the core are imported from blob addresses. A classic worker on purpose - in a sandboxed frame a
module worker from a blob address does not start.
```

#### `frontend/src/addons/worker/bridge.py`

```text
The Python side: Recording (data, times, markers, helpers, to_mne), the table as a DataFrame, and the way back - DataFrames, numpy
numbers, NaN and Matplotlib figures become what the app understands. to_mne places the markers by the sample they fall on
(index / rate), not by their time: LSL recordings drift against the nominal rate and may have gaps, and MNE assumes a
regular rate. Errors come back with the line of the add-on, short enough to hand to the AI.
```

#### `frontend/src/addons/tasks/index.js`

```text
Ready tasks: add-ons a lab adds with one click - under Bausteine -> "Aus Vorlage"
and that can be loaded in the add-on editor like the examples - to look at the code or to change it.
Every task is ONE file, speaks German or English (eeg.language), sends its markers itself and saves what a
thesis needs: counts, reaction times and the single values of every trial (JSON; the analysis builder unpacks
them with "Umformen -> Liste aufklappen"). Marker codes do not overlap: rest 21-29, oddball 31-33,
go/no-go 41-43, Stroop 51-54, n-back 61-63, breathing 71-79, stimuli 80-89; the keys for disturbances use 91-99.
Every file passes the add-on check without hints (tests/unit/iteration54.test.js).
```

#### `frontend/src/components/auth/PasswordInput.vue`

```text
A password field with an eye button: shows what was typed, e.g. to check a long password
       before it is saved. id, autocomplete and required go to the input; the label points at it.
```

#### `frontend/src/components/domain/AddonAiAssistant.vue`

```text
The add-on assistant of the analysis builder: four steps for people who can describe what they
       need but cannot write code - describe, copy the order for an AI, paste the AI's answer, try it out and save.
       A dialog of normal width: the card of tour 21 stands beside it and must not cover it.
```

#### `frontend/src/components/domain/AddonSettingsForm.vue`

```text
The settings of an add-on of the analysis builder: the types of the add-on components plus
       "column" - a column of the table above (numbers: only number columns; optional: may stay empty).
```

#### `frontend/src/components/domain/AddonPictures.vue`

```text
The pictures and charts an add-on gave back, one at a time with a choice per recording: with 24 recordings a page full
of curves would hide the table.
```

#### `frontend/src/components/domain/BuilderBoxplot.vue`

```text
Box plot of a "Diagramm" block, drawn by the app itself: chart.js has none, and an extra package
       would be a download. Box = the middle half of the values, line = median, whiskers = the last values within
       1.5 box lengths (Tukey), dots = outliers. Data: utils/analysisBuilder.boxData.
       The same drawing shows means with error bars (chart.kind 'means', utils/analysisBuilder.meansData):
       a dot at the mean, a bar of one standard error or of the 95 % interval to each side.
```

#### `frontend/src/components/domain/BuilderChart.vue`

```text
The chart of a "Diagramm" building block of the analysis builder: bars, a line, or points with
       the line of best fit. Under it "Als Bild speichern" (utils/chartImage.js). Its
       labels and grid follow the light or dark theme; the saved picture is always light. Kind 'hist' -
       bars that touch, one per class of values (utils/analysisBuilder.histogramData).
```

#### `frontend/src/components/domain/PythonPackCard.vue`

```text
The optional Python package: state, download with progress, from a file, save for other computers, remove. Shown on the page of
the builder and right where an add-on needs it.
```

#### `frontend/src/components/domain/RecordingSource.vue`

```text
The data block "Aufnahme mit einem Add-on auswerten": add-on, study (or the example recording), settings, run with progress and
cancel. Runs only on a click - a study can take minutes - and keeps the result with the analysis, together with what it
was made from; when the choice changes it says so instead of showing an old table as new. Markers and channels are
offered from what really occurs; a preset that does not occur is left open.
```

#### `frontend/src/components/domain/RightsMatrix.vue`

```text
One matrix area x level for global roles and study roles. The tabs of a study page can be set
       one by one (otherwise they follow "Studien"); sessions and subjects can be limited to own entries. Levels
       above the editor's own rights are disabled: nobody hands out more than they have.
```

#### `frontend/src/components/domain/TemplatePicker.vue`

```text
"Aus Vorlage" - the ready content of ONE page (utils/templates.js: forms, components, markers,
       appointments). Before, all of it stood on its own page "Vorlagen". A button on the page opens this dialog;
       what is added becomes an ordinary entry of the page ("added" -> the page loads its list again). On the page
       Termine it shows the two ready experiments as cards with their own button (templates/experiments/) instead
       of the list with ticks - an experiment is one whole appointment, not a pack.
```

#### `frontend/src/components/domain/event/PageBuilder.vue`

```text
The builder of an appointment (groupId) or of one page (pageId): the pages in their order, inside them the
components, beside them the chosen page as the session shows it (runner/PreviewPage). It stands on a page of its
own (views/events/AppointmentView.vue, PageView.vue). Every change is ONE request and saved at once (PATCH
pages/<id>/ {components} or page-groups/<id>/ {pages}); afterwards the structure is read again from
/api/preview/ - the page never guesses what the server did. Changes go through useSaveQueue one after the other
and find their entry by id: two quick clicks used to send the state before the first one and lost a change.
A page that other appointments use says so, because its components change there too. "Neuer Baustein" first asks
for the kind (utils/componentKinds.js), then opens ComponentDialog; the questions of a questionnaire open in the
builder of the form with ?from=, which leads back.
```

#### `frontend/src/components/domain/event/ComponentDialog.vue`

```text
Create or change a component. The name may stay empty: ComponentSettings suggests one from the content (first
words of a text, name of the form or playlist). Pictures and documents are uploaded in place (MediaPicker), a form
or playlist that does not exist yet is created by typing its name. The save button waits until the content is
complete (parameterReady in utils/componentKinds.js). A component used on other pages says so.
```

#### `frontend/src/components/domain/event/StudyDesign.vue`

```text
The tab "Aufbau": every column is a group with its appointments from top to bottom, devices at the appointment.
It replaced four tabs (appointments, groups, schedule per group, device pool). A study without a group shows the
column "Alle Probanden" that does not exist yet; the first appointment creates it. An appointment added to a group is
added to the study (EventPageGroup) and a device to the pool by itself, so nobody has to know these two tables.
Appointments of the study that belong to no group are listed below with a way to take them out.
```

#### `frontend/src/components/domain/event/AddSubjectsDialog.vue`

```text
"Probanden hinzufügen": pick existing subjects or create a series. utils/subjectSeries.js continues the most used
pattern of the identifiers (S-040 -> S-041, S-042 ...) and refuses identifiers that exist. The group is fixed, drawn
at random in equal parts, or left open. The subjects are created one after the other; when one fails, the dialog says
how many are already in and continues with the rest at the next click.
```

#### `frontend/src/components/domain/lsl/LabRecorderStart.vue`

```text
LabRecorder with one click. The engine knows where it is (bundled by the setup, or found in the
       usual places) and starts it with the remote control on - nobody has to tick "EnableRCS" any more.
```

#### `frontend/src/components/domain/masterdata/NamedRecordsPage.vue`

```text
The page of a table whose rows have a name, a category and a description - Standorte and Hersteller.
       Earlier both pages were the same 240 lines with other addresses; views/masterdata/LocationView.vue and
       ManufacturerView.vue now only name the table (entity for the forms of the registry, endpoint,
       categoryEndpoint, titleKey, hintKey). The other master data pages have fields of their own and stay
       separate.
```

#### `frontend/src/components/domain/presentation/PreflightCard.vue`

```text
The pre-check of the presentation. It stands on the stage as long as nothing runs: in the middle while something is
missing, small in the corner when everything is fine. It lists only what is still open - with the wording of a task
("Playlist wählen") - and folds what is fine. A line with "go" is a button: "#control-playlist" puts the cursor into that
field, a name such as "markers" opens that panel. The check of the media only exists once a playlist is chosen, the one of
the roles once a marker group is chosen. A missing engine is said here and in the bar, not in the recording card.
```

#### `frontend/src/components/domain/presentation/PresentationOptions.vue`

```text
The panel "Optionen": transition markers, black screen, photodiode, break. Closed at first, because most runs need none of
them.
```

#### `frontend/src/components/domain/presentation/RecordingPlanCard.vue`

```text
The panel "Aufnahme" of the presentation - one place for the ways to record: three ticks, each with its details below
(MarkerTargetRow, PulseRecordingRow, LslRecordingCard), and they can be combined. The first is a setting of the engine (it
applies to this computer), the other two are remembered in the browser. The panel stays mounted when it is closed
(PanelDock "keep"), because start() and stop() run through it. Order at the start: LSL first (it fails more often), then
the pulse; if one of them does not start, the presentation does not start either.
```

#### `frontend/src/components/domain/presentation/StimulusStage.vue`

```text
What the participant sees, and nothing else: picture, film, text or sound, the black screen and the square for the
photodiode. No button and no file name - a name such as "sad_music.mp3" would tell the participant what to feel; for a
sound there is only a note symbol. It is moved between the two windows as a whole (useStageWindow), so it must not contain
anything the main window needs. "image" and "media" are exposed for decode(), pause() and the clock of a film.
```

#### `frontend/src/components/domain/presentation/StimulusStrip.vue`

```text
The playlist as a film strip: width by the square root of the duration (a film of ten minutes must not push the rest
away), duration and marker code below. The red line is one CSS animation per stimulus, moved by the graphics part of the
browser; it costs no script while a stimulus runs.
```

#### `frontend/src/components/domain/runner/StandardPresentation.vue`

```text
The component "Präsentation" in a session: opens the presentation with session, playlist and marker group and shows
afterwards whether everything was played (GET sessions/<id>/presentation/, services/session_service.py). The
snapshot of the session keeps names and ids; when the playlist was deleted since, the component says so.
```

#### `frontend/src/components/domain/runner/RunnerPreview.vue`

```text
The eye in the lists Bausteine, Seiten, Termine: a dialog that shows a component, a page or an appointment
       (page by page) as the session does - with the same blocks as the runner (PreviewPage.vue renders one page).
       Nothing is saved: the questionnaire block gets "preview" and skips reading saved answers, saving only
       happens through submit(), which only the runner calls. Device setup and upload need a session and show a
       placeholder; an add-on starts through its try-out dialog.
```

#### `frontend/src/components/domain/metadata/MetadataHeaderActions.vue`

```text
Filter by hand-added forms; shown once any row of the table has a form (see useManualMetadata).
       Rows without a required form ("Pflicht" in the registry) and the CSV of all forms.
```

#### `frontend/src/components/help/HelpDrawer.vue`

```text
Help beside the page: one chapter of the manual in a drawer; the page stays as it is.
       On wide screens it takes its place next to the page, on narrow ones it lies over it.
```

#### `frontend/src/components/home/RoadmapCard.vue`

```text
The signpost: which steps of a study are done, which comes next - for people who have never
       built a study, and a quick status for everybody else. The next step stands on top with its buttons, the others are
       one line each and open on a click; before, the next step often stood below the edge of the screen. Folds away; the choice is remembered in this browser.
```

#### `frontend/src/components/table/ListBar.vue`

```text
The bar above every list: one search field over all columns, choice fields for categories, the number of entries.
Together with SortHeader, RowName, RowMenu, ListEnd and composables/useList.js it is the one pattern of all lists.
```

#### `frontend/src/components/table/TableActionButtons.vue`

```text
The buttons of a row: up to two stay visible, with more the first one stays and everything else moves into the menu
"⋯" (RowMenu). `extra` adds actions of one list. The rights decide which exist (own entries, area, level).
```

#### `frontend/src/components/tour/TourList.vue`

```text
The learning path as a page: tab "Rundgänge" of the page "Anleitungen" (views/GuidesView.vue). One numbered
       list in the order of LEARNING_PATH, a second one for the administration, the practice study, "Lernpfad
       aufräumen" and "Fortschritt zurücksetzen". The list counts itself, so a title carries no number and a
       tour can leave the path without renaming the others. Earlier all of this stood in the help menu:
       48 tours in a popover five screens high.
```

#### `frontend/src/components/tour/TourMenu.vue`

```text
The help menu behind "?". Three things, in this order: the chapter of the manual for this page (F1), the
       short tour of this page (utils/tours.js: pageTour) and the next tour of the learning path with its
       progress. Below them only links: the tours, the short guides, the manual and - on narrow windows the
       only way to it - the lab network. Version and license stay here because the AGPL asks for a visible
       notice. Everything else moved to components/tour/TourList.vue.
```

#### `frontend/src/components/tour/TourOverlay.vue`

```text
Interactive tour: highlight around the element of the step and a card next to it.
       Nothing is blocked: the user can click the highlighted element (and everything else) as usual.
```

#### `frontend/src/components/tour/TourWelcome.vue`

```text
First login. One card for the learning path and, for accounts that may administrate, one for the
       administration; a click starts the next open tour of that path. A subject account gets the card of its
       own tour. Earlier there were three ways and a small card for each of the short tours - too much to
       choose from before knowing the app. Esc, the cross and a click beside the dialog mean "Später".
```

#### `frontend/src/components/ui/AppIcon.vue`

```text
One symbol of the app (utils/icons.js) - in the style of the logo, in the colour of the text.
       Decoration by default (aria-hidden); with "label" it stands for a word and screen readers read it.
       "tone" colours it only where the colour says something (ok green, error red, warn amber, muted
       grey, accent blue); "filled" fills it (the red dot of a recording).
```

#### `frontend/src/components/ui/BaseTabs.vue`

```text
Tabs as a screen reader knows them (WAI-ARIA "tabs" pattern): a tablist with tabs, the chosen one
       is selected and the only one in the tab order; arrow keys move between the tabs (and open them), Home and End
       jump to the first and last. The page shows its content in one element with role="tabpanel" and
       :aria-labelledby="tabId(active)" - utils/tabs.js. Earlier the tabs of a study were plain buttons.
       A tab with `more: true` stays behind the button "Mehr" until it is opened or chosen; the button stands
       beside the tablist, not in it, so the tablist holds only tabs.
```

#### `frontend/src/components/ui/DateInput.vue`

```text
Text field for a date, a time or both, in the order of the app (TT.MM.JJJJ in German, YYYY-MM-DD in English), with the
calendar of the browser behind a button. Takes what people type (1.2.26, 01022026, 9:30) and tidies it up when the field
is left. A text it cannot read stays in the field and is marked; keep-text also hands it over, so the form refuses it
instead of storing nothing. v-model is always YYYY-MM-DD, HH:MM or YYYY-MM-DDTHH:MM.
```

#### `frontend/src/components/ui/FileField.vue`

```text
A button "Datei wählen" and the name of the chosen file, in the language of the app. The file field of the
browser writes "Choose File / No file chosen" in the language of Windows - on an English Windows in the middle
of a German page. The real field stays in the page (hidden for the eye, reachable by keyboard and by the click
tests through input-id); the page gets its change event and empties the field with clear().
```

#### `frontend/src/components/ui/IconText.vue`

```text
A text whose arrows (left, right, up, down, both ways) are drawn as symbols of the app, e.g.
       "Verwaltung → Einstellungen" or "↑ ↓ wählen". The arrow stays the label of its symbol, so a screen reader
       reads the same as before.
```

#### `frontend/src/components/ui/LabNetworkButton.vue`

```text
The lab network mode used to show its addresses in a black console window. Now the header says
       "Labornetz" while it is on (wide screens), the help menu has the same entry (every screen), and the dialog
       shows how tablets reach the app - with a QR code to scan.
```

#### `frontend/src/components/ui/PanelDock.vue`

```text
The panels at the right of a desk page with one button each and "Alles öffnen" / "Alles zu". Which are open is kept per
browser and page (utils/desk.js, key eeg.desk.<name>). A closed panel is not built at all, so it costs nothing while a
presentation runs; "keep" is for the one panel whose parts are needed all the time. With more than two open there are two
columns: a panel keeps its column, and a ResizeObserver tells the grid its height, so there are no holes.
```

#### `frontend/src/components/ui/SaveBar.vue`

```text
The bar "Nicht gespeichert" at the bottom of pages with settings. It appears with the first change
(composables/useUnsaved.js: useDraft) and holds "Verwerfen" and "Speichern".
```

#### `frontend/src/components/ui/ToastContainer.vue`

```text
Messages of the app (position and duration from "Mein Konto" -> Darstellung, bottom centre by default). While a
dialog is open or a tour is running they stand at the top (html classes has-modal, has-tour), because they covered
the buttons at the bottom. Two live regions: errors interrupt a screen reader (alert), everything else waits its turn (status).
```

#### `frontend/src/composables/useBands.js`

```text
The frequency bands the band power counts with: the classic five, or the lab's own of the master
data when an administrator switched that on (Verwaltung -> Einstellungen). Asked once per page that needs them
(GET analysis/bands/, or frequency-bands/in-use/ for the master data page); until the answer is there - and when
the account may not ask - the classic bands count, as before.
```

#### `frontend/src/composables/useChartColours.js`

```text
The colours of a chart in the theme that is shown right now (utils/chartTheme.js): a chart that
puts them into its options is drawn again when somebody switches between light and dark.
```

#### `frontend/src/composables/useGuides.js`

```text
The short guides of the project (docs/anleitungen/*.md) inside the app, in the language of the app
 (utils/guides.js). Vite puts the files into the page that shows them - they are loaded only when
somebody opens "Anleitungen", and they work without internet like the manual (composables/useHandbook.js).
Beside them the guides the lab wrote itself (/api/lab-guides/).
```

#### `frontend/src/composables/useHandbook.js`

```text
The manual inside the app, in the language of the app: docs/HANDBUCH.md for German,
docs/MANUAL.md for everything else. Both carry the same anchors (the English headings name them, see
utils/markdown.js: EXPLICIT_ID), so "Hilfe zu dieser Seite", the signpost and the links between chapters need
one list for both. Used by the manual page (views/HandbookView.vue) and the help beside the page
(components/help/HelpDrawer.vue); both are loaded only when somebody opens them.
```

#### `frontend/src/composables/useHelpDrawer.js`

```text
Help beside the page. F1 and "Hilfe zu dieser Seite" used to open the manual as a page of its
own - whoever pressed F1 in the middle of a form lost what was typed. Now the chapter opens in a drawer at the
side; the page stays as it is. One state for the whole app: the layout shows the drawer, the help menu opens it.
```

#### `frontend/src/composables/useList.js`

```text
Search, sorting, choice fields and the first 50 rows of a list. Columns are functions of an entry; the search looks at
all of them, every typed word has to appear. Columns without any value are left out (has). The state is kept per page
and account until the app is closed - in memory, not in the address: the main view is built anew when the address
changes, and that would throw away an open dialog. ?q= and ?search= set the search once.
```

#### `frontend/src/composables/useLiveSignals.js`

```text
All signals that arrive at the engine, for every place that shows or records them. Two connections: /ws/heartrate (single
values, sent by watch apps) and /ws/live (streams of the sources). A chest strap over Bluetooth only comes over the second
one; until December 2026 it was therefore missing on the pulse page and could not be recorded into a session. A watch that
goes through the source "smartwatch" comes over both, so its stream is left out (isPulseStream).
```

#### `frontend/src/composables/useSignalKinds.js`

```text
Name and unit of a signal from its code (Modality.identifier).
```

#### `frontend/src/composables/useSignalRecorder.js`

```text
Records values of a watch into a session: buffer, sending every 5 seconds, retry while the server does not answer. Shared
by "Geräte & Aufnahme" and the presentation, so both behave the same. Leaving the page sends the rest and closes the
recording.
```

#### `frontend/src/composables/useUnsaved.js`

```text
One place that knows about unsaved input. A page or dialog registers itself (useUnsaved, holdUnsaved); the router,
the tabs of a study, logging out and the browser ask here before something is left. LeaveQuestion offers "save",
"discard" and "stay"; "save" only when every open part can save. useDraft compares a form with the state it was
loaded with (as JSON, so nested values count).
```

#### `frontend/src/composables/useSaveQueue.js`

```text
Saves of a builder, strictly one after the other. Each step computes its request from the state after the step
before. When one fails, the page reads the truth from the server and says what went wrong.
```

#### `frontend/src/composables/useStageWindow.js`

```text
The window of the participant. The stage is one element (host) that lives either in the main window (home) or in a window
opened with window.open(''). Both belong to the same origin and the same process, so the element is moved, not copied: no
second player, no messages between windows, no login.

- frame(), later() and cancel() use the clock of the window that shows the picture. Times are told in the time of the main
  window: the offset is measured once, performance.now() against performance.now(). Not timeOrigin - that jumps when
  Windows corrects the clock.
- When the window is closed ("pagehide") the stage comes home in the same moment and all waiting frames are asked for again
  in the main window, so the run cannot hang. Browsers reload a film when it changes the document; beforeMove / afterMove
  carry the time over.
- A covered window gets no frames from the browser. Then the main window takes over the clock (visibilitychange), and the
  page says that the participant sees nothing.
- The style sheets are copied as links, so the Content-Security-Policy stays as it is.
- With two screens and the permission of the browser (Window Management, only on localhost or https) the window moves to the
  second screen by itself. Without it the experimenter drags it there. A click into it fills the screen.
- For tests: Playwright does not load pictures in the second window while page.route() is in use. e2e/regie.spec.js only
  uses routeWebSocket().
```

#### `frontend/src/composables/useStudyMemory.js`

```text
The study somebody worked on last, per account, kept in the browser. Start page, sessions, evaluation, builder, import,
export and take-home begin with it: address first, then the last study, then the only one there is.
```

#### `frontend/src/composables/useSystemSettings.js`

```text
Some fields of the system settings with form, check, save and draft. The settings are one record on the server but
stand on several pages (settings, backups, log); each page only reads and sends its own fields. SettingSwitch is the
version for a single yes/no that saves at once.
```

#### `frontend/src/composables/useTemplates.js`

```text
Ready content of the app, shared by the pickers "Aus Vorlage" (the logic
was on the page "Vorlagen"/59/60). See utils/templates.js for where each piece is offered.
```

#### `frontend/src/config/helpTopics.js`

```text
Which chapter of the manual (docs/HANDBUCH.md) explains a page - "Hilfe zu dieser Seite" in the help menu and
the F1 key. [start of the route, anchor of the chapter]; the longest matching start wins, and
'/' (the start page) also answers for pages without a line of their own.
The anchor is the "## " heading as utils/markdown.js turns it into an id (slugify). When a chapter is renamed,
tests/unit/safety/help-topics.test.js names the entries that point nowhere - it reads this file as text, so
every anchor stands here as a plain text in quotes.
```

#### `frontend/src/config/menuConfig.js`

```text
The menu: sections in the order of the work (run, prepare, evaluate) and the administration, which folds. An item
with `pages` is one entry for several pages; they appear as tabs at the top of the page (ui/SectionTabs.vue). Before,
the menu had 45 entries in nine groups, some of them twice.
`also`: names a page had before (and words people look for). They are not shown anywhere - the quick search finds
the page by them, so "Events" still leads to "Studien" (utils/quickSearch.js).
menuFor(offers) leaves out what an account may not open or the lab has hidden; an item leads to the first page that is
left. placeInMenu(menu, path) finds the item of an address, the longest start wins. `match`: one page for
many addresses (the fifteen lists of categories).
```

#### `frontend/src/utils/a11yLabels.js`

```text
Connects form labels with their fields (accessibility).

Many forms of the app write <div class="form-group"><label>Name</label><input></div> without
for/id, so screen readers do not announce the label and a click on the label does not focus the
field. Instead of giving ~100 fields an id by hand, the app links them while it runs: a label
without "for" whose parent element contains exactly one field gets "for" = the field's id (an id
is created when missing). Labels that already have "for", labels that contain their field, and
groups with several fields (date + time, checkbox lists) are left alone.
```

#### `frontend/src/utils/addonAssistant.js`

```text
The add-on assistant of the analysis builder: students can say in plain words what they need but
cannot write code - the assistant leads them in four steps: describe, copy the order for an AI, paste the AI's
answer, try it out and save. This file holds what needs no browser: the text of the wish, the text that tells
the AI what went wrong, and the small table an add-on is tried on.
```

#### `frontend/src/utils/addonRunner.js`

```text
Runs an add-on of the analysis builder away from the page: a sandboxed iframe (public/addon-runner.html) starts a worker,
messages go through both. Why a page of its own instead of srcdoc: a srcdoc frame inherits the policy of the app, which
forbids eval and WebAssembly on purpose; the runner page gets its own policy (core/urls.py) that allows them but no network at
all. Why a worker: an endless loop must not freeze the page, and cancelling is removing the frame.
A Python runner stays alive (two at most, one per add-on), because starting takes seconds; every add-on has its own, so
none can prepare something for another.
```

#### `frontend/src/utils/addons.js`

```text
Add-on components: checks of an add-on file (same rules as the backend,
eeg_api/services/addons.py, for the live check in the editor), the sealed-off frame document with the
`eeg` bridge, and the checks of everything the frame sends to the app.
```

#### `frontend/src/utils/analysisAddons.js`

```text
Add-ons of the analysis builder: the check of an add-on file (same rules as the server,
eeg_api/services/analysis_addons.py), the sealed-off frame with its small `eeg` bridge, and the check of the table
the add-on gives back (tables, pictures, a chart). runAnalysisAddon starts it in a worker (utils/addonRunner.js); an add-on that
touches `document` keeps the older way, a sandboxed iframe with the content security policy of the add-on
components (utils/addons.js). Either way it has no network and only answers with a result - it cannot reach the app, the
data or the internet. Pictures are taken only as PNG, JPEG, WebP or SVG and shown in an <img>, where an SVG runs no script.
```

#### `frontend/src/utils/analysisBuilder.js`

```text
Analysis builder: the building blocks and how a recipe runs - plain functions, no Vue, so the tests
can run them on their own. A recipe is a list of steps; step 0 is the data source (its table comes from the server:
/api/analysis/table/ for answers, /api/analysis/biosignals/ for heart rate and EEG), every further step takes the
table of the step above and gives a new one. The page (views/analysis/AnalysisBuilderView.vue) shows that table
under every step - the preview that makes each step visible.

A table: { columns: [{ key, label, type: 'number' | 'text', labelKey?, form? }], rows: [{ [key]: value }] }.
A step that cannot run returns { error: { code, params } }; the steps below it are skipped then
(locale builder.errors.<code>). Statistics: description, and - The correlation of a scatter plot
and a t test for two groups or for before/after; Reshaping, ranks, a reference per person, error
bars, a histogram, rank correlations and the tests a thesis meets most often (Mann-Whitney, Wilcoxon, one-way
ANOVA, chi squared, one group against a value, Cronbach's alpha). Everything beyond that (models, post-hoc tests,
corrections) belongs in JASP, R or SPSS - the last table goes there as CSV.

Files read by an add-on; Invented practice data (no study needed)
```

#### `frontend/src/utils/analysisReport.js`

```text
A whole analysis as ONE file: every building block with what was set, the table it made, its chart
as a picture and the numbers of a test - to hand to a supervisor, to put beside a thesis, to print (also as a PDF).
Like the guides (utils/guides.js) the file loads nothing: no script, no font, the pictures are inside it.
This file needs no browser; the page (views/analysis/AnalysisBuilderView.vue) brings the texts in the language of
the app and the pictures of the charts.
```

#### `frontend/src/utils/apiErrors.js`

```text
Which message explains a failed request that is not a form error?

Before, every failure said "Fehler beim Speichern des Datensatzes" - also when a list could not be loaded
or the server was switched off. Pure function (no axios, no i18n), used by services/api.js.

failureMessage(error) -> { key, params }   key of locales/*.json, params for {placeholders}
  no answer at all        errors.timeout (the request ran out of time) or errors.server_unreachable
  nobody behind a proxy   errors.server_unreachable: the development server of start.bat (Vite proxy) answers
                          500 with an EMPTY text when the backend window is closed, gateways answer 502-504.
                          Django's own errors always carry a page or a JSON text.
  HTTP 404                errors.not_found
  HTTP 413                errors.too_large
  HTTP 5xx                errors.server_error {status}
  anything else           errors.load_failed (GET), errors.delete_failed (DELETE), errors.save_failed (others)
```

#### `frontend/src/utils/assignments.js`

```text
Helpers for subject <-> group assignments.

Sessions belong to a phase (group + page group), not to the assignment row. Removing a subject
from a group therefore keeps its sessions, but they no longer match the subject's groups.
The views use these helpers to warn before that happens.
```

#### `frontend/src/utils/backupReminder.js`

```text
Backup reminder on the start page. Administrators see a card when the newest backup of any kind
(by hand, automatic, before an update) is older than REMIND_DAYS - or when there is none at all. The automatic
backup runs when the app starts (start.bat / the window); a lab computer that runs for weeks without a restart,
or a switched-off automatic backup, would otherwise go unnoticed.
```

#### `frontend/src/utils/backups.js`

```text
Verwaltung -> Sicherungen: what the page shows about the backups (GET admin/backups/).
Pure functions (no Vue, no API), used by views/admin/BackupView.vue and tested in tests/unit/iteration28.test.js.
The server decides everything again (services/backups.py).
```

#### `frontend/src/utils/categoryInfo.js`

```text
What each list of the category management sorts and where its categories are chosen - shown above
the list (views/categories/CategoryManagerView.vue), so a page of names explains itself.

  route     the page whose entries carry the category (a link above the list); null: no list of its own
  labelKey  the name of that page (menu text)
Texts: categories_info.<type with _>  (de/en), extra notes for metadata_group (registry) and generic_recording.
```

#### `frontend/src/utils/chartImage.js`

```text
A chart as a picture file: "Als Bild speichern" under every chart of the analysis builder - for a
thesis or a talk, without a screenshot. Bars, lines and points are drawn on a canvas (chart.js), the box plot is
an SVG of the app; both become a PNG, twice as sharp as the screen.
A picture is always LIGHT - dark writing on white, whatever the theme of the screen - because it
goes onto paper, into a thesis or onto a slide. The chart components draw themselves light for the moment of the
copy (utils/chartTheme.js) and tell this file how (registerPicture), so the report of an analysis gets the same
pictures.
```

#### `frontend/src/utils/chartTheme.js`

```text
Charts in the light and in the dark theme. chart.js draws on a canvas and knows nothing of the
colour tokens of the app (assets/styles/base/variables.css): without help its labels stay dark grey and its grid
lines black - made for a white page, hard to read on a dark one. Here the colours of a chart are read from the
tokens, so every chart follows the theme; and a subtree of the page can be drawn with the LIGHT tokens for a
moment, so a picture that is saved (and the report) is always light - made for paper, a thesis, a slide.
No import of chart.js: this file is small and may be loaded by pages without a chart.
```

#### `frontend/src/utils/clipboard.js`

```text
Copy text: the clipboard API needs a secure context (localhost or HTTPS); in the lab network over plain
HTTP the old copy command is the fallback. Returns false if both are blocked (the caller shows the text).
```

#### `frontend/src/utils/componentKinds.js`

```text
The kinds of components with their symbol, their empty settings and what has to be filled in. The kinds are part of
the program (a kind without code in the runner shows nothing), so the page "Baustein-Typen" of the master data is
gone; its address leads to the components. The table stays in the database, names a lab changed are still shown.
```

#### `frontend/src/utils/componentTypes.js`

```text
Names of the component types.

The standard types come with the database (migrations 0021, 0022, 0027, 0028, 0031) and carry English names
there: "Questionnaire", "Recording Upload"... A German account read them in the middle of German pages.
Now a standard type is shown in the language of the account - as long as it still has the name it came with.
A type a lab renamed or added itself keeps its own name: that name was chosen on purpose.
```

#### `frontend/src/utils/creators.js`

```text
hasSeveralCreators(items): true when a list holds more than one distinct creator (an empty creator counts as
one). Nine lists showed a column "creator" that carried the same name in every row of a lab with one account,
and on a laptop that column pushed the row buttons towards the edge. The column now appears with the second
creator and disappears again when only one is left; head, cell and the colspan of the empty row ask the same
computed value.
Con: a column that comes and goes can surprise once; the alternative, a setting, would be one more switch.
```

#### `frontend/src/utils/dates.js`

```text
One way to write a day and a time: German as 21.10.2026, 13:30, English as 2026-10-21, 13:30 - the form the
answers of date questions already had (utils/metadataValues.js). Before, most pages asked the browser, which
follows the language of Windows: an English Windows showed 10/01/2026 on German pages, where nobody can tell
the first of October from the tenth of January; the list of subjects wrote 14-03-1998 and the study analysis
2026-10-21. A value without a time ("1998-03-14") is taken as that day and never shifted by a time zone.
The functions take the language as an argument and import nothing, so the tests can load them alone;
composables/useFormatters.js binds them to the language of the app.
```

#### `frontend/src/utils/dateInput.js`

```text
parseDateText(text, kind, language) -> ISO text, '' for an empty field, null for something that is no date.
dateText() is the way back. Two-digit years up to ten years ahead belong to this century, the others to the last one.
In English 2/1/2026 is refused: day or month first cannot be told.
```

#### `frontend/src/utils/desk.js`

```text
What the browser remembers for the desk pages: the open panels, and for the presentation the marker group of each playlist
and the roles of each group. Per playlist, not simply the last one: another study at the same computer must not get the
markers of somebody else.
```

#### `frontend/src/utils/editorHtml.js`

```text
Text blocks and the editor.

npm audit fix brought @vueup/vue-quill 1.5 and with it the editor Quill 2. Quill 1 wrote lists as <ul><li>
(bullets) and <ol><li> (numbers); Quill 2 writes every list as an <ol> whose items say what they are:
<li data-list="bullet"> or <li data-list="ordered">. Quill 2 does not understand the old form when a text is put
into the editor (vue-quill sets the HTML directly): bullet lists vanished, numbered lists became plain lines - and
the next save stored that. toQuill2Html rewrites the old lists before a text goes into the editor. Everything
else (bold, links, headings, alignment and indentation as ql-* classes) is the same in both versions. Text in the
form of Quill 2 passes unchanged; the runner shows both forms (components/domain/runner/StandardTextBlock.vue).
Background: docs/TESTS.md, "Erster Lauf aller Suites auf dem Laptop".
```

#### `frontend/src/utils/eegBands.js`

```text
EEG band power: helpers of the viewer (XdfViewerModal) and the study evaluation.
Backend: services/eeg_bands.py (recordings/<id>/xdf-bands/, analysis/biosignals/?measure=band).
The band power may count with the lab's own frequency bands (master data) instead of the classic
five - the server says which (analysis/bands/, composables/useBands.js); every function takes that list and
falls back to the classic bands, so nothing changes where the setting is off.
```

#### `frontend/src/utils/errorReport.js`

```text
Unexpected JavaScript errors of the app: told to the user once and written to the log of the
server (POST /api/client-errors/, backend/eeg_api/views/client_errors.py) - a page that breaks on a tablet
in the lab leaves a trace in backend/logs/backend.log ("Browser error...").

Pure functions (no imports); main.js connects them to Vue (app.config.errorHandler), to promises nobody
caught and to window errors, and sends the reports with the API client.
Failed requests are not reported: the API client shows those itself (services/api.js).
```

#### `frontend/src/utils/guides.js`

```text
Short guides inside the app: the user's note "the guides you give me as documents - could one look
at them in the framework, or at least download them?". The guides are Markdown files of the project
(docs/anleitungen/<id>.de.md and <id>.en.md), shown by the page "Anleitungen" (views/GuidesView.vue) with the
renderer of the manual, and handed on as ONE self-contained HTML file: it opens with a double click in every
browser, can be sent by e-mail or put on a USB stick next to the setup file, and prints well (also as a PDF).
This file holds what needs no browser; the files themselves are read by composables/useGuides.js.
```

#### `frontend/src/utils/iconText.js`

```text
Arrows written in a text ("Verwaltung → Einstellungen", "↑ ↓ wählen") are shown as the symbols of
the app (utils/icons.js) - the characters look different on every system. The texts keep the plain arrow, so they
stay readable in the manual files, in exports and for people who translate them; the page draws the symbol.
```

#### `frontend/src/utils/icons.js`

```text
The symbols of the app: drawn for the EEG Framework in the style of its logo - one line, 2 px wide,
round ends and corners, no fill, on a grid of 24 x 24. They take the colour of the text (currentColor), so they
look right in the light and the dark scheme. Before, the app used coloured emoji, which every system draws
differently (Windows shows flags as two letters) and which did not match the logo.

Every symbol is a list of path data for <AppIcon name="..." /> (components/ui/AppIcon.vue). A dot is a path of
length zero ("M12 17h.01") - the round end makes it round. Only plain shapes: nothing here comes from a user.
```

#### `frontend/src/utils/layout.js`

```text
sidebarStartsOpen(width): the menu starts closed in a window narrower than NARROW_WINDOW (900 px), open
otherwise and when the width is unknown. Opened in a narrow window it lies over the page with a shade behind it
and closes with the next page - on a phone it used to push the page out of the window. At 768 px the open menu took a third of the window and every list
began scrolled; the menu button was always there. It follows when a window crosses the limit. A tour opens the menu;
in a narrow window only for the steps that point into it. The
closed menu is also hidden from the keyboard and screen readers (visibility: hidden after the transition);
before, the Tab key walked through thirty invisible links.
```

#### `frontend/src/utils/markdown.js`

```text
Small, safe Markdown renderer for the manual in the help menu (docs/HANDBUCH.md inside the app).
No extra package: it knows what the manual uses - headings, paragraphs, lists (also nested), tables, quotes,
rules, **bold**, *italic*, `code` and links - and escapes everything else, so no HTML written in the text can
reach the page. The page passes the result through DOMPurify as a second line of defence.
```

Pictures: a Markdown image whose target is `bilder/de/<name>.png` (from a guide `../bilder/...`) becomes an image only when the target is a
PNG directly in `docs/bilder/de` or `docs/bilder/en` and the caller passes `options.image`, a function from the
name to an address. Every other target (a web address, another folder, `data:`) is shown as its text. Why so
narrow: guides can also be written in the app by the lab ("Anleitungen des Labors"), and a text typed there must
not make the page load a picture from the internet.

Every picture carries its size (1280 x 800, tests/unit/safety/doc-pictures.test.js checks the files). Without it the
pictures loaded while the page was gliding to a chapter and pushed that chapter away: a click on a link far below
ended somewhere in the middle of the manual.

#### `frontend/src/utils/docImages.js`

```text
The pictures of docs/bilder as the app knows them. Vite bundles every PNG of that folder (import.meta.glob) and
docImage('de/startseite.png') gives its address; composables/useHandbook.js and useGuides.js pass it to the
renderer. inlineImages(html) replaces the addresses by the picture itself (data:) - a downloaded guide is one
file that must work on another computer. The guide file next to the setup (scripts/guide-files.mjs) reads the
PNGs from the folder instead, because it is built without Vite.
```

#### `frontend/scripts/bilder/bilder.spec.js` (`npm run bilder`)

```text
Makes the pictures: Playwright starts the server of the click tests with the demo study on a port of its own
(playwright.bilder.config.js, data folder e2e/.data/bilder), opens each page in German and in English at
1280 x 800 and saves docs/bilder/<language>/<name>.png. It is no test and not part of test.bat: pictures change
with every pixel of the app, and a picture that differs is no error. Which pictures exist is decided by the
list PICTURES; tests/unit/safety/doc-pictures.test.js fails when a document uses a picture that is missing, when
a picture is used by no document, or when the two languages differ. The presentation page is not pictured: the
picture server runs without the engine, and the page would show an error.
```

#### `frontend/src/components/domain/signals/LiveSignalsPanel.vue`

```text
The panel "Signale" of the presentation: the same signals as on the page of the devices, small. It connects when it is
opened and leaves when it is closed.
```

#### `frontend/src/components/domain/session/SessionStartCard.vue`

```text
Starts a session: study, subject, appointment and who fills in. The next appointment without a session is filled in
already. The four ways (here, here and locked, by phone, in the own account) are one choice instead of three ticks that
could contradict each other. startRow() starts a row of the list "Als Nächstes" with the way chosen here.
Con: a study with several groups per person needs one more click for the group.
```

#### `frontend/src/components/domain/session/SessionList.vue`

```text
All sessions in three parts: begun, up next, complete. A flat list instead of a tree of studies and people: the tree
showed the state only after opening every branch, and a begun session could be continued only by choosing study, person
and appointment again. The person and the appointment are links to their reports, the row carries one filled button at most.
```

#### `frontend/src/components/domain/runner/RunnerMenu.vue`

```text
The only menu of a running session. For the team: identifier and group, presentation, devices. For everybody: full
screen, language, pause. The group is not shown on the page itself, because in a blind study the participant must not read it.
```

#### `frontend/src/components/domain/signals/PulseStage.vue`

```text
One value large, with mean, lowest and highest, beside it the curve. The time shown grows from 30 seconds to two minutes, so
the picture is full from the start. After ten seconds without a value the line has a gap instead of a straight stroke that
nobody measured.
```

#### `frontend/src/utils/metadataValues.js`

```text
One place for how a form answer looks in the UI, how it is sent to the API and how it is
shown in reports - for every question type (MetaDataDefinition.expected_data_type).

Stored values are strings (MetaDataValue.value). SCALE is an integer, CHOICE one of the
question's choices, RANKING a JSON list of all choices in the chosen order.
MULTI_CHOICE a JSON list of the ticked choices (in the question's order), DATE
'YYYY-MM-DD', DATETIME 'YYYY-MM-DDTHH:MM' (local time).
BOOLEAN and RANKING start without an answer: earlier an untouched yes/no question was stored as "no" and an
untouched ranking in the order of its options, also when the question was required.
```

#### `frontend/src/utils/modalities.js`

```text
Names of the biosignal kinds, like utils/componentTypes.js for the component types: the eight kinds that come
with the database carry English names ("Heart rate"), and the page "Geräte & Aufnahme" showed them in the
middle of German text. An unchanged standard name is shown in the language of the app; a kind a lab renamed
or added keeps its name. The key is the name, not the identifier: reports and recordings only carry the name.
The master data list shows the stored name and beside it what the app shows, as for the component types.
```

#### `frontend/src/utils/modules.js`

```text
Parts of the app a lab can hide when it does not use them (Verwaltung -> Einstellungen -> Bereiche).
A lab that only runs questionnaire studies does not need EEG, biosignals, markers or the heart rate - hidden parts
are not offered: the menu, the shortcuts, the home page, the quick search, the tours and the news leave them out.
Hiding is no right: the data stays, the pages still open from a link (and say that they are hidden), and the
rights of the roles are untouched. The ids are those of the server (backend models/system_settings.py,
OPTIONAL_MODULES - test_iteration65.py compares both lists).
```

#### `frontend/src/utils/passwordRules.js`

```text
Rules for passwords: Administration -> Einstellungen -> Sicherheit. The server decides
(eeg_api/password_policy.py, same rules); the page shows them while a password is typed, as a list that ticks
itself off - so nobody learns the rules only from an error after "Speichern".
```

#### `frontend/src/utils/preferences.js`

```text
Personal settings of an account: "Mein Konto" -> Darstellung. The server keeps them
(eeg_api/preferences.py, same choices) and sends them with auth/me; this file knows what they mean on the page.

  toast_position  where messages appear        bottom-center (default) | top-right | top-center | top-left | bottom-right | bottom-left
  toast_duration  how long they stay           short 2.5 s | normal 4.5 s | long 8 s
  font_scale      text size                    normal | large (112.5 %) | larger (125 %)
  density         space in tables and forms    comfortable | compact
  motion          animations                   system (as Windows says) | reduced (none)
  id_column       the internal number in lists hidden | shown - one setting for every list (composables/useCrud.js);
                                               earlier a tick beside the main button of each of 20 lists
```

#### `frontend/src/utils/preflight.js`

```text
Checks before a presentation (components/.../PreflightCard.vue). Four states instead of three -
a fresh page showed red crosses for everything not chosen yet; "not chosen yet" is now "todo" (grey), red stays
for real problems (trigger engine not connected).
  ok    done                      check, green
  warn  informative, not blocking  warning sign, amber
  wait  being prepared             hourglass, grey (media are loading)
  todo  still to choose            circle, grey
  err   a problem                  cross, red
Symbols of utils/icons.js with a colour instead of characters.
```

#### `frontend/src/utils/pulse.js`

```text
The arithmetic of the pulse picture: recent points, statistics, an axis with round numbers, paths with gaps, and the small
picture of a fast signal.
```

#### `frontend/src/utils/qrcode.js`

```text
Small QR code generator (ISO/IEC 18004) for the printed access sheet, without an extra package.

  qrMatrix('http://192.168.1.20:5173/login?username=S001')  -> boolean[][] (true = dark)
  qrSvg(text, { scale: 4, margin: 4 })                      -> '<svg...>' string

Byte mode (UTF-8), error correction level M (15 % of the code may be damaged), versions 1-20
(up to 666 bytes), the mask with the lowest penalty is chosen. The algorithm follows the
standard; tests/unit/qrcode.test.js checks the structure, and the codes were checked with an
independent decoder.
```

#### `frontend/src/utils/pythonLibraries.js` and `frontend/src/utils/pythonPack.js`

```text
Which libraries an add-on may name, and fetching their files from this computer (kept in memory while the page is open). The
list is the same as in resources/python_pack.json; test_iteration73 compares them.
```

#### `frontend/src/utils/recordingRun.js`

```text
One recording after the other through one add-on: unpacks the block of the server, runs, collects tables and pictures, adds
subject, group, appointment, session and file afterwards. One recording that fails does not stop the others; when the first
two fail with the same message, the add-on is broken and the run ends at once.
```

#### `frontend/src/utils/quickSearch.js`

```text
Quick search: one field that finds pages of the app, studies, subjects and - since The devices (models) of the lab (Ctrl+K).
Pure functions, used by components/ui/QuickSearch.vue.

An entry: { kind: 'page' | 'study' | 'subject' | 'device', label, context, route, also }
  label    what is searched and shown ("Probanden", "Emotionsstudie 2026", "P-004")
  context  where it belongs, searched as well but weaker ("Stammdaten")
  also     further names of a page that are never shown: what it was called before Searched like the context, so who knows the old word still arrives
A search finds entries in which every typed word appears (case and accents do not matter: "muller"
finds "Müller"); best first: the label starts with the search, a word of the label starts with it, the label
contains it, only the context matches. Equal entries keep their order (pages, studies, subjects, devices).
```

#### `frontend/src/utils/roadmap.js`

```text
The signpost of the start page: turns the answer of GET events/<id>/roadmap/ into what the card
shows - texts (keys of locales/*.json), numbers, the links the user's role may open and the chapter of the
manual. Pure functions (no Vue, no API), tested in tests/unit/iteration20.test.js.
```

#### `frontend/src/utils/recordNames.js`

```text
recordOfPage(path) maps the address of a list to the kind of record it holds (study, appointment, subject ...;
every list under /categories/ is a category). ui/CrudHeader.vue writes the button from it ("New study"
instead of "Add new") and composables/useCrud.js the title of the dialog ("New study" / "Edit study" instead
of "New entry" / "Edit entry"), texts under records.<kind>.new|edit. A beginner reads on the button what will
be created, and a dialog still says what it is about when the list behind it is covered. One map instead of a
prop per view: a new list gets its name by one line here, and the test safety/lists.test.js checks that every
page exists in the router and every kind has both texts in both languages. Unknown pages fall back to the
general texts. The tabs inside a study name their buttons in the same way (new group, new role, add staff).
```

#### `frontend/src/utils/routeQuery.js`

```text
Record numbers from the address of a page (?sessionId=7).

A page opened from a bookmark, the browser history or a typed address may lack them. The report pages then
asked the API for "sessions/?event=undefined" (the server answered with an error) and stayed empty.
queryId returns null for anything that is not a record number, so the page can say what is missing instead.
```

#### `frontend/src/utils/sampleRecording.js`

```text
The invented example recordings with a known solution, always the same (own random numbers with a fixed seed). EEG: 2 minutes, 8
channels, 18 "Ziel" and 54 "Standard", a P300 of 12 µV at 300 ms at Pz, alpha of 6 µV at Oz, 45 µV of 50 Hz hum at C4. Pulse: 2
minutes at 65 and 2 at 90 beats per minute, with beat intervals.
```

#### `frontend/src/utils/sampleMedia.js`

```text
A sample picture and a sample tone made by the app itself: the learning path explained picture
and sound stimuli but could not practise them - a newcomer has no suitable file at hand, and shipping media files
would mean pictures somebody has to own the rights of. The picture is drawn on a canvas, the tone is calculated;
nothing is downloaded and nothing is stored in the project.
```

#### `frontend/src/utils/shortcuts.js`

```text
The keyboard shortcuts of the app as a list (page "Anleitungen", tab "Tastenkürzel") and the rule for the
key "?": it opens that tab, but not while somebody types into a field. The arrows here are key caps, drawn
by IconText - the only place besides utils/iconText.js where such characters may stand in code.
```

#### `frontend/src/utils/sessionPlan.js`

```text
What comes next: nextAppointment() is the first appointment of a group without a session, plannedRows() lists everybody
who may start (in a group, no begun session, study not over unless it is chosen), sections() sorts the list of sessions.
Works on data the page has loaded anyway, so there is no extra request.
```

#### `frontend/src/utils/standardTexts.js`

```text
The descriptions of the shipped biosignal types and roles are stored in English in the
database (migration 0002_standard_data.py), so a German app showed English sentences in these lists.
standardDescription(kind, identifier, description, t) returns the translation as long as the stored text is
still the shipped one, and the stored text as soon as somebody changed it - the same rule as for the names
of the standard signals (utils/modalities.js). The database is not touched: a text a lab wrote is never
overwritten, and no migration has to guess a language. Con: the shipped English texts exist twice (migration
and STANDARD_DESCRIPTIONS); safety/lists.test.js fails when they drift apart.
```

#### `frontend/src/utils/studies.js`

```text
onlyStudy(): the study a page may choose by itself - the only one that is not a practice study. "Sitzung
starten" and "Studienauswertung" use it, and only while no tour runs: a tour asks for the practice study and
would otherwise find its step already done with the wrong study. The export keeps "all studies", there the
study is a filter and not a choice.
```

#### `frontend/src/utils/support.js`

```text
No black console window where people work: what the app shows instead.

  labNetworkLinks(user)        the addresses tablets open in the lab network mode ([] when it is off)
  helpPackageFileName(header)  the name of the downloaded help package (from Content-Disposition)
  DEMO_ACTIONS                 what the button of the demo study may ask the server for

No imports: the unit tests load it as it is.
```

#### `frontend/src/utils/takeHome.js`

```text
Questionnaire for at home (views/session/TakeHomeView.vue): the rules of the page without the
page - which appointments can be chosen, what state a subject is in, what to send to the API.
Backend: eeg_api/services/take_home.py (GET take-home/overview/, POST take-home/files/, take-home/answers/).
```

#### `frontend/src/utils/templates.js`

```text
Ready content of the app: earlier everything stood on one page "Studienaufbau -> Vorlagen" -
seven questionnaires, two texts, two marker groups, eight tasks and two experiments, on three levels at once.
Beginners did not know what the page was for. Now each piece is offered where it is needed:
  Fragen & Formulare -> Formulare   "Aus Vorlage" - the ready questionnaires
  Studienaufbau -> Bausteine        "Aus Vorlage" - welcome texts, consent, the ready tasks
  Marker-Management -> Marker-Gruppen "Aus Vorlage" - the standard markers (with or without disturbances)
  Studienaufbau -> Termine          "Aus Vorlage" - the two ready experiments, each a whole appointment
                                    (earlier at the start of the study assistant, since removed)
The server part is unchanged (backend services/templates.py: GET/POST templates/, templates/experiments/).
```

#### `frontend/src/utils/tours.js`

```text
Interactive tours: "Zeigen + Mitmachen". A tour is a list of steps; each step points at a
real element of the app (attribute data-tour="..." or a CSS selector) and explains it. Steps with `waitFor`
wait until the user did it (clicked, chose, the next page opened) - the tour then goes on by itself.

Texts: tour.<tour id>.title /.desc and tour.<tour id>.steps.<step key>.title /.body (locales de/en).
Which tours a user sees depends on the pages their rights open (useAuth.canOpen), like the menu.
Tours with `practice: true` work in the practice study of the account (POST /api/tutorial/practice/), so
nothing real is changed. The engine is composables/useTour.js, the display components/tour/TourOverlay.vue.

Step fields:
  key        name of the step (texts), unique in the tour
  route      page to open first: a path, or (ctx) => path; ctx = { practice } (see useTour)
  target     data-tour value ('launcher-event') or a CSS selector ('.table-container'); none = centred
  waitFor    the step ends when this is true: CSS selector that must exist, { route: '/path' } or
             { gone: selector }; without waitFor the user clicks "Weiter"
  optional   skip the step when its target does not exist (e.g. a button the role does not have)
  params     (ctx) => values for the text ({study}, {subject})
  keepFocus  The card does not take the keyboard focus (steps in which the user types into a dialog)
  waitFor also { routeMatch: '^/events/\\d+$' }
Tour fields: pages: starts of addresses the tour explains - "Diese Seite erklären" in the help menu takes
  the tour with the longest matching start (pageTour); '/' fits the start page only;
  edit: area - offered only to accounts that may edit there (the hands-on tours build real entries).
LEARNING_PATH: the one path of hands-on tours, ADMIN_PATH the one of the administration; a tour on neither
is a short tour of its pages. Earlier there were two parallel ways (20 short tours, 28 step by step) that
covered the same pages twice. The questionnaire comes with its first question (build_form), the appointment is built
from the top down (build_appointment); both replaced tours for the single parts.
```

#### `frontend/src/utils/xdfViewer.js`

```text
Helpers of the XDF viewer in the session report; backend: services/xdf_data.py,
GET recordings/<id>/xdf-stream/?stream=&channels=&markers=&start=&end=
Time window (zoom / shift / one segment); same rules as clamp_window in the backend.
```

#### `frontend/src/views/GuidesView.vue`

```text
Short guides inside the app: docs/anleitungen/*.md - to read here, to download as one HTML
       file for passing on, and to print (also as a PDF). Beside them the guides the lab wrote itself
       (written here by the administration, /api/lab-guides/). utils/guides.js, composables/useGuides.js
       Three tabs, kept in the address (?tab=tours, ?tab=keys) so the help menu and the key "?" can link to
       them: the short guides, the learning path (components/tour/TourList.vue) and the keyboard shortcuts
       with the way to the glossary.
```

#### `frontend/src/views/admin/AreasView.vue`

```text
"Bereiche ein- und ausblenden" as a page of its own in the menu (Verwaltung). In it was
       a card far down on the settings page and hard to find. A lab that only runs questionnaire studies switches off
       what it does not use - the parts leave the menu, the shortcuts, the home page, the search, the tours and the
       news. Hiding is no right: data and roles stay, a link still opens a hidden page (and says it is hidden).
```

#### `frontend/src/views/admin/BackupView.vue`

```text
Verwaltung -> Sicherungen: make, download, delete backups; order a restore for the next
       start (services/backups.py). Earlier this was backup.bat and restore.bat in a console window.
```

#### `frontend/src/views/admin/ServerView.vue`

```text
Leads through the change: enter, check, then only the choices that fit what was found (an empty server: move or only
       connect; a filled one: only connect). Creating database and user is folded and opens by itself when the check
       says that one of them is missing.
```

#### `frontend/src/views/admin/TestCentreView.vue`

```text
Test centre: the tests of the project from inside the app - the last runs with their results
       and a door to the test page (tools/testfenster.py) without the command prompt. Administrators only.
```

#### `frontend/src/views/analysis/AnalysisBuilderView.vue`

```text
Analysis builder: one saved analysis - building blocks from top to bottom, under each the table
       it makes (utils/analysisBuilder.js runs them in the browser). Changes are saved by themselves.
```

#### `frontend/src/views/session/DevicesView.vue`

```text
"Geräte & Aufnahme": connect, look, record - in one place. Until December 2026 there were two pages, "Puls & Signale live"
(values into the database) and "Biosignale & LSL" (one XDF file). Which one was right depended on how a device sends, and
nobody knows that beforehand. The two ways still exist and are two ticks; one button starts what is ticked, LSL first as in
the presentation. /sessions/heartrate and /sessions/lsl are redirected. The page opens with the right to view sessions or
biosignals (utils/permissions.js, PATH_ANY_AREAS); each half shows itself only with its own right and when its area is not
hidden (utils/modules.js: the page belongs to both areas and is hidden when both are).
Everything that arrives gets a tile, the chosen one the stage. A message names its signal with "kind" (the code of a
Modality; utils/biosignal.sampleKind); without it, or with "bpm", it is the pulse. Connecting devices through add-ons is
deliberately NOT a feature (add-ons are sandboxed, see docs/biomarker-adapter.md section 0): whoever needs another device
writes a small sender or an engine source.
```

#### `frontend/src/views/session/SessionControlView.vue`

```text
The presentation. Stage, film strip and bar, everything else in panels (PanelDock). The order at a stimulus: put it in,
decode the picture, wait two frames, send the marker, and only then update the rest of the page (progress, 60 ms later).
A picture that cannot be shown is written into the log; before December 2026 its marker went out without a word. With the
black screen between the stimuli a stimulus without a duration has a button to go on, too - it used to have none, and the
run was stuck.
```

### Tools

#### `tools/einrichten.py`

```text
Complete setup of the EEG Framework by one double-click: setup.bat finds Python and calls this.

    setup.bat                  everything that is missing or out of date: Python environments, packages of backend,
                               engine and web app, database, test browser - and one symbol on the desktop:
                               "EEG Framework" (tests and setup are reached from it)
    setup.bat pruefen          only looks: what is set up, what is missing? Changes nothing (test.bat einrichtung)
    setup.bat ohne-symbole     no symbols on the desktop          setup.bat ohne-testbrowser
    setup.bat ja               no questions (answers "no" to "install Node.js now?" and "start now?")

Safe to run again after every update: what is already there is found and skipped. Whether the packages match
requirements.txt / package.json is remembered in a small stamp file, so a second run takes seconds.
The log of the last run: test-results\einrichtung.log. Only the Python standard library is used.
```

#### `tools/einrichtfenster.py`

```text
The setup in a window - behind setup.bat and, when something is missing, the desktop symbol of the
project folder (fenster.py opens this window first): the steps of tools/einrichten.py on a page
instead of a black console window. The page speaks the language of Windows (paket.german).

    setup.bat                                   finds Python, then hands over to this window - the black window of
                                                setup.bat closes at once. Without Edge or Chrome, and with words such as
                                                "pruefen" or "ja", the setup stays in the console as before.
    pythonw.exe tools\einrichtfenster.py danach-starten   from the desktop symbol: starts the app when all is set up
    python tools\einrichtfenster.py pruefe-browser   setup.bat asks: prints pythonw.exe beside this Python and ends
                                                with 0 if the window can open here, else 1 and prints nothing

The page shows every step with its state and, folded, what the programs print. A question ("install Node.js now?")
gets two buttons, the end a button "EEG Framework starten" (after "danach-starten" the app starts by itself). Closing the window while the setup runs stops it, like
closing the console did: what is set up stays, and the next start goes on from there.

How it runs without black windows: pythonw.exe has no console, so this file starts itself once more with python.exe
and a console nobody sees (starten.hand_over_to_hidden_console); pip, npm, PowerShell and winget share that console.
A Windows job ends them when this program ends (the window was closed).

Safety as on the test page (tools/testfenster.py, both through tools/lokalseite.py): it listens on 127.0.0.1 only,
every request has to name this computer as host, every /api/ request needs the key of this start, and it runs
nothing but the setup itself.
Only the Python standard library is used.
```

#### `tools/fenster.py`

```text
The EEG Framework in a window of its own - behind the desktop symbol of an installed copy and the one
symbol of the project folder, "EEG Framework" (opens the setup first when it is not
complete).

    tools\fenster.bat           opens the framework like a normal program: a window without address bar and tabs
                                shows a start page (what is being started, or what failed and where the log is),
                                then the app. Closing the window stops backend, engine and web app.
    tools\fenster.bat probe     the window probe (test.bat startprobe): start, open the real window, ask every
                                part, close the window, check that everything has stopped

How: the window is the "app mode" of a Chromium-based browser that is already on the computer (Edge on Windows 10
and 11, Chrome or Chromium elsewhere) with a browser profile of its own. This program starts the browser, and
when the browser ends - the window was closed - it stops the parts. Without such a browser the console start with
the default browser takes over (tools\starten.bat), which also stays for the lab network mode.

The symbol starts this file with pythonw.exe: there is no console, so every message is a small dialog or stands
on the start page, the children are started without windows, and a Windows "job" ends them should this program
die. What happens is written to logs\fenster.log. Only the Python standard library is used.
```

#### `tools/hilfepaket.py`

```text
Help package: one file for the person who looks after the EEG Framework when something does not
work - "send me the help package" instead of "open the folder logs and...". Only the standard library.

    tools\hilfepaket.bat            (project folder)          Start menu -> "Hilfe-Paket erstellen" (installed copy)
    python tools\hilfepaket.py [still] [nach=<folder>]

It writes EEG-Framework-Hilfepaket_<date>.zip to the desktop (or into the folder named with nach=) and shows it in
the Explorer. Inside:

    LIESMICH.txt        what is in the package and what is not - read it before you send the file
    uebersicht.txt      version, folders, Windows, free space, which ports answer, names in the data folder
    datenbank.txt       state of the database: migrations, a check, how many rows every table has (numbers only)
    pakete_*.txt        versions of the Python packages of backend and engine
    logs\...            the logs of the last starts (the end of each), the last test run and the last setup build

What is NEVER inside - the package is made to be sent by e-mail to someone outside the lab:

    the database, media, recordings, backups, the outbox with e-mails, the key of the installation, the values of
    settings (.env: only the names), passwords. E-mail addresses in logs are replaced by <E-Mail>, long keys by
    <...>. Logs can still contain account names and identifiers of subjects - LIESMICH.txt says so.

Why a tool of its own and not only a button in the app: the package is needed most when the app does not start.
The app has the button too (Verwaltung -> Einstellungen, help menu; it calls build of this file),
and the Start menu entry runs this file with pythonw.exe - no black window, the result is a small dialog.
```

#### `tools/installer_bauen.py`

```text
Builds the setup program of the EEG Framework: one file that installs the framework on a Windows
computer like any other program - without Python, without Node.js, without administrator rights.

    tools\installer_bauen.bat             package -> package probe -> setup file -> installation probe
    tools\installer_bauen.bat paket       only the package folder and its probe (needs no Inno Setup)
    tools\installer_bauen.bat werkzeug    fetches Inno Setup once (the one download; see INNO below)
    tools\installer_bauen.bat labrecorder fetches LabRecorder once (see LABRECORDER below)
    tools\installer_bauen.bat ohne-probe  package and setup file, no installation probe
    tools\installer_bauen.bat release     Everything above, then the files of a release in build\release:
                                          the package as a zip with its SHA-256, the offline setup, the small setup
                                          that downloads that zip (EEG-Framework-Installer.exe) and the developer
                                          setup (EEG-Framework-Dev-Installer.exe). The GitHub workflow
                                          .github/workflows/release.yml runs this for a tag v<version>.
    installer_bauen.bat                    (in the project folder,) the same as the first line

What happens:
  1. The web app is built (frontend/dist), if it is not up to date.
  2. The package folder build\paket is filled: the program (backend, engine, tools of the start, built web app),
     the packages of both venv folders, and a copy of the Python this computer runs the framework with.
     Never part of it: database, media, backups, logs, keys, settings files, recordings, tests, node_modules.
     The file installation.json marks the folder as an installed copy and names its data folder.
  3. Package probe: the package starts on its own - with its own Python, a search path without Node.js and an
     empty data folder - every part answers, everything stops again.
  4. Inno Setup (free, https://jrsoftware.org/isinfo.php) packs the folder into build\setup\EEG-Framework-Setup-<version>.exe.
     A copy lies in the project folder as EEG-Framework-Offline-Installer.exe (icon: a box with an arrow) - the
     one file to double-click. LabRecorder (free, MIT licence) is part of it when tools\LabRecorder\ holds it or
     "labrecorder" fetched it; the setup offers it as a tick box, the app starts it itself.
     Next to both setup files lies the short guide "Erste Installation" as one HTML file per language
     (EEG-Framework-Installation-Anleitung.html, EEG-Framework-Installation-Guide.html) - the guide of the app
     (docs\anleitungen), made by frontend\scripts\guide-files.mjs. Without Node.js it is left out with a hint.
  5. Installation probe: a second setup file with its own identity is installed without questions into a folder
     below build\ (with a blank and an umlaut in its name), started there the way the start menu entry starts it,
     updated (refused while the framework runs, complete otherwise) and removed with its own uninstaller.

The results are printed and written to test-results\installer\bericht.txt. Only the standard library is used.
```

#### `tools/lokalseite.py`

```text
The web server of the two small local pages, the test page (testfenster.py) and the setup window
(einrichtfenster.py). Earlier each of them carried the same sixty lines; a rule about who may talk to such a
page must not exist twice.

    Handler     answers "/" with the page of the window (self.server.app.page()), "/api/ping" with the name of the
                window (so a second start finds the first), "/favicon.ico" with its symbol. Everything else needs the
                key of this start (header X-EEG-Key, compared in constant time) and goes to get(path) or
                post(path, data) of the window. Every request has to name 127.0.0.1 or localhost with the port as
                host, a POST also as origin, and carry JSON (an object, at most MAX_BODY bytes).
    Server      threads that end with the program; the port is free again at once (not on Windows, where
                "reuse address" would let two programs share a port).

A window sets app_name, its symbol (icon()) and whether umlauts stay readable in the JSON (json_ascii), and
writes only get and post. Not part of the installed program (like both windows); fenster.py, the window of the
app, has its own smaller server because it is shipped.
```

#### `tools/paket.py`

```text
What an installed copy of the EEG Framework needs when it starts. Only the standard library.

An installed copy is the folder the setup program writes (tools/installer_bauen.py builds it): the program with
its own Python in python\, the packages of backend and engine in their venv folders, the built web app, and the
file installation.json that says "this is an installed copy" and where its data lies. Two things differ from a
project folder:

  * The two venv folders must know where "their" Python is. A venv notes that as a full path in pyvenv.cfg - the
    path of the computer the package was built on. repair writes the path of this copy instead. It runs after
    the installation and again at every start, so the folder may be moved or copied (e.g. to a USB stick).
  * While the framework runs it holds a named mark (a Windows mutex). The setup program looks for that mark and
    asks to close the framework before it replaces the program.

    python\python.exe tools\paket.py        repairs and says what it did (the setup program calls this)

Updates without surprises. The data folder notes which version of the program used it last
(version.json). The start compares that note with the program (tools/starten.py: Launcher.prepare_all):

  * the program is NEWER than the data -> an update: the database is backed up before it is changed
  * the program is OLDER than the data -> the start refuses. A newer version may have changed the database in a
    way the older program does not know; starting anyway could damage data. Nothing is touched.
```

#### `tools/pakete_packen.py`

```text
Packs the Python packages of the backend into one file: test-results/backend-pakete.zip.

What for: the backend tests need Django and its helpers. On a second computer with Python 3.12 or newer - for
example when somebody helps from a distance and cannot run "pip install" there - unpacking this file is enough:
    PYTHONPATH=<unpacked folder>  python manage.py test
Only packages written in pure Python are packed (they work on Windows, Linux and macOS alike). Packages with
compiled parts (numpy, coverage) are only listed in paket-liste.json inside the file. Nothing is installed or changed.

Run:  test.bat pakete      or      backend\venv\Scripts\python.exe tools\pakete_packen.py
Background: docs/TESTS.md, section "Tests aus der Ferne".
```

#### `tools/project_checks.py`

```text
Project checks: the first line of the safety net.

Plain Python - no packages, no server, a few seconds. It checks the files that are edited most often by hand and
that break quietly: batch files, texts, requirements, links in the documentation, Python syntax...

    python tools\project_checks.py                       (test.bat runs it in every suite)
    set EEG_CHECK_ROOT=<folder> & python tools\project_checks.py    (the self-test checks a sabotaged copy)

Every failure says what is wrong and what to do; the messages are German because the people who run test.bat read
them. Background: docs/TESTS.md.
```

#### `tools/python_paket.py`

```text
Writes backend/eeg_api/resources/python_pack.json anew, for a newer Pyodide or another library: unpack the full archive of a
Pyodide release, `python tools/python_paket.py <folder> --nummer <old + 1>`. Libraries Pyodide does not carry (MNE,
NeuroKit2) come from PyPI, pure Python only. The versions named in the guides, THIRD-PARTY-NOTICES.md and the click test
have to follow.
```

#### `tools/run_tests.py`

```text
Test runner of the EEG Framework: pick a test suite, get the result in plain words.

    test.bat                                    menu
    test.bat schnell | backend | frontend | klick | engine | alles | selbsttest | abdeckung | golden
    test.bat backend eeg_api.tests.test_auth    only these backend tests (Django test labels)
    test.bat einrichtung | startprobe           is everything set up? / does the framework start -
                                                also in the window of its own?
The same suites with tick boxes in a window: Verwaltung -> Testzentrum in the app, or tools\testen.bat.

Every run writes test-results\<date_time>\: one log file per step and zusammenfassung.txt (the newest 20 runs are
kept). Missing prerequisites (packages, test browser) are named with the command that installs them - in the menu
the runner offers to do it. Only the Python standard library is used, so this script runs even when packages are
missing. What the suites check and why: docs\TESTS.md.
```

#### `tools/sabotage.py`

```text
Self-test of the safety net (test.bat selbsttest): does the net really catch what goes wrong?

A copy of the project is made (test-results\<run>\selbsttest-kopie - without data, venv and node_modules). For
every probe one typical mistake is built into the COPY - a deleted text, a typo in a menu address, an address opened
to everybody, a model changed without migration... - and only the test that has to find it runs against the copy.
A probe counts as "erkannt" when that test fails and names the problem. The real project is never changed.

Why: a test that never fails is worthless. The self-test proves for every typical mistake in PROBES that the tests
would raise the alarm - and it notices when a later change makes a test blind (then it says "NICHT erkannt").
A probe whose spot in the code no longer exists is reported as "nicht anwendbar": adjust it here.
Started by tools/run_tests.py; background: docs/TESTS.md.
```

#### `tools/starten.py`

```text
One window that starts the EEG Framework - behind the desktop symbol "EEG Framework starten".

    tools\starten.bat           this computer: backend, engine and web app run in ONE window. The browser opens
                                as soon as all three answer. Closing the window (or Ctrl+C) stops everything.
    tools\starten.bat netz      lab network mode (like start.bat lan): the stable server on port 8000 for tablets
    tools\starten.bat probe     start, check that every part answers, stop again (test.bat startprobe)

The desktop symbol itself opens the framework in a window of its own (tools\fenster.py, which
uses the Launcher of this file); this console start stays for the lab network mode, the start probe and as the
way without a Chromium-based browser.
start.bat stays the way for developers: three windows with the live output and the options kiosk / lsl / lan dev.
What the parts print goes to logs\backend.log, engine.log and frontend.log (overwritten at every start), what
happens before the start to logs\start.log. Only the Python standard library is used.

With a server (paket.server_active: server.json or EEG_DB_HOST) the check of the connection comes first and stops the
start when it fails. The note of the version in the data folder belongs to the database file and is left alone then;
the server keeps its own. An ordered change (server_pending.json) runs before everything else and may take hours.
```

#### `tools/testfenster.py`

```text
The test page - opened from the app (Verwaltung -> Testzentrum, "Testseite öffnen"; The
desktop symbol "EEG Framework testen" is gone): tick the test suites, press start, watch every step turn green or red.
The page speaks the language of Windows (paket.german); the steps and logs of tools/run_tests.py stay German.

    tools\testen.bat            opens the page http://127.0.0.1:8020 (the black window stays open; closing it ends
                                the page and a running test)
    pythonw.exe tools\testfenster.py (the test centre of the app) - no black window: the
                                page opens in a window of its own (Edge or Chrome), and closing that window ends
                                the page and a running test, as closing the console did. The tests run in a
                                console nobody sees (see starten.hand_over_to_hidden_console).

The page only chooses and shows: every suite still runs through tools\run_tests.py, exactly like "test.bat <suite>",
and writes the same folders in test-results\. test.bat (menu and names) stays as it is.

Safety - a small web server that starts programs must not be reachable for others:
  * it listens on 127.0.0.1 only (this computer),
  * every request has to name this computer as host (no other web page can redirect its name here),
  * every /api/ request needs the key of this start (the page gets it built in; other web pages cannot read it),
  * it runs nothing but the suites listed in OFFERED - there is no free command.
The first three rules are tools/lokalseite.py, shared with the setup window. Only the Python standard library is used.
```

#### `tools/testzahlen.py`

```text
The numbers of tests in docs/TESTS.md, counted from the sources.

Earlier every iteration changed a dozen numbers in docs/TESTS.md by hand - and some always stayed behind. Now
the numbers stand between markers, <!--n:backend_tests-->429<!--/n-->, and this script counts them:

    python tools\testzahlen.py               shows the numbers and whether docs/TESTS.md is up to date
    python tools\testzahlen.py --schreiben   writes them into docs/TESTS.md

The project checks (tools/project_checks.py) fail when a number in docs/TESTS.md is out of date, with this command
as the remedy. What is counted - test functions in the source code, not runs: a test written once and run for every
page, every role or every language counts once (the runners show the larger numbers of their runs).
```

#### `tools/werkzeug_tests.py`

```text
Since the tests of the one-click tools stand in tools/werkzeugtests/ - one module per area, what they
share in hilfen.py (earlier they were all in this file). It only keeps the old command working:

    python tools\werkzeug_tests.py [area...]   =   python tools\werkzeugtests [area...]
```
