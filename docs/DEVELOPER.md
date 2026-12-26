# Developer guide

How to get the project folder running, test it and publish a release. If you only want to use the program, take the
installer instead ([INSTALLATION.en.md](INSTALLATION.en.md)). Why each part is built the way it is, is in the
[design notes](ENTWICKLUNG.md). The files that need an explanation are described in
[modules.md](modules.md), every table in [datamodel.md](datamodel.md).

## 1. The parts

| Part | Folder | Technique | Port | Job |
|---|---|---|---|---|
| Backend | `backend/` | Django, Django REST framework, SQLite or PostgreSQL | 8000 | data, rights, reports, exports, backups |
| Engine | `engine/` | FastAPI, uvicorn | 8001 | markers, LSL, LabRecorder, devices, live view |
| Web app | `frontend/` | Vue 3, vue-i18n, Chart.js, Vite | 5173 | the user interface |
| Tools | `tools/` | Python standard library | 8010 to 8039 | start window, setup, tests, help package, setup files |

An installed copy has no port 5173: the backend serves the built web app (`backend/serve.py`).

## 2. Set up

You need Windows 10 or 11, Python 3.12 or newer and Node.js 20.19+ or 22.12+. Git is optional.

**Without a project folder:** run `EEG-Framework-Dev-Installer.exe` from the
[release page](https://github.com/JulianVulpius/eeg-framework/releases/latest). It installs Git, Python and Node.js
with winget where they are missing, clones the repository and opens the setup window. Its log:
`%LOCALAPPDATA%\EEG Framework Entwicklung\einrichtung.log`.

**With a project folder:** double-click `setup.bat`. A window shows every step with its state:

1. checks Python and Node.js and offers to install a missing one with winget,
2. creates the Python environments of backend and engine and installs their packages,
3. creates or updates the database,
4. installs the packages of the web app,
5. installs the test browser of the click tests (about 150 MB, the app works without it),
6. puts the symbol **EEG Framework** on the desktop. If an installed copy already owns that name, the symbol is
   called **EEG Framework (Projektordner)**.

Steps that are already done are skipped, so a second run takes seconds. Run `setup.bat` again after every
`git pull`. `setup.bat pruefen` only checks and changes nothing. `setup.bat ohne-symbole` leaves out the desktop
symbol. The log of the last run: `test-results\einrichtung.log`.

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
| Desktop symbol **EEG Framework** | The app opens in a window of its own (Edge or Chrome in app mode). A start page shows the steps. Closing the window stops everything. Logs: `logs\`. |
| `start.bat` | Three console windows with the live output of backend, engine and web app. The browser opens http://localhost:5173. Code changes reload. |
| `start.bat lan` | Lab network mode for tablets: builds the web app when its files changed and serves it on port 8000. The window shows the address for other devices. Only in a trusted network (plain HTTP). |
| `start.bat lan dev` | Lab network mode with the development servers (address `:5173`). |
| `start.bat lsl` | Like `start.bat`, and starts LabRecorder. |
| `start.bat kiosk` or `kiosk.bat` | Opens the app full screen for the subject. Close with Alt+F4. |
| `tools\starten.bat` | One console window starts everything and opens the default browser. Used when neither Edge nor Chrome is installed. |

Check the engine: http://localhost:8001/health shows `"status": "ok"`.

The first start asks for the first administrator. Locked out: in `backend` run
`venv\Scripts\python.exe manage.py create_admin`.

**Settings** are environment variables with defaults for one laptop. The backend also reads `backend\.env`
(template: `backend\.env.example`), the web app `frontend\.env` (template: `frontend\.env.example`). All variables:
[ENTWICKLUNG.md, section 7](ENTWICKLUNG.md#7-configuration). The most used:

| Variable | Default | Meaning |
|---|---|---|
| `TRIGGER_UDP_HOST`, `TRIGGER_UDP_PORT` | `127.0.0.1`, `1000` | where the engine sends every marker by UDP until the target is set in the app |
| `EEG_DB_HOST`, `EEG_DB_PORT`, `EEG_DB_NAME`, `EEG_DB_USER`, `EEG_DB_PASSWORD` | not set | PostgreSQL server instead of the database file, see below |
| `EEG_EMAIL_MODE` | `file` | `off`, `file` (.eml files in `outbox\`), `console` or `smtp` |
| `EEG_DEFAULT_LANGUAGE` | language of the browser | `de` or `en` for the login page and new accounts |
| `EEG_APP_URL` | address of this computer | address in e-mails and on access sheets |

**Database:** one computer uses SQLite (`backend\db.sqlite3`), several computers share a PostgreSQL server. Users switch
in the app (*Verwaltung → Server & Rechner*); the choice is stored in `server.json` next to the database file. The
variables above override it. `EEG_DB_PATH` always means SQLite. Why both exist:
[ENTWICKLUNG.md, section 6](ENTWICKLUNG.md#6-decisions).

## 4. Recording

**Unicorn Recorder (UDP):** the engine sends every marker to `127.0.0.1`, port `1000`; the presentation page changes
the target and sends a test marker. Switch on the network marker input of the recording software on that port. Every marker is also written to
`engine\logs\triggers_<date>.csv`. Do not keep that file open in Excel during a recording: Excel locks it and the
log line is lost.

**LSL:** EEG, watch and markers land in one XDF file with one time base.

1. `pylsl` comes with the engine packages. Without it the engine runs with LSL switched off.
2. LabRecorder: `tools\installer_bauen.bat labrecorder` downloads version 1.18.0 into `build\werkzeug`. A copy
   unzipped by hand to `tools\LabRecorder\` comes first. The app starts LabRecorder itself (*Geräte & Aufnahme* or the
   presentation page).
3. Unicorn LSL is part of the g.tec Unicorn Suite. Only one program can use the Unicorn at a time: Unicorn LSL or
   the Unicorn Recorder.
4. Heart rate over Bluetooth needs `bleak`: in `engine` run `venv\Scripts\python.exe -m pip install bleak`.
5. Devices on other computers: run `firewall_lsl.bat` as administrator on each one and set the network to
   *Private* in Windows.

Without hardware: start the source *Testsignal* on the page *Geräte & Aufnahme*, or make a synthetic file with
`venv\Scripts\python.exe manage.py make_test_xdf` in `backend`. How to connect a new device and
what a watch app has to send: [biomarker-adapter.md](biomarker-adapter.md) (German).

## 5. Tests

Double-click `test.bat` and choose a suite, or open the test page in the app: *Verwaltung → Testzentrum*.

| Command | Checks | Takes |
|---|---|---|
| `test.bat schnell` | project checks, safety net of backend and web app | 1 to 2 min |
| `test.bat backend` | all server tests | 3 to 5 min |
| `test.bat frontend` | logic, texts, components, build, code style | 2 to 3 min |
| `test.bat klick` | a real browser clicks through the app | 5 to 10 min |
| `test.bat engine` | markers, LSL, sources (simulated) | 1 min |
| `test.bat alles` | all of the above | 15 to 20 min |
| `test.bat selbsttest` | builds typical errors into a copy and checks that the tests find them | 40 min |

Run the quick test after every change and everything before a release. Red means: read the summary, it names
file, line and what to do. Logs: `test-results\`. `test.bat hook` runs the project checks before every commit.
What each suite checks: [TESTS.md](TESTS.md) (German).

The tests use their own database (`frontend\e2e\.data`). Your data is not touched.

**With PostgreSQL:** the server tests also run against a PostgreSQL server; the tests of the server mode that need one
are skipped otherwise. The user has to be allowed to create databases (the tests use `test_<name>`):

```bat
set EEG_DB_HOST=127.0.0.1
set EEG_DB_USER=postgres
set EEG_DB_PASSWORD=...
venv\Scripts\python.exe manage.py test --no-input
```

## 6. Release

1. Raise the number in `VERSION` (three numbers, e.g. `1.0.1`) and in `CITATION.cff`.
2. Run `test.bat alles`.
3. Push a tag `v<version>`, e.g. `v1.0.1`. GitHub Actions (`.github/workflows/release.yml`) builds the setup files
   on a Windows runner and puts them on the release page.

Locally, `installer_bauen.bat release` builds the same files into `build\release` (once before:
`tools\installer_bauen.bat werkzeug` downloads Inno Setup, `tools\installer_bauen.bat labrecorder` LabRecorder).
The app must be closed. The build installs, starts, updates and removes a trial copy before it hands out the files.
While it does, keep its windows visible: a window hidden behind a full-screen program fails the window check.
Report: `test-results\installer\bericht.txt`.

| File | For |
|---|---|
| `EEG-Framework-Installer.exe` | small setup that downloads `EEG-Framework-windows-x64.zip` and checks its SHA-256 |
| `EEG-Framework-Offline-Installer.exe` | everything in one file |
| `EEG-Framework-Dev-Installer.exe` | sets up a project folder |
| `EEG-Framework-Installation-Guide.html`, `-Anleitung.html` | the guide "First installation" as a file |

Never mark a release as pre-release: the download links of the README point to the latest normal release. The
installer and its zip must come from the same build.

The pictures in `docs\bilder` (German and English, 1280 × 800) are made from the demo study: `cd frontend`, then
`npm run bilder` (`frontend\scripts\bilder\bilder.spec.js`). Run it again when a pictured page changes. The manual,
the guides and the guide file show pictures from this folder only.

## 7. Maintenance

In `backend`:

```bat
venv\Scripts\python.exe manage.py demo_data                 :: example study (--reset recreates, --delete removes)
venv\Scripts\python.exe manage.py makemigrations --check    :: must say "No changes detected"
venv\Scripts\python.exe manage.py cleanup_orphans           :: lists leftover files (--delete removes them)
venv\Scripts\python.exe manage.py cleanup_logs --dry-run    :: what the retention rules would delete
venv\Scripts\python.exe manage.py create_admin              :: new administrator or new password
```

**Backup:** `backup.bat` writes `backups\eeg_backup_<date>.zip` with database, media and recordings
(`--no-media`: database only). `start.bat` makes an automatic backup when the last one is older than set.
`restore.bat` lists the backups, `restore.bat <zip>` restores one and keeps the replaced data as
`backend\db_before_restore_<time>.sqlite3` and `media_before_restore_<time>`. In the app: *Verwaltung →
Sicherungen*.

**Server mode:** `venv\Scripts\python.exe manage.py server_check` checks connection, shared folder and version,
`--pending` carries out a change ordered in the app, `--local` goes back to the database file when the server is lost.

**New package versions:** change the numbers in `backend/requirements.txt`, `engine/requirements.txt` or with `npm
install <package>` in `frontend`, then the same numbers in `THIRD-PARTY-NOTICES.md` (the project checks compare them)
and run all tests. `setup.bat` installs them. Known security holes: `npm audit --omit=dev`, for Python `pip-audit -r
requirements.txt` (a free tool, not part of the project).

**Help package:** `tools\hilfepaket.bat` writes one file with logs and technical details to the desktop, without
database, answers or passwords.

## 8. Project rules

- **No comments in code.** The reason goes into the section of the file in [modules.md](modules.md), a
  decision for the whole program into [ENTWICKLUNG.md](ENTWICKLUNG.md).
- **Short pieces with speaking names.** The tests refuse lines over 130 characters (Python) or 150 (web app), functions
  with more than 20 branches and choices inside choices. Split them into small functions whose names say what they do.
- **Every text in two languages:** `frontend/src/locales/de.json` and `en.json` carry the same keys.
- **Plain words for users.** No database words in the German interface (Metadaten, Event, Session). One word per
  thing, the same in app, guides and manual. German addresses the reader with *Sie*. Compounds are one word
  (*Analysebaukasten*), a hyphen stays after abbreviations and names (*EEG-Gerät*).
- **Singular and plural have their own form** in the locale files ("1 Datei | {n} Dateien"), never "Datei(en)".
- **No history in user texts.** Guides and manuals describe the program as it is, without version notes.
- **Rights are checked in the backend** (`backend/eeg_api/permissions.py`) and configurable per role. Nothing is hard-coded
  to administrators.
- **Research data stays true.** A session keeps a snapshot of what the subject saw, so changing a template never changes
  a finished session. Deleting goes through the trash, and every change of research data is in the audit log.
- **The keyboard is enough.** Every function works without a mouse and without drag and drop.
- **A new question type** has to be known in several places. They are listed in [modules.md](modules.md), section
  `questionTypes.js`.
- **Nothing that costs money:** every dependency, service and tool is free.
- **Research data and keys never go into git.** `.gitignore` covers media, recordings, backups, databases, keys and
  logs.
- **Names of files and folders** made from typed text go through `backend/eeg_api/file_names.py` (Windows reserves some
  names and cuts others).
- **A page that loads data for a choice** checks with `latestOnly()` (`frontend/src/utils/latest.js`) whether an answer
  still belongs to the current choice.
- **Line endings:** batch, PowerShell and Inno Setup files use CRLF, the git hook LF (`.gitattributes`).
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
| The desktop symbol is missing or starts an old folder | Run `setup.bat` again: it recreates the symbol for this folder. |
| The app shows "Der Server ist nicht erreichbar" | The backend window is closed or crashed. Its output and `backend\logs\backend.log` say why. |
| "In der App ist ein unerwarteter Fehler aufgetreten" | Reload the page. The line `Browser error` in `backend\logs\backend.log` names page and error. |
| Login does not stick | Open http://localhost:5173 (not 127.0.0.1) and leave `VITE_API_URL` unset. |
| Markers are confirmed in the app but missing in the recording | The recording software does not listen on the UDP port (default 1000). |
| A tablet cannot open the app | Start with `start.bat lan`, use the address from the server window, and allow Python for private networks in the Windows firewall. |
| "Bad Request (400)" from another device | Lab network mode is off, or the IP of the computer changed: close all windows and run `start.bat lan` again. |
| A watch cannot reach the engine | Watch and laptop must be in the same network. Allow Python on port 8001 in the Windows firewall. |
| `test.bat`: a step is "ÜBERSPRUNGEN" | A prerequisite is missing. The line below names the command that installs it. |
| `test.bat`: "FEHLGESCHLAGEN" | Read the summary. Typical causes: [TESTS.md](TESTS.md), section "Wenn ein Test rot ist". |
| `restore.bat`: "The backend still seems to run" | Close the backend window first. |
