# Design note: multi-biomarker recording and synchronisation

Status (iteration 8): steps 1, 3 and 4 are implemented, step 2 partly.
* Step 1: the engine pushes every trigger into the LSL marker stream `EEGFramework-Markers`
  (`engine/lsl_support.py`); its LSL time is stored with the trigger (`TriggerEvent.lsl_time`) and in the CSV log.
* Step 3: `PresentationRun` / `TriggerEvent`.
* Step 4: smartwatch bridge (`engine/sources/smartwatch.py`, `/ws/biomarker`, clock offset by ping/pong) and
  Unicorn via its LSL app; LabRecorder is remote-controlled by the engine and writes one XDF file, which the
  backend imports and checks against the triggers (`services/xdf.py`, `services/lsl_import.py`).
* New devices: adapter interface `engine/sources/base.py`, guide `docs/biomarker-adapter.md`.
* Step 2: one `Recording` table with `recording_type` (now also `LSL`) and `metadata`; a generic channel model
  is still open.
Without LSL, live values (heart rate) are still stored per session with the laptop clock (`BiosignalStream` /
`BiosignalSample`, see datamodel.md). The text below is the original proposal. Goal: keep the framework open for any biosignal
(EEG, ECG/heart rate, PPG, EDA, respiration, eye tracking, fNIRS, motion, …) and record them
on **one common time base** together with the stimulus markers.

## 1. Where the framework is today

| Aspect | Current state | Limitation |
|---|---|---|
| Recording types | One `Recording` table with `recording_type` (EEG, HEART_RATE, GENERIC) | A new modality is a new choice value; no modality master data / units yet |
| Channels | `EEGChannel` + `DeviceModel.is_eeg` | Channel concept only exists for EEG; no unit or modality |
| Markers | UDP datagram to one receiver (e.g. Unicorn Recorder) + engine CSV log | Only the receiving recorder gets the markers; other devices have their own clocks |
| Live data | Heart-rate WebSocket hub (proof of concept) | Display only, not stored, browser clock |
| Session link | Presentation runs and their trigger log are saved with the session | The engine CSV is linked by `run_id` only |

The hard problem is not storage but **time**: every device timestamps with its own clock.
Without a shared reference, aligning an EEG file, a smartwatch export and the marker log
needs manual work and is error prone.

## 2. Proposal: Lab Streaming Layer (LSL) as the synchronisation backbone

[LSL](https://labstreaminglayer.org) is the de-facto standard for this in research labs. Devices
publish streams on the local network; LSL measures the clock offset between computers continuously;
the **LabRecorder** writes all streams (incl. markers) into one **XDF** file with aligned timestamps.
g.tec Unicorn, many EEG/fNIRS/eye-tracking systems and apps for wearables offer LSL outputs.

### Step 1: LSL marker stream in the engine (small, low risk)
* Engine creates one `StreamOutlet` (`type='Markers'`, irregular rate, `string` channel,
  name e.g. `EEGFramework-Markers`) at start-up.
* Every trigger is pushed with `pylsl.local_clock()` **in addition to** the existing UDP datagram.
  The CSV log gets an extra column `lsl_time`.
* Nothing changes for existing setups; LSL-capable recorders simply see an additional stream.
* New dependency: `pylsl` in `engine/requirements.txt`; feature flag `TRIGGER_LSL=1`.

### Step 2: Generic recording model (bigger migration)
Replace the three recording models with one:

```
Modality          (master data)   name: EEG, ECG, PPG/HR, EDA, EYE, MOTION, OTHER
Channel           (master data)   name, modality, unit            (generalises EEGChannel)
DeviceModel       + modality, + channels via DeviceModelChannel
Recording         session, order (slot), modality, device_instance, trigger_group,
                  file, file_format (CSV, XDF, EDF/BDF, FIF, …), sampling_rate_hz,
                  clock_reference (device / LSL / NTP), description, category (for documents)
```
* Data migration copies existing rows (EEG → modality EEG, heart rate → HR, generic → category).
* The old endpoints stay as thin aliases for one release so the frontend can move over step by step.
* The upload component then only asks for the modality; slots keep working as today.

### Step 3: Session-linked marker log
* New table `TriggerEvent`: session, trigger value, description, client time, engine wall/monotonic
  time, LSL time, delivery status.
* The presentation view gets a session selector (or is opened from the runner); the engine writes
  confirmed triggers to the backend (or the backend imports the engine CSV after the run).
* Reports can then show the full marker list next to the recordings, and export an
  `events.tsv` for **BIDS** (EEG-BIDS / physio) directly.

### Step 4: Live wearables via LSL
* Replace the custom heart-rate WebSocket by an LSL inlet (or a small bridge that publishes the watch
  data as an LSL stream), so live data is also recorded in the XDF file and shown in the UI.

## 3. Validation
* Photodiode on the presentation screen recorded as an analogue/auxiliary channel → measures the true
  display-to-marker latency per setup; store the measured offset as device metadata.
* Engine round-trip and UDP send times are already logged; LSL adds measured clock offsets per stream.

## 4. Open questions
* Which devices will be used first besides the Unicorn (watch models, eye tracker)? Do they have LSL apps?
* Should XDF files be parsed on upload (stream list, duration, sampling rate) to fill metadata automatically?
* Is BIDS export a requirement for publishing the study data?
