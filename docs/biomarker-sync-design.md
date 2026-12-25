# How devices share one time

Every device stamps its values with its own clock. Without a common reference, an EEG file, the export of a watch and the log of
the markers have to be aligned by hand, which takes long and goes wrong easily. This note explains how the EEG Framework solves
that and what is still open. How to connect a device: [biomarker-adapter.md](biomarker-adapter.md) (German).

## Two ways

| Way | Common clock | Accuracy | Good for |
|---|---|---|---|
| Without LSL | the clock of the laptop | as good as the transmission, some tens of milliseconds with Bluetooth | slow signals beside the EEG, e.g. pulse |
| With LSL | the LSL clock, one XDF file for everything | milliseconds | several devices, fast signals, ERPs |

[LSL](https://labstreaminglayer.org) (Lab Streaming Layer) is the common standard for this in research labs. Devices publish
their data as streams in the local network. LSL measures the offset between the clocks all the time, and LabRecorder writes all
streams with aligned times into one XDF file. The Unicorn, many EEG, fNIRS and eye-tracking systems and apps for wearables offer
LSL.

## How it is built

* **Markers:** The engine sends every marker by UDP to the recording program and into the LSL stream `EEGFramework-Markers`
  (`engine/lsl_support.py`). The LSL time is stored with the marker (`TriggerEvent.lsl_time`) and in the CSV log. `TRIGGER_LSL=0`
  switches the stream off.
* **Watches:** The smartwatch bridge (`engine/sources/smartwatch.py`, `/ws/biomarker`) measures the offset of the watch with
  ping and pong and publishes its values as an LSL stream.
* **EEG:** The Unicorn sends through its own LSL app. The engine reads that stream for the live view.
* **Recording:** The engine starts, stops and names the recording in LabRecorder. The backend imports the XDF file and compares its
  markers with those of the session (`services/signals/xdf.py`, `services/signals/lsl_import.py`).
* **Without LSL:** Live values are stored per session with the clock of the laptop (`BiosignalStream`, `BiosignalSample`, see
  [ai/datamodel.md](ai/datamodel.md)). The report shows them on one time axis with the markers.
* **New devices:** Every device is a source of its own in `engine/sources/`, with one common interface (`base.py`).

## Checking the accuracy

* The presentation can show a photodiode square. Recorded as an additional channel, it measures the real delay between the picture
  on the screen and the marker in your setup.
* The engine logs the time to the engine and back for every marker. LSL adds the measured clock offset per stream.

## Still open

* All recordings are in one table (`Recording`) with a type and free details. A common model for the channels of every kind of
  signal does not exist yet, only for EEG.
* No device besides the Unicorn, watches and chest straps has been tried in the lab.
