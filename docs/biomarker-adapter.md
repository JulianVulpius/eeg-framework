# Connecting a new device

This guide is for every device that delivers values over time: skin conductance, breathing, eye tracking, pulse oximeter, fNIRS,
movement and others. At the end the device appears on the page **Devices & recording**, shows its values live and lands **in the
same file** as EEG and markers, with one common time.

The g.tec Unicorn, smartwatches and chest straps are already built in. You do not need this guide for them.

**Your device already sends over LSL?** Then you do not need it either. Open *Devices & recording* and there the window *Devices*.
Under *Visible streams* **Watch live** shows the signal, and LabRecorder records it without any further steps.

## 0. Do you need LSL at all?

* **Without LSL (simple).** The Unicorn Recorder records the EEG, and the *presentation* sends the markers straight to it. You record
  every slow signal (pulse, skin conductance, breathing, temperature) on the page **Devices & recording**. Every value gets the time
  of the laptop there. The markers follow this clock, too, so the report shows both on one time axis. It is as exact as the
  transmission, with Bluetooth that means some tens of milliseconds.
* **With LSL (everything in one file).** You need this when two devices have to match to the millisecond or when a fast signal should
  go into one XDF file with the EEG. The sections from 1 on are about this.

**Sending a signal without LSL.** You do not have to change the program for this. The device, a phone or a small program opens
`ws://<laptop>:8001/ws/heartrate` and sends one line of JSON for every value:

```json
{"kind": "EDA", "value": 3.21, "timestamp": 1765000000.25}
```

* `kind` is the short form of a type from *Administration → Lab lists → Biosignal types*. Name and unit are there. If the type is
  missing, the page shows the short form and says what you have to create. Without `kind` or with `{"bpm": 72}` it is the pulse.
* `timestamp` is voluntary. It is the time on the clock of the device and is saved along.
* Send with only one device per type. With two the page warns, and the values cannot be separated later.

Example in Python (`pip install websockets`):

```python
import asyncio, json, time, websockets

async def main():
    async with websockets.connect("ws://localhost:8001/ws/heartrate") as hub:
        while True:
            await hub.send(json.dumps({"kind": "EDA", "value": read_sensor(), "timestamp": time.time()}))
            await asyncio.sleep(0.25)

asyncio.run(main())
```

The signal then appears on the page. The signal you chose there is the one that is recorded. The source *Smartwatch* may run next to
it. It takes only values into its own stream whose `kind` matches its *LSL type*.

**Why not as an add-on?** Add-ons run sealed off and on purpose get no access to Bluetooth, USB or the network. Such access would
work in some browsers only, would need a permission every time and would lift the seal. If a device does not send by itself, write a
small program as above or a source for the engine (case C).

## 1. Which case is it?

| Case | Example | What to do |
|---|---|---|
| **A: the device has an LSL app of its own** | Unicorn LSL, many eye trackers, OpenBCI GUI, Muse (BlueMuse) | Nothing. LabRecorder and **Watch live** see the stream at once. Only if it does not name its channels a few lines are worth it (section 3). |
| **B: the device or its app sends over the network** | app on a smartwatch or phone | The app sends JSON to `ws://<laptop>:8001/ws/biomarker` (section 5). You do not have to change the engine. |
| **C: the engine reads the device itself** | sensor on a COM port, Bluetooth, SDK of the manufacturer | Copy `engine/sources/_template.py` and fill it in (section 4). A finished example is `ble_heartrate.py`. |

If in doubt, take A before B and B before C. The LSL app of the manufacturer is almost always more exact than a solution of your own.

## 2. Three terms

* **Stream:** a source of data with name, type (`EEG`, `HeartRate`, `EDA`, `Markers` …), channels and rate in Hz. The rate `0` means
  irregular, for example one value per heartbeat.
* **Time stamp:** every value carries the LSL time (`lsl_support.local_clock()`) of the moment it was *measured*, not the time of its
  arrival. If the device has a clock of its own, convert its time into the LSL time. The smartwatch bridge does it like this.
* **source_id:** the fixed name of the stream. If it stays the same, LabRecorder connects again by itself after a restart of the
  source.

## 3. Case A: channel names for a device with its own LSL app

If the stream does not name its channels, the live view shows `ch1`, `ch2` and so on. A file like `engine/sources/my_eyetracker.py`
adds the names:

```python
from .lsl_inlet import LslInletSource


class MyEyetrackerSource(LslInletSource):
    kind = "my_eyetracker"
    label = "Eye tracker (through its LSL app)"
    modality = "EYE"

    @classmethod
    def match(cls, stream):
        return stream.get("type") == "Gaze"

    @classmethod
    def default_labels(cls, count):
        return ["x", "y", "pupil"] if count == 3 else super().default_labels(count)
```

`match` says for which streams the names apply. Restart the engine afterwards. A complete example is `unicorn.py`.

## 4. Case C: a source of your own

1. Copy `engine/sources/_template.py`, for example to `engine/sources/eda_sensor.py`. The engine skips files that start with `_`.
2. Fill in the template:
   * `kind` (unique and in lower case), `label`, `modality` (short form from *Administration → Lab lists → Biosignal types*) and
     `description`
   * `config_fields`: settings that are asked for before the start. Possible are `text`, `number`, `select`, `stream` and `device`,
     a choice of the devices that `discover()` or `discover_async()` finds (`{uid, name, rssi, suggested}`)
   * `requirement_error()`: a text when something is missing on this computer, for example a package. The source is then "not
     available" in the app, with this hint
   * `stream_spec()`: name, LSL type, channels with unit, rate and `source_id`
   * `run(emit)`: open the device here, read in a loop and call `emit([[value1, value2]], [time_stamp])`. Calls that block belong into
     a thread: `await asyncio.to_thread(device.read)`. Report errors that the team can fix with
     `raise SourceError("COM3 not found")`
   * texts: write them in English and add the German version in `engine/german.py`. A text without an entry appears in both languages
     as it is
   * `close()`: closes the connection
3. Restart the engine. The source is then under **Devices & recording** in the window *Devices*. If the file cannot be loaded, the
   error is shown there, and the engine keeps running.
4. Write a test after the model of `engine/tests/test_live_and_sources.py` (class `ManagerTests`). Run it in the folder `engine`:
   `venv\Scripts\python.exe -m unittest discover -s tests -v`.

**The engine does this for you:** the LSL stream with channel names and units, sorting out values with the wrong number of channels,
measuring the rate, the live view, the state in the app and tidying up at the stop or after an error.

**One example** is `engine/sources/ble_heartrate.py`. It looks for Bluetooth devices with the usual heart rate profile, reads pulse and
the intervals of the beats, estimates the moment of every beat and connects again by itself after a break. If the package `bleak` is
missing, `requirement_error()` names the command that installs it.

## 5. Case B: what an app sends

The app connects to `ws://<IP of the laptop>:8001/ws/biomarker`. The address is on the page *Devices & recording* at the source
*Smartwatch*. Every message is a JSON object:

```json
{"type": "hello", "device": "Galaxy Watch 6", "code": "482913"}
{"type": "sample", "value": 72, "ts": 1731650000123}
{"type": "sample", "values": [72, 0.98], "ts": 1731650000.123}
{"type": "samples", "items": [{"value": 71, "ts": 1731650000000}, {"value": 72, "ts": 1731650001000}]}
```

* **`ts`** is the time of the measurement on the device in milliseconds or seconds since 1970. It is voluntary but recommended. The
  engine uses it only together with the comparison of the clocks, otherwise the time of arrival counts.
* **Comparing the clocks:** the engine sends `{"type": "ping", "t0": …}` right after the connection and then every 5 seconds. If the app
  answers at once with `{"type": "pong", "t0": <t0 back>, "t1": <device time in ms on receipt>}`, the engine converts the times of the
  device exactly to the LSL clock. Without this answer the time of arrival counts. If the clock of the device is set during the
  measurement, the new time counts from the next comparison on, so after at most 5 seconds. If the app connects again after a break and
  sends `hello` with the same device name, the last comparison stays valid for 10 minutes. That way values delivered later keep their
  time, too.
* **Values delivered later** may be up to 10 minutes old. The engine does not record older ones, counts them as dropped on the page and
  answers with `TOO_OLD`. If `ts` is more than a day back or in the future, it is no usable time, and the time of arrival counts. Send
  stored values only after your app has answered the first `ping`. Without a comparison they all get the time of arrival.
* **Several values** (`values`) need the same number of channels that is set at the source (field *Channels*). Otherwise the engine
  answers with `{"type": "error", …}`.
* **Only with a running source:** values get into the LSL stream only while the source *Smartwatch* is started.
* **At most 1 MB per message:** with a larger message the engine cuts the connection because it would hold up the markers. Split stored
  values into several messages.
* **Web pages:** a page from the internet may not send values, nor may a page opened as a file. A web page of your own in the lab
  network works through its IP address, otherwise add its address to `ENGINE_ALLOWED_ORIGINS`.
* **`/ws/heartrate`:** values from this address also get into the stream while the source is running. If a value names its type
  (`kind`), it has to match the *LSL type* of the source: `HR` for `HeartRate`, `EDA` for `EDA`. With the type `Other` every type
  counts. Send every value to only one of the two addresses. Otherwise it counts twice, and the page warns as for two devices.
* **Pairing code (voluntary):** if you start the source with *Require a pairing code: Yes*, the page shows a code of six digits. The app
  sends it as `"code"` in the message `hello`. The answer `{"type": "welcome", …, "pairing_required": true, "paired": true}` confirms
  it. Without pairing the engine drops the values and answers with `PAIRING_REQUIRED`, a wrong code gives `WRONG_CODE`. After 5 wrong
  codes from one address `TOO_MANY_ATTEMPTS` follows until somebody clicks *New code* on the page. Paired devices stay paired. Pairing
  is not possible over `/ws/heartrate`, so the engine records nothing there when a code is required.

## 6. Check that everything is right

1. Under *Devices & recording → Visible streams* the new stream is listed and not marked as "duplicate".
2. The live view shows believable values. For EEG with a fixed rate the signal quality per electrode is added by itself. Channels like
   `AccX`, `Battery` or `Counter` are left out of it.
3. Make a short test recording with LabRecorder and import the file. The report shows stream, number of values and duration. The real
   rate should be close to the one that is set.
4. Check the time: send a marker while something clear happens at the device, for example a clap. Compare both in the XDF file, for
   example with `pyxdf` or MNE-Python.

## 7. Limits

* A source of your own runs only once. For two equal devices create a second class with another `kind`. You can watch any number of
  finished LSL streams live at the same time.
* The engine evaluates nothing. The report shows an overview and the means between the markers under *View content*. Do exact analyses
  outside, for example with the analysis script in the export, MNE-Python or EEGLAB.
* Without a pairing code the smartwatch bridge accepts values from every device in the network. The code protects against foreign
  devices but encrypts nothing.
