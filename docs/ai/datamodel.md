# Data model

> **Context for AI assistants.** This file describes every table, how the tables relate and what happens when something
> is deleted. An AI needs it before it changes models, migrations or queries. It is not meant to be read from start to
> end.

The backend app `eeg_api` keeps everything in one database, SQLite on a single computer or PostgreSQL on a shared
server. The diagrams are Mermaid. GitHub draws them, and so does VS Code with a Mermaid extension.

## The three kinds of data

| Kind | What | Rule |
|---|---|---|
| **Skeleton** | Event (study), EventGroup (study arm), EventGroupPageGroup (phase), SubjectProfile | Linked with `PROTECT`. Something that sessions point to cannot be deleted; the delete dialog says why. No copies needed. |
| **Templates (content)** | PageGroup, Page, Component, MetaDataGroup/-Definition (forms), DeviceModel, phase device configurations, Location, TriggerGroup, Playlist, Stimulus | Freely editable. Facts copy what they need when they are created (snapshot), afterwards a template can be changed or deleted (`SET_NULL`). |
| **Facts (research data)** | Session, answers (MetaDataValue of a session), Recording, DeviceInstance (device setup), PresentationRun + TriggerEvent, DocumentConfirmation | Never deleted by accident: deleting them is "high severity" in the delete dialog; a session needs the subject identifier typed in. Recording files go to `media/_trash/`. |

Snapshots:

* `Session.snapshot`: pages, components (incl. text), questionnaire fields (incl. required flag and
  input limits), form description, the file of a MEDIA/DOCUMENT component (`media`) or the images of a MEDIA
  component with several (`gallery`; name, type, URL, alt text - the files stay in the media library), location name at
  launch (taken again on *Reset*). The runner and the report use it, so editing a page later does not change
  how an existing session looks.
* `DeviceInstance.device_snapshot`: device name, manufacturer, channels, expected channels at setup.
* `PresentationRun.settings` / `playlist_name`: playlist, roles and stimuli of a run (already before).

Every snapshot has a `schema_version` (currently 1), so a later format change can still read old rows.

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

* A **phase** is one page group inside one group (`EventGroupPageGroup`). Its `order` is the sequence
  of the appointments; for crossover designs group A can run Emotion -> Neutral and group B the reverse.
* A **session** is one subject going through one phase: `unique(subject, phase)`. Event, group and page
  group are derived from the phase (properties), so they can never contradict each other.
  Repeated measurements of the same content: add the page group twice as two phases (e.g. a copy
  "Questionnaire T2"); the phase order says which is first.
* Notes (`Session.notes`) and hand-added forms (registry table "session") document a session; a
  *Reset* keeps both and only deletes the questionnaire answers given in the runner.
* The runner resumes at the first page with a missing required answer, upload or (with
  "all devices required") device setup; a session without any saved data starts at page 1.
* A group can only use page groups of its study (`EventPageGroup`). Removing a page group from the
  study removes it from the groups too; phases with sessions are protected.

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

* Settings are copied downwards: `DeviceModel.default_settings` -> phase configuration
  (`metadata_instance`) -> device setup (`metadata_overwrite_instance`, edited values).
* A setup's device model is always the one of its phase configuration, and the configuration must
  belong to the session's phase (checked by the API).
* A session can have several setups for the same planned device (e.g. re-gelled); every recording
  points to the setup it was made with.
* The order of a device model's channels is their position in the device data (1 = first data
  column); setups show it and their snapshot keeps the channels in that order.
* A DEVICE_SETUP component sets up the planned devices of the phase without an upload; uploads on
  later pages reuse these setups.
* Renaming an EEG channel also renames it in the planned configurations (`expected_channels`), not in
  the facts (`final_channels`, `device_snapshot`).

## End of a session and planned presentations (migration 0006)

* `Session.finished_at` is set once, when somebody finishes the last page (`POST sessions/<id>/finish/`). A session
  counts as complete when every page is complete and it holds data or was finished; so an appointment that only
  shows texts has an end too. Resetting a session clears the field.
* A PRESENTATION component keeps `{playlist, trigger_group, required, flow}` in `Component.parameter`; the snapshot of
  the session also keeps both names. Its page is complete once a `PresentationRun` for this place (see below) ended
  `COMPLETED` in the session. A run without a place (started without a plan, or from before migration 0007) counts for every
  place with its playlist. `GET sessions/<id>/presentation/` tells the page *Presentation* what to preset. A playlist or
  marker group that a component uses cannot be deleted.
* `flow` is the planned course: `{autoTransition, transitionTimeS, blackscreen, photodiode, pauseEnabled, shuffle}` or
  `null` (left open). A run stores the same names in `PresentationRun.settings`; the report compares both
  (`services/presentation_flow.py`) and lists the order of a mixed run from `settings.stimuli`.

## The same component more than once in an appointment (migration 0007)

* A component can stand on several pages of one appointment, e.g. a questionnaire before and after the task. Its **place** is
  `(component id, repeat)`: `repeat` is 0 for the first time in the order of the pages, 1 for the second and so on.
* `MetaDataGroupInstance`, `Recording`, `DocumentConfirmation` and `PresentationRun` carry `repeat` (default 0, so rows from
  before belong to the first time). The order cannot change afterwards, because the session keeps its snapshot.
* The number of the component stays in `Recording` and `MetaDataGroupInstance` when the component is deleted (no foreign key in the
  database, migration 0009). The session keeps its snapshot, so the number still names the place: answers, files and the state of
  finished sessions do not change when somebody tidies up the pages.
* The API takes `repeat` beside `component_id` (`save_metadata`, `saved_metadata`, `confirm-document`, `addon-events`,
  `recordings`, `presentation-runs`); the blueprint sends it with every component. In the file for at home and its answers the
  key is `"<id>"` or `"<id>.<repeat>"` (`place_key`).
* Report, export, import and evaluation tell the places apart by the name of the page (`snapshot_form_components`: `label`).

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

* One table for all recording types (formerly `EEGDataFile`, `HeartRateDataFile`, `GenericRecording`).
* The upload slot is the place of a RECORDING_UPLOAD component: `unique(session, component, repeat)`. Uploading into a
  used slot replaces the old recording; the old file goes to the trash after the commit.
* `RESTRICT` on the device setup: a setup with recordings cannot be deleted on its own, but deleting
  the session removes both.
* **LSL / XDF (iteration 8):** type `LSL` is a LabRecorder file with several streams (EEG, markers, smartwatch).
  It comes from the LSL folder (`POST lsl/import/`, no slot; the original moves to `lsl_recordings/imported/`)
  or from a normal upload of an `.xdf` file. `metadata` is filled by the app (`services/xdf.py`, own reader
  without extra packages): per stream name, type, channels, rate, sample count, first/last timestamp, clock
  offsets, marker values (string streams, max. 2000) and `trigger_check` (`services/lsl_import.py`): every
  trigger of the session with an `lsl_time` inside the recording must appear in the marker stream with the
  same value within 1 ms. `POST recordings/<id>/xdf/` reads the file again. Path:
  `recordings/lsl/<study>/<file>`.
* **CSV, BDF and EDF:** an upload of type EEG, HEART_RATE or LSL with one of these endings is translated into an XDF file in
  the analysis cache (`services/signal_files.py`, folder `signals`, at most 4 GB); `metadata` then looks like that of an XDF file
  plus `source: csv|bdf|edf`. Everything below works on this copy (`signal_path`), the uploaded file stays untouched. A table
  without EEG columns stays a plain file (`metadata = {"format": "csv"}`). Old rows with empty metadata are read when an
  evaluation first needs them. `trigger_check` comes from the trigger analysis here, because the file has no LSL clock.
* **Content viewer (iteration 9):** `GET recordings/<id>/xdf-stream/?stream=<id>&channels=0,1&buckets=600&markers=<id>`
  (`services/xdf_data.py`) reads the samples of one numeric stream in one pass and returns min/max/mean per time
  bucket (max. 8 channels, max. 2000 buckets; streams with more than 200 000 samples are thinned out, `stride`),
  the markers with the text of the presentation log (match on `TriggerEvent.lsl_time` ±1 ms) and the mean of every
  channel per segment between two markers. `&download=1` returns the segment means as CSV. Nothing is stored.
* **Band power (iteration 13):** `GET recordings/<id>/xdf-bands/?stream=<id>&channels=0,1&markers=<id>&window=1|2|4`
  (`services/eeg_bands.py`, numpy) reads every sample of the chosen channels (no thinning; at most 3 000 000
  samples) and returns per segment between two markers and for the whole recording the band power of delta
  (1-4 Hz), theta (4-8), alpha (8-13), beta (13-30) and gamma (30-45): `absolute` (area under the Welch spectrum,
  Hann window, half overlap, mean removed per window; µV² for EEG streams) and `relative` (share of 1-45 Hz), plus
  `samples` and `windows` (0 = segment shorter than one window: no value). Without channels: the EEG channels (not
  Acc/Gyr/Battery/Counter/Validation, max. 8). Needs a regular rate of at least 90 Hz. `&download=1` → CSV (one row
  per segment and channel, `abs_<band>`, `rel_<band>`). Error codes: `NUMPY_MISSING`, `SRATE`, `TOO_LONG`, `WINDOW`,
  `MARKERS`, `FORMAT`.
* **Analysis cache (iteration 13):** `services/analysis_cache.py` keeps band power and the segment means of the study
  evaluation as JSON files in `settings.ANALYSIS_CACHE_DIR` (default `cache/analysis/<kind>/` next to `media/`;
  environment `EEG_ANALYSIS_CACHE_DIR`, `off` = no cache). Key = file path, size, modification time and the
  parameters (stream, channels, markers, window, presentation log, version), so a replaced file or new log entries
  give a new entry. At most 500 entries per kind; entries unused for 90 days are removed. Not in the database, not in
  backups; deleting the folder is always safe.

### Documents and galleries (iteration 9)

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

* Component type `DOCUMENT`: `parameter = {media_asset_id, caption, require_confirm, confirm_text}`; the file is a
  `MediaAsset` of type DOCUMENT. With `require_confirm` the runner asks "I have read it" and saves a
  `DocumentConfirmation` (`POST sessions/<id>/confirm-document/ {component_id}`, also allowed for subject
  accounts on their released sessions); `unique(session, component_id, repeat)`, repeating it keeps the first time.
  The confirmation survives *Reset* (documentation, like recordings). Report: `documents`; export column
  `documents_confirmed`.
* Component type `MEDIA`: one file `{media_asset_id, caption, min_seconds, require_complete, autoplay}` or several images
  `{media_asset_ids (order), caption, layout grid|slideshow, auto_advance_seconds, require_all_viewed}` (at most 50).
  The former type `GALLERY` became `MEDIA` (migration 0008); snapshots from before still say `GALLERY`, the blueprint
  sends them as `MEDIA`.
* A media file used by a MEDIA or DOCUMENT component cannot be deleted (delete preview lists the
  components; lists of images are checked in Python because SQLite has no JSON "contains").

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
        bool is_required "iteration 14: every row needs a form of this category"
    }
```

* A form instance hangs on any row through `content_type` + `object_id` (no database foreign key).
  The API checks that the table belongs to the app, that the row exists and, for manually added forms,
  that the registry allows the form's category for that table. Signals delete the instances with
  their row; `cleanup_orphans` reports leftovers.
* Device metadata is linked twice on purpose: the direct 1:1 field says which *role* it has
  (`hardware_specs` vs `default_settings`), the generic link makes it findable like any other form.
  `cleanup_orphans` reports rows where both links disagree.
* Runner answers are stored per place (`MetaDataGroupInstance.component` + `repeat`), so the same form
  can be used twice in one phase (e.g. before and after a task); the report and the export add the name of
  the component or of the page.
* `MetaDataGroupDefinition.condition` is `{question: <definition id>, values: [...]}` (choices, yes/no as `"true"` /
  `"false"`) or `{question, min, max}` (scale, numbers). `services/conditions.py` decides which questions are asked;
  `utils/conditions.js` and `resources/fragebogen.html` follow the same rules. A question that is not asked is not required and
  its answer is not stored. A condition that no longer fits (question gone, option renamed) counts as no condition,
  so no data get lost.
* Required is decided per form (`MetaDataGroupDefinition.is_required`, default yes); limits per
  question (`min_value`/`max_value` for numbers, `max_length` for text) are checked by the API for
  every answer. An empty answer is stored as "no row".
* Question types: text, whole number, number, yes/no, JSON, **scale** (Likert, range from
  `min_value`/`max_value`, default 1-5, optional end labels), **single choice** (one of `choices`) and
  **ranking** (every option of `choices` exactly once; stored as a JSON list in rank order, exported as
  one column per option holding its rank). The form snapshot of a session contains the options and labels.
  In the runner, two or more SCALE questions in a row with the same range and labels are shown as one
  matrix (questions × points); the form component's `scale_matrix: false` switches this off.
* Iteration 14: **multiple choice** (any number of `choices`, optionally at least `min_value` / at most
  `max_value` ticked; stored as a JSON list in the order of the options, exported as one column per option holding
  1/0, imported the same way or as "A; B"), **date** (`YYYY-MM-DD`, also accepted as `DD.MM.YYYY`) and **date and
  time** (`YYYY-MM-DDTHH:MM`, local time; with a time zone it is converted). Search: dates compare as time
  (before/after), a multiple choice matches when the option is ticked. Evaluation: counts per option (share of
  the people who answered) and earliest/latest date.
* Only tables with a screen for hand-added forms are offered in the registry (`MANUAL_METADATA_TABLES`:
  location, session, event, playlist, stimulus, trigger group, manufacturer, frequency band, EEG channel and, since
  iteration 14, subject). All these screens use the same tools (`useManualMetadata` + `MetadataHeaderActions` +
  `MetadataModals`).
* **Required forms** (iteration 14, `EntityMetaDataRegistry.is_required`): rows of the table without any form of
  that category are listed by `metadata-instances/required-status/` (`{required, missing: {id: [names]}}`), marked
  with a warning triangle in their table and filterable (*Nur unvollständige*); sessions also show it in `sessions/status/`
  (`forms_missing`) and the history filter *Pflichtformular fehlt*.
* **Forms of subjects** (iteration 14): only readable with the right *subjects* (`PRIVATE_FORM_TABLES` in
  `permissions.py`; list, search, bulk check, has-any and the CSV hide them otherwise), changed with *subjects:
  edit*; the subject account sees them read only in *Meine Daten* (`my/data/` → `forms`).
* **CSV per table** (iteration 14): `GET metadata/table-forms/?model=<table>[&group_id=]` - one row per row of
  the table (`id`, name / pseudonym), one column per question "Form - Question"; the import kind `table-forms`
  reads it back (rows found by `id` or name, rights of the table per row, check first as every import).
* **Conditions** (iteration 14): the biosignal evaluation can summarise per answer of a question of the stimuli's
  forms (`condition_question`): the stimulus of a segment is found by the text of the presentation log
  ("Start: <name>") or its own trigger code.
* A METADATA_FORM component references its form in its JSON parameters; a form used by a component
  cannot be deleted (delete preview and API).

## Triggers and presentation

* Inside one trigger group every trigger value is unique (the recording only sees the value).
  `TriggerDefinition` is unique per (name, value). Hotkeys must use triggers of their own group.
* A stimulus can have its own `trigger_code`, sent instead of the generic start value, so the EEG
  file itself shows which condition began. The pre-flight list warns when such a code equals an end,
  transition, pause or hotkey value.
* A trigger group can store default roles (`default_roles`: start, end, transition, pause), which the
  presentation preselects; the roles of a run are still chosen and frozen per run.
* `PresentationRun` (optionally linked to a session) stores the settings snapshot; `TriggerEvent` is its
  log. Both are deleted with the session.
* `TriggerEvent.lsl_time` (iteration 8): LSL timestamp of the marker the engine pushed for this trigger
  (`pylsl.local_clock()`, the clock LabRecorder stores for the marker stream). Empty without LSL. Used by the
  sync check of LSL recordings and exported in `markers.csv`.
* Trigger analysis (`GET recordings/<id>/trigger-analysis/`, no table of its own): reads the trigger column
  of an uploaded CSV (Unicorn Recorder: `TRIG`, sample index from `CNT`, rate default 250 Hz) or the markers of a
  BDF or EDF file and pairs its
  onsets with the session's sent triggers (`engine_wall_ns`, else `client_time`). Offset and clock drift
  are fitted from the pairs; the result lists found / missing / not sent / extra triggers and the
  deviation of each from the fitted line (`?sampling_rate`, `?tolerance_ms`, `?download=1` for CSV).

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

* A recording is started in *Sessions → Heart rate* for a session; the browser stamps every live value
  with the laptop clock when it arrives and sends them in batches (`POST biosignal-streams/<id>/samples/`).
  The presentation stamps its triggers (`TriggerEvent.client_time`) with the same clock, so
  `GET biosignal-streams/<id>/data/` can return the signal and the markers on one time axis
  (seconds since the recording started). Precision: that of the device link (about 10-100 ms).
* Streams and samples are research data (delete dialog: high severity). A modality with recordings
  cannot be deleted. Samples skip the metadata delete signal, so large recordings are deleted in bulk.
* The export ZIP contains `biosignals.csv` (every sample) and `markers.csv` (all presentation log entries).

## Delete behaviour

Every endpoint has `GET <resource>/<id>/delete-preview/` (built on Django's deletion `Collector`, so it
matches a real delete). It returns what would be deleted, which links are only cut (`SET_NULL`), what
blocks the delete, the files involved, the severity and, for sessions, the phrase to type. The frontend's
central delete dialog shows it for every delete. There is no archiving any more; `DeviceModel.is_active`
only hides a model from selection lists.

## Export

`GET /api/export/sessions/` exports many sessions at once (filters: study, groups, page groups,
subject, date range, age at the session, completed only, forms). Formats: `wide` (one row per session, one column per
"Form - Question"), `subject` (one row per subject and group, all appointments side by side), `long` (one row per answer)
and `zip` (all three tables, codebook, devices, files, all recording files, biosignals.csv, markers.csv and a README), chosen with
`?layout=wide|subject|long|zip`; `?file_type=xlsx|semicolon|comma`, `?codebook=1` returns the explanation of the columns.
`?preview=1` returns only the counts. With XDF recordings the ZIP also contains `analysis/xdf_analysis.py` and
`analysis/README.txt` (source: `backend/eeg_api/analysis/`). The wide CSV has the columns `documents_confirmed` and
(iteration 27) `filled_at_home`; `answers_long.csv` names the `source` of each answer: `runner`, `manual` or `home`
(read from a questionnaire for at home - `Session.take_home.home_answers` keeps a 16-character SHA-256 fingerprint per
answer, and an answer counts as from home while it still has that fingerprint).

## Add-on components (iteration 12)

Component type `ADDON` (data migration 0028): an own building block as one HTML file, checked by
`services/addons.py` (frontend mirror: `utils/addons.js`). Parameters: `html` (≤ 300 KB), `checksum`, `manifest`
(normalized JSON block `<script type="application/json" id="eeg-addon">`: name, outputs, settings, triggers,
height), `settings` (chosen values), `media_asset_ids` (images/audio), `require_complete`, `warnings`,
`metadata_group_id`, `outputs_map`. On save the serializer creates or updates the add-on's results form
`MetaDataGroup` "Add-on: <name>" with one `MetaDataDefinition` per output (`number`→FLOAT, `integer`→INTEGER,
`text`→STRING, `boolean`→BOOLEAN, `json`→JSON) plus "Abgeschlossen um" (`_completed_at`) and "Dauer (s)"
(`_duration_s`); `outputs_map` = {output key: definition id}; `metadata_group_id` and `outputs_map` are never taken
from the request. A changed output type gets a new definition (old answers keep theirs). The snapshot contains the
whole parameters (so a session keeps the code it ran with), the form (`form`) and the media (`addon_media`).

In the runner the add-on runs in an iframe `sandbox="allow-scripts"` (opaque origin: no cookies, no API) with a
content security policy without network; the injected `eeg` object talks to the app by `postMessage`. Results go
through `sessions/<id>/save_metadata/` like form answers (`snapshot_form_components` includes ADDON); the page
counts as complete once `_completed_at` is set (with `require_complete`). Triggers are sent through the engine and
logged by `POST sessions/<id>/addon-events/` {component_id, run_id?, events, finish?}: the first call creates a
`PresentationRun` "Add-on: <name>" (settings.addon = component, name, checksum), events are `TriggerEvent`s
(idempotent by sequence), so they appear in the report, the LSL trigger check and the biosignal evaluation.

## Import (iteration 11)

`POST /api/import/<kind>/` (multipart: `file`, `mode=fill|overwrite`, `dry_run=1` by default, `event`, `group`,
`group_id`, `create_sessions`) reads a CSV or (iteration 13) an Excel workbook (`services/import_csv.py` reads the
table, `services/xlsx_reader.py` the first visible worksheet of an .xlsx without extra packages - dates as
`YYYY-MM-DD` / `YYYY-MM-DD HH:MM`, the line numbers are the Excel row numbers, `file.delimiter` = `xlsx`;
`services/imports.py` matches and saves); `GET /api/import/<kind>/template/` returns an empty template (with
`create_sessions=1` also the planned appointments without a session). `columns` and `page_group` assign foreign columns,
`failed_rows=1` returns the rows with mistakes, `POST /api/import/<kind>/undo/` takes an import back.

| kind | writes | matching |
|---|---|---|
| `subjects` | `SubjectProfile` (identifier, gender, birthday, names), `EventSubjectAssignment` | identifier (case-insensitive, also `sub-` labels) |
| `answers` | `MetaDataGroupInstance` (source `COMPONENT`, `component` = the form component of the snapshot) + `MetaDataValue`; optionally `Session` (+ snapshot) | `session_id`, or subject + phase (+ group, + study) |
| `session-forms` | `MetaDataGroupInstance` (source `MANUAL`) of one form allowed for sessions in the registry | as `answers`, also BIDS `sub-…` / `ses-…` |

Values go through `normalize_metadata_value` like the runner; empty cells are skipped (never delete). The answer
lists each row (`status` ok / unchanged / error, `target`, `changes`, `errors` / `notes` as `{code, params, text}`,
translated in the frontend under `data_import.issue.<code>`); rows with an error are skipped, the others are saved
in one transaction. Each saving import adds an audit log entry `import`.

## Questionnaire for at home (iteration 22)

`Session.take_home` (JSON, migration 0030; empty = never used) is the only stored state of the questionnaire for at
home (`services/take_home.py`): `{key, created_at, last_made_at, created_by, files, answered_at, imported_at, imported_by}`.

* `key`: 32 random hex characters, made with the first file of a session and written into every file for it. An
  answer file or answer code must carry the key of the session it names. Kept in the database (not derived from
  `SECRET_KEY`): a restored backup still accepts the answers that are on their way. Never returned by the API
  (`public_state()` for `sessions/`, the report and `take-home/overview/`).
* `created_at`: when the first file was made (waiting counts from here); `last_made_at`, `created_by`, `files`: when and by
  whom the last one was made, how many were made.
* `answered_at`: when the subject saved the answer (the clock of their computer); `imported_*`: when and by whom
  the answer was read.
* `POST sessions/<id>/reset/` empties the field: answers of files made before the reset would belong to content
  that was replaced.

The file is built from the session **snapshot** (TEXT_BLOCK and METADATA_FORM components of pages with scope ALL or
SUBJECT), so it shows what the session was launched with, like the runner. The answers are stored exactly like
answers of the runner: one `MetaDataGroupInstance` per session and form component (`form_instance`), values through
`upsert_metadata_values`. Nothing else is stored - no copy of the file, no copy of the answer file.

## Study evaluation (iteration 11)

`GET /api/analysis/study/?event=…` (right *reports: view*, filters as in the export) returns `progress` (per group:
assigned subjects x phases, cell state `missing` / `empty` / `started` / `complete` from
`session_progress.session_status`) and `questions` (per form question and group x phase: `services/stats.summarize`,
built from the long export rows); `&download=progress|questions` gives CSV. `GET /api/analysis/biosignals/?event=…
&stream_type=HeartRate&channel=0` averages one channel between the markers of every XDF file
(`xdf_data.stream_overview`), labelled with the presentation log, summarised per label x group x phase. Iteration 13:
`&measure=band&band=alpha&relative=1|0` uses the band power of one band instead (`services/eeg_bands.py`, 2 s
windows); every file goes through the analysis cache; rows carry `measure` (`mean`, `alpha_rel`, `alpha_abs` …) and
`value` (CSV columns `measure;value`), `available` lists the highest `srate` per stream type.
`GET /api/sessions/status/` returns `session_status` for every listed session (state, pages, recordings, XDF,
trigger check, device setups, channels not "good", open reading confirmations, notes) for the session list filters.

## Analysis builder: recordings for add-ons and pictures

`AnalysisAddon.kind` is `source`, `step` or `recording`; the manifest of a Python add-on carries `language: "python"` and
`libraries`. `AnalysisRecipe.pictures` (migration 0005) holds the pictures and charts of an evaluation per building block
(`{step id: [{label, name, src | chart}]}`, at most 300 and 12 MB); lists leave the field out. The table of an evaluation is
part of `steps` (`data.tables`), with `run` (when, add-on, version, checksum, libraries, failed recordings).

`GET /api/analysis/recordings/?event=…&signal=eeg|pulse|any` (right *recording_addons: view*, filters as in the export)
lists the signals of the sessions (`x<recording>-<stream>` for XDF, `b<stream>` for pulse kept in the database) with
channels, sampling rate and the marker names that occur. `GET /api/analysis/recordings/<key>/` answers with one binary
block: 4 bytes length, a JSON header (padded to 8 bytes), the times as float64, the values as float32 channel by channel.
Nothing in it names the subject. `GET /api/analysis/python/…` serves the optional Python package from `EEG_PYTHON_DIR`;
`POST /api/analysis/python/change/` (right *settings: edit*) downloads, takes a file or removes it.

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
        json tutorial "iteration 14: tours done, welcome seen, practice study"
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
        int audit_retention_days "0 or 30-3650"
        int mail_retention_days "0 or 30-3650"
        datetime last_cleanup_at
        bool auto_backup "iteration 14"
        int auto_backup_days "1-30"
        int auto_backup_keep "1-100"
        bool auto_backup_media
        json lab_networks "192.168.1.0/24, empty = every private network"
        bool participant_entrance "port 8002"
        string entrance_address "noted by the computer that opens it"
        string invitation_address "chosen by hand"
    }
```

* Django's `User` keeps user name, password, active flag and last login; `UserProfile` the app data.
* Areas: studies, sessions, reports, export, subjects, personal_data, stimuli, triggers, metadata, masterdata,
  categories, users. Per area the highest level of all roles counts; reading an area implies reading the areas
  it needs (`IMPLIED_READ` in `eeg_api/permissions.py`).
* `personal_data`: first name, last name and birthday of subjects. Without *view* the API returns them empty
  (`personal_hidden: true`); without *edit* saving a subject keeps the stored values.
* Study roles: `EventRole.permissions` gives `studies` and/or `sessions` levels; every account in
  `EventStaffAssignment` gets them **in addition** for objects of that study (or of one group when
  `event_group` is set). `scope_of()` in `permissions.py` finds the study/group of an object (event, group,
  phase, session, recordings, session forms ...). A study role also gives *view* on its areas everywhere.
  Nobody can give a study role more than they have in that study (`EventRoleSerializer`).
* Subject accounts: `SubjectProfile.user`. An account linked to a subject and without any other right may only
  use `my/data/`, `my/sessions/<id>/answers/` and the runner actions `blueprint`, `saved_metadata`,
  `save_metadata`, `confirm_document` of its own sessions with `Session.subject_entry = true`, and only the subject pages
  (scope ALL/SUBJECT). The group name is hidden (blinding).
* `created_by` / `changed_by` of every `AuditBaseModel` are filled from the logged-in user of the request
  (`eeg_api/audit.py`). Reports show `created_by` of the session as *performed by* and of each form as
  *entered by* (subject or experimenter).
* `AuditLogEntry` (`services/audit_log.py`): sensitive actions only (logins, lockouts, accounts, roles,
  subject accounts, subject mode, view as role, deletions, exports, `settings_changed`, `logs_cleaned`). User
  name and target label are copied, so entries stay readable after renames or deletions. Read only through
  `audit-log/` (area users); `audit-log/export/` returns the filtered entries as CSV.
* `SystemSettings` (iteration 9): exactly one row (`SystemSettings.load()`), edited on *Administration →
  Einstellungen* (`admin/settings/`, area users). `public()` (categories required, idle logout) is part of
  `auth/me`. Lockout rules are read at every failed login. Retention: `services/retention.py` deletes audit log
  and outbox entries older than the set number of days (and the `.eml` file of an outbox entry, only plain
  file names inside the outbox folder); `admin/retention/` (GET preview, POST apply) and
  `manage.py cleanup_logs` (run by `start.bat`). *Kategorien Pflicht*: `CategoryRequiredMixin`
  (`views/base.py`) refuses new rows without category in every table with a nullable `category` FK, except
  Recording and MediaAsset; updates only when they send the category field.
* Automatic backup (iteration 14): `manage.py backup_data --auto` (run by `start.bat`) writes
  `backups/eeg_backup_auto_<time>.zip` when `auto_backup` is on and the newest automatic backup is at least
  `auto_backup_days` old, then keeps the newest `auto_backup_keep` automatic ones (by-hand backups are never
  deleted). `admin/settings/` also returns `backups` (folder, count, last). `manage.py restore_backup` /
  `restore.bat` restores a zip and keeps the current state.
* Tours (iteration 14): `UserProfile.tutorial` = `{done: [tour ids], welcome_seen, dismissed, practice: {...ids}}`
  (`tutorial/`, part of `auth/me`). The practice study (`tutorial/practice/`, `services/practice.py`) is an `Event`
  with `is_practice = true`, created by and listed only for its account (and administrators), with its own form,
  questions, page, phase, group, two subjects `UEB-<user>-1/2`, a study role for the account and one finished
  session; deleting it removes exactly these rows.
* `MailLogEntry` (`services/notifications.py`): every notification (account created, questionnaire released,
  password reset, test) with recipient address, subject, text and status (`saved` / `sent` / `printed` /
  `disabled` / `no_address` / `failed`). Where mails go is a setting (`EEG_EMAIL_MODE`), not data; the text is
  kept so a mail can be downloaded as `.eml` later. Passwords are never part of a mail.
* Subject mode: the Django session stores `kiosk_session`; while set, only the runner endpoints of that
  session are allowed. *View as role*: `view_as_role` in the Django session (administrators only); while set
  the administrator has exactly the rights of that role.

## Lists and pagination

Every list endpoint returns a plain JSON array as before. With `?page=<n>` and/or `?page_size=<n>`
(max 1000) it returns `{count, next, previous, results}` instead (`eeg_api/pagination.py`).
