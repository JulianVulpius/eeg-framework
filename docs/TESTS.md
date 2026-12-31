# Tests of the EEG Framework

Which automatic tests there are, what they check and what to do when one turns red. For everybody who changes something in the program.
You do not have to be able to program for this.

---

## The most important first

1. In the app open *Administration → Test centre* and click **Open the test page**. If the app is not running, start
   `tools\test_runner_window.bat`.
2. Tick the tests and click *Start the chosen tests*. After every change the **quick test** is enough, before you pass the program on
   and before a new study take **Everything**.

* **Green** means that you can go on working.
* **Red** means that something is no longer right. What to do then is explained under
  [When a test is red](#when-a-test-is-red).
* **Skipped** means that something the test needs is missing, for example the test browser. The message names the command
  that installs it.

The test page has a window of its own and stays open when you close the app. `test.bat` starts the same tests on the
command line. The logs are always in English.

The tests **never** change the real data. They work with their own database, their own folders and, in the
self-test, with a copy of the project.

---

## Why the tests are so thorough

* **Research data cannot be repeated.** An error that does not save answers or makes a backup useless costs real
  measurements, and nobody watches the lab computer.
* **Data protection is a duty.** One forgotten rights check is enough, and everybody in the lab network can read names or
  answers. That is why the tests ask every address of the server with every role.
* **The most common errors are tiny.** A missing comma in `de.json` or a batch file with the wrong line ends cannot be
  seen, but the app no longer starts.
* **Analyses depend on column names.** A renamed export column causes no error message, only wrong results. That is why
  the column names are in a [golden file](#golden-files).

---

## The tests in numbers

`python tools\count_tests.py --write` counts the test functions in the code and writes the numbers here. The project checks
report a number that is outdated. A test that runs for every page, role or language counts only once, so the test runs
themselves report larger numbers.

| Part | Files | Tests |
|---|---|---|
| Project checks and tool tests | <!--n:project_files-->11<!--/n--> | <!--n:project_tests-->142<!--/n--> |
| Backend | <!--n:backend_files-->93<!--/n--> | <!--n:backend_tests-->1135<!--/n--> |
| Frontend: logic | <!--n:logic_files-->111<!--/n--> | <!--n:logic_tests-->806<!--/n--> |
| Frontend: safety net | <!--n:safety_files-->18<!--/n--> | <!--n:safety_tests-->124<!--/n--> |
| Click tests | <!--n:click_files-->42<!--/n--> | <!--n:click_tests-->194<!--/n--> |
| Engine | <!--n:engine_files-->16<!--/n--> | <!--n:engine_tests-->142<!--/n--> |
| Self-test | 1 | <!--n:probes-->538<!--/n--> probes |

---

## Which tests there are

`test.bat` alone shows a menu. With a name it starts one test directly, for example `test.bat quick`.

| No. | Name (`test.bat …`) | Time | What is checked | When |
|---|---|---|---|---|
| 1 | **Quick test** (`quick`) | 1 to 2 min | project checks, safety net of the backend, all logic and safety tests of the frontend | after every change |
| 2 | **Backend** (`backend`) | 1 to 2 min | project checks and all backend tests | after changes of the server |
| 3 | **Frontend** (`frontend`) | 2 to 3 min | project checks, all frontend tests, build and code style (ESLint) | after changes of the web app or its texts |
| 4 | **Click tests** (`clicks`) | 5 to 10 min | a real browser: every page in both languages, dark and on the tablet, every role, whole workflows | after larger changes |
| 5 | **Engine** (`engine`) | 1 min | markers, LSL, simulated devices, packages | after changes of the engine |
| 6 | **Everything** (`all`) | 10 to 15 min | 1 to 5 together | before you pass the program on |
| 7 | **Self-test** (`self-test`) | about 30 min | errors built in on purpose have to be found | after changes of tests |
| 8 | **Coverage** (`coverage`) | 5 min | which code the tests run (report in the browser) | before new tests |
| 9 | **Update the golden files** (`golden`) | seconds | writes the present export columns into the golden file | only after a change that is wanted |

The test page offers the tests 1 to 8 and two more:

| Name (`test.bat …`) | Time | What is checked |
|---|---|---|
| **Check the setup** (`setup`) | about 10 s | Python, Node.js, packages, database, test browser and desktop icon. Changes nothing |
| **Start probe** (`start-probe`) | about 1 min | Starts all parts in the black window and in the own window, asks them and stops them again. After that nothing may be running. The app has to be closed for it |

Two tests for the setup program are not in the menu because they build something. The app has to be closed for them,
too:

| Name (`test.bat …`) | Time | What is checked |
|---|---|---|
| **Package probe** (`package`) | about 2 min | Packs the folder that the setup installs and starts it on its own: without Node.js, with its own Python and an empty data folder. Nothing may end up in the program folder. The help package, the backup before an update and the protection against an older version are checked, too |
| **Build the setup program** (`installer`) | 5 to 10 min | Package probe, then Inno Setup builds the setup file. A second setup with a name of its own is installed, started, updated and removed again |

`test.bat installer-tool` downloads the free Inno Setup for this once (13.7 MB) and checks its checksum and
signature.

**More commands:**

| Command | What it does |
|---|---|
| `test.bat backend eeg_api.tests.forms` | starts only the backend tests of one topic, with `eeg_api.tests.forms.test_conditions` only one file |
| `test.bat hook` and `test.bat hook-off` | switches the [git hook](#git-hook) on and off |
| `test.bat audit` | looks for known weaknesses in the frontend packages (needs the internet) |
| `test.bat audit-fix` | installs the updates that `package.json` allows, then starts the frontend tests and the build. Start `test.bat all` afterwards |

**Results.** Every run creates the folder `test-results\<date_time>_<name>\` with one log per step and `summary.txt`.
`test-results\last-run.txt` always holds the last summary. The newest 20 runs are kept. The return value of `test.bat` is
0 (all green), 1 (errors) or 2 (something was skipped).

**What the tests need.** `test.bat` checks it by itself: the Python environments (`setup.bat`), the frontend packages
(`npm install`), the test browser for the click tests (`npx playwright install chromium` in the folder `frontend`) and
`backend\requirements-test.txt` for the coverage.

Without `test.bat` you start the tests one by one in their folder:

```bat
cd backend
venv\Scripts\python.exe manage.py test eeg_api                      :: all backend tests
venv\Scripts\python.exe manage.py test eeg_api.tests.system.test_safety_net :: only the safety net
cd ..\frontend
npm test                                 :: all frontend tests
npm run test:safety                      :: only the safety net of the frontend
npm run test:e2e                         :: click tests (report: npm run test:e2e:report)
cd ..\engine
venv\Scripts\python.exe -m unittest discover -s tests
venv\Scripts\python.exe -m unittest discover -s tests -p test_live_and_sources.py :: only one file
cd ..
python tools\project_checks.py           :: project checks
```

---

## What the tests check

### 1. Project checks: `tools/project_checks.py`

They check files that are edited by hand, take about 30 seconds and need no packages:

| Check | Finds for example |
|---|---|
| Batch files have Windows line ends, no BOM and no umlauts | a `.bat` saved with a Unix editor |
| All jump labels and named files exist | a renamed label in `start.bat` |
| Every start in `start.bat` updates the database first | server errors after an update |
| Python and JSON are valid, all texts are UTF-8 | a missing comma in `de.json` |
| No conflict marks and no forgotten breakpoints | `<<<<<<<`, `debugger`, `breakpoint()` |
| Requirements files are valid and fit together | `waitress=3.0.2` with only one `=` |
| German and English have the same texts | a text in only one language |
| Links and commands in the guides are right, and no command calls the `pip.exe` of the venv directly | a renamed guide |
| The licence list `THIRD-PARTY-NOTICES.md` names every package with its version | a new version without an entry |
| No commit takes along what a test run, a build or the app has made | a setup file in the project |
| `.gitignore` protects database, media, backups and passwords | study data in the next commit |
| No part reaches upwards: a service not into a view, a helper not into a component | a rebuild after which nobody knows what depends on what |
| Lines and functions in Python stay short (130 characters, 90 lines, 20 branches) | a function that does everything at once |
| The git hook keeps its Unix line ends | a hook that git cannot start |
| File and folder names are English | a new file with a German name |

The **tool tests** in `tools/tool_tests/` belong to them: setup, start, test page, own window, setup program,
protection of updates, help package, language and the servers of the click tests. They install nothing and do not touch
the real project. Start single ones for example with `python tools\tool_tests installer app_window`.

### 2. Safety net of the backend: `system/test_safety_net.py`

It reads all addresses of the server by itself, so a new address is checked from the start.

* **Code:** every module can be loaded, no model is without a migration, migrations have no conflicts.
* **Login:** without a login every address answers with 401, except for the few that are listed as public.
* **Rights:** every view checks rights. The role for analysis only can change nothing, the experimenter can delete
  nothing, a subject account only reaches "My data", and in subject mode only the one session can be reached.
* **Standard roles:** a new installation has exactly the rights that are described.
* **Security:** protection against foreign pages, password rules, a random key, no debug pages in the lab network.
* **Lab network:** every page of the app can be loaded again there.
* **More:** packages match `requirements.txt`, export columns are unchanged, all mail templates are complete, and a
  backup can be restored.

### 3. Smoke test with demo data: `system/test_smoke_api.py`

The test creates the demo study and opens every address that can be read:

* As administrator there is **no server error anywhere**.
* For the role for analysis only **no name and no date of birth** shows up anywhere.
* Nonsense in the address or in the content of a request (`undefined`, `-1`, a number of 20 digits) leads to a message
  and never to a server error. The test reads the fields from the code by itself. Input is checked in one place,
  `eeg_api/query_params.py`.
* `scripts\demo_data.bat --delete` removes the demo again without deleting other subjects.

`system/test_speed.py` checks the speed with the same data: with twelve more sessions including a recording an address may
need at most four more database queries.

### 4. The other backend tests

They check single functions with examples: sessions, groups, kinds of questions, recordings, markers, devices, exports,
imports, analysis, add-ons, mails, accounts, rights, backups, templates, registration and the work with a server. They are
in folders by topic, for example `tests/forms/` for questionnaires. The [coverage map](#coverage-map) gives an
overview.

Three groups hold the rules that research data depends on:

* **Own entries only:** `test_own_entries`, `test_subject_mode` and `test_foreign_accounts_and_forms` create two people
  with data of their own and call every address as one of the two. Data of the other one must not show up anywhere.
  `test_own_studies` does the same with two studies and an account that has a study role in only one of them.
* **Time:** `test_time_axis` compares recordings with a time axis calculated by hand, also with two clocks, gaps and
  drift.
* **There and back:** `test_export_rows` and `test_import_rules` check values instead of column names. Reading the own
  export again must not change anything.

### 5. Safety net of the frontend: `tests/unit/safety/`

These tests read the files directly. They check rules that apply to all pages and places that have to fit together:

| File | Checks |
|---|---|
| `i18n` | both languages have the same texts and placeholders, every text can be shown, and every text that is asked for exists |
| `components` | all components can be compiled and use only names in the template that exist. Date fields, tabs and charts always come from the same part |
| `same-as-server` | web app and server mean the same: settings, limits, components, templates |
| `choices-have-texts` | every choice of a list has its text in both languages |
| `symbols` | symbols are drawn, no character stands in their place |
| `project` | licence, name and test page are right, and the code has no comments |
| `navigation` | every menu entry opens a page and has an area of rights, every tour finds its elements |
| `api-paths` | every address the frontend calls exists in the backend or in the engine |
| `accessibility` | buttons, links, fields and pictures have a name for screen readers, tabs are real tabs |
| `editor` | old text blocks keep their lists |
| `unsaved-input` | input does not get lost by mistake, not even through the help |
| `help-topics` | F1 and every link lead to a chapter that exists. Both manuals have the same chapters with the same number of paragraphs, list items and table rows |
| `doc-labels` | the guides name buttons and menus exactly like the app. Names of Windows, browser or setup are in `doc-labels.exceptions.json` |
| `doc-pictures` | German and English have the same pictures, and no picture lies around unused |
| `wording` | plain words, always "Sie" in German, readable colours in the light and the dark design |
| `appearance` | all pages look the same: date, page head, lists |
| `lists` | lists and dialogs name what they contain, the column "Creator" only appears when there are several |
| `take-home-file` | the take-home questionnaire keeps its rules |

### 6. Logic and pages of the frontend: `tests/unit/`

They are in folders by the same topics as the backend tests and run without a browser, in seconds. There are two
kinds:

* **Calculations:** schedule of the presentation, randomisation, questionnaire values, signal quality, filters, statistics
  (match SciPy), tours, quick search and error messages.
* **Whole pages:** the test builds the page, types and clicks, for example `sessions/control-page` (presentation),
  `signals/recording-cards` (recordings), `accounts/rights-on-pages` (which buttons a right shows) and `ui/dialog`
  (question before input is thrown away). The helper for it is `mountPage.js`. Only server, engine and browser are
  replaced by dummies.

`conditions.json` in the golden folder of the backend describes the conditions of follow-up questions. Backend, app and the
take-home questionnaire calculate the same cases and have to come to the same result.

### 7. Build and code style

The build is the same as for `start.bat lan` and ends up in a test folder. ESLint reads the app, the tests and the
scripts and has to pass without a message. Usually a message means an unused variable or a typing error in the template.
In `src/` the limits for short code apply, too (`frontend/eslint.config.js`, section `app/readable`).

### 8. Engine: `engine/tests/`

They check the live view, signal quality, simulated sources (test signal, watch, Unicorn, chest strap), markers over LSL,
the control of LabRecorder, the marker log and **who may do what**: a tablet in the lab network sees the state but can
send no markers and control nothing.

### 9. Click tests: `frontend/e2e/`

A real browser (Chromium) clicks through the app. Two test servers run for this: one with the demo study and one with a
database as after a new installation.

| File | Checks |
|---|---|
| `pages` | every page in German and English, dark and on the tablet, without errors |
| `roles`, `permissions`, `single-rights`, `hidden-areas`, `registration`, `access` | every role, single rights, every area alone with all pages, hidden areas, login and second factor, invitations and registration |
| `first-start` | a new installation only by clicking: first account, questionnaire, study, subject, session, report |
| `appointment-design`, `sessions`, `workflow` | build appointments and studies, start, interrupt and continue sessions, reports, export |
| `control-desk`, `pulse-recording`, `day-in-the-lab`, `marker` | presentation, window for the subject, devices and recording, leaving and continuing, every marker from the stimulus to the report |
| `study-planning` | planned presentations, the same questionnaire before and after, follow-up questions, media |
| `take-home-questionnaire`, `many-at-once` | the whole way of the take-home questionnaire, drafts and links for many, recordings of several sessions |
| `export`, `import-mapping`, `extra-details` | export and BIDS, import with assignment and taking back, extra details |
| `analysis-builder`, `analysis-builder-joins`, `analysis-builder-statistics`, `recording-addons` | analysis builder, ready-made tasks and experiments, add-ons, guides of the lab |
| `tours`, `beginner-tours`, `welcome-and-notes`, `signpost`, `help-drawer`, `guides` | tours, learning path, signpost, help beside the page, guides |
| `backups`, `server`, `lab-network` | backups in the app, *Server & computers*, lab network, help package |
| `safeguards`, `editor`, `question-types`, `small-helps` | quick search, question before input is thrown away, copies, editor, kinds of questions, forms |
| `tidy-pages`, `consistent-look`, `version`, `test-page` | menu, the same look of lists and page heads, version, test page |

On every page they open the click tests also check:

* **Accessibility:** names for buttons, fields and pictures, no double `id`.
* **Readability:** contrast of every text at least 4.5 : 1, with large type 3 : 1.
* **Space:** no field and no button is cut off or narrower than 44 pixels, no page is wider than the window.

Every page has to appear within 15 seconds. Otherwise the test reports it and checks the next one. For errors there are
screenshots and a recording: `npm run test:e2e:report` in the folder `frontend`.

### 10. Self-test: `tools/sabotage.py`

A test that never fails is worthless. That is why the self-test builds typical errors into a copy of the project one after
the other, and the matching test has to report each of them.

| Area | Examples of built-in errors |
|---|---|
| Texts | a deleted text, a forgotten comma, a translated placeholder, a German text that is too informal |
| Web app | an open HTML tag, a renamed variable, a button with only an icon, a colour that is too pale |
| Rights and data protection | an address without a login, a rights check that is switched off, a visible first name, an import into a foreign session |
| Data | a renamed export column, a copy with subjects, a form that loses a category |
| Measurement | a marker with the wrong time, a lost block of the log, a recording that does not grow |
| Backups and updates | an update without a backup, a restore without a confirmation, an older program on new data |
| Start and setup | a start without `migrate`, a setup with the data of this computer, a window that leaves programs behind |
| Help | a renamed chapter, a line in only one manual |

The probes are in `tools/sabotage.py` and, where only a text is exchanged, in `tools/sabotage_probes.json`. Each ends
with one of four results: **found**, **NOT found** (a test is missing here), **not applicable** (this place in the code no
longer exists, the probe has to be adapted) or **skipped** (something it needs is missing).

### 11. Coverage

The report shows which lines the tests run. Red places show where new tests help most. Even 100 % does not mean that
everything is checked properly.

---

## Checked against other programs

The calculations match foreign libraries (random data, as of 2026-12-26). This comparison does not run with the tests because
it needs large packages. Repeat it when you change a formula.

| Calculation | Cases | largest difference | compared with |
|---|---|---|---|
| t tests (Welch, paired, against a value) | 1500 each | below 1e-6 | SciPy, pingouin |
| Mann-Whitney, Wilcoxon | 2000 each | 4e-14 | SciPy, pingouin |
| ANOVA, chi-square with Cramér's V, Cronbach's alpha | 1500 each | below 1e-6 | SciPy, pingouin |
| Pearson, Spearman, Kendall | 1500 each | below 1e-7 | SciPy |
| Mean, SD, median, quantiles, ranks | 2500 | 0 | NumPy, pandas |
| Band power in the EEG | 150 recordings | 6e-6 | `scipy.signal.welch` |
| Values from XDF, BDF and EDF | 280 files | rounding | pyxdf, MNE, pyedflib |
| Time axis with a clock that differs | 200 files | 0.5 ms | pyxdf |
| Pulse and RMSSD per section | 200 | 0 | neurokit2 |
| BIDS export | 7 recordings | 1e-10 | MNE, BIDS validator |

One difference is known: when the clock of a device jumps far for single measurements, the time axis differs from pyxdf by up to
34 ms. The app is then at most 102 ms away from the true time, pyxdf 115 ms.

### More checks by hand

They are not part of the test runs either (last done on 2026-12-26). They are worth it before a larger study or a new
release.

| Check | How it is done | What to look at |
|---|---|---|
| Other days | tests with a changed clock: 29 February, change of the clocks, New Year's Eve, 2031, and other time zones | no value twice or lost when the clock jumps back an hour |
| Small errors in the code | a program swaps arithmetic signs and comparisons, and the tests have to notice | every change that goes unnoticed is a gap in the tests |
| Long run of the engine | three hours of EEG, watch and markers, with connections that break off and a computer clock that is set | no lost EEG value, memory stays at about 80 MB |
| Shaky network | delay answers, mix in errors, cut the connection, random clicks | subject mode stays locked |
| Use without a mouse and with a screen reader | every page with axe-core | nothing but small things about the order of headings |
| Update | open and restore data of version 1.0.0 with the new program | the same exports except for changes that are wanted |

---

## What the tests do not check

* **Real devices** such as Unicorn, watch, chest strap, LabRecorder and the real lab network. Always make a trial
  measurement before a study.
* **Exact times** of the markers on real hardware. The marker analysis of a real recording measures them.
* **Whether texts and guides are understood.** Only a trial with somebody who does not know the app shows that.
* **Use with a real screen reader** and with the keyboard only.
* **Browsers other** than Chromium and very large amounts of data.
* **Sending mails** through a real mail server.
* **The setup file on a foreign computer** without Python, with the virus scanner of the university and the blue note of
  SmartScreen.

---

## Git hook

The hook starts the project checks before every commit. When they are red, the commit stops with the messages.

```bat
test.bat hook          :: switch it on
test.bat hook-off      :: switch it off
git commit --no-verify :: without the check, only this once
```

It takes about 30 seconds. The other tests are not part of it because they would hold up every commit for long.

---

## Tests on GitHub

Work goes to `dev`, and `main` only changes through a pull request. Every pull request to `main` starts two runs
(`.github/workflows/tests.yml`): "Everything on Windows" (`test.bat all` on a fresh Windows) and "Server tests on PostgreSQL".
A push to `dev` starts nothing. Only while a pull request from `dev` is open, every push starts both runs again. To test without
a pull request, open "Actions", "Tests" and choose "Run workflow".

Once the rule below is set, GitHub merges only when both runs are green. When a run is red, its logs and the report of the click
tests can be downloaded on the page of the run for 14 days as "logs-windows".

The rule has to be set once per repository: "Settings", "Rules", "Rulesets", "New branch ruleset". Set it to active, choose the
default branch as the target and switch on "Require a pull request before merging" (0 approvals when you work alone) and "Require
status checks to pass" with the two names above.

---

## When a test is red

1. **Read the summary** at the end of the run. It names the red step, the reason with file and line and what to do. A
   second attempt rarely helps because the tests do not depend on chance.
2. **If needed, open the log** `test-results\<run>\<no>_<step>.log` and search for "FAIL", "ERROR" or "FAILED".
3. **Check your last change.** Usually it is the reason. `git diff` shows it, `git checkout -- <file>` takes it back.
4. **If you are stuck,** send `summary.txt` and the log to the person who looks after the program, or to an AI.
5. **Never delete a test only to make it green.** When a rule really changes, adapt the test on purpose and write down
   the reason.

**Typical messages:**

| Message | Reason | What helps |
|---|---|---|
| "The packages … do not match requirements.txt" | a package is missing or has the wrong version | in the folder `backend` or `engine`: `venv\Scripts\python.exe -m pip install -r requirements.txt` |
| "Fatal error in launcher" | the project folder was renamed | always use `venv\Scripts\python.exe -m pip …` |
| "A text file is no valid JSON" | comma or quotation mark in `de.json` or `en.json` | check the named line and the one before it |
| "These texts cannot be shown by the app" | `{`, `}` or `@` in the text | write `{'{'}`, `{'}'}` or `{'@'}` |
| "The program asks for texts that do not exist" | a text is missing or its key is mistyped | add the text in both languages |
| "These names are in the template …" | a variable was renamed or deleted | adapt the name in the template |
| "The frontend calls addresses that the backend does not know" | an address was renamed on one side only | use the same name on both sides |
| "… WITHOUT a login" or "… may change something here" | the rights of a view have changed | check the view, `eeg_api/permissions.py` and `permission_check.py`, this is about data protection |
| "At most 90 lines and 20 branches per function" or "complexity" (ESLint) | a function has become too large | split it into small functions with speaking names |
| "… there is no migration for it" | a model was changed | `venv\Scripts\python.exe manage.py makemigrations` |
| "Columns of exported files have changed" | an export column was renamed | take it back or, if it is wanted, `test.bat golden` |
| "Personal data for a role without …" | names are visible without the right | check `serializers/subject.py`, this is about data protection |
| "In lab network mode … these pages of the app show something else" | a page is called like an address of the server | rename the page or adapt `SERVER_PREFIXES` in `backend/core/urls.py` |
| "Nonsense in the address crashes the server" | a value reaches the database unchecked | read it with `id_param` or `filter_by_ids` from `eeg_api/query_params.py` |
| Click test: "after 15 s nothing of the app can be seen" | the page hangs or the server does not answer | look at the screenshot in the report |
| Click tests: "skipped: The test browser …" | Chromium for Playwright is missing | `npx playwright install chromium` in the folder `frontend` |
| Click tests: "Port 8010 is in use" | an old test server is still running | close its window or restart the computer |

---

## Golden files

`backend/eeg_api/tests/golden/export_columns.json` holds the column names of all exports and import templates. If you have
changed a column **on purpose**:

1. Tell everybody who works with the data.
2. Start `test.bat golden`. The file gets the new names.
3. Name the change in the documentation.

---

## Adding tests

* **An error was found:** it gets a test that would be red without the correction. If it slipped through all tests, a probe in
  `tools/sabotage_probes.json` is added: file, old text, new text and the test that has to turn red.
* **A new function:** write tests in `backend/eeg_api/tests/` or `frontend/tests/unit/`. Every file is in the folder of
  its topic and is named after what it checks. Helpers in the backend are `fixtures.py` (accounts, study),
  `fixture_files.py` (files) and `api_routes.py`, in the frontend `support.js` and for whole pages `mountPage.js`. Check
  what a page does and not what its source looks like. Write the [numbers](#the-tests-in-numbers) anew afterwards.
* **A new address in the backend:** set the area in `BASENAME_AREAS` or `permission_area`. Public addresses need an entry
  in `PUBLIC_VIEWS` and a reason in [privacy.md](privacy.md).
* **A new page:** it needs texts in both languages and a menu entry with an area of rights. The click tests open it by
  themselves. Its address must not start with `api/`, `media/`, `static/` or `django-admin/`. `queryId()` from
  `src/utils/ui/routeQuery.js` reads numbers from the address.
* **A new filter in the backend:** read numbers with `id_param` or `filter_by_ids`. The smoke test calls it with nonsense by
  itself.
* **A new safety test in the frontend:** read files through `support.js` so that the self-test can point it at its
  copy.

---

## Coverage map

Backend tests (`backend/eeg_api/tests/`) and frontend tests (`frontend/tests/unit/`) have the same folders. Whoever changes a topic
starts its folder and the click tests next to it.

| Folder | What it checks | Click tests and more |
|---|---|---|
| `accounts` | login, second factor, roles and rights, own entries only, subject accounts, mails, first start | roles, permissions, single-rights, hidden-areas, registration, access, first-start |
| `studies` | studies, appointments, devices of a study, stimuli, markers, templates, copies, deleting, learning path, signpost | appointment-design, study-planning, safeguards, welcome-and-notes, signpost |
| `participants` | take-home questionnaire, links for many, registration, random groups | take-home-questionnaire, many-at-once, access |
| `sessions` | start, interrupt and finish sessions, presentation and its course, reports | sessions, workflow, day-in-the-lab, control-desk, marker |
| `forms` | kinds of questions, follow-up questions, required forms, extra details, forms as a file | question-types, study-planning, small-helps, extra-details |
| `signals` | recordings, XDF, LSL, time axis, frequency bands, disturbances, live view | pulse-recording, study-planning, engine tests |
| `analysis` | study evaluation, analysis builder, statistics, marker analysis | analysis-builder, analysis-builder-joins, analysis-builder-statistics |
| `addons` | add-ons for presentation and analysis, Python package | recording-addons, analysis-builder |
| `exports`, `imports` (in the frontend `files`) | tables, BIDS and Excel, import with preview and taking back | export, import-mapping, workflow, golden file |
| `system` | backup, update, server and lab network, system check, help package, retention, log, speed | backups, server, lab-network, test-page, start probe, package probe |
| `help` (frontend only) | manual, guides, tours, help beside the page, quick search | help-drawer, guides, tours, beginner-tours |
| `ui` (frontend only) | dialogs, lists, menu, date, messages, addresses of the app | pages, consistent-look, tidy-pages |

Setup, start, own window and setup programs are checked by the tool tests.
