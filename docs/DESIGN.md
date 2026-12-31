# Design notes

How the parts fit together and why they are built the way they are.

| You want to | Read |
|---|---|
| get a copy running, test it, publish a release | [DEVELOPER.md](DEVELOPER.md) |
| know why a file is built the way it is | [modules.md](modules.md), search for its path |
| know the tables of the database | [datamodel.md](datamodel.md) |
| know what a test checks | [TESTS.md](TESTS.md) |
| use the program | [MANUAL.md](MANUAL.md), [MANUAL.de.md](MANUAL.de.md) |

The code itself carries no comments. The reasons are here and in `modules.md`, so change them together with the code.

## 1. The parts

What each part does, with folder and port: [DEVELOPER.md, section 1](DEVELOPER.md#1-the-parts).

Why the engine is a part of its own: it has to answer within milliseconds while a session runs (markers to LSL), and it must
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

The tables have English names of their own, the screen speaks the words of the labs. The names of tables and addresses stay as they
are, because exports, backups and the databases of the labs depend on them.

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
| Zusatzangaben, additional data | `EntityMetaDataRegistry` says which forms a table offers |
| Marker | `TriggerDefinition`, a group `TriggerGroup`, one sent marker `TriggerEvent` |
| Proband, subject | `SubjectProfile` |
| Gerät, device | `DeviceModel`, in a study `EventDeviceModel` |
| Durchlauf einer Präsentation, run | `PresentationRun` |
| Fragebogen für zu Hause | `take_home` |

## 2. Working on the code

The commands and rules are in [DEVELOPER.md](DEVELOPER.md). The reasons behind them:

* **Git stays clean:** everything a test run, a build or the running app writes is in `.gitignore`. A project check lists every file
  `git add -A` would take that looks generated (`.sqlite3`, `.log`, `.exe`, `.zip`, `.xdf`, such folders) and stops.
* **One framework, no development mode:** the project folder runs exactly the app that gets installed. Only the tests exist just in
  the project folder. The test page and the setup window carry their own icons (`tests.ico`, `setup.ico`), so they are told
  apart in the taskbar.
* **Short pieces with speaking names:** because the code carries no comments, the names have to tell what happens. A page only
  connects its parts (`composables/presentation/`, `composables/analysis/`), and a table of small functions replaces a long chain
  of conditions. There is no list of exceptions to the limits.
* **No comments, only switches:** what is left in the code are switches for checking tools (`# noqa: E402` for
  imports after `sys.path` is set, `# noqa: F401` for imports with an effect, `# noqa: E731`, `# pragma: no cover`
  and `# type: ignore`) and markers a tool reads (`/*EEG-DATA*/` in `resources/questionnaire.html`, the number
  markers in `TESTS.md`). The lines of `.env.example` are the manual of that file and stay.
* **A broad `except Exception` is always on purpose:** the app has to start even when the automatic backup fails
  (`services/system/backups.py`); every problem of the database is the answer of the check (`services/system/system_check.py`);
  the help package must be written even when a table is missing (`management/commands/support_info.py`); a tool
  without a console has to say an error on its page or in its window and must still stop (`tools/app_window.py`,
  `launch.py`, `support_package.py`, `setup_window.py`); the language falls back to the environment
  (`tools/installed_app.py`); a broken tool shows up as a red check, not as a crash (`tools/project_checks.py`).
* **Languages of the tools:** setup window and test page follow the language of Windows (`tools/installed_app.py: german`), an installed copy
  the language chosen in its setup. The test runner prints and logs in English; the test page and the test centre read that and translate
  the steps for a German user.
* **Packages:** the versions are pinned in `backend/requirements.txt`, `engine/requirements.txt` and
  `frontend/package-lock.json`; backend and engine use the same numpy. The Windows wheel of `pylsl` contains liblsl.
* **No paid code signing:** the manuals explain the notice of Windows SmartScreen instead.
* **One document per reader:** what the program can do is in `FEATURES.md` / `FEATURES.de.md`, how to install it in `INSTALLATION.md` /
  `INSTALLATION.de.md`, how to use it in `MANUAL.md` / `MANUAL.de.md`, how to work on it in `DEVELOPER.md` and why it is built this way
  here. A fact stands in one of them, the others link to it. The README is for somebody who only wants to use the program: the
  download comes first, and its links name no version, so they keep working after every release. Every main folder has a README in
  both languages, because GitHub shows it under the file list.
* **How the documents are written:** for a reader who has never seen the program. One term per thing, the name of a button exactly as on
  the screen, one step per sentence, no sentence that only announces or sums up the next one.
  `frontend/tests/unit/safety/doc-labels.test.js` checks every menu path and button name in the user documents,
  `tools/project_checks.py` every link and picture.

## 3. Rights

The backend decides every request; the web app only hides what a user may not use. One place holds the rules:
`backend/eeg_api/permissions.py`. `permission_check.py` next to it asks them for every request.

* **Areas and levels.** A role gives a level per area: none < view < edit < delete. Reading needs *view*, creating
  and changing *edit*, deleting *delete*. With several roles the highest level per area counts. Every API view
  belongs to an area (`permission_area`, else `BASENAME_AREAS` by its router basename).
* **Work and administration.** The areas of the lab's work (studies, sessions, reports, export, subjects, personal
  data, stimuli, markers, forms, master data, categories, lab guides, analysis builder, add-ons, biosignals,
  import) and the administration, split into accounts, roles, settings, show and hide areas, backups, server, audit log with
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
  global roles. What an account may read only through study roles, it sees only in these studies (`own_studies`:
  *studies*, *sessions*, *subjects*, each on its own). An area that a global role opens, also as dependent reading, stays
  open for all studies, so a study role never takes anything away. *Export* counts as reading all sessions. Staff
  assignments and roles of an account can end on a date (`valid_until`, `role_valid_until`); after it they give
  nothing.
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
  | Administrator | everything; only the login rules can be changed |
  | Studienleitung | delete: studies, sessions, subjects, stimuli, markers, forms, add-ons, biosignals; edit: master data, categories, personal data, lab guides, analysis builder, import; view: reports, export |
  | Versuchsleitung | edit: sessions, subjects, personal data, analysis builder, biosignals, import; view: studies, reports, stimuli, markers, forms, master data, categories, add-ons |
  | Nur Auswertung | edit: analysis builder (own analyses); view: studies, reports, export, subjects, stimuli, markers, forms, master data, categories, add-ons |

* Further rules: a start password must be changed before anything else; the kiosk (subject mode) may only do what
  the runner needs for one session; subject accounts only see *My data*; an administrator can look at the app
  with the rights of one role (*view as*). That stays an administrator tool, because it is about checking roles.

## 4. Data that must not change afterwards

A session freezes what it shows when it starts: pages, texts, forms and the list of planned devices are copied into the session
(`services/sessions/snapshots.py`, [datamodel.md](datamodel.md#the-three-kinds-of-data)). Templates can then be changed, and every
report still shows what the subject really saw. They can be deleted as soon as no open session needs them any more
(`services/sessions/open_sessions.py`). Answers keep the wording and the options of their question at the
start of the session, so an open appointment still accepts what it shows after somebody edited the form. The export reads an answer the
same way and names the position the appointment had on that day. Files of deleted recordings go to a trash (`trash.py`).
The audit log (`services/accounts/audit_log.py`) names who deleted, imported and exported research data and who changed it later:
answers after the end of the session or of somebody else, additional data, notes, groups, replaced recordings. It names the question
or the field, never the value, so the old value is only in a backup.

## 5. Start, window and installed copy

* `tools/app_window.py` starts backend, engine and web app hidden and shows them in an app window of Edge or Chrome. Closing the window
  stops everything; a Windows job object ends the parts even if the starter crashes. The test window is the one process allowed to
  leave that job (it must survive the app, because the start probe needs a closed app).
* The desktop icon of a project folder points to `pythonw.exe` of the Python installation, not of `backend\venv`: it starts even
  when the environments are missing, and then opens the setup window first (`project_setup.quick_missing`).
* An installed copy (`installation.json` in its folder) brings its own Python and keeps its data in
  `%LOCALAPPDATA%\EEG Framework\Daten`, never in the program folder. Before an update changes the database it is backed up; an
  older program refuses a newer database (`tools/installed_app.py`).
* Setup programs (`tools/installer`, built by `tools/build_installer.py`): the offline setup carries everything; the web setup
  downloads the package of its own release and checks its SHA-256 before it changes anything; the developer setup installs Git, Python
  and Node.js with winget, clones the project and runs its setup. The first two share one identity, so each can update the other.

## 6. Decisions

| Decision | Why | Given up |
|---|---|---|
| One lab computer: SQLite, per-user installation | no server, no administrator, backup = one file | - |
| Several lab computers: PostgreSQL beside SQLite, not instead of it | the single computer stays as simple as before | two databases to test, own ways for backup and restore |
| Every lab computer runs the whole program, only the database is shared | engine and markers stay local, no secure context needed | all computers need the same version |
| A backup always holds a SQLite file, also from the server | one format for backup, move to the server and back | a backup from the server takes longer than `pg_dump` |
| Changes between computer and server are scheduled in the app and carried out at the next start | nothing writes to the database while it moves | one restart |
| Engine as a process of its own | marker timing independent of exports and reports | one more process to start (the starter does it) |
| LSL and LabRecorder for recordings | the standard of EEG labs, XDF files open everywhere | depends on liblsl (switched off cleanly when missing) |
| Devices: Unicorn EEG and smartwatches only for now | what the lab has; sources are plugins (`engine/sources`), and every stream that is already on LSL can be watched and recorded | a device without LSL needs a new source |
| CSV, BDF and EDF are translated into XDF once, and every evaluation reads that copy | one reader for five evaluations, the uploaded file stays untouched; the copy goes when the recording is deleted or after 90 days without use | up to 4 GB of cache |
| Frozen sessions (snapshots) | reports stay true when templates change | more data per session |
| An answer belongs to the place of a component in the appointment, not to the component | the same questionnaire before and after keeps both answers | one more number (`repeat`) in four tables |
| The course of a presentation is planned with its component and locked in the session | every subject gets the same, a forgotten tick cannot change the course without a trace | a deviation needs one more click and is named in the report |
| A question depends on one earlier question of the same form | covers what questionnaires need, fits into one small dialog | no combination of several conditions |
| If there is a way, it gets better; a second one is never added beside it | nobody has to choose between two ways that do the same | - |
| Rights in the backend only, per area and level, with study roles and tabs | one place to check, configurable per lab | a larger role editor |
| App window (Edge/Chrome app mode) instead of a desktop toolkit | the same web app for the lab PC and the tablets | needs Edge or Chrome (always there on Windows 10/11) |
| Questionnaire for at home as one HTML file | no account, no internet, no server for subjects | answers come back as a file or code |
| Presentation and devices as a desk: clean at first, panels on demand | the page stays clear; whoever wants everything open gets it with one click, and the browser remembers it | panels are narrow, long texts wrap |
| One page for devices and recording instead of two | whoever measures does not have to know beforehand whether a watch comes over LSL or not | a page with two halves |
| Participant window as an option, off by default, in the same browser process | no second program, no second login, the run survives when it is closed | both windows share one thread: the marker comes about 7 ms later and less evenly |
| Add-ons in sealed frames | studies can bring their own tasks and analyses safely | add-ons talk to the app only through messages |
| Add-ons may read recordings, one after the other, without a name | the questions of a thesis (ERP, HRV, quality) need the values, an export alone cannot answer them in the app | values of an EEG can identify a person: a right of its own, a visible badge |
| The ready-made add-ons exist once, in German; `addons/english.json` holds their English texts, and the English version is made when somebody adds one | one program per add-on, so a fix reaches both languages, and the format others write for stays one file in one language | the keys of settings and results stay German; a new text needs its pair (a test names it) |
| Libraries only as Python (Pyodide), as an optional package with fixed versions | one way for everything research uses (MNE, SciPy); works offline and sealed off; results can be repeated | 69 MB once per computer, 10 to 20 s for the first run |
| No Python directly on the computer and no internet for add-ons | code from an AI must not reach files or send data | what needs the disk or a GPU stays outside the app |
| No upload of own libraries for now | checking version, licence and safety costs more than it brings | a missing library needs a new package (`tools/python_bundle.py`) |
| An example recording with a known solution instead of several practice recordings | the app can tell whether an AI calculated correctly | the example covers only the five topics |
| Three ways to save, each visible: builders at once, settings with a bar, dialogs with their button | nobody has to guess whether something is saved; leaving a page with open changes asks | three patterns instead of one |
| One search field per list, a click on the name opens, rare actions behind a menu | 20 lists work the same, rows stay readable | combining several exact filters needs the choice fields or a sorted column |
| Tables with a semicolon carry decimal commas, tables with a comma decimal points | German Excel takes 7.5 for a date or a text | scripts read the first kind with `read.csv2` or `decimal=","` |
| Excel files are written by a small module of our own, dates and numbers as such, text always as text | no further package to keep up to date, no cell can become a formula | only what the export needs: no colours, no formulas |
| The export of sessions starts with an Excel file, CSV is one choice away. In the file every short text carries the format "Text" | Excel turns an identifier or an answer like 1-2 in a CSV file into a date, and also when somebody corrects such a cell without that format | an answer beyond 32,767 characters needs CSV; the address without `file_type` still gives CSV, so scripts go on working |
| The table per subject names its columns by appointment, not by position | with counterbalanced groups the same condition stays in the same column | the position has to be read from the group |
| The evaluation sorts appointments by the design of today, the export by the design on the day of the session | after a change of the order the same appointment would stand in two columns of the evaluation; the export documents what happened | the two can name a different number for the same session |
| A heart rate of 0 is a missing value in the mean of a section | watches send 0 while they have no contact | the curve still shows the 0; other channels of the same stream keep their zeros |
| Add-ons count the sessions of their appointment to rotate the order of stimuli, not all sessions | appointments share the numbers of the database, so starting points would be skipped | after a session was deleted, the next one repeats the starting point of the last one |
| A run does not start while a stimulus cannot be loaded or the planned course is unknown | a measurement without its stimuli cannot be repeated with the same subject | one minute more when a file is broken |
| A mean pulse goes over the time: a value counts until the next one, at most 3 seconds | a belt sends one value per beat, so fast phases counted double (measured: +3.3 bpm in a slow rise from 60 to 120, +9.8 bpm in a jump) | the mean of the beat intervals goes over the time as well and is not the MeanNN of the HRV literature |
| For a condition a stimulus counts from its start to its end marker, with transition markers only the part between them | before, it ended at the next marker of any kind, so with transition markers only the transition counted | a stimulus without its end marker is left out; if the transition is as long as the stimulus the whole stimulus counts, since nobody can change the markers later; numbers of earlier evaluations with a condition change |
| For a condition a stopped run does not count as soon as the recordings hold a complete one of the same component; two complete runs both count. Either way a notice names the person. Files the app knows no run for get a notice only | the first stimuli of a stopped run counted twice, with the values of somebody who was disturbed, and nobody was told | the values of the stopped run stay in the rows and in the CSV, but without a condition; numbers of earlier evaluations with a condition change |
| A marker without a name gets its condition from the playlist of the appointment first, and its end, transition and pause from the marker group of the component | a file moved to another session has no log; the same values also belong to stimuli of other studies, and one of those without an answer made the value ambiguous | if somebody chose other markers in the presentation than the group says, such a marker counts to the next one as before |
| Everything is checked before every start of a recording, not only when the page opens | between two subjects the cap is off and the stream gone | about two seconds per start |
| Tests draw whole pages without a browser where a click test would need seconds (`tests/unit/mountPage.js`) | lost connections, a LabRecorder that crashes and slow servers can be played through in milliseconds | layout and focus stay with the click tests |
| A request that changed nothing in the login session only moves its end | a slow request would write back the old state and silently end the subject mode that has just been switched on | a session store of our own, 16 lines |
| Nobody changes an account with more rights than their own | otherwise managing accounts leads to every right | a lost password of an administrator needs another administrator or the command `create_admin` |
| Reading the same rule from one place on both sides: pages, export, evaluation, files | a limit that holds in lists only is no limit | - |
| Appointments, pages and forms are built on pages of their own, not in dialogs | room for the preview, an address to share, F1 and browser back work | one more page change |
| The question about unsaved input follows the rebuilding of the page, not the path (`pageOf`) | an address with another query builds the page anew as well, so the own menu entry ended a running presentation without a question | a page that writes its choice into the address has to say so (`meta.keep`) |
| The design of a study shows groups as columns | order and crossover are visible at a glance; one place instead of four tabs | with more than four groups the page scrolls sideways |
| Settings stand where they act (backups, retention, frequency bands, categories) | whoever changes them is already there | no single page with everything |
| No charts on the start page, no drag and drop as the only way, no wizard | nothing a lab asked for; every function stays reachable with the keyboard | - |
| No comments in code, reasons in these notes and in `docs/modules.md` | code stays short; one place to read why | the reason is not next to the line |
| Limits for the length of lines, functions and files, checked by the tests | code stays readable for people who join later, whoever or whatever wrote it | sometimes a function has to be split before a small change fits |
| Files sorted by topic, with the same names in backend, web app and tests | about 200 services and helpers in two folders could only be found by searching | a file can fit two topics; then the one that uses it most decides |
| File names stay unique among the services, the components and the composables (`imports/import_subjects.py`, not `imports/subjects.py`) | search, tabs and error messages show which file is meant | the topic stands twice in some paths |
| The server stays one Django app | several apps would need new migrations for every database and old backups could not be restored | the models of all topics are in one package |
| The server tests store passwords with MD5 instead of the slow method of the app; only `manage.py test` switches to it (`RUNS_TESTS` in `core/settings.py`) | almost every test signs an account in, and PBKDF2 is slow on purpose: all server tests together went from 354 to 83 seconds of computing time | the tests use another method than the app, so one test starts the app without `test` and checks that it still uses PBKDF2 |
| Tests open the page and use it instead of reading its source | they stay green when code is only moved or renamed | source is still read where a rule holds for all files (`tests/unit/safety/`) |
| One way for every list page (`useRecords`, `useRecordForm`, `RecordTable`, `RecordDialog`) and one place for every request about filled-in forms (`services/formAnswers.js`) | the pages do not differ in small things nobody wanted; a bug is fixed once | a page with special wishes keeps its own code instead of a switch in the shared one |
| Many sessions at once: what repeats (study, group, appointment, questionnaire) comes with `prefetch_related`, only what is different per session with `select_related`; answers are read as plain values | otherwise the study exists 2400 times in memory with 2400 sessions; this way export preview and evaluation take a third less time | up to four more small queries per page |
| A page sends only the answers somebody changed, and lists (appointments of a group, pages, questions) are read again right before they are changed | two people, or two open tabs, do not overwrite each other with an old state | one more short request per change |
| Closing the window asks as long as something is on its way to the server, going to another page of the app does not | in the app saving goes on in the background; sending while the window closes was measured and does not help when the server is away, which is the case that matters | whoever closes the window in the first second after a presentation is asked |
| Whoever changes a value with a click says so like an input field does (`utils/ui/tellChange.js`) | one place per control instead of one per dialog, and a dialog made later is protected as well | a new control without a native event has to call it |
| `1.000` and `1,000` are no whole number, neither in the app nor in the file for at home nor on import | the same text means one thousand in one language and one in the other; a guess would be stored without a trace | whoever types a separator is asked to correct it |
| The audit log names the question or the field that changed, never the value; correcting one's own answers before the session ends is no entry | the log has other readers and another retention than the research data, and an add-on saves every few seconds | what stood there before is only in a backup |
| Two notes on the same session are put together for the reader instead of the last one winning | two computers in the lab, one session | one more click when it happens |
| A session counts as finished only when the server has stored it. If the server refuses for good, the last page still says "finished", because trying again would not help | the last page must not say "finished" while the network is gone | one more click after a lost connection |
| A session that ran under the wrong identifier goes to the right subject from the menu of its row, or two subjects swap theirs. The session keeps its number and everything in it, only the subject changes | it happens in every lab. Renaming identifiers helped only subjects without other sessions; typing the answers in again lost pulse, markers and the condition of the stimuli without a word | file names and exports saved before keep the old identifier; whoever may edit sessions can do it, so the audit log names both subjects |
| It goes to another group only when that group has the same appointment | otherwise answers would belong to an appointment the subject never has, and no table would show them | the group of the subject has to be put right first |
| A window that still shows the former subject asks before it stores the next answer; a running presentation or recording does not ask | the next person could answer into the session of somebody else, while markers refused in the middle of a measurement would be lost | a page *Presentation* or *Devices & recording* that is already open names the old identifier until it is loaded again |
| Who may edit sessions may also discard one that is still empty | the same right already allows starting a session over, with all its answers; a session started by mistake would otherwise wait for somebody with more rights | "edit" can take a row away, so the server checks under a lock that nothing at all belongs to it |
| The last page of a session offers the next subject with the same appointment, by identifier only | the most frequent way after a session; a participant may still sit in front of the screen and must not read a name | the page loads the lists of the study once more |
| What a running session still needs cannot be deleted: question, form, upload component, playlist, marker group. *Finish* lets go of everything except an upload component whose file is missing | the session showed the deleted question, took the answer and dropped it without a word; after *Finish* a missing file may still be handed in | tidying up waits until the open sessions are finished, deleted or started over; an answer added after *Finish* to a question deleted meanwhile is refused with a message, a form deleted meanwhile is no longer shown; the search takes a quarter to half a second with 2400 sessions |
| Devices are required by the plan of the day the session started, and only while the same row is still in the plan | a watch planned for the next subjects opened every finished session of the appointment again and took it out of the export | whoever adds a device for an open session is not reminded of it there |
| In export, report and evaluation the pages of the appointment get the name of their form first, additional data with the same form always "(2)" | which answer stood in which column depended on what was entered first, and a restart turned it around for one session | columns of older exports can have the other name where a form was used both ways |
| Whoever changes an appointment, a page or a form is told how many sessions keep the old state | otherwise it looks as if the change had not worked | one line more on these pages |
| A page is printed with the browser (Ctrl+P): the frame of the app leaves menu, help and notices off the paper and prints in light colours | every page prints whole, nobody has to look for a second way | charts in the dark theme keep their pale axes: they are pictures |
| Decimals on the screen follow the language of the app; files and the marker log keep one fixed form | the report said 7,5 and the evaluation 7.50; programs that read the files must not depend on the language of whoever saved them | a number copied from the German page has a comma |
| The questionnaire for at home waits 100 ms before it reads or writes the storage of the browser | for a page opened as a file, Chromium sometimes hands out an empty storage in the first milliseconds and drops everything written to it: about 3 of 100 drafts were lost, none in 1300 tries with the wait | files made before 27 December 2026 still have the error and have to be made again |
| Computer and screen are kept awake while a presentation, a recording, a film, a sound or an add-on runs, in subject mode alone they are not. The web app uses the wake lock of the browser, the engine asks Windows during a recording of LabRecorder | Windows switches off after a few minutes without input, and the markers of pictures nobody saw went on | a forgotten recording keeps a laptop awake; closing the lid, the power button and tablets over http stay out of reach |
| The engine writes down which recording is running instead of sending "stop" before every start, and forgets it when it starts without LabRecorder, after the computer was off or when no program holds the file open any more | after a crash the file still goes into its session; a "stop" could end the recording of somebody else, and versions of LabRecorder treat it differently | a recording started by hand in LabRecorder stays unknown to the app; after a power failure the file has to be taken over by hand |
| Deleted data is really gone from the database file (`secure_delete`) and from every new backup (`VACUUM` of the copy, no `media/_trash`) | names of refused sign-ups could be read in the file and in the next backup with a text editor | a deleted recording comes back only from the trash of this computer or from an older backup |
| Studies are separate: who works in a study only through a study role sees nothing of the others, not even their names. A global role still opens all studies. Templates (appointments, pages, components, forms, stimuli, media) stay common | recordings and answers are health data, and a helper of study B is not in the team of study A; whoever got a global role was meant to see everything | such an account cannot take over a subject from another study; evaluating only one study needs a global role with *own only* |
| The trash empties itself 90 days after the deletion (a setting: 30 to 3650 days, 0 = never) | a deleted EEG must be gone some day without a command line | a wrong deletion can be taken back for 90 days only |
| The days in the trash count only while the clock is plausible: after 30 days without any use, or when the clock goes back, the period starts anew (`trash_counts_from`, also the day of the update) | with a wrong clock a file deleted today would look a year old | after a long break the trash stays longer than the period says |
| Recordings lie unpacked in a backup | packing an EEG saves a tenth to a fifth and takes more than ten times as long, and it happens while the app starts | larger backups |
| A restore is never cut off by closing the window; one that did not get to its end is taken back at the next start | stopping it between two renames would leave old media beside a new database | the restore has to be ordered once more |
| Closing the window logs out only if the lab switches it on | on a computer of one person it would only be one more login a day; on a shared one it matters | in an ordinary browser it works only when all its windows are closed |
| Leaving subject mode opens the first open page of the same session for the team; the list only when nothing is open | a presentation is started by the team in the middle of a session, and the way over the list led back into subject mode | pages for the team may appear while the subject still sits there; who only wants the computer back clicks *Pause* |
| "New" on the page of the sessions takes a person who exists already into the study | the old message asked for another identifier, and the same person ended up in the database twice | a typing error can name the wrong person, so the name is shown first |
| Before the automatic logout only a questionnaire is saved, and only when every required question is answered; once a minute before and once right before. Answers another window has stored meanwhile stay, and so does a page that was finished when the session was opened | half a page would look like an answer nobody gave; the minute protects a window whose neighbour logs out first; a forgotten window or phone holds the older answers; whoever only reads a finished session must not change it by accident | optional questions somebody had not reached yet stay empty, the session goes on after that page |
| A value of a watch older than ten minutes is rejected instead of getting the time of its arrival | hundreds of old values on one moment would count for the section in which the watch came back | a longer gap of the watch stays a gap in the file |
| A marker is no longer "ok" while a recording of the engine runs and nobody receives the marker stream | sent is not recorded, and after the measurement it is too late | another program that listens hides the loss |
| A test for different people is still calculated when the same people are in several groups, with a notice that names the right way | the names of the subjects are the only hint at the design of the study, and one person in both groups can be a typing error | whoever overlooks the notice reports the wrong p |
| A watch that sends is ticked by itself where the appointment plans a device without EEG, until somebody decides on that computer; everywhere else the check has a line as long as it sends and nothing records it | a planned chest belt sent for a whole session and nothing recorded it; a line that is always there is not read | a planned watch that stays silent is not noticed: the app knows of a device only whether it is an EEG |
| Two devices with the same signal lead to a warning, their values are not separated | a recording belongs to one person, and nobody knows which watch is the right one | what arrived until the second watch was switched off stays mixed |
| The reminder about backups starts with the first study | right after the installation there is nothing to lose, and the warning stood above the button that leads on | whoever only builds questionnaires at first is reminded later |
| Python cleans up its memory as often as it wants to | cleaning up less often was measured: a third faster with 2400 sessions, but 400 to 500 MB more memory | large studies wait a little longer |
| The same few lines may stand in backend, engine and tools (free disk space, comparing versions) | they are installed and updated separately and must not import each other | a change there has to be made in two or three places |
| Long descriptions of modules and tables in files of their own (`modules.md`, `datamodel.md`) | the design notes stay short, the details can be looked up | two more files to keep up to date |
| One program checks the code of the web app (ESLint) | two programs share the rules, and a gap between them goes unnoticed | ESLint is slower than others, which does not matter at this size |
| Only files that the program or the people who work on it need | whoever opens the project sees only what matters | an AI assistant has to be pointed to the developer guide |
| AGPL-3.0-or-later | every further development, also as a web service, stays free | nobody may build a closed product on it |
| Releases on GitHub with a web, an offline and a developer setup | one small download for labs with internet, USB for the others | the release has to be built per version |

## 7. Configuration

All settings have defaults for a single laptop; override them with environment variables. The backend also reads
`backend/.env` (template: `backend/.env.example`; not committed) and, in an installed copy, `.env` in the data folder. A real
environment variable wins over both files. The default folders below lie in the project folder, in an installed copy in its data folder.

| Variable | Where | Default | Meaning |
|---|---|---|---|
| `TRIGGER_UDP_HOST` / `TRIGGER_UDP_PORT` | engine | `127.0.0.1` / `1000` | Where trigger values are sent via UDP as long as no target was saved in the app (presentation, *Change target*) |
| `TRIGGER_LOG_DIR` | engine | `engine/logs` | Folder for the trigger CSV logs |
| `ENGINE_ALLOWED_ORIGINS` | engine | `http://localhost:5173`, `:8000` (also `127.0.0.1`) | Web pages allowed to talk to the engine; in lab network mode the addresses of this computer are added automatically (`engine/access.py`) |
| `ENGINE_ALLOW_REMOTE_TRIGGERS` | engine | `0` | `1` = accept trigger connections from other computers (not needed for the status pages on tablets) |
| `ENGINE_HOST` / `ENGINE_PORT` | engine | `0.0.0.0` / `8001` | Engine address (0.0.0.0 so a watch can reach the engine). Another port needs `VITE_ENGINE_URL` too |
| `TRIGGER_LSL` | engine | `1` | `0` = do not push triggers into the LSL marker stream |
| `ENGINE_LSL` | engine | `1` | `0` = do not load pylsl at all (engine without LSL) |
| `ENGINE_LSL_SETTINGS` / `ENGINE_LSL_CFG` | engine | `engine/lsl_settings.json` / `engine/lsl_api.cfg` | Files of the LSL settings |
| `LSL_RECORDING_DIR` | engine | `lsl_recordings` | Default folder LabRecorder writes to (the page *Devices & recording* can override it) |
| `EEG_LSL_INCOMING_DIR` | backend | `lsl_recordings` | Folder the import reads XDF files from (same folder as above) |
| `LABRECORDER_EXE` | engine, `start.bat lsl` | `tools\LabRecorder\LabRecorder.exe` | Where LabRecorder is installed (`ENGINE_LABRECORDER` for the engine alone) |
| `ENGINE_RELOAD` | engine | `0` | `1` = restart the engine when its code changes (development only: a restart cuts the trigger connection) |
| `VITE_API_URL` / `VITE_ENGINE_URL` | frontend `.env` | API: unset (Vite proxy), engine: `http://localhost:8001/` | Only set the API URL if Django runs elsewhere |
| `DJANGO_SECRET_KEY` | backend | own random key per installation in `backend/.secret_key` | Only set it to use a key of your own |
| `DJANGO_DEBUG` | backend | on for the development servers, off for `serve.py` (`start.bat lan`) | Debug pages with details of errors; never on in a network |
| `DJANGO_ALLOWED_HOSTS` | backend | `localhost,127.0.0.1` | Host names the backend answers to (needed when `DJANGO_DEBUG=0`) |
| `EEG_EMAIL_MODE` | backend | `file` | `off` / `file` (.eml files in `outbox/`) / `console` / `smtp` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL` | backend | `localhost`, `587`, -, -, `1`, `0` | Mail server for `EEG_EMAIL_MODE=smtp` |
| `DEFAULT_FROM_EMAIL` / `EEG_EMAIL_DIR` | backend | `EEG Framework <noreply@localhost>` / `outbox` | Sender and folder of the .eml files |
| `EEG_APP_URL` | backend | `EEG_PUBLIC_URL`, else the network address in lab network mode, else `localhost` (port 8000 with `serve.py`, 5173 with the development servers) | Address in e-mails and on access sheets |
| `EEG_DEFAULT_LANGUAGE` | backend | login page: language of the browser, new accounts: German | `de` or `en` for the login page and new accounts |
| `EEG_LAN` | backend + frontend | `0` | `1` = lab network mode (set by `start.bat lan`) |
| `EEG_PORT` | `serve.py` | `8000` | Port of the stable server |
| `EEG_BACKUP_DIR` | backend | `backups` | Folder of the backups (scripts\backup.bat, automatic backup, scripts\restore.bat) |
| `EEG_PYTHON_DIR` | backend | `python-paket` | Folder of the optional Python package for add-ons (`services/addons/python_pack.py`) |
| `EEG_LOG_DIR` | backend | `backend/logs` | Error log `backend.log` (2 MB, 3 old files kept) |
| `EEG_ANALYSIS_CACHE_DIR` | backend | `cache/analysis` | Folder of computed results, `off` = no cache (`services/analysis/analysis_cache.py`) |
| `EEG_DATA_DIR` | backend, tools | installed copy: `installation.json`; project folder: not set | One folder for database, media, backups, logs and settings instead of the single ones |
| `EEG_DB_PATH` / `EEG_MEDIA_ROOT` | backend | `backend/db.sqlite3` / `media` | Other database / media folder (used by the click tests) |
| `EEG_FRONTEND_DIST` | backend | `frontend/dist` | Built frontend served by `serve.py` |
| `EEG_DB_HOST`, `EEG_DB_PORT`, `EEG_DB_NAME`, `EEG_DB_USER`, `EEG_DB_PASSWORD`, `EEG_DB_SSLMODE` | backend | - / `5432` / `eeg` / `eeg` / - / `prefer` | PostgreSQL server; wins over `server.json` (written by *Administration → Server & computers*). `EEG_DB_PATH` wins over both |
| `EEG_SERVER_MEDIA_ROOT` | backend | - | Shared folder for uploaded files, used with `EEG_DB_HOST` |
| `EEG_PARTICIPANT_PORT` | `serve.py` | `8002` | Port of the entrance for participants (switched on under *Administration → Settings*) |
| `EEG_PUBLIC_URL` | backend | - | Address of a web server with https in front; used for invitations, e-mails, CSRF |
| `EEG_PROXY_ADDRESSES` | backend | - | Addresses or networks of that web server; forwarded headers count only from there |
| `EEG_SSO_HEADER`, `EEG_SSO_LABEL`, `EEG_SSO_SECOND_FACTOR` | backend | - / - / `0` | Sign-in with the university account, see [university-login.md](university-login.md) |

## 8. Trigger timing

* The browser sends each trigger over a persistent WebSocket; the engine forwards it via UDP immediately,
  timestamps it (wall clock + monotonic, ns) and writes it to `engine/logs/triggers_<date>.csv`. This CSV is the
  ground truth of what was sent and when.
* The engine acknowledges each trigger; the round-trip time is shown in the log. No confirmation within 1 s → the
  trigger is flagged.
* The page sends the marker first and writes its own log afterwards. With thousands of entries the log takes milliseconds, and
  the marker must not wait for it.
* The log goes to the server every 3 seconds. When the server is gone at the end, the page keeps trying until
  everything is stored (`usePresentationRun.js`).
* A film or sound that does not start within 3 seconds is reported, gets no marker, and *Next stimulus* goes
  on. Files that cannot be loaded lock the start: a run without its stimuli is worth less than a minute of delay.
* A stimulus can have its own trigger code (field *Marker value* of the stimulus, e.g. 11 = happy, 12 = sad). It is sent
  instead of the generic start value, so the EEG file itself shows which condition began; the pre-flight list warns
  if such a code equals another role or hotkey value. Inside a trigger group every value must be unique.
* Stimulus durations are stored with millisecond precision. Audio/video use the media element's own clock and end
  event; image/text start triggers are sent after the frame has been painted, together with the photodiode square
  (if enabled). Use the photodiode to measure the remaining display latency of your setup.
* A picture or text ends on the frame nearest to its duration, counted from the frame its start marker belongs to
  (`followTime`). The next one is drawn after the end marker, so it is on the screen two frames later. Measured with
  100 pictures of 2 s (Chromium, 60 Hz, December 2026): from start marker to end marker 2000 ms (SD 1.4 ms), picture
  on the screen 2033 ms. A run of 100 pictures therefore takes 3.3 s longer than the sum of its durations.
* Everything that has to do with a frame goes through `useStageWindow` (`frame`, `later`, `cancel`), never through
  `requestAnimationFrame` directly: with the participant window the clock is that of the other window.
* Nothing else is redrawn in the frame in which a stimulus appears. The film strip, the sentence in the bar and the
  small view of the participant window follow `progress`, which is set 60 ms after the marker. That saves 9 ms of
  delay with the participant window. Keep it that way when you add something to the page.
* Measured in December 2026 in a container with two cores and a picture drawn by the processor (35 stimuli per run,
  time from the first frame with the stimulus to the marker; compare the rows, do not take the numbers as those of
  your lab):

  | Page | Panels | Mean | Spread (SD) |
  |---|---|---|---|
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
- What scrolls has a position of its own (`.page-container`, `.sidebar-nav`): hidden labels (`sr-only`) are placed absolutely and would
  otherwise make the document higher than the window, and the whole app slides away.
- Colours of the dark theme are only for the screen (`@media screen` in `variables.css`). A frame that scrolls by itself loses its
  limit on paper (`components/tables.css`), otherwise rows are missing without a word.
- One filled button per area shows the main action (`btn-primary`); buttons in rows of a list are
  `btn-secondary btn-sm`. There is no second fill colour for buttons.
- A list wider than the window grows its frame (`table-container`) and the page scrolls sideways; the column with
  the row buttons stays at the right edge (`position: sticky`), so edit and delete are always in reach. The frame
  cannot scroll by itself: the filters of the column heads open below the table and would be cut off.
- Dates are written by `useFormatters()` (`formatDate`, `formatDay`, `formatTime`, from `utils/dates.js`) in the
  language of the app, never by `toLocaleString()` of the browser. The same goes for decimals: `fixedNumber()` and
  `shownNumber()` from `utils/numberText.js`, never `toFixed()` on the screen.
- A file is chosen with `components/ui/FileField.vue`, for the same reason as the dates.
- The button of a list and the title of its dialog name the record ("New study", "Edit study"); the names come from
  `utils/ui/recordNames.js`, not from the view.
- A column that says the same in every row is left out (`utils/studies/creators.js` for the creator).
- Texts the app ships in the database are translated on display as long as nobody changed them
  (`utils/ui/standardTexts.js`, `utils/signals/modalities.js`).
- Pages a participant sees (route `meta.calm`: the running session, *My data → Fill in*) carry no menu and no
  top bar. What only the team needs, group and identifier included, stands in `RunnerMenu.vue`.
- A date or time is typed with `components/ui/DateInput.vue`, never with the date field of the browser: that one
  follows the language of Windows, so a German page can show mm/dd/yyyy. `safety/components.test.js` keeps it that way.
- A number that may have a comma is typed with `components/ui/NumberInput.vue`, never with `type="number"`: in a browser set to
  English that field turns 7,5 into 75. Whole numbers may keep the field of the browser unless somebody could mean a decimal, like seconds
  (`whole`). The same test checks this for fields with decimal steps.
- An answer nobody gave is stored as empty, never as "no" or as the order in which the options happen to stand.
- The buttons of a dialog (`modal-actions`) stick to its lower edge, so *Save* is in reach in long dialogs
  too.
- Less important columns carry `col-extra` and disappear below 1100 px.
- Accessibility: form labels are linked to their fields automatically (`utils/ui/a11yLabels.js`; write `for`/`id`
  yourself where a label belongs to several fields), icon-only buttons need an `aria-label`, search selects work
  with the keyboard (arrow keys, Enter, Escape), *Skip to content* skips the menu.

## 10. Deleting data

Every delete opens the same dialog, which first asks the backend what would happen: what is deleted with it, which entries only lose
their link, what blocks the delete, and how many files are affected (`services/studies/deletion.py`). A view with `kept_for_open_sessions` also
asks which open sessions still need the entry; the practice study, the learning path and the demo study delete their own sessions first and
do not ask. What is protected and what may go: [datamodel.md](datamodel.md#the-three-kinds-of-data).

## 11. Known limitations

* **Subject accounts** can fill in forms, text and media pages; uploads and device setups on subject pages stay
  with the study team. Study roles add rights but cannot take rights away (no "deny").
* **Subjects at home**: questionnaires travel as a file by e-mail. Registering with a QR code and answering on a phone
  work in the lab network. Over the internet they work only with a public address (`EEG_PUBLIC_URL`): the framework is a
  program on the lab computer, not a web service. Media, documents with reading confirmation and add-ons are not part of the file.
* **E-mail**: mails are written in the request (no queue: with `smtp` a slow server delays the click); subjects
  cannot reset a forgotten password themselves (the study team resets it). Lab network mode has no HTTPS.
* **Heart-rate hub**: the live values can be recorded into a session (laptop clock, precise to about 10 to 100 ms).
  For exact synchronisation use the LSL workflow (smartwatch bridge + LabRecorder).
* **LSL**: the app shows an overview of the values (zoom for details), segment means and EEG band power (no filter,
  no artefact rejection, at most about 3 hours per stream at 250 Hz); real analyses (filtering, epochs, ERPs) are
  done outside the app with the exported script / BIDS dataset and pyxdf, MNE-Python or EEGLAB. The signal quality
  in the live view is a rough estimate, not an impedance measurement. The BIDS export sets the power line frequency
  to 50 Hz and leaves the EEG reference `n/a`. Without *Pairing code* the smartwatch bridge accepts values from
  any device in the network while it runs. A change of the LSL mode needs a restart of engine and LabRecorder
  (liblsl reads its configuration once).
* **Files of other devices**: CSV, BDF and EDF have no LSL clock. Markers and pulse of the app therefore match them
  only as exactly as the markers in the file allow. The BDF reader was checked with made-up files, not yet with a
  file of a real Unicorn.
* **Conditions of questions** apply wherever a form is filled in: session, questionnaire for at home, device setup
  and additional data. They do not apply when answers are imported from a table.
* **Sessions made with the first release (1.0.0)** with the same questionnaire on two pages hold only one answer, the last one that was saved. It is
  shown at the first place, and the second place counts as open.
* **Scales with a 0** showed the 0 as chosen before anybody had answered, until 27 December 2026, and a click on it was not stored. In
  sessions from before, an empty answer to such a question can mean 0. On a phone this also concerned tables of scales.
* **Documents**: PDFs are shown inside the runner by the browser's own viewer; other formats (Word ...) only as
  download. A reading confirmation cannot be withdrawn in the app (it documents that the information was shown).
* **Add-ons** run in a sandboxed frame without network (no libraries from the internet, no browser storage, no
  dialogs); at most 300 KB of code and 15 MB of images/sounds. Peer connections (WebRTC) are the one way out Chrome and
  Edge cannot forbid: they are removed from the frame and the check warns about them, but code written on purpose could
  get them back in a frame of its own. Add-ons in a worker have none. A faulty add-on cannot reach any data, but an
  endless loop can freeze the page: in Chrome and Edge the frame runs in the same process as the app, so the
  watchdog ("does not respond") cannot step in there. The check warns about `while(true)`, `for(;;)` and busy
  waiting. Test new add-ons in the test run first, and reload the runner if it happens (the session resumes).
  Results are stored as answers of the add-on's own form; changing an output's type adds a new question (old
  answers stay).
* **Add-ons of the analysis builder** run in a worker, so an endless loop does not freeze the page and *Cancel*
  always works. Only an add-on that touches `document` still runs in a frame of its own on the main thread. Limits:
  40 million values per recording, 500 recordings, 5 minutes per recording, 30 s for a block (Python 3 minutes).
  Python in the browser has no threads and about 2 to 4 GB of memory at most. Results of an add-on are as good as
  its method: the app checks the sums only against the example recording.
* **Import and evaluation**: CSV and Excel .xlsx (not the old .xls, no password-protected files; only the first
  visible worksheet); no import of a whole database of another installation (use the backup for that; it replaces
  the data, two filled databases cannot be merged). The evaluation is descriptive (no tests, no plots); the state
  of the sessions is computed on every call of the session list, which takes a few seconds with thousands of
  sessions.
* **Analysis builder**: the ANOVA has no post-hoc comparisons, Kendall's tau is worked out up to 2000 rows,
  disturbances are left out in the data source of the builder only (not in a join, not on the page *Study evaluation*). **Ready-made tasks**: their markers are made in the browser (screen and sound delay are not measured, which is
  fine for sections but not for ERPs to the millisecond); the keys for disturbances work in the stimulus
  presentation, not while an add-on runs; "taking turns" is a rotation by the session number, not a Williams
  design. **Ready-made add-ons** keep the language they were added in. The other version is offered again after the add-on or
  the component was deleted.
* **Multi-modal synchronisation**: see [`docs/biomarker-sync-design.md`](biomarker-sync-design.md).
* **Tours** explain the app on the pages themselves; they need the elements they point at. When a page changes, a
  step is shown in the middle with a note instead of failing. The practice study is personal (other accounts do not
  see it, administrators do). The click tests start their own server; they need `npm install` and the test browser
  once.
* **Hands-on tours** create real entries; they wait for "dialog open" and "saved", not for the content typed.
  *Clean up the learning path* removes only entries with the suggested prefix that the account created itself. LabRecorder
  is started by the app only on this computer; on another computer it is started there.
* **Several lab computers**: no work without the server (nothing is kept on the lab computer meanwhile, except the
  markers and pulse values of a running presentation). JSON fields come back from PostgreSQL with their keys in
  another order; nothing in the app depends on it. The connection is only encrypted when the server has a
  certificate. A restore to the server that still runs is not noticed by a second start on the same computer: what is
  entered meanwhile is replaced.
* **Stable server**: plain HTTP like the development servers; one server process (waitress, 12 threads, 4 more for the
  entrance of participants) is plenty for a lab, but not meant for the internet. From outside only behind a web server
  with https ([university-login.md](university-login.md)).
* **Access**: the TOTP secret of the second factor lies readable in the database, as with every TOTP server: it has
  to be calculated with. A backup therefore holds it too. A phone whose clock is off by more than 30 seconds gets
  no valid code. The lab network is told apart by addresses only; whoever is in the lab network counts as being in
  the lab.
