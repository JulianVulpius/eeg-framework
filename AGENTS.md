# Instructions for AI assistants

The EEG Framework is a free program for lab studies with EEG and other biosignals. It runs on one Windows computer or on
several that share a PostgreSQL server. Students and researchers without programming skills use it.

## Read first

| You want to | Read |
| --- | --- |
| understand the parts and the decisions | [docs/ENTWICKLUNG.md](docs/ENTWICKLUNG.md) |
| change a file | its section in [docs/ai/modules.md](docs/ai/modules.md), search for the path of the file. About half of the files have none, then the code is all there is |
| add a question type | [docs/ai/modules.md](docs/ai/modules.md), section `questionTypes.js`: every place that has to know it |
| change models, migrations or queries | [docs/ai/datamodel.md](docs/ai/datamodel.md) |
| set up, start, test or release | [docs/DEVELOPER.md](docs/DEVELOPER.md) |
| know what a test checks | [docs/TESTS.md](docs/TESTS.md) (German) |
| write an add-on | [docs/addons.md](docs/addons.md) (German) |
| connect a device | [docs/biomarker-adapter.md](docs/biomarker-adapter.md) (German) |

`docs/ai/modules.md` is long. Search it, do not load it as a whole.

## The parts

| Folder | What it is |
| --- | --- |
| `backend/` | Django and Django REST framework: data, rights, reports, exports, backups |
| `engine/` | FastAPI: markers, LSL, LabRecorder, EEG, watch. Everything with exact timing |
| `frontend/` | Vue 3 with vue-i18n: the user interface |
| `tools/` | start window, setup, tests, setup files. Python standard library only |

Backend services, helpers of the web app and all tests are sorted by the same topics (`forms`, `sessions`, `signals`,
...). The list of topics, the direction of imports and a table of the words (a study is called `Event` in the code) are in
[docs/ENTWICKLUNG.md](docs/ENTWICKLUNG.md#where-a-file-lives).

## Rules

1. **No comments in the code.** Only switches for tools stay, such as `noqa` or `type: ignore`. The reason for a change
   goes into the section of the file in `docs/ai/modules.md`. Because there are no comments, names have to speak: small
   functions, whole words, no choice inside a choice. `tools/project_checks.py` and `frontend/eslint.config.js` hold the
   limits (130 or 150 characters per line, 20 branches per function).
2. **Two languages.** Every text of the app is in `frontend/src/locales/de.json` and `en.json` with the same keys. Guides
   and manuals exist in German and English with the same headings in the same order.
3. **Rights are checked in the backend** (`backend/eeg_api/permissions.py`) and can be set per role. Nothing is hard-wired
   to administrators.
4. **Research data stays true.** A session keeps a snapshot of what the subject saw. Changing a template never changes a
   finished session. Deleting goes through the trash, and every change of research data is in the audit log.
5. **Nothing costs money.** Every package, service and tool is free. The licence is AGPL-3.0-or-later.
6. **No research data, databases, keys or logs in git.**
7. **Only the g.tec Unicorn and smartwatches** are supported as devices for now. Other devices come in through a source in
   `engine/sources/`.
8. **The keyboard is enough.** Every function works without a mouse and without drag and drop.

## How texts are written

- For a reader who has never seen the program: plain words, short sentences, one term for one thing.
- German addresses the reader with *Sie*. The names of buttons are exactly those on the screen.
- No en or em dashes. Use a full stop, a comma or a colon. Write ranges with words ("1 to 10", „1 bis 10“).
- German compounds are written as one word where the spelling allows it (*Analysebaukasten*, not *Analyse-Baukasten*).
  A hyphen stays after abbreviations and names (*EEG-Gerät*, *Windows-Rechner*).
- No plural brackets such as "file(s)". The app has singular and plural forms in the locale files
  ("1 Datei | {n} Dateien"), and the call passes the number as the third argument.
- No notes about earlier versions.

## Before you finish

```bat
test.bat schnell
```

This runs the project checks and the safety net of backend and web app. Among other things it finds texts missing in one
language, names in the guides that differ from the screen, broken links and comments in the code. A change of the interface
also needs the click tests that belong to it (`frontend/e2e/`).
