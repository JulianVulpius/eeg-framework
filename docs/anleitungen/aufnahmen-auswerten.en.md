# Add-ons for recordings – short guide

## What is it good for?

An add-on for recordings calculates with the measured values themselves: with every channel of your EEG or every heartbeat. That gives you values the builder does not know by itself – for example the response to a marker (P300), heart rate variability or the quality of every channel.

You choose study and add-on, the app goes through one recording after the other and turns them into one table. You continue with it in the builder as usual.

![The block “Data” evaluates recordings with an add-on](../bilder/en/aufnahme-addon.png)

## Using a ready-made add-on

1. Open **Analysis builder** in the menu, then **New analysis** and the template *Recordings with an add-on*.
2. If there is no add-on for recordings yet, the first block offers four ready-made ones. Click one, e.g. *Reaktion auf Marker* (response to markers; their texts are in German).
3. **Study** starts with the *Example recording (invented)*. Click **Evaluate** and look at the result.
4. Then choose your study. Below it says how many recordings were found. You choose the **marker** from the list of markers that really occur.
5. Click **Evaluate** again. Table and pictures are saved with the analysis.

| Ready-made add-on | What it calculates | Needs |
| --- | --- | --- |
| Reaktion auf Marker | averaged curve after a marker, time and height of the highest peak per channel | EEG with markers |
| Puls pro Abschnitt | mean heart rate and RMSSD between two markers | heart rate recording |
| Signalqualität | mains hum, spread and gaps per channel | EEG |
| Reaktion auf Marker (MNE) | as above, filtered and drawn with MNE | EEG, Python package |

The RMSSD is only available if the device sends the distances between the beats. Most chest straps do, many watches do not.

## Creating your own add-on with AI

At the bottom of the page *Analysis builder* under **Add-ons**: **Create an add-on with AI**.

1. Choose **Evaluate recordings**, then the topic: *Heart rate and HRV*, *Frequency bands*, *Response to markers*, *Signal quality* or *Something else*. The description fills in by itself. Change it until it fits.
2. **Copy the order for the AI**, paste it into an AI of your choice and send it.
3. Copy the whole answer back into the app.
4. The app tries the add-on on the example recording. Its solution is known. So the app tells you right away whether the result is correct: *Calculated correctly: … about 300 ms, the add-on says 312 ms.*

If it says **Please check**, give that sentence back to the AI and paste its new answer.

**Only the order belongs in the AI.** No recordings, no names. The order only describes how the data is built.

## Describing it well

Tell the AI four things:

1. **Which time?** “from 200 ms before to 800 ms after the marker” or “between two markers”
2. **What first?** Filters (e.g. 0.5 to 30 Hz), baseline, leaving out disturbed sections
3. **What to calculate?** Mean, highest peak, power in a band
4. **What is adjustable?** Marker, channel, limits

When in doubt, ask which method is common in your field and name it. The AI writes the code. Whether the method fits the question is your decision.

## With Python and well-known libraries

Tick **Have it written with Python libraries** in the assistant and the AI may use MNE, SciPy, NeuroKit2, pandas and Matplotlib. That pays off for filters, statistics and ready-made EEG tools.

For that every computer needs an extra package once (69 MB). If it is missing, the app says so and offers two ways:

- **Get it from the internet**
- **From a file (USB stick)**: on a computer that has the package click **Save the package for other computers** and take the file with you.

After that everything runs without internet. The first run takes a little longer because Python has to start. Whoever may change the settings may add the package.

## For your thesis or report

Below the button it says when, with which add-on (version and checksum) and with which libraries the values were calculated. The same details are in **Save as report**. Name them in your thesis, then anybody can repeat the calculation.

## When something does not work

| Problem | Solution |
| --- | --- |
| “There is no EEG recording in this selection” | Do the sessions have an XDF file? Under *Sessions* a headphone shows the number of recordings. Otherwise choose another group or appointment. |
| The marker is not in the list | The recording lacks the marker stream. When measuring with LabRecorder, tick *EEGFramework-Markers* as well. |
| Some recordings could not be evaluated | The note below the button names each one with its reason. The others are evaluated. |
| “The selection has changed” | The table still belongs to the old selection. Click **Evaluate again**. |
| The add-on calculates for a very long time | You can **Cancel** at any time. After five minutes on one recording the app stops by itself. |
| The result is too large | The add-on returns raw data. Ask the AI to summarise: few rows per recording. |

**Is it safe?** The add-on runs sealed off in the browser, without internet. It gets values, times, channel names and markers, but not whose they are. The app adds subject, group and appointment to the table afterwards. Your recordings are only read, never changed. Who may use or add such add-ons is set under *Administration → Roles* in the area *Add-ons with access to recordings*.

In detail: manual, chapter 7a (key **F1** in the analysis builder).
