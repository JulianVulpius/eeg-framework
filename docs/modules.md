# Modules of the EEG Framework

What the files do and why they are built this way. The code carries no comments, so the reasons, traps, protocols and file
formats are here. Search for the path of a file to find its section. Many files have none, then names and code say everything.
Change a section together with its file. The overview is in the [design notes](DESIGN.md).

Commands with `manage.py` run in `backend`, there `python` stands for `venv\Scripts\python.exe`.

## Backend

### `backend/serve.py`

```text
The stable server: Django under waitress (pure Python, made for Windows) serves the API, the media files and the built web app
from one address. An installed copy and start.bat lan use it.

    venv\Scripts\python.exe serve.py                   port 8000, reachable in the network
    set EEG_PORT=8080&& venv\Scripts\python.exe serve.py
    set EEG_LAN=0&& venv\Scripts\python.exe serve.py    only this computer (http://localhost:8000)

Debug pages are off (DJANGO_DEBUG=0). Errors go to this window and to backend/logs/backend.log. Is the entrance for participants
switched on, it listens on a second port (EEG_PARTICIPANT_PORT); if that port is taken, the server starts without it. It is a
second server in the same process with four threads of its own and at most 50 MB per request: a device in the guest network could
otherwise fill the drive of the lab computer without an account or keep the team waiting.
```

### `backend/core/server_mode.py`

```text
Which database this computer uses. settings.py asks active() before Django is set up, so nothing here imports Django.

Order: EEG_DB_PATH (always the SQLite file: click tests, temporary copies), EEG_DB_HOST, server.json, otherwise SQLite.
The command "test" ignores server.json: tests must never run against the server of a lab. server.json lies next to the
database file, in the data folder of an installed copy. It holds the password in plain text, readable for this account
only. It is ignored by git, left out of the setup programs and refused by the help package.

application_name carries version and computer name ("EEG Framework 1.0.0 LAB-A", at most 63 characters). That is how
the server knows who is connected without a table and without heartbeats. For this the connections of the stable
server stay open (CONN_MAX_AGE None, checked before use): an idle but open program must stay visible. The development
server opens a thread per request, there connections close after each request.
```

### `backend/eeg_api/audit.py`

```text
Who is doing the current request: set by CurrentUserMiddleware, read by AuditBaseModel.save to fill created_by / changed_by,
also for rows that services create on the side (e.g. the snapshot rows of a session launch).
```

### `backend/eeg_api/entrance.py`

```text
AccessMiddleware decides before every view whether this place may be used at all: at the entrance for participants
(port EEG_PARTICIPANT_PORT) only invitations, self-registration and subject accounts, elsewhere the login_place of the roles. A middleware
and not AreaPermission, because /media/ and /django-admin/ need the same rule. Login state, login and logout stay
reachable, so the page can say what is wrong. The subject mode closes /django-admin/ as well.

At the entrance a team account is treated like an unknown name: no hint that the password is right, no counted attempt,
otherwise the guest network could test passwords or lock the team out. Elsewhere the place is checked before the
password; that shows that an account exists, but never that a password is right.

SecureCookieMiddleware marks cookies as secure when the request came by https. Not a setting, because the same server
answers by http in the lab network.

NoStoreMiddleware: answers of /api/ carry "Cache-Control: no-store" unless the view says otherwise. Without it lists with
subjects stayed readable in the cache folder of the browser after signing out. Not for /media/: a stimulus would be asked for
again at the moment it is shown.
```

### `backend/eeg_api/file_names.py`

```text
One place for every file and folder name the app makes from a text somebody typed (study, subject, slot, upload).
safe_name(text, fallback, limit) and safe_file(name) keep letters, digits, "-", "_" and "."; they shorten long names,
cut dots at the end and add "_" to names Windows reserves (CON, AUX, COM1 ..., also "com1.txt" -> "com1_.txt").
Without this a study called "Aux" or "???" could not take a recording on Windows and broke the export.
name_download(response, name) writes the header of a download with the name in UTF-8 (RFC 6266), so that letters
outside Western Europe survive. The page reads it in utils/files/files.js (fileNameOf).
```

### `backend/eeg_api/mail_backends.py`

```text
E-mail backend for EEG_EMAIL_MODE=file: every message becomes its own .eml file in settings.EMAIL_FILE_PATH. Django's own file
backend appends all mails to one .log file; an .eml file opens in Outlook, Thunderbird or Windows Mail and can be forwarded.
```

### `backend/eeg_api/network.py`

```text
Where a request comes from. Forwarded headers count only from EEG_PROXY_ADDRESSES; if the web server in front sends no
X-Forwarded-For, the address is unknown and never "this computer". Without SystemSettings.lab_networks every private
network counts as the lab.
```

### `backend/eeg_api/parsers.py`

```text
BodyParser reads the body of every write request. It removes NUL and half emoji characters, which SQLite takes but
PostgreSQL and the next export do not, and answers 400 for thousands of nested levels.
A body above DATA_UPLOAD_MAX_MEMORY_SIZE (50 MB, core/settings.py) is refused before it is read: Django REST Framework answers
413, api_errors.py turns that into a readable message. Files are not affected, they come as multipart. The largest honest body is
an analysis with pictures (about 18 MB). Without the limit anybody in the lab network could fill the memory with one request,
even without an account.
```

### `backend/eeg_api/password_policy.py`

```text
Rules for passwords and user names, set under Verwaltung -> Einstellungen -> Sicherheit:

    password_min_length          6 to 64 (default 8)
    password_require_digit       at least one digit
    password_require_mixed_case  upper and lower case letters
    password_require_special     at least one character that is neither letter nor digit
    username_min_length          1 to 30 (default 3)

They apply to every new password and user name. Passwords that exist stay valid until they are changed, so a stricter rule locks
nobody out. Start passwords the app makes itself follow the rules (generate_password in services/accounts/accounts.py).
PolicyPasswordValidator replaces Django's MinimumLengthValidator in AUTH_PASSWORD_VALIDATORS; Django's other three stay.
The page ticks the same rules off while a password is typed (utils/accounts/passwordRules.js), the server decides.
```

### `backend/eeg_api/permission_check.py`

```text
AreaPermission is the default permission of every view: it finds the area and the level a request needs, asks permissions.py and
keeps invitations, subject accounts and the subject mode inside their few endpoints (SUBJECT_SESSION_ACTIONS, KIOSK_SESSION_READS,
KIOSK_SESSION_WRITES; every row is compared with the session). The area is `permission_area` of the view, else BASENAME_AREAS by
the name of its router entry. A new view without one is open to administrators only. EDIT_ACTIONS need "edit" even to read: with the
code of an invitation somebody fills in the questionnaire as the subject. "also_edit" lets a second right write too; with "in_study" a
study role counts only for rows of its own study.
```

### `backend/eeg_api/permissions.py`

```text
The rules of docs/DESIGN.md, section 3, as functions. AREAS lists every area, IMPLIED_READ what may be read along, FOLLOWS
which area takes the level of another one as long as a role says nothing of its own.

* The Django flag is_superuser counts like the administrator role.
* A user who still has to change the start password may only use the auth endpoints, unless the university signed them in.
* What an account may read only through study roles it sees only in these studies: only_own_studies(area) for "studies", "sessions"
  and "subjects", worked out in effective_permissions(). A role of the account that opens the area (also through IMPLIED_READ or
  "export") opens it for all studies. visible_studies(), visible_sessions(), visible_subjects(), visible_assignments() and
  visible_forms() cut the lists, own_row_allowed() and in_visible_study() answer for one row. New lists of study data go through them.
* A practice study belongs to the account that made it: practice_filter() keeps it out of the lists, exports and
  assignments of everybody else. Administrators see all.
* Filled-in forms of subjects need "subjects: view", answers and device setups of sessions "sessions: view" (PRIVATE_FORM_TABLES),
  although reading forms otherwise only needs "metadata: view".
* Subject mode: the pages chosen at its start (kiosk_scope, without a choice those of the subject) hold for reading and saving,
  forced_scope() names them. The web app takes them from the account data (me_payload), so every tab shows the same pages.
* Own work (`own_work_endpoint` on the view): saved analyses change no research data, so "analyses: view" is enough to create
  one. Changing or deleting one of somebody else needs "analyses: delete".
```

### `backend/eeg_api/preferences.py`

```text
Personal settings of an account (Mein Konto -> Darstellung), kept in UserProfile.preferences, sent with auth/me and changed with
PATCH auth/me/ {"preferences": {...}}. Only the keys below with one of their values are accepted, the first one is the default:

    toast_position   where messages appear: bottom-center, bottom-right, bottom-left, top-right, top-center, top-left
    toast_duration   how long they stay: normal (4.5 s), short (2.5 s), long (8 s)
    font_scale       text size: normal, large (112.5 %), larger (125 %)
    density          comfortable, compact (less space in tables, forms and cards)
    motion           system (follows Windows), reduced (no animations)
    id_column        the internal number in lists: hidden, shown

Order: defaults of the app < standard of the lab (SystemSettings.display_defaults, Verwaltung -> Einstellungen) < own choice.
A choice equal to the standard is not stored, so the account goes on following the standard when the lab changes it.
```

### `backend/eeg_api/query_params.py`

```text
Record numbers from the address (?event=7&subject=3) and from the body ({"group_id": 7}), checked before they reach the database.
A page opened without its parameters sends ?event=undefined, a mistyped bookmark ?subject=abc: in a query such a value raises
ValueError and the API would answer 500. Checked here, the answer is 400 and names the parameter. test_smoke_api.py calls every
address with nonsense values.
```

### `backend/eeg_api/byte_ranges.py`

```text
Answers a request for a part of a file (header Range, status 206). Django sends whole files only, so a film could not be wound to a
place that was not loaded yet, and Safari on iPads plays no film from a server without parts. One part per request; everything a
player does not send (several parts, other units) gets the whole file.
```

### `backend/eeg_api/same_text.py`

```text
When two texts count as the same: identifiers, names of forms, columns of a table. fold() ignores case, the two ways to write an
umlaut (NFC and NFD), repeated spaces and invisible characters that come along when somebody copies out of a chat or a table.
is_taken() compares in Python, because LOWER of SQLite knows no umlauts and PostgreSQL does: a pair that one database accepts
would stop the move to the other.
```

### `backend/eeg_api/server_errors.py`

```text
A server that does not answer is no programming error: OperationalError and InterfaceError become 503 with the code
DATABASE_UNREACHABLE and a sentence a user understands. Only in server mode; with SQLite they stay real errors.
```

### `backend/eeg_api/server_guard.py`

```text
Protects the shared database, whatever starts the migration (starter, start.bat, by hand): before migrate it refuses an
older program and an update while other computers are connected; after migrate it notes the version. The note is the
table eeg_framework_server, made with plain SQL and outside the migrations, so that every older program can read it.
```

### `backend/eeg_api/server_messages.py`

```text
Messages of the server in the language of the page. The server writes them in English; Django and Django REST Framework translate
their own, because the page sends its language (Accept-Language). Ours are translated here in one place:

  * GERMAN holds every message, written as a template: {0}, {1} ... stand for the parts that change, {{ and }} for a real
    brace, as in str.format. A part may itself be a message ("The file cannot be read as XDF: truncated samples chunk").
  * ServerMessageMiddleware translates the texts of every error answer (status 400 and above) while German is active. Field
    names, codes and parameters stay as they are. Other answers are never changed: a name a user gave might look like a message.
  * The German texts of Django REST Framework say "du". _POLITE turns their phrases into "Sie".

A new message needs its entry in GERMAN. tests/system/test_server_messages.py finds a missing one for raised errors and
Response(...), also when a variable of the same file holds the text; it refuses .format and %, because it can only read f-strings. It
does not see single words, texts another function returns, texts that only go through translate() (the codebook of the export) and the
files in its list CODE_TRANSLATED. The English text is what an account in English reads, so it uses the words of the app: study, group,
appointment, form, component, never the names of tables (event, phase, page group, metadata).
```

### `backend/eeg_api/signals.py`

```text
Cleanup that has to happen however a row disappears (API, cascade from a parent, admin, shell):

1. The file of a deleted or replaced upload goes. Recordings and files of the media library move to media/_trash/ (trash.py),
   stimuli are deleted. transaction.on_commit does it, so a delete that was rolled back never loses a file.
2. Metadata (MetaDataGroupInstance + values) attached through content_type/object_id is deleted with its row: a
   GenericForeignKey has no cascade in the database.
```

### `backend/eeg_api/session_store.py`

```text
SESSION_SAVE_EVERY_REQUEST renews the login with every request, so it ends 12 hours after the last one. Django would write
the whole content each time: a slow request that started before the subject mode was switched on would bring back the old state
afterwards, and the browser would be free again. So a request that changed nothing only moves the end of the session.
```

### `backend/eeg_api/trash.py`

```text
Files of deleted or replaced recordings and media move to MEDIA_ROOT/_trash/<date>/<original path>. After a wrong delete or a
wrong upload the file can be fetched back by hand and uploaded again. The trash is not part of a backup. It empties itself after the
retention (services/system/retention.py), at once with python manage.py cleanup_orphans --empty-trash. folders_deleted_before()
takes only real folders named exactly like a day, never a link or a junction, and nothing if the trash itself is one. A file Windows
still holds open stays, delete_folder() counts it and the next start tries again. No model imports here: models and signals use this
file.
```

### `backend/eeg_api/analysis/xdf_analysis.py`

```text
The script that goes into every export with XDF recordings. Free tools only: Python 3.10+, pyxdf, numpy, optionally MNE-Python.

    pip install pyxdf numpy                       (optional: pip install mne)
    python analysis/xdf_analysis.py               all .xdf files below files/ of the export
    python analysis/xdf_analysis.py files/S001    single files or folders
    python analysis/xdf_analysis.py --fif         also save every EEG stream as MNE .fif with the markers

Results in analysis/results/, CSV with ';':
    streams.csv        every stream of every file: type, channels, rate, samples, duration
    markers.csv        every marker: seconds from the start of the file, value, and the text of the stimulus when the
                       export contains markers.csv (presentation log)
    segment_means.csv  mean of every channel of every numeric stream between the markers (segment 0 = before the first),
                       without a fixed rate over the time (hold_seconds, the same rule as services/signals/xdf_samples.py)
    <file>_<stream>_raw.fif   (--fif) EEG as MNE Raw, markers as annotations

pyxdf puts all streams on one time axis (clock offsets of LabRecorder).
```

### `backend/eeg_api/management/commands/backup_data.py`

```text
Writes a backup: database, media folder and the recordings of the LSL folder (XDF, CSV, BDF, EDF, imported or not).

    python manage.py backup_data                 # -> <project>/backups/eeg_backup_YYYY-MM-DD_HH-MM-SS.zip
    python manage.py backup_data --no-media      # database only (fast)
    python manage.py backup_data --output D:\Backups
    python manage.py backup_data --auto          # only if automatic backups are on and the last one is old enough;
                                                 # keeps the newest N (eeg_backup_auto_*.zip)
    python manage.py backup_data --before-update <version>   # by the start before an update, database only, kept for good

The backups an installed version 1.0.0 made carry other names (PREFIXES_OF_VERSION_1_0): they keep their kind in the list and are never
deleted by themselves either.

The database is copied with SQLite's backup function, so the copy is consistent while the backend runs. With a PostgreSQL server
the zip holds a SQLite file as well (services/system/portable.py), so every backup fits every setup.

Before writing, the estimated size plus a reserve of 500 MB (database, logs, Windows) is compared with the free space. The file is
called .part until it is complete, so an interrupted backup is never taken for a finished one. When there is no room or writing
fails, the command ends with an error, --auto too; the start shows the step as not done and goes on. Media and recordings lie in the
zip unpacked: packing an EEG saves about a tenth and takes more than ten times as long.

The sign-ins of the moment (django_session) are left out: whoever may only make backups could otherwise take the key of an
administrator from the file. After a restore everybody logs in again. The copy is written anew (VACUUM), because SQLite keeps the bytes of
deleted rows in the file, and media/_trash is left out: what was deleted does not travel on.
```

### `backend/eeg_api/management/commands/cleanup_logs.py`

```text
Removes entries of the audit log and the outbox and folders of the trash older than the retention (services/system/retention.py). start.bat runs it
at every start, --dry-run only shows the numbers. Self-registrations nobody accepted go 30 days after their link ended, whatever
the retention says: these are names of people who never became subjects.
```

### `backend/eeg_api/management/commands/cleanup_orphans.py`

```text
Finds what no row points to any more: metadata without its parent, files in MEDIA_ROOT (also "*.replaced-*"), empty folders, the
trash, and device metadata whose direct link (e.g. DeviceModel.default_settings) and generic link (content_type/object_id)
disagree (only reported, should never happen). A file set aside by an upload that was cut off goes back to its recording. Files of
the last hour (FRESH_SECONDS) are left out: an upload writes the file first and its row afterwards.

    python manage.py cleanup_orphans                # report only
    python manage.py cleanup_orphans --delete       # delete metadata, files and empty folders without an owner
    python manage.py cleanup_orphans --empty-trash  # empty media/_trash/ (files are gone for good)
```

### `backend/eeg_api/management/commands/create_admin.py`

```text
The emergency exit if nobody can log in any more: creates an administrator, or makes an existing account one, with a new
password, unlocked and without a second factor. --username names the account, the password is always asked for.
```

### `backend/eeg_api/management/commands/demo_data.py`

```text
A complete demo study ("Emotionsstudie 2026"): two crossover groups, questionnaire, pages, devices, stimuli with generated
pictures and sounds, markers, subjects and sessions with answers, device setup, an EEG file and a presentation log.

    python manage.py demo_data            # create (stops if it already exists)
    python manage.py demo_data --reset    # delete and create again
    python manage.py demo_data --delete   # only delete

The demo is found by its names and only created while none of them exists, so it never touches data of the lab. Shared master data
(component types, the Unicorn, EEG channels, categories) stays. If creating fails, the database is rolled back and the files are
removed. The rows are made with the same helpers as those of the API (upsert_metadata_values, clone_metadata_group_instance).
```

### `backend/eeg_api/management/commands/make_test_xdf.py`

```text
Writes a synthetic XDF file into the LSL folder, to try out the import without LabRecorder and without devices:

    python manage.py make_test_xdf                     60 s EEG (8 channels) + heart rate + 6 markers
    python manage.py make_test_xdf --seconds 120
    python manage.py make_test_xdf --session 12        the markers are the triggers of session 12 that have an LSL
                                                       time -> the sync check finds all of them
    python manage.py make_test_xdf --no-footer         like a recording that was not stopped properly
```

### `backend/eeg_api/management/commands/restore_backup.py`

```text
Restores a backup of backup_data: database, media folder and recordings of the LSL folder.

    python manage.py restore_backup                    shows the backups and the folder they lie in
    python manage.py restore_backup <zip>              a path, or the name of a backup in that folder
    python manage.py restore_backup <zip> --yes        without the question
    python manage.py restore_backup --pending          carries out a restore scheduled in the app (services/system/backups.py);
                                                       every start of the app runs it before anything else

Close the app first (--force ignores that port 8000 answers). Everything is unpacked beside the current data and the database is
checked, then both are swapped by renaming. A damaged file, a full drive or a locked folder therefore changes nothing. What was there
is kept:
* the database as db_before_restore_<time>.sqlite3 beside it, then the file and its write-ahead files (-wal, -shm) are replaced;
* the media folder as media_before_restore_<time>, only if the zip contains media;
* recordings of the zip are added to the LSL folder, files that exist there stay. Whether they fit is checked right before the swap.
Is the backup older than the program, run manage.py migrate before the next start. A backup with a migration of eeg_api this program
does not know comes from a newer version and is refused (from_newer_program).

The unpacked database (db_unpacked_<time>.sqlite3) is the token of a restore: as long as it exists, the restore has not happened. If
the program was killed or the power failed, take_back puts the media folder back at the next start, or before the next restore by
hand, and removes the rest. A media folder that was already in its new place is set aside as media_restore_<time>, never deleted:
somebody may have worked with it. If a second start comes while the first one is still restoring in a closed window, it takes the
token away; the first one then stops before it changes anything, so the database is never replaced under a running app. Windows does
not rename a file that is open; then an empty db_unpacked_<time>.abandoned beside it says the same. With a PostgreSQL server there
is no token.

With a PostgreSQL server the database of the zip is brought up to date in a temporary copy, checked for values the
server would refuse, and then copied in one transaction; before that the current state is written as
eeg_backup_before_restore_<time>.zip. The media folders change places right before this transaction ends, so a shared
folder that cannot be renamed takes the database back as well. It is refused while other computers are connected.
```

### `backend/eeg_api/management/commands/server_check.py`

```text
First step of a start in server mode (tools/launch.py, start.bat): connection, shared folder and version. A problem is
told in both languages and stops the start, because working on without the server would split the data. Before an update
it writes the backup. --pending carries out a change scheduled in the app, --local goes back to the database file when
the server is lost.
```

### `backend/eeg_api/management/commands/support_info.py`

```text
Technical state of the installation for the help package (tools/support_package.py): versions, the state of the database, rows per
table. Numbers and names of tables only, never a row, a name of a person, an answer or the value of a setting.
```

### `backend/eeg_api/serializers/ordered_parts.py`

```text
Saving a list with an order: the components of a page, the pages of an appointment, the stimuli of a playlist. The list
is only replaced when the request holds it; a PATCH without it leaves the order alone.
```

### `backend/eeg_api/services/coded_error.py`

```text
Errors the web app translates: a code, an English text for logs and tests, and params for the placeholders. A service only gives
the class a name (class BandPowerError(CodedError)), so that a view can catch exactly its errors. TextParamsError turns the params
into texts, because the error answers of the import hold texts.
```

### `backend/eeg_api/services/accounts/audit_log.py`

```text
Who did what, for sensitive actions only, not for every change. log_action(request, 'export', details={'sessions': 12}) never
raises: an action must not fail because its log entry could not be written. A new action goes into ACTIONS and needs its text in
the locales (audit.actions).
```

### `backend/eeg_api/services/accounts/notifications.py`

```text
notify(user, 'questionnaire_released', {'study': 'Sleep', 'appointment': 2}, request=request)

Texts: templates/eeg_api/mail/<de|en>/<template>.subject.txt and .body.txt, in the language of the recipient. Passwords never go
into a mail. Every attempt is recorded as MailLogEntry; sending never raises, a broken mail server must not stop the action
that triggered the mail.
```

### `backend/eeg_api/services/accounts/two_factor.py`

```text
Second factor by TOTP (RFC 6238, SHA-1, 6 digits, 30 seconds) with the standard library, so no further package.
A code is valid one step earlier and later and only once (totp_last_step, changed with one conditional UPDATE). Wrong
codes count like wrong passwords; the counter is only reset after the second step, otherwise somebody with the password
could try codes for ever. Between the two steps the browser session holds only the account number, for five minutes.
Recovery codes are stored as hashes. must_set_up() is what AreaPermission asks when a role requires the second factor.
```

### `backend/eeg_api/services/addons/addon_manifest.py`

```text
The description block of an add-on: names, keys, types and the settings with their limits (normalize_setting, clean_settings),
shared by the add-ons for sessions (addons.py) and those of the analysis builder (analysis_addons.py).
```

### `backend/eeg_api/services/addons/addons.py`

```text
Add-on components: one html file, typically written by an AI from the template in the app (frontend/src/addons/aiTemplate.js) and run
sealed off in the session (frontend/src/utils/addons/addonFrame.js). What the file has to contain: docs/addons.md. The frontend
mirrors the checks below for the editor, the backend has the final word.

Outputs are stored like answers: every add-on component gets its own form ("Add-on: <name>") with one question per output plus
"Completed at" and "Duration (s)", so results appear in report, export, import and evaluation without extra code. These two get their
name in the language of the app when the component is made ("Abgeschlossen um", "Dauer (s)" in German) and keep it. A changed output
type gets a new question, the old answers stay untouched.

Component parameters (after clean_addon_parameters + sync_output_form):
    html (at most 300 KB), checksum (first 12 hex digits of sha256), manifest (normalized), settings (chosen values),
    media_asset_ids (pictures and sounds), require_complete, warnings, metadata_group_id (the form),
    outputs_map ({output key: question id}). The last two are never taken from the request.
```

### `backend/eeg_api/services/addons/analysis_addons.py`

```text
Add-ons of the analysis builder: one html file that gets a table, files or recordings and gives a table back. What the file has to
contain: docs/addons.md. The server checks it (size, the block eeg-analysis, the call eeg.analysis()) and keeps it
(models.AnalysisAddon), but never runs it. Things that cannot work in the frame (network, storage, dialogs) are notes, no errors.
```

### `backend/eeg_api/services/plain_xml.py`

```text
XML from uploaded files (Excel, XDF). A DOCTYPE is refused wherever it stands and in every encoding: with its entities a file
of 30 KB filled 2 GB of memory. Neither format uses one.
```

### `backend/eeg_api/services/addons/python_pack.py`

```text
The optional Python for add-ons: which files belong to it (resources/python_pack.json: address, size, SHA-256, written by
tools/python_bundle.py), fetching them on a click, taking them from a file, handing them to the browser. Every file is
compared with its checksum before it gets its name, whatever way it came; an interrupted download goes on with what
is missing. The files lie in EEG_PYTHON_DIR/paket-<number>; a new number replaces the old folder. The server never runs any of it.
Why from the official addresses and not from a release of this project: nothing to host, nothing to forget.
```

### `backend/eeg_api/services/analysis/analysis_cache.py`

```text
Results that need a whole recording file (band power, segment means) as small JSON files in <ANALYSIS_CACHE_DIR>/<kind>/. The name
is a hash of path, size and modification time of the file and of the parameters (stream, channels, markers, window, presentation
log, version), so a replaced file or new log entries give a new entry and nothing outdated is shown.

Only computed values, no names. At most MAX_ENTRIES (500) files per kind, unused ones go after MAX_AGE_DAYS (90) days, whenever a
new one is written. Not part of a backup. Deleting the folder is always safe, and a cache that cannot be read or written is
ignored; EEG_ANALYSIS_CACHE_DIR=off switches it off. No Django here.
```

### `backend/eeg_api/services/analysis/analysis_recordings.py`

```text
Recordings for add-ons of the analysis builder: the list of signals in the sessions of a study and the values of one signal as a
binary block (header, float64 times, float32 values per channel). JSON would be ten times as large. The header carries
signal, rate, unit, channels and markers, never whose recording it is. Times are seconds since the start of the file, with the
clock offsets of LSL, and never go back (in_time_order). Extra channels of the Unicorn (movement, battery, counter) are left out of an EEG.
Pulse can lie in two places: in the XDF file and in the database (live recording of the app). A session counts once: the file wins,
because it has beat intervals and the exact clock.
The name of a marker is the text of the presentation log without the part in brackets and "Start:".
```

### `backend/eeg_api/services/analysis/analysis_table.py`

```text
The data source "Questionnaire" of the analysis builder: one row per session, one column per question, the wide table of the export
(services/exports/export_rows.py) as JSON. At most 5000 sessions, `truncated` says when there are more.

A column is "number" when every answer given in it is a number (scales, numbers, the 0/1 columns of a multiple
choice, the ranks of a ranking), otherwise "text"; "007" stays text. Numbers are sent as numbers ("2,5" -> 2.5), empty answers as
null. Pulse and EEG need no code of their own: the browser takes the rows of /api/analysis/biosignals/.
```

### `backend/eeg_api/services/analysis/stats.py`

```text
Descriptive statistics for the study evaluation in plain Python: mean, standard deviation (sample, n-1), median, range, counts
(multiple choice: how many ticked each option), mean ranks, earliest and latest date. Tests are done in the analysis builder or
outside; every table is offered as CSV.
```

### `backend/eeg_api/services/analysis/study_analysis.py`

```text
The page "Study evaluation" for the answers of many sessions (GET /api/analysis/study/, parameters: views/analysis.py):

  progress    per group: subjects x appointments, each cell missing / empty (session created, nothing saved) / started /
              complete. Always over all sessions of the chosen groups and appointments: the date filter must not hide
              planned sessions
  questions   per question (forms of the session and added by hand): a summary per group x appointment (stats.py)

condition_question splits the questions by the answer to one question of the subject's or the session's additional forms (e.g.
"Handedness") instead of by group. Groups are pooled then, appointments stay apart; sessions without an answer form their own column.
Appointments are compared by their place in the design of today, so a moved appointment stays one column. The export keeps
the place on the day of the session.
```

### `backend/eeg_api/services/analysis/trigger_analysis.py`

```text
Compares the markers in an uploaded EEG file with the presentation log of the session (GET /api/recordings/<id>/trigger-analysis/):
did every marker arrive (matched / missing), are there markers nobody sent (extra), how regular is the timing (deviation of each
marker from a fitted line, in ms)?

The file and the log have different clocks (sample counter of the amplifier and the laptop). marker_alignment.align()
brings them together:
  1. the most frequent time difference between equal marker values gives a first offset,
  2. markers are paired with that offset (coarse window),
  3. a straight line  file_time = a + b * laptop_time  is fitted through the pairs (offset + clock drift) and the markers
     are paired again with the chosen tolerance.
If a second offset fits as well as the first (evenly spaced equal markers), the result is `unclear` and no names are
given: a wrong name would be worse than none. How long a marker takes from the laptop into the file cannot be measured without a
common clock.

Files: CSV/TSV with a header row (Unicorn Recorder: "... CNT, VALID, DT, TRIG"), BDF and EDF. A marker is a sample whose
value is not 0 and differs from the previous sample. Rate: from the column DT, else 250 Hz.
```

### `backend/eeg_api/services/exports/bids.py`

```text
BIDS export of many sessions (GET /api/export/sessions/?layout=bids): every recording with signals becomes EEG-BIDS 1.10. LSL
recordings hold EEG, markers and watch on one time axis; CSV, BDF and EDF go through their XDF copy (signal_files.py) and
bring their own time. Sessions without a recording are left out, the preview counts them.

    dataset_description.json, README.md, participants.tsv/.json
    sub-<identifier>/sub-<identifier>_sessions.tsv/.json
    sub-<identifier>/ses-<appointment>/eeg/sub-..._ses-..._task-<study>[_acq-<stream>][_run-<n>]_...
        _eeg.vhdr/.vmrk/.eeg, _channels.tsv, _eeg.json, _events.tsv/.json, _recording-<stream>_physio.tsv.gz/.json
    sourcedata/sub-<identifier>/ses-<appointment>/sub-..._ses-...[_run-<n>]_original.<ending>

Labels hold letters and digits only. The tables carry sex and age, never names or birthdays, but the headers of the original files in
sourcedata/ can: originals=0 leaves them out. The file writers are in bids_writer.py.
```

### `backend/eeg_api/services/exports/bids_writer.py`

```text
File writers of the BIDS export, without Django so they can be tested on their own.

  * EEG stream -> BrainVision core format (.vhdr header, .vmrk markers, .eeg data as 32-bit floats, multiplexed). Float32
    streams (Unicorn LSL) are copied value by value, other number formats are converted.
  * *_channels.tsv  name, type, units, status (from the channel check of the device setup)
  * *_events.tsv    the markers: sample = index of the nearest EEG sample (0 = first), onset = sample / sampling rate,
                    label from the presentation log. BIDS knows no gaps: a gap in the recording is named in the README
                    under "Problems", and later markers keep their sample
  * *_physio.tsv.gz other numeric streams (pulse of the watch). BIDS needs a fixed sampling rate, so irregular streams
                    are interpolated linearly onto a 1 Hz grid; the original file is in sourcedata/, so nothing is lost
  * PowerLineFrequency is always 50 Hz, EEGReference n/a: the app does not know them.

All times use the common time axis of the file, like the viewer (services/signals/xdf_data.py).
```

### `backend/eeg_api/services/exports/csv_output.py`

```text
One way to write a CSV file: BOM, CRLF, semicolon with decimal comma (German Excel) or comma with decimal point. A text that
begins like a formula gets an apostrophe in front; unguarded() takes it off when a file is read in again.
frontend/src/utils/files/csv.js does the same in the browser.
```

### `backend/eeg_api/services/exports/export_codebook.py`

```text
Explanation of the columns of the export: meaning, form, question, type of answer, possible values, what an empty cell means. The
fixed columns are listed in TABLES, the questions come from the frozen forms of the sessions; if a scale was changed between two sessions,
both versions are shown. Texts are English and translated with server_messages. A new column or type of answer needs its German text in
GERMAN; tests/forms/test_question_types.py finds one that is missing.
```

### `backend/eeg_api/services/exports/export_columns.py`, `backend/eeg_api/services/exports/export_rows.py`, `backend/eeg_api/services/exports/export_samples.py`, `backend/eeg_api/services/sessions/session_selection.py`

```text
The parts of the export of sessions:
  session_selection.py  which sessions the filters mean and which rows and people the user may see
  export_columns.py     names and types of the fixed columns
  export_rows.py        ExportRows loads everything in blocks and builds the rows of every table once. An answer is read with
                        the type and options its question had in the session (_as_asked), phase_order comes from the snapshot
  export_samples.py     values of live recordings and the markers of the presentations, row by row
session_export.py puts them into CSV, Excel or the ZIP.
```

### `backend/eeg_api/services/exports/session_export.py`

```text
Export of many sessions at once (GET /api/export/sessions/):

  layout     wide      one row per session, one column per question ("Form - Question")
             subject   one row per subject and group, the appointments side by side ("Appointment - Form - Question"). It
                       has no session_id but age_at_first_session, so the import can tell it from the wide table
             long      one row per answer (session, form, question, value), for R and Python
             zip       the three tables, codebook, device setups, file list, all recording files, live values, markers and
                       a README; with XDF recordings also analysis/ with its script
             bids      services/exports/bids.py
  file_type  xlsx, semicolon, comma; without it semicolon. The page asks for xlsx unless somebody chooses CSV. An answer that
             does not fit into a cell of Excel (32,767 characters) is refused with 400, never cut off
  complete=1 (completed sessions only), forms, sessions (ids), originals=0 (bids without sourcedata/), codebook=1 (explanation
  of the columns), preview=1 (only the numbers and the forms on offer), and the filters of session_selection.filter_sessions:
  event, group, page_group, subject, date_from, date_to, age_min, age_max

In a ZIP with Excel tables live values and markers stay CSV: they can be longer than a worksheet, and analysis/xdf_analysis.py
reads markers.csv.

Answers are labelled with the form name as it was frozen in the session. When a session uses the same form twice (before and after
a task), the component name is added, so both sets get their own columns. Practice studies are left out unless a study, group,
appointment or subject is chosen.
```

### `backend/eeg_api/services/exports/xlsx_output.py`

```text
Writes .xlsx files without an extra package: inline strings, numbers as numbers, dates as dates, header bold and frozen. Text is always
text, so no cell can become a formula. Texts up to 255 characters have the cell format "Text" (@), so Excel leaves them alone even when
somebody corrects them; for longer ones in that format Excel can show ####. Whole numbers with more than 15 digits are
written as text (session_export._typed), Excel would round them. xlsx_file([(sheet title, header, rows), ...]) -> open file. The
counterpart is xlsx_reader.py.
```

### `backend/eeg_api/services/forms/answer_search.py`, `backend/eeg_api/services/forms/required_forms.py`

```text
answer_search.py   which records have the answers somebody looks for (one or several rules, all or any of them). A date
                   is compared as a date, a number as a number, a choice as a whole word, everything else as text.
required_forms.py  which required forms are missing at the records of a table.
```

### `backend/eeg_api/services/forms/answer_values.py`, `backend/eeg_api/services/dates.py`, `backend/eeg_api/services/file_kinds.py`, `backend/eeg_api/api_errors.py`

```text
  answer_values.py   check a value against its question and store it (upsert_metadata_values), with the rules frozen in a session.
                     A whole number with a separator ("1.000") is refused, because nobody can tell what was meant.
                     upsert_metadata_values writes only what differs, refuses questions of other forms and returns the names of
                     the questions whose stored answer changed, for the audit log
  dates.py           age on a day, reading and writing days and moments
  file_kinds.py      endings of recording files, and the errors a damaged ZIP can raise
  api_errors.py      answer_for(exc): the exception handler of the API, turns a protected record, a record that is gone, a
                     request that is too large or a server that is away into JSON with a code or a readable reason
```

### `backend/eeg_api/services/forms/conditions.py`

```text
"Show only if ...": which questions of a form are asked.

shown_questions(definitions, answers) works on the frozen questions of a session as well as on database rows. A question is
shown if its condition is fulfilled AND the question it depends on is shown itself, so a chain disappears as a whole.
An unusable condition (question gone, option renamed, type changed) counts as none: asking too much loses nothing, asking too
little loses data. clean_condition and check_circles guard what a form may store. When an option gets a new name,
follow_renamed_options changes the conditions that ask for it (same number of options, only the words differ).
The same rules live in frontend/src/utils/forms/conditions.js and backend/eeg_api/resources/questionnaire.html (EEGLogic.shown);
the tests run all three on the cases of tests/golden/conditions.json.
```

### `backend/eeg_api/services/forms/form_columns.py`

```text
Names of the columns of a form in a table and the way back: "Form - Question", one column per option for multiple choice and
ranking, the component name when a form is used twice. Export and all imports of forms use it, so a file of the app can always
be read back.
```

### `backend/eeg_api/services/forms/form_exchange.py`, `backend/eeg_api/serializers/form_file.py`

```text
A form as a file: pass a questionnaire with all its questions to another lab or installation.

  form_file.py turns a form into a file and back. It stands beside the serializers because a question of a file goes through
  the serializer of a question:
    export_form(group)          -> dict, saved by the page as "<name>.eeg-form.json"
    read_file(data)             -> the checked content of such a file (FormFileError when it is none)
  form_exchange.py writes it into the database:
    plan(spec)                  -> what an import would do, nothing written (the page shows it first)
    import_form(spec)           -> the same, written in one transaction
  A copy of a form is both in a row: import_form(read_file(export_form(group))).

The file holds name, description, category and per question its name, category, type, settings (limits, options, options that stand
alone, scale labels), whether it is required and its condition, which names the earlier question by its number in the file. No
answers, no people, no ids of this installation. A form with conditions has version 2, one without keeps version 1, so
older installations refuse only what they would show wrongly.

Rules of an import, so that nothing of this lab changes:
  * a question that exists here with the same name and the same settings is used again (forms share questions);
  * a question with the same name but other settings is created as "<name> (2)", a form whose name is taken likewise;
  * categories travel by name and are created when missing. A question without one lands in "Aus Datei" / "From file",
    a form without one stays without one.
```

### `backend/eeg_api/services/imports/answer_files.py`

```text
What may be handed in as answers of the questionnaire for at home: answer files, a zip of them, saved e-mails (.eml, also inside
a zip or with a zip attached, forwarded ones too). Out of an e-mail comes the attachment with the answer, or the answer code in its
text (plain or HTML); nothing else of the e-mail is kept. Limits: MAX_FILES files, 30 MB per upload, 60 MB unpacked per request, no
zip inside a zip. Every file that cannot be used becomes a row with a code (take_home.problem.* in the locales).
```

### `backend/eeg_api/services/imports/import_columns.py`

```text
Assigning the columns of a foreign table before an import looks at it. Table reads the file, renames the columns with the
option "columns" ({"name in the file": "field or question"}, "" = leave out) and keeps the original names and cells.
describe() is part of every answer and of every refusal about a missing column: the columns nobody knows (with an example and
a proposal), the fields and questions to choose from, and the appointments when the file names none (option "page_group" sets
one for all rows). Proposals are never applied by the server. friendly() understands common ways of writing (Y/N, upper and
lower case, several options in one cell) only when the meaning is certain; codes such as A4 stay a mistake. A column counts as
known only when this import uses its field (used_columns): a remark in a list of subjects is named, not swallowed.
```

### `backend/eeg_api/services/imports/import_csv.py`

```text
Reading a table for the imports, without Django so it can be tested on its own. Files from Excel come in many flavours: UTF-8
with or without BOM or Windows-1252, separated by ";", "," or tabs. read_table accepts all of them and .xlsx (xlsx_reader.py);
column names are matched case-insensitively and with German and English aliases (COLUMN_ALIASES), so the export of the app, a typed
list and a BIDS table (participant_id, session_id) can all be read back.
```

### `backend/eeg_api/services/imports/import_result.py`, `backend/eeg_api/services/imports/import_sessions.py`, `backend/eeg_api/services/imports/import_values.py`, `backend/eeg_api/services/imports/import_subjects.py`, `backend/eeg_api/services/imports/import_answers.py`, `backend/eeg_api/services/imports/import_forms.py`, `backend/eeg_api/services/imports/import_table.py`, `backend/eeg_api/services/imports/import_templates.py`, `backend/eeg_api/services/forms/table_forms.py`

```text
The steps of an import, one file per question:
  import_result.py     ImportResult: what happened to every row, and the errors an option can cause
  import_table.py      TableImport: read every row, plan, save all plans in one transaction, keep the way back
  import_sessions.py   which session a row means (SessionMatcher), and creating a missing one. An identifier written exactly as in
                       the app wins; one that fits several subjects is an error, never a guess
  import_values.py     which question a column means, and what storing the values would change (ValuePlan). A decimal number that
                       only lost its digits after the 15th in Excel counts as unchanged
  import_subjects.py   people with their study and group
  import_answers.py    questionnaires in the wide format
  import_forms.py      values of a hand-added form, per session or per record of another table
  import_templates.py  the empty tables to fill in
  table_forms.py       the questions and values of hand-added forms, also used by their export
import_run.py only chooses the right one. The three imports with rows (people, questionnaires, forms) are subclasses of
TableImport: they only say how a row is read (read) and how its plan is saved (save_plan). The order around it stands once: nothing
is written before every row was read, one transaction, one undo record, one entry in the audit log.
```

### `backend/eeg_api/services/imports/import_run.py`

```text
The imports, counterpart of the export (POST /api/import/<kind>/, views/imports.py):

  subjects       identifier, gender, birthday, names, and their study and group, e.g. a recruitment list
  answers        questionnaire answers in the wide format of the export: one row per session, columns "Form - Question" (a form
                 used twice: "Form · Component - Question", a ranking: one column per option "Question [Option]" with
                 its rank). For paper questionnaires, an online survey or a corrected export. Can create missing sessions
  session-forms  values of one additional form per session, e.g. results of an analysis in MNE, EEGLAB or R
  table-forms    the same for every other table of the registry (stimuli, locations, studies, subjects ...): one row
                 per record, found by its id or name; the counterpart of GET /api/metadata/table-forms/

Rows are matched to sessions by session_id, by subject + appointment (+ group, + study), or by BIDS labels
(participant_id "sub-S001" + session_id "ses-Intro").

Every import is checked first (dry run): the answer lists each row with what would happen and its problems. Rows with a problem
are skipped as a whole, the others are saved in one transaction. Empty cells never delete anything. mode "fill" only fills
what is empty, "overwrite" replaces existing values with those of the file.
```

### `backend/eeg_api/services/imports/import_undo.py`

```text
Taking an import back: POST /api/import/<kind>/undo/ with the signed text the import returned ("undo"). The server stores nothing:
the text holds what was created and the old and new value of every change, works for the same account for one day and is left out
when it would be larger than 1.5 MB. A value goes back only while it is still what the import wrote; created sessions and subjects
go only while nothing hangs on them; every right is checked again. The answer counts what went back and names what stayed.
```

### `backend/eeg_api/services/imports/xlsx_reader.py`

```text
Reads the first visible worksheet of an .xlsx file without extra packages: a ZIP of XML files (Office Open XML, ECMA-376).
Numbers, text, TRUE/FALSE, the saved results of formulas and dates (numbers with a date format, written as YYYY-MM-DD,
YYYY-MM-DD HH:MM or HH:MM). Formatting, further sheets, merged cells and the formulas themselves are ignored. Rows keep their Excel
row number, so the check of the import names the same line as Excel.

Old .xls files and files protected by a password are no ZIP archives; they are refused with a clear message. Against "bombs": every
XML part at most MAX_XML_BYTES (40 MB) after unpacking, no DOCTYPE (plain_xml.py). No Django here.
```

### `backend/eeg_api/services/participants/enrolment.py`

```text
Self-registration: one code per study (Enrolment), any number of people (Registration). Consent text and fields of a link
never change, so the registration only stores when somebody agreed, not a copy of the text.

The number is counted up in the database before it is read (last_number = last_number + 1). That takes the write lock first,
so forty phones at the same moment get forty numbers on SQLite and on PostgreSQL. A declined registration leaves a gap; a
number is never used twice, the person in the room still has it on the phone.

The phone keeps a random token and asks with POST (a token in the address would end up in log files); the database holds
only its hash. Accepting switches the state with an UPDATE ... WHERE state = waiting: if two people of the team press at the
same moment, one of them gets a message and no second subject appears.

After accepting, the phone uses an ordinary invitation. own_session: the session only while it still belongs to this person,
so a phone never gets the code of somebody else after a session was assigned to another subject. Only the FIRST appointment
of the group is opened; if it has no page for the subject, no session is created and the team starts as usual. Opening a
later appointment would show questions too early. The next identifier continues the newest identifier of the study (P-012 ->
P-013), otherwise it starts with P-001.
```

### `backend/eeg_api/services/participants/invitations.py`

```text
A code opens the questionnaire of one session without an account. Behind it is one technical account without a password
(UserProfile.technical), shared by all invitations and hidden everywhere; which session may be used is in the browser
session (invitation) and is looked up again for every request, so a withdrawn or ended invitation stops at once. Ten
characters out of 31 (about 50 bits): guessing is hopeless, no lock needed. The code lies readable in the database so
the team can show it again; whoever reads the database has the answers anyway. keep_or_issue (links for many subjects) keeps the
code of an invitation that is still valid and only extends it. A completed questionnaire is closed: the
paper with the code could be found.
```

### `backend/eeg_api/services/participants/mail_drafts.py`

```text
Drafts of e-mails (.eml, X-Unsent: 1, no recipient) with the questionnaire for at home as an attachment. The app never asks
for addresses of subjects. Classic Outlook opens them as a draft, Thunderbird with "Edit As New Message", the new Outlook
not reliably.
```

### `backend/eeg_api/services/participants/participant_media.py`

```text
Who may open a file under /media/. The same rules as for the pages, because the address of a file can be copied:
  * subjects, invited people and the subject mode: only what the pages open to them show (their blueprint);
  * the team: recordings only with the right to see that session ("own only" counts too), nothing from the trash, other
    files with any right at all;
  * nobody before the start password is changed or a required second factor is set up.
The rules look at the first folder of the address. Other spellings of the same file (//, .., other letter case, short names
of Windows) are therefore refused or treated alike.
```

### `backend/eeg_api/services/participants/take_home.py`

```text
Questionnaire for at home, without an account, the app or internet. Three steps:

  1. make  -> build_file: one HTML file that works on its own. It carries the texts and questions of the session's subject pages
              (from the snapshot), the subject's identifier (never the name or the group), the study name and the number
              of the appointment.
  2. send  -> the team mails the file. The subject opens it in a browser, answers and gets an answer file (JSON) to send
              back, or an answer code (the same content as text) where attachments are refused.
  3. read  -> read_answer (take_home_answers.py): checks the answer against the session (key), validates every answer like the
              runner and saves it into the session's forms, as if it had been entered in the lab.

TEXT_BLOCK and METADATA_FORM components of pages the subject may see (scope ALL or SUBJECT) go into the file. Everything else needs
the lab computer; home_content lists it as left out, so the team sees what stays for the appointment.

What Session.take_home stores, and why the key is kept there: docs/datamodel.md. Text blocks come from an editor (HTML), but never
reach the file as HTML: text_nodes (rich_text.py) turns them into a tree of the few allowed elements, and the file builds its page
from that tree.

resources/questionnaire.html: the object TEXTS holds German and English. A key may appear only once per language: a second one with
the same name silently replaces the first. The file has two scripts: "logic" (EEGLogic) holds the rules without a page, the second
one draws. It starts after BROWSER_STORAGE_READY_MS, because the storage of a page opened as a file is not reliable before that
(DESIGN.md, section 6). What the second one uses as L.<name> has to be listed in the return at the end of EEGLogic.
```

### `backend/eeg_api/services/sessions/presentation_flow.py`

```text
Names of the switches of a planned course and the comparison of plan and run for the report. The length of the transition only
counts while transition markers are on in both.
```

### `backend/eeg_api/services/sessions/session_service.py`, `backend/eeg_api/services/sessions/session_blueprint.py`, `backend/eeg_api/services/sessions/session_progress.py`, `backend/eeg_api/services/sessions/session_report.py`

```text
What a session consists of and how far it is:
  session_service.py    freezes the questions of a session at its first start (ensure_snapshot), the values of one form, and the names
                        of the filled-in forms for report and export (form_names): places first, additional data gets "(2)";
                        answers without a place keep the form name of today in the export, as older exports had it
  session_blueprint.py  the pages with their blocks and questions as the runner needs them. `turn` is the number of this session
                        among those of its appointment (1, 2, 3 ...). Add-ons get it as eeg.session and rotate the order of
                        their stimuli with it. The id of the session would not do: appointments share the numbers
  session_progress.py   SessionProgress counts pages, forms, recordings and markers for many sessions with few queries. A question
                        deleted since the snapshot is not asked for any more (still_asked in snapshots.py), or the page could never
                        end. A form deleted since (only a finished session lets go of it) is neither shown nor waited for
                        (has_lost_its_form): the runner could not load it and stayed on its page. needed_devices: planned at the start and still in the plan by the same row
                        earlier_runs: presentations from before a restart do not count as progress, but the session cannot be
                        discarded any more, so the list has to offer "delete"
  session_report.py     the answers, documents, devices and runs for the report
```

### `backend/eeg_api/services/sessions/open_sessions.py`

```text
open_sessions_needing(template): the sessions that are neither complete nor finished and whose snapshot needs this question, form,
playlist or marker group (needed_templates in snapshots.py). An upload component is needed until its file is there, even after the
session was finished. views/base.py blocks the delete with it. Sessions of one appointment share
their snapshot except for its time, so every version is read only once: about 0.3 s with 2400 sessions in SQLite, 0.5 s in PostgreSQL.
```

### `backend/eeg_api/services/sessions/reassignment.py`, `frontend/src/components/domain/sessions/SessionSubjectDialog.vue`

```text
A session that ran under the wrong identifier goes to the right subject. Only Session.subject changes (and the phase, see below):
everything a session holds hangs on its number, and report, export, BIDS and evaluation read the identifier from the subject. Files
keep their names. New code must never copy the identifier or the subject into a row of a session.

_place_for      the appointment of the new subject with the same page group, and the session they already have there. With one the two
                swap, without one the session moves. Otherwise NotPossible: same, no_group, no_appointment, no_right
                (views.sessions.reassign.problem_* in the locale files)
_give           moves one session. In another group also the phase, the group and order in the snapshot and the planned rows of the
                devices (same device model, else none). Pages and answers stay what the subject saw. Invitations are deleted: the
                code is on the phone of the former subject. A file for at home stays valid for whom it was made (made_for in
                Session.take_home), so assigning back makes it valid again
reassign_session  one transaction, both sessions locked in the order of their numbers. `from` and `swap` are what the dialog showed:
                of two people who click at once the second gets a 409, and a swap is never taken back by a second click. For a
                swap one session points to a subject that does not exist (minus its own number) until the other has moved, because
                (subject, phase) is unique; the foreign keys are checked at the end of the transaction, in SQLite and PostgreSQL
require_shown_subject  the runner sends whom it shows (X-Session-Subject: <session>:<subject>, composables/useSessionSubject.js) with
                every request. If the session belongs to somebody else by now, answers, confirmations, notes, uploads, device setups and
                the end of the session are refused (409 SESSION_REASSIGNED), and the page asks before it goes on. Answers stay on the
                page. A running presentation or recording does not ask: it belongs to the person in the room and moves with the session

The list reads a session again before it is continued or invited (ifStillTheirs in views/sessions/SessionsView.vue), because a list
that is open since the morning may still show the former subject. `turn` of the blueprint counts the sessions of an appointment, so it
can change for open sessions when one moves to another group, as it does when one is deleted.
```

### `backend/eeg_api/services/sessions/snapshots.py`

```text
Session.snapshot and DeviceInstance.device_snapshot: what is copied and why is in docs/datamodel.md. Every snapshot carries
schema_version; a change of the format raises it, and old rows still have to be read.

places(snapshot) walks through the components with their repeat (0 = first time in the appointment). A place is
(component id, repeat); snapshot_form_components and snapshot_document_components are keyed by it. label is the name of a form in
report and export: with the component if several components show the form, with the page if one component stands on several.

placed_pages(snapshot) gives the same page by page. phase_snapshot(phase) shows what a new session of an appointment would hold.
```

### `backend/eeg_api/services/signals/biosignal.py`

```text
Live values (pulse and other slow signals) recorded during a session without LSL. Time base is the lab laptop: the browser stamps
every sample when it arrives, the presentation stamps every marker (TriggerEvent.client_time) with the same clock, so both fit on one
axis of seconds since the stream started. Precision is that of the device link (Bluetooth, WebSocket: typically 10 to 100 ms), good
enough for the mean pulse per stimulus block, not for EEG. The mean of a recording goes over the time (hold_seconds).

biosignal-streams/<id>/samples/ takes the values in batches, stop/ ends the recording, data/ returns signal and markers on one axis.

A batch that is sent again after a lost connection is stored once: comparing and saving happen in one transaction with the stream locked,
because the first request may still be at work.
```

### `backend/eeg_api/services/signals/channel_names.py`

```text
Which channels are no EEG: trigger, counter, battery, time, movement, status. One list for band power, add-ons for recordings,
the reader of CSV/BDF/EDF and the trigger analysis.
```

### `backend/eeg_api/services/signals/eeg_bands.py`

```text
EEG band power between two markers and over the whole recording, for up to 8 channels of one regularly sampled stream. The segments
are those of the viewer (xdf_data.py). Shown in the report (recordings/<id>/xdf-bands/) and used by the study evaluation.

Method (Welch): every segment is cut into windows of `window_s` seconds (default 2 s = 0.5 Hz resolution) that
overlap by half; each window loses its mean, is weighted with a Hann window and transformed (FFT); the power
spectra of the windows are averaged. Band power = area under the spectrum between the band edges (absolute, in
the squared unit of the signal, µV² for the Unicorn); relative = share of the power between 1 and 45 Hz (the
five bands together). Windows with a missing value (NaN, signal lost) are left out; a segment shorter than one window has no value.
The values keep the order of the file even when the time stamps tremble (in_time_order): sorting them by time would mix two blocks and
turn mains hum into beta and gamma.

A description for the overview: no filter besides the mean removal, no rejection of artefacts (blinks, movement). Published analyses
use the script of the export (MNE-Python). No Django here; without numpy it raises BandPowerError('NUMPY_MISSING').
```

### `backend/eeg_api/services/signals/frequency_bands.py`, `backend/eeg_api/services/signals/shown_stimuli.py`, `backend/eeg_api/services/signals/signal_markers.py`, `backend/eeg_api/services/signals/signal_statistics.py`, `backend/eeg_api/services/signals/stimulus_conditions.py`, `backend/eeg_api/services/signals/xdf_samples.py`

```text
From the file to the numbers of the study evaluation:
  xdf_samples.py        samples of an XDF stream in blocks, missing samples and gaps, factor to microvolts. in_time_order: with a
                        fixed rate the order of the file stays and the time never falls, only without a rate the values are
                        sorted. hold_seconds: without a rate a value counts for the time until the next one (at most 3 s, the
                        last one as long as the one before it). A belt sends a value per beat, so a plain mean would be too high
  signal_markers.py     markers of a stream with their names, disturbances and what they exclude
  frequency_bands.py    the bands in use: the classic ones or those of the lab (at most 12)
  shown_stimuli.py      follows a stimulus through the names of its markers, from "Start: name" to "End: name", and says which
                        segments count: from "Trans End" to "Trans Start Next" if there is time between them, else all, never a pause
  signal_statistics.py  segments of all sessions as rows (biosignal_segments) and their summary per marker x group x appointment.
                        A marker that occurs several times in one session counts once, with the mean of its segments. With
                        condition_question the answer to a question of the stimulus' form (e.g. "Valenz") takes the place of the
                        marker. Then the parts of one stimulus become one value, weighted by their samples (without a fixed rate
                        by their time), and `segments` counts stimuli. Whoever has a recording but no value for a condition that
                        others of the same group and appointment have is named (note_missing_people)
  stimulus_conditions.py  which segments count for which condition. The name of a stimulus decides, without a name the code: first
                        in the playlist of the appointment (there a stimulus without an answer makes a code ambiguous, and one
                        without a code of its own counts under the start marker of the group), then among all stimuli with an
                        answer. A file without any name gets "Start", "End", "Trans End" ... from the marker
                        group of the component (labels_from_codes) if the end marker of the group occurs in it. A stimulus without
                        its end marker was stopped and is left out with a warning. A transition as long as the stimulus (the app
                        cuts it to half the duration) leaves no time in between: the whole stimulus counts, with a warning. A
                        marker with the bare name of a stimulus gives the condition to the one segment it begins.
                        settle_repeated_runs: a marker knows its run (label_markers for XDF, _name_markers for tables). If a
                        complete run of a component (without a component: of a playlist) has values, its stopped runs do not count
eeg_bands.py calculates the power, services/analysis/analysis_cache.py keeps the results per file.
```

### `backend/eeg_api/services/signals/lsl_import.py`

```text
Recordings from the incoming folder (XDF of LabRecorder, CSV, BDF, EDF) or uploaded from the browser -> Recording of a session.
XDF becomes type LSL, tables and BDF/EDF become EEG, or HEART_RATE if they only hold pulse or ECG. A file without readable
signals is refused and stays where it is. If the appointment has exactly one free upload place, the file fills it.

* The incoming folder is settings.EEG_LSL_INCOMING_DIR; the engine tells LabRecorder to write there. Imported files are moved to
  <incoming>/imported/, never deleted, so the list only shows what is new and the original stays as a backup.
* metadata: stream list etc. from xdf.py, plus a synchronisation check: every marker of the session that the engine also pushed over
  LSL (TriggerEvent.lsl_time) must be in the file with the same value and the same time (within 1 ms). If the file holds the
  marker streams of several lab computers, the one with the most matches counts.
* in_use: changed in the last 3 s, or another program holds the file open. Windows may write down the time of the change only when the
  file is closed, so the time alone would call a running recording finished. Renaming a file to its own name changes nothing and is
  refused there (error 32) as long as somebody has it open, also when the app itself is just reading it for another page.
```

### `backend/eeg_api/services/signals/marker_alignment.py`

```text
align(): finds the shift between the markers in a file and those the app sent, even when some are missing on one side, and says
which belong together (the steps: trigger_analysis.py). MATCH_WINDOWS_S: the first round may be 0.5 s off to find the shift, the
next two only 0.1 s, otherwise one missing marker in a series every 0.5 s bends the line.
If the file fits two runs equally well (a stopped run is the beginning of the complete one), the run counts whose markers are all in it.
```

### `backend/eeg_api/services/signals/recording_match.py`

```text
Which session does a recording belong to? Only a clear answer counts: exactly one identifier in the file name plus the name or
number of the appointment, or the day of the recording if the subject had one session on it. File names of the own LabRecorder
remote control carry the session number. Identifiers match as a whole (VP1 not in VP12). `named` lists the identifiers of the
file name for the warning about somebody else's recording; short numbers are left out. The sessions are read when the first
file is matched, so an empty folder costs nothing.
```

### `backend/eeg_api/services/signals/signal_files.py`

```text
CSV, BDF and EDF as if they were LSL recordings: the file is translated once into XDF, and every evaluation (viewer, band power,
study evaluation, add-ons for recordings, BIDS) reads that copy. One translation instead of a second reader in five places.

* The copy lies in the analysis cache (folder signals). Its name has two parts: a hash of the path, and a hash of size and time of
  the original. It can be deleted at any time. The access time decides what goes first above 4 GB and what goes after 90 days;
  the change time stays, because it is part of the key of the band power cache.
* forget(path) removes the copies of one original. trash.py calls it, so no EEG stays behind when a recording is deleted.
* CSV: EEG columns are recognised by name (EEG 1, Fz, PO7 ...). Without any the file stays a plain file (NoSignalFile), so a list
  of subjects uploaded by mistake raises no alarm. Any delimiter but "," means decimal commas. A channel without any value and a last
  line that was cut off are left out.
* Rate of a CSV: a time column (mean of its steps, steps back included, so rounded, bundled and trembling times work; unit from
  their size), else counter or DT of the Unicorn Recorder with 250 Hz. With a time column every piece of 2 s starts at its own
  measured time, so a clock that runs a little off stays in step with the markers. Lost samples (a jump of the counter) become a
  gap in time, not a shorter recording.
* BDF/EDF: 24 or 16 bit, EDF+/BDF+ annotations and gaps (+D), a STATUS or TRIG channel as markers, units into microvolts.
  Channels of different rates become different streams.
* Movement goes into a stream of its own; battery, counter and validation are left in the original.
* The files have no LSL clock. The names of the markers therefore come from marker_alignment.align with the log of the session.
```

### `backend/eeg_api/services/signals/signal_tables.py`, `backend/eeg_api/services/signals/signal_records.py`, `backend/eeg_api/services/signals/signal_writer.py`

```text
Reading measurement files that are no XDF, for signal_files.py:
  signal_tables.py   text tables (Unicorn Recorder and others): columns, time or counter column
  signal_records.py  EDF and BDF with their header, records and status channel
  signal_writer.py   writes what was read as XDF, so everything after it knows one format only
```

### `backend/eeg_api/services/signals/xdf.py`

```text
Reader for XDF files (Extensible Data Format, written by LabRecorder).

Only what the framework needs for its metadata, without extra packages: the stream list (name, type,
channels, rate, source), sample counts, first/last timestamps, clock offsets and the values of string
(marker) streams. Numeric samples are not loaded; they are only walked through when a stream footer is
missing (recording interrupted). A damaged file is read up to the damage and says so (`truncated`). The offset between
two clocks is a line through all measured offsets (clock_slope, clock_center), so a clock that runs a little faster stays
in step for hours: common_time(stream, moment). PARSER_VERSION goes up when the stored metadata change; they are read again
on the next look. A header can claim anything: impossible numbers of channels or rates count as 0, since a file with -1
channels never came to an end. The footer of a stream without values holds 0 or -1 as its times: they are ignored. Format: https://github.com/sccn/xdf/wiki/Specifications

File layout: "XDF:" then chunks [NumLengthBytes (1|4|8)][Length][Tag uint16][Content (Length-2 bytes)]
  1 FileHeader (XML)            2 StreamHeader (uint32 StreamID + XML)
  3 Samples (StreamID + data)   4 ClockOffset (StreamID + double collection time + double offset)
  5 Boundary                    6 StreamFooter (StreamID + XML)
```

### `backend/eeg_api/services/signals/xdf_data.py`

```text
Content of one stream of an XDF file for the viewer in the session report.

The samples of one numeric stream are read in a single pass and reduced to a fixed number of time buckets (min / max / mean per
channel), so even a long EEG recording becomes a small JSON answer. Every sample is used (numpy, in blocks). Values are shown in
microvolts when the stream names its unit (microvolt_factors). Gaps are found by the time stamps and by missing values
(find_gaps, missing_samples) and are never bridged. for_display() shortens long lists only for the screen; downloads and
evaluations get everything.

Segment means: the mean of every shown channel from the start of the stream to the first marker, then from marker to marker, the last
one up to the end. In a stream without a fixed rate a value counts for the time until the next one (weighted_blocks reads such a
stream as a whole, since late values can stand further down in the file); `weight` is that time, otherwise the number of samples. With `start` / `end` only that part of the stream is drawn (zoom); the segment means always cover the whole
stream, so the table does not change while zooming.

All times are seconds on the common time axis of the file (0 = first sample of any stream), like "rel" of the markers in the
recording metadata (xdf.py).

Disturbances: with `exclude` = {'text', 'buffer'} the markers whose text contains `text` (e.g. "Disturbance", the keys of the template
"Disturbance markers") start no segment. The time from such a marker to the next one that says "Ende", "end" or "stop", and `buffer`
seconds before and after, is left out of the segment it lies in. Without an end only the buffer around the marker is left out.
```

### `backend/eeg_api/services/signals/xdf_writer.py`

```text
Minimal XDF writer: synthetic files for the tests and make_test_xdf, and the XDF copies of signal_writer.py.
```

### `backend/eeg_api/services/studies/copies.py`

```text
What a copy holds:
  component    type, settings, category, description. An add-on gets its own results form (the answers of the
               original and of the copy stay apart); media stay the same files of the media library.
  page         name, scope, category, description and the same components in the same order (shared, not copied:
               change one and both pages change).
  appointment  name, category, description and the same pages in the same order (shared).
  study        the design: description, category, location, dates, logo, poster, gallery, appointments, groups with
               their appointments in order, the device pool with the settings of every appointment, the study
               roles and the additional forms of the study. Never subjects, sessions, recordings or who works
               in the study: a copy starts empty.

Name of a copy: "<name> (Kopie)", "<name> (Kopie 2)" ..., the first that is free.
```

### `backend/eeg_api/services/studies/deletion.py`

```text
Delete preview: GET /<resource>/<id>/delete-preview/ says what goes with the row, which links are only cut, what blocks the delete
(PROTECT / RESTRICT, or an extra rule of the view), how many files are affected, whether research data is (`severity: high`), and for
sessions the phrase to type. Django's own deletion Collector computes the cascade, so the preview always matches a real delete.
Single values and marker entries have no name that says anything, so they are only counted (ONLY_COUNTED).
is_untouched(session): nothing hangs on the session and nobody wrote or released anything, so discarding it loses nothing.
```

### `backend/eeg_api/services/studies/learning.py`

```text
"Clean up the learning path": removes what the hands-on tours made (frontend utils/help/tours.js, LEARNING_PATH and ADMIN_PATH). The user
builds real entries there; the tours suggest names that start with "Learning path" / "Learning path" and identifiers that start with "LP-".

  * Only entries this account created itself and only with the prefix: an entry the user named otherwise stays as a real entry.
  * Roles, form categories and locations have no creator: they need the prefix, the right to edit that area (roles: administrator) and
    must be unused.
  * Whatever something outside the learning path still uses stays and is reported.

GET lists the counts (the page asks before it deletes), DELETE removes them. tutorial_state(profile) is what the app knows of the
tours of an account (views/tutorial.py and auth/me).
```

### `backend/eeg_api/services/studies/my_studies.py`

```text
GET /api/events/mine/ for the start page. Own = created by me or a study role that is still valid; without any own study
all visible ones, so nobody faces an empty page. Newest activity first: the study itself, its sessions, recordings,
presentation runs and saved answers. The date of creation would put a study of last year to the end while it is being
measured today. The progress is not part of this answer: the page asks the roadmap of each study one after the other, so
the list is there at once however large the studies are.
```

### `backend/eeg_api/services/studies/practice.py`

```text
The practice study of the tours, one per account, so several people can practise at the same time.

Everything it creates carries the account name ("Übung: Fragebogen (anna)", identifiers "UEB-anna-1") and is remembered in
UserProfile.tutorial['practice'], so "Delete practice study" removes exactly these rows again, with the sessions done while
practising. Shared things it may create once (component types, the categories "Fragebogen" / "Probandenangabe") are kept.
The texts come in the language of the account (TEXTS): an English account gets "Practice: Questionnaire (anna)" with English
questions. Deleting knows both prefixes, so a practice study made before a change of language goes as well.

One group with one appointment (welcome text + a short questionnaire), two subjects and one finished session, so the evaluation has
something to show. The account gets a study role in it (studies + sessions up to delete), so also an experimenter whose rights
are limited to other studies can practise starting a session.
```

### `backend/eeg_api/services/studies/roadmap.py`

```text
The signpost of a study:
GET /api/events/<id>/roadmap/   ->   {'event': {...}, 'next': 'subjects', 'steps': [{'key', 'state', numbers}]}

Steps in the order somebody without experience needs them:
    design     groups with appointments that have pages
    subjects   subjects assigned to the study
    devices    devices in the device pool; optional, a study with questionnaires only needs none
    sessions   one finished session per subject and appointment of its group
    evaluate   evaluation and export, possible as soon as one session is finished
state: 'done' | 'next' (the one to do now) | 'open' | 'optional' | 'ready'
A step with something left over (a group without an appointment, an appointment without pages, a subject without a group)
is 'open' and says so in numbers, but it does not hold back the next step.
Everything is read in a fixed number of queries, however many sessions the study has.
```

### `backend/eeg_api/services/studies/starter.py`

```text
The two devices of a new installation, Unicorn and Smartwatch, so nobody has to enter eight channel names in the right order (it is
the order of the columns in a recording) before the first study. Added with the first administrator (views/auth.py: SetupView), not
by a migration: that would also put them into every test database and into databases of labs that have their devices under names of
their own. The demo study brings them as well when it comes first. Only a database without any device model gets them; afterwards
they are ordinary entries.
```

### `backend/eeg_api/services/studies/templates.py`

```text
Ready content a lab adds with one click ("From a template"). Each pack is a set of ordinary entries afterwards. Rules:
  * nothing is added twice: a pack whose main entry exists (same name, German or English) counts as added, and adding again
    never changes what a lab made of a template;
  * the names come in the language of the account that adds them;
  * the rights are those of the pages (PACKS): forms need "metadata: edit", texts "studies: edit", the consent both, markers
    "triggers: edit".

The questions are written for this project. Published questionnaires have authors and licences; a lab enters them itself.
The disturbance markers are found again by the word "Störung" / "Disturbance" (signal_markers.split_disturbances).

An experiment (EXPERIMENTS) is one appointment with everything a measurement needs: a welcome text, the short form "Befinden
jetzt", the device setup, a ready task and the page where the team uploads the recording. Groups, devices and subjects are set in the
study as usual. The code of the task comes from the page, because the tasks live with the other add-ons in the frontend
(src/addons/tasks); the server checks it like every add-on.
```

### `backend/eeg_api/services/system/backups.py`

```text
Backups in the app (Verwaltung -> Sicherungen): list, make, download, delete one made by hand, schedule a restore. The zip is the one
of manage.py backup_data. A database cannot be replaced while the server uses it, so the page only leaves restore_pending.json
in the backup folder; the next start carries it out before anything else (manage.py restore_backup --pending) and leaves
restore_last.json, which the page shows. That file says "interrupted" from the beginning of a restore until its end, so one that was
cut off is told as well. A name always has to be one of the listed backups, never a path.
reminder_days(): the start page reminds after 7 days, or after twice the interval of the automatic backup if that is longer.
```

### `backend/eeg_api/services/system/portable.py`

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

### `backend/eeg_api/services/system/retention.py`

```text
How many days the audit log, the outbox and the trash are kept (0 = for ever, else 30 to 3650), set under Verwaltung -> Protokoll &
E-Mails. In the trash the day of the deletion counts, but never a day before trash_counts_from: the day of the update, or the last
time _clock_jumped() found a gap of 30 days or more between two days of use, or a clock that went back. A wrong clock therefore cannot
empty what was deleted today. The saved .eml file of an outbox entry goes with it. cleanup_logs applies it at every start, or the button on the page. The clean-up
itself is written to the audit log after the deletion, so that entry is kept.
```

### `backend/eeg_api/services/system/server_link.py`

```text
Verwaltung -> Server & Rechner: test a connection, create database and user, schedule the change, carry it out.

The change waits in server_pending.json like a restore: it runs at the next start, before anything uses the
database (carry_out_pending). transfer = backup, migrate on the server, restore the backup there; connect = only
switch; local = back to the file, optionally with a copy. server.json is written last, so a failure leaves everything
as it was; server_last.json tells the page what happened. The steps on "the other" database run in a process of their
own whose environment points there.

transfer only goes to a server without studies, subjects, sessions, forms and stimuli. The password never leaves the
backend; the page only learns that there is one, and a stored password is only reused for the same address and user.
Errors carry a code, the texts are in the web app (locales, server.problem) and in server_check.py for the console.
```

### `backend/eeg_api/services/system/support.py`

```text
Two tools of the console as buttons in the app: the help package (tools/support_package.py) and the demo study (manage.py demo_data).
Nothing of the request reaches them: the help package is the fixed tool, the demo study one of three fixed calls.
```

### `backend/eeg_api/services/system/system_check.py`

```text
System check: the part of the test centre that works in every copy, also in an installed one, which brings no tests. Program and
version, database (also rows that lost their parent), files (missing, or a recording with another size than at its upload), data folder and free space, backups, the engine with LSL, LabRecorder. Nothing is changed or started; each check
says ok, warn, error, note or skipped and the numbers it found, the page words them in both languages.
```

### `backend/eeg_api/services/system/test_centre.py`

```text
The tests of the project, reachable from the app: the last runs (the folders tools/run_tests.py writes to test-results/, read from
their summary.txt) and a button that opens the test page (tools/test_runner_window.py). On Windows it opens as a window of its own
that stays open when the app is closed, so the start probe, which needs a closed app, runs from it too. Elsewhere it opens in a tab.

The server starts a program here, so:
  * only the fixed command "pythonw tools/test_runner_window.py" (no parameter comes from the request),
  * only with the right "test_centre: edit" and only for requests from this computer (the view checks both),
  * only in the project folder: an installed copy brings no tests (installation.json marks it).
```

### `backend/eeg_api/views/analysis.py`

```text
Study evaluation, right "reports: view". Filters as in the export, event is required.

    GET /api/analysis/study/?event=<id>
        &download=progress|questions -> CSV
        &condition_question=<question id>&condition_from=subject|session -> per answer to that question instead of per
        group; the answer lists the possible questions (questions.condition_questions). Conditions from the forms of
        subjects need "subjects: view", as those forms do
    GET /api/analysis/biosignals/?event=<id>&stream_type=HeartRate&channel=0
        -> means between two markers per session (rows) and their summary; &download=1 -> CSV
        &measure=band&band=alpha&relative=1|0 -> band power of one band instead of the mean (EEG)
        &measure=bands -> the same and every band as a column of its own (band_<key>)
        &condition_question=<question id> -> summary per answer to that question of the stimuli's forms instead of per
        marker (services/signals/signal_statistics.py); the answer lists the questions (stimulus_questions)
        &exclude=<text>&exclude_buffer=<seconds> -> leaves out disturbances (services/signals/xdf_data.py), buffer 1 s
        available lists the stream types that occur, with channels, files and highest rate
    GET /api/analysis/bands/ -> the frequency bands in use
```

### `backend/eeg_api/views/analysis_builder.py`

```text
Analysis builder:

/api/analysis/recipes/, addons/      saved analyses (AnalysisRecipe) and add-ons (AnalysisAddon), area "analyses", own work
                                     (permissions.py): everybody who may read them builds own ones, only the author or
                                     "analyses: delete" changes or deletes one (403 OWN_RECIPES_ONLY)
                                     addons: POST/PATCH {html}; the server takes name, kind and settings from the file. An
                                     add-on for recordings needs "recording_addons: edit"
GET /api/analysis/table/?event=<id>  the source "Questionnaire" (services/analysis/analysis_table.py), "reports: view"
GET /api/analysis/recordings/, recordings/<key>/   the recordings of a study and the values of one
                                     (services/analysis/analysis_recordings.py), "recording_addons: view"
GET /api/analysis/python/, python/needs/, python/files/<name>, python/export/   the optional Python package, "analyses: view"
POST /api/analysis/python/change/    {action: download | cancel | remove} or a file, "settings: edit"

The steps of a recipe run in the browser (frontend/src/utils/analysis/). The server checks only their outline: at most
MAX_STEPS objects with a known "type", the data source first and once, at most MAX_JSON characters.
```

### `backend/eeg_api/views/auth.py`

```text
Login, own account, subject mode. Accounts and roles of others: views/users.py.

public (no login):
auth/state/            GET     login state + "no account yet" (first start); sets the CSRF cookie
auth/setup/            POST    create the first administrator (only while there is no account)
auth/login/            POST    {username, password}; after 5 failed attempts locked for 5 minutes (both can be set)
auth/login/code/       POST    {code} second step with the second factor; DELETE goes back to the first
auth/sso/              GET     login with the account the web server in front names (docs/university-login.md)
auth/join/             POST    {code} opens an invitation
auth/enrol/, auth/enrol/status/   POST   self-registration and its state on the phone

logged in:
auth/logout/           POST
auth/me/               GET/PATCH     own data (first and last name, language, preferences)
auth/change-password/  POST          {old_password, new_password}
auth/two-factor/       POST          switch the second factor on or off, new recovery codes
auth/pin/              POST          {password, pin} PIN to leave the subject mode ('' removes it)
auth/meta/             GET           areas and levels for the role editor
auth/kiosk/start/      POST          {session, scope} lock this browser to the runner of one session (scope: SUBJECT, ALL or ADMIN)
auth/kiosk/exit/       POST          {secret} PIN or password of the logged-in user
auth/view-as/          POST          {role: <id> | null} administrators: look at the app as one role
auth/directory/        GET           active staff accounts (id, name) for the study staff list

A wrong password or code counts towards the lock everywhere, also in an open login (own account, PIN, second factor, end of the
subject mode): otherwise somebody at a screen left open could guess the password without a limit. The open login itself stays.
```

### `backend/eeg_api/views/backups.py`

```text
Area "backups": view = the list, edit = make and download a backup (the zip holds all data of the lab), delete = delete a backup
and schedule or cancel a restore (it replaces every entry). Every action is written to the audit log, a download too.

    GET    admin/backups/                      the backups, free space, a scheduled restore, the last restore
    POST   admin/backups/                      {media: true|false} -> a backup now (201)
    GET    admin/backups/<name>/download/      the zip
    DELETE admin/backups/<name>/               a backup made by hand
    POST   admin/backups/<name>/restore/       {confirm: <name>} -> schedule the restore for the next start
    DELETE admin/backups/restore/              cancel it

Errors: 400/404 with {error_code: 'BACKUP', code, params, detail}; the page translates `code` (backups.problem.*).
```

### `backend/eeg_api/views/client_errors.py`

```text
Unexpected JavaScript errors of the app (frontend/src/utils/system/errorReport.js), written to backend/logs/backend.log as lines
starting with "Browser error": a page that breaks on a tablet in the lab leaves a trace.

POST /api/client-errors/  {message, source, info, path, stack}
  -> 204, always (reporting must never cause another error message in the browser).
Every logged-in browser may report, also in subject mode. The five fields are cut to a fixed length and lose their line breaks (a
report cannot fake further log lines). At most REPORT_LIMIT reports per account within REPORT_WINDOW seconds are written.
```

### `backend/eeg_api/views/form_exchange.py`

```text
GET  /api/metadata/groups/<id>/export/     the form as "<name>.eeg-form.json" (metadata: view)
POST /api/metadata/groups/<id>/duplicate/  a copy "<name> (2)" with the same questions (metadata: edit)
POST /api/metadata/form-import/            {"content": <the file's JSON, object or text>, "dry_run": true|false}
                                           dry_run -> what would be created; else it is created (metadata: edit)
```

### `backend/eeg_api/views/imports.py`

```text
POST /api/import/<kind>/            file, mode=fill|overwrite, dry_run=1 (default: only check), event, group (subjects: default
                                    study and group), group_id and model (forms), create_sessions=1 (answers), columns and
                                    page_group (import_columns.py), failed_rows=1 (only the rows with mistakes)
POST /api/import/<kind>/undo/       takes an import back (import_undo.py)
GET  /api/import/<kind>/template/   empty CSV template (answers: ?event=&group=&page_group=, with create_sessions=1 also the
                                    planned appointments without a session; session-forms: ?group_id=&event=)

kind = subjects | answers | session-forms | table-forms. Rights: "import: edit", and per kind: subjects -> "subjects: edit" (names and
birthday also "personal_data: edit", assignments "studies: edit"); answers and session-forms -> "sessions: edit" for the study and
group of every session; table-forms -> "edit" of the area of the table (permissions.MODEL_AREAS), studies per row.
```

### `backend/eeg_api/views/lab_guides.py`

```text
/api/lab-guides/: short guides the lab writes itself. Everybody who works with the app reads the published ones (public_read),
"guides: edit" writes them and sees the drafts, "guides: delete" deletes them.

The text is Markdown kept as plain text. The server never renders it; the browser does, with the renderer of the
manual (frontend/src/utils/help/markdown.js escapes everything, DOMPurify cleans the result).
```

### `backend/eeg_api/views/lsl.py`

```text
lsl/incoming/   GET   files waiting in the LSL folder, with their streams and the session they fit ("biosignals: view")
lsl/match/      POST  {files: [{name, day}], session} -> which session do these files belong to? (recording_match.py)
lsl/import/     POST  {session, file, description?, device_instance?} or an upload -> Recording ("biosignals: edit" and
                      "sessions: edit", a study role is enough for sessions of its study)
```

### `backend/eeg_api/views/mail.py`

```text
mail/status/            GET   mode (off/file/console/smtp), sender, folder, app address (area "settings")
mail/test/              POST  {to?} test mail (default: own address) (area "settings")
mail-log/               GET   every notification with its status (?status=&template=&q=&page=) (area "audit")
mail-log/<id>/eml/      GET   the recorded mail as .eml file, also when mail is switched off (area "audit")
```

### `backend/eeg_api/views/my_data.py`

```text
"My data": what a subject account may see of itself.

my/data/                    GET  own profile, studies, sessions (open/done for self entry), forms attached to the subject
my/sessions/<id>/answers/   GET  own answers of one session (subject pages only)

The pages to fill in are opened in the normal runner; AreaPermission lets a subject account use it only for its own sessions that
are marked for self entry (Session.subject_entry), and only the subject pages.
```

### `backend/eeg_api/views/preview.py`

```text
GET /api/preview/?component=<id> | ?page=<id> | ?page_group=<id>: the pages and components of exactly one of the three in the shape
the session runner reads (snapshots.preview_pages, built by the same functions as the snapshot of a session, so preview and
session cannot drift apart). Area "studies", read only. The web app uses it for the eye in the lists (RunnerPreview) and for the
builder of an appointment (PageBuilder), which reads the structure here and writes with PATCH on pages/ and page-groups/.
```

### `backend/eeg_api/views/recordings.py`

```text
Recordings of a session. Everything below reads signal_path() (the XDF file, or the XDF copy of a CSV, BDF or EDF) and stores nothing.

POST recordings/<id>/xdf/          read the file again (stream list and check against the markers of the session)
GET  recordings/<id>/xdf-stream/   ?stream=<id>&channels=0,1&buckets=600&markers=<id>&start=&end=  one stream for the viewer:
                                   min/max/mean per time bucket (at most 8 channels, 2000 buckets), the markers with the text of
                                   the presentation log and the means between two markers (xdf_data.py)
GET  recordings/<id>/xdf-bands/    ?stream=<id>&channels=0,1&markers=<id>&window=1|2|4  band power per segment and for the whole
                                   recording (eeg_bands.py): absolute, relative, samples, windows (0 = segment shorter than one
                                   window, no value). Without channels: the first 8 EEG channels. Needs a regular rate of at
                                   least 90 Hz (bands of the lab: twice the lowest upper edge) and at most 3 000 000 samples. Error codes: NUMPY_MISSING, SRATE, TOO_LONG,
                                   WINDOW, MARKERS, FORMAT
GET  recordings/<id>/trigger-analysis/   ?sampling_rate=&tolerance_ms=  (trigger_analysis.py)
All three GET addresses take &download=1 for a CSV.
```

### `backend/eeg_api/views/server.py`

```text
Area "server": view = state, edit = test a connection, delete = schedule a change, create database and user. Changes only from
this computer: a tablet must not switch the database of the lab computer, and the password must not travel through a network
without encryption.
```

### `backend/eeg_api/views/session.py`

```text
sessions/                            CRUD; sessions/status/ gives state, pages, recordings, marker check, setups, open confirmations and
                                     missing required forms of every listed session
sessions/<id>/blueprint/             the pages for the runner (?scope=ALL|ADMIN|SUBJECT)
sessions/<id>/saved_metadata/, save_metadata/   the answers of one form: {group_id, component_id, repeat, values}. A part of the
                                     answers is enough: what is not sent stays, and a required question counts as answered when its
                                     answer is already stored. An answer to a question deleted meanwhile: the others are stored, then
                                     400 names the question
sessions/<id>/confirm-document/      {component_id, repeat} "I have read it"
sessions/<id>/addon-events/          {component_id, repeat, run_id?, events, finish?} markers of an add-on; the first call creates the
                                     run. An event with the same sequence replaces itself, so sending twice does no harm
sessions/<id>/presentation/          what the appointment planned and what to preset
sessions/<id>/finish/, reset/        docs/datamodel.md, "Study design and sessions"
sessions/<id>/discard/               DELETE with the right to edit: takes back a session started by mistake, 400 as soon as
                                     anything belongs to it (deletion.py: is_untouched)
sessions/<id>/reassign/              with the right to edit. GET ?to=<subject> says what would happen: {problem, group, order, swap,
                                     links_end}. POST {to, from, swap} does it, 409 when `from` or `swap` is no longer what the
                                     dialog showed (services/sessions/reassignment.py)
sessions/<id>/invitation/            GET, POST {days} or {withdraw: true}
sessions/<id>/notify-subject/        e-mail to the subject account
sessions/<id>/report/                everything for the report of one session
```

### `backend/eeg_api/views/support.py`

```text
Area "settings" (services/system/support.py): view = help package, edit = demo study.

    GET  admin/help-package/   the help package as a download (EEG-Framework-Help-Package_<date>.zip)
    GET  admin/demo-data/      is the demo study there?
    POST admin/demo-data/      {"action": "create" | "reset" | "delete"}
```

### `backend/eeg_api/views/system_settings.py`

```text
admin/settings/     GET   settings, what a clean-up would remove now, state of the installation and of the entrance
                    PUT   change some of them; written to the audit log. Area "settings", hidden parts of the app "areas"
admin/retention/    GET   preview of the clean-up
                    POST  remove what is older than the retention (services/system/retention.py)
```

### `backend/eeg_api/views/take_home.py`

```text
GET  /api/take-home/overview/?event=<id>   every subject with every appointment: is there a questionnaire for at home, was a file
                                           made, is the answer back? filled: every question of the file is already answered
                                           in the session (pages for the team do not count), so nobody is reminded
POST /api/take-home/files/                 {items: [{subject, phase}], reply_to, note, mail} -> the file (one item: .html,
                                           several: .zip). Creates missing sessions. mail {subject, body}: always a zip,
                                           with one draft (.eml) per subject
POST /api/take-home/links/                 {items, days} -> one invitation per subject as JSON, valid ones keep their code
POST /api/take-home/answers/               answer files, zips and saved e-mails (files) and/or answer codes (text),
                                           mode=fill|overwrite, dry_run=1 (default: only check) -> one row per answer
Rights: "sessions: view" for the overview, "sessions: edit" in the study and group of every session for the rest
(a study role is enough: every item and every answer is checked on its own).
```

### `backend/eeg_api/views/templates.py`

```text
templates/   GET   [{id, kind, areas, added, count, allowed}]: what can be added and what is there already
             POST  {packs: [ids]} adds the packs not there yet, in the language of the account
                   -> {created: {id: [names]}, skipped: {id: reason}, templates: [...]}
templates/experiments/   GET   [{id, areas, added, page_group, tasks, forms, pages, allowed}]
                         POST  {experiment: id, tasks: {task key: {name, html}}}
                               -> {created: [names], templates: [...]} (201) or {created: [], ...} when it was there (200)
```

### `backend/eeg_api/views/test_centre.py`

```text
Area "test_centre":
    GET  admin/test-centre/         is there a test page (project folder)? the last runs with their results
    POST admin/test-centre/open/    opens the test page (edit, only from this computer) -> {url, window}: window = in a
                                    window of its own (Windows)
    GET  admin/test-centre/check/   the system check, in every copy
```

### `backend/eeg_api/views/tutorial.py`

```text
    GET    /api/tutorial/            {tutorial: {done, dismissed, welcome_seen, help_hint_seen}, practice: {...} or null}
    PATCH  /api/tutorial/            merges {done: [tour ids], dismissed, welcome_seen, help_hint_seen}; reset=1 forgets "done"
    GET, DELETE /api/tutorial/learning/   what the account made in the hands-on tours (services/studies/learning.py)
    POST, DELETE /api/tutorial/practice/  the practice study of this account (services/studies/practice.py)

Every logged-in account may use these; subject accounts get no practice study. The state is per account, so a lab computer
shared by several people keeps each one's progress.
```

### `backend/eeg_api/views/users.py`

```text
users/   area "users", no delete: accounts are deactivated. POST users/<id>/reset-password/, reset-two-factor/. Nobody but an
         administrator changes their own roles or how long these are valid; the administrator role has no end
roles/   area "roles". The administrator role cannot be changed, used roles cannot be deleted
```

## Engine

### `engine/access.py`

```text
Who may use which part of the engine. Two levels:
  control  markers (/ws), LSL settings and recording, starting and stopping sources: only the app on this computer. The Origin of
           the browser must be one of ALLOWED_ORIGINS and the connection must come from this computer: 127.0.0.1, ::1 or, in
           lab network mode, one of its own addresses (the app opened as http://<this computer>:8000 on the lab PC
           itself). ENGINE_ALLOW_REMOTE_TRIGGERS=1 lifts the second condition.
  view     status pages (LSL status, visible streams, sources, live view): in lab network mode (EEG_LAN=1) also tablets and PCs with a
           private network address, when the page comes from the app on this computer (an allowed Origin that is not
           "localhost"). Read only: pairing codes of the smartwatch bridge are left out (lsl_api.py).
Devices (/ws/biomarker, /ws/heartrate) are not affected: they have their own pairing code. The environment variables:
docs/DESIGN.md, section 7.

Websites that are open in the browser of the lab computer reach the engine too, so they are kept out:
  is_foreign_page  a page with a public address or a foreign name may not send values to the two device addresses. Apps without an
                   Origin, with "https://localhost" or a private address count as devices
                   "null" counts as foreign: every website gets it with a frame of its own (sandbox), a page opened from the disk
                   has it too
  own name         a request without an Origin counts only if it was sent to an address, to localhost or to the name of this
                   computer. A website can point its own name at 127.0.0.1 (DNS rebinding)
```

### `engine/german.py`

```text
The texts of the engine are English in the code, GERMAN holds their German version (like server_messages.py of the backend). {0},
{1} stand for the parts that change. TranslatedRoute puts them into every answer when the app asks in German (header
Accept-Language, askInLanguage in frontend/src/i18n.js). Only TEXT_FIELDS are translated, so names somebody typed stay as they
are. tests/test_german.py finds a text without a German version and a German version nobody uses.
```

### `engine/heartrate_relay.py`

```text
The relay behind /ws/heartrate: every message of one client is passed on to all others (page "Devices & recording") and to the smartwatch
bridge, which records it as an LSL stream while it runs. With a pairing code nothing is passed on. New watch apps use
/ws/biomarker. Every message gets the number of its connection as "sender", over both addresses, so that the page notices two
devices with the same signal. A watch that connects again gets a new number. A field "sender" of the app itself is replaced.
A value goes to the bridge first and to the pages afterwards, and a page that does not take a message within 0.25 s gets no more:
a tablet that fell asleep held up the loop for 10 s, and every value in that time got the time of its late arrival.
```

### `engine/awake.py`

```text
stay_awake() keeps Windows and its screen awake (SetThreadExecutionState) until the event it returns is set. Windows ties the wish to
the thread that said it, so a thread of its own waits as long as the recording runs, and takes the wish back at the end. When the
engine is killed the thread is gone, and so is the wish. Closing the lid and the power button still work. Nothing happens on other
systems. RecordingController calls it whenever a recording is known, also one found again after a restart.
```

### `engine/labrecorder.py`

```text
Remote control of LabRecorder (https://github.com/labstreaminglayer/App-LabRecorder), which writes every selected LSL stream into one
XDF file with a common time base. With "EnableRCS" ticked it listens on TCP port 22345 for text commands, one per line:

    update                     refresh the stream list
    select all | select none   tick all / no streams
    filename {root:C:\data} {template:S001_session12.xdf} {participant:S001} {session:12} {task:run1}
    start | stop

RCS has no status query, so the engine remembers what it started itself and checks that the file
appears (start) and is complete (stop). The running recording is also written down in recording.json next to
lsl_settings.json, so an engine that was restarted still knows it. When the engine starts, forget_if_over() drops a recording that
cannot run any more: LabRecorder is not there, the computer was off since, or, on Windows, no program holds the file open (after
a shutdown with fast startup the time since switching on goes on as if the computer had never been off). Otherwise the app would take
it for running, and the next presentation would not be recorded at all. Everything here is blocking; the API calls it in a thread.

space_check(): a full drive stops LabRecorder in the middle of a session. Below 1 GB the check before a recording warns, below
100 MB it blocks the start.
```

### `engine/labrecorder_app.py`

```text
Finds and starts LabRecorder, so nobody has to know where it is or tick "EnableRCS":

  * find: the path in the LSL settings ("labrecorder_path"), ENGINE_LABRECORDER, LABRECORDER_EXE, tools\LabRecorder\ of the
          program (there the setup puts it), or the usual places of a manual installation (Program Files,
          %LOCALAPPDATA%\Programs, Desktop, Downloads, Documents).
  * write_config: a configuration of its own (labrecorder.cfg next to lsl_settings.json) with RCSEnabled=1, RCSPort and
          StudyRoot = the folder the backend imports from. Keys as in LabRecorder.cfg of App-LabRecorder.
  * start: starts "LabRecorder.exe -c labrecorder.cfg" (only for an address on this computer) and waits until the remote
          control answers.
```

### `engine/live.py`

```text
Live view of running sources, WebSocket /ws/live. Only for looking at the signal: fast streams (EEG 250 Hz) are reduced to one
min/max pair per channel and 20 ms (so spikes stay visible), slow ones (up to 50 Hz) are sent as they are. The recording never goes
through here: it runs LSL outlet -> LabRecorder (XDF), so a slow or closed browser cannot lose recorded data.

Signal quality: once per second, per EEG channel and over the last 2 seconds. A rough guide while putting on the electrodes (the
Unicorn has no impedance measurement), not a measurement:
    flat   RMS below 0.3 µV              no signal (electrode not connected, amplifier saturated)
    noisy  RMS above 50 / 100 µV         poor contact or movement ("check" / "bad")
    line   > 50 / 80 % of the power at 50 Hz   mains hum (electrode loose, cable near a power supply)
The RMS is taken after a 1 Hz high-pass filter (the raw Unicorn signal has a large DC offset). The battery
channel of the Unicorn (percent) is passed on as well.
```

### `engine/lsl_api.py`

```text
HTTP and WebSocket endpoints for LSL, LabRecorder and the sources. Who may use what: access.py.

Status (view; the answers say with "control" whether this client may also control):
  GET  /lsl/status                 LSL availability, mode, marker stream, LabRecorder, recording
  GET  /lsl/streams?wait=1         every visible LSL stream
  GET  /sources                    registered sources and their state (pairing codes only for control)
  WS   /ws/live                    reduced live data of running sources
Control:
  PUT  /lsl/settings               mode (local/lab), known computers, LabRecorder address, folder, UDP target of the markers
  POST /lsl/preflight              checks before a recording (preflight.py)
  POST /lsl/recording/start        {session_id, participant, task}: LabRecorder records into one XDF file
  POST /lsl/recording/stop         stops and waits until the file is complete
  POST /lsl/recording/forget       LabRecorder was stopped by hand: forget the remembered recording
  POST /lsl/labrecorder/start      start LabRecorder with remote control on (labrecorder_app.py)
  GET  /sources/{kind}/discover    devices / streams the source could use (scans, so it counts as control)
  POST /sources/{kind}/start       {config}
  POST /sources/{kind}/stop
  POST /sources/smartwatch/pairing new pairing code for watches (bridge started with "Kopplungscode")
Devices (any computer in the network):
  WS   /ws/biomarker               smartwatch bridge (protocol: docs/biomarker-adapter.md, section 5)
```

### `engine/lsl_support.py`

```text
Lab Streaming Layer (LSL) support of the engine.

* pylsl is optional. Without it (or without its bundled liblsl) the engine runs with LSL_AVAILABLE = False, and GET /lsl/status
  says why.
* Network mode (engine/lsl_settings.json, page "Devices & recording"):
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

### `engine/preflight.py`

```text
The checks before a recording (POST /lsl/preflight): LSL and its mode, the engine's markers, folder and free space, LabRecorder,
visible streams, EEG, sources. The card in the web app shows them in the order they run.
```

### `engine/sockets.py`

```text
Answers and messages of a WebSocket. A device that sends its values and hangs up at once is gone before the engine has answered.
answer() accepts that, and next_text() goes on reading what has already arrived (receive_text() refuses after a failed answer).
```

### `engine/stimuli_player_sync.py`

```text
Marker relay: browser (SessionControlView) --WebSocket /ws--> this engine --UDP--> recorder. Every marker is
  * sent as UDP datagram to the recording software (udp_markers.py),
  * pushed into the LSL marker stream "EEGFramework-Markers"; its LSL time goes into log and ack,
  * timestamped by the engine (wall clock + monotonic clock, nanoseconds),
  * written to a CSV log (engine/logs/triggers_YYYY-MM-DD.csv),
  * acknowledged back to the browser, so the UI knows the marker really left the engine.
While a recording started by the engine runs, a marker without a listener on the LSL stream is not ok (asked right before it is
sent): LabRecorder needs a second or two to find the stream again after the engine was restarted. Any listener counts, so the check can
miss a loss but never invents one. The page calls such a marker lsl_failed and not udp_failed, because the comparison with a CSV or BDF
file leaves out what did not go out over UDP.

Browser -> engine:
  {"type": "trigger", "id": "<client id>", "trigger_value": "1", "description": "Start: Song A",
   "client_ts": <epoch ms, float>, "session_id": <optional>, "run_id": <optional>}
  {"type": "ping", "client_ts": <epoch ms>}
Engine -> browser: hello (targets), ack (ok, error, udp, lsl_time, engine_wall_ns), pong, error. A message without "type" but with
trigger_value counts as a marker.
```

### `engine/udp_markers.py`

```text
The UDP target of the markers: on or off, computer, port. Set on the page of the presentation, stored with the LSL
settings (lsl_settings.json), used at once without a restart.

The name of the computer is looked up when the target is saved or a page connects, never while a marker is sent: a
name that does not answer would hold the marker for seconds. UDP has no receipt. "ok" means the marker left this
computer, so the test button says "must be visible in the Unicorn Recorder" and not "arrived". With UDP switched off,
ok depends on the LSL stream; without both the marker is only in the log, which is fine for pulse without EEG.
```

## Engine: sources

### `engine/sources/__init__.py`

```text
Every module in this folder whose name does not start with "_" is imported at start-up; every BiomarkerSource subclass in it with
a `kind` is registered. A module that fails to import (missing driver) does not stop the engine: it is listed with its error in GET
/sources.
```

### `engine/sources/_template.py`

```text
Template for a new source: copy it, adapt it, restart the engine. Step by step, and when you do not need it: docs/biomarker-adapter.md.
```

### `engine/sources/base.py`

```text
Interface every source implements. A source delivers samples by calling emit(samples, timestamps=None) from its run coroutine:
    samples     list of samples, each a list with one value per channel ([[72.0]] for one heart rate)
    timestamps  LSL times (lsl_support.local_clock) per sample, or None = "just now"
                (for a chunk the last sample gets "now", the ones before are spaced by 1/nominal_srate)
The engine then pushes them into the source's LSL outlet (publishes_lsl = True), from where LabRecorder records them, and passes
them to the live view. Sources whose device already sends LSL itself (publishes_lsl = False, e.g. the Unicorn) are only read for the
live view; LabRecorder records the device's own stream.
```

### `engine/sources/ble_heartrate.py`

```text
Heart rate over the standard Bluetooth profile "Heart Rate": Garmin ("Herzfrequenz senden"), Polar ("Share HR with other devices"),
Coros, Suunto, many Amazfit and Huawei watches, chest straps (Polar H10, Garmin HRM, Wahoo ...). Apple Watch and Wear OS need an app
(docs/biomarker-adapter.md, section 5).

The engine connects directly and publishes the LSL stream "BLE-HeartRate". Chest straps and some watches also send RR intervals (time
between two beats, 1/1024 s resolution), the basis of heart rate variability. With them every beat becomes one sample
[heart_rate, rr_interval_ms] whose time stamp is the estimated time of that beat; without them every notification (about 1 per
second) is one sample [heart_rate, NaN].

Needs the free package bleak and Bluetooth on the laptop; without bleak the source is listed as "not available" with the command that
installs it. If the connection drops, the source reconnects by itself; the LSL stream stays open, so the recording just has a gap.
```

### `engine/sources/lsl_inlet.py`

```text
Base class for devices that already publish LSL themselves. The engine only reads such a stream for the live view, LabRecorder records
it directly, so nothing is copied and nothing can get lost on the way. A subclass sets kind, label and modality and optionally
match (which streams to suggest) and default_labels (if the stream has no channel names). See unicorn.py.
```

### `engine/sources/lsl_stream.py`

```text
"Watch live" beside a visible stream: shows any LSL stream in the live view, several at once (several = True). It is not
offered as a device of its own; the list of sources holds it only while it runs, with the key "lsl:<uid of the stream>".
The modality follows the type of the stream; a stream that says HeartRate can be recorded into the session as pulse. If a
special source knows the stream (Unicorn), its channel names are used.
```

### `engine/sources/manager.py`

```text
Starts and stops biomarker sources and routes their samples:
source.run --emit--> LSL outlet (recorded by LabRecorder) + live view (/ws/live).
One run per kind, for a source with several = True one per stream (key "<kind>:<stream>").
```

### `engine/sources/smartwatch.py`

```text
Smartwatch bridge: a watch or phone app sends its values over the network (ws://<address of the laptop>:8001/ws/biomarker), the
engine publishes them as an LSL stream and shows them in the live view. The protocol with every message:
docs/biomarker-adapter.md, section 5. /ws/heartrate ({"bpm": 72}) feeds the same bridge (handle_legacy). A value that names its "kind"
is taken only when it fits the LSL type of the source (takes): an EDA value never lands in the pulse stream. It is counted as rejected
and still reaches the page. A value without "kind" is always taken, and so is every value when the type is "Other".

Time base: with ping/pong the device time of each value is converted to engine time (NTP-style offset, of the last eight measurements
the one with the shortest round trip wins) and then to the LSL clock. The engine time never jumps when the laptop's clock is set
(now_ms); a watch whose clock was set is noticed with the next pong (_clock_jumped). Without pong, without a device time, or with
one that is no time of today (in the future, more than a day old), the arrival time at the engine is used (minus half the round trip
if known). A device that connects again starts with the last comparison of its address and name (last_clocks, KEEP_CLOCK_S), so values
it sends late keep their time. Values older than KEEP_CLOCK_S are rejected (TOO_OLD): many old values on the moment of their arrival
would count for the wrong section. The last comparison is a copy: two watches of the same name behind one address never share a clock.

A new pairing code unblocks addresses with too many wrong ones; devices that were paired stay paired.
```

### `engine/sources/test_signal.py`

```text
Test signal: an artificial EEG-like stream, to try out the whole chain without any device
(live view, LabRecorder, XDF import). Also works without pylsl (then only the live view).
```

### `engine/sources/unicorn.py`

```text
g.tec Unicorn Hybrid Black via the app "Unicorn LSL" of the Unicorn Suite. The Bluetooth connection belongs to one program at a time:
while Unicorn LSL streams, the Unicorn Recorder cannot record, and the other way round. Unicorn Recorder with UDP markers
and Unicorn LSL with LabRecorder are therefore alternatives per session.
```

## Web app

### `frontend/scripts/images/images.spec.js` (`npm run images`)

```text
Makes the pictures of docs/images: Playwright starts the server of the click tests with the demo study on a port of its own
(playwright.images.config.js, data folder e2e/.data/images), opens each page in German and in English at 1280 x 800 and saves
docs/images/<language>/<name>.png. The engine does not run; signals() plays its answers, so the pages with a presentation and a pulse
look as in the lab. It is no test and not part of test.bat: pictures change with every pixel of the app.
Which pictures exist is decided by the list PICTURES, EEG_PICTURES=<name>,<name> makes only some of them.
tests/unit/safety/doc-pictures.test.js fails when a document uses a missing picture, when a picture is used by no document, or
when the two languages differ.
```

### `frontend/src/addons/aiTemplate.js`

```text
The texts people without programming experience give to any AI. Written for weak AIs too: short rules, one fixed structure, one
complete example to copy from.
  aiTemplate.js         an add-on for a session
  analysisTemplate.js   an add-on of the analysis builder
  recordingTemplate.js  add-ons on recordings: five topics (heart rate, bands, response to markers, quality, something else), each in
                        German and English, with and without Python. Every topic names the exact columns the add-on has to
                        return, so checkAgainstSample can compare them with the example recording ("about 300 ms, the add-on
                        says 312 ms"). Without fixed columns the app could not know which number is the answer; a result
                        with other columns is not judged
```

### `frontend/src/addons/inLanguage.js`

```text
The ready-made add-ons (analysis/, examples/, tasks/) and the skeletons for the AI are written in German. addonIn(code, language) makes
the English version when somebody adds one: every whole text (in quotes, between tags, a comment line) that stands in english.json is
replaced, nothing else. Keys, marker codes and numbers stay, so both versions calculate the same and saved settings go on fitting.
A task asks for eeg.language and speaks both languages to the subject, whoever added it. Of such a file only the <head> is
translated (labels of settings, results and markers); its program understands the choices and default questions of both versions.
A new text needs a pair in english.json, also when it is the same in both languages. tests/unit/addons/english-addons.test.js names a
missing pair and one nobody uses.
exampleVersion (analysis/index.js) finds an evaluation the lab has already under its German or its English name. An update keeps the
language it was added in: the choices of a setting are texts, and saved analyses hold them.
```

### `frontend/src/addons/tasks/index.js`

```text
The ready tasks. Every task is ONE file, speaks German or English (eeg.language), sends its markers itself and saves counts,
reaction times and the single values of every trial (JSON; the analysis builder unpacks them with "Umformen -> Liste aufklappen").
Marker codes do not overlap: rest 21 to 29, oddball 31 to 33, go/no-go 41 to 43, Stroop 51 to 54, n-back 61 to 63, breathing 71 to
79, stimuli 80 to 89; the keys for disturbances use 91 to 99. Every file passes the add-on check without hints
(tests/unit/addons/ready-tasks.test.js).
```

### `frontend/src/addons/worker/bridge.py`

```text
The Python side: Recording (data, times, markers, helpers, to_mne), the table as a DataFrame, and the way back: DataFrames, numpy
numbers, NaN and Matplotlib figures become what the app understands. to_mne places the markers by the sample they fall on
(index / rate), not by their time: LSL recordings drift against the nominal rate and may have gaps, and MNE assumes a
regular rate. Errors come back with the line of the add-on, short enough to hand to the AI.
```

### `frontend/src/addons/worker/js-bridge.js`

```text
Runs inside the worker before an add-on in JavaScript: the object `eeg`, the helpers of a recording (channel, markersOf,
indexAt, between) and the way back. The code of the add-on is started with __load, one <script> after the other.
```

### `frontend/src/addons/worker/python-host.js`

```text
Starts Pyodide inside the worker without a network: the files come with the message "boot", fetch is replaced by a look into
them, the loader and the core are imported from blob addresses. A classic worker on purpose: in a sandboxed frame a
module worker from a blob address does not start.
```

### `frontend/src/components/domain/addons/AddonAiAssistant.vue`

```text
The add-on assistant of the analysis builder: describe, copy the prompt for an AI, paste its answer, try it out and save. What needs no
browser (the text of the wish, the text that tells the AI what went wrong, the small table an add-on is tried on) is in
utils/addons/addonAssistant.js. A dialog of normal width: the card of tour 21 stands beside it and must not cover it.
```

### `frontend/src/components/domain/addons/AddonPictures.vue`

```text
The pictures and charts of an add-on, one at a time with a choice per recording: with 24 recordings a page full of curves would hide
the table.
```

### `frontend/src/components/domain/admin/RightsMatrix.vue`

```text
One matrix area x level for global roles and study roles. The tabs of a study page can be set one by one (otherwise they follow
"Studies"); sessions and subjects can be limited to own entries. Levels above the editor's own rights are disabled.
```

### `frontend/src/components/domain/analysis/BuilderBoxplot.vue`

```text
Box plot of a "Chart" block, drawn as SVG by the app: chart.js has none, and an extra package would be a download. Box = the middle
half of the values, line = median, whiskers = the last values within 1.5 box lengths (Tukey), dots = outliers (boxData in
utils/analysis/charts.js). With chart.kind 'means' (meansData) a dot at the mean and a bar of one standard error or of the 95 %
interval to each side.
```

### `frontend/src/components/domain/analysis/RecordingSource.vue`

```text
The data block "Aufnahme mit einem Add-on auswerten". Runs only on a click, a study can take minutes, and keeps the result with the
analysis, together with what it was made from; when the choice changes it says so instead of showing an old table as new. Markers
and channels are offered from what really occurs; a preset that does not occur is left open.
```

### `frontend/src/components/domain/masterdata/NamedRecordsPage.vue`

```text
The page of a table whose rows have a name, a category and a description: Standorte and Hersteller. LocationView.vue and
ManufacturerView.vue only name the table (entity for the forms of the registry, endpoint, categoryEndpoint, titleKey, hintKey). The
other lab lists have fields of their own and stay separate.
```

### `frontend/src/components/domain/presentation/PreflightCard.vue`

```text
The check before the start (states: utils/sessions/preflight.js). It stands on the stage as long as nothing runs, in the middle while
something is missing, small in the corner when everything is fine. It lists only what is still open, with the wording of a task
("Choose a playlist"), and folds what is fine. A line with "go" is a button: "#control-playlist" puts the cursor into that
field, a name such as "markers" opens that panel. The check of the media only exists once a playlist is chosen, the one of
the roles once a marker group is chosen. A missing engine is said here and in the bar, not in the recording card.
```

### `frontend/src/components/domain/presentation/PresentationOptions.vue`

```text
The switches of a run as one object (v-model). Used twice: in the panel "Options" of the presentation and in FlowDialog.vue of the
component "Presentation", where the study fixes them.
```

### `frontend/src/components/domain/presentation/RecordingPlanCard.vue`

```text
The panel "Recording" of the presentation: three ways to record as three ticks (MarkerTargetRow, PulseRecordingRow, LslRecordingCard)
that can be combined. The first is a setting of the engine (it applies to this computer), the other two are remembered in the
browser. While the pulse is not ticked, its row listens unseen until the start (listensOnly), so the check can say that a watch
sends and nothing records it. If the appointment plans a device without EEG (watch_planned of sessions/<id>/presentation/) and
nobody decided about the pulse yet, a watch that is heard ticks it. The plan alone does not: the device could be a camera, and
every session would get an empty recording. The tick stays while a recording runs, or its last values would be lost with the
row. The panel stays mounted when it is closed (PanelDock "keep"), because start() and stop() run through it. Order at the start:
LSL first (it fails more often), then the pulse; if one of them does not start, the presentation does not start either.
```

### `frontend/src/components/domain/presentation/StimulusStage.vue`

```text
What the participant sees, and nothing else: picture, film, text or sound, the black screen and the square for the
photodiode. No button and no file name: a name such as "sad_music.mp3" would tell the participant what to feel; for a
sound there is only a note symbol. It is moved between the two windows as a whole (useStageWindow), so it must not contain
anything the main window needs. "image" and "media" are exposed for decode(), pause() and the clock of a film.
```

### `frontend/src/components/domain/presentation/StimulusStrip.vue`

```text
The playlist as a film strip: width by the square root of the duration (a film of ten minutes must not push the rest
away). The red line is one CSS animation per stimulus, moved by the graphics part of the browser; it costs no script while a
stimulus runs.
```

### `frontend/src/components/domain/runner/RunnerBlock.vue`, `frontend/src/components/domain/runner/RunnerFinished.vue`

```text
Parts of views/sessions/SessionRunnerView.vue. RunnerBlock.vue shows one component of a page: its table BLOCKS says which
file belongs to which type, and submit() asks that file to save. saveIfComplete() is only known to questionnaires: it saves before the
automatic logout, without a message and without marking anything as missing. It reads the stored answers first and leaves them alone
if another window has changed one of these questions since. A new type of component needs one line there and one in PreviewPage.vue,
which shows a placeholder for what needs a session.
RunnerFinished.vue is the last page of a session: what is still open, back, leave, and for the team the next session.
```

### `frontend/src/components/domain/runner/NextSessionButton.vue`, `frontend/src/composables/useNextSession.js`

```text
Who is next: the following identifier with the same appointment (sessionPlan.js: nextInLine). The button names only the
identifier, never the name, because a participant may still sit in front of the screen. It keeps the location of the session
that has just ended. If somebody else has started the next one meanwhile, it leads to the list instead. When the lists cannot
be loaded, there is simply no button.
```

### `frontend/src/components/domain/runner/RunnerMenu.vue`

```text
The only menu of a running session. For everybody: pages, full screen, language, pause; for the team also identifier and group,
note, presentation, devices. The group is not shown on the page itself, because in a blind study the participant must not read it.
```

### `frontend/src/components/domain/runner/RunnerPreview.vue`

```text
The eye in the lists Bausteine, Seiten, Termine: shows a component, a page or an appointment as the session does, with the same blocks
as the runner (PreviewPage.vue renders one page). Nothing is saved: the questionnaire block gets "preview" and skips reading saved
answers, and saving only happens through submit(), which only the runner calls. Device setup and upload need a session and show a
placeholder; an add-on starts through its try-out dialog.
```

### `frontend/src/components/domain/runner/StandardMetadataForm.vue`, `frontend/src/components/domain/runner/StandardRecordingUpload.vue`, `frontend/src/components/domain/runner/StandardDocumentBlock.vue`

```text
Blocks of a session page; the runner calls submit() before the page changes and stays when it throws.
StandardMetadataForm.vue     remembers what was stored when the page opened and sends only answers somebody changed. The first time
                             it also sends an empty list, so that a page without required questions counts as done. An old open
                             tab, also one that was opened before anybody answered, cannot overwrite newer answers
StandardRecordingUpload.vue  names the file this place already has. Going back and on again neither uploads it twice nor asks
                             whether to go on without a file
StandardDocumentBlock.vue    leaves 350 px of the window to header, note, link, tick and bar: the tick is in sight without scrolling
```

### `frontend/src/components/domain/runner/StandardPresentation.vue`

```text
The component "Presentation" in a session: opens the presentation with session, playlist and marker group and shows afterwards
whether everything was played (GET sessions/<id>/presentation/). The snapshot keeps names and ids; when the playlist was deleted
since, the component says so. In subject mode it names neither playlist nor markers, because their names give away the condition;
it says that the study team starts it.
```

### `frontend/src/components/domain/sessions/SessionList.vue`

```text
All sessions in three parts: begun, up next, complete. A flat list and no tree of studies and people: a tree shows the state only
after opening every branch, and a begun session could be continued only by choosing study, person and appointment again. The person
and the appointment are links to their reports, the row carries one filled button at most.
```

### `frontend/src/components/domain/sessions/SessionStartCard.vue`

```text
Starts a session: study, subject, appointment and who fills in. The next appointment without a session is filled in already. The
four ways (here, here and locked, by phone, in the own account) are one choice, because separate ticks could contradict each
other. The choice stays for the next person until the app is closed (useKept), so nobody forgets the lock. "Locked" chooses the
pages of the subject only, unless somebody changed that. Typing another person drops the one chosen before (typing-clears): the
field showed P-007 while the button started P-001. startRow() starts a row of the list "Up next" with the way chosen here.
Con: a study with several groups per person needs one more click for the group.
"New" (runner/LauncherSubjectModal.vue) creates a person or takes an existing one into the study. personWith() compares identifiers
as the server does (same_text.py: without case, double spaces and invisible characters). If the server refuses the identifier,
the dialog reads the people once more: somebody else may have created the person since the page was opened. It also reads who is in
the study before it adds a person, because a second place would put them into two groups.
```

### `frontend/src/components/domain/signals/PulseStage.vue`

```text
One value large, with mean, lowest and highest, beside it the curve (utils/signals/pulse.js). The time shown grows from 30 seconds to
two minutes, so the picture is full from the start. After ten seconds without a value the line has a gap instead of a straight
stroke that nobody measured.
```

### `frontend/src/components/domain/studies/AddSubjectsDialog.vue`

```text
"Add subjects": pick existing subjects or create a series. utils/participants/subjectSeries.js continues the most used
pattern of the identifiers (S-040 -> S-041, S-042 ...) and refuses identifiers that exist. The group is fixed, drawn
at random in equal parts, or left open. The subjects are created one after the other; when one fails, the dialog says
how many are already in and continues with the rest at the next click. Who sees only some subjects (study role, "own only") cannot know
which identifiers are taken elsewhere: composables/useFreeIdentifier.js asks subjects/next-identifier/?like=P-001 for the next free
number of the same pattern. The dialogs for one new subject do the same.
```

### `frontend/src/components/domain/studies/ComponentDialog.vue`

```text
Create or change a component. The name may stay empty: ComponentSettings suggests one from the content (first
words of a text, name of the form or playlist). Pictures and documents are uploaded in place (MediaPicker, with `mixed`
for add-ons, which take several sounds; a gallery shows several pictures or one sound or film), a form
or playlist that does not exist yet is created by typing its name. The save button waits until the content is
complete (parameterReady in utils/studies/componentKinds.js). A component used on other pages says so. A new text starts with the
cursor in the editor, unless a name was typed while the editor was still loading. In MediaPicker the button to upload stands above
the search field, whose list opens by itself; the hidden file field stays below, or the dialog would put the cursor into it.
```

### `frontend/src/components/domain/studies/PageBuilder.vue`

```text
The builder of an appointment (groupId) or of one page (pageId): the pages in their order, inside them the components, beside them the
chosen page as the session shows it (runner/PreviewPage). It stands on a page of its own (views/studies/PageView.vue, for both). Every
change is ONE request and saved at once (PATCH pages/<id>/ {components} or page-groups/<id>/ {pages}); afterwards the structure is
read again from /api/preview/, so the page never guesses what the server did. Changes go through useSaveQueue one after the other
and find their entry by id: otherwise two quick clicks would send the state before the first one and lose a change.
A new page is made and then put into the appointment. When only the second request fails, the next attempt uses the page
that is already there (unplaced) instead of making a second one, unless it was picked from the list meanwhile.
A page that other appointments use says so, because its components change there too. The questions of a questionnaire open in the
builder of the form with ?from=, which leads back.
```

### `frontend/src/components/domain/studies/StudyDesign.vue`

```text
The tab "Design": every column is a group with its appointments from top to bottom, devices at the appointment. A study without a
group shows the column "All subjects" that does not exist yet; the first appointment creates it. An appointment added to a group is
added to the study (EventPageGroup) and a device to the pool by itself, so nobody has to know these two tables.
Every change reads its list again first (saveList), so two people can work on one study at the same time.
Appointments of the study that belong to no group are listed below with a way to take them out.
```

### `frontend/src/components/help/TourList.vue`

```text
The learning path as a page (tab "Tours" of "Guides"): one numbered list in the order of LEARNING_PATH, a second one for the
administration, the practice study, "Clean up the learning path" and "Reset progress". The list counts itself, so a title carries no
number and a tour can leave the path without renaming the others.
```

### `frontend/src/components/help/TourMenu.vue`

```text
The help menu behind "?": the chapter of the manual for this page (F1), the short tour of this page (pageTour in utils/help/tours.js)
and the next tour of the learning path. Below them only links, on narrow windows also the only way to the lab network. Version and
license stay here because the AGPL asks for a visible notice.
```

### `frontend/src/components/help/TourWelcome.vue`

```text
First login: one card for the learning path and, for accounts that may administrate, one for the administration; a click starts the
next open tour of that path. A subject account gets the card of its own tour. Not more, because before knowing the app nobody can
choose. Esc, the cross and a click beside the dialog mean "Later".
```

### `frontend/src/components/home/RoadmapCard.vue`

```text
The signpost: which steps of a study are done, which comes next (backend services/studies/roadmap.py, texts and links in
utils/studies/roadmap.js). The next step stands on top with its buttons, the others are one line each and open on a click, so the next
step never stands below the edge of the screen. Folds away; the choice is remembered in this browser.
```

### `frontend/src/components/table/ListBar.vue`

```text
The bar above every list: one search field over all columns, choice fields for categories, the number of entries.
Together with SortHeader, RowName, RowMenu, ListEnd and composables/useList.js it is the one pattern of all lists.
```

### `frontend/src/components/table/TableActionButtons.vue`

```text
The buttons of a row: up to two stay visible, with more the first one stays and everything else moves into the menu
"⋯" (RowMenu). `extra` adds actions of one list. Additional data has one entry: it opens for editing, or only
for reading when the rights end there. The rights decide which exist (own entries, area, level). deleteLevel and
deleteTitle are for rows that may be removed with less: the list of sessions lets who may edit discard an empty session. editIcon is
for a list whose first button is not about the row itself: in the list of sessions it opens the note, and the pencil changes answers.
```

### `frontend/src/components/ui/AppIcon.vue`

```text
One symbol of the app (utils/ui/icons.js). Decoration by default (aria-hidden); with "label" it stands for a word and screen readers
read it. "tone" colours it only where the colour says something.
```

### `frontend/src/components/ui/BaseModal.vue`, `frontend/src/App.vue`

```text
BaseModal.vue  every dialog. It asks before typed input is thrown away. It notices typing by the input and change events of a <form>,
               so a dialog with input needs one, and a control that changes its value with a click sends such an event itself
               (utils/ui/tellChange.js). Input in a dialog that was opened from this one belongs to that dialog alone. `sent` lets a
               dialog go on to another page right after saving; for closing the window it does not count, because the server may have
               refused or a required field may be empty. confirmDiscard=false is for dialogs where nothing can be lost. Escape also
               works when the pressed button is gone and nothing has the focus. It opens at its first field (of tiles at the chosen
               one), and a form that was refused goes to its first field with an error (utils/ui/firstInvalid.js).
App.vue        the page first, then the messages and questions for all pages. In this order a message lies above an open dialog. The
               other way round it would stand behind it, and a refused change would look like a dead button.
```

### `frontend/src/components/domain/forms/MetaDataManagerModal.vue`

```text
The additional forms of one record (subject, place, stimulus ...). Several forms are open at once and saved one by one, so load(unsaved)
keeps what stands in the others. latestOnly: on a slow connection the answers of the person opened before must not land under the name
of the one opened now. Who may only read gets no way to change them (initialMode "view").
```

### `frontend/src/components/ui/BaseTabs.vue`

```text
Tabs as a screen reader knows them (WAI-ARIA "tabs" pattern): only the chosen tab is in the tab order, arrow keys move and open, Home
and End jump. The page shows its content in one element with role="tabpanel" and :aria-labelledby="tabId(active)" (utils/ui/tabs.js).
A tab with `more: true` stays behind the button "More" until it is opened or chosen; the button stands beside the tablist, not in it,
so the tablist holds only tabs.
```

### `frontend/src/components/ui/DateInput.vue`

```text
Text field for a date, a time or both, in the order of the app (TT.MM.JJJJ in German, YYYY-MM-DD in English), with the
calendar of the browser behind a button. Takes what people type (1.2.26, 01022026, 9:30) and tidies it up when the field
is left. A text it cannot read stays in the field and is marked; keep-text also hands it over, so the form refuses it
instead of storing nothing. v-model is always YYYY-MM-DD, HH:MM or YYYY-MM-DDTHH:MM.
```

### `frontend/src/components/ui/FileField.vue`

```text
A button "Choose file" and the name of the chosen file, in the language of the app. The file field of the browser is labelled in the
language of Windows. The real field stays in the page (hidden for the eye, reachable by keyboard and by the click tests through
input-id); the page gets its change event and empties the field with clear().
```

### `frontend/src/components/ui/IconText.vue`

```text
Arrows in a text ("Verwaltung → Einstellungen", "↑ ↓ choose") are drawn as symbols of the app, because the characters look different on
every system. The texts keep the plain arrow, so they stay readable in the manual, in exports and for translators, and the arrow
stays the label of its symbol for screen readers. The split is in utils/ui/iconText.js.
```

### `frontend/src/components/ui/MetadataValueInput.vue`

```text
The field for the answer to one question, in the session, in the forms and in the preview of the question dialog. The template is one single
chain of v-if and v-else-if, one branch per question type, the last one (JSON) is v-else. Nothing may stand between two
branches: an element with a v-if of its own starts a second chain, and a text question then shows two fields.
```

### `frontend/src/components/ui/NumberInput.vue`

```text
Text field for a number, with comma or point (utils/forms/numbers.js), shown in the language of the app and following it. v-model is a
number, or empty while the text cannot be read; the text stays in the field and is marked when the field is left. The page must not
write another number back while somebody types (AddonComponentEditor.vue hands on the corrected settings and keeps the typed ones).
whole refuses decimals, min and max are named in the message, lazy hands the value over only when the field is left (where every
change starts a calculation). keep-text hands the text over as it is, for a page that checks it itself (MetadataValueInput.vue,
TestBlock.vue: empty means 0 there, so an unreadable number has to stay different from an empty field).
```

### `frontend/src/components/ui/PanelDock.vue`

```text
The panels at the right of a desk page with one button each and "Open all" / "Alles zu". Which are open is kept per
browser and page (utils/sessions/desk.js, key eeg.desk.<name>). A closed panel is not built at all, so it costs nothing while a
presentation runs; "keep" is for the one panel whose parts are needed all the time. With more than two open there are two
columns: a panel keeps its column, and a ResizeObserver tells the grid its height, so there are no holes.
```

### `frontend/src/components/ui/ToastContainer.vue`

```text
Messages of the app. While a dialog is open or a tour is running they stand at the top (html classes has-modal, has-tour), because at
the bottom they would cover the buttons. Two live regions: errors interrupt a screen reader (alert), everything else waits its turn
(status).
```

### `frontend/src/composables/useAppointmentDevices.js`, `frontend/src/components/domain/runner/RecordingDevice.vue`

```text
Device setup and upload both need the devices of the appointment and the one a recording belongs to; they show the same
heading with the device and its channels.
```

### `frontend/src/composables/useDownload.js`

```text
A button that saves a file of the server: download(address, fallback name, parameters) -> the name, or '' when nothing was saved. No
time limit, because the export of a large study takes minutes. TakeHomeView.vue and useHelpPackage.js ask on their own, because they
send data or show the reason in another place.
```

### `frontend/src/composables/useIdleLogout.js` and `frontend/src/composables/useOtherTabs.js`

```text
Several tabs and windows share one sign-in, and the app opens them itself (presentation and devices from a running session).
useIdleLogout.js   signs out after a time without input. The time of the last input is shared through localStorage (every
                   5 s), and a running measurement counts as input, so a resting tab never ends a session somebody works in.
                   Without input every tab signs out by itself, also one with unsaved input. onSoon runs in the last minute
                   before: whichever tab signs out first ends the login of all, so every tab saves before that
                   (saveCompleteAnswers in useUnsaved.js). After the computer slept there is no last minute, so
                   MainLayout.vue saves once more right before the logout, for at most 5 s.
                   holdAwake(key) is the one place that knows when nothing may fall asleep. { screen: false } keeps only the sign-in
                   (subject mode: a computer left in it would shine all night), everything else keeps the screen on as well.
useOtherTabs.js    after signing in or out, and when the subject mode starts or ends, the other tabs ask the server again. They
                   leave their page when nobody or somebody else is signed in, so no names stay on the screen and nobody works
                   with the rights of another account. A tab with unsaved input or a measurement is left alone.
```

### `frontend/src/composables/useScreenOn.js`

```text
Holds the wake lock of the browser as long as needsScreen() in useIdleLogout.js says so: without input Windows switches the screen
off after a few minutes, also in the middle of a series of pictures. MainLayout.vue holds it for the main window, useStageWindow.js
for the window of the participant. Both are needed: the browser drops the lock of a window that is covered or minimised, and the
lock is asked for again when the window can be seen again. Over http in the lab network the function does not exist, then nothing happens.
When the main window is reloaded or closed (pagehide), the lock of the participant window is given back: that window stays open, and
its lock would keep the screen on until somebody closes it.
The engine does the same for a recording in LabRecorder (engine/awake.py), also when the page is closed.
```

### `frontend/src/composables/useList.js`

```text
Search, sorting, choice fields and the first 50 rows of a list. Columns are functions of an entry; the search looks at
all of them, every typed word has to appear. Columns without any value are left out (has). The state is kept per page
and account until the app is closed. In memory, not in the address: the main view is built anew when the address
changes, and that would throw away an open dialog. ?q= and ?search= set the search once.
The two logs (audit log, outbox) are too long for that. They come page by page from the server: useLogPages.js, LogPager.vue.
```

### `frontend/src/composables/useRecords.js`, `frontend/src/composables/useRecordForm.js`, `frontend/src/components/table/RecordTable.vue`, `frontend/src/components/table/CategoryBadge.vue`, `frontend/src/components/ui/RecordDialog.vue`, `frontend/src/components/ui/TextField.vue`

```text
What the list pages share (subjects, devices, stimuli, markers, playlists, roles, components ...):

  useRecords.js     loads the list and the lists beside it (related), filter by forms, search and sorting (useList),
                    deleting with the preview of the server. shown() is for pages that hide rows.
  useRecordForm.js  the dialog: empty form, form from a row, required fields, own checks, save. An error of the server lands
                    in its field (composables/useCrud.js: send) and goes as soon as the field changes (clearErrorsOnEdit;
                    errorNames, where the server calls the field differently).
  RecordTable.vue   the table; a page only fills its own columns (slots) and says which actions a row has.
  CategoryBadge.vue a category in a cell, "-" without one.
  RecordDialog.vue  the frame of the dialog with title, message, cancel and save.
  TextField.vue     label, field and message with matching ids.

A page that needs something else keeps its own code; nothing here has a switch for a single page.
```

### `frontend/src/composables/useSaveQueue.js`

```text
Saves of a builder, strictly one after the other. Each step computes its request from the state after the step
before. When one fails, the page reads the truth from the server and says what went wrong. Until the queue is empty,
closing the window asks (holdWindow).
```

### `frontend/src/composables/useStudyMemory.js`

```text
The study somebody worked on last, per account, kept in the browser. Start page, sessions, evaluation, builder, import,
export and take-home begin with it: address first, then the last study, then the only one there is.
```

### `frontend/src/composables/useSystemSettings.js`

```text
Some fields of the system settings with form, check, save and draft. The settings are one record on the server but
stand on several pages (settings, backups, log); each page only reads and sends its own fields. SettingSwitch is the
version for a single yes/no that saves at once.
```

### `frontend/src/composables/useUnsaved.js`

```text
One place that knows about unsaved input. A page or dialog registers itself (useUnsaved, holdUnsaved); the router,
the tabs of a study, logging out and the browser ask here before something is left. LeaveQuestion offers "save",
"discard" and "stay"; "save" only when every open part can save. useDraft compares a form with the state it was
loaded with (as JSON, so nested values count); SaveBar.vue appears with the first change.

Closing the window is stricter than changing the page: what is still being saved goes on in the app, but dies with the
window. onlyOnClose marks such a holder. holdWindow() holds the window until it is released, holdWindowWhile(ref) as long
as the ref is true. Its watcher does not belong to the page (effectScope(true)): it would end with the page, and the window
would ask forever. main.js asks keepsInput() before a lost login leads away from a page: a change that only waits in the save
queue does not count there (isOnlySent), because the page does not have it any more once the server has refused it.

An answer of the server never replaces what somebody typed in the meantime: sent() takes a copy before the request,
receive(answer, copy) takes every field from the answer except those that differ from the copy. These stay and count
as unsaved. Without a copy (a refresh from elsewhere, for example the language switch beside the profile) the state
last stored is the measure.
```

### `frontend/src/composables/analysis/`, `frontend/src/components/domain/analysis/`

```text
The page of the analysis builder in parts. The view loads the recipe, runs the steps and hands everything to the blocks with
provideBuilder (context.js); a block asks for it with useBuilder() and for its own step with useBlock().
  composables/analysis/    useBuilderSource (the table of the first block), useBuilderAddons, useSecondTables (joins),
                          useBuilderColumns, useBuilderSaving, useBuilderReport, and the texts of blocks, tests and charts
  components/domain/analysis/  BuilderBlock.vue is the frame of every block; one component per block holds its settings,
                          BlockResult.vue shows table, chart or test, BuilderPalette.vue the dialog with all blocks
A new block needs an entry in blocks.js, its calculation in utils/analysis/ and one component in SETTINGS.
```

### `frontend/src/composables/help/useHandbook.js`

```text
The manual inside the app, for the manual page and the help beside the page (components/help/HelpDrawer.vue): docs/MANUAL.de.md for German,
docs/MANUAL.md for everything else. Both carry the same anchors (the English manual names them in front of each heading, see namedHeadings in
utils/help/markdown.js), so F1, the signpost and the links between chapters need one list for both. The help opens in a drawer and not
as a page, because somebody who presses F1 in the middle of a form must not lose what was typed.
```

### `frontend/src/composables/presentation/`

```text
The presentation in parts. The view only connects them.
  useStimulusRun.js          the run itself: which stimulus is on, when it ends, which marker goes out. All times are here
  useMarkerSender.js         sends first and writes the log afterwards, counts what did not arrive
  useMarkerRoles.js          which code stands for start, end, transition and pause, and double use of a code
  usePlannedPresentation.js, usePresentationFlow.js   what the appointment planned: playlist, marker group, course
  useMediaPreload.js         loads every file before the start is free
  usePreflightChecks.js      one function per line of the check before the start. Without a readable transition time no transition
                             marker would go out, so it locks the start like a missing playlist
  useDeskState.js            the sentence and the state in the bar. After "Stop" it says so until the next start or another choice
  useParticipantStage.js, useFullscreen.js, useFreeKeys.js, useRunClock.js, useRunLog.js, useDeskLists.js   the rest of the desk
Changes in useStimulusRun.js need tests/unit/sessions/control-page.test.js: it compares every marker of whole runs and in which
frame a marker goes out.
```

### `frontend/src/composables/presentation/usePresentationRun.js`

```text
Saves the log of a presentation: a batch every 3 seconds, every entry with a running number, so nothing is stored twice.
finishRun(status) sends what is known at once, waits for the last answers of the engine, sends the rest and closes the run.
If the server does not answer, it goes on trying every 5 seconds until everything is there, also after a new run has begun
and after the log on the page was cleared; only a refusal (4xx) ends it.
`saving` is true until then and holds the window (useUnsaved.js).
```

### `frontend/src/composables/presentation/useStageWindow.js`

```text
The window of the participant. The stage is one element (host) that lives either in the main window (home) or in a window
opened with window.open(''). Both belong to the same origin and the same process, so the element is moved, not copied: no
second player, no messages between windows, no login.

- frame(), later() and cancel() use the clock of the window that shows the picture. Times are told in the time of the main
  window: the offset is measured once, performance.now() against performance.now(). Not timeOrigin: that jumps when
  Windows corrects the clock.
- When the window is closed ("pagehide") the stage comes home in the same moment and all waiting frames are asked for again
  in the main window, so the run cannot hang. Browsers reload a film when it changes the document; beforeMove / afterMove
  carry the time over.
- A covered window gets no frames from the browser. Then the main window takes over the clock (visibilitychange), and the
  page says that the participant sees nothing.
- The style sheets are copied as links, so the Content-Security-Policy stays as it is.
- With two screens and the permission of the browser (Window Management, only on localhost or https) the window moves to the
  second screen by itself. Without it the experimenter drags it there. A click into it fills the screen.
- For tests: Playwright does not load pictures in the second window while page.route() is in use. e2e/control-desk.spec.js only
  uses routeWebSocket().
```

### `frontend/src/composables/signals/useBands.js`

```text
The frequency bands the band power counts with: the classic five, or the lab's own when Verwaltung -> Einstellungen says so. Until the
answer of the server is there, and when the account may not ask, the classic ones count. utils/signals/eegBands.js holds the
calculation; every function takes the list of bands and falls back to the classic ones.
Ranges are written with words ("8 bis 13 Hz", bandRange), so no language needs a dash.
```

### `frontend/src/composables/signals/useLiveSignals.js`

```text
All signals that arrive at the engine, for every place that shows or records them. Two connections: /ws/heartrate (single
values, sent by watch apps) and /ws/live (streams of the sources). A chest strap over Bluetooth only comes over the second
one. A watch that goes through the source "smartwatch" comes over both, so its stream is left out (isPulseStream).
isMixed(kind) is true while two devices take turns with the same signal: a sender comes back within 10 s after another one was
heard. A watch that lost its connection comes back with a new number, never with the old one, and therefore does not count.
```

### `frontend/src/composables/signals/useSignalRecorder.js`

```text
Records values of a watch into a session: buffer, sending every 5 seconds, retry while the server does not answer. Shared
by "Devices & recording" and the presentation, so both behave the same. Leaving the page sends the rest and closes the
recording, and goes on trying until the server has it or refuses it. Until then the window is held (useUnsaved.js).
A refusal (400, 403, 404: the recording was stopped or deleted elsewhere, or the right is gone) ends the recording here as well:
stop() answers with refused, the number of values the server did not take, and both pages say so. Without that the stop never came
to an end and the presentation could not start again until the page was loaded anew.
Values and markers lie on one axis in the report, so all of them take nowEpochMs (engineApi.js), also the markers of add-ons: Date
follows every correction of the Windows clock, performance.now() does not.
```

### `frontend/src/config/helpTopics.js`

```text
Which chapter of the manual explains a page (F1, "Help for this page"): [start of the route, anchor of the chapter]. The longest
matching start wins, '/' also answers for pages without a line of their own. The anchor is the German "## " heading as
utils/help/markdown.js turns it into an id (slugify). tests/unit/safety/help-topics.test.js names the entries that point nowhere. It
reads this file as text, so every anchor stands here as a plain text in quotes.
```

### `frontend/src/config/menuConfig.js`

```text
The menu: sections in the order of the work (run, prepare, evaluate) and the administration, which folds. An item
with `pages` is one entry for several pages; they appear as tabs at the top of the page (ui/SectionTabs.vue).
`also`: other names of a page and words people look for. They are not shown anywhere, the quick search finds the page by them.
menuFor(offers) leaves out what an account may not open or the lab has hidden; an item leads to the first page that is
left. placeInMenu(menu, path) finds the item of an address, the longest start wins. `match`: one page for
many addresses (the fifteen lists of categories).
```

### `frontend/src/services/api.js`

```text
Every request to the backend. After a success it shows a message (hideToast: true leaves it out), after an error a dialog.
Exception: a 400 shows nothing, because it usually belongs to the fields of a form. The page has to show it, with
reportApiError(error) or, in a form, with useCrud. silentErrors: true leaves out every dialog and also the way to the login; it
is for requests that repeat themselves or whose error stands on the page. failureText(error) is the text the dialog would
have had, for such a place. The same POST sent twice
while the first one is running goes out once, and both calls get its answer (sendOnce). A 401 leads to the login, except for logging
out itself (isLogout): another tab may have been faster, and the page is about to go anyway. SESSION_REASSIGNED always asks, also with
silentErrors: an add-on saves by itself, and nobody would learn why nothing is stored.
```

### `frontend/src/services/formAnswers.js`, `frontend/src/composables/useCategories.js`, `frontend/src/components/domain/forms/AnswerFields.vue`

```text
formAnswers.js    every request about filled-in forms: load a form with its answers, save it, add, change and remove a
                  hand-added form, which records have forms or certain answers. Every change goes to update-manual-instance and holds
                  only what somebody changed (changedAnswers), also for the settings of a device. That address takes the answers as
                  they are; metadata-instances/<id>/ takes only text and refuses ticked options.
useCategories.js  the categories of one kind, loaded once when the page opens.
AnswerFields.vue  the questions of a form one below the other, with the mark of a required one and the message.
```

### `frontend/src/utils/apiErrors.js`

```text
Which message explains a failed request that is not a form error? Pure functions (no axios, no i18n), used by services/api.js.

failureMessage(error) -> { key, params }   key of locales/*.json, params for {placeholders}
  no answer at all        errors.timeout (the request ran out of time) or errors.server_unreachable
  nobody behind a proxy   errors.server_unreachable: the development server (Vite proxy) answers 500 with an EMPTY text when
                          the backend window is closed, gateways answer 502 to 504. Django's own errors always carry a page
                          or a JSON text.
  HTTP 404, 413           errors.not_found, errors.too_large
  HTTP 5xx                errors.server_error {status}
  anything else           errors.load_failed (GET), errors.delete_failed (DELETE), errors.save_failed (others)
isRefused(error) says whether trying again is pointless (4xx apart from 401, 408, 409, 429, and apart from KIOSK_ACTIVE: the subject
mode in another window ends some time).
isConnectionLost(error) says whether no answer came at all; the session page then adds that the answers are still there.
Downloads: services/api.js turns the error of a blob request into JSON first, so the reason is never lost. Pages report a
failure with reportApiError(error), never with a text of their own.
```

### `frontend/src/utils/dates.js`

```text
One way to write a day and a time: German as 21.10.2026, 13:30, English as 2026-10-21, 13:30. Never toLocaleString(): the browser
follows the language of Windows, and nobody can tell the first of October from the tenth of January in 10/01/2026. A value without a
time ("1998-03-14") is taken as that day and never shifted by a time zone.
The functions take the language as an argument and import nothing but values.js, so the tests can load them alone;
composables/useFormatters.js binds them to the language of the app. formatPeriod(from, to) there names the day only once
("23.12.2026, 11:01 bis 11:42"). localDay(), localClock() and fileStamp() give today in local time; toISOString() would still say
yesterday at half past midnight.
```

### `frontend/src/utils/numberText.js`

```text
How a number stands on the screen: with a comma in German, with a point in English, asked from Intl, so another language gets
its own mark. fixedNumber(number, digits) instead of toFixed(), shownNumber(value) instead of String(value) or a number in a
template. No separators for thousands: "1.234" would be read as a decimal number by half of the readers. Files (utils/files/
csv.js, exports of the server) and the marker log keep their own fixed form, because programs read them.
```

### `frontend/src/utils/latest.js`

```text
latestOnly() returns ask(); each call of ask() returns isLatest(). After every await a page asks isLatest() before it
writes the answer. Without it, a slow answer for the study chosen before could overwrite the page of the study chosen
now: the head names study B, the numbers belong to study A. Used on every page where a choice loads data.
```

### `frontend/src/utils/values.js`, `frontend/src/utils/paths.js`, `frontend/src/utils/storage.js`, `frontend/src/utils/ui/openDialogs.js`

```text
values.js        small questions the whole app asks: isGiven (not empty: '', null and undefined are empty, 0 and false are
                 not), numberOrNull (also for typed text), finiteOrNull (for numbers from devices and files, not for typed text: ''
                 would become 0), twoDigits (07), isSame (an id from the address is a text, from the server a number), listOf,
                 withSwapped (one entry of a list one place up or down), wait.
paths.js         pathOnly (an address without ?... and #...) and isUnder ('/events' holds '/events/3', not '/events-old').
storage.js       readStored and writeStored: JSON in localStorage. A browser that forbids it, or a broken entry, counts as empty.
openDialogs.js   the open dialogs, the newest last. Only the newest reacts to Escape, and shortcuts wait while one is open.
```

### `frontend/src/utils/accounts/modules.js`

```text
Parts of the app a lab can hide when it does not use them (Verwaltung -> Bereiche ein- und ausblenden). The menu, the shortcuts, the
start page, the quick search and the tours leave them out. Hiding is no right: the data stays, the pages still open from a link (and
say that they are hidden), and the rights of the roles are untouched. The ids are those of the server (OPTIONAL_MODULES in
models/system_settings.py; tests/unit/safety/same-as-server.test.js compares both lists).
```

### `frontend/src/utils/addons/addonFrame.js`

```text
The sealed-off frame of an add-on component: the document with its content security policy, the `eeg` bridge inside it,
and the check of every message the frame sends. sealedPage() puts the policy in front of the whole file: placed at the
<head> of the file, a comment or a script before it could switch the policy off. Peer connections (WebRTC) have no policy in
Chrome and Edge, so the bridge removes them. Also the watch over a frame that no longer answers (isStalled). Apart from
addons.js, which only reads and checks files: whoever changes the policy finds nothing else here.
```

### `frontend/src/utils/addons/addonRunner.js`

```text
Runs an add-on of the analysis builder away from the page: a sandboxed iframe (public/addon-runner.html) starts a worker,
messages go through both. Why a page of its own instead of srcdoc: a srcdoc frame inherits the policy of the app, which
forbids eval and WebAssembly on purpose; the runner page gets its own policy (core/urls.py) that allows them but no network at
all. Why a worker: an endless loop must not freeze the page, and cancelling is removing the frame.
A Python runner stays alive (two at most, one per add-on), because starting takes seconds; every add-on has its own, so
none can prepare something for another.
```

### `frontend/src/utils/addons/addons.js`

```text
Add-on components: checks of an add-on file (same rules as the backend, services/addons/addons.py, for the live check in the editor),
its settings, and the check of the values it gives back (outputPayload). checkedCode() is the way around every check: clean the
pasted text, read the manifest, turn an AddonCheckError into { ok: false, error }. The check of the analysis builder
(utils/addons/analysisAddons.js, same rules as services/addons/analysis_addons.py) goes the same way.
```

### `frontend/src/utils/addons/analysisRun.js`, `frontend/src/utils/addons/addonResults.js`

```text
analysisRun.js    runAnalysisAddon starts an add-on in a worker (utils/addons/addonRunner.js); one that touches `document`
                  runs in a sandboxed iframe with the policy of the add-on components (utils/addons/addonFrame.js).
                  Either way it has no network and only answers with a result.
addonResults.js   checks what comes back: tables, pictures, a chart, warnings. Too many rows are refused, unknown types
                  are guessed from the values. Pictures are taken only as PNG, JPEG, WebP or SVG and shown in an <img>,
                  where an SVG runs no script. A column the add-on only passes on keeps the translated name of the app
                  (labelKey), as long as the add-on did not rename it.
```

### `frontend/src/utils/addons/pythonLibraries.js` and `frontend/src/utils/addons/pythonPack.js`

```text
Which libraries an add-on may name, and fetching their files from this computer (kept in memory while the page is open). The
list is the same as in resources/python_pack.json; tests/addons/test_python_pack.py compares them.
```

### `frontend/src/utils/addons/recordingRun.js`

```text
One recording after the other through one add-on: unpacks the block of the server, runs, collects tables and pictures, adds
subject, group, appointment, session and file afterwards. One recording that fails does not stop the others; when the first
two fail with the same message, the add-on is broken and the run ends at once.
```

### `frontend/src/utils/addons/sampleRecording.js`

```text
The invented example recordings with a known solution, always the same (own random numbers with a fixed seed). EEG: 2 minutes, 8
channels, 18 "Ziel" and 54 "Standard", a P300 of 12 µV at 300 ms at Pz, alpha of 6 µV at Oz, 45 µV of 50 Hz hum at C4. Pulse: 2
minutes at 65 and 2 at 90 beats per minute, with beat intervals. rareMarkersFirst puts "Ziel" before "Standard", so an add-on
whose preset does not fit is tried with the marker people ask about.
```

### `frontend/src/utils/analysis/`

```text
Analysis builder: the building blocks and how a recipe runs. Plain functions, no Vue, so the tests can run them on their own. A recipe
is a list of steps; step 0 is the data source (its table comes from the server: /api/analysis/table/ for answers,
/api/analysis/biosignals/ for pulse and EEG), every further step takes the table of the step above and gives a new one. The page
(views/analysis/AnalysisBuilderView.vue) shows that table under every step.

A table: { columns: [{ key, label, type: 'number' | 'text', labelKey?, form? }], rows: [{ [key]: value }] }.
A step that cannot run returns { error: { code, params } }; the steps below it are skipped then
(locale builder.errors.<code>). The statistics hold what a thesis meets most often; models, post-hoc tests and
corrections belong in JASP, R or SPSS, the last table goes there as CSV.

One person, one row: peopleIn (table.js) reads the column 'subject'. testBlock.js looks inside each group (test_repeated) and across the
groups (test_same_people: Welch, Mann-Whitney and ANOVA assume different people), because averaging per person and condition cures only
the first. The scatter plot asks the same (scatter_repeated). run.js counts one test per test block and one per relationship below a
scatter plot (r, rho and tau together are one). shownP (sources.js) adds digits while a p would be rounded to 0.050: the verdict uses
the exact value, and "p = 0.050" beside "p < 0.05" contradicts itself. The hints of WRONG_P (blocks.js) say that the p is not right: they
have the colour of a warning, on the page and in the saved report, all other hints stay grey.

Names of classes and bars: a class is written as ">= 18, < 30" with the mathematical signs, a bar of the histogram as
"0 … 2". An empty cell shows "-". None of them uses a long dash, texts of the app have none.

One file per block, index.js names what the rest of the app uses:
  blocks.js table.js rows.js numbers.js sources.js run.js   lists of blocks, reading cells, running the steps one after another
  compute.js reshape.js join.js                              new columns, wide and long, a second table
  charts.js testBlock.js                                     what the chart and the test block return
  distributions.js significance.js correlation.js            the statistics. isFlat (numbers.js) finds values that only differ by
                                                             rounding: three times 0.1 has no spread, so there is no test
  analysisExamples.js                                        the invented practice tables and the ready analyses of "New analysis"
```

### `frontend/src/utils/analysis/analysisReport.js`

```text
A whole analysis as ONE file to hand on or to print: every block with what was set (reportSettings.js), the table it made, its chart as
a picture and the numbers of a test. The file loads nothing: no script, no font, the pictures are inside it. This code needs no
browser; the page brings the texts in the language of the app and the pictures of the charts.
```

### `frontend/src/utils/files/chartImage.js`

```text
"Save as picture" under every chart of the analysis builder. Bars, lines and points are drawn on a canvas (chart.js), the box plot is
an SVG of the app; both become a PNG, twice as sharp as the screen. A picture is always LIGHT, whatever the theme of the screen,
because it goes onto paper or a slide. The chart components draw themselves light for the moment of the copy
(utils/ui/chartTheme.js) and tell this file how (registerPicture), so the report of an analysis gets the same pictures.
```

### `frontend/src/utils/files/clipboard.js`

```text
Copy text: the clipboard API needs a secure context (localhost or HTTPS); in the lab network over plain
HTTP the old copy command is the fallback. Returns false if both are blocked (the caller shows the text).
```

### `frontend/src/utils/files/qrcode.js`

```text
Small QR code generator (ISO/IEC 18004) for the printed access sheet, without an extra package.

  qrMatrix('http://192.168.1.20:5173/login?username=S001')  -> boolean[][] (true = dark)
  qrSvg(text, { scale: 4, margin: 4 })                      -> '<svg...>' string

Byte mode (UTF-8), error correction level M (15 % of the code may be damaged), versions 1-20
(up to 666 bytes), the mask with the lowest penalty is chosen. The algorithm follows the
standard; tests/unit/files/qrcode.test.js checks the structure, and the codes were checked with an
independent decoder.
```

### `frontend/src/utils/files/sampleMedia.js`

```text
A sample picture and a sample tone made by the app itself, so the learning path can practise stimuli with somebody who has no file at
hand. Shipped media files would be pictures somebody owns the rights of. The picture is drawn on a canvas, the tone is
calculated; nothing is downloaded.
```

### `frontend/src/utils/forms/metadataValues.js`

```text
One place for how the answer to a question looks in the UI, how it is sent to the API and how it is shown in reports, for every
question type (stored forms: docs/datamodel.md).

Numbers are typed as text (utils/forms/numbers.js: numberIn): a comma and a point are both a decimal sign, a
whole number has no separators. The browser field type="number" drops "7,5" without a word in some languages.
BOOLEAN and RANKING start without an answer, so an untouched question is not stored as "no" or as the order of its options.
```

### `frontend/src/utils/forms/questionTypes.js`

```text
Names and symbols of the question types (MetaDataDefinition.DataType). A new type has to be known in all these places. The tests report
a missing migration, text, check, explanation or field, a type questionnaire.html does not name and one that is compared or summed up as
plain text without a decision, but not every other forgotten place:
  backend   models/metadata.py with a migration, serializers/metadata.py (which limits and options it has),
            services/forms/answer_values.py (_NORMALIZERS, _check_limits), services/dates.py (days and times),
            services/forms/conditions.py (NUMBER_TYPES, CHOICE_TYPES),
            services/forms/answer_search.py (how it is compared), services/forms/form_columns.py and
            services/imports/import_values.py (one column or one per option),
            services/analysis/stats.py (summarize), services/analysis/study_analysis.py (CONDITION_TYPES),
            services/exports/session_export.py (TYPED_IN_NUMBERS, _typed), services/exports/export_codebook.py (TYPES, _values) with the
            German word in server_messages.py, services/addons/addons.py and utils/addons/addons.js in the web app (OUTPUT_TYPES, only if
            add-ons may return it)
  at home   resources/questionnaire.html: validate, apiValue, restore, usable, fulfilled, limitText, inputOf, questionBox and TEXTS (both
            languages are in the file)
  web app   utils/forms/questionTypes.js, metadataValues.js (FORM_VALUES, CHECKS, FORMATS, toApiValue), conditions.js, numbers.js;
            components/ui/MetadataValueInput.vue; components/domain/forms/QuestionDialog.vue and MetaDataFilterModal.vue;
            components/domain/runner/StandardMetadataForm.vue (limitText); components/domain/analysis/StudyQuestionsTab.vue (a new kind of
            summary); locales/de.json and en.json (views.metadata.type_..., analysis.type_... for a new kind of summary)
  manual    MANUAL.de.md and MANUAL.md, chapter 4: the table of the question types
The lists of numbers differ on purpose: conditions and statistics count a scale as a number (NUMBER_TYPES, NUMERIC_TYPES, isNumeric), the
field, its limits and the CSV only mean what somebody types in (TYPED_IN_NUMBERS, isNumericType).
```

### `frontend/src/utils/help/docImages.js`

```text
The pictures of docs/images as the app knows them. Vite bundles every PNG of that folder; docImage('de/start-page.png') gives its
address. inlineImages(html) replaces the addresses by the picture itself (data:), because a downloaded guide is one file that must
work on another computer. The guide file next to the setup (scripts/guide-files.mjs) reads the PNGs from the folder instead, because
it is built without Vite.
```

### `frontend/src/utils/help/guides.js`

```text
The short guides (docs/guides/<id>.de.md and <id>.en.md), shown on the page "Guides" with the renderer of the manual and
handed on as ONE HTML file that opens on every computer. composables/help/useGuides.js reads the files: Vite puts them into the page
that shows them, so they are loaded only there and work without internet. Beside them the guides of the lab (/api/lab-guides/).
The page (views/GuidesView.vue) keeps its tabs in the address (?tab=tours, ?tab=keys), so the help menu and the key "?" can link to them.
```

### `frontend/src/utils/help/markdown.js`

```text
Small, safe Markdown renderer for the manual and the guides. It knows what they use (headings, paragraphs, nested lists, tables, quotes,
rules, **bold**, *italic*, `code`, links) and escapes everything else, so no HTML written in the text can reach the page. The page
passes the result through DOMPurify as a second line of defence.

A picture becomes an image only when its target is a PNG directly in docs/images/de or docs/images/en and the caller passes
`options.image`, a function from the name to an address. Every other target (a web address, another folder, data:) is shown as its text.
Why so narrow: guides can also be written in the app by the lab, and a text typed there must not make the page load a picture from the
internet.

Every picture carries its size (1280 x 800, tests/unit/safety/doc-pictures.test.js checks the files). Otherwise a picture that loads
while the page is gliding to a chapter pushes that chapter away, and a click on a link ends somewhere in the middle of the manual.
```

### `frontend/src/utils/help/quickSearch.js`

```text
Quick search (Ctrl+K): pages of the app, studies, subjects and device models. An entry: { kind, label, context, route, also }
  label    what is searched and shown ("Subjects", "Emotionsstudie 2026", "P-004")
  context  where it belongs, searched as well but weaker ("Lab lists")
  also     further names of a page that are never shown, searched like the context
A search finds entries in which every typed word appears (case and accents do not matter: "muller" finds "Müller"). Best first: the
label starts with the search, a word of the label starts with it, the label contains it, only the context matches. Equal entries
keep their order. A word with a hyphen is also found without it ("ruheeeg" finds "Ruhe-EEG").
```

### `frontend/src/utils/help/shortcuts.js`

```text
The keyboard shortcuts as a list and the rule for the key "?": not while somebody types into a field. The arrows here are key caps, drawn
by IconText; besides utils/ui/iconText.js the only place where such characters may stand in code.
```

### `frontend/src/utils/help/tours.js`

```text
A tour is a list of steps; each step points at a real element of the app and explains it. Nothing is blocked: the user clicks as usual.
Steps with `waitFor` wait until the user did it, then the tour goes on by itself. The engine is composables/help/useTour.js, the
display components/help/TourOverlay.vue.

Texts: tour.<tour id>.title /.desc and tour.<tour id>.steps.<step key>.title /.body (locales de/en).

Step fields:
  key        name of the step (texts), unique in the tour
  route      page to open first: a path, or (ctx) => path; ctx = { practice } (see useTour)
  target     data-tour value ('launcher-event') or a CSS selector ('.table-container'); none = centred
  waitFor    the step ends when this is true: CSS selector that must exist, { route: '/path' }, { routeMatch: pattern } or
             { gone: selector }; without waitFor the user clicks "Next"
  optional   skip the step when its target does not exist (e.g. a button the role does not have)
  params     (ctx) => values for the text ({study}, {subject})
  keepFocus  the card does not take the keyboard focus (steps in which the user types into a dialog)
Tour fields:
  pages      starts of addresses the tour explains. "Explain this page" takes the tour with the longest matching start
             (pageTour); '/' fits the start page only. It begins at the step of the page that is open (pageStep)
  practice   works in the practice study of the account, so nothing real is changed; always begins at its first step
  needs      a page the account must be able to open
  edit       an area: only for accounts that may edit there (the hands-on tours build real entries)
  staff, subject   only for the team, only for accounts linked to a subject
LEARNING_PATH is the one path of hands-on tours, ADMIN_PATH the one of the administration; a tour on neither is a short tour of its pages.
```

### `frontend/src/utils/sessions/desk.js`

```text
What the browser remembers for the desk pages: the open panels, and for the presentation the marker group of each playlist
and the roles of each group. Per playlist, not simply the last one: another study at the same computer must not get the
markers of somebody else.
```

### `frontend/src/utils/sessions/preflight.js`

```text
The states of a check before a presentation. "todo" is not "err": a fresh page shall not show red crosses for everything not chosen yet.
  ok    done
  warn  informative, not blocking
  wait  being prepared (media are loading)
  todo  still to choose
  err   a problem (e.g. the engine is not connected)
```

### `frontend/src/utils/sessions/sessionPlan.js`

```text
What comes next: nextAppointment() is the first appointment of a group without a session, plannedRows() lists everybody
who may start (in a group, no begun session, study not over unless it is chosen), nextInLine() names who follows after a
session, sections() sorts the list of sessions. launchRequest() turns a row into what POST sessions/ needs.
Works on data the page has loaded anyway, so there is no extra request.
```

### `frontend/src/utils/signals/xdfViewer.js`

```text
Helpers of the viewer in the session report; backend: services/signals/xdf_data.py. The time window (zoom, shift, one segment) follows
the same rules as clamp_window there.
```

### `frontend/src/utils/studies/assignments.js`

```text
Sessions belong to a phase (group + page group), not to the assignment of a subject. Removing a subject from a group therefore keeps its
sessions, but they no longer match the subject's groups. The views use these helpers to warn before that happens.
```

### `frontend/src/utils/studies/componentKinds.js`

```text
The kinds of components with their symbol, their empty settings and what has to be filled in. The kinds are part of the program (a kind
without code in the runner shows nothing), so the table ComponentType has no page of its own; names a lab changed are still shown.
MEDIA holds one file or several pictures in media_asset_ids; the server stores a single file as media_asset_id.
mayBuild leaves out a kind whose own right is missing (add-ons), so nobody fills in a dialog the server refuses at the end.

A new kind has to be known in these places. No test finds every forgotten one:
  backend   a migration for the row in ComponentType, serializers/component.py (checks its parameters),
            services/sessions/snapshots.py (_component_snapshot: what a session keeps of it), session_progress.py (_component_state:
            when it is done), session_report.py (what the report shows)
  web app   componentKinds.js, componentTypes.js, components/domain/studies/ComponentSettings.vue (its settings),
            components/domain/runner/RunnerBlock.vue and PreviewPage.vue; locales (component_types)
The questionnaire for at home leaves it out by itself (home_content in services/participants/take_home.py).
```

### `frontend/src/utils/studies/creators.js`

```text
hasSeveralCreators(items): the column "creator" only appears when a list holds more than one (an empty creator counts as one). In a lab
with one account it would carry the same name in every row and push the row buttons towards the edge of a laptop.
```

### `frontend/src/utils/studies/studies.js`

```text
onlyStudy(): the study a page may choose by itself, the only one that is not a practice study. "Sitzung starten" and "Study evaluation"
use it, and only while no tour runs: a tour asks for the practice study and would otherwise find its step already done with
the wrong study. The export keeps "all studies", there the study is a filter and not a choice.
```

### `frontend/src/utils/studies/templates.js`

```text
Where each piece of ready content is offered: always on the page that needs it, behind "From a template" (TemplatePicker.vue,
useTemplates.js; backend services/studies/templates.py).
  Formulare       the ready questionnaires
  Bausteine       welcome texts, consent, the ready tasks
  Markergruppen   the standard markers, with or without disturbances
  Termine         the two ready experiments, as cards with their own button: an experiment is one whole appointment, no pack
With ?templates=1 in the address the dialog opens by itself: the start page of a new installation leads there.
```

### `frontend/src/utils/system/backupReminder.js`

```text
Reminder on the start page for whoever may see the backups: the newest one of any kind is too old (reminder_days of
services/system/backups.py) or there is none. The server says whether there is a study at all (has_studies), because an account that
manages backups may not see the studies. The practice study does not count: the tours create it by themselves. The automatic
backup runs when the app starts, so a computer that runs for weeks without a restart would otherwise go unnoticed.
```

### `frontend/src/utils/system/errorReport.js`

```text
Unexpected JavaScript errors of the app: told to the user once and written to the log of the server (backend views/client_errors.py).
watchErrors(app, window, tell) listens to Vue (app.config.errorHandler), to promises nobody caught and to window errors; main.js passes
the function that sends the reports. Failed requests are not reported: the API client shows those itself (services/api.js).
```

### `frontend/src/utils/ui/a11yLabels.js`

```text
Connects form labels with their fields while the app runs, so nobody has to give about 100 fields an id by hand: a label without "for"
whose parent element contains exactly one field gets "for" = the field's id (created when missing). Without that, screen readers
do not announce the label and a click on it does not focus the field. Labels that already have "for", labels that contain their
field, and groups with several fields (date + time, checkbox lists) are left alone.
```

### `frontend/src/utils/ui/chartTheme.js`

```text
chart.js draws on a canvas and knows nothing of the colour tokens of the app: its labels stay dark grey and its grid lines black, hard to
read on a dark page. Here the colours are read from the tokens, so every chart follows the theme (useChartColours.js draws it again when
somebody switches). withLightTheme draws a part of the page with the LIGHT tokens for a moment, for saved pictures and the report.
seriesColour gives the colours of several rows of values in one chart. themed() also hands the language of the app to
chart.js, which would otherwise write the numbers at the axes in the language of the browser.
No import of chart.js: this file is small and may be loaded by pages without a chart.
```

### `frontend/src/utils/ui/dateInput.js`

```text
parseDateText(text, kind, language) -> ISO text, '' for an empty field, null for something that is no date.
dateText() is the way back. Two-digit years up to ten years ahead belong to this century, the others to the last one.
In English 2/1/2026 is refused: day or month first cannot be told.
```

### `frontend/src/utils/ui/editorHtml.js`

```text
Text blocks and the editor (Quill 2 in @vueup/vue-quill). Texts stored by Quill 1 write lists as <ul><li> and <ol><li>; Quill 2 writes
every list as an <ol> whose items say what they are (<li data-list="bullet"> or "ordered") and does not understand the old form when
a text is put into the editor: bullet lists would vanish, numbered lists become plain lines, and the next save would store that.
toQuill2Html rewrites the old lists before a text goes into the editor. Text of Quill 2 passes unchanged; the runner shows both
forms (components/domain/runner/StandardTextBlock.vue).
```

### `frontend/src/utils/ui/firstInvalid.js`

```text
The first field with an error gets the focus: in the dialog on top, or in the part of the page that is passed on. In a long dialog
the message stood above the visible part, and "Save" looked like a dead button.
```

### `frontend/src/utils/ui/icons.js`

```text
The symbols of the app, drawn in the style of its logo: one line, 2 px wide, round ends and corners, no fill, on a grid of 24 x 24, in
the colour of the text (currentColor). No emoji, because every system draws them differently (Windows shows flags as two letters).

Every symbol is a list of path data for <AppIcon name="..." />. A dot is a path of length zero ("M12 17h.01"): the round end makes it
round. Only plain shapes, nothing here comes from a user.
```

### `frontend/src/utils/ui/layout.js`

```text
sidebarStartsOpen(width): the menu starts closed in a window narrower than NARROW_WINDOW (900 px; at 768 px the open menu takes a third of
the window), open otherwise and when the width is unknown. Opened in a narrow window it lies over the page with a shade behind it and closes with the next page. It follows when a window
crosses the limit. A tour opens the menu; in a narrow window only for the steps that point into it. The closed menu is also hidden
from the keyboard and screen readers (visibility: hidden after the transition).

pageOf(route) names what the main view shows: the address without the part after #, or only the path for a page that writes its own
choice into the address (meta.keep in router/index.js: the tabs of a study, the study of the study analysis). MainLayout.vue builds the
view anew when this name changes, and the router asks about unsaved input for the same reason. So the menu entry of the page that is
open asks as well when the address carries more than the entry does (the presentation opened from a session).
```

### `frontend/src/utils/ui/recordNames.js`

```text
recordOfPage(path) maps the address of a list to the kind of record it holds, recordOfUrl(url) the address of a request. From them come the
button ("New study"), the title of the dialog ("Edit study") and the message after saving, texts under records.<kind>. One map
instead of a prop per view: a new list gets its name by one line here, and safety/lists.test.js checks that every page exists in the
router and every kind has its texts in both languages. Unknown pages fall back to the general texts.
```

### `frontend/src/utils/ui/routeQuery.js`

```text
queryId(value): a record number from the address of a page (?sessionId=7), null for anything else. A page opened from a bookmark or the
browser history may lack it; the page then says what is missing instead of asking the API for "undefined".
```

### `frontend/src/utils/ui/safeHtml.js`

```text
The only place that cleans HTML (DOMPurify) before the page shows it: text blocks, guides and manual. It keeps the target
of a link, so a link in a text opens beside the running session instead of replacing it.
```

### `frontend/src/utils/ui/standardTexts.js`

```text
Texts that come with the database are English there (migration 0002_standard_data.py) and are translated on display as long as nobody
changed them. A text a lab wrote is never overwritten, and no migration has to guess a language.
  standardTexts.js                 descriptions of biosignal types and roles
  utils/signals/modalities.js      names of the biosignal types. The key is the name, not the identifier: reports and recordings
                                   only carry the name
  utils/studies/componentTypes.js  names of the component types
Con: the shipped texts exist twice; safety/lists.test.js fails when they drift apart.
```

### `frontend/src/views/admin/ServerView.vue`

```text
Leads through the change: enter, check, then only the choices that fit what was found (an empty server: move or only
connect; a filled one: only connect). Creating database and user is folded and opens by itself when the check
says that one of them is missing.
```

### `frontend/src/views/analysis/AnalysisBuilderView.vue`

```text
One saved analysis: blocks from top to bottom, under each the table it makes. Changes are saved by themselves, one request after
the other (useSaveQueue), so an older version never arrives last. When saving failed, leaving the page asks.
```

### `frontend/src/views/sessions/DevicesView.vue`

```text
"Devices & recording": connect, look, record in one place. There are two ways to record (values into the database, or one XDF file over
LSL), and which one is right depends on how a device sends, which nobody knows beforehand. They are two ticks; one button starts what is
ticked, LSL first as in the presentation. The page opens with the right to view sessions or biosignals (PATH_ANY_AREAS in
utils/accounts/permissions.js); each half shows itself only with its own right and when its area is not hidden (utils/accounts/modules.js).
Everything that arrives gets a tile, the chosen one the stage. A message names its signal with "kind" (the code of a Modality;
sampleKind in utils/signals/biosignal.js); without it, or with "bpm", it is the pulse. Connecting devices through add-ons is
deliberately NOT a feature: docs/biomarker-adapter.md, section 0. As in the presentation, a session that is only typed counts as not
chosen yet, and the start waits. Without an answer of the engine and without any signal nothing can be recorded, so the start stays
locked. An error of the search for streams alone does not lock it as long as something arrives.
```

### `frontend/src/views/sessions/SessionControlView.vue`

```text
The presentation. Stage, film strip and bar, everything else in panels (PanelDock). The order at a stimulus: put it in,
decode the picture, wait two frames, send the marker, and only then update the rest of the page (progress, 60 ms later).
A picture that cannot be shown is written into the log. With the black screen between the stimuli a stimulus without a duration has a
button to go on, too.
The planned course of the study (flow of the component) is taken over and locked; "Change for this session" unlocks it, the
report names the difference. The mixed order comes from session, component and repeat (mixedOrder in
utils/sessions/presentationFlow.js), so it is the same after a reload and different for every session. choosePlanned finds the
place when a playlist is shown twice.
Typing in the field of the session drops the session chosen before, and the start waits until a session or "No session (test run)"
is chosen: a run and its markers cannot be moved to another session afterwards. For the same reason the sentence after a run names the
session of the run (shownTo), not the one chosen since.
Leaving is asked about from the click on "Start" on, not only once the first stimulus is shown: the recordings may take seconds to
start. A run that was created after the page was left is closed as stopped at once (hasLeft), or it would go on without a screen.
```

### `frontend/src/views/sessions/SessionRunnerView.vue`

```text
A running session, page by page. "Next" calls submit() of every block (savePage) and then opens the next page; after the last one it
sends sessions/<id>/finish/. Without an answer, with a 5xx or with 401, 408, 409 or 429 it stays on the last page. Any other
refusal (4xx, isRefused in utils/apiErrors.js) does not hold it there, because trying again would not help: the session shows its end,
and a 400 shows no message (services/api.js). A new reason to refuse the end has to be handled in nextPage.
Input counts as unsaved when an event reaches the page (markDirty), except from a dialog on it: that one asks for itself.
When no answer came at all, the message adds that the answers are still on the page and which button to press again (tellAnswersAreKept).
The server does not know which pages were opened, only what was stored on them (complete and has_data of page_progress).
```

### `frontend/vitest.config.js`, `frontend/tests/unit/browser-code.js`

```text
Two groups of tests: "pages" are the files that import mountPage.js, "plain" are all others. Vue files are translated in two
ways, for the server and for the browser. mountPage.js draws pages like a browser does, so its tests need the browser way.
browser-code.js asks for it and adds nothing else: there is no DOM. The group is found from the import, nobody keeps a list.
```

## Tools

### `tools/project_setup.py`

```text
Complete setup of a project folder; setup.bat finds Python and calls this.

    setup.bat                  everything that is missing or out of date: Python environments, packages of backend,
                               engine and web app, database, test browser, one icon on the desktop
    setup.bat check            only looks: what is set up, what is missing? Changes nothing (test.bat setup)
    setup.bat no-icons         no icon on the desktop           setup.bat no-test-browser
    setup.bat yes              no questions (answers "no" to "install Node.js now?" and "start now?")

Safe to run again after every update: what is already there is found and skipped. Whether the packages match
requirements.txt / package.json is remembered in a small stamp file, so a second run takes seconds.
Log: test-results\setup.log.
```

### `tools/setup_window.py`

```text
The steps of tools/project_setup.py on a page instead of a console window, behind setup.bat and, when something is missing, behind the
desktop icon of the project folder (app_window.py opens this window first).

    setup.bat                                   finds Python, then hands over to this window. Without Edge or Chrome, and with
                                                words such as "check" or "yes", the setup stays in the console
    pythonw.exe tools\setup_window.py start-after   from the desktop icon: starts the app when all is set up
    python tools\setup_window.py open-window   from setup.bat: starts the window with the pythonw.exe beside this Python and
                                                ends with 0, or with 1 if no window can open here. The path never goes through
                                                the console: it reads the umlaut of a user name with another code page

Closing the window while the setup runs stops it: what is set up stays, and the next start goes on from there.

How it runs without black windows: pythonw.exe has no console, so this file starts itself once more with python.exe
and a console nobody sees (launch.hand_over_to_hidden_console); pip, npm, PowerShell and winget share that console.
A Windows job ends them when this program ends. Who may talk to the page: tools/local_page.py. It runs nothing but the setup.
```

### `tools/app_window.py`

```text
The EEG Framework in a window of its own, behind the desktop icon of an installed copy and of the project folder.

    tools\app_window.bat        a window without address bar and tabs shows a start page (what is being started, or what
                                failed and where the log is), then the app. Closing it stops backend, engine and web app
    tools\app_window.bat probe  the window probe (test.bat start-probe): start, open the real window, ask every
                                part, close the window, check that everything has stopped

The window is the "app mode" of a Chromium-based browser that is already on the computer, with a browser profile of its own. This
program starts the browser, and when the browser ends, it stops the parts. Without such a browser the console start with
the default browser takes over (tools\launch.bat).

The icon starts this file with pythonw.exe: there is no console, so every message is a small dialog or stands
on the start page, the children are started without windows, and a Windows "job" ends them should this program
die. What happens is written to logs\window.log.
```

### `tools/support_package.py`

```text
Help package: one file for the person who looks after the EEG Framework when something does not work.

    tools\support_package.bat            (project folder)          Start menu -> "Create a help package" (installed copy)
    python tools\support_package.py [quiet] [to=<folder>]

It writes EEG-Framework-Help-Package_<date>.zip to the desktop (or into the folder named with to=) and shows it in
the Explorer. Inside:

    README.txt          what is in the package and what is not
    overview.txt        version, folders, Windows, free space, which ports answer, names in the data folder
    database.txt        state of the database: migrations, a check, how many rows every table has (numbers only)
    packages_*.txt      versions of the Python packages of backend and engine
    logs\...            the logs of the last starts (the end of each), the last test run and the last setup build

What is NEVER inside, because the package is made to be sent by e-mail to someone outside the lab:

    the database, media, recordings, backups, the outbox with e-mails, the key of the installation, the values of
    settings (.env: only the names), passwords. E-mail addresses in logs are replaced by <E-Mail>, long keys and
    the rows PostgreSQL names in an error (DETAIL) by <...>. Logs can still contain account names and identifiers of
    subjects, README.txt says so (LIESMICH.txt in a German installation).

Why a tool of its own and not only the button in the app (it calls build of this file): the package is needed most when the app
does not start.
```

### `tools/build_installer.py`

```text
Builds the setup program: one file that installs the framework without Python, Node.js or administrator rights.

    scripts\build_installer.bat           package -> package probe -> setup file -> installation probe
    ... package                           only the package folder and its probe (needs no Inno Setup)
    ... tool                              fetches Inno Setup once
    ... labrecorder                       fetches LabRecorder once
    ... no-probe                          package and setup file, no installation probe
    ... release                           everything, then the files of a release in build\release (docs/DEVELOPER.md, section 6)

What happens:
  1. The web app is built (frontend/dist), if it is not up to date.
  2. The package folder build\package is filled: the program (backend, engine, tools of the start, built web app),
     the packages of both venv folders, and a copy of the Python this computer runs the framework with.
     LICENSE, THIRD-PARTY-NOTICES.md and the license texts of the web app (frontend/dist/licenses.md, written by Vite) belong to it.
     Never part of it: database, media, backups, logs, keys, settings files, recordings, tests, node_modules.
     The file installation.json marks the folder as an installed copy and names its data folder.
  3. Package probe: the package starts on its own, with its own Python, a search path without Node.js and an
     empty data folder. Every part answers, everything stops again.
  4. Inno Setup (free, https://jrsoftware.org/isinfo.php) packs the folder into build\setup\EEG-Framework-Setup-<version>.exe;
     a copy lies in the project folder as EEG-Framework-Offline-Installer.exe. LabRecorder is part of it when
     tools\LabRecorder\ holds it or "labrecorder" fetched it. Next to both lies the guide "First installation" as one HTML
     file per language, made by frontend\scripts\guide-files.mjs; without Node.js it is left out with a hint.
  5. Installation probe: a second setup file with its own identity is installed without questions into a folder
     below build\ (with a blank and an umlaut in its name), started there the way the start menu entry starts it,
     updated (refused while the framework runs, complete otherwise) and removed with its own uninstaller. A folder with
     other files has to be refused.

Both downloads (addresses and SHA-256 in INNO and LABRECORDER) are checked before they are used. The web setup downloads from the
repository named by EEG_REPO, else REPO in this file. Results: test-results\installer\report.txt.
```

### `tools/installer/uninstall.iss`

```text
Part of both setups: the window that asks about the data when the program is removed. The [Dirs] entry keeps
uninsneveruninstall; only the code here may delete the data folder, after a tick and a second question whose default is No.
It asks in InitializeUninstallProgressForm, before the first file goes and before the progress window is visible.
A silent removal (/SILENT, /VERYSILENT) never deletes data.
```

### `tools/installer/common.iss`

```text
What both setups share: texts, data folder, start menu, desktop icon, and what an update empties first ([InstallDelete], also the .bat
files that version 1.0.0 had in the program folder). Icons of version 1.0.0 start tools\fenster.py. StartsVersionOne finds that path in
the .lnk file; such an icon on the desktop or in the taskbar gets the new program even when the tick for the desktop icon is not set,
otherwise it would do nothing. Icons of a project folder name another path and stay as they are.
```

### `tools/installer/folders.iss`

```text
Part of all setups: which folder they take. An update empties backend, docs, tools ... in the chosen folder and removing the
program deletes the whole folder, so a folder with other files is refused. Allowed are a new or empty folder, the folder of the
last installation and one that holds OwnFile (sprache.ini of an installed copy, .git for the developer setup). The check runs
twice: on the page with the folder, and in PrepareToInstall, because the page is skipped at an update and in a silent setup.
PowerShell is started with its full path: Windows looks into the current folder first, which is the download folder here.
```

### `tools/local_page.py`

```text
The web server of the two local pages, the test page (test_runner_window.py) and the setup window (setup_window.py). A small web server that
starts programs must not be reachable for others, and a rule about that must not exist twice.

    Handler     answers "/" with the page of the window, "/api/ping" with its name (so a second start finds the first) and
                "/favicon.ico". Everything else needs the key of this start (header X-EEG-Key, compared in constant time; the
                page gets it built in, other web pages cannot read it). Every request has to name 127.0.0.1 or localhost
                with the port as host, a POST also as origin, and carry JSON (an object, at most MAX_BODY bytes).
    Server      listens on 127.0.0.1 only, its threads end with the program; the port is free again at once (not on
                Windows, where "reuse address" would let two programs share a port).
    open_server the first free port of a list, or an error with the text of the window
    running_page the address of a window of the same name that already runs

Part of the installed program, because app_window.py takes open_server for the start page. The two windows are not.
```

### `tools/installed_app.py`

```text
What an installed copy needs when it starts. An installed copy is the folder the setup program writes: the program with
its own Python in python\, the packages of backend and engine in their venv folders, the built web app, and
installation.json, which names its data folder.

  * A venv notes the full path of "its" Python in pyvenv.cfg, the path of the computer the package was built on. repair writes the
    path of this copy instead, after the installation and at every start, so the folder may be moved or copied (e.g. to a USB stick).
  * While the framework runs it holds a named mark (a Windows mutex). The setup program looks for that mark and
    asks to close the framework before it replaces the program.

    python\python.exe tools\installed_app.py        repairs and says what it did (the setup program calls this)

The data folder notes in version.json which version of the program used it last. The start compares (Launcher.prepare_all in
tools/launch.py):
  * the program is NEWER than the data: the database is backed up before it is changed
  * the program is OLDER than the data: the start refuses. A newer version may have changed the database in a
    way the older program does not know; starting anyway could damage data. Nothing is touched.
```

### `tools/project_checks.py`

```text
The first line of the safety net: files that are edited by hand and break quietly. No packages, no server, a few seconds. What it
checks: docs/TESTS.md.

    python tools\project_checks.py                       (test.bat runs it in every suite)
    set EEG_CHECK_ROOT=<folder>&& python tools\project_checks.py    (the self-test checks a sabotaged copy)

EEG_SKIP_TOOL_TESTS=1 leaves out tools/tool_tests.
ImportDirectionTests keeps the layers apart (docs/DESIGN.md, "Where a file lives"); imports inside functions count as well.
```

### `tools/python_bundle.py`

```text
Writes backend/eeg_api/resources/python_pack.json anew, for a newer Pyodide or another library: unpack the full archive of a
Pyodide release, `python tools/python_bundle.py <folder> --number <old + 1>`. Libraries Pyodide does not carry (MNE,
NeuroKit2) come from PyPI, pure Python only. The versions named in the guides, THIRD-PARTY-NOTICES.md and the click test
have to follow.
```

### `tools/run_tests.py`

```text
Test runner behind test.bat and the test page. The suites, their commands and their results: docs/TESTS.md. A missing prerequisite
(packages, test browser) is named with the command that installs it; in the menu the runner offers to do it.
The test centre of the app reads summary.txt (services/system/test_centre.py): whoever changes its wording changes both.
```

### `tools/sabotage.py`

```text
Self-test of the safety net (test.bat self-test). A copy of the project is made (test-results\<run>\self-test-copy, without data, venv
and node_modules). For every probe one typical mistake is built into the COPY, and only the test that has to find it runs against
it. "found" means that this test fails and names the problem. A probe whose spot in the code no longer exists is "not applicable":
adjust it here.

Probes that only exchange a text stand in tools/sabotage_probes.json (file, old, new, test, expect); the others, which
rename files or change JSON, are written here. Layers: project, frontend (tests/unit/safety reads the copy over
EEG_CHECK_ROOT, vitest.config.js points the import path @ to the copy as well, otherwise an import would test the real
project), backend, engine, and pages: vitest runs INSIDE the copy, whose node_modules is a link (a junction on
Windows) to the real one. The link is taken away before the copy is deleted.
```

### `tools/launch.py`

```text
Starts all parts in one console window. The desktop icon uses the Launcher of this file through tools\app_window.py; this console start
is for the lab network mode, the start probe and computers without a Chromium-based browser.

    tools\launch.bat            this computer. The browser opens as soon as all three answer. Closing the window (or
                                Ctrl+C) stops everything
    tools\launch.bat lan        lab network mode (like start.bat lan): the stable server on port 8000 for tablets
    tools\launch.bat probe      start, check that every part answers, stop again (test.bat start-probe)

What the parts print goes to logs\backend.log, engine.log and frontend.log (overwritten at every start), what
happens before the start to logs\start.log.

A port counts as taken when something answers there, or when Windows keeps it for others (Hyper-V, WSL): then nothing answers, but
bind() is refused with error 10013. An installed copy whose data folder is unknown does not start: its data would lie in the
program folder, which the next update deletes. A `$` or `%` in the user name is fine, only a variable that was not filled in counts.

With a server (installed_app.server_active: server.json or EEG_DB_HOST) the check of the connection comes first and stops the
start when it fails. The note of the version in the data folder belongs to the database file and is left alone then;
the server keeps its own. A scheduled change (server_pending.json) runs before everything else and may take hours,
and so may a restore or a backup with many recordings (STEP_TIMEOUT). A step that is not required and fails is shown as "did not
work", and the start goes on. A step that runs when the window is closed is not cut off, it ends by itself.
```

### `tools/test_runner_window.py`

```text
The test page: tick the suites, press start, watch every step turn green or red. It speaks the language of Windows (installed_app.german); the
output and the logs of tools/run_tests.py are English, shown_text() translates the steps for the page.

    tools\test_runner_window.bat                    opens http://127.0.0.1:8020; closing the black window ends the page and a running test
    pythonw.exe tools\test_runner_window.py         the test centre of the app: a window of its own (Edge or Chrome); closing it ends
                                                    the page and a running test. The tests run in a console nobody sees

Who may talk to the page: tools/local_page.py. It runs nothing but the suites listed in OFFERED, through tools\run_tests.py.
```

### `tools/count_tests.py`

```text
The numbers of tests in docs/TESTS.md, counted from the sources. They stand between markers, <!--n:backend_tests-->429<!--/n-->:

    python tools\count_tests.py               shows the numbers and whether docs/TESTS.md is up to date
    python tools\count_tests.py --write       writes them into docs/TESTS.md

The project checks fail when a number is out of date. Counted are test functions in the source code, not runs.
```
