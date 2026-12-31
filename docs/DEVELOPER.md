# Developer guide

How to get the project folder running, test it, change it and publish a release. If you only want to use the program, take the
installer instead ([INSTALLATION.md](INSTALLATION.md)).

| You want to | Start here |
|---|---|
| find the code of a topic | [DESIGN.md, "Where a file lives"](DESIGN.md#where-a-file-lives) and the [words of the code](DESIGN.md#words-of-the-code-and-words-of-the-app) |
| know why something is built the way it is | [DESIGN.md](DESIGN.md), for a single file its section in [modules.md](modules.md) |
| change a table | [datamodel.md](datamodel.md), section *Migrations* |
| fix a bug | [section 8](#8-project-rules), "Fixing a bug" |
| add a question type | [modules.md](modules.md), section `questionTypes.js`: every place that has to know it |
| add a kind of component | [modules.md](modules.md), sections `RunnerBlock.vue` and `componentKinds.js` |
| connect a device | [biomarker-adapter.md](biomarker-adapter.md) |
| write an add-on | [addons.md](addons.md) |
| build a release | [section 6](#6-release) |

## 1. The parts

| Part | Folder | Technique | Port | Job |
|---|---|---|---|---|
| Backend | `backend/` | Django, Django REST framework, SQLite or PostgreSQL | 8000 | data, rights, reports, exports, backups |
| Engine | `engine/` | FastAPI, uvicorn | 8001 | markers, LSL, LabRecorder, devices, live view |
| Web app | `frontend/` | Vue 3, vue-i18n, Chart.js, Vite | 5173 | the user interface |
| Tools | `tools/` | Python standard library | 8010 to 8039 | start window, setup, tests, help package, setup files |

An installed copy and the lab network mode have no port 5173: the backend serves the built web app (`backend/serve.py`).

## 2. Set up

You need Windows 10 or 11, Python 3.12 or newer and Node.js 20.19+ or 22.12+. Git is optional.

**Without a project folder:** run `EEG-Framework-Dev-Installer.exe` from the
[release page](https://github.com/JulianVulpius/eeg-framework/releases/latest). It installs Git, Python and Node.js
with winget where they are missing, clones the repository and opens the setup window. Its log:
`%LOCALAPPDATA%\EEG Framework Development\setup.log`.

**With a project folder:** double-click `setup.bat`. A window shows every step with its state:

1. checks Python and Node.js and offers to install a missing one with winget,
2. creates the Python environments of backend and engine and installs their packages,
3. creates or updates the database,
4. installs the packages of the web app,
5. installs the test browser of the click tests (about 150 MB, the app works without it),
6. puts the icon **EEG Framework** on the desktop. If an installed copy already owns that name, the icon is
   called **EEG Framework (project folder)**.

Steps that are already done are skipped, so a second run takes seconds. Run `setup.bat` again after every
`git pull`. `setup.bat check` only checks and changes nothing. `setup.bat no-icons` leaves out the desktop
icon. The log of the last run: `test-results\setup.log`.

By hand, in cmd (not PowerShell):

```bat
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe manage.py migrate
cd ..\engine
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\frontend
npm install
```

Always call `venv\Scripts\python.exe -m pip`, never `pip.exe` or `activate`: both stop working when the project
folder is moved or renamed.

## 3. Start

| Start | What happens |
|---|---|
| Desktop icon **EEG Framework** | The app opens in a window of its own (Edge or Chrome in app mode). A start page shows the steps. Closing the window stops everything. Logs: `logs\`. |
| `start.bat` | Three console windows with the live output of backend, engine and web app. The browser opens http://localhost:5173. Code changes reload. |
| `start.bat lan` | Lab network mode for tablets: builds the web app when its files changed and serves it on port 8000. The window shows the address for other devices. Only in a trusted network (plain HTTP). |
| `start.bat lan dev` | Lab network mode with the development servers (address `:5173`). |
| `start.bat lsl` | Like `start.bat`, and starts LabRecorder. |
| `start.bat kiosk` or `scripts\kiosk.bat` | Opens the app full screen for the subject. Close with Alt+F4. |
| `tools\launch.bat` | One console window starts everything and opens the default browser. Used when neither Edge nor Chrome is installed. |

Check the engine: http://localhost:8001/health shows `"status": "ok"`.

The first start asks for the first administrator. Locked out: in `backend` run
`venv\Scripts\python.exe manage.py create_admin`.

**Settings** are environment variables with defaults for one laptop. The backend also reads `backend\.env`
(template: `backend\.env.example`), the web app `frontend\.env` (template: `frontend\.env.example`). All variables:
[DESIGN.md, section 7](DESIGN.md#7-configuration). The most used:

| Variable | Default | Meaning |
|---|---|---|
| `TRIGGER_UDP_HOST`, `TRIGGER_UDP_PORT` | `127.0.0.1`, `1000` | where the engine sends every marker by UDP until the target is set in the app |
| `EEG_DB_HOST`, `EEG_DB_PORT`, `EEG_DB_NAME`, `EEG_DB_USER`, `EEG_DB_PASSWORD` | not set | PostgreSQL server instead of the database file, see below |
| `EEG_EMAIL_MODE` | `file` | `off`, `file` (.eml files in `outbox\`), `console` or `smtp` |
| `EEG_APP_URL` | address of this computer | address in e-mails and on access sheets |

**Database:** one computer uses SQLite (`backend\db.sqlite3`), several computers share a PostgreSQL server. Users switch
in the app (*Administration → Server & computers*); the choice is stored in `server.json` next to the database file. The
variables above override it. `EEG_DB_PATH` always means SQLite. Why both exist:
[DESIGN.md, section 6](DESIGN.md#6-decisions).

## 4. Recording

**Unicorn Recorder (UDP):** the engine sends every marker to `127.0.0.1`, port `1000`; the presentation page changes
the target and sends a test marker. Switch on the network marker input of the recording software on that port. Every marker is
also written to `engine\logs\triggers_<date>.csv`. Do not keep that file open in Excel during a recording: Excel locks it and the
log line is lost.

**LSL:** EEG, watch and markers land in one XDF file with one time base.

1. `pylsl` comes with the engine packages. Without it the engine runs with LSL switched off.
2. LabRecorder: unzip the [release](https://github.com/labstreaminglayer/App-LabRecorder/releases) to `tools\LabRecorder\`. The
   app starts it itself (*Devices & recording* or the presentation page).
3. Unicorn LSL is part of the g.tec Unicorn Suite. Only one program can use the Unicorn at a time: Unicorn LSL or
   the Unicorn Recorder.
4. Heart rate over Bluetooth needs `bleak`: in `engine` run `venv\Scripts\python.exe -m pip install bleak`.
5. Devices on other computers: run `scripts\firewall_lsl.bat` as administrator on each one and set the network to
   *Private* in Windows.

Without hardware: start the source *Test signal* on the page *Devices & recording*, or make a synthetic file with
`venv\Scripts\python.exe manage.py make_test_xdf` in `backend`. What a watch app has to send:
[biomarker-adapter.md, section 5](biomarker-adapter.md#5-case-b-what-an-app-sends).

## 5. Tests

Double-click `test.bat` and choose a suite, or open the test page in the app: *Administration → Test centre*.

| Command | Checks | Takes |
|---|---|---|
| `test.bat quick` | project checks, safety net of backend and web app | 1 to 2 min |
| `test.bat backend` | all server tests | 1 to 2 min |
| `test.bat frontend` | logic, texts, components, build, code style | 2 to 3 min |
| `test.bat clicks` | a real browser clicks through the app | 5 to 10 min |
| `test.bat engine` | markers, LSL, sources (simulated) | 1 min |
| `test.bat all` | all of the above | 10 to 15 min |
| `test.bat self-test` | builds typical errors into a copy and checks that the tests find them | 30 min |

Run the quick test after every change and everything before a release. Red means: read the summary, it names
file, line and what to do. Logs: `test-results\`. `test.bat hook` runs the project checks before every commit.
On GitHub, every pull request to `main`, and every push while it is open, runs everything on Windows and the server tests on
PostgreSQL. A push to `dev` alone runs nothing. What each suite checks and how `main` is locked until both runs are green:
[TESTS.md](TESTS.md).

The tests use databases and folders of their own. Your data is not touched.

**With PostgreSQL:** the server tests also run against a PostgreSQL server; the tests of the server mode that need one
are skipped otherwise. The user has to be allowed to create databases (the tests use `test_<name>`):

```bat
set EEG_DB_HOST=127.0.0.1
set EEG_DB_USER=postgres
set EEG_DB_PASSWORD=...
venv\Scripts\python.exe manage.py test --no-input
```

## 6. Release

1. Raise the number in `VERSION` (three numbers, e.g. `1.0.1`), number and date in `CITATION.cff`, and the number in the
   reference at the end of `README.md` and `README.de.md`. An update backs up the database only when the number in `VERSION`
   is higher, and an older program refuses the data of a newer one.
2. Run `test.bat all`.
3. Push a tag `v<version>`, e.g. `v1.0.1`. GitHub Actions (`.github/workflows/release.yml`) refuses a tag that differs from
   `VERSION`, builds the setup files on a Windows runner and puts them on the release page.

Locally, `scripts\build_installer.bat release` builds the same files into `build\release` (once before:
`scripts\build_installer.bat tool` downloads Inno Setup, `scripts\build_installer.bat labrecorder` LabRecorder).
The app must be closed. The build installs, starts, updates and removes a trial copy before it hands out the files.
While it does, keep its windows visible: a window hidden behind a full-screen program fails the window check.
Report: `test-results\installer\report.txt`.

| File | For |
|---|---|
| `EEG-Framework-Installer.exe` | small setup that downloads `EEG-Framework-windows-x64.zip` and checks its SHA-256 |
| `EEG-Framework-Offline-Installer.exe` | everything in one file |
| `EEG-Framework-Dev-Installer.exe` | sets up a project folder |
| `EEG-Framework-Installation-Guide.html`, `-Anleitung.html` | the guide "First installation" as a file |
| `SHA256SUMS.txt` | checksums of all files |

Never mark a release as pre-release: the download links of the README point to the latest normal release. The
installer and its zip must come from the same build.

The pictures in `docs\images` (German and English, 1280 × 800) are made from the demo study: `cd frontend`, then
`npm run images` (`frontend\scripts\images\images.spec.js`). Run it again when a pictured page changes. The manual,
the guides and the guide file show pictures from this folder only.

### Your own copy of the project

Another university can develop a fork of its own. The build takes the address from the repository it runs in (`EEG_REPO`), so the small
setup of a fork downloads the packages of the fork. Change by hand: `SOURCE_URL` in `frontend/src/config/project.js` (the link to the
source code in the app, which the AGPL asks for, with its check in `frontend/tests/unit/safety/project.test.js`), `REPO` in
`tools/build_installer.py`, the download links in the READMEs, `docs/INSTALLATION*.md` and `docs/guides/`, and `CITATION.cff`.

A fork with migrations of its own also needs its own `AppId` and `AppName` (`eeg_framework.iss` and `eeg_framework_web.iss` in
`tools/installer`) and its own data folder (`EEG Framework\Daten` in `common.iss` and `uninstall.iss`, `DATA_DIR` in
`tools/build_installer.py`). Otherwise original and fork replace each other on the same computer and open the same database, and
the check of the version compares only the number.

## 7. Maintenance

In `backend`:

```bat
venv\Scripts\python.exe manage.py demo_data                 :: demo study (--reset recreates, --delete removes)
venv\Scripts\python.exe manage.py makemigrations --check    :: must say "No changes detected"
venv\Scripts\python.exe manage.py cleanup_orphans           :: lists leftover files (--delete removes them)
venv\Scripts\python.exe manage.py cleanup_logs --dry-run    :: what the retention rules would delete
venv\Scripts\python.exe manage.py create_admin              :: new administrator or new password
```

**Backup:** `scripts\backup.bat` writes `backups\eeg_backup_<date>.zip` with database, media and recordings
(`--no-media`: database only). `start.bat` makes an automatic backup when the last one is older than set.
`scripts\restore.bat` lists the backups, `scripts\restore.bat <zip>` restores one and keeps the replaced data as
`backend\db_before_restore_<time>.sqlite3` and `media_before_restore_<time>`. In the app: *Administration →
Backups*.

**Server mode:** `venv\Scripts\python.exe manage.py server_check` checks connection, shared folder and version,
`--pending` carries out a change scheduled in the app, `--local` goes back to the database file when the server is lost.

**New package versions:** change the numbers in `backend/requirements.txt`, `engine/requirements.txt` or with `npm
install <package>` in `frontend`, then the same numbers in `THIRD-PARTY-NOTICES.md` (the project checks compare them)
and run all tests. `setup.bat` installs them. Known security holes: `npm audit --omit=dev`, for Python `pip-audit -r
requirements.txt` (a free tool, not part of the project).

**Help package:** `tools\support_package.bat` writes one file with logs and technical details to the desktop, without
database, answers or passwords.

## 8. Project rules

- **Fixing a bug:** write a test in the folder of the topic that is red because of the bug, then fix it, then run `test.bat quick`.
  The log of the server (`backend\logs\backend.log`) also holds the errors of the browser.
- **No comments in code.** The reason goes into the section of the file in [modules.md](modules.md), a
  decision for the whole program into [DESIGN.md](DESIGN.md).
- **Short pieces with speaking names.** The tests refuse lines over 130 characters (Python) or 150 (web app), functions
  over 90 lines (Python) or with more than 20 branches, files over 550 lines (web app) and nested `? :` expressions. Split them into
  small functions whose names say what they do.
- **English is the language of the project:** names of files, commands and code, titles of tests, messages of scripts, logs and the
  documents for developers. German are only the texts of the German app, the German guides (ending `.de`) and example data. A project
  check finds German file names.
- **Every text in two languages:** `frontend/src/locales/de.json` and `en.json` carry the same keys.
- **Plain words for users.** No database words in the German interface (Metadaten, Event, Session). One word per
  thing, the same in app, guides and manual. German addresses the reader with *Sie*. Compounds are one word
  (*Analysebaukasten*), a hyphen stays after abbreviations and names (*EEG-Gerät*).
- **Singular and plural have their own form** in the locale files ("1 Datei | {n} Dateien"), never "Datei(en)".
- **No history in user texts.** Guides and manuals describe the program as it is, without version notes.
- **Rights are checked in the backend** (`backend/eeg_api/permissions.py`) and configurable per role. Nothing is hard-coded
  to administrators.
- **Research data stays true.** A session keeps a snapshot of what the subject saw, so changing a template never changes
  a finished session. The files of deleted recordings go to the trash, and the audit log names who deleted, imported, exported or later
  changed data.
- **The keyboard is enough.** Every function works without a mouse and without drag and drop.
- **Nothing that costs money:** every dependency, service and tool is free.
- **Research data and keys never go into git.** `.gitignore` covers media, recordings, backups, databases, keys and
  logs.
- **Names of files and folders** made from typed text go through `backend/eeg_api/file_names.py` (Windows reserves some
  names and cuts others).
- **A page that loads data for a choice** checks with `latestOnly()` (`frontend/src/utils/latest.js`) whether an answer
  still belongs to the current choice.
- **Symbols are drawn** (`frontend/src/utils/ui/icons.js`), no emoji and no characters as symbols in code.
- **Files:** batch, PowerShell and Inno Setup files use CRLF, all others LF, on every computer (`.gitattributes`). Everything
  is UTF-8 without BOM, only PowerShell and Inno Setup files need the BOM: they read umlauts only then.
- **No en or em dashes in texts.** Use a full stop, a comma or a colon, and write ranges with words ("1 to 10").
- **Guides and manuals come in pairs.** German and English files have the same headings in the same order. The
  headings of the manuals are jump targets of F1 (`frontend/src/config/helpTopics.js`).

## 9. When something does not work

| Problem | Fix |
|---|---|
| `python` or `npm` "is not recognized" | Not installed or not on PATH. Install it (Python: tick *Add to PATH*) and open a new terminal. |
| Port in use (8000, 8001, 5173) | An old window still runs: close it, or end the `python` or `node` process in the Task Manager. |
| "no such column" or "no such table" | The database is not migrated: `venv\Scripts\python.exe manage.py migrate` in `backend`. `start.bat` does this at every start. |
| "Fatal error in launcher" when installing packages | The project folder was moved after the environment was created. Use `venv\Scripts\python.exe -m pip install -r requirements.txt`. |
| The desktop icon is missing or starts an old folder | Run `setup.bat` again: it recreates the icon for this folder. |
| The app shows "The server cannot be reached" | The backend window is closed or crashed. Its output and `backend\logs\backend.log` say why. |
| "An unexpected error occurred in the app" | Reload the page. The line `Browser error` in `backend\logs\backend.log` names page and error. |
| Login does not stick | Open http://localhost:5173 (not 127.0.0.1) and leave `VITE_API_URL` unset. |
| Markers are confirmed in the app but missing in the recording | The recording software does not listen on the UDP port (default 1000). |
| A tablet cannot open the app | Start with `start.bat lan`, use the address from the server window, and allow Python for private networks in the Windows firewall. |
| "Bad Request (400)" from another device | Lab network mode is off, or the IP of the computer changed: close all windows and run `start.bat lan` again. |
| A watch cannot reach the engine | Watch and laptop must be in the same network. Allow Python on port 8001 in the Windows firewall. |
| `test.bat`: a step is "SKIPPED" | A prerequisite is missing. The line below names the command that installs it. |
| `test.bat`: "FAILED" | Read the summary. Typical causes: [TESTS.md](TESTS.md), section "When a test is red". |
| `scripts\restore.bat`: "The backend still seems to run" | Close the backend window first. |
