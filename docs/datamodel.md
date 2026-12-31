# Data model

The tables of the database, how they relate and what happens when something is deleted. Read it before you change models,
migrations or queries. The addresses of the API are in [modules.md](modules.md).

The backend app `eeg_api` keeps everything in one database, SQLite on a single computer or PostgreSQL on a shared
server. The diagrams are Mermaid. GitHub draws them, and so does VS Code with a Mermaid extension. How the names of the
tables relate to the words on the screen: [design notes](DESIGN.md#words-of-the-code-and-words-of-the-app).

## The three kinds of data

| Kind | What | Rule |
|---|---|---|
| **Skeleton** | Event (study), EventGroup (group), EventGroupPageGroup (phase), SubjectProfile | Linked with `PROTECT`. Something that sessions point to cannot be deleted; the delete dialog says why. No copies needed. |
| **Templates (content)** | PageGroup, Page, Component, MetaDataGroup and MetaDataDefinition (forms), DeviceModel, phase device configurations, Location, TriggerGroup, Playlist, Stimulus | Freely editable. Facts copy what they need when they are created (snapshot), afterwards a template can be changed or deleted (`SET_NULL`). What a running session still needs to store something stays: question, form, upload component, playlist, marker group. |
| **Facts (research data)** | Session, answers (MetaDataValue of a session), Recording, DeviceInstance (device setup), PresentationRun and TriggerEvent, DocumentConfirmation, BiosignalStream | Never deleted by accident: deleting them is "high severity" in the delete dialog; a session needs the subject identifier typed in. Recording files go to `media/_trash/`. |

Snapshots:

* `Session.snapshot`: pages, components (with their text), questions (with required flag, limits, options and condition),
  the file of a MEDIA or DOCUMENT component (`media`) or the pictures of a MEDIA component with several (`gallery`: name, type,
  URL, alt text; the files stay in the media library), names of playlist and marker group, location name and the planned `devices`
  (`id` and `name` of the model, `plan_id` of the row in the plan). Taken at launch and again on *Reset*. The runner and the report
  use it, so editing a page later does not change how an existing session looks. Snapshots without `devices` follow the plan of today.
* `DeviceInstance.device_snapshot`: device name, manufacturer, channels, expected channels at setup.
* `PresentationRun.settings` and `playlist_name`: playlist, roles, stimuli and course of a run.

The two snapshots carry a `schema_version` (currently 1), so a later format change can still read old rows.

## Study design and sessions

```mermaid
erDiagram
    Event ||--o{ EventPageGroup : "page groups of the study"
    PageGroup ||--o{ EventPageGroup : ""
    Event ||--o{ EventGroup : "study arms"
    EventGroup ||--o{ EventGroupPageGroup : "phases (ordered)"
    PageGroup ||--o{ EventGroupPageGroup : ""
    EventGroup ||--o{ EventSubjectAssignment : ""
    SubjectProfile ||--o{ EventSubjectAssignment : ""
    Event ||--o{ EventSubjectAssignment : "group NULL = pool"
    EventGroupPageGroup ||--o{ Session : "PROTECT"
    SubjectProfile ||--o{ Session : "PROTECT"
    Location |o--o{ Session : "SET_NULL"
    PageGroup ||--o{ PageGroupPage : "ordered"
    Page ||--o{ PageGroupPage : ""
    Page ||--o{ PageComponent : "ordered"
    Component ||--o{ PageComponent : ""
    ComponentType ||--o{ Component : ""

    EventGroupPageGroup {
        int order "sequence of the phase in its group"
    }
    Session {
        json snapshot "phase content at launch"
        datetime start_datetime
        text notes "free notes of the experimenter"
    }
```

* A **phase** is one page group inside one group (`EventGroupPageGroup`). Its `order` is the sequence of the appointments; for
  crossover designs group A can run Emotion -> Neutral and group B the reverse.
* A **session** is one subject going through one phase: `unique(subject, phase)`. Event, group and page group are derived from the
  phase (properties), so they can never contradict each other. The same content twice needs a copy of the page group as a
  second phase, because a page group can be in a group only once.
* A session can go to another subject of the study, or two subjects swap theirs, when both have the same page group
  (`services/sessions/reassignment.py`). Everything that hangs on the session goes along. Nothing in a session names the subject
  except `Session.subject` and `take_home.made_for`.
* *Reset* deletes the answers given in the runner, the key of the questionnaire for at home and `finished_at`, and takes the snapshot
  again. Notes, additional forms, recordings, device setups and reading confirmations stay; earlier presentation runs stay but no
  longer count for the progress.
* The runner resumes at the first page that is not complete (required answer, upload, confirmation, presentation or, with "all
  devices required", device setup); a session without any saved data starts at page 1.
* `Session.finished_at` is set once, when somebody finishes the last page. A session counts as complete when every page is
  complete and it holds data or was finished, so an appointment that only shows texts has an end too.
* A group can only use page groups of its study (`EventPageGroup`). Removing a page group from the study removes it from the groups
  too; phases with sessions are protected.

### The same component more than once in an appointment

* A component can stand on several pages of one appointment, e.g. a questionnaire before and after the task. Its **place** is
  `(component id, repeat)`: `repeat` is 0 for the first time in the order of the pages, 1 for the second and so on.
* `MetaDataGroupInstance`, `Recording`, `DocumentConfirmation` and `PresentationRun` carry `repeat`. The order cannot change
  afterwards, because the session keeps its snapshot.
* The number of the component stays in `Recording` and `MetaDataGroupInstance` when the component is deleted (no foreign key in the
  database). The session keeps its snapshot, so the number still names the place: answers, files and the state of finished
  sessions do not change when somebody tidies up the pages.
* The API takes `repeat` beside `component_id`. In the file for at home and its answers the key is `"<id>"` or `"<id>.<repeat>"`
  (`place_key`). Report, export, import and evaluation tell the places apart by the name of the page.

### Planned presentations

* A PRESENTATION component keeps `{playlist, trigger_group, required, flow}` in `Component.parameter`. Its page is complete once a
  `PresentationRun` for this place ended `COMPLETED` in the session. A run without a place (started without a plan) counts for
  every place with its playlist. A playlist or marker group that a component uses cannot be deleted.
* `flow` is the planned course: `{autoTransition, transitionTimeS, blackscreen, photodiode, pauseEnabled, shuffle}` or
  `null` (left open). A run stores the same names in `PresentationRun.settings`; the report compares both and lists the order
  of a mixed run from `settings.stimuli`.

## Devices

```mermaid
erDiagram
    Manufacturer |o--o{ DeviceModel : ""
    DeviceModel ||--o{ DeviceModelEEGChannel : ""
    EEGChannel ||--o{ DeviceModelEEGChannel : ""
    Event ||--o{ EventDeviceModel : "device pool"
    DeviceModel ||--o{ EventDeviceModel : ""
    EventGroupPageGroup ||--o{ EventGroupPageGroupDevice : "planned devices per phase"
    EventDeviceModel ||--o{ EventGroupPageGroupDevice : ""
    Session ||--o{ DeviceInstance : "CASCADE"
    EventGroupPageGroupDevice |o--o{ DeviceInstance : "SET_NULL"
    DeviceModel |o--o{ DeviceInstance : "SET_NULL"

    DeviceModel {
        bool is_active "only a display filter"
    }
    DeviceModelEEGChannel {
        int position "channel position in the device data"
    }
    EventGroupPageGroupDevice {
        json expected_channels "channel names"
    }
    DeviceInstance {
        json final_channels "channel -> GOOD/NOISY/..."
        json device_snapshot "device data at setup"
    }
```

* Settings are copied downwards: `DeviceModel.default_settings` -> phase configuration (`metadata_instance`) -> device setup
  (`metadata_overwrite_instance`, edited values).
* A setup's device model is always the one of its phase configuration, and the configuration must belong to the session's phase
  (checked by the API).
* A session can have several setups for the same planned device (e.g. re-gelled); every recording points to the setup it was made
  with. A DEVICE_SETUP component sets up the planned devices of the phase without an upload; uploads on later pages reuse these setups.
* "All devices required" asks for the devices that were planned when the session started and still are (`needed_devices` in the
  blueprint). A setup counts by its device model. A device planned later is offered in open sessions but not required, so a complete
  session stays complete when the plan changes.
* The order of a device model's channels is their position in the device data (1 = first data column); setups show it and their
  snapshot keeps the channels in that order.
* Renaming an EEG channel also renames it in the planned configurations (`expected_channels`), not in the facts (`final_channels`,
  `device_snapshot`).

## Recordings

```mermaid
erDiagram
    Session ||--o{ Recording : "CASCADE"
    Component |o--o{ Recording : "upload slot, number stays (DO_NOTHING)"
    DeviceInstance |o--o{ Recording : "RESTRICT"
    GenericRecordingCategory |o--o{ Recording : "PROTECT (documents)"
    TriggerGroup |o--o{ Recording : "SET_NULL"

    Recording {
        string recording_type "EEG | HEART_RATE | GENERIC | LSL"
        string slot_label "component name at upload"
        file file
        json metadata "read from the file (XDF: streams, markers, sync check)"
    }
```

* The upload slot is the place of a RECORDING_UPLOAD component: `unique(session, component, repeat)`. Uploading into a used slot
  replaces the old recording; the old file goes to the trash after the commit.
* A recording, a device setup, a presentation run and a pulse recording stay in their session (`FixedFieldsMixin`). Replacing a recording
  is an entry in the audit log. If two uploads reach the same slot at the same moment, the second one gets a 409 and the first stays.
* New files lie in a folder per session, `recordings/<type>/<study>/<session>/`, so a name that became free never belongs to another
  subject when a backup without files is restored. Older files stay where they are. The study folder has at most 50 letters: paths on
  Windows are limited to 260 characters and do not get longer than before.
* `RESTRICT` on the device setup: a setup with recordings cannot be deleted on its own, but deleting the session removes both.
* **LSL:** type `LSL` is an XDF file of LabRecorder with several streams (EEG, markers, smartwatch). It comes from the LSL folder or
  from an upload and lies under `recordings/lsl/<study>/<session>/`. `metadata` is filled by the app (`services/signals/xdf.py`): per stream
  name, type, channels, rate, sample count, first and last timestamp, clock offsets, marker values (at most 20 000 per stream) and
  `trigger_check`, the comparison with the markers of the session (`services/signals/lsl_import.py`).
* **CSV, BDF and EDF:** an upload of type EEG, HEART_RATE or LSL with one of these endings is translated into an XDF copy in the
  analysis cache (`services/signals/signal_files.py`); `metadata` then looks like that of an XDF file plus `source: csv|bdf|edf`.
  The uploaded file stays untouched. A table without EEG columns stays a plain file (`metadata = {"format": "csv"}`). Rows with
  empty metadata are read when an evaluation first needs them. `trigger_check` comes from the trigger analysis here, because the
  file has no LSL clock.

### Documents and pictures

```mermaid
erDiagram
    Session ||--o{ DocumentConfirmation : "CASCADE"
    User |o--o{ DocumentConfirmation : "confirmed_by (SET_NULL)"

    DocumentConfirmation {
        int component_id "component in the session snapshot"
        string component_name "copied"
        string document_name "copied (file name)"
        datetime confirmed_at "first confirmation"
        bool by_subject "own account or subject mode"
    }
```

* Component type `DOCUMENT`: `parameter = {media_asset_id, caption, require_confirm, confirm_text}`; the file is a `MediaAsset` of
  type DOCUMENT. With `require_confirm` the runner asks "I have read it" and saves a `DocumentConfirmation`;
  `unique(session, component_id, repeat)`, repeating it keeps the first time.
* Component type `MEDIA`: one file `{media_asset_id, caption, min_seconds, require_complete, autoplay}` or several pictures
  `{media_asset_ids (order), caption, layout grid|slideshow, auto_advance_seconds, require_all_viewed}` (at most 50). Snapshots of
  older sessions may say `GALLERY`; the blueprint sends them as `MEDIA`.
* A media file that a component uses or any session shows, complete or not, cannot be deleted. Lists of pictures are checked in
  Python because SQLite has no JSON "contains".

## Metadata (generic forms)

```mermaid
erDiagram
    MetaDataGroup ||--o{ MetaDataGroupDefinition : "questions, ordered"
    MetaDataDefinition ||--o{ MetaDataGroupDefinition : "unique per group"
    MetaDataGroup ||--o{ MetaDataGroupInstance : "PROTECT"
    MetaDataGroupInstance ||--o{ MetaDataValue : "CASCADE"
    Component |o--o{ MetaDataGroupInstance : "number stays (DO_NOTHING)"
    MetaDataDefinition ||--o{ MetaDataValue : "PROTECT"
    MetaDataGroupCategory |o--o{ MetaDataGroup : ""
    MetaDataGroupCategory ||--o{ EntityMetaDataRegistry : "allowed for table"

    MetaDataGroupInstance {
        fk content_type "table of the parent row"
        int object_id "parent row"
        string creation_source
        fk component "runner answers: the form component"
        int repeat "0 = first time in the appointment"
    }
    MetaDataGroupDefinition {
        bool is_required "per form"
        json condition "asked only after this answer; null = always"
    }
    MetaDataDefinition {
        string expected_data_type "STRING INTEGER FLOAT BOOLEAN JSON SCALE CHOICE MULTI_CHOICE RANKING DATE DATETIME"
        float min_value "SCALE: lower end, MULTI_CHOICE: at least ticked"
        float max_value "SCALE: upper end, MULTI_CHOICE: at most ticked"
        int max_length
        json choices "CHOICE / MULTI_CHOICE / RANKING options"
        string scale_min_label
        string scale_max_label
    }
    EntityMetaDataRegistry {
        fk target_table "ContentType of MANUAL_METADATA_TABLES"
        fk allowed_category "MetaDataGroupCategory"
        bool is_active
        bool is_required "every row needs a form of this category"
    }
```

* A form instance hangs on any row through `content_type` + `object_id` (no database foreign key). The API checks that the table
  belongs to the app, that the row exists and, for forms added by hand, that the registry allows the form's category for that
  table. By hand a form is added once per row. It holds only answers to its own questions and stays with its row. Signals delete the
  instances with their row; `cleanup_orphans` reports leftovers.
* Answers of a session are stored once per place (`component` + `repeat`, constraint `unique_answers_per_place`), so the same form can be
  used twice in one appointment. Migration 0010 merges doubled rows of older databases; an answer that contradicts stays as additional
  data of the session.
* Device metadata is linked twice on purpose: the direct 1:1 field says which *role* it has (`hardware_specs` or `default_settings`),
  the generic link makes it findable like any other form. `cleanup_orphans` reports rows where both links disagree.
* `MetaDataGroupDefinition.condition` is `{question: <definition id>, values: [...]}` (choices, yes/no as `"true"` / `"false"`) or
  `{question, min, max}` (scale, numbers). `services/forms/conditions.py` decides which questions are asked. A question that is not
  asked is not required and its answer is not stored.
* Required is decided per form (`is_required`, default yes); limits per question (`min_value` and `max_value` for numbers,
  `max_length` for text) are checked by the API for every answer. An empty answer is stored as "no row".
* Values are stored as text (`MetaDataValue.value`). How each question type is stored and exported:

  | Type | Settings | Stored | Export |
  |---|---|---|---|
  | `STRING`, `INTEGER`, `FLOAT`, `BOOLEAN`, `JSON` | limits | the value, `true` / `false` | one column |
  | `SCALE` | `min_value` to `max_value` (default 1 to 5), end labels | whole number | one column |
  | `CHOICE` | `choices` | one of them | one column |
  | `MULTI_CHOICE` | `choices`, `exclusive_choices` (stand alone), at least `min_value`, at most `max_value` ticked | JSON list in the order of the options | one column per option, 1/0 |
  | `RANKING` | `choices` | JSON list of all options in rank order | one column per option with its rank |
  | `DATE`, `DATETIME` | | `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM` in local time | one column |

* Two or more SCALE questions in a row with the same range and labels are shown as one matrix; the form component's
  `scale_matrix: false` switches this off.
* A METADATA_FORM component references its form in its JSON parameters; a form used by a component cannot be deleted.
* A question can be deleted as long as nobody answered it and no running session shows it. A finished session may still hold a
  deleted question: the runner leaves it out, and an answer from a page that was already open is refused by name while the others are stored.
  A form that nobody filled in goes the same way: the runner leaves its block out, and the page counts as done without it.
* Only tables with a screen for forms added by hand are offered in the registry (`MANUAL_METADATA_TABLES`: location, session, event,
  playlist, stimulus, trigger group, manufacturer, frequency band, EEG channel and subject).
* **Required forms** (`EntityMetaDataRegistry.is_required`): rows of the table without any form of that category are marked with a
  warning triangle and can be filtered.
* **Forms of subjects** are only readable with the right *subjects*, answers and device setups of sessions only with *sessions*
  (`PRIVATE_FORM_TABLES` in `permissions.py`). Forms of subjects are changed with *subjects: edit*; the subject account sees them read only in *My data*.

## Markers and presentation

* `TriggerDefinition` is unique per (name, value). Inside one trigger group (`TriggerGroupDefinition`) every value is unique, because
  the recording only sees the value. Keys (`TriggerHotkeyMapping`) must use triggers of their own group. `TriggerPair` names a start
  and an end marker that belong together.
* A stimulus can have its own `trigger_code`, sent instead of the generic start value.
* A trigger group can store default roles (`default_roles`: start, end, transition and pause), which the presentation
  preselects; the roles of a run are still chosen and frozen per run.
* `PresentationRun` (optionally linked to a session) stores the settings snapshot; `TriggerEvent` is its log, `unique(run, sequence)`.
  Both are deleted with the session.
* `TriggerEvent.lsl_time`: LSL timestamp of the marker the engine pushed (`pylsl.local_clock()`, the clock LabRecorder stores for the
  marker stream). Empty without LSL.

## Biosignals (without LSL)

```mermaid
erDiagram
    Session ||--o{ BiosignalStream : "CASCADE"
    Modality ||--o{ BiosignalStream : "PROTECT"
    DeviceInstance |o--o{ BiosignalStream : "SET_NULL"
    BiosignalStream ||--o{ BiosignalSample : "CASCADE"

    Modality {
        string name
        string identifier "HR, EDA, RESP ..."
        string unit
    }
    BiosignalStream {
        string unit "copied from the modality"
        string source
        string clock_reference "LAPTOP"
        datetime started_at
        datetime ended_at
    }
    BiosignalSample {
        datetime timestamp "laptop time of arrival"
        float value
        float device_timestamp "optional"
    }
```

* The browser stamps every live value with the laptop clock when it arrives, and the presentation stamps its markers
  (`TriggerEvent.client_time`) with the same clock (`services/signals/biosignal.py`).
* A modality with recordings cannot be deleted. Samples skip the metadata delete signal, so large recordings are deleted in bulk.

## Add-ons and the analysis builder

* Component type `ADDON`: one HTML file with its parameters (`services/addons/addons.py`). Its results form is an ordinary
  `MetaDataGroup` "Add-on: <name>" with one question per output plus "Completed at" (`_completed_at`) and "Duration (s)"
  (`_duration_s`), in German "Abgeschlossen um" and "Dauer (s)"; the page counts as complete once `_completed_at` is set
  (with `require_complete`). The snapshot contains the whole parameters, so a session keeps the code it ran with. Its markers
  are a `PresentationRun` "Add-on: <name>".
* `AnalysisRecipe.steps` is a saved analysis, the table of an evaluation with an add-on included (`data.tables`, `run`: when, add-on,
  version, checksum, libraries, failed recordings). `pictures` holds pictures and charts per block
  (`{step id: [{label, name, src | chart}]}`, at most 300 and 12 MB); lists leave the field out.
* `AnalysisAddon.kind` is `source`, `step` or `recording`; the manifest of a Python add-on carries `language: "python"` and `libraries`.

## Questionnaire for at home

`Session.take_home` (JSON; empty = never used) is the only stored state:
`{key, created_at, last_made_at, created_by, files, answered_at, imported_at, imported_by, home_answers, made_for}`.

* `key`: 32 random hex characters, made with the first file of a session and written into every file for it. An answer file or answer
  code must carry the key of the session it names. Kept in the database and not derived from `SECRET_KEY`: a restored backup still
  accepts the answers that are on their way. Never returned by the API (`public_state()`).
* `created_at`: when the first file was made (waiting counts from here); `last_made_at`, `created_by`, `files`: when and by whom the
  last one was made, how many were made.
* `answered_at`: when the subject saved the answer (the clock of their computer); `imported_*`: when and by whom it was read.
* `home_answers`: a 16-character SHA-256 fingerprint per answer. In the export an answer counts as from home (`source` = `home`) while
  it still has that fingerprint.
* `made_for`: number of the subject the files were made for (older rows get it when the session goes to another subject). While it is
  not the subject of the session, an answer from these files is refused, and the next file gets a new key.
* *Reset* empties the field: answers of files made before would belong to content that was replaced.

The answers are stored exactly like answers of the runner. Nothing else is stored, no copy of the file and none of the answer file.

## Accounts and rights

```mermaid
erDiagram
    User ||--|| UserProfile : "CASCADE"
    UserProfile }o--o{ Role : "roles"
    User |o--o{ AuditBaseModel : "created_by / changed_by (SET_NULL)"
    User |o--o| SubjectProfile : "user (subject account)"
    User ||--o{ EventStaffAssignment : "study staff"
    EventRole ||--o{ EventStaffAssignment : "role"
    EventGroup |o--o{ EventStaffAssignment : "only this group (optional)"
    User |o--o{ AuditLogEntry : "user (SET_NULL)"
    User |o--o{ MailLogEntry : "recipient / triggered_by (SET_NULL)"
    User |o--o{ SystemSettings : "changed_by (SET_NULL)"

    Role {
        string name
        string key "admin, study_lead, experimenter, analyst"
        bool is_admin "may do everything"
        json permissions "{area: none|view|edit|delete}"
        bool require_two_factor
        string login_place "anywhere|lab|computer"
    }
    UserProfile {
        bool must_change_password
        string language
        string kiosk_pin "hashed"
        int failed_logins
        datetime locked_until
        json tutorial "tours done, welcome seen, practice study"
        string totp_secret "second factor, empty = off"
        json recovery_codes "hashed"
        string external_id "identifier of the university sign-in"
        bool technical "account behind all invitations"
    }
    Session ||--o| Invitation : "CASCADE"
    Invitation {
        string code "10 characters"
        datetime valid_until
        datetime first_used_at
    }
    Event ||--o{ Enrolment : "CASCADE"
    EventGroup |o--o{ Enrolment : "SET_NULL"
    Enrolment {
        string code "10 characters, QR code of the self-registration"
        datetime valid_until
        json fields "details asked for: firstname, lastname, birthday, gender"
        string consent_text "never changed after creation"
        int last_number
    }
    Enrolment ||--o{ Registration : "CASCADE"
    SubjectProfile |o--o{ Registration : "CASCADE"
    Session |o--o{ Registration : "SET_NULL"
    Registration {
        int number "shown on the phone and in the list"
        string token_hash "secret of the phone, hashed"
        string state "waiting|accepted"
        string firstname "only while waiting"
        datetime consented_at
        datetime accepted_at
    }
    EventRole {
        string name
        json permissions "{studies|sessions: level} in this study"
    }
    AuditLogEntry {
        datetime created_at
        string username "copied"
        string action
        string target_type
        string target_label "copied"
        json details
    }
    SystemSettings {
        bool categories_required
        int idle_logout_minutes "5-480"
        int max_failed_logins "3-20"
        int lock_minutes "1-1440"
        bool logout_on_close "off: a login lasts 12 hours"
        int audit_retention_days "0 or 30-3650"
        int mail_retention_days "0 or 30-3650"
        int trash_retention_days "0 or 30-3650"
        date trash_counts_from "no file in the trash counts as older"
        datetime last_cleanup_at
        bool auto_backup
        int auto_backup_days "1-30"
        int auto_backup_keep "1-100"
        bool auto_backup_media
        json lab_networks "192.168.1.0/24, empty = every private network"
        bool participant_entrance "port 8002"
        string entrance_address "noted by the computer that opens it"
        string invitation_address "chosen by hand"
        int password_min_length "and the other password rules"
        json display_defaults "standard of the lab"
        bool bands_from_masterdata
        json hidden_modules "parts of the app the lab hides"
    }
```

* Django's `User` keeps user name, password, active flag and last login; `UserProfile` the app data. The areas and rules of the rights:
  [design notes, section 3](DESIGN.md#3-rights).
* Study roles: `EventRole.permissions` gives levels for one study; every account in `EventStaffAssignment` gets them for objects of
  that study, or of one group when `event_group` is set. `scope_of()` in `permissions.py` finds the study and group of an object.
* `created_by` / `changed_by` of every `AuditBaseModel` are filled from the logged-in user of the request (`eeg_api/audit.py`).
* `AuditLogEntry` and `MailLogEntry` copy names and labels, so entries stay readable after renames or deletions. The text of a mail is
  kept so it can be downloaded as `.eml` later.
* `SystemSettings`: exactly one row (`SystemSettings.load()`). `public()` is part of `auth/me`. *Kategorien Pflicht*:
  `CategoryRequiredMixin` (`views/base.py`) refuses new rows without a category in every table that has one, except Recording and
  MediaAsset; updates only when they send the category field.
* The login session of Django holds `kiosk_session` and `kiosk_scope` (subject mode: this session, these pages), `view_as_role` and `invitation`.

## Further tables

* Categories: every kind of template has its own table with name and description (`EventCategory`, `PageGroupCategory`, `PageCategory`,
  `ComponentCategory`, `StimulusCategory`, `PlaylistCategory`, `TriggerGroupCategory`, `MetaDataCategory`, `LocationCategory`,
  `DeviceModelCategory`, `ManufacturerCategory`, `MediaAssetCategory`, `SubjectProfileInfoCategory`).
* `EventGallery`: pictures on the page of a study. `PlaylistStimulus`: the stimuli of a playlist in their order. `FrequencyBand`: the
  bands of the lab. `SubjectProfileInfo`: free notes on a subject. `LabGuide`: guides the lab wrote itself.

## Deleting

Every endpoint has `GET <resource>/<id>/delete-preview/` (`services/studies/deletion.py`); the delete dialog shows it before every
delete. There is no archiving; `DeviceModel.is_active` only hides a model from selection lists.

## Migrations

`0001_initial.py` creates all tables, `0002_standard_data.py` the standard roles, component types and biosignal types; everything after
is an ordinary change. Never edit a migration that was released: databases and backups of the labs depend on them. A data migration
uses the historical models (`apps.get_model`). Run `manage.py makemigrations --check` before every commit that touches models, and test
with SQLite and PostgreSQL when it does more than add a field.

## Lists and pagination

Every list endpoint returns a plain JSON array. With `?page=<n>` and/or `?page_size=<n>` (at most 1000) it returns
`{count, next, previous, results}` instead (`eeg_api/pagination.py`).
