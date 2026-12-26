# Modules of the EEG Framework

> **Context for AI assistants.** This file describes every module in detail so that an AI knows the reasons behind the
> code before it changes anything. It is not meant to be read from start to end. People find the overview in the
> [design notes](../ENTWICKLUNG.md).

What each module does and why. The code itself carries no comments, so this file is the comment of the code. Paths are
relative to the project folder. Search for the path of a file to find its section, and change the section together
with the file.

## Backend

### `backend/serve.py`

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

## Backend: eeg_api

### `backend/core/server_mode.py`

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

### `backend/eeg_api/audit.py`

```text
Who is doing the current request: set by CurrentUserMiddleware, read by AuditBaseModel.save
to fill created_by / changed_by automatically - also for rows that services create on the side
(e.g. the snapshot rows of a session launch).
```

### `backend/eeg_api/entrance.py`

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

### `backend/eeg_api/file_names.py`

```text
One place for every file and folder name the app makes from a text somebody typed (study, subject, slot, upload).
safe_name(text, fallback, limit) and safe_file(name) keep letters, digits, "-", "_" and "."; they shorten long names,
cut dots at the end and add "_" to names Windows reserves (CON, AUX, COM1 ..., also "com1.txt" -> "com1_.txt").
Before, a study called "Aux" or "???" or one with 150 letters could not take a recording on Windows or broke the export.
name_download(response, name) writes the header of a download with the name in UTF-8 (RFC 6266), so that letters
outside Western Europe survive. The page reads it in utils/files/files.js (fileNameOf).
```

### `backend/eeg_api/mail_backends.py`

```text
E-mail backend for EEG_EMAIL_MODE=file: every message becomes its own.eml file.

Django's built-in file backend appends all mails of a connection into one.log file; an.eml
file per mail can be opened directly in Outlook, Thunderbird or Windows Mail, checked and
forwarded by hand. Folder: settings.EMAIL_FILE_PATH (default <project>/outbox).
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
A body above DATA_UPLOAD_MAX_MEMORY_SIZE (50 MB, core/settings.py) is refused before it is read, answer 413: Django
REST Framework does this itself since 3.18, api_errors.py turns it into a readable message. Files are not affected,
they come as multipart. The largest honest body is an analysis with pictures (about 18 MB). Without the limit anybody
in the lab network could fill the memory with one request, even without an account.
```

### `backend/eeg_api/password_policy.py`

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
Start passwords the app makes itself follow the rules (services/accounts/accounts.py generate_password).

PolicyPasswordValidator stands in AUTH_PASSWORD_VALIDATORS (core/settings.py) instead of Django's
MinimumLengthValidator; the other three validators of Django stay. The page shows the same rules while a password is
typed (frontend: utils/accounts/passwordRules.js) - the server stays the one that decides.
```

### `backend/eeg_api/permission_check.py`

```text
AreaPermission is the default permission of every view: it finds the area and the level a request needs, asks permissions.py and
keeps invitations, participants and the kiosk inside their few endpoints. BASENAME_AREAS names the area of every router entry;
a new view without one is refused.
```

### `backend/eeg_api/permissions.py`

```text
Rights: roles give each user a level per area (none < view < edit < delete).

* Every API view belongs to an area: `permission_area` on the view, else BASENAME_AREAS by its
  router basename. Reading needs "view", creating/changing "edit", deleting "delete".
* Several roles: per area the highest level counts. The admin role (or a Django superuser)
  may do everything.
* Dependent reading (IMPLIED_READ): whoever uses an area may read the data it needs (a session
  needs studies, subjects, forms...). Editing and deleting are never implied.
* A user who still has to change the start password may only use the auth endpoints.
* Subject mode (kiosk): the browser may only do what the runner needs for that one session (KIOSK_SESSION_READS and
  KIOSK_SESSION_WRITES name the endpoints, and every row is compared with the session).
* Where a row goes counts as well as where it is: check_written() runs after every save inside the transaction and refuses a
  row that ended up in a study, session or table its author may not change. Extra fields in the body change nothing.
* "Own only" limits every list, export, evaluation and file, also of an experimenter who has a study role elsewhere.
* An account can only be changed by somebody with at least its rights (views/users.py, grants_within).
* A practice study belongs to the account that made it: practice_filter() keeps it out of the lists, exports and
  assignments of everybody else. Administrators see all.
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

### `backend/eeg_api/preferences.py`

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

### `backend/eeg_api/query_params.py`

```text
Record numbers from the address (?event=7&subject=3) checked before they reach the database -
and, record numbers in the body of write requests ({"group_id": 7}, body_id / body_ids).

A page opened without its parameters sends ?event=undefined, a mistyped bookmark ?subject=abc. Handed to the
database layer as they are, such values raise ValueError and the API answers with a server error (HTTP 500,
"Interner Serverfehler") - the click tests found exactly that on the report pages. Checked here, the answer is
HTTP 400 naming the parameter: the page can show a normal message, and the tests (test_smoke_api.py: every
address with nonsense values) can tell a wrong request from a broken program.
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
  * The German texts of Django REST framework say "du". _POLITE turns the phrases they use into "Sie".
  * tests/system/test_server_messages.py reads the sources and fails for a message that has no German text here, with the
    file and line - so a new message cannot slip into German pages in English.

Answers that are not errors are never changed: a name a user gave something might look like a message.

The English message is what an account with English texts reads, so it uses the words of the app as well: study, group,
appointment, form, component. No names of tables (event, phase, page group, metadata). A new message needs its German
entry in GERMAN. tests/system/test_server_messages.py finds a missing one for raised errors and Response(...). It does not see
single words, texts that only go through translate() (the codebook of the export) and the files in its list CODE_TRANSLATED.
```

### `backend/eeg_api/signals.py`

```text
Cleanup that has to happen whenever rows disappear, no matter how they were deleted
(API call, cascade from a parent, admin, shell):

1. Uploaded files are removed from disk when the row that owns them is deleted,
   or when the row's file is replaced by a new upload. Recording files are moved to
   media/_trash/ instead (research data; see trash.py).
2. Metadata (MetaDataGroupInstance + values) attached to a row through the generic
   content_type/object_id link is deleted together with that row. A GenericForeignKey
   has no database-level cascade, so without this the metadata would be left behind.

File removal is deferred with transaction.on_commit, so a rolled-back delete never
loses a file.
```

### `backend/eeg_api/session_store.py`

```text
The sign-in session is renewed with every request (SESSION_SAVE_EVERY_REQUEST), so it ends 12 hours after the last click. Django would
write the whole content each time. A slow request that started before the subject mode was switched on then brought back the old state
afterwards, and the browser was free again. So a request that changed nothing only moves the end of the session.
```

### `backend/eeg_api/trash.py`

```text
Trash folder for research data files.

Files of deleted or replaced recordings are not removed right away but moved to
MEDIA_ROOT/_trash/<date>/<original path>. A wrong delete or a wrong upload can then be undone
by hand (move the file back and re-upload it). The trash is emptied explicitly:

    python manage.py cleanup_orphans --empty-trash

No model imports here: the module is used by models and signals.
```

### `backend/eeg_api/analysis/xdf_analysis.py`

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

### `backend/eeg_api/management/commands/backup_data.py`

```text
Creates a backup of all study data: the database and (optionally) the media folder.

    python manage.py backup_data                 # -> <project>/backups/eeg_backup_YYYY-MM-DD_HH-MM-SS.zip
    python manage.py backup_data --no-media      # database only (fast)
    python manage.py backup_data --output D:\Backups
    python manage.py backup_data --auto          # Only if automatic backups are on
                                                 # and the last automatic one is older than the set interval;
                                                 # keeps the newest N automatic backups (eeg_backup_auto_*.zip)

Besides media/ the zip contains the LSL folder (recordings, XDF, CSV, BDF and EDF, that were not imported yet,
and the originals in lsl_recordings/imported); --no-media leaves both out.

The database is copied with SQLite's backup function, so the copy is consistent even while
the backend is running. With a PostgreSQL server the zip holds a SQLite file as well (services/system/portable.py), so
every backup fits every setup. Restore: restore.bat / manage.py restore_backup <zip>.

Free disk space: before writing, the size of the backup is estimated (database + media + recordings,
media are stored uncompressed) and compared with the free space of the target drive. Without enough room (plus a
reserve of 500 MB for the database, the logs and Windows) nothing is written; the file is called .teil until it is complete,
so an interrupted backup is never taken for a finished one: the automatic backup only reports it,
so the app still starts; a backup by hand stops with an explanation.
```

### `backend/eeg_api/management/commands/cleanup_logs.py`

```text
Removes audit log and outbox entries older than the retention set under
Administration -> Einstellungen. Nothing happens while both retentions are 0 (keep for ever).
Self-registrations that nobody accepted go 30 days after their link ended, whatever the retention says: these
are names of people who never became subjects.

    python manage.py cleanup_logs              # apply the retention (start.bat runs this at every start)
    python manage.py cleanup_logs --dry-run    # only show what would be removed
```

### `backend/eeg_api/management/commands/cleanup_orphans.py`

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

### `backend/eeg_api/management/commands/create_admin.py`

```text
Creates an administrator account, or makes an existing account administrator and sets a new
password - the emergency exit if nobody can log in any more.

    python manage.py create_admin                 # asks for user name and password
    python manage.py create_admin --username anna    # also: new password, unlocked, second factor off

Normally the first administrator is created on the login page ("create first administrator").
```

### `backend/eeg_api/management/commands/demo_data.py`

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

### `backend/eeg_api/management/commands/make_test_xdf.py`

```text
Writes a synthetic XDF file into the LSL folder, to try out the import without
LabRecorder and without devices:

    python manage.py make_test_xdf                     60 s EEG (8 channels) + heart rate + 6 markers
    python manage.py make_test_xdf --seconds 120
    python manage.py make_test_xdf --session 12        the markers are the triggers of session 12 that
                                                       have an LSL time -> the sync check finds all of them
    python manage.py make_test_xdf --no-footer         like a recording that was not stopped properly
```

### `backend/eeg_api/management/commands/restore_backup.py`

```text
Restores a backup of backup_data: database, media folder and recordings of the LSL folder.

    python manage.py restore_backup                    shows the backups and the folder they lie in
    python manage.py restore_backup..\backups\eeg_backup_2026-11-15_08-00-00.zip
    python manage.py restore_backup eeg_backup_2026-11-15_08-00-00.zip      a name from the list is enough: the
                                                       backup folder is known (an installed copy keeps it with its data)
    python manage.py restore_backup <zip> --yes        without the question (restore.bat asks itself)
    python manage.py restore_backup --pending          Carries out a restore ordered in the app
                                                       (Verwaltung -> Sicherungen); the start of the app runs it
                                                       before anything else, without an order it does nothing

Stop the app first (close the backend window). First everything is unpacked beside the current data and the database is
checked, then both are swapped by renaming. A damaged file, a full drive or a locked folder therefore changes nothing.
Nothing is lost on the way:
* the current database is copied (with SQLite's backup function) to backend/db_before_restore_<time>.sqlite3,
  then db.sqlite3 and its write-ahead files (-wal, -shm) are replaced by the database of the zip;
* the current media folder is renamed to media_before_restore_<time> before the media of the zip take its place
  (only if the zip contains media);
* XDF files of the zip are added to the LSL folder (existing files with the same name are kept).
After a check (python manage.py migrate) the app can be started again.

With a PostgreSQL server the database of the zip is brought up to date in a temporary copy, checked for values the
server would refuse, and then copied in one transaction; before that the current state is written as
eeg_backup_vor_einspielen_<time>.zip. It is refused while other computers are connected.
```

### `backend/eeg_api/management/commands/server_check.py`

```text
First step of a start in server mode (tools/starten.py, start.bat): connection, shared folder and version. A problem is
told in both languages and stops the start, because working on without the server would split the data. Before an update
it writes the backup. --pending carries out a change ordered in the app, --local goes back to the database file when
the server is lost.
```

### `backend/eeg_api/management/commands/support_info.py`

```text
Technical state of the installation for the help package (tools/hilfepaket.py,): versions, the state
of the database and how many rows every table has. Numbers and names of tables only - never a row, a name of a
person, an answer or a setting's value.

    python manage.py support_info
```

### `backend/eeg_api/serializers/ordered_parts.py`

```text
Saving a list with an order: the components of a page, the pages of an appointment, the stimuli of a playlist. The list
is only replaced when the request holds it; a PATCH without it leaves the order alone.
```

### `backend/eeg_api/services/coded_error.py`

```text
Errors the web app translates: a code, an English text for logs and tests, and params for the placeholders. Earlier 18
services had a class of their own with the same lines; now they only give it a name (class BandPowerError(CodedError)), so
that a view can catch exactly the errors of one service. TextParamsError turns the params into texts, because the error
answers of the import have always held texts.
```

### `backend/eeg_api/services/accounts/accounts.py`

```text
Login accounts: profiles, start passwords, lockout after failed logins.
```

### `backend/eeg_api/services/accounts/audit_log.py`

```text
Audit log: who did what, for sensitive actions only (not every change).

    log_action(request, 'password_reset', target=user)
    log_action(request, 'export', details={'sessions': 12})

Logged actions (ACTIONS): logins and lockouts, first setup, password changes and resets,
accounts and roles, subject accounts, subject mode, "view as role", deletions, exports,
changed system settings and the clean-up of old log entries.
```

### `backend/eeg_api/services/accounts/notifications.py`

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

### `backend/eeg_api/services/accounts/two_factor.py`

```text
Second factor by TOTP (RFC 6238, SHA-1, 6 digits, 30 seconds), 30 lines with the standard library, so no further package.
A code is valid one step earlier and later and only once (totp_last_step, changed with one conditional UPDATE). Wrong
codes count like wrong passwords; the counter is only reset after the second step, otherwise somebody with the password
could try codes for ever. Between the two steps the browser session holds only the account number, for five minutes.
Recovery codes are stored as hashes. must_set_up() is what AreaPermission asks when a role requires the second factor.
```

### `backend/eeg_api/services/addons/addon_manifest.py`

```text
The description block of an add-on: names, keys, types and the settings with their limits (normalize_setting, clean_settings).
Used by the add-ons for questionnaires (services/addons/addons.py) and by those of the analysis builder (services/addons/analysis_addons.py).
AddonError carries a code the web app translates.
```

### `backend/eeg_api/services/addons/addons.py`

```text
Add-on components: an own page building block written as ONE html file - typically by an AI
from the template in the app (frontend/src/addons/aiTemplate.js) - and run sealed off in the session runner
(sandboxed iframe without network, frontend/src/utils/addons/addonFrame.js). The frontend mirrors the checks below for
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

### `backend/eeg_api/services/addons/analysis_addons.py`

```text
Analysis add-ons: an own building block of the analysis builder written as ONE html file - typically
by an AI from the template in the app (frontend/src/addons/analysisTemplate.js) - and run sealed off in the browser
(sandboxed iframe without network, frontend/src/utils/addons/analysisRun.js). Like the add-on components,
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

### `backend/eeg_api/services/addons/python_pack.py`

```text
The optional Python for add-ons: which files belong to it (resources/python_pack.json: address, size, SHA-256, written by
tools/python_paket.py), fetching them on a click, taking them from a file, handing them to the browser. Every file is
compared with its checksum before it gets its name, whatever way it came; an interrupted download goes on with what
is missing. The files lie in EEG_PYTHON_DIR/paket-<number>; a new number replaces the old folder. The server never runs any of it.
Why from the official addresses and not from a release of this project: nothing to host, nothing to forget.
```

### `backend/eeg_api/services/analysis/analysis_cache.py`

```text
Cache for evaluations of recording files.

The band power (services/signals/eeg_bands.py) and the segment means of the study evaluation read whole XDF files; for
a study with many sessions that takes a while. The result is kept as a small JSON file in
<ANALYSIS_CACHE_DIR>/<kind>/ (settings: cache/analysis/ next to media/) and used again as long as the file
(path, size, modification time) and the parameters are the same - a replaced file or a new presentation log
gives a new key, so nothing outdated is shown.

Holds only computed values (numbers, marker texts), no names. At most MAX_ENTRIES files per kind; entries that
were not used for MAX_AGE_DAYS days are removed whenever a new one is written. Deleting the folder is always
safe (it only costs time). A cache that cannot be read or written is ignored. No Django here.
```

### `backend/eeg_api/services/analysis/analysis_recordings.py`

```text
Recordings for add-ons of the analysis builder: the list of signals in the sessions of a study and the values of one signal as a
binary block (header, float64 times, float32 values per channel) - JSON would be ten times as large. The header carries
signal, rate, unit, channels and markers, never whose recording it is. Times are seconds since the start of the file, with the
clock offsets of LSL. Extra channels of the Unicorn (movement, battery, counter) are left out of an EEG.
Pulse can lie in two places: in the XDF file and in the database (live recording of the app). A session counts once - the file wins,
because it has beat intervals and the exact clock.
The name of a marker is the text of the presentation log without the part in brackets and "Start:".
```

### `backend/eeg_api/services/analysis/analysis_table.py`

```text
The data source "Fragebogen" of the analysis builder: the answers of the sessions as ONE table -
one row per session, a column per question - the wide format of the export (services/exports/session_export.SessionExport), as
JSON for the browser. The builder then filters, calculates and summarises it (frontend/src/utils/analysis/).

A column is "number" when every answer given in it is a number (scales, numbers, the 0/1 columns of a multiple
choice, the ranks of a ranking), otherwise "text". Numbers are sent as numbers ("2,5" -> 2.5), empty answers as None.
The heart rate and EEG sources need no own code: the browser takes the rows of /api/analysis/biosignals/.
```

### `backend/eeg_api/services/analysis/stats.py`

```text
Descriptive statistics for the study evaluation, plain Python (no numpy needed).

Only description - mean, standard deviation (sample, n-1), median, range, counts (multiple choice: how many
ticked each option), earliest/latest date. Tests (t-test, ANOVA,
mixed models) belong in R, SPSS, JASP or Python; the evaluation offers its tables as CSV for that.
```

### `backend/eeg_api/services/analysis/study_analysis.py`

```text
Study evaluation over many sessions: GET /api/analysis/study/ and /api/analysis/biosignals/
(views/analysis.py). Filters as in the export (services/exports/session_export.filter_sessions): event (required), group,
page_group, subject, date_from/date_to, age_min/age_max.

  progress    per group: subjects (assigned to the group) x phases, each cell missing / empty (session
              created, nothing saved) / started / complete - always over all sessions of the chosen groups and
              phases, so the date filter does not hide planned sessions
  questions   per question of the forms (runner and hand-added, e.g. imported analysis results): a summary per
              group x phase - numbers: n, mean, SD, median, min, max; choices/yes-no: counts; rankings: mean
              rank; text: number of answers (services/analysis/stats.py)
  biosignals  for one stream type of the XDF files (e.g. HeartRate) and one channel: the mean between two
              markers of every session (services/signals/xdf_data.py), summarised per stimulus text x group x phase
              (a stimulus shown several times in one session counts once: the mean of its segments).
              For EEG streams the measure can be the band power of one band instead
              (services/signals/eeg_bands.py, absolute or relative, 2 s windows); every file is read only once per
              parameter set (services/analysis/analysis_cache.py).
              Instead of per stimulus, the summary can be per answer of a question of the
              stimuli's hand-added forms (e.g. "Valenz": positiv / neutral / negativ = the condition).
The question summary can be split by a condition as well - the answer to one question of the
subject's hand-added forms (e.g. "Händigkeit") or of a form of the session itself (e.g. "Bedingung" noted by the
experimenter). Groups are pooled then, phases stay apart; sessions without an answer form their own column.
Appointments are compared by their place in the design of today, so a moved appointment stays one column. The export keeps
the place on the day of the session.

Only description; tests belong in R, SPSS, JASP or Python - every table is also offered as CSV.
```

### `backend/eeg_api/services/analysis/trigger_analysis.py`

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
If a second offset fits as well as the first (evenly spaced equal markers), the result is `unclear` and no names are
given: a wrong name would be worse than none.
Absolute latency (how long a trigger takes from the laptop into the file) cannot be measured
without a common clock; the analysis checks completeness and relative timing (jitter).

File format: CSV/TSV with a header row (g.tec Unicorn Recorder: "... CNT, VALID, DT, TRIG").
A trigger is a sample whose trigger value is not 0 and differs from the previous sample.
```

### `backend/eeg_api/services/exports/bids.py`

```text
BIDS export of many sessions: GET /api/export/sessions/?layout=bids&<filters>.

Only LSL recordings (XDF files from LabRecorder) are converted: they contain the EEG, the markers and the
smartwatch on one time axis. Sessions without an XDF file are left out (the preview counts them).

Dataset layout (EEG-BIDS 1.10):
    dataset_description.json, README.md, participants.tsv/.json
    sub-<pseudonym>/sub-<pseudonym>_sessions.tsv/.json
    sub-<pseudonym>/ses-<phase>/eeg/sub-<pseudonym>_ses-<phase>_task-<study>[_acq-<stream>][_run-<n>]_...
        _eeg.vhdr/.vmrk/.eeg, _channels.tsv, _eeg.json, _events.tsv/.json, _recording-<stream>_physio.tsv.gz/.json
    sourcedata/sub-<pseudonym>/ses-<phase>/sub-<pseudonym>_ses-<phase>[_run-<n>]_original.xdf

Labels: the pseudonym of the subject (letters and digits only), the phase name as session, the study name
as task. Names, birthdays and other personal data are not exported; participants.tsv holds sex and age.
The file writers are in services/exports/bids_writer.py.
```

### `backend/eeg_api/services/exports/bids_writer.py`

```text
File writers of the BIDS export, without Django so they can be tested on their own.

EEG-BIDS (https://bids-specification.readthedocs.io, "Electroencephalography"):
  * EEG stream of an XDF file -> BrainVision core format (.vhdr header,.vmrk markers,.eeg data as
    32-bit floats, multiplexed). Float32 streams (Unicorn LSL) are copied value by value without any
    conversion; other number formats are converted to float32.
  * *_channels.tsv  name, type, units, status (from the channel check of the device setup)
  * *_eeg.json      sampling rate, reference, power line frequency, device...
  * *_events.tsv    the markers of the marker stream(s): onset in seconds from the first EEG sample,
                    sample = index of the nearest EEG sample (0 = first), label from the presentation log.
                    onset is sample / sampling rate, because BIDS knows no gaps: a gap in the recording is
                    named in the README under "Problems", and later markers keep their sample
  * *_physio.tsv.gz other numeric streams (smartwatch heart rate...). BIDS needs a fixed sampling rate,
                    so irregular streams are interpolated linearly onto a 1 Hz grid; the original XDF file
                    is part of the dataset (sourcedata/), so nothing is lost.

All times use the common time axis of the XDF file (stream clock + mean clock offset), like the viewer
(services/signals/xdf_data.py) and the trigger check.
```

### `backend/eeg_api/services/exports/csv_output.py`

```text
One way to write a CSV file: BOM, CRLF, semicolon with decimal comma (German Excel) or comma with decimal point. A text that
begins like a formula gets an apostrophe in front; unguarded() takes it off when a file is read in again.
csv_text(header, rows, delimiter, before) -> text, csv_response(name, text) -> download.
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
export.py puts them into CSV, Excel or the ZIP.
```

### `backend/eeg_api/services/exports/session_export.py`

```text
Export of many sessions at once (GET /api/export/sessions/).

Formats (chosen by the user):
  * wide    - one row per session, one column per question ("Form - Question")
  * subject - one row per subject and group, the appointments side by side ("Appointment - Form - Question"); has no session_id but
              age_at_first_session, so the import can tell it from the wide table
  * long    - one row per answer (session, form, question, value); for R/Python (tidy data)
  * zip     - all three tables, codebook, device setups, file list, all recording files and a README,
              plus biosignal samples and the presentation markers (laptop time)
  * bids    - the LSL recordings (XDF) as EEG-BIDS dataset (services/exports/bids.py)

Parameters: layout, file_type (xlsx, semicolon, comma), complete=1 (completed sessions only), forms (ids), sessions (ids), originals=0
(bids without sourcedata/), codebook=1 (explanation of the columns, services/exports/export_codebook.py), preview=1 (numbers and the forms on offer).
Excel files are written by services/exports/xlsx_output.py. In a ZIP with Excel tables biosignals and markers stay CSV: they can be longer than a
worksheet, and analysis/xdf_analysis.py reads markers.csv. File names: study, content, time (file_name).

Answers are labelled with the form name as it was frozen in the session snapshot. When a session
uses the same form twice (e.g. before and after a task), the component name is added to the label,
so both answer sets get their own columns.
Practice studies are left out unless a study, group, appointment or subject is chosen.
```

### `backend/eeg_api/services/exports/xlsx_output.py`

```text
Writes .xlsx files without an extra package: inline strings, numbers as numbers, dates as dates, header bold and frozen. Text is always
text, so no cell can become a formula. xlsx_file([(sheet title, header, rows), ...]) -> open file. The counterpart is xlsx_reader.py.
```

### `backend/eeg_api/services/forms/answer_search.py`, `backend/eeg_api/services/forms/required_forms.py`

```text
Both came out of views/metadata.py, which now only reads the request and answers.
answer_search.py   which records have the answers somebody looks for (one or several rules, all or any of them). A date
                   is compared as a date, a number as a number, a choice as a whole word, everything else as text.
required_forms.py  which required forms are missing at the records of a table.
```

### `backend/eeg_api/services/forms/answer_values.py`, `backend/eeg_api/services/dates.py`, `backend/eeg_api/services/file_kinds.py`, `backend/eeg_api/api_errors.py`

```text
Small helpers that several areas need:
  answer_values.py   check a value against its question and store it (upsert_metadata_values), with the rules frozen in a session.
                     A whole number with a separator ("1.000") is refused, because nobody can tell what was meant
  dates.py           age on a day, reading and writing days and moments
  file_kinds.py      endings of image, audio and video files, sizes
  api_errors.py      answer_for(exc): the exception handler of the API, turns a protected record or a server that is away into JSON
```

### `backend/eeg_api/services/forms/conditions.py`

```text
"Show only if ...": which questions of a form are asked.

shown_questions(definitions, answers) works on the frozen questions of a session as well as on database rows. A question is
shown if its condition is fulfilled AND the question it depends on is shown itself, so a chain disappears as a whole.
An unusable condition (question gone, option renamed, type changed) counts as none: asking too much loses nothing, asking too
little loses data. clean_condition and check_circles guard what a form may store. When an option gets a new name,
follow_renamed_options changes the conditions that ask for it (same number of options, only the words differ).
The same rules live in frontend/src/utils/forms/conditions.js and backend/eeg_api/resources/fragebogen.html (EEGLogik.shown);
tests/unit/forms/conditions.test.js runs both on the same cases.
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

A condition refers to the number of the earlier question in the file. A form with conditions has version 2, one without keeps
version 1, so older installations can still read it and refuse only what they would show wrongly.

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
lower case, several options in one cell) only when the meaning is certain; codes such as A4 stay a mistake.
```

### `backend/eeg_api/services/imports/import_csv.py`

```text
Reading and interpreting CSV files for the imports, without Django so it can be tested on
its own. The imports themselves are in services/imports/import_run.py.

Files from Excel come in many flavours: UTF-8 with or without BOM or Windows-1252, separated by ";", ","
or tabs. read_table accepts all of them; the column names are matched case-insensitively and with a few
German/English aliases (see COLUMN_ALIASES), so the export of the app, a typed list and a BIDS table
(participant_id, session_id) can all be read back. Excel workbooks (.xlsx, first worksheet) are
read directly as well (services/imports/xlsx_reader.py, no extra package).
```

### `backend/eeg_api/services/imports/import_result.py`, `backend/eeg_api/services/imports/import_sessions.py`, `backend/eeg_api/services/imports/import_values.py`, `backend/eeg_api/services/imports/import_subjects.py`, `backend/eeg_api/services/imports/import_answers.py`, `backend/eeg_api/services/imports/import_forms.py`, `backend/eeg_api/services/imports/import_table.py`, `backend/eeg_api/services/imports/import_templates.py`, `backend/eeg_api/services/forms/table_forms.py`

```text
The steps of an import, one file per question:
  import_result.py     ImportResult: what happened to every row, and the errors an option can cause
  import_table.py      TableImport: read every row, plan, save all plans in one transaction, keep the way back
  import_sessions.py   which session a row means (SessionMatcher), and creating a missing one
  import_values.py     which question a column means, and what storing the values would change (ValuePlan)
  import_subjects.py   people with their study and group
  import_answers.py    questionnaires in the wide format
  import_forms.py      values of a hand-added form, per session or per record of another table
  import_templates.py  the empty tables to fill in
  table_forms.py       the questions and values of hand-added forms, also used by their export
imports.py only chooses the right one. The three imports with rows (people, questionnaires, forms) are subclasses of
TableImport: they only say how a row is read (read) and how its plan is saved (save_plan). The order around it - nothing
is written before every row was read, one transaction, one undo record, one entry in the audit log - stands once.
```

### `backend/eeg_api/services/imports/import_run.py`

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

### `backend/eeg_api/services/imports/import_undo.py`

```text
Taking an import back: POST /api/import/<kind>/undo/ with the signed text the import returned ("undo"). The server stores nothing:
the text holds what was created and the old and new value of every change, works for the same account for one day and is left out
when it would be larger than 1.5 MB. A value goes back only while it is still what the import wrote; created sessions and subjects
go only while nothing hangs on them; every right is checked again. The answer counts what went back and names what stayed.
```

### `backend/eeg_api/services/imports/xlsx_reader.py`

```text
Reading the first worksheet of an Excel file (.xlsx) for the imports, without extra packages.

An.xlsx file is a ZIP archive of XML files (Office Open XML, ECMA-376). Read are the cell values of the first
visible worksheet: numbers, text (shared and inline strings), TRUE/FALSE, the saved results of formulas and dates
(numbers with a date format, written as YYYY-MM-DD, YYYY-MM-DD HH:MM or HH:MM). Formatting, further sheets,
merged cells and the formulas themselves are ignored. Rows keep their Excel row number, so the check of the
import names the same line as Excel.

Old.xls files and files protected by a password are no ZIP archives; they are refused with a clear message.
Limits against "bombs": every XML part at most MAX_XML_BYTES after unpacking, no DOCTYPE (no entity tricks).
No Django here, so it can be tested on its own (services/imports/import_csv.read_table uses it).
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

After accepting, the phone uses an ordinary invitation. Only the FIRST appointment of the group is opened; if it has no page
for the subject, no session is created and the team starts as usual. Opening a later appointment would show questions too
early. The next identifier continues the newest identifier of the study (P-012 -> P-013), otherwise it starts with P-001.
```

### `backend/eeg_api/services/participants/invitations.py`

```text
A code opens the questionnaire of one session without an account. Behind it is one technical account without a password
(UserProfile.technical), shared by all invitations and hidden everywhere; which session may be used is in the browser
session (invitation) and is looked up again for every request, so a withdrawn or ended invitation stops at once. Ten
characters out of 31 (about 50 bits): guessing is hopeless, no lock needed. The code lies readable in the database so
the team can show it again; whoever reads the database has the answers anyway. `keep_or_issue` (links for many subjects) keeps the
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
  * subjects, invited people and the subject mode: only what the session shows them (its blueprint);
  * the team: recordings only with the right to see that session ("own only" counts too), nothing from the trash, other
    files with any right at all;
  * nobody before the start password is changed or a required second factor is set up.
```

### `backend/eeg_api/services/participants/take_home.py`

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
SUBJECT). Everything else (media, documents, add-ons, recordings, device setup) needs the lab computer;
home_content lists it as left out, so the study team sees what stays for the appointment in the lab.

The key: a session gets a random key (Session.take_home['key']) with its first file; an answer must carry it. It is
kept in the database and not derived from SECRET_KEY, so a backup restored on another computer still accepts the
answers. Resetting a session deletes its answers and the key: files made before the reset are void.

Text blocks are written by the study team in the editor (HTML). They never reach the file as HTML: text_nodes
turns them into a tree of the few allowed elements, and the file builds its page from that tree element by element.

Texts of the file: resources/fragebogen.html, object TEXTS, German and English. A key may appear only once per language: a
second one with the same name silently replaces the first (rankHint and rankQuestion are two texts for that reason).
The file has two scripts: "logik" (EEGLogik) holds the rules without a page, the second one draws. What the second one uses as L.<name> has
to be listed in the return at the end of EEGLogik; only a click test notices when it is missing there.
```

### `backend/eeg_api/services/participants/take_home_answers.py`, `backend/eeg_api/services/participants/rich_text.py`

```text
take_home_answers.py reads a returned answer file, compares it with the plan of its session and stores what fits.
rich_text.py turns the text of a page into plain nodes, because the file for at home must not carry foreign HTML.
```

### `backend/eeg_api/services/sessions/presentation_flow.py`

```text
Names of the switches of a planned course and the comparison of plan and run for the report. The length of the transition only
counts while transition markers are on in both.
```

### `backend/eeg_api/services/sessions/session_service.py`, `backend/eeg_api/services/sessions/session_blueprint.py`, `backend/eeg_api/services/sessions/session_progress.py`, `backend/eeg_api/services/sessions/session_report.py`

```text
What a session consists of and how far it is:
  session_service.py    freezes the questions of a session at its first start (ensure_snapshot), the values of one form
  session_blueprint.py  the pages with their blocks and questions as the runner needs them. `turn` is the number of this session
                        among those of its appointment (1, 2, 3 ...). Add-ons get it as eeg.session and rotate the order of
                        their stimuli with it. The id of the session would not do: appointments share the numbers
  session_progress.py   SessionProgress counts pages, forms, recordings and markers for many sessions with few queries. A question
                        deleted since the snapshot is not asked for any more (existing_questions), or the page could never end
  session_report.py     the answers, documents, devices and runs for the report
```

### `backend/eeg_api/services/sessions/snapshots.py`

```text
Snapshots: frozen copies of template data, stored on the rows that represent facts.

Rule of the data model (see docs/ai/datamodel.md):
  * Skeleton (event, group, phase, subject) stays linked with PROTECT; no copy needed.
  * Content templates (pages, components, forms, device models) are copied into the fact
    when the fact is created. Afterwards the templates may be edited or deleted.

Session.snapshot        -> what the runner shows and the report uses (pages, texts, forms)
DeviceInstance.device_snapshot -> device name, manufacturer and channels at setup time

Every snapshot carries a `schema_version`, so a later format change can still read old rows.

places(snapshot) walks through the components with their repeat (0 = first time in the appointment). A place is
(component id, repeat); snapshot_form_components and snapshot_document_components are keyed by it. label is the name of a form in
report and export: with the component if several components show the form, with the page if one component stands on several.

The builders take an optional `models` namespace so data migrations can call them with the
historical models (apps.get_model); by default the real models are used.
```

### `backend/eeg_api/services/signals/biosignal.py`

```text
Biosignals (heart rate etc.) recorded during a session, without LSL.

Time base: the lab laptop. The browser stamps every sample when it arrives from the device hub,
and the presentation stamps every trigger (TriggerEvent.client_time) with the same clock.
Both can therefore be put on one time axis: seconds since the stream started.
Precision is that of the device link (Bluetooth / WebSocket, typically 10-100 ms) - good enough
for heart rate per stimulus block, not for EEG-level timing.
```

### `backend/eeg_api/services/signals/channel_names.py`

```text
Which channels are no EEG: trigger, counter, battery, time, movement, status. One list for band power, add-ons for recordings,
the reader of CSV/BDF/EDF and the trigger analysis.
```

### `backend/eeg_api/services/signals/eeg_bands.py`

```text
EEG band power per segment.

For up to 8 channels of one regularly sampled stream of an XDF file (e.g. the Unicorn EEG): the power in the
classic frequency bands between two markers - the same segments as the viewer (services/signals/xdf_data.py: from the
start to the first marker, then marker to marker, the last one up to the end) - and over the whole recording.
Shown in the viewer of the report (recordings/<id>/xdf-bands/) and used by the study evaluation
(services/analysis/study_analysis.py, measure "band").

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

### `backend/eeg_api/services/signals/frequency_bands.py`, `backend/eeg_api/services/signals/signal_markers.py`, `backend/eeg_api/services/signals/signal_statistics.py`, `backend/eeg_api/services/signals/xdf_samples.py`

```text
The parts of a measurement, from the file to the numbers of the study analysis:
  xdf_samples.py        samples of an XDF stream in blocks, missing samples and gaps, factor to microvolts
  signal_markers.py     markers of a stream with their names, disturbances and what they exclude
  frequency_bands.py    the bands in use: the classic ones or those of the lab
  signal_statistics.py  segments of all sessions as rows (biosignal_rows), with the condition a stimulus question gives
study_analysis.py asks for the numbers, eeg_bands.py calculates the power.
```

### `backend/eeg_api/services/signals/lsl_import.py`

```text
Recordings from the incoming folder (XDF of LabRecorder, CSV, BDF, EDF) or uploaded from the browser -> Recording of a session.
XDF becomes type LSL, tables and BDF/EDF become EEG, or HEART_RATE if they only hold pulse or ECG. A file without readable
signals is refused and stays where it is. The only free upload place of the appointment is filled.

* incoming folder: settings.EEG_LSL_INCOMING_DIR (default <project>/lsl_recordings); the engine tells
  LabRecorder to write there. Imported files are moved to <incoming>/imported/ (never deleted), so the
  list only shows what is new and the original stays as backup until somebody removes it by hand.
* metadata: stream list etc. from services/signals/xdf.py, plus a synchronisation check: every trigger of the
  session that the engine also pushed as LSL marker (TriggerEvent.lsl_time) must be in the XDF file
  with the same value and the same timestamp. If the file holds the marker streams of several lab computers, the one
  with the most matches counts.
```

### `backend/eeg_api/services/signals/marker_alignment.py`

```text
align(): finds the shift between the markers in a file and those the app sent, even when some are missing on one side, and says
which belong together. trigger_analysis.py makes the check of a recording out of it. MATCH_WINDOWS_S: the first round may be
0.5 s off to find the shift, the next two only 0.1 s, otherwise one missing marker in a series every 0.5 s bends the line.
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
  of subjects uploaded by mistake raises no alarm. Rate: a time column (mean of its steps, so rounded and bundled times work; unit from their size), else
  counter or DT of the Unicorn Recorder with 250 Hz. With a time column every piece of 2 s starts at its own measured time,
  so a clock that runs a little off stays in step with the markers. A channel without any value is left out. Lost samples (jump of the counter) become a gap in time, not a shorter recording. Any
  delimiter but "," means decimal commas. A last line that was cut off is left out.
* BDF/EDF: 24 or 16 bit, EDF+/BDF+ annotations and gaps (+D), a STATUS or TRIG channel as markers, units into microvolts.
  Channels of different rates become different streams.
* Movement goes into a stream of its own; battery, counter and validation are left in the original.
* The files have no LSL clock. The names of the markers therefore come from trigger_analysis.align with the log of the session.
* Checked with made-up files after the description of g.tec, not yet with a BDF file of a real Unicorn.
```

### `backend/eeg_api/services/signals/signal_tables.py`, `backend/eeg_api/services/signals/signal_records.py`, `backend/eeg_api/services/signals/signal_writer.py`

```text
Reading measurement files that are no XDF, for signal_files.py:
  signal_tables.py   text tables (UnicornRecorder and others): columns, time or counter column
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
on the next look. Format: https://github.com/sccn/xdf/wiki/Specifications

File layout: "XDF:" then chunks [NumLengthBytes (1|4|8)][Length][Tag uint16][Content (Length-2 bytes)]
  1 FileHeader (XML)            2 StreamHeader (uint32 StreamID + XML)
  3 Samples (StreamID + data)   4 ClockOffset (StreamID + double collection time + double offset)
  5 Boundary                    6 StreamFooter (StreamID + XML)
```

### `backend/eeg_api/services/signals/xdf_data.py`

```text
Content of one stream of an XDF file for the viewer in the session report.

The samples of one numeric stream are read in a single pass and reduced to a fixed number of time
buckets (min / max / mean per channel), so even a long EEG recording becomes a small JSON answer.
Every sample is used, also in long recordings (numpy, in blocks). Values are shown in microvolts when the stream names its
unit (microvolt_factors). Gaps are found by the time stamps and by missing values (find_gaps, missing_samples) and are never
bridged. for_display() shortens long lists only for the screen; downloads and evaluations get everything.

Segment means: the mean of every shown channel between two markers of a marker stream (from the start
of the stream to the first marker, then marker i to marker i+1, the last one up to the end), e.g. the
mean heart rate while each stimulus was shown.

All times are seconds on the common time axis of the file (0 = first sample of any stream; the same
axis as the "rel" times of the markers in the recording metadata, see services/signals/xdf.py).

Time window: with `start` / `end` only that part of the stream is drawn, with the same number
of buckets (zoom). The segment means always cover the whole stream, so the table does not change while
zooming.

Disturbances: with `exclude` = {'text', 'buffer'} the markers whose text contains `text` (e.g. the
keys of the template "Störungsmarker": "Störung: Bewegung"... "Störung Ende") start no segment; the time from
such a marker to the next one that says "Ende" / "end" - and `buffer` seconds before and after - is left out of
the segment it lies in. A disturbance marker without an end leaves out only the buffer around its moment.
```

### `backend/eeg_api/services/signals/xdf_writer.py`

```text
Minimal XDF writer: synthetic files for the tests and for `manage.py make_test_xdf`
(trying out the import without LabRecorder). Real recordings are written by LabRecorder.
```

### `backend/eeg_api/services/studies/copies.py`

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

### `backend/eeg_api/services/studies/deletion.py`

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

### `backend/eeg_api/services/studies/learning.py`

```text
What the hands-on tours made: the learning path (frontend utils/help/tours.js, LEARNING_PATH and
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

tutorial_state(profile) is what the app knows of the tours of an account (views/tutorial.py and auth/me).
```

### `backend/eeg_api/services/studies/my_studies.py`

```text
GET /api/events/mine/ for the start page. Own = created by me or a study role that is still valid; without any own study
all visible ones, so nobody faces an empty page. Newest activity first: the study itself, its sessions, recordings,
presentation runs and saved answers - the date of creation would put a study of last year to the end while it is being
measured today. The progress is not part of this answer: the page asks the roadmap of each study one after the other, so
the list is there at once however large the studies are.
```

### `backend/eeg_api/services/studies/practice.py`

```text
Practice study of the interactive tours: Hilfe -> Rundgänge -> "Übungsstudie anlegen"
(views/tutorial.py). One per account, so several people can practise at the same time.

Everything it creates carries the account name ("Übung: Fragebogen (anna)", pseudonyms "UEB-anna-1") and is
remembered in UserProfile.tutorial['practice'], so "Übungsstudie löschen" removes exactly these rows again
(including sessions done while practising, their answers, recordings and logs). Real data is never touched:
the practice study only uses its own form, pages, phase, group and subjects. Shared things it may create once
(component types, the categories "Fragebogen" / "Probandenangabe") are kept.

The study has one group with one phase (welcome text + a short questionnaire), two subjects and one session
that is already done (answers filled in), so the evaluation has something to show. The account gets a study role
in it (studies + sessions up to delete), so also an experimenter whose rights are limited to other studies can
practise starting a session.
```

### `backend/eeg_api/services/studies/roadmap.py`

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
A step with something left over (a group without an appointment, an appointment without pages, a subject without a group)
is 'open' and says so in numbers, but it does not hold back the next step.
Everything is read in a fixed number of queries, however many sessions the study has (query budget,).
```

### `backend/eeg_api/services/studies/starter.py`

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

### `backend/eeg_api/services/studies/templates.py`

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
analysis can leave those times out (services/signals/xdf_data.split_disturbances; the word it looks for is "Störung" /
"Disturbance", the end marker says "Ende" / "end").

Whole experiments (EXPERIMENTS). An experiment is ONE appointment with everything a measurement needs -
a welcome text, the short form "Befinden jetzt", the device setup, a ready task (an add-on of the app,
frontend/src/addons/tasks) and the page where the team uploads the recording. It is offered on the page
"Termine" (the study assistant that made a study of it was removed - it was one more way to build a study and
confused more than it helped); groups, devices and subjects are set in the study as usual. The code of the task comes from the page - the server checks it like every add-on
(services/addons/addons.py) - because the tasks live with the other add-ons in the frontend.
```

### `backend/eeg_api/services/system/backups.py`

```text
Backups in the app: Verwaltung -> Sicherungen.

Earlier a backup was made with backup.bat (or automatically at the start) and restored with restore.bat - both in
a console window, outside the app. Now the administration does it on a page:

  * list the backups of the backup folder (made by hand, automatic, before an update) with size and time;
  * make a backup now (database, optionally with media and recordings) - the same zip as backup.bat;
  * download a backup (to keep a copy on another drive) or delete one made by hand;
  * order a restore. A database cannot be replaced while the server uses it, so the page only leaves an order in
    the backup folder (restore_pending.json); the next start of the app carries it out before anything else
    (manage.py restore_backup --pending: tools/starten.py, start.bat) and leaves restore_last.json, which the page
    shows. The current state is kept, as with restore.bat (db_before_restore_..., media_before_restore_...).

Everything here is for administrators (area "users") and written to the audit log; a name always has to be one
of the listed backups, never a path.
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
Retention of the audit log and the outbox.

Administration -> Einstellungen sets how many days entries are kept (0 = for ever). Older entries are
removed by `python manage.py cleanup_logs` (start.bat runs it whenever the app starts) or the button
on the settings page. For outbox entries the saved.eml file in the outbox folder is removed as well.
The clean-up itself is written to the audit log (after the deletion, so that entry is kept).
```

### `backend/eeg_api/services/system/server_link.py`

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

### `backend/eeg_api/services/system/support.py`

```text
Help and practice in the app - two things that used to need a black console window:

  * the help package (tools/hilfepaket.py,): built here and downloaded from
    Administration -> Einstellungen. The tool and its Start menu entry stay - the package is needed most when the
    app does not start at all.
  * the demo study (manage.py demo_data, the old demo_data.bat): create, create again, remove.

Both run nothing that comes from the request: the help package is the fixed tool, the demo study one of three fixed
calls of the command.
```

### `backend/eeg_api/services/system/system_check.py`

```text
System check - the part of the test centre that works in every copy, also in an installed one.

The tests of the project (test.bat, tools/testfenster.py) belong to the project folder: an installed copy brings no
tests, no Node.js and no test browser. But every lab wants to know whether its own installation is in order - so the
test centre now first checks the installation itself: program and version, database, data folder and free space,
backups, the engine with LSL, the LabRecorder. Nothing is changed, nothing is started; each check says ok, warn,
error, note or skipped and the numbers it found (the page words them in both languages).
```

### `backend/eeg_api/services/system/test_centre.py`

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

### `backend/eeg_api/views/analysis.py`

```text
Study evaluation (services/analysis/study_analysis.py), right "reports: view":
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

### `backend/eeg_api/views/analysis_builder.py`

```text
Analysis builder, right "reports: view":

    /api/analysis/recipes/          saved analyses (AnalysisRecipe): everybody who may read reports sees all of them
                                    and may build own ones (own_work_endpoint, eeg_api/permissions.py); only the
                                    author or an administrator changes or deletes one (403 OWN_RECIPES_ONLY)
    GET /api/analysis/table/?event=<id>&group=&page_group=&subject=&date_from=&date_to=&age_min=&age_max=
                                    the source "Fragebogen": one row per session, a column per question
                                    (services/analysis/analysis_table.py)

/api/analysis/addons/           add-ons of the builder (AnalysisAddon, services/addons/analysis_addons.py): POST/PATCH
                                    {html} - the server checks the file and takes name, kind and settings from it;
                                    same rights as the recipes (own work, only the author changes or deletes)

The steps of a recipe are run in the browser (frontend/src/utils/analysis/); the server checks only their
outline: a list of at most MAX_STEPS objects with a known "type", the data source first, at most MAX_JSON characters.
```

### `backend/eeg_api/views/auth.py`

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

### `backend/eeg_api/views/backups.py`

```text
Backups in the app (services/system/backups.py), area "backups":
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

### `backend/eeg_api/views/client_errors.py`

```text
Errors of the app in the browser, written to the log of the server.

A page that breaks on a tablet in the lab shows a message there - but nobody sees it afterwards. The app reports
unexpected JavaScript errors here (frontend/src/utils/system/errorReport.js); they appear in backend/logs/backend.log
(and in the server window) as lines starting with "Browser error", next to the errors of the server.

POST /api/client-errors/  {message, source, info, path, stack}
  -> 204, always (reporting must never cause another error message in the browser).
Every logged-in browser may report, also in subject mode. No personal data is taken from the report: only the
five fields above, cut to a fixed length, without line breaks (a report cannot fake further log lines). At most
REPORT_LIMIT reports per account within REPORT_WINDOW seconds are written.
```

### `backend/eeg_api/views/form_exchange.py`

```text
A form as a file (services/forms/form_exchange.py):

    GET  /api/metadata/groups/<id>/export/   the form with its questions as "<name>.eeg-form.json" (right: reading
                                             "Fragen & Formulare")
    POST /api/metadata/groups/<id>/duplicate/ a copy "<name> (2)" with the same questions (right:
                                             editing "Fragen & Formulare")
    POST /api/metadata/form-import/          {"content": <the file's JSON, object or text>, "dry_run": true|false}
                                             dry_run -> what would be created; else it is created (right: editing
                                             "Fragen & Formulare")
```

### `backend/eeg_api/views/imports.py`

```text
CSV imports (services/imports/import_run.py):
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

### `backend/eeg_api/views/lab_guides.py`

```text
Guides of the lab:

    /api/lab-guides/        the lab's own short guides (LabGuide): everybody who works with the app reads the
                            published ones (eeg_api/permissions.py, BASENAME_AREAS: public_read). Writing is a
                            right of its own, set per role like every other: "guides: edit" creates
                            and changes guides and sees the drafts, "guides: delete" deletes them.

The text is Markdown kept as plain text. The server never renders it; the browser does, with the renderer of the
manual (frontend/src/utils/help/markdown.js escapes everything, DOMPurify cleans the result).
```

### `backend/eeg_api/views/lsl.py`

```text
LSL recordings, area "sessions":

lsl/incoming/   GET   XDF files of LabRecorder waiting in the LSL folder (with their streams)
lsl/import/     POST  {session, file, description?, device_instance?} -> Recording of type LSL
                      (study roles: only for sessions of their study/group)
recordings/<id>/xdf/  POST  read the XDF file again (stream list + check against the session's triggers)
```

### `backend/eeg_api/views/mail.py`

```text
E-mail administration, area "users":

mail/status/            GET   mode (off/file/console/smtp), sender, folder, app address
mail/test/              POST  {to?} test mail (default: own address)
mail-log/               GET   every notification with its status (?status=&template=&q=&page=)
mail-log/<id>/eml/      GET   the recorded mail as.eml file (also when mail is switched off)
```

### `backend/eeg_api/views/my_data.py`

```text
"Meine Daten": what a subject account may see of itself.

my/data/                    GET  own profile, studies, sessions (open/done for self entry), forms attached to the
                                 subject
my/sessions/<id>/answers/   GET  own answers of one session (subject pages only)

The pages to fill in are opened in the normal runner (sessions/<id>/blueprint|saved_metadata|
save_metadata); AreaPermission lets a subject account use these only for its own sessions that
are marked for self entry (Session.subject_entry), and only the subject pages.
```

### `backend/eeg_api/views/preview.py`

```text
GET /api/preview/?component=<id> | ?page=<id> | ?page_group=<id> - the pages and components of ONE of
the three in the shape the session runner reads (services/sessions/snapshots.preview_pages, built by the same
functions as the snapshot of a session, so preview and session cannot drift apart). Read-only, for everybody
who may see the study setup (area "studies"). Exactly one of the three has to be named; anything else, also an
id that does not exist, is "not found" - no new message to translate. The web app uses it for the eye in the
lists (RunnerPreview) and for the builder of an appointment (PageBuilder), which reads the structure here
and writes with PATCH on pages/ and page-groups/.
```

### `backend/eeg_api/views/server.py`

```text
Right "server": view = state, edit = test a connection, delete = order a change. Changes only from this computer: a
tablet must not switch the database of the lab computer, and the password must not travel through a network without
encryption.
```

### `backend/eeg_api/views/support.py`

```text
Help and practice in the app (services/system/support.py) - area "users" like the backups, so every role
that may see the administration gets it, and the roles decide (view = help package, edit = demo study):

    GET  admin/help-package/   the help package as a download (EEG-Framework-Hilfepaket_<date>.zip)
    GET  admin/demo-data/      is the demo study there?
    POST admin/demo-data/      {"action": "create" | "reset" | "delete"}
```

### `backend/eeg_api/views/system_settings.py`

```text
System settings and retention, area "users" (administration):

admin/settings/     GET   settings + what a clean-up would remove now + state of the backups
                    PUT   change settings (partial); every change is written to the audit log
admin/retention/    GET   preview of the clean-up
                    POST  remove audit log / outbox entries older than the retention (and their.eml files)
```

### `backend/eeg_api/views/take_home.py`

```text
Questionnaire for at home (services/participants/take_home.py):
    GET  /api/take-home/overview/?event=<id>   every subject of the study with every appointment: is there a
                                               questionnaire for at home, was a file made, is the answer back?
                                               filled: every question of the file is already answered in the
                                               session (pages for the team do not count), nobody is reminded
    POST /api/take-home/files/                 {items: [{subject, phase}], reply_to, note, mail} -> the file (one item:
                                               .html, several:.zip). Creates the sessions that do not exist yet.
                                               mail {subject, body}: always a zip, with one draft (.eml) per subject
    POST /api/take-home/links/                 {items, days} -> one invitation per subject as JSON, valid ones keep their code
    POST /api/take-home/answers/               answer files, zips and saved e-mails (files, services/imports/answer_files.py)
                                               and/or answer codes (text), mode=fill|overwrite,
                                               dry_run=1 (default: only check) -> one row per answer
Rights: "sessions: view" for the overview, "sessions: edit" in the study/group of every session for the rest
(a study role is enough: every item / answer is checked on its own).
```

### `backend/eeg_api/views/templates.py`

```text
Templates (services/studies/templates.py). Since offered where they are needed: "Aus Vorlage" on
the pages Formulare, Bausteine and Markergruppen, the experiments on the page Termine.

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

### `backend/eeg_api/views/test_centre.py`

```text
Test centre in the app (services/system/test_centre.py), area "test_centre":

    GET  admin/test-centre/         is there a test page (project folder)? the last runs with their results
    POST admin/test-centre/open/    opens the test page (edit) -> {url, window}: window = in an application window of
                                    its own (Windows); only from this computer
    GET  admin/test-centre/check/   The system check - works in every copy, also an installed one
```

### `backend/eeg_api/views/tutorial.py`

```text
Interactive tours (frontend: components/help/TourOverlay.vue, utils/help/tours.js):

    GET    /api/tutorial/            {tutorial: {done, dismissed, welcome_seen}, practice: {...} or null}
    PATCH  /api/tutorial/            merges {done: [tour ids], dismissed, welcome_seen, help_hint_seen}; reset=1
                                     forgets "done". Earlier it also kept a way (compact | guided) and the
                                     version last seen; both went with the two ways and the list of functions,
                                     old values in the stored state are simply not sent any more.
    DELETE /api/tutorial/learning/   removes what the account made in the hands-on tours (services/studies/learning.py)
    POST   /api/tutorial/practice/   creates the practice study of this account (services/studies/practice.py)
    DELETE /api/tutorial/practice/   deletes it again (with everything done in it)

Every logged-in account may use these (also subject accounts for the tour "Meine Daten", but they get no
practice study). The state is per account, so a lab computer shared by several people keeps each one's progress.
```

### `backend/eeg_api/views/users.py`

```text
User and role management (area "users") - earlier part of views/auth.py.

users/                 CRUD (no delete: deactivate), POST users/<id>/reset-password/
roles/                 CRUD (administrator role read-only, used roles cannot be deleted)
```

### `tools/installer/entfernen.iss`

```text
Part of both setups: the window that asks about the data when the program is removed. The [Dirs] entry keeps
uninsneveruninstall; only the code here may delete the data folder, after a tick and a second question whose default is No.
It asks in InitializeUninstallProgressForm, before the first file goes and before the progress window is visible.
A silent removal (/SILENT, /VERYSILENT) never deletes data.
```

## Engine

### `engine/access.py`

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

### `engine/labrecorder.py`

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

### `engine/labrecorder_app.py`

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

### `engine/live.py`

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

### `engine/lsl_api.py`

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

### `engine/lsl_support.py`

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

### `engine/poc_heartrate.py`

```text
Heart-rate hub (proof of concept): every message of one client (watch/phone) is relayed to all other
clients (page "Geräte & Aufnahme"). Since the values are also recorded as LSL stream while
the smartwatch bridge runs (page "Geräte & Aufnahme"); new watch apps use /ws/biomarker (sources/smartwatch.py).
```

### `engine/preflight.py`

```text
The checks before a recording: streams, markers, EEG, LabRecorder, free space. One small function per check, the card in the web
app shows them in this order.
```

### `engine/stimuli_player_sync.py`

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
Biomarker sources of the engine.

Every module in this folder whose name does not start with "_" is imported at start-up; every
BiomarkerSource subclass in it with a `kind` is registered. A new device = a new file here
(copy _template.py), then restart the engine. A module that fails to import (missing driver)
does not stop the engine: it is listed with its error in GET /sources.
```

### `engine/sources/_template.py`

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

### `engine/sources/base.py`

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

### `engine/sources/ble_heartrate.py`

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

### `engine/sources/lsl_inlet.py`

```text
Base class for devices that already publish LSL themselves.

The engine only reads such a stream for the live view (publishes_lsl = False); LabRecorder records the
device's own stream directly, so nothing is copied and nothing can get lost on the way.
A device that speaks LSL needs only a few lines: subclass LslInletSource, set kind/label/modality and
optionally match (which streams to suggest) and default_labels (if the stream has no channel names).
See unicorn.py.
```

### `engine/sources/lsl_stream.py`

```text
"Live ansehen" beside a visible stream: shows any LSL stream in the live view, several at once (several = True). It is not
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
measurement with the shortest round trip wins) and then to the LSL clock. The engine time never jumps when
the laptop's clock is set (now_ms); a watch whose clock was set is noticed with the next pong (_clock_jumped). Without pong, or without a
device time, the arrival time at the engine is used (minus half the round trip if known).
```

### `engine/sources/test_signal.py`

```text
Test signal: an artificial EEG-like stream, to try out the whole chain without any device
(live view, LabRecorder, XDF import). Also works without pylsl (then only the live view).
```

### `engine/sources/unicorn.py`

```text
g.tec Unicorn Hybrid Black via the "Unicorn LSL" app of the Unicorn Suite.

The app publishes the EEG as an LSL stream; LabRecorder records it into the XDF file together with the
engine's markers and the smartwatch. The engine only reads it for the live view.
Note: the Bluetooth connection belongs to one program at a time - while Unicorn LSL streams, the
Unicorn Recorder cannot record (and the other way round). Classic workflow (Unicorn Recorder + UDP
triggers) and LSL workflow (Unicorn LSL + LabRecorder) are therefore alternatives per session.
```

## Web app

### `frontend/scripts/bilder/bilder.spec.js` (`npm run bilder`)

```text
Makes the pictures: Playwright starts the server of the click tests with the demo study on a port of its own
(playwright.bilder.config.js, data folder e2e/.data/bilder), opens each page in German and in English at
1280 x 800 and saves docs/bilder/<language>/<name>.png. It is no test and not part of test.bat: pictures change
with every pixel of the app, and a picture that differs is no error. Which pictures exist is decided by the
list PICTURES; tests/unit/safety/doc-pictures.test.js fails when a document uses a picture that is missing, when
a picture is used by no document, or when the two languages differ. The presentation page is not pictured: the
picture server runs without the engine, and the page would show an error.
```

### `frontend/src/addons/aiTemplate.js`

```text
The template people without programming experience give to any AI: rules, the skeleton of
an add-on file and a complete example. Written for weak AIs too: short rules, one fixed structure, one
example to copy from. The editor copies it (button "KI-Vorlage kopieren"); docs/addons.md explains the steps.
```

### `frontend/src/addons/analysisTemplate.js`

```text
The template for an AI that writes an add-on of the analysis builder. Same idea as the template of
the add-on components (aiTemplate.js): short rules, one fixed skeleton, one complete example to copy from - written
for weak AIs too. The builder page copies it (button "KI-Vorlage kopieren"); docs/addons.md explains the steps.
```

### `frontend/src/addons/recordingTemplate.js`

```text
The prompts for add-ons on recordings: five topics (heart rate, bands, response to markers, quality, something else), each in
German and English, with and without Python - and Python for the other two kinds. Every topic names the exact
columns the add-on has to return and what the example recording contains, so checkAgainstSample can say whether
the AI calculated correctly ("about 300 ms, the add-on says 312 ms"). Why fixed columns: without them the app cannot know
which number is the answer. A result with other columns is simply not judged.
```

### `frontend/src/addons/analysis/index.js`

```text
Example add-ons of the analysis builder: offered with one click on the builder page and part of
the AI template. "LabChart-Text einlesen" reads the text exports of LabChart Lightning (the program of the EMG
practical course that inspired the builder); "Prozent vom Maximum" turns a column into % of its maximum (% MVC).
```

### `frontend/src/addons/tasks/index.js`

```text
Ready tasks: add-ons a lab adds with one click - under Bausteine -> "Aus Vorlage"
and that can be loaded in the add-on editor like the examples - to look at the code or to change it.
Every task is ONE file, speaks German or English (eeg.language), sends its markers itself and saves what a
thesis needs: counts, reaction times and the single values of every trial (JSON; the analysis builder unpacks
them with "Umformen -> Liste aufklappen"). Marker codes do not overlap: rest 21-29, oddball 31-33,
go/no-go 41-43, Stroop 51-54, n-back 61-63, breathing 71-79, stimuli 80-89; the keys for disturbances use 91-99.
Every file passes the add-on check without hints (tests/unit/addons/ready-tasks.test.js).
```

### `frontend/src/addons/worker/bridge.py`

```text
The Python side: Recording (data, times, markers, helpers, to_mne), the table as a DataFrame, and the way back - DataFrames, numpy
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
them, the loader and the core are imported from blob addresses. A classic worker on purpose - in a sandboxed frame a
module worker from a blob address does not start.
```

### `frontend/src/components/accounts/PasswordInput.vue`

```text
A password field with an eye button: shows what was typed, e.g. to check a long password
       before it is saved. id, autocomplete and required go to the input; the label points at it.
```

### `frontend/src/components/domain/addons/AddonAiAssistant.vue`

```text
The add-on assistant of the analysis builder: four steps for people who can describe what they
       need but cannot write code - describe, copy the order for an AI, paste the AI's answer, try it out and save.
       A dialog of normal width: the card of tour 21 stands beside it and must not cover it.
```

### `frontend/src/components/domain/addons/AddonPictures.vue`

```text
The pictures and charts an add-on gave back, one at a time with a choice per recording: with 24 recordings a page full
of curves would hide the table.
```

### `frontend/src/components/domain/addons/AddonSettingsForm.vue`

```text
The settings of an add-on of the analysis builder: the types of the add-on components plus
       "column" - a column of the table above (numbers: only number columns; optional: may stay empty).
```

### `frontend/src/components/domain/addons/PythonPackCard.vue`

```text
The optional Python package: state, download with progress, from a file, save for other computers, remove. Shown on the page of
the builder and right where an add-on needs it.
```

### `frontend/src/components/domain/admin/RightsMatrix.vue`

```text
One matrix area x level for global roles and study roles. The tabs of a study page can be set
       one by one (otherwise they follow "Studien"); sessions and subjects can be limited to own entries. Levels
       above the editor's own rights are disabled: nobody hands out more than they have.
```

### `frontend/src/components/domain/analysis/BuilderBoxplot.vue`

```text
Box plot of a "Diagramm" block, drawn by the app itself: chart.js has none, and an extra package
       would be a download. Box = the middle half of the values, line = median, whiskers = the last values within
       1.5 box lengths (Tukey), dots = outliers. Data: utils/analysis/charts.js (boxData).
       The same drawing shows means with error bars (chart.kind 'means', meansData):
       a dot at the mean, a bar of one standard error or of the 95 % interval to each side.
```

### `frontend/src/components/domain/analysis/BuilderChart.vue`

```text
The chart of a "Diagramm" building block of the analysis builder: bars, a line, or points with
       the line of best fit. Under it "Als Bild speichern" (utils/files/chartImage.js). Its
       labels and grid follow the light or dark theme; the saved picture is always light. Kind 'hist' -
       bars that touch, one per class of values (utils/analysis/charts.js: histogramData).
```

### `frontend/src/components/domain/analysis/RecordingSource.vue`

```text
The data block "Aufnahme mit einem Add-on auswerten": add-on, study (or the example recording), settings, run with progress and
cancel. Runs only on a click - a study can take minutes - and keeps the result with the analysis, together with what it
was made from; when the choice changes it says so instead of showing an old table as new. Markers and channels are
offered from what really occurs; a preset that does not occur is left open.
```

### `frontend/src/components/domain/analysis/StudyProgressTab.vue`, `frontend/src/components/domain/analysis/StudyQuestionsTab.vue`, `frontend/src/components/domain/analysis/StudySignalsTab.vue`

```text
The three tabs of the page "Auswertung" (views/analysis/StudyAnalysisView.vue). The view holds the filters above them and
loads the answers; composables/analysis/useStudySignals.js holds everything about the biosignals. A tab shows what it is
given and reports a click (open, split, download).
```

### `frontend/src/components/domain/forms/MetadataHeaderActions.vue`

```text
Filter by hand-added forms; shown once any row of the table has a form (see useManualMetadata).
       Rows without a required form ("Pflicht" in the registry) and the CSV of all forms.
```

### `frontend/src/components/domain/masterdata/NamedRecordsPage.vue`

```text
The page of a table whose rows have a name, a category and a description - Standorte and Hersteller.
       Earlier both pages were the same 240 lines with other addresses; views/masterdata/LocationView.vue and
       ManufacturerView.vue now only name the table (entity for the forms of the registry, endpoint,
       categoryEndpoint, titleKey, hintKey). The other master data pages have fields of their own and stay
       separate.
```

### `frontend/src/components/domain/participants/SubjectFields.vue`, `frontend/src/components/domain/admin/SettingNumber.vue`, `frontend/src/composables/useDropdown.js`

```text
SubjectFields.vue   the fields of a subject, the same in the list of subjects and in the launcher
SettingNumber.vue   a number of the system settings with its unit, range and message
useDropdown.js      open and close a small menu, also by a click beside it
```

### `frontend/src/components/domain/presentation/PreflightCard.vue`

```text
The pre-check of the presentation. It stands on the stage as long as nothing runs: in the middle while something is
missing, small in the corner when everything is fine. It lists only what is still open - with the wording of a task
("Playlist wählen") - and folds what is fine. A line with "go" is a button: "#control-playlist" puts the cursor into that
field, a name such as "markers" opens that panel. The check of the media only exists once a playlist is chosen, the one of
the roles once a marker group is chosen. A missing engine is said here and in the bar, not in the recording card.
```

### `frontend/src/components/domain/presentation/PresentationOptions.vue`

```text
The switches of a run as one object (v-model): mixed order, transition markers, black screen, photodiode, break. Used twice,
so there is one place for them: in the panel "Optionen" of the presentation and in FlowDialog.vue of the component
"Präsentation", where the study fixes them.
```

### `frontend/src/components/domain/presentation/RecordingPlanCard.vue`

```text
The panel "Aufnahme" of the presentation - one place for the ways to record: three ticks, each with its details below
(MarkerTargetRow, PulseRecordingRow, LslRecordingCard), and they can be combined. The first is a setting of the engine (it
applies to this computer), the other two are remembered in the browser. The panel stays mounted when it is closed
(PanelDock "keep"), because start() and stop() run through it. Order at the start: LSL first (it fails more often), then
the pulse; if one of them does not start, the presentation does not start either.
```

### `frontend/src/components/domain/presentation/StimulusStage.vue`

```text
What the participant sees, and nothing else: picture, film, text or sound, the black screen and the square for the
photodiode. No button and no file name - a name such as "sad_music.mp3" would tell the participant what to feel; for a
sound there is only a note symbol. It is moved between the two windows as a whole (useStageWindow), so it must not contain
anything the main window needs. "image" and "media" are exposed for decode(), pause() and the clock of a film.
```

### `frontend/src/components/domain/presentation/StimulusStrip.vue`

```text
The playlist as a film strip: width by the square root of the duration (a film of ten minutes must not push the rest
away), duration and marker code below. The red line is one CSS animation per stimulus, moved by the graphics part of the
browser; it costs no script while a stimulus runs.
```

### `frontend/src/components/domain/runner/RunnerBlock.vue`, `frontend/src/components/domain/runner/RunnerFinished.vue`

```text
Parts of views/sessions/SessionRunnerView.vue. RunnerBlock.vue shows one component of a page: its table BLOCKS says which
file belongs to which type, and submit() asks that file to save. A new type of component needs one line there and
one in PreviewPage.vue, which shows a placeholder for what needs a session.
RunnerFinished.vue is the last page of a session: what is still open, back, next session, leave.
```

### `frontend/src/components/domain/runner/RunnerMenu.vue`

```text
The only menu of a running session. For the team: identifier and group, presentation, devices. For everybody: full
screen, language, pause. The group is not shown on the page itself, because in a blind study the participant must not read it.
```

### `frontend/src/components/domain/runner/RunnerPreview.vue`

```text
The eye in the lists Bausteine, Seiten, Termine: a dialog that shows a component, a page or an appointment
       (page by page) as the session does - with the same blocks as the runner (PreviewPage.vue renders one page).
       Nothing is saved: the questionnaire block gets "preview" and skips reading saved answers, saving only
       happens through submit(), which only the runner calls. Device setup and upload need a session and show a
       placeholder; an add-on starts through its try-out dialog.
```

### `frontend/src/components/domain/runner/StandardMetadataForm.vue`, `frontend/src/components/domain/runner/StandardRecordingUpload.vue`

```text
Both are blocks of a session page; the runner calls submit() before the page changes and stays when it throws.
StandardMetadataForm.vue     remembers what was stored when the page opened and sends only answers somebody changed, everything
                             the first time, nothing when nothing changed. So an old open tab cannot overwrite newer answers
StandardRecordingUpload.vue  names the file this place already has. Going back and on again neither uploads it twice nor asks
                             whether to go on without a file
```

### `frontend/src/components/domain/runner/StandardPresentation.vue`

```text
The component "Präsentation" in a session: opens the presentation with session, playlist and marker group and shows
afterwards whether everything was played (GET sessions/<id>/presentation/, services/sessions/session_blueprint.py). The
snapshot of the session keeps names and ids; when the playlist was deleted since, the component says so.
```

### `frontend/src/components/domain/sessions/SessionFilters.vue`, `frontend/src/components/domain/sessions/SessionNotesDialog.vue`, `frontend/src/components/domain/sessions/ReportPage.vue`, `frontend/src/components/domain/sessions/ImportRows.vue`

```text
SessionFilters.vue      the filters above the list of sessions (utils/sessions/sessionFilters.js decides what fits)
SessionNotesDialog.vue  the notes of one session, read again when it opens
ReportPage.vue          the two report pages (one session, all sessions of a person): title, loading, message, reports
ImportRows.vue          the table of a checked import: every row with its state, target, changes and problems
```

### `frontend/src/components/domain/sessions/SessionList.vue`

```text
All sessions in three parts: begun, up next, complete. A flat list instead of a tree of studies and people: the tree
showed the state only after opening every branch, and a begun session could be continued only by choosing study, person
and appointment again. The person and the appointment are links to their reports, the row carries one filled button at most.
```

### `frontend/src/components/domain/sessions/SessionStartCard.vue`

```text
Starts a session: study, subject, appointment and who fills in. The next appointment without a session is filled in
already. The four ways (here, here and locked, by phone, in the own account) are one choice instead of three ticks that
could contradict each other. "Locked" chooses the pages of the subject only, unless somebody changed that. startRow() starts a row of the list "Als Nächstes" with the way chosen here.
Con: a study with several groups per person needs one more click for the group.
```

### `frontend/src/components/domain/signals/LabRecorderStart.vue`

```text
LabRecorder with one click. The engine knows where it is (bundled by the setup, or found in the
       usual places) and starts it with the remote control on - nobody has to tick "EnableRCS" any more.
```

### `frontend/src/components/domain/signals/LiveSignalsPanel.vue`

```text
The panel "Signale" of the presentation: the same signals as on the page of the devices, small. It connects when it is
opened and leaves when it is closed.
```

### `frontend/src/components/domain/signals/PulseStage.vue`

```text
One value large, with mean, lowest and highest, beside it the curve. The time shown grows from 30 seconds to two minutes, so
the picture is full from the start. After ten seconds without a value the line has a gap instead of a straight stroke that
nobody measured.
```

### `frontend/src/components/domain/studies/AddSubjectsDialog.vue`

```text
"Probanden hinzufügen": pick existing subjects or create a series. utils/participants/subjectSeries.js continues the most used
pattern of the identifiers (S-040 -> S-041, S-042 ...) and refuses identifiers that exist. The group is fixed, drawn
at random in equal parts, or left open. The subjects are created one after the other; when one fails, the dialog says
how many are already in and continues with the rest at the next click.
```

### `frontend/src/components/domain/studies/ComponentDialog.vue`

```text
Create or change a component. The name may stay empty: ComponentSettings suggests one from the content (first
words of a text, name of the form or playlist). Pictures and documents are uploaded in place (MediaPicker, with `mixed`
for add-ons, which take several sounds; a gallery shows several pictures or one sound or film), a form
or playlist that does not exist yet is created by typing its name. The save button waits until the content is
complete (parameterReady in utils/studies/componentKinds.js). A component used on other pages says so.
```

### `frontend/src/components/domain/studies/PageBuilder.vue`

```text
The builder of an appointment (groupId) or of one page (pageId): the pages in their order, inside them the
components, beside them the chosen page as the session shows it (runner/PreviewPage). It stands on a page of its
own (views/studies/PageView.vue, for both: the route gives the kind). Every change is ONE request and saved at once (PATCH
pages/<id>/ {components} or page-groups/<id>/ {pages}); afterwards the structure is read again from
/api/preview/ - the page never guesses what the server did. Changes go through useSaveQueue one after the other
and find their entry by id: two quick clicks used to send the state before the first one and lost a change.
A new page is made and then put into the appointment. When only the second request fails, the next attempt uses the page
that is already there (unplaced) instead of making a second one, unless it was picked from the list meanwhile.
A page that other appointments use says so, because its components change there too. "Neuer Baustein" first asks
for the kind (utils/studies/componentKinds.js), then opens ComponentDialog; the questions of a questionnaire open in the
builder of the form with ?from=, which leads back.
```

### `frontend/src/components/domain/studies/StudyDesign.vue`

```text
The tab "Aufbau": every column is a group with its appointments from top to bottom, devices at the appointment.
It replaced four tabs (appointments, groups, schedule per group, device pool). A study without a group shows the
column "Alle Probanden" that does not exist yet; the first appointment creates it. An appointment added to a group is
added to the study (EventPageGroup) and a device to the pool by itself, so nobody has to know these two tables.
Every change reads its list again first (saveList), so two people can work on one study at the same time.
Appointments of the study that belong to no group are listed below with a way to take them out.
```

### `frontend/src/components/domain/studies/TemplatePicker.vue`

```text
"Aus Vorlage" - the ready content of ONE page (utils/studies/templates.js: forms, components, markers,
       appointments). Before, all of it stood on its own page "Vorlagen". A button on the page opens this dialog;
       what is added becomes an ordinary entry of the page ("added" -> the page loads its list again). On the page
       Termine it shows the two ready experiments as cards with their own button (templates/experiments/) instead
       of the list with ticks - an experiment is one whole appointment, not a pack.
```

### `frontend/src/components/help/HelpDrawer.vue`

```text
Help beside the page: one chapter of the manual in a drawer; the page stays as it is.
       On wide screens it takes its place next to the page, on narrow ones it lies over it.
```

### `frontend/src/components/help/TourList.vue`

```text
The learning path as a page: tab "Rundgänge" of the page "Anleitungen" (views/GuidesView.vue). One numbered
       list in the order of LEARNING_PATH, a second one for the administration, the practice study, "Lernpfad
       aufräumen" and "Fortschritt zurücksetzen". The list counts itself, so a title carries no number and a
       tour can leave the path without renaming the others. Earlier all of this stood in the help menu:
       48 tours in a popover five screens high.
```

### `frontend/src/components/help/TourMenu.vue`

```text
The help menu behind "?". Three things, in this order: the chapter of the manual for this page (F1), the
       short tour of this page (utils/help/tours.js: pageTour) and the next tour of the learning path with its
       progress. Below them only links: the tours, the short guides, the manual and - on narrow windows the
       only way to it - the lab network. Version and license stay here because the AGPL asks for a visible
       notice. Everything else moved to components/help/TourList.vue.
```

### `frontend/src/components/help/TourOverlay.vue`

```text
Interactive tour: highlight around the element of the step and a card next to it.
       Nothing is blocked: the user can click the highlighted element (and everything else) as usual.
```

### `frontend/src/components/help/TourWelcome.vue`

```text
First login. One card for the learning path and, for accounts that may administrate, one for the
       administration; a click starts the next open tour of that path. A subject account gets the card of its
       own tour. Earlier there were three ways and a small card for each of the short tours - too much to
       choose from before knowing the app. Esc, the cross and a click beside the dialog mean "Später".
```

### `frontend/src/components/home/RoadmapCard.vue`

```text
The signpost: which steps of a study are done, which comes next - for people who have never
       built a study, and a quick status for everybody else. The next step stands on top with its buttons, the others are
       one line each and open on a click; before, the next step often stood below the edge of the screen. Folds away; the choice is remembered in this browser.
```

### `frontend/src/components/table/ListBar.vue`

```text
The bar above every list: one search field over all columns, choice fields for categories, the number of entries.
Together with SortHeader, RowName, RowMenu, ListEnd and composables/useList.js it is the one pattern of all lists.
```

### `frontend/src/components/table/TableActionButtons.vue`

```text
The buttons of a row: up to two stay visible, with more the first one stays and everything else moves into the menu
"⋯" (RowMenu). `extra` adds actions of one list. Extra details have one entry: it opens them for editing, or only
for reading when the rights end there. The rights decide which exist (own entries, area, level).
```

### `frontend/src/components/ui/AppIcon.vue`

```text
One symbol of the app (utils/ui/icons.js) - in the style of the logo, in the colour of the text.
       Decoration by default (aria-hidden); with "label" it stands for a word and screen readers read it.
       "tone" colours it only where the colour says something (ok green, error red, warn amber, muted
       grey, accent blue); "filled" fills it (the red dot of a recording).
```

### `frontend/src/components/ui/BaseModal.vue`, `frontend/src/App.vue`

```text
BaseModal.vue  every dialog. It asks before typed input is thrown away. It notices typing by the input and change events of a <form>, so
               a dialog with input needs one. confirmDiscard=false is for dialogs where nothing can be lost; only there Escape also works
               when the pressed button is gone and nothing has the focus.
App.vue        the page first, then the messages and questions for all pages. In this order a message lies above an open dialog. The
               other way round it stood behind it, and a refused change looked like a dead button.
```

### `frontend/src/components/domain/forms/MetaDataManagerModal.vue`

```text
The additional forms of one record (subject, place, stimulus ...). Several forms are open at once and saved one by one, so load(unsaved)
keeps what stands in the others. latestOnly: on a slow connection the answers of the person opened before must not land under the name
of the one opened now. Who may only read gets no way to change them (initialMode "view").
```

### `frontend/src/components/ui/BaseTabs.vue`

```text
Tabs as a screen reader knows them (WAI-ARIA "tabs" pattern): a tablist with tabs, the chosen one
       is selected and the only one in the tab order; arrow keys move between the tabs (and open them), Home and End
       jump to the first and last. The page shows its content in one element with role="tabpanel" and
       :aria-labelledby="tabId(active)" - utils/ui/tabs.js. Earlier the tabs of a study were plain buttons.
       A tab with `more: true` stays behind the button "Mehr" until it is opened or chosen; the button stands
       beside the tablist, not in it, so the tablist holds only tabs.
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
A button "Datei wählen" and the name of the chosen file, in the language of the app. The file field of the
browser writes "Choose File / No file chosen" in the language of Windows - on an English Windows in the middle
of a German page. The real field stays in the page (hidden for the eye, reachable by keyboard and by the click
tests through input-id); the page gets its change event and empties the field with clear().
```

### `frontend/src/components/ui/IconText.vue`

```text
A text whose arrows (left, right, up, down, both ways) are drawn as symbols of the app, e.g.
       "Verwaltung → Einstellungen" or "↑ ↓ wählen". The arrow stays the label of its symbol, so a screen reader
       reads the same as before.
```

### `frontend/src/components/ui/LabNetworkButton.vue`

```text
The lab network mode used to show its addresses in a black console window. Now the header says
       "Labornetz" while it is on (wide screens), the help menu has the same entry (every screen), and the dialog
       shows how tablets reach the app - with a QR code to scan.
```

### `frontend/src/components/ui/MetadataValueInput.vue`

```text
The field for the answer to one question, in the session, in the forms and in the preview of the question dialog. The template is one single
chain of v-if and v-else-if, one branch per question type, the last one (JSON) is v-else. Nothing may stand between two
branches: an element with a v-if of its own starts a second chain, and a text question then shows two fields.
```

### `frontend/src/components/ui/PanelDock.vue`

```text
The panels at the right of a desk page with one button each and "Alles öffnen" / "Alles zu". Which are open is kept per
browser and page (utils/sessions/desk.js, key eeg.desk.<name>). A closed panel is not built at all, so it costs nothing while a
presentation runs; "keep" is for the one panel whose parts are needed all the time. With more than two open there are two
columns: a panel keeps its column, and a ResizeObserver tells the grid its height, so there are no holes.
```

### `frontend/src/components/ui/SaveBar.vue`

```text
The bar "Nicht gespeichert" at the bottom of pages with settings. It appears with the first change
(composables/useUnsaved.js: useDraft) and holds "Verwerfen" and "Speichern".
```

### `frontend/src/components/ui/ToastContainer.vue`

```text
Messages of the app (position and duration from "Mein Konto" -> Darstellung, bottom centre by default). While a
dialog is open or a tour is running they stand at the top (html classes has-modal, has-tour), because they covered
the buttons at the bottom. Two live regions: errors interrupt a screen reader (alert), everything else waits its turn (status).
```

### `frontend/src/composables/useAppointmentDevices.js`, `frontend/src/components/domain/runner/RecordingDevice.vue`

```text
Device setup and upload both need the devices of the appointment and the one a recording belongs to; they show the same
heading with the device and its channels.
```

### `frontend/src/composables/useChartColours.js`

```text
The colours of a chart in the theme that is shown right now (utils/ui/chartTheme.js): a chart that
puts them into its options is drawn again when somebody switches between light and dark.
```

### `frontend/src/composables/useDelete.js`

```text
Deleting an entry of a list: asks with the preview of the server (what goes with it), deletes, loads the list again, and
tells the reason when the server refuses. The resource is the address without number, or a function for pages whose
address changes with their props. useCopy.js is its counterpart for copies.
```

### `frontend/src/composables/useDownload.js`

```text
A button that saves a file of the server: download(address, fallback name, parameters). The name comes from the server, busy
is true while the file is made (there is no time limit, a large study takes minutes), a refusal shows its reason. Returns the
name, or '' when nothing was saved. TakeHomeView.vue and useHelpPackage.js ask on their own, because they send data or show
the reason in another place.
```

### `frontend/src/composables/useList.js`

```text
Search, sorting, choice fields and the first 50 rows of a list. Columns are functions of an entry; the search looks at
all of them, every typed word has to appear. Columns without any value are left out (has). The state is kept per page
and account until the app is closed - in memory, not in the address: the main view is built anew when the address
changes, and that would throw away an open dialog. ?q= and ?search= set the search once.
```

### `frontend/src/composables/useRecords.js`, `frontend/src/composables/useRecordForm.js`, `frontend/src/components/table/RecordTable.vue`, `frontend/src/components/table/CategoryBadge.vue`, `frontend/src/components/ui/RecordDialog.vue`, `frontend/src/components/ui/TextField.vue`

```text
What the list pages share (subjects, devices, stimuli, markers, playlists, roles, components, ...). Every page
used to carry its own copy of loading, sorting, the table with its menu, the dialog and the way of an error into the field.

  useRecords.js     loads the list and the lists beside it (related), filter by forms, search and sorting (useList),
                    deleting with the preview of the server. shown() is for pages that hide rows.
  useRecordForm.js  the dialog: empty form, form from a row, required fields, own checks, save. An error of the server lands
                    in its field (composables/useCrud.js: send).
  RecordTable.vue   the table; a page only fills its own columns (slots) and says which actions a row has.
  CategoryBadge.vue a category in a cell, "-" without one.
  RecordDialog.vue  the frame of the dialog with title, message, cancel and save.
  TextField.vue     label, field and message with matching ids.

A page that needs something else keeps its own code; nothing here has a switch for a single page.
```

### `frontend/src/composables/useSaveQueue.js`

```text
Saves of a builder, strictly one after the other. Each step computes its request from the state after the step
before. When one fails, the page reads the truth from the server and says what went wrong.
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

### `frontend/src/composables/useTemplates.js`

```text
Ready content of the app, shared by the pickers "Aus Vorlage" (the logic
was on the page "Vorlagen"/59/60). See utils/studies/templates.js for where each piece is offered.
```

### `frontend/src/composables/useUnsaved.js`

```text
One place that knows about unsaved input. A page or dialog registers itself (useUnsaved, holdUnsaved); the router,
the tabs of a study, logging out and the browser ask here before something is left. LeaveQuestion offers "save",
"discard" and "stay"; "save" only when every open part can save. useDraft compares a form with the state it was
loaded with (as JSON, so nested values count).

An answer of the server never replaces what somebody typed in the meantime: sent() takes a copy before the request,
receive(answer, copy) takes every field from the answer except those that differ from the copy. These stay and count
as unsaved. Without a copy (a refresh from elsewhere, for example the language switch beside the profile) the state
last stored is the measure. Before, a page on a slow server went back to the answer and the typing was gone.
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

### `frontend/src/composables/help/useGuides.js`

```text
The short guides of the project (docs/anleitungen/*.md) inside the app, in the language of the app
 (utils/help/guides.js). Vite puts the files into the page that shows them - they are loaded only when
somebody opens "Anleitungen", and they work without internet like the manual (composables/help/useHandbook.js).
Beside them the guides the lab wrote itself (/api/lab-guides/).
```

### `frontend/src/composables/help/useHandbook.js`

```text
The manual inside the app, in the language of the app: docs/HANDBUCH.md for German,
docs/MANUAL.md for everything else. Both carry the same anchors (the English headings name them, see
utils/help/markdown.js: EXPLICIT_ID), so "Hilfe zu dieser Seite", the signpost and the links between chapters need
one list for both. Used by the manual page (views/HandbookView.vue) and the help beside the page
(components/help/HelpDrawer.vue); both are loaded only when somebody opens them.
```

### `frontend/src/composables/help/useHelpDrawer.js`

```text
Help beside the page. F1 and "Hilfe zu dieser Seite" used to open the manual as a page of its
own - whoever pressed F1 in the middle of a form lost what was typed. Now the chapter opens in a drawer at the
side; the page stays as it is. One state for the whole app: the layout shows the drawer, the help menu opens it.
```

### `frontend/src/composables/presentation/`

```text
The presentation in parts. The view only connects them.
  useStimulusRun.js          the run itself: which stimulus is on, when it ends, which marker goes out. All times are here
  useMarkerSender.js         sends first and writes the log afterwards, counts what did not arrive
  useMarkerRoles.js          which code stands for start, end, transition and pause, and double use of a code
  usePlannedPresentation.js, usePresentationFlow.js   what the appointment planned: playlist, marker group, course
  useMediaPreload.js         loads every file before the start is free
  usePreflightChecks.js      one function per line of the check before the start
  useDeskState.js            the sentence and the state in the bar
  useParticipantStage.js, useFullscreen.js, useFreeKeys.js, useRunClock.js, useRunLog.js, useDeskLists.js   the rest of the desk
Changes in useStimulusRun.js need tests/unit/sessions/control-page.test.js: it compares every marker of whole runs.
```

### `frontend/src/composables/presentation/usePresentationRun.js`

```text
Saves the log of a presentation: a batch every 3 seconds, every entry with a running number, so nothing is stored twice.
finishRun(status) sends the rest and closes the run. If the server does not answer, it goes on trying every 5 seconds until
everything is there, also after a new run has begun and after the log on the page was cleared; only a refusal (4xx) ends it.
`saving` is true until then and keeps the question "leave the page?" alive.
```

### `frontend/src/composables/presentation/useStageWindow.js`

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

### `frontend/src/composables/signals/useBands.js`

```text
The frequency bands the band power counts with: the classic five, or the lab's own of the master
data when an administrator switched that on (Verwaltung -> Einstellungen). Asked once per page that needs them
(GET analysis/bands/, or frequency-bands/in-use/ for the master data page); until the answer is there - and when
the account may not ask - the classic bands count, as before.

Ranges are written with words ("8 bis 13 Hz"): utils/signals/eegBands.js bandRange(band, t) with the text common.range, so no
language needs a dash.
```

### `frontend/src/composables/signals/useLiveSignals.js`

```text
All signals that arrive at the engine, for every place that shows or records them. Two connections: /ws/heartrate (single
values, sent by watch apps) and /ws/live (streams of the sources). A chest strap over Bluetooth only comes over the second
one; until December 2026 it was therefore missing on the pulse page and could not be recorded into a session. A watch that
goes through the source "smartwatch" comes over both, so its stream is left out (isPulseStream).
```

### `frontend/src/composables/signals/useSignalKinds.js`

```text
Name and unit of a signal from its code (Modality.identifier).
```

### `frontend/src/composables/signals/useSignalRecorder.js`

```text
Records values of a watch into a session: buffer, sending every 5 seconds, retry while the server does not answer. Shared
by "Geräte & Aufnahme" and the presentation, so both behave the same. Leaving the page sends the rest and closes the
recording.
```

### `frontend/src/config/helpTopics.js`

```text
Which chapter of the manual (docs/HANDBUCH.md) explains a page - "Hilfe zu dieser Seite" in the help menu and
the F1 key. [start of the route, anchor of the chapter]; the longest matching start wins, and
'/' (the start page) also answers for pages without a line of their own.
The anchor is the "## " heading as utils/help/markdown.js turns it into an id (slugify). When a chapter is renamed,
tests/unit/safety/help-topics.test.js names the entries that point nowhere - it reads this file as text, so
every anchor stands here as a plain text in quotes.
```

### `frontend/src/config/menuConfig.js`

```text
The menu: sections in the order of the work (run, prepare, evaluate) and the administration, which folds. An item
with `pages` is one entry for several pages; they appear as tabs at the top of the page (ui/SectionTabs.vue). Before,
the menu had 45 entries in nine groups, some of them twice.
`also`: names a page had before (and words people look for). They are not shown anywhere - the quick search finds
the page by them, so "Events" still leads to "Studien" (utils/help/quickSearch.js).
menuFor(offers) leaves out what an account may not open or the lab has hidden; an item leads to the first page that is
left. placeInMenu(menu, path) finds the item of an address, the longest start wins. `match`: one page for
many addresses (the fifteen lists of categories).
```

### `frontend/src/services/api.js`

```text
Every request to the backend. After a success it shows a message (hideToast: true leaves it out), after an error a dialog.
Exception: a 400 shows nothing, because it usually belongs to the fields of a form. The page has to show it, with
reportApiError(error) or, in a form, with useCrud. silentErrors: true leaves out every dialog. The same POST sent twice
while the first one is running goes out once, and both calls get its answer (sendOnce).
```

### `frontend/src/services/formAnswers.js`, `frontend/src/composables/useCategories.js`, `frontend/src/components/domain/forms/AnswerFields.vue`

```text
formAnswers.js    every request about filled-in forms: load a form with its answers, save it, add, change and remove a
                  hand-added form, which records have forms or certain answers. It replaced useMetadataRegistry.js and
                  the same requests in four dialogs. saveAnsweredForm sends PATCH: the settings of a device in a study go
                  through the same address, and a PUT without the other fields was refused.
useCategories.js  the categories of one kind, loaded once when the page opens.
AnswerFields.vue  the questions of a form one below the other, with the mark of a required one and the message.
```

### `frontend/src/utils/apiErrors.js`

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
isRefused(error) says whether trying again is pointless (4xx apart from 401, 408, 409, 429).
Downloads: services/api.js turns the error of a blob request into JSON first, so the reason is never lost. Pages report a
failure with reportApiError(error), never with a text of their own.
```

### `frontend/src/utils/dates.js`

```text
One way to write a day and a time: German as 21.10.2026, 13:30, English as 2026-10-21, 13:30 - the form the
answers of date questions already had (utils/forms/metadataValues.js). Before, most pages asked the browser, which
follows the language of Windows: an English Windows showed 10/01/2026 on German pages, where nobody can tell
the first of October from the tenth of January; the list of subjects wrote 14-03-1998 and the study analysis
2026-10-21. A value without a time ("1998-03-14") is taken as that day and never shifted by a time zone.
The functions take the language as an argument and import nothing, so the tests can load them alone;
composables/useFormatters.js binds them to the language of the app.
formatPeriod(from, to) there names the day only once ("23.12.2026, 11:01 bis 11:42").
localDay(), localClock() and fileStamp() give today in local time; toISOString() would still say yesterday at half past midnight.
```

### `frontend/src/utils/latest.js`

```text
latestOnly() returns ask(); each call of ask() returns isLatest(). After every await a page asks isLatest() before it
writes the answer. Without it, a slow answer for the study chosen before could overwrite the page of the study chosen
now: the head named study B, the numbers belonged to study A. Used on every page where a choice loads data.
```

### `frontend/src/utils/values.js`, `frontend/src/utils/ui/openDialogs.js`

```text
values.js        small questions the whole app asks: isGiven (not empty: '', null and undefined are empty, 0 and false are
                 not), numberOrNull, isSame (an id from the address is a text, from the server a number), listOf, withSwapped (one
                 entry of a list one place up or down), wait.
                 Earlier the check for "empty" stood in 21 files in four spellings.
openDialogs.js   the open dialogs, the newest last. Only the newest reacts to Escape, and shortcuts wait while one is open.
```

### `frontend/src/utils/accounts/modules.js`

```text
Parts of the app a lab can hide when it does not use them (Verwaltung -> Einstellungen -> Bereiche).
A lab that only runs questionnaire studies does not need EEG, biosignals, markers or the heart rate - hidden parts
are not offered: the menu, the shortcuts, the home page, the quick search, the tours and the news leave them out.
Hiding is no right: the data stays, the pages still open from a link (and say that they are hidden), and the
rights of the roles are untouched. The ids are those of the server (backend models/system_settings.py,
OPTIONAL_MODULES - tests/unit/safety/same-as-server.test.js compares both lists).
```

### `frontend/src/utils/accounts/passwordRules.js`

```text
Rules for passwords: Administration -> Einstellungen -> Sicherheit. The server decides
(eeg_api/password_policy.py, same rules); the page shows them while a password is typed, as a list that ticks
itself off - so nobody learns the rules only from an error after "Speichern".
```

### `frontend/src/utils/accounts/preferences.js`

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

### `frontend/src/utils/addons/addonAssistant.js`

```text
The add-on assistant of the analysis builder: students can say in plain words what they need but
cannot write code - the assistant leads them in four steps: describe, copy the order for an AI, paste the AI's
answer, try it out and save. This file holds what needs no browser: the text of the wish, the text that tells
the AI what went wrong, and the small table an add-on is tried on.
```

### `frontend/src/utils/addons/addonFrame.js`

```text
The sealed-off frame of an add-on component: the document with its content security policy, the `eeg` bridge inside it,
and the check of every message the frame sends. Also the watch over a frame that no longer answers (isStalled). Split from
utils/addons/addons.js, which only reads and checks files: whoever changes the policy finds nothing else here.
```

### `frontend/src/utils/addons/addonRunner.js`

```text
Runs an add-on of the analysis builder away from the page: a sandboxed iframe (public/addon-runner.html) starts a worker,
messages go through both. Why a page of its own instead of srcdoc: a srcdoc frame inherits the policy of the app, which
forbids eval and WebAssembly on purpose; the runner page gets its own policy (core/urls.py) that allows them but no network at
all. Why a worker: an endless loop must not freeze the page, and cancelling is removing the frame.
hiddenFrame() is shared with utils/addons/analysisRun.js, fingerprint() with composables/analysis/useBuilderAddons.js.
A Python runner stays alive (two at most, one per add-on), because starting takes seconds; every add-on has its own, so
none can prepare something for another.
```

### `frontend/src/utils/addons/addons.js`

```text
Add-on components: checks of an add-on file (same rules as the backend, eeg_api/services/addons/addons.py, for the live
check in the editor), its settings, and the check of the values it gives back (outputPayload). checkedCode() is the way
around every check: clean the pasted text, read the manifest, turn an AddonCheckError into { ok: false, error }. The
check of the analysis builder (utils/addons/analysisAddons.js) goes the same way. The frame itself: utils/addons/addonFrame.js.
```

### `frontend/src/utils/addons/analysisAddons.js`

```text
Add-ons of the analysis builder: the check of an add-on file (same rules as the server,
eeg_api/services/addons/analysis_addons.py) with its hints, and the values of its settings. Running it: utils/addons/analysisRun.js;
reading what it gives back: utils/addons/addonResults.js.
```

### `frontend/src/utils/addons/analysisRun.js`, `frontend/src/utils/addons/addonResults.js`

```text
analysisRun.js    runAnalysisAddon starts an add-on in a worker (utils/addons/addonRunner.js); one that touches `document`
                  keeps the older way, a sandboxed iframe with the content security policy of the add-on components
                  (utils/addons/addonFrame.js). Either way it has no network and only answers with a result - it cannot
                  reach the app, the data or the internet.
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

Names of classes and bars: a class is written as ">= 18, < 30" with the mathematical signs, a bar of the histogram as
"0 … 2". An empty cell shows "-". None of them uses a long dash, texts of the app have none.

One file per block, index.js names what the rest of the app uses:
  blocks.js table.js rows.js numbers.js sources.js run.js   lists of blocks, reading cells, running the steps one after another
  compute.js reshape.js join.js                              new columns, wide and long, a second table
  charts.js testBlock.js                                     what the chart and the test block return
  distributions.js significance.js correlation.js            the statistics. isFlat (numbers.js) finds values that only differ by
                                                             rounding: three times 0.1 has no spread, so there is no test
```

### `frontend/src/utils/analysis/analysisExamples.js`

```text
What the builder brings along: the invented practice tables (no study needed) and the ready analyses of "Neue Analyse".
Kept apart from the calculation in the other files of utils/analysis/. templateSteps() turns a template into the steps of a recipe.
```

### `frontend/src/utils/analysis/analysisReport.js`

```text
A whole analysis as ONE file: every building block with what was set, the table it made, its chart
as a picture and the numbers of a test - to hand to a supervisor, to put beside a thesis, to print (also as a PDF).
Like the guides (utils/help/guides.js) the file loads nothing: no script, no font, the pictures are inside it.
This file needs no browser; the page (views/analysis/AnalysisBuilderView.vue) brings the texts in the language of
the app and the pictures of the charts.
```

### `frontend/src/utils/analysis/reportSettings.js`

```text
stepSettings(step, say): the settings of a block as sentences for the report, one entry per block and kind.
```

### `frontend/src/utils/files/chartImage.js`

```text
A chart as a picture file: "Als Bild speichern" under every chart of the analysis builder - for a
thesis or a talk, without a screenshot. Bars, lines and points are drawn on a canvas (chart.js), the box plot is
an SVG of the app; both become a PNG, twice as sharp as the screen.
A picture is always LIGHT - dark writing on white, whatever the theme of the screen - because it
goes onto paper, into a thesis or onto a slide. The chart components draw themselves light for the moment of the
copy (utils/ui/chartTheme.js) and tell this file how (registerPicture), so the report of an analysis gets the same
pictures.
```

### `frontend/src/utils/files/clipboard.js`

```text
Copy text: the clipboard API needs a secure context (localhost or HTTPS); in the lab network over plain
HTTP the old copy command is the fallback. Returns false if both are blocked (the caller shows the text).
```

### `frontend/src/utils/files/files.js`

```text
The one place that offers a file for saving (downloadBlob, downloadText), reads its name from the answer of the server
(fileNameOf) and writes a size (formatBytes, counted in 1024 like the Windows Explorer).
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
A sample picture and a sample tone made by the app itself: the learning path explained picture
and sound stimuli but could not practise them - a newcomer has no suitable file at hand, and shipping media files
would mean pictures somebody has to own the rights of. The picture is drawn on a canvas, the tone is calculated;
nothing is downloaded and nothing is stored in the project.
```

### `frontend/src/utils/forms/metadataValues.js`

```text
One place for how a form answer looks in the UI, how it is sent to the API and how it is
shown in reports - for every question type (MetaDataDefinition.expected_data_type).

Stored values are strings (MetaDataValue.value). SCALE is an integer, CHOICE one of the
question's choices, RANKING a JSON list of all choices in the chosen order.
MULTI_CHOICE a JSON list of the ticked choices (in the question's order), DATE
'YYYY-MM-DD', DATETIME 'YYYY-MM-DDTHH:MM' (local time).
Numbers are typed as text (utils/forms/numbers.js: numberIn, shownNumber): a comma and a point are both a decimal sign, a
whole number has no separators. The browser field type="number" dropped "7,5" without a word in some languages.
BOOLEAN and RANKING start without an answer: earlier an untouched yes/no question was stored as "no" and an
untouched ranking in the order of its options, also when the question was required.
```

### `frontend/src/utils/forms/questionTypes.js`

```text
Names and symbols of the question types (MetaDataDefinition.DataType) for lists and dialogs. A new type has to be known in all these
places. The tests report a missing migration, text, check, explanation or field and a type fragebogen.html does not name, but not
every other forgotten place:
  backend   models/metadata.py with a migration, serializers/metadata.py (which limits and options it has),
            services/forms/answer_values.py (_NORMALIZERS, _check_limits), services/forms/conditions.py (NUMBER_TYPES, CHOICE_TYPES),
            services/analysis/stats.py (summarize), services/analysis/study_analysis.py (CONDITION_TYPES),
            services/exports/session_export.py (TYPED_IN_NUMBERS, _typed), services/exports/export_codebook.py (TYPES, _values) with the
            German word in server_messages.py
  at home   resources/fragebogen.html: validate, apiValue, restore, usable, fulfilled, limitText, inputOf, questionBox
  web app   utils/forms/questionTypes.js, metadataValues.js (FORM_VALUES, CHECKS, FORMATS, toApiValue), conditions.js, numbers.js;
            components/ui/MetadataValueInput.vue; components/domain/forms/QuestionDialog.vue and MetaDataFilterModal.vue;
            components/domain/runner/StandardMetadataForm.vue (limitText); locales/de.json and en.json (views.metadata.type_...)
The lists of numbers differ on purpose: conditions and statistics count a scale as a number (NUMBER_TYPES, NUMERIC_TYPES, isNumeric), the
field, its limits and the CSV only mean what somebody types in (TYPED_IN_NUMBERS, isNumber, isNumericType).
```

### `frontend/src/utils/help/docImages.js`

```text
The pictures of docs/bilder as the app knows them. Vite bundles every PNG of that folder (import.meta.glob) and
docImage('de/startseite.png') gives its address; composables/help/useHandbook.js and useGuides.js pass it to the
renderer. inlineImages(html) replaces the addresses by the picture itself (data:) - a downloaded guide is one
file that must work on another computer. The guide file next to the setup (scripts/guide-files.mjs) reads the
PNGs from the folder instead, because it is built without Vite.
```

### `frontend/src/utils/help/guides.js`

```text
Short guides inside the app: the user's note "the guides you give me as documents - could one look
at them in the framework, or at least download them?". The guides are Markdown files of the project
(docs/anleitungen/<id>.de.md and <id>.en.md), shown by the page "Anleitungen" (views/GuidesView.vue) with the
renderer of the manual, and handed on as ONE self-contained HTML file: it opens with a double click in every
browser, can be sent by e-mail or put on a USB stick next to the setup file, and prints well (also as a PDF).
This file holds what needs no browser; the files themselves are read by composables/help/useGuides.js.
```

### `frontend/src/utils/help/markdown.js`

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

### `frontend/src/utils/help/quickSearch.js`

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

A word with a hyphen is also found without it: "ruheeeg" finds "Ruhe-EEG" (wordScore).
```

### `frontend/src/utils/help/shortcuts.js`

```text
The keyboard shortcuts of the app as a list (page "Anleitungen", tab "Tastenkürzel") and the rule for the
key "?": it opens that tab, but not while somebody types into a field. The arrows here are key caps, drawn
by IconText - the only place besides utils/ui/iconText.js where such characters may stand in code.
```

### `frontend/src/utils/help/tours.js`

```text
Interactive tours: "Zeigen + Mitmachen". A tour is a list of steps; each step points at a
real element of the app (attribute data-tour="..." or a CSS selector) and explains it. Steps with `waitFor`
wait until the user did it (clicked, chose, the next page opened) - the tour then goes on by itself.

Texts: tour.<tour id>.title /.desc and tour.<tour id>.steps.<step key>.title /.body (locales de/en).
Which tours a user sees depends on the pages their rights open (useAuth.canOpen), like the menu.
Tours with `practice: true` work in the practice study of the account (POST /api/tutorial/practice/), so
nothing real is changed. The engine is composables/help/useTour.js, the display components/help/TourOverlay.vue.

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
  it begins at the step of the page that is open (pageStep), practice tours always at their first step;
  edit: area - offered only to accounts that may edit there (the hands-on tours build real entries).
LEARNING_PATH: the one path of hands-on tours, ADMIN_PATH the one of the administration; a tour on neither
is a short tour of its pages. Earlier there were two parallel ways (20 short tours, 28 step by step) that
covered the same pages twice. The questionnaire comes with its first question (build_form), the appointment is built
from the top down (build_appointment); both replaced tours for the single parts.
```

### `frontend/src/utils/participants/takeHome.js`

```text
Questionnaire for at home (views/sessions/TakeHomeView.vue): the rules of the page without the
page - which appointments can be chosen, what state a subject is in, what to send to the API.
Backend: eeg_api/services/participants/take_home.py (GET take-home/overview/, POST take-home/files/, take-home/answers/).
```

### `frontend/src/utils/sessions/desk.js`

```text
What the browser remembers for the desk pages: the open panels, and for the presentation the marker group of each playlist
and the roles of each group. Per playlist, not simply the last one: another study at the same computer must not get the
markers of somebody else.
```

### `frontend/src/utils/sessions/preflight.js`

```text
Checks before a presentation (components/.../PreflightCard.vue). Four states instead of three -
a fresh page showed red crosses for everything not chosen yet; "not chosen yet" is now "todo" (grey), red stays
for real problems (trigger engine not connected).
  ok    done                      check, green
  warn  informative, not blocking  warning sign, amber
  wait  being prepared             hourglass, grey (media are loading)
  todo  still to choose            circle, grey
  err   a problem                  cross, red
Symbols of utils/ui/icons.js with a colour instead of characters.
```

### `frontend/src/utils/sessions/sessionPlan.js`

```text
What comes next: nextAppointment() is the first appointment of a group without a session, plannedRows() lists everybody
who may start (in a group, no begun session, study not over unless it is chosen), sections() sorts the list of sessions.
Works on data the page has loaded anyway, so there is no extra request.
```

### `frontend/src/utils/signals/eegBands.js`

```text
EEG band power: helpers of the viewer (XdfViewerModal) and the study evaluation.
Backend: services/signals/eeg_bands.py (recordings/<id>/xdf-bands/, analysis/biosignals/?measure=band).
The band power may count with the lab's own frequency bands (master data) instead of the classic
five - the server says which (analysis/bands/, composables/signals/useBands.js); every function takes that list and
falls back to the classic bands, so nothing changes where the setting is off.
```

### `frontend/src/utils/signals/modalities.js`

```text
Names of the biosignal kinds, like utils/studies/componentTypes.js for the component types: the eight kinds that come
with the database carry English names ("Heart rate"), and the page "Geräte & Aufnahme" showed them in the
middle of German text. An unchanged standard name is shown in the language of the app; a kind a lab renamed
or added keeps its name. The key is the name, not the identifier: reports and recordings only carry the name.
The master data list shows the stored name and beside it what the app shows, as for the component types.
```

### `frontend/src/utils/signals/pulse.js`

```text
The arithmetic of the pulse picture: recent points, statistics, an axis with round numbers, paths with gaps, and the small
picture of a fast signal.
```

### `frontend/src/utils/signals/signalDrawing.js`

```text
drawSignals(ctx, ...): draws the running curves of a stream into a canvas, one lane per channel (LiveSignalChart.vue).
```

### `frontend/src/utils/signals/xdfViewer.js`

```text
Helpers of the XDF viewer in the session report; backend: services/signals/xdf_data.py,
GET recordings/<id>/xdf-stream/?stream=&channels=&markers=&start=&end=
Time window (zoom / shift / one segment); same rules as clamp_window in the backend.
```

### `frontend/src/utils/studies/assignments.js`

```text
Helpers for subject <-> group assignments.

Sessions belong to a phase (group + page group), not to the assignment row. Removing a subject
from a group therefore keeps its sessions, but they no longer match the subject's groups.
The views use these helpers to warn before that happens.
```

### `frontend/src/utils/studies/categoryInfo.js`

```text
What each list of the category management sorts and where its categories are chosen - shown above
the list (views/masterdata/CategoryManagerView.vue), so a page of names explains itself.

  route     the page whose entries carry the category (a link above the list); null: no list of its own
  labelKey  the name of that page (menu text)
Texts: categories_info.<type with _>  (de/en), extra notes for metadata_group (registry) and generic_recording.
```

### `frontend/src/utils/studies/componentKinds.js`

```text
MEDIA holds one file or several pictures in media_asset_ids; the server stores a single file as media_asset_id as before.
The kinds of components with their symbol, their empty settings and what has to be filled in. The kinds are part of
the program (a kind without code in the runner shows nothing), so the page "Bausteintypen" of the master data is
gone; its address leads to the components. The table stays in the database, names a lab changed are still shown.
mayBuild leaves out a kind whose own right is missing (add-ons), so nobody fills in a dialog the server refuses at the end.
```

### `frontend/src/utils/studies/componentTypes.js`

```text
Names of the component types.

The standard types come with the database (migrations 0021, 0022, 0027, 0028, 0031) and carry English names
there: "Questionnaire", "Recording Upload"... A German account read them in the middle of German pages.
Now a standard type is shown in the language of the account - as long as it still has the name it came with.
A type a lab renamed or added itself keeps its own name: that name was chosen on purpose.
```

### `frontend/src/utils/studies/creators.js`

```text
hasSeveralCreators(items): true when a list holds more than one distinct creator (an empty creator counts as
one). Nine lists showed a column "creator" that carried the same name in every row of a lab with one account,
and on a laptop that column pushed the row buttons towards the edge. The column now appears with the second
creator and disappears again when only one is left; head, cell and the colspan of the empty row ask the same
computed value.
Con: a column that comes and goes can surprise once; the alternative, a setting, would be one more switch.
```

### `frontend/src/utils/studies/roadmap.js`

```text
The signpost of the start page: turns the answer of GET events/<id>/roadmap/ into what the card
shows - texts (keys of locales/*.json), numbers, the links the user's role may open and the chapter of the
manual. Pure functions (no Vue, no API), tested in tests/unit/studies/roadmap.test.js.
```

### `frontend/src/utils/studies/studies.js`

```text
onlyStudy(): the study a page may choose by itself - the only one that is not a practice study. "Sitzung
starten" and "Studienauswertung" use it, and only while no tour runs: a tour asks for the practice study and
would otherwise find its step already done with the wrong study. The export keeps "all studies", there the
study is a filter and not a choice.
```

### `frontend/src/utils/studies/templates.js`

```text
Ready content of the app: earlier everything stood on one page "Studienaufbau -> Vorlagen" -
seven questionnaires, two texts, two marker groups, eight tasks and two experiments, on three levels at once.
Beginners did not know what the page was for. Now each piece is offered where it is needed:
  Fragen & Formulare -> Formulare   "Aus Vorlage" - the ready questionnaires
  Studienaufbau -> Bausteine        "Aus Vorlage" - welcome texts, consent, the ready tasks
  Marker-Management -> Markergruppen "Aus Vorlage" - the standard markers (with or without disturbances)
  Studienaufbau -> Termine          "Aus Vorlage" - the two ready experiments, each a whole appointment
                                    (earlier at the start of the study assistant, since removed)
The server part is unchanged (backend services/studies/templates.py: GET/POST templates/, templates/experiments/).
```

### `frontend/src/utils/system/backupReminder.js`

```text
Backup reminder on the start page. Administrators see a card when the newest backup of any kind
(by hand, automatic, before an update) is older than REMIND_DAYS - or when there is none at all. The automatic
backup runs when the app starts (start.bat / the window); a lab computer that runs for weeks without a restart,
or a switched-off automatic backup, would otherwise go unnoticed.
```

### `frontend/src/utils/system/backups.js`

```text
Verwaltung -> Sicherungen: what the page shows about the backups (GET admin/backups/).
Pure functions (no Vue, no API), used by views/admin/BackupView.vue and tested in tests/unit/system/backups.test.js.
The server decides everything again (services/system/backups.py).
```

### `frontend/src/utils/system/errorReport.js`

```text
Unexpected JavaScript errors of the app: told to the user once and written to the log of the
server (POST /api/client-errors/, backend/eeg_api/views/client_errors.py) - a page that breaks on a tablet
in the lab leaves a trace in backend/logs/backend.log ("Browser error...").

Pure functions (no imports). watchErrors(app, window, tell) listens to Vue (app.config.errorHandler), to promises nobody
caught and to window errors; main.js passes the function that sends the reports with the API client and shows the message.
Failed requests are not reported: the API client shows those itself (services/api.js).
```

### `frontend/src/utils/system/support.js`

```text
No black console window where people work: what the app shows instead.

  labNetworkLinks(user)        the addresses tablets open in the lab network mode ([] when it is off)
  helpPackageFileName(header)  the name of the downloaded help package (from Content-Disposition)
  DEMO_ACTIONS                 what the button of the demo study may ask the server for

No imports: the unit tests load it as it is.
```

### `frontend/src/utils/ui/a11yLabels.js`

```text
Connects form labels with their fields (accessibility).

Many forms of the app write <div class="form-group"><label>Name</label><input></div> without
for/id, so screen readers do not announce the label and a click on the label does not focus the
field. Instead of giving ~100 fields an id by hand, the app links them while it runs: a label
without "for" whose parent element contains exactly one field gets "for" = the field's id (an id
is created when missing). Labels that already have "for", labels that contain their field, and
groups with several fields (date + time, checkbox lists) are left alone.
```

### `frontend/src/utils/ui/chartTheme.js`

```text
Charts in the light and in the dark theme. chart.js draws on a canvas and knows nothing of the
colour tokens of the app (assets/styles/base/variables.css): without help its labels stay dark grey and its grid
lines black - made for a white page, hard to read on a dark one. Here the colours of a chart are read from the
tokens, so every chart follows the theme; and a subtree of the page can be drawn with the LIGHT tokens for a
moment, so a picture that is saved (and the report) is always light - made for paper, a thesis, a slide.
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

### `frontend/src/utils/ui/iconText.js`

```text
Arrows written in a text ("Verwaltung → Einstellungen", "↑ ↓ wählen") are shown as the symbols of
the app (utils/ui/icons.js) - the characters look different on every system. The texts keep the plain arrow, so they
stay readable in the manual files, in exports and for people who translate them; the page draws the symbol.
```

### `frontend/src/utils/ui/icons.js`

```text
The symbols of the app: drawn for the EEG Framework in the style of its logo - one line, 2 px wide,
round ends and corners, no fill, on a grid of 24 x 24. They take the colour of the text (currentColor), so they
look right in the light and the dark scheme. Before, the app used coloured emoji, which every system draws
differently (Windows shows flags as two letters) and which did not match the logo.

Every symbol is a list of path data for <AppIcon name="..." /> (components/ui/AppIcon.vue). A dot is a path of
length zero ("M12 17h.01") - the round end makes it round. Only plain shapes: nothing here comes from a user.
```

### `frontend/src/utils/ui/layout.js`

```text
sidebarStartsOpen(width): the menu starts closed in a window narrower than NARROW_WINDOW (900 px), open
otherwise and when the width is unknown. Opened in a narrow window it lies over the page with a shade behind it
and closes with the next page - on a phone it used to push the page out of the window. At 768 px the open menu took a third of the window and every list
began scrolled; the menu button was always there. It follows when a window crosses the limit. A tour opens the menu;
in a narrow window only for the steps that point into it. The
closed menu is also hidden from the keyboard and screen readers (visibility: hidden after the transition);
before, the Tab key walked through thirty invisible links.
```

### `frontend/src/utils/ui/recordNames.js`

```text
recordOfPage(path) maps the address of a list to the kind of record it holds (study, appointment, subject ...;
every list under /categories/ is a category). ui/CrudHeader.vue writes the button from it ("New study"
instead of "Add new") and composables/useCrud.js the title of the dialog ("New study" / "Edit study" instead
of "New entry" / "Edit entry"), texts under records.<kind>.new|edit. A beginner reads on the button what will
be created, and a dialog still says what it is about when the list behind it is covered. One map instead of a
prop per view: a new list gets its name by one line here, and the test safety/lists.test.js checks that every
page exists in the router and every kind has both texts in both languages. Unknown pages fall back to the
general texts. The tabs inside a study name their buttons in the same way (new group, new role, add staff).
nameById() finds the name of a chosen entry (category, place, manufacturer) in a loaded list.
```

### `frontend/src/utils/ui/routeQuery.js`

```text
Record numbers from the address of a page (?sessionId=7).

A page opened from a bookmark, the browser history or a typed address may lack them. The report pages then
asked the API for "sessions/?event=undefined" (the server answered with an error) and stayed empty.
queryId returns null for anything that is not a record number, so the page can say what is missing instead.
```

### `frontend/src/utils/ui/standardTexts.js`

```text
The descriptions of the shipped biosignal types and roles are stored in English in the
database (migration 0002_standard_data.py), so a German app showed English sentences in these lists.
standardDescription(kind, identifier, description, t) returns the translation as long as the stored text is
still the shipped one, and the stored text as soon as somebody changed it - the same rule as for the names
of the standard signals (utils/signals/modalities.js). The database is not touched: a text a lab wrote is never
overwritten, and no migration has to guess a language. Con: the shipped English texts exist twice (migration
and STANDARD_DESCRIPTIONS); safety/lists.test.js fails when they drift apart.
```

### `frontend/src/views/GuidesView.vue`

```text
Short guides inside the app: docs/anleitungen/*.md - to read here, to download as one HTML
       file for passing on, and to print (also as a PDF). Beside them the guides the lab wrote itself
       (written here by the administration, /api/lab-guides/). utils/help/guides.js, composables/help/useGuides.js
       Three tabs, kept in the address (?tab=tours, ?tab=keys) so the help menu and the key "?" can link to
       them: the short guides, the learning path (components/help/TourList.vue) and the keyboard shortcuts
       with the way to the glossary.
```

### `frontend/src/views/admin/AreasView.vue`

```text
"Bereiche ein- und ausblenden" as a page of its own in the menu (Verwaltung). In it was
       a card far down on the settings page and hard to find. A lab that only runs questionnaire studies switches off
       what it does not use - the parts leave the menu, the shortcuts, the home page, the search, the tours and the
       news. Hiding is no right: data and roles stay, a link still opens a hidden page (and says it is hidden).
```

### `frontend/src/views/admin/BackupView.vue`

```text
Verwaltung -> Sicherungen: make, download, delete backups; order a restore for the next
       start (services/system/backups.py). Earlier this was backup.bat and restore.bat in a console window.
```

### `frontend/src/views/admin/ServerView.vue`

```text
Leads through the change: enter, check, then only the choices that fit what was found (an empty server: move or only
       connect; a filled one: only connect). Creating database and user is folded and opens by itself when the check
       says that one of them is missing.
```

### `frontend/src/views/admin/TestCentreView.vue`

```text
Test centre: the tests of the project from inside the app - the last runs with their results
       and a door to the test page (tools/testfenster.py) without the command prompt. Administrators only.
```

### `frontend/src/views/analysis/AnalysisBuilderView.vue`

```text
Analysis builder: one saved analysis - building blocks from top to bottom, under each the table
       it makes (utils/analysis/ runs them in the browser). Changes are saved by themselves, one request after
       the other (useSaveQueue), so an older version never arrives last. When saving failed, leaving the page asks.
```

### `frontend/src/views/sessions/DevicesView.vue`

```text
"Geräte & Aufnahme": connect, look, record - in one place. Until December 2026 there were two pages, "Puls & Signale live"
(values into the database) and "Biosignale & LSL" (one XDF file). Which one was right depended on how a device sends, and
nobody knows that beforehand. The two ways still exist and are two ticks; one button starts what is ticked, LSL first as in
the presentation. /sessions/heartrate and /sessions/lsl are redirected. The page opens with the right to view sessions or
biosignals (utils/accounts/permissions.js, PATH_ANY_AREAS); each half shows itself only with its own right and when its area is not
hidden (utils/accounts/modules.js: the page belongs to both areas and is hidden when both are).
Everything that arrives gets a tile, the chosen one the stage. A message names its signal with "kind" (the code of a
Modality; utils/signals/biosignal.sampleKind); without it, or with "bpm", it is the pulse. Connecting devices through add-ons is
deliberately NOT a feature (add-ons are sandboxed, see docs/biomarker-adapter.md section 0): whoever needs another device
writes a small sender or an engine source.
```

### `frontend/src/views/sessions/SessionControlView.vue`

```text
The presentation. Stage, film strip and bar, everything else in panels (PanelDock). The order at a stimulus: put it in,
decode the picture, wait two frames, send the marker, and only then update the rest of the page (progress, 60 ms later).
A picture that cannot be shown is written into the log; before December 2026 its marker went out without a word. With the
black screen between the stimuli a stimulus without a duration has a button to go on, too - it used to have none, and the
run was stuck.
The planned course of the study (flow of the component) is taken over and locked; "Für diese Sitzung ändern" unlocks it, the
report names the difference. Before, every run started with all options off, and a forgotten tick made one subject
different from the others. The mixed order comes from session, component and repeat (utils/random.seededRandomInt), so it is the
same after a reload and different for every session. choosePlanned finds the place when a playlist is shown twice.
```

### `frontend/src/views/sessions/SessionRunnerView.vue`

```text
A running session, page by page. "Weiter" calls submit() of every block (savePage) and then opens the next page; after the
last one it sends sessions/<id>/finish/. Without an answer, with a 5xx or with 401, 408, 409 or 429 it stays on the last page. Any
other refusal (4xx, isRefused in utils/apiErrors.js) does not hold it there: the session shows its end, and a 400 not even shows a
message (services/api.js). A new reason to refuse the end has to be handled in nextPage.
The server does not know which pages were opened, only what was stored on them (complete and has_data of page_progress).
```

## Tools

### `tools/einrichten.py`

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

### `tools/einrichtfenster.py`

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

### `tools/fenster.py`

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

### `tools/hilfepaket.py`

```text
Help package: one file for the person who looks after the EEG Framework when something does not
work - "send me the help package" instead of "open the folder logs and...". Only the standard library.

    tools\hilfepaket.bat            (project folder)          Start menu -> "Hilfepaket erstellen" (installed copy)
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

### `tools/installer_bauen.py`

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

### `tools/lokalseite.py`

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
    open_server the first free port of a list, or an error with the text of the window
    running_page the address of a window of the same name that already runs

A window sets app_name, its symbol (icon()) and whether umlauts stay readable in the JSON (json_ascii), and
writes only get and post. Not part of the installed program (like both windows); fenster.py, the window of the
app, has its own smaller server because it is shipped.
```

### `tools/paket.py`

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

### `tools/pakete_packen.py`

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

### `tools/project_checks.py`

```text
Project checks: the first line of the safety net.

Plain Python - no packages, no server, a few seconds. It checks the files that are edited most often by hand and
that break quietly: batch files, texts, requirements, links in the documentation, Python syntax...

    python tools\project_checks.py                       (test.bat runs it in every suite)
    set EEG_CHECK_ROOT=<folder> & python tools\project_checks.py    (the self-test checks a sabotaged copy)

Every failure says what is wrong and what to do; the messages are German because the people who run test.bat read
them. Background: docs/TESTS.md.

The link check covers the READMEs, AGENTS.md, docs/ and docs/ai/.

ImportDirectionTests keeps the layers apart (docs/ENTWICKLUNG.md, "Where a file lives"): a service never imports a view, a
helper of the web app never a component. Imports inside functions count as well.
```

### `tools/python_paket.py`

```text
Writes backend/eeg_api/resources/python_pack.json anew, for a newer Pyodide or another library: unpack the full archive of a
Pyodide release, `python tools/python_paket.py <folder> --nummer <old + 1>`. Libraries Pyodide does not carry (MNE,
NeuroKit2) come from PyPI, pure Python only. The versions named in the guides, THIRD-PARTY-NOTICES.md and the click test
have to follow.
```

### `tools/run_tests.py`

```text
Test runner of the EEG Framework: pick a test suite, get the result in plain words.

    test.bat                                    menu
    test.bat schnell | backend | frontend | klick | engine | alles | selbsttest | abdeckung | golden
    test.bat backend eeg_api.tests.accounts.test_auth    only these backend tests (Django test labels)
    test.bat einrichtung | startprobe           is everything set up? / does the framework start -
                                                also in the window of its own?
The same suites with tick boxes in a window: Verwaltung -> Testzentrum in the app, or tools\testen.bat.

Every run writes test-results\<date_time>\: one log file per step and zusammenfassung.txt (the newest 20 runs are
kept). Missing prerequisites (packages, test browser) are named with the command that installs them - in the menu
the runner offers to do it. Only the Python standard library is used, so this script runs even when packages are
missing. What the suites check and why: docs\TESTS.md.
```

### `tools/sabotage.py`

```text
Self-test of the safety net (test.bat selbsttest): does the net really catch what goes wrong?

A copy of the project is made (test-results\<run>\selbsttest-kopie - without data, venv and node_modules). For
every probe one typical mistake is built into the COPY - a deleted text, a typo in a menu address, an address opened
to everybody, a model changed without migration... - and only the test that has to find it runs against the copy.
A probe counts as "erkannt" when that test fails and names the problem. The real project is never changed.

Why: a test that never fails is worthless. The self-test proves for every typical mistake in PROBES that the tests
would raise the alarm - and it notices when a later change makes a test blind (then it says "NICHT erkannt").
A probe whose spot in the code no longer exists is reported as "nicht anwendbar": adjust it here.
Probes that only exchange a text stand in tools/sabotage_proben.json (file, old, new, test, expect); the others, which
rename files or change JSON, are written here. Layers: projekt, frontend (tests/unit/safety reads the copy over
EEG_CHECK_ROOT, vitest.config.js points the import path @ to the copy as well, otherwise an import would test the real
project), backend, engine, and seiten: vitest runs INSIDE the copy, whose node_modules is a link (a junction on
Windows) to the real one. The link is taken away before the copy is deleted.
Started by tools/run_tests.py; background: docs/TESTS.md.
```

### `tools/starten.py`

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

### `tools/testfenster.py`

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

### `tools/testzahlen.py`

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

### `tools/werkzeug_tests.py`

```text
Since the tests of the one-click tools stand in tools/werkzeugtests/ - one module per area, what they
share in hilfen.py (earlier they were all in this file). It only keeps the old command working:

    python tools\werkzeug_tests.py [area...]   =   python tools\werkzeugtests [area...]
```
