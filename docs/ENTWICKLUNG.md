# Design notes

These notes are for people who work on the code of the EEG Framework. They explain how the parts fit together and
why they are built the way they are.

| You want to | Read |
|---|---|
| get a copy running, test it, publish a release | [DEVELOPER.md](DEVELOPER.md) |
| know why a file is built the way it is | [modules.md](modules.md), search for its path. About half of the files have no section |
| know the tables of the database | [datamodel.md](datamodel.md) |
| know what a test checks | [TESTS.md](TESTS.md) (German) |
| use the program | [MANUAL.md](MANUAL.md), [HANDBUCH.md](HANDBUCH.md) |

The code itself carries no comments. The reasons are here and in `modules.md`, so change them together with the code.

## 1. The parts

| Part | Folder | Technique | Port | Job |
|---|---|---|---|---|
| Backend | `backend/` | Django 6 + Django REST framework, SQLite or PostgreSQL | 8000 | data, rights, reports, exports, backups; in an installed copy and in lab network mode it also serves the built web app (waitress, `serve.py`) |
| Engine | `engine/` | FastAPI + uvicorn | 8001 | everything with timing and devices: markers, LSL (Lab Streaming Layer), LabRecorder, Unicorn EEG, smartwatch and heart rate sources, live view |
| Web app | `frontend/` | Vue 3, vue-i18n, Chart.js, Vite | 5173 (development) | the whole user interface; in an installed copy it is built (`frontend/dist`) and served by the backend |
| Tools | `tools/` | Python standard library only | 8010 to 8039 | start in a window of its own, setup, tests, help package, setup programs |

Why three parts: the engine has to answer within milliseconds while a session runs (markers to LSL), and it must
keep running when the backend is busy with an export. Devices and LSL need native libraries (liblsl) that the
backend should not depend on. The web app talks to both; the backend never waits for the engine.

Why SQLite is the default: most labs have one computer that runs the sessions. SQLite needs no installation, no
service and no administrator rights, a backup is a copy of one file, and the whole program can be installed per
user. Tablets join over the lab network (`start.bat lan`, waitress) instead of a central server.

Several lab computers share a PostgreSQL server. Every one of them runs the whole program (backend, engine, web
app); only the backend talks to the database, and uploaded files lie in a shared folder. The browser has to stay on
`localhost`: a page served by another computer may not talk to the engine of this one without a secure context
(Local Network Access of Chrome and Edge), and markers must not travel through the network. The same code runs on
both databases; what differs is in `core/server_mode.py`, `services/system/portable.py` and `services/system/server_link.py`.

Why only the standard library in `tools/`: these programs must run when nothing else works yet (before the setup,
with missing packages, in a fresh installation), so they can say what is missing.

### Where a file lives

Backend, web app and tests are sorted by the same topics. Whoever looks for something about forms finds it in a folder
`forms` everywhere, one level deep and never deeper.

| Topic | What belongs to it |
|---|---|
| `accounts` | login, second factor, roles and rights, notifications, audit log |
| `studies` | studies, appointments, pages, components, templates, copies, deleting, learning path |
| `participants` | subjects, self registration, invitations, the questionnaire for at home |
| `sessions` | planning, running and resuming a session, snapshots, reports, the course of a presentation |
| `forms` | questionnaires, answers, conditions, forms as files |
| `signals` | recordings, XDF, LSL, frequency bands, live signals |
| `analysis` | study evaluation, analysis builder, statistics, marker analysis |
| `addons` | add-ons of presentations and analyses, the Python package |
| `imports`, `exports` | tables in, tables and BIDS out (in the web app both are in `files`) |
| `system` | backups, server, settings, system check, help package |
| `help`, `ui` | web app only: manual, guides, tours, quick search; dialogs, lists, dates, symbols |

These folders exist in `backend/eeg_api/services/`, `backend/eeg_api/tests/`, `frontend/src/utils/`,
`frontend/src/components/domain/` and `frontend/tests/unit/`, wherever a topic has files. The pages in
`frontend/src/views/` and their components add the places of the menu (`admin`, `masterdata`, `stimuli`, `triggers`) and
the two big pages of a session (`presentation`, `runner`). A file that several topics need lies one level higher
(`services/dates.py`, `utils/values.js`), and a topic with one or two files gets no folder of its own. Models, serializers
and views of the backend stay flat: one file per table or page, found by its name.

Imports point downwards only, and a project check watches it:

* Backend: `views` → `serializers` → `services` → `models`
* Web app: `views` → `components` → `composables` → `services` → `utils`. The one exception: requests may show a message
  (`useToast`, `useGlobalModal`).

What two parts need moves down to the lower one.

### Words of the code and words of the app

The first version named its tables in English, the screen got its words from the labs. The names of tables and addresses
stay as they are, because exports, backups and the databases of the labs depend on them.

| On the screen (German, English) | In the code |
|---|---|
| Studie, study | `Event`, `events/` |
| Gruppe, group | `EventGroup` |
| Termin, appointment | `PageGroup`, `page-groups/`; its place in a group is `EventGroupPageGroup`, short `phase` |
| Seite, page | `Page` |
| Baustein, component | `Component`, on a page `PageComponent` |
| Fragebogen or Formular, form | `MetaDataGroup` |
| Frage, question | `MetaDataDefinition` |
| Antwort, answer | `MetaDataValue`, a filled-in form is a `MetaDataGroupInstance` |
| Zusatzangaben, extra details | `EntityMetaDataRegistry` says which forms a table offers |
| Marker | `TriggerDefinition`, a group `TriggerGroup`, one sent marker `TriggerEvent` |
| Proband, subject | `SubjectProfile` |
| Gerät, device | `DeviceModel`, in a study `EventDeviceModel` |
| Durchlauf einer Präsentation, run | `PresentationRun` |
| Fragebogen für zu Hause | `take_home` |

## 2. Working on the code

* **Setup:** `setup.bat` (or `EEG-Framework-Dev-Installer.exe` without a project folder). It creates the Python
  environments, installs the packages, migrates the database, installs the test browser and puts one symbol on the
  desktop, *EEG Framework*, with the logo of the app (`tools/symbole/app.ico`); when an installed copy already owns
  that name it is called *EEG Framework (Projektordner)*, so neither overwrites the other. The symbol opens the app
  window; when the setup is not complete (environments or packages do not match `requirements.txt` /
  `package-lock.json`) it opens the setup window first and starts the app afterwards (`tools/fenster.py`,
  `einrichten.quick_missing`). The symbol points to `pythonw.exe` of the Python installation, not of
  `backend\venv`: it starts even when the environments are missing, and the check through `test.bat` (which runs in
  the venv) expects the same target as the setup.
* **Start:** the symbol or `start.bat` (development servers with reload), `start.bat lan` for tablets.
* **Tests:** in the app *Verwaltung → Testzentrum → Testseite öffnen*, or `test.bat`. After every change the quick
  test, before a release everything. [`TESTS.md`](TESTS.md) says what each suite checks.
* **Git stays clean:** everything a test run, a build or the running app writes is in `.gitignore`
  (`test-results/`, `build/`, the reports of the click tests, coverage, database, media, backups, logs, setup
  files). A project check, which also runs before every commit (`tools/githooks/pre-commit`), lists every file
  `git add -A` would take that looks generated (`.sqlite3`, `.log`, `.exe`, `.zip`, `.xdf`, such folders) and
  stops.
* **One framework, no development mode:** the project folder runs exactly the app that gets installed, without a
  label in title or header. Only the tests exist just in the project folder. The test page and the setup window
  carry their own symbols (`testen.ico`, `einrichten.ico`) so they are told apart in the taskbar.
* **Short pieces with speaking names:** because the code carries no comments, the names have to tell what happens.
  A function does one thing, a page only connects its parts (`composables/presentation/`, `composables/analysis/`), and
  a table of small functions replaces a long chain of conditions. Limits keep it that way: Python at most 130
  characters per line, 90 lines and 20 branches per function (`tools/project_checks.py`), web app at most 150
  characters per line, 550 lines per file, 20 branches per function and no choice inside a choice
  (`frontend/eslint.config.js`). There is no list of exceptions.
* **No comments, only switches:** what is left in the code are switches for checking tools (`# noqa: E402` for
  imports after `sys.path` is set, `# noqa: F401` for imports with an effect, `# noqa: E731`, `# pragma: no cover`
  and `# type: ignore`) and markers a tool reads (`/*EEG-DATEN*/` in `resources/fragebogen.html`, the number
  markers in `TESTS.md`). The lines of `.env.example` are the manual of that file and stay. A broad
  `except Exception` is always on purpose: the app has to start even when the automatic backup fails
  (`services/system/backups.py`); every problem of the database is the answer of the check (`services/system/system_check.py`);
  the help package must be written even when a table is missing (`management/commands/support_info.py`); a tool
  without a console has to say an error on its page or in its window and must still stop (`tools/fenster.py`,
  `starten.py`, `hilfepaket.py`, `einrichtfenster.py`); the language falls back to the environment
  (`tools/paket.py`); a broken tool shows up as a red check, not as a crash (`tools/project_checks.py`).
* **Languages:** every text of the app is in `frontend/src/locales/de.json` and `en.json` (same keys). The tools
  (setup window, test page) follow the language of Windows (`tools/paket.py: german`); an installed copy follows
  the language chosen in its setup. Steps and logs of the test runner stay German because the test page and the
  test centre read them.
* **Symbols:** the app draws its own symbols (`frontend/src/utils/ui/icons.js`, on the grid of the logo). No emoji and
  no characters as symbols (arrows, ticks, crosses) in code. Texts may contain arrows
  (`Verwaltung → Einstellungen`); `IconText`, the manual and the guides draw them as symbols.
* **Files:** batch files keep Windows line endings; `.json`, `.bat`, `.js`, `.vue`, `.css` and `.html` are UTF-8
  without BOM; Inno Setup scripts and PowerShell scripts are UTF-8 with BOM (both read umlauts only then).
  `tools/project_checks.py` checks this before every commit (git hook) and in every test run. Research data and
  keys never go into git (`.gitignore`): media, recordings, backups, the outbox of e-mails, databases,
  `backend/.secret_key`, logs and test results. `.gitattributes` keeps batch files, PowerShell and Inno Setup
  scripts on Windows line endings and the git hook on Unix line endings.
* **Packages:** the versions are pinned in `backend/requirements.txt`, `engine/requirements.txt` and
  `frontend/package-lock.json`; backend and engine use the same numpy. The Windows wheel of `pylsl` contains
  liblsl. Without it the engine still runs with LSL switched off. Optional: `bleak` for heart rate over Bluetooth
  (source *Herzfrequenz über Bluetooth*; `engine\venv\Scripts\python.exe -m pip install bleak`) and `coverage` for
  the coverage report of the tests (`backend\requirements-test.txt`, test.bat offers to install it).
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
  commands and rules) and why it is built this way in this file. The long descriptions of the modules and tables
  are in `modules.md` and `datamodel.md`, to look something up. Every main folder has a `README.md` and a `README.de.md` (what it is, and that nothing has to be done
  there to use the program) because GitHub shows the file under the file list. The folders are not renamed for
  readability: start files, setup, installer, tests and manuals refer to these paths, and a rename would touch all
  of them for a cosmetic gain.
* **How the documents are written:** for the reader who has never seen the program. One term per thing, the name of
  a button exactly as on the screen, one step per sentence. No notes about earlier versions: a new reader cannot
  use them, and the history is in git. No sentence that only announces or sums up the next one. No en or em dashes
  and no hyphen in their place: a full stop, a comma or a colon says the same more clearly. A word such as "only"
  or "first" stays where it changes what the reader does. `frontend/tests/unit/safety/doc-labels.test.js` checks
  that every menu path and button name in the user documents exists in the locale files; `tools/project_checks.py`
  checks every link and picture of the READMEs and of `docs/`.

## 3. Rights

The backend decides every request; the web app only hides what a user may not use. One place holds the rules:
`backend/eeg_api/permissions.py`. `permission_check.py` next to it asks them for every request.

* **Areas and levels.** A role gives a level per area: none < view < edit < delete. Reading needs *view*, creating
  and changing *edit*, deleting *delete*. With several roles the highest level per area counts. Every API view
  belongs to an area (`permission_area`, else `BASENAME_AREAS` by its router basename).
* **Work and administration.** The areas of the lab's work (studies, sessions, reports, export, subjects, personal
  data, stimuli, markers, forms, master data, categories, lab guides, analysis builder, add-ons, biosignals,
  import) and the administration, split into accounts, roles, settings, show/hide areas, backups, audit log and
  outbox, and the test centre. Why split: a lab hands out single duties (somebody makes backups, somebody else
  manages accounts) without making everybody an administrator. Nothing is hard-wired to "administrators only": the
  administrator role simply has every right, and every right can be given to any role.
* **Add-ons with access to recordings** (`recording_addons`) is an area of its own because values of an EEG are
  more than a table. A role without an entry follows *analyses* (`FOLLOWS`), so existing roles keep working; *none*
  is stored explicitly. *view* runs such add-ons, *edit* adds them. Changing the Python package needs *settings*.
* **Parts of a study.** Every part of a study is an area of its own (`studies.general`, `studies.media`,
  `studies.gallery`, `studies.flow`, `studies.devices`, `studies.groups`, `studies.phases`, `studies.subjects`,
  `studies.staff`, `studies.roles`). The page shows them in five tabs (`views/studies/EventDetailView.vue`:
  overview, design, subjects, team, details); a tab appears when at least one of its parts may be seen. A role
  without an entry for a part follows *studies*. The backend checks which fields a change touches
  (`require_field_rights`, `EVENT_FIELD_TABS`): changing the logo needs the media tab, the order of appointments
  the flow tab, and so on.
* **Own entries only.** For sessions and subjects a role can be limited to the rows the person created
  (`sessions.own`, `subjects.own`; `visible_sessions`, `visible_subjects`, `own_row_allowed`). Lists, exports,
  imports with their templates, the study analysis, the preview before deleting and the questionnaire for at home
  use the same filter, so a limited person never sees or changes the others' rows anywhere. A study role elsewhere
  does not lift the limit, a limited person cannot hand out a study role without it, and `/media/` asks the same
  question for a recording.
* **Dependent reading** (`IMPLIED_READ`): who uses an area may read what it needs (a session reads its study, its
  subject and its forms). Changing and deleting are never implied.
* **Study roles** give rights for one study or one group (areas *studies*, *sessions* and the tabs), on top of the
  global roles. Staff assignments and roles of an account can end on a date (`valid_until`, `role_valid_until`);
  after it they give nothing.
* **Nobody hands out more than they have** (`role_within`): a role, a study role or an assignment above the
  editor's own levels is refused, so the right to edit roles cannot be used to gain rights. For the same reason an
  account with more rights than one's own cannot be changed or linked to a subject (`require_reach`).
* **A row stays where its author may work** (`check_written`): after every save, inside the transaction, the
  backend looks where the row ended up. A changed `event` or `session` in the body therefore cannot move data into
  a foreign study, and a form cannot be hung on a table the person may not change. In subject mode the session of a
  row is fixed.
* **Roles of a new installation** (`migrations/0002_standard_data.py`, checked by `test_safety_net.py`):

  | Role | Rights |
  |---|---|
  | Administrator | everything; only the sign-in rules can be changed |
  | Studienleitung | delete: studies, sessions, subjects, stimuli, markers, forms, add-ons, biosignals; edit: master data, categories, personal data, lab guides, analysis builder, import; view: reports, export |
  | Versuchsleitung | edit: sessions, subjects, personal data, analysis builder, biosignals, import; view: studies, reports, stimuli, markers, forms, master data, categories, add-ons |
  | Nur Auswertung | edit: analysis builder (own analyses); view: studies, reports, export, subjects, stimuli, markers, forms, master data, categories, add-ons |

* Further rules: a start password must be changed before anything else; the kiosk (subject mode) may only do what
  the runner needs for one session; subject accounts only see *Meine Daten*; an administrator can look at the app
  with the rights of one role (*view as*). That stays an administrator tool, because it is about checking roles.

## 4. Data that must not change afterwards

A session freezes what it shows when it starts (`services/sessions/snapshots.py`): pages, texts, forms and device settings
are copied into the session. Templates can then be changed or deleted, and every report still shows what the
subject really saw. Answers keep the wording and the options of their question at the start of the session, so an
open appointment still accepts what it shows after somebody edited the form. The export reads an answer the same way,
as its question was asked, and names the position the appointment had on that day. A deleted component leaves its number
behind in answers and recordings. The skeleton (study, group, appointment, subject) stays linked with `PROTECT`.
Every snapshot carries a `schema_version`. Deleting goes through a trash with retention (`trash.py`,
`services/system/retention.py`), and every change of research data is written to the audit log (`audit.py`,
`services/accounts/audit_log.py`; `created_by` / `changed_by` are filled by middleware).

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
| One lab computer: SQLite, per-user installation | no server, no administrator, backup = one file | - |
| Several lab computers: PostgreSQL beside SQLite, not instead of it | the single computer stays as simple as before | two databases to test, own ways for backup and restore |
| Every lab computer runs the whole program, only the database is shared | engine and markers stay local, no secure context needed | all computers need the same version |
| A backup always holds a SQLite file, also from the server | one format for backup, move to the server and back | a backup from the server takes longer than `pg_dump` |
| Changes between computer and server are ordered in the app and carried out at the next start | nothing writes to the database while it moves | one restart |
| Engine as a process of its own | marker timing independent of exports and reports | one more process to start (the starter does it) |
| LSL and LabRecorder for recordings | the standard of EEG labs, XDF files open everywhere | depends on liblsl (switched off cleanly when missing) |
| Devices: Unicorn EEG and smartwatches only for now | what the lab has; sources are plugins (`engine/sources`), and every stream that is already on LSL can be watched and recorded | a device without LSL needs a new source |
| CSV, BDF and EDF are translated into XDF once, and every evaluation reads that copy | one reader for five evaluations, the uploaded file stays untouched; the copy goes when the recording is deleted or after 90 days without use | up to 4 GB of cache |
| Frozen sessions (snapshots) | reports stay true when templates change | more data per session |
| An answer belongs to the place of a component in the appointment, not to the component | the same questionnaire before and after keeps both answers | one more number (`repeat`) in four tables |
| The course of a presentation is planned with its component and locked in the session | every subject gets the same; before, a forgotten tick changed the course without a trace | a deviation needs one more click and is named in the report |
| A question depends on one earlier question of the same form | covers what questionnaires need, fits into one small dialog | no combination of several conditions |
| If there is a way, it gets better; a second one is never added beside it | the gallery is part of the media block, examples that only repeated a built-in function are gone | - |
| Rights in the backend only, per area and level, with study roles and tabs | one place to check, configurable per lab | a larger role editor |
| App window (Edge/Chrome app mode) instead of a desktop toolkit | the same web app for the lab PC and the tablets | needs Edge or Chrome (always there on Windows 10/11) |
| Questionnaire for at home as one HTML file | no account, no internet, no server for subjects | answers come back as a file or code |
| Presentation and devices as a desk: clean at first, panels on demand | the page was cluttered; whoever wants everything open gets it with one click, and the browser remembers it | panels are narrow, long texts wrap |
| One page for devices and recording instead of two | whoever measures does not have to know beforehand whether a watch comes over LSL or not | old addresses are redirected |
| Participant window as an option, off by default, in the same browser process | no second program, no second login, the run survives when it is closed | both windows share one thread: the marker comes about 7 ms later and less evenly |
| Add-ons in sealed frames | studies can bring their own tasks and analyses safely | add-ons talk to the app only through messages |
| Add-ons may read recordings, one after the other, without a name | the questions of a thesis (ERP, HRV, quality) need the values; before, only exports could answer them | values of an EEG can identify a person: a right of its own, a visible badge |
| Libraries only as Python (Pyodide), as an optional package with fixed versions | one way for everything research uses (MNE, SciPy); works offline and sealed off; results can be repeated | 69 MB once per computer, 10 to 20 s for the first run |
| No Python directly on the computer and no internet for add-ons | code from an AI must not reach files or send data | what needs the disk or a GPU stays outside the app |
| No upload of own libraries for now | checking version, licence and safety costs more than it brings | a missing library needs a new package (`tools/python_paket.py`) |
| An example recording with a known solution instead of several practice recordings | the app can tell whether an AI calculated correctly | the example covers only the five topics |
| Three ways to save, each visible: builders at once, settings with a bar, dialogs with their button | nobody has to guess whether something is saved; leaving a page with open changes asks | three patterns instead of one |
| One search field per list, a click on the name opens, rare actions behind a menu | 20 lists work the same; before, every column had its own filter and every row up to seven icons | combining several exact filters needs the choice fields or a sorted column |
| Tables with a semicolon carry decimal commas, tables with a comma decimal points | German Excel took 7.5 for a date or a text | scripts read the first kind with `read.csv2` or `decimal=","` |
| Excel files are written by a small module of our own, dates and numbers as such, text always as text | no further package to keep up to date, no cell can become a formula | only what the export needs: no colours, no formulas |
| The table per subject names its columns by appointment, not by position | with counterbalanced groups the same condition stays in the same column | the position has to be read from the group |
| The evaluation sorts appointments by the design of today, the export by the design on the day of the session | after a change of the order the same appointment stood in two columns of the evaluation; the export documents what happened | the two can name a different number for the same session |
| A heart rate of 0 is a missing value in the mean of a section | watches send 0 while they have no contact | the curve still shows the 0; other channels of the same stream keep their zeros |
| Add-ons count the sessions of their appointment to rotate the order of stimuli, not all sessions | the number of the session in the database skipped starting points | after a session was deleted, the next one repeats the starting point of the last one |
| A run does not start while a stimulus cannot be loaded or the planned course is unknown | a measurement without its stimuli cannot be repeated with the same subject | one minute more when a file is broken |
| Everything is checked before every start of a recording, not only when the page opens | between two subjects the cap is off and the stream gone | about two seconds per start |
| Tests draw whole pages without a browser where a click test would need seconds (`tests/unit/mountPage.js`) | lost connections, a LabRecorder that crashes and slow servers can be played through in milliseconds | layout and focus stay with the click tests |
| A request that changed nothing in the sign-in session only moves its end | a slow request wrote back the old state and silently ended the subject mode that had just been switched on | a session store of our own, 16 lines |
| Nobody changes an account with more rights than their own | otherwise managing accounts leads to every right | a lost password of an administrator needs another administrator |
| Reading the same rule from one place on both sides: pages, export, evaluation, files | a limit that holds in lists only is no limit | - |
| Appointments, pages and forms are built on pages of their own, not in dialogs | room for the preview, an address to share, F1 and browser back work | one more page change |
| The design of a study shows groups as columns | order and crossover are visible at a glance; one place instead of four tabs | with more than four groups the page scrolls sideways |
| Settings stand where they act (backups, retention, frequency bands, categories) | whoever changes them is already there | no single page with everything |
| No charts on the start page, no drag and drop as the only way, no wizard | nothing a lab asked for; every function stays reachable with the keyboard | - |
| No comments in code, reasons in these notes and in `docs/modules.md` | code stays short; one place to read why | the reason is not next to the line |
| Limits for the length of lines, functions and files, checked by the tests | code stays readable for people who join later, whoever or whatever wrote it | sometimes a function has to be split before a small change fits |
| Files sorted by topic, with the same names in backend, web app and tests | 95 services and 97 helpers in one folder each could only be found by searching | a file can fit two topics; then the one that uses it most decides |
| File names stay unique in the whole project (`imports/import_subjects.py`, not `imports/subjects.py`) | search, tabs and error messages show which file is meant | the topic stands twice in some paths |
| The server stays one Django app | several apps would need new migrations for every database and old backups could not be restored | the models of all topics are in one package |
| Tests open the page and use it instead of reading its source | they stay green when code is only moved or renamed | source is still read where a rule holds for all files (`tests/unit/safety/`) |
| One way for every list page (`useRecords`, `useRecordForm`, `RecordTable`, `RecordDialog`) and one place for every request about filled-in forms (`services/formAnswers.js`) | 20 pages differed in small things nobody wanted; a bug is fixed once | a page with special wishes keeps its own code instead of a switch in the shared one |
| Many sessions at once: what repeats (study, group, appointment, questionnaire) comes with `prefetch_related`, only what is different per session with `select_related`; answers are read as plain values | with 2400 sessions the study existed 2400 times in memory; export preview and evaluation take a third less time and less memory | up to four more small queries per page |
| A page sends only the answers somebody changed, and lists (appointments of a group, pages, questions) are read again right before they are changed | two people, or two open tabs, no longer overwrite each other with an old state | one more short request per change |
| `1.000` and `1,000` are no whole number, neither in the app nor in the file for at home nor on import | the same text means one thousand in one language and one in the other; a guess would be stored without a trace | whoever types a separator is asked to correct it |
| A session counts as finished only when the server has stored it. If the server refuses for good, the last page still says "finished", because trying again would not help | before, the last page said "finished" although the network was gone | one more click after a lost connection |
| Python cleans up its memory as often as it wants to | cleaning up less often was measured: a third faster with 2400 sessions, but 400 to 500 MB more memory | large studies wait a little longer |
| The same few lines may stand in backend, engine and tools (free disk space, comparing versions) | they are installed and updated separately and must not import each other | a change there has to be made in two or three places |
| Long descriptions of modules and tables in files of their own (`modules.md`, `datamodel.md`) | the design notes stay short, the details can still be looked up | two more files to keep up to date |
| One program checks the code of the web app (ESLint) | a second one (oxlint) was set up but never started, and ESLint left out the rules it was meant to check | ESLint is slower, which does not matter at this size |
| Only files that the program or the people who work on it need | whoever opens the project sees only what matters | an AI assistant has to be pointed to the developer guide |
| AGPL-3.0-or-later | every further development, also as a web service, stays free | nobody may build a closed product on it |
| Releases on GitHub with a web, an offline and a developer setup | one small download for labs with internet, USB for the others | the release has to be built per version |

## 7. Configuration

All settings have defaults for a single laptop; override them with environment variables. The backend also reads
`backend/.env` (template with explanations: `backend/.env.example`; not committed).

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
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | backend | - | Mail server for `EEG_EMAIL_MODE=smtp` |
| `DEFAULT_FROM_EMAIL` / `EEG_EMAIL_DIR` | backend | `EEG Framework <noreply@localhost>` / `outbox` | Sender and folder of the .eml files |
| `EEG_APP_URL` | backend | network address in lab mode, else `http://localhost:5173` | Address in e-mails and on access sheets |
| `EEG_LAN` | backend + frontend | `0` | `1` = lab network mode (set by `start.bat lan`) |
| `EEG_PORT` | `serve.py` | `8000` | Port of the stable server (`start.bat lan`) |
| `EEG_BACKUP_DIR` | backend | `backups` | Folder of the backups (backup.bat, automatic backup, restore.bat) |
| `EEG_PYTHON_DIR` | backend | `python-paket` | Folder of the optional Python package for add-ons (`services/addons/python_pack.py`) |
| `EEG_LOG_DIR` | backend | `backend/logs` | Error log `backend.log` (2 MB, 3 old files kept) |
| `EEG_DB_PATH` / `EEG_MEDIA_ROOT` | backend | `backend/db.sqlite3` / `media` | Other database / media folder (used by the click tests) |
| `EEG_FRONTEND_DIST` | backend | `frontend/dist` | Built frontend served by `serve.py` |
| `EEG_DB_HOST`, `EEG_DB_PORT`, `EEG_DB_NAME`, `EEG_DB_USER`, `EEG_DB_PASSWORD`, `EEG_DB_SSLMODE` | backend | - / `5432` / `eeg` / `eeg` / - / `prefer` | PostgreSQL server; wins over `server.json` (written by *Verwaltung → Server & Rechner*). `EEG_DB_PATH` wins over both |
| `EEG_SERVER_MEDIA_ROOT` | backend | - | Shared folder for uploaded files, used with `EEG_DB_HOST` |
| `EEG_PARTICIPANT_PORT` | `serve.py` | `8002` | Port of the entrance for participants (switched on under *Verwaltung → Einstellungen*) |
| `EEG_PUBLIC_URL` | backend | - | Address of a web server with https in front; used for invitations, e-mails, CSRF |
| `EEG_PROXY_ADDRESSES` | backend | - | Addresses or networks of that web server; forwarded headers count only from there |
| `EEG_SSO_HEADER`, `EEG_SSO_LABEL`, `EEG_SSO_SECOND_FACTOR` | backend | - / - / `0` | Sign-in with the university account, see [hochschul-login.en.md](hochschul-login.en.md) |

## 8. Trigger timing

* The browser sends each trigger over a persistent WebSocket; the engine forwards it via UDP immediately,
  timestamps it (wall clock + monotonic, ns) and writes it to `engine/logs/triggers_<date>.csv`. This CSV is the
  ground truth of what was sent and when.
* The engine acknowledges each trigger; the round-trip time is shown in the log. No confirmation within 1 s → the
  trigger is flagged.
* The page sends the marker first and writes its own log afterwards. Before, the marker waited for the log, and
  with thousands of entries that took milliseconds more and more.
* The log goes to the server every 3 seconds. When the server is gone at the end, the page keeps trying until
  everything is stored (`usePresentationRun.js`).
* A film or sound that does not start within 3 seconds is reported, gets no marker, and *Nächster Stimulus* goes
  on. Files that cannot be loaded lock the start: a run without its stimuli is worth less than a minute of delay.
* A stimulus can have its own trigger code (*Stimuli → Trigger code*, e.g. 11 = happy, 12 = sad). It is sent
  instead of the generic start value, so the EEG file itself shows which condition began; the pre-flight list warns
  if such a code equals another role or hotkey value. Inside a trigger group every value must be unique.
* Stimulus durations are stored with millisecond precision. Audio/video use the media element's own clock and end
  event; image/text start triggers are sent after the frame has been painted, together with the photodiode square
  (if enabled). Use the photodiode to measure the remaining display latency of your setup.
* Everything that has to do with a frame goes through `useStageWindow` (`frame`, `later`, `cancel`), never through
  `requestAnimationFrame` directly: with the participant window the clock is that of the other window.
* Nothing else is redrawn in the frame in which a stimulus appears. The film strip, the sentence in the bar and the
  small view of the participant window follow `progress`, which is set 60 ms after the marker. That took 9 ms off
  the delay with the participant window. Keep it that way when you add something to the page.
* Measured in December 2026 in a container with two cores and a picture drawn by the processor (35 stimuli per run,
  time from the first frame with the stimulus to the marker; compare the rows, do not take the numbers as those of
  your lab):

  | Page | Panels | Mean | Spread (SD) |
  |---|---|---|---|
  | before the redesign | all | 20.0 ms | 4.2 ms |
  | main window | recording only | 18.4 ms | 3.3 ms |
  | main window | all open, EEG and pulse live | 20.1 ms | 3.4 ms |
  | participant window | recording only | 25.8 ms | 7.2 ms |
  | participant window | all open, EEG and pulse live | 31.1 ms | 6.1 ms |

  No marker was lost in any run. Both windows share one thread, so the participant window is no way to get a more
  exact marker.

## 9. Styling

All colours, font sizes, spacing, radii and shadows are defined once as CSS variables in
`frontend/src/assets/styles/base/variables.css`, for the light theme and the dark theme
(`<html data-theme="dark">`, switched in the menu under the user name; the choice is stored per browser).

- In components use the variables, never hard-coded colours: `color: var(--text-muted)`,
  `background: var(--surface-2)`, `border: 1px solid var(--border)`; status colours come as `--success` (fill),
  `--success-text`, `--success-subtle` (background) and `--success-border`.
- Shared building blocks live in `assets/styles/components/`: buttons (`btn-primary`, `btn-secondary`, `btn-ghost`,
  `btn-danger`, `btn-sm`, `btn-icon`), forms, tables and column filters, cards/panels/tabs, badges
  (`badge badge-success` ...), modals and toasts. Scoped `<style>` blocks only hold what is specific to one
  component.
- Pages that work like a desk (route `meta.fill`: presentation, devices) fill the window: no page margin, the menu
  becomes a narrow bar with icons, and `components/desk.css` gives the frame (`desk-head`, `desk-stage`,
  `desk-bar`). Their title stands in the row of the choices, so the rule of the title below does not apply to them.
  The panels at the right are `components/ui/PanelDock.vue`.
- The stimulus area of the presentation page stays black and the photodiode square pure white in both themes
  (hard-coded on purpose).
- Every page starts the same way (`layout/page.css`): the title is an `h1` (`page-title`, in a `page-header` when
  buttons stand beside it; lists get both from `CrudHeader`), the text under it is a `page-lead`, and the content
  follows 20 px below. No page centres itself, so the title stands at the same place on every page. The test
  `safety/appearance.test.js` keeps it that way.
- Hints and notes look the same everywhere (`components/notes.css`): `view-hint` for a notice inside a page, `hint`
  for small help text, `note note-info|success|warning|danger` for boxed messages.
- One filled button per area shows the main action (`btn-primary`); buttons in rows of a list are
  `btn-secondary btn-sm`. There is no second fill colour for buttons.
- A list wider than the window grows its frame (`table-container`) and the page scrolls sideways; the column with
  the row buttons stays at the right edge (`position: sticky`), so edit and delete are always in reach. The frame
  cannot scroll by itself: the filters of the column heads open below the table and would be cut off.
- Dates are written by `useFormatters()` (`formatDate`, `formatDay`, `formatTime`, from `utils/dates.js`) in the
  language of the app, never by `toLocaleString()` of the browser.
- A file is chosen with `components/ui/FileField.vue`; the file field of the browser is labelled in the language of
  Windows.
- The button of a list and the title of its dialog name the record ("New study", "Edit study"); the names come from
  `utils/ui/recordNames.js`, not from the view.
- A column that says the same in every row is left out (`utils/studies/creators.js` for the creator).
- Texts the app ships in the database are translated on display as long as nobody changed them
  (`utils/ui/standardTexts.js`, `utils/signals/modalities.js`).
- Pages a participant sees (route `meta.calm`: the running session, *Meine Daten → ausfüllen*) carry no menu and no
  top bar. What only the team needs, group and identifier included, stands in `RunnerMenu.vue`.
- A date or time is typed with `components/ui/DateInput.vue`, never with the date field of the browser: that one
  follows the language of Windows, so a German page showed mm/dd/yyyy. `iteration74.test.js` keeps it that way.
- An answer nobody gave is stored as empty, never as "no" or as the order in which the options happen to stand.
- The buttons of a dialog (`modal-actions`) stick to its lower edge, so *Speichern* is in reach in long dialogs
  too.
- Less important columns carry `col-extra` and disappear below 1100 px.
- Accessibility: form labels are linked to their fields automatically (`utils/ui/a11yLabels.js`; write `for`/`id`
  yourself where a label belongs to several fields), icon-only buttons need an `aria-label`, search selects work
  with the keyboard (arrow keys, Enter, Escape), *Zum Inhalt springen* skips the menu.

## 10. Deleting data

Every delete opens the same dialog, which first asks the backend what would happen
(`GET <resource>/<id>/delete-preview/`): what is deleted with it, which entries only lose their link, what blocks
the delete, and how many files are affected. Study skeleton (event, group, phase, subject) with sessions is
protected; templates (pages, forms, devices, ...) can always be deleted because sessions and device setups keep
their snapshot. Files of deleted or replaced recordings go to `media/_trash/` (empty it with
`python manage.py cleanup_orphans --empty-trash`). Details: [datamodel.md](datamodel.md).

## 11. Known limitations

* **Subject accounts** can fill in forms, text and media pages; uploads and device setups on subject pages stay
  with the study team. Study roles add rights but cannot take rights away (no "deny").
* **Subjects at home**: questionnaires travel as a file by e-mail (see above). Registering with a QR code and
  answering on a phone work in the lab network, not over the internet: the framework is a program on the lab
  computer, not a web service. Media, documents with reading confirmation and add-ons are not part of the file.
* **E-mail**: mails are written in the request (no queue: with `smtp` a slow server delays the click); subjects
  cannot reset a forgotten password themselves (the study team resets it). Lab network mode has no HTTPS.
* **Heart-rate hub**: the live values can be recorded into a session (laptop clock, precise to about 10 to 100 ms).
  For exact synchronisation use the LSL workflow (smartwatch bridge + LabRecorder).
* **LSL**: the app shows an overview of the values (zoom for details), segment means and EEG band power (no filter,
  no artefact rejection, at most about 3 hours per stream at 250 Hz); real analyses (filtering, epochs, ERPs) are
  done outside the app with the exported script / BIDS dataset and pyxdf, MNE-Python or EEGLAB. The signal quality
  in the live view is a rough estimate, not an impedance measurement. The BIDS export sets the power line frequency
  to 50 Hz and leaves the EEG reference `n/a`. Without *Kopplungscode* the smartwatch bridge accepts values from
  any device in the network while it runs. A change of the LSL mode needs a restart of engine and LabRecorder
  (liblsl reads its configuration once).
* **Files of other devices**: CSV, BDF and EDF have no LSL clock. Markers and pulse of the app therefore match them
  only as exactly as the markers in the file allow. The BDF reader was checked with made-up files, not yet with a
  file of a real Unicorn.
* **Conditions of questions** apply wherever a form is filled in: session, questionnaire for at home, device setup
  and extra information. They do not apply when answers are imported from a table.
* **Sessions from before version 1.1** with the same questionnaire on two pages hold only one answer, the last one
  that was saved. It is shown at the first place, and the second place counts as open.
* **Documents**: PDFs are shown inside the runner by the browser's own viewer; other formats (Word ...) only as
  download. A reading confirmation cannot be withdrawn in the app (it documents that the information was shown).
* **Add-ons** run in a sandboxed frame without network (no libraries from the internet, no browser storage, no
  dialogs); at most 300 KB of code and 15 MB of images/sounds. A faulty add-on cannot reach any data, but an
  endless loop can freeze the page: in Chrome and Edge the frame runs in the same process as the app, so the
  watchdog ("does not respond") cannot step in there. The check warns about `while(true)`, `for(;;)` and busy
  waiting. Test new add-ons in the test run first, and reload the runner if it happens (the session resumes).
  Results are stored as answers of the add-on's own form; changing an output's type adds a new question (old
  answers stay).
* **Add-ons of the analysis builder** run in a worker, so an endless loop does not freeze the page and *Abbrechen*
  always works. Only an add-on that touches `document` still runs in a frame of its own on the main thread. Limits:
  40 million values per recording, 500 recordings, 5 minutes per recording, 30 s for a block (Python 3 minutes).
  Python in the browser has no threads and about 2 to 4 GB of memory at most. Results of an add-on are as good as
  its method: the app checks the sums only against the example recording.
* **Import / evaluation**: CSV and Excel .xlsx (not the old .xls, no password-protected files; only the first
  visible worksheet); no import of a whole database of another installation (use the backup for that; it replaces
  the data, two filled databases cannot be merged). The evaluation is descriptive (no tests, no plots); the state
  of the sessions is computed on every call of the session list, which takes a few seconds with thousands of
  sessions.
* **Analysis builder**: the ANOVA has no post-hoc comparisons, Kendall's tau is worked out up to 2000 rows,
  disturbances are left out in the data source of the builder only (not in a join, not on the older evaluation
  page). **Ready tasks**: their markers are made in the browser (screen and sound delay are not measured, which is
  fine for sections but not for ERPs to the millisecond); the keys for disturbances work in the stimulus
  presentation, not while an add-on runs; "taking turns" is a rotation by the session number, not a Williams
  design; the settings of the tasks are labelled in German only.
* **Multi-modal synchronisation**: see [`docs/biomarker-sync-design.md`](biomarker-sync-design.md).
* **Tours** explain the app on the pages themselves; they need the elements they point at. When a page changes, a
  step is shown in the middle with a note instead of failing. The practice study is personal (other accounts do not
  see it, administrators do). The click tests start their own server; they need `npm install` and the test browser
  once.
* **Hands-on tours** create real entries; they wait for "dialog open" and "saved", not for the content typed.
  *Lernpfad aufräumen* removes only entries with the suggested prefix that the account created itself. LabRecorder
  is started by the app only on this computer; on another computer it is started there.
* **Several lab computers**: no work without the server (nothing is kept on the lab computer meanwhile, except the
  markers and pulse values of a running presentation). JSON fields come back from PostgreSQL with their keys in
  another order; nothing in the app depends on it. The connection is only encrypted when the server has a
  certificate.
* **Stable server**: plain HTTP like the development servers; one server process (waitress, 12 threads) is plenty
  for a lab, but not meant for the internet. From outside only behind a web server with https
  ([hochschul-login.en.md](hochschul-login.en.md)).
* **Access**: the TOTP secret of the second factor lies readable in the database, as with every TOTP server: it has
  to be calculated with. A backup therefore holds it too. A phone whose clock is off by more than 30 seconds gets
  no valid code. The lab network is told apart by addresses only; whoever is in the lab network counts as being in
  the lab.
