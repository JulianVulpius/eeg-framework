# Add-ons for recordings

## What is it good for?

An add-on for recordings calculates with the measured values themselves, so with every channel of your EEG or every heartbeat. That gives you values the builder alone does not calculate, for example the response to a marker (P300), heart rate variability or the quality of every channel.

You choose a study and an add-on. The app then goes through all recordings one after the other and turns them into one table. You go on calculating with it in the builder as usual.

![The block “Data” evaluates recordings with an add-on](../images/en/recording-addon.png)

## Using a ready-made add-on

1. Open **Analysis builder** in the menu, click **New analysis** and choose the template *Recordings with an add-on*.
2. As long as no add-on is chosen, the first block offers the ready-made ones that are not there yet. Click one, e.g. *Reaktion auf Marker* (response to markers). Their texts are in German.
3. **Study** first shows the *Example recording (invented)*. For *Reaktion auf Marker*, the marker *Target* belongs to it. Click **Evaluate** and look at the result.
4. Then choose your study. Below it says how many recordings were found. You choose the **marker** from a list. It holds only markers that occur in the recordings.
5. Click **Evaluate again**. Table and pictures are saved with the analysis.

| Ready-made add-on | What it calculates | Needs |
| --- | --- | --- |
| Reaktion auf Marker | the averaged curve after a marker, plus the time and height of the highest peak per channel | EEG with markers |
| Puls pro Abschnitt | mean heart rate and RMSSD between two markers, for a stimulus up to its end, without transitions and pauses | heart rate recording |
| Signalqualität | mains hum, spread and gaps per channel | EEG |
| Reaktion auf Marker (MNE) | as above, filtered and drawn with MNE | EEG, Python package |

The RMSSD is only available if the device sends the intervals between the beats. Most chest straps do, many watches do not.

## Creating your own add-on with AI

At the bottom of the page *Analysis builder* under **Add-ons** click **Create an add-on with AI**.

1. Choose **Evaluate recordings** and then a topic: *Heart rate and HRV*, *Frequency bands*, *Response to markers (P300)*, *Signal quality* or *Something else*. The description fills in by itself. Change it until it fits.
2. Click **Copy the prompt for the AI**, paste it into an AI of your choice and send it.
3. Copy the whole answer back into the app.
4. The app tries the add-on on the example recording. Because its solution is known, you see at once whether the calculation is correct: *Calculated correctly: … about 300 ms, the add-on says 312 ms.*
5. If the result fits, click **Save the add-on**. After that you can choose the add-on in the block *Data*.

If it says **Please check**, give that sentence back to the AI and paste its new answer.

**Give the AI only the prompt**, no recordings and no names. The prompt only describes how the data is structured.

## How to describe it well

Tell the AI four things:

1. **Which period?** “from 200 ms before to 800 ms after the marker” or “between two markers”
2. **What happens first?** Filters (e.g. 0.5 to 30 Hz), baseline, leaving out disturbed sections
3. **What is calculated?** Mean, highest peak, power in a band
4. **What can be set?** Marker, channel, limits

When in doubt, find out which method is common in your field and name it. The AI writes the code. Whether the method fits your question is your decision.

## With Python and well-known libraries

If you tick **Have it written with Python libraries** in the assistant, the AI may use MNE, SciPy, NeuroKit2, pandas and Matplotlib. That pays off for filters, statistics and ready-made EEG tools.

For that every computer needs an extra package once (69 MB). If it is missing, the app offers two ways:

- **Get it from the internet**
- **From a file (USB stick)**: On a computer that already has the package, click **Save the package for other computers** and take the file with you.

After that everything runs without internet. The first run takes a little longer because Python has to start. Whoever may change the settings may add the package.

## For your thesis or report

Below the button it says when the values were calculated, with which add-on (version and checksum) and with which libraries. **Save as report** contains the same details. Name them in your thesis, so that others can repeat the calculation.

## When something does not work

| Problem | Solution |
| --- | --- |
| “There is no EEG recording … in this selection” | Do the sessions have a file the app can read (XDF, CSV, BDF or EDF)? Under *Sessions* the number of recordings is next to the headphones icon. Otherwise choose another group or appointment. |
| The marker is not in the list, or there is only a text field | The recording lacks the data stream with the markers. When measuring with LabRecorder, tick *EEGFramework-Markers* as well. |
| Some recordings could not be evaluated | The note below the button names each one with its reason. The others are evaluated. |
| “The selection has changed” | The table still belongs to the old selection. Click **Evaluate again**. |
| The add-on calculates for a very long time | You can **Cancel** at any time. After five minutes on one recording the app stops by itself. |
| The result is too large | The add-on returns raw data. Ask the AI to summarise the values: few rows per recording. |

**Is it safe?** The add-on runs sealed off in the browser and without internet. It gets values, times, channel names and markers, but does not learn whose they are. The app adds subject, group and appointment to the table afterwards. Your recordings are only read, never changed. You set who may use or add such add-ons under *Administration → Accounts & roles → Roles* in the area *Add-ons with access to recordings*.

In detail: manual, chapter 7a (key **F1** in the analysis builder).
