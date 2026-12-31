# Add-ons: tasks and evaluations of your own

Deutsch: [addons.de.md](addons.de.md)

With add-ons you add parts of your own to the EEG Framework. An add-on is a single HTML file. An AI can write it for you, you do
not have to program. There are two kinds:

| Kind | Where it runs | Examples |
|---|---|---|
| **Task** | as a component on a page of the session | reaction test, resting EEG, rating and ordering stimuli |
| **Evaluation** | as a block in the analysis builder | read a LabChart file, percent of the maximum, response to markers |

Two short guides explain evaluations step by step: [Creating add-ons with AI](guides/addons-with-ai.en.md) and [Add-ons for
recordings](guides/analysing-recordings.en.md). This page describes tasks for the session and the format of both kinds.

## Creating a task for the session

The program already brings eight ready-made tasks (*Prepare → Appointments → Components → From a template …*). This is how you
make one of your own:

1. Open *Prepare → Appointments → Components*, click **New component** and choose the type **Add-on**.
2. Describe in your own words what you need under **What should the component do?** The examples to click show how exact the
   description should be. For example:
   > A Stroop test: 24 trials, the word RED, GREEN, BLUE or YELLOW appears in a random colour. The person presses R, G, B or Y
   > for the colour of the letters. Save the mean reaction time for matching and for non-matching trials and the number of
   > errors. Marker 30 with the word, 31 with the key press.
3. Click **Copy AI template** and paste the template into an AI. Your description is already in it. ChatGPT, Gemini, Copilot,
   Claude or the AI of your university will do. In the lab network the browser does not allow copying. Then the text appears so
   that you can mark it, or you take **Download template**.
4. Paste the answer of the AI under **Code of the add-on**. The app removes text before and after the code by itself. You open a
   saved file with **Load HTML file**.
5. The app checks at once. Green means: recognised. Red means: the add-on cannot be used like this. Yellow means: it runs, but
   something is missing or blocked. For problems click **Copy problems for the AI** and give the text to the AI. It then
   delivers a better file.
6. Set the add-on up, for example the number of trials. The add-on itself decides what can be set. If needed, upload files under
   *Images and sounds for the add-on*.
7. Start the **test run**. Nothing is saved. Below the add-on you see the reported values and the log with markers, interim states
   and errors. You can copy errors of the test run for the AI, too. Every marker shows how long it took to reach the app (usually
   under 1 ms). With **Really send markers (engine)** you also see the way to the engine and back.
8. Save the component and put it on a page like any other.

To try things out and as a model there is **Load an example …**: a reaction test with markers (`frontend/src/addons/examples/`)
and all ready-made tasks (`frontend/src/addons/tasks/`). For a slider you need no add-on: every scale question from 12 points on
appears as a slider, for example from 0 to 100.

## What happens in the session

* **Start:** the add-on starts when its page appears in the session. It runs **sealed off**, that is without access to the app,
  its login or its data and without the internet. It can only report values, ask for markers and say "done".
* **Results:** they are saved like answers of a questionnaire in a form of their own, "Add-on: &lt;name&gt;". You find them in the
  report, in the export (columns `Add-on: <name> - <value>`), in the import and in the study evaluation. The time of completion and
  the duration are added by themselves. The report shortens long lists, the export holds them completely.
* **Markers:** they go through the engine to the recording program and to the LSL marker stream, exactly as in the
  presentation. The report shows them as the run "Add-on: &lt;name&gt;" (also as CSV). They count in the marker alignment of the
  XDF file and name the sections in the evaluation of the biosignals. Above the add-on you see whether the engine is connected.
  Without a connection the markers are "not sent" in the log.
* **Next:** normally the button can only be clicked when the add-on has reported "done". You can switch this lock off. When you open
  the session again later, a finished add-on shows "Already completed". You can repeat it all the same.
* **Full screen and Restart** are above the add-on. Subjects who fill in their session at home under *My data* get the add-on
  without markers.
* **Watchdog:** the add-on reports every second. When this stops for 5 seconds, the app shows that it does not respond, offers
  *Restart* and notes it in the marker log. This does not help against an endless loop, because in Chrome and Edge it freezes the
  whole page. Then you have to load the page again, and the session goes on afterwards. The check warns about typical endless
  loops. That is why you should always try new add-ons in the test run first.
* **Old sessions stay the same:** every session stores the code it ran with. Later changes of the add-on do not change it.

## How a task is built

In the `<head>` a JSON block describes what the add-on saves, what can be set and what it sends:

```html
<script type="application/json" id="eeg-addon">
{
  "name": "Reaction test",
  "description": "A circle appears, the person presses the space bar.",
  "outputs":  [{"key": "rt_mean_ms", "label": "Mean reaction time (ms)", "type": "number"}],
  "settings": [{"key": "trials", "label": "Number of trials", "type": "integer", "default": 10, "min": 1, "max": 100}],
  "triggers": [{"code": "1", "label": "Circle appears"}],
  "height": 480
}
</script>
```

| Field | Meaning |
|---|---|
| `outputs` | what is saved. `type` is `number`, `integer`, `text`, `boolean` or `json` (list or object) |
| `settings` | what the study team sets. `type` is `integer`, `number`, `text`, `boolean` or `choice` (with `options`) |
| `triggers` | the markers: a code of 1 to 20 characters without spaces and a label |
| `height` | height in the session in pixels (200 to 1600, normally 480) |

In the code the app provides the object `eeg`:

| Call | Effect |
|---|---|
| `eeg.settings.trials` | gives the value that was set |
| `eeg.save({ key: value })` | saves an interim state |
| `eeg.complete({ key: value })` | saves the final result and reports "done" (call it once) |
| `eeg.trigger('1', 'Circle appears')` | sends a marker and gives a promise with `{ ok, sent }` |
| `eeg.media` | gives the assigned images and sounds: `[{ name, type: 'image' \| 'audio', url }]` |
| `eeg.next()` | goes to the next page if that is allowed |
| `eeg.log('text')` | writes a line into the log of the test run |
| `eeg.mode` | is `'run'` in the session and `'test'` in the test run |
| `eeg.language` | language of the app: `'de'` or `'en'` |
| `eeg.session` | running number of the session among all sessions of this appointment in the group (0 in the test run), for example to change the order from session to session |

**Blocked are** loading from the internet (libraries, fonts, images), `fetch`, `XMLHttpRequest`, `WebSocket`, `localStorage`,
`sessionStorage`, cookies, `alert`, `confirm`, `prompt` and links to other pages. A file may have at most 300 KB, images and
sounds together at most 15 MB.

## When it gets stuck

| Problem | Solution |
|---|---|
| Red: the description block is missing | The AI forgot the JSON block. Click **Copy problems for the AI** and give it the text. |
| Red: not valid JSON | Usually there is a comma after the last entry, or the quotation marks are single instead of double. Give the problem back to the AI. |
| Yellow: loads something from the internet | The AI included a library. Write to it: "Please without libraries, everything in the one file." |
| The test run shows nothing or "eeg is not defined" | The file created `eeg` itself or is damaged. Copy the error from the test run and give it to the AI. |
| Keys do not react | Click into the add-on once. In full screen it works at once. |
| Yellow: `while(true)` or `for(;;)` | A loop can block the page. Write to the AI: "Please without an endless loop, and use setTimeout for waiting." |
| The page freezes | Almost always it is an endless loop in the add-on. Load the page again and ask the AI for a version without such a loop. |
| Markers "not sent" | The engine is not running. Close the EEG Framework and start it again. |
| Values are missing in the export | The `key` in `eeg.save` and `eeg.complete` has to be in `outputs` exactly like that. The test run marks unknown values red. |

## Data protection

The AI template holds only rules and example code, no data of the study. Do not write names or other personal details into the
description either. Add-ons run without the internet. What they see:

* **Task:** its settings, the assigned images and sounds, the language and the running number of the session, but no
  identifier.
* **Evaluation:** the table or the files you give it, including identifiers in them.
* **Evaluation of recordings:** values, times, channels and markers, but not whose they are.

Still, use only add-ons whose origin you know. Chrome and Edge cannot block one kind of connection (WebRTC) completely. An add-on that
is harmful on purpose could use it. The check shows a yellow note when a file names it.

## Add-ons for the analysis builder

In the *Analysis builder* (*Evaluate → Analysis builder*) add-ons calculate instead of showing something. How to add them and create
them with an AI is in the two guides above. There are three kinds:

* **Reads files** (`"kind": "source"`): the first block of an analysis. The app saves the table with the analysis (at most 5000
  rows), not the file itself. If you change the settings, read the files again. One example reads the text exports of LabChart
  Lightning (there *File → Export → Export Recording* as .txt). It calculates mean, RMS, maximum and minimum per file, section
  and channel.
* **Block** (`"kind": "step"`): it gets the table of the block above and returns a new one. One example is the percent of the
  maximum (% MVC, per subject or per file if you like).
* **Reads recordings** (`"kind": "recording"`): it gets the values of every recording, one after the other. One example is the
  response to markers. More about it is below.

**Structure:** in the `<head>` there is a block `<script type="application/json" id="eeg-analysis">` with `name`, `description`,
`kind`, for files `accept` (for example `".txt"`) and `settings`. The settings have the same types as for tasks and also
`"column"`: the person chooses a column. `"numbers": true` allows only columns with numbers, with `"optional": true` the field may
stay empty. The code calls `eeg.analysis(function (input) { … })` once:

| Field | Content |
|---|---|
| `input.table` | the table of the block above |
| `input.files` | the chosen files as text |
| `input.settings` | the settings |

It returns `{ columns: [{ key, label, type }], rows: [...], warnings: [...] }`. For a problem the code writes
`throw new Error("…")`, and the app shows the sentence. The examples are in `frontend/src/addons/analysis/`.

**Chart:** next to the table an add-on may return the data for *one* chart:
`chart: { kind: "line" | "bar", title, x: [labels], xLabel, yLabel, series: [{ label, values: [numbers] }] }`, at most 2000 points and 8
series. The app draws it above the table, the add-on never draws itself. If the chart does not fit, a note appears and the table
stays.

## Add-ons for recordings

The block `eeg-analysis` has `"kind": "recording"` and `"signal": "eeg"`, `"pulse"` or `"any"`. The types of the settings also include
`"marker"` (a marker that occurs in the recordings) and `"channel"` (a channel).

The function is called **once per recording**. `input.recording` holds:

| Field | Content |
| --- | --- |
| `signal`, `type` | `"eeg"`, `"pulse"` or `"other"` and the type of the data stream, for example `"EEG"` |
| `srate`, `unit`, `duration` | sampling rate in Hz (0 = irregular, as for the pulse), unit (`"µV"` for EEG), duration in seconds |
| `channels`, `data` | names of the channels and one `Float32Array` per channel |
| `times` | `Float64Array`: time of every value in seconds since the start of the recording |
| `markers` | `[{ time, value, label }]`, sorted by time |
| `number` | running number of the recording (1, 2, 3 …) |
| `channel(name)`, `markersOf(name)`, `indexAt(seconds)`, `between(channel, from, to)` | small helpers |

It does not say who was recorded. The app writes subject, group, appointment, session and file before every row afterwards. If a
column of the add-on has the same name, it gets the ending `_addon`.

For EEG the add-on gets only the electrodes, not the extra channels of the Unicorn (position, battery, counter). Limits: 40 million
values per recording (8 channels at 250 Hz: a good five hours), 500 recordings at once, 20,000 rows in the result.

**More than one table:** `tables: [{ name, columns, rows }]`, at most 8. **Pictures:** `pictures: [{ name, svg }]` (also `src` with
a `data:image/…` address), at most 12 per recording.

### In Python

The code is in `<script type="text/python">`, the block for it has `"language": "python"` and `"libraries": [...]`
(`numpy`, `scipy`, `pandas`, `matplotlib`, `scikit-learn`, `statsmodels`, `pywavelets`, `mne`, `neurokit2`). The app adds by itself
what the code imports.

```python
def analyse(recording, settings):
    raw = recording.to_mne()
    raw.filter(0.5, 30)
    return {'rows': [{'channel': name} for name in raw.ch_names]}
```

* `recording` has the same fields as above, the helpers are called `markers_of` and `index_at`. `recording.data` is a
  numpy array (channels × values) in µV.
* `recording.to_mne()` returns an `mne.io.Raw`: in volts, with electrode positions (10-20) and the markers as annotations. The times
  of the markers follow the value they fall on, so gaps and a slightly different sampling rate do not shift them.
* It returns a DataFrame, a list of rows or a dict with `columns`, `rows`, `tables`, `pictures`, `chart`, `warnings`. `pictures`
  takes Matplotlib figures.
* For blocks the function is `analyse(table, settings)` (`table` = DataFrame), for files `analyse(files, settings)`.

The Python comes from [Pyodide](https://pyodide.org) and runs in the browser. Its files are listed with address and checksum in
`backend/eeg_api/resources/python_pack.json`. `tools/python_bundle.py` writes this list anew.
