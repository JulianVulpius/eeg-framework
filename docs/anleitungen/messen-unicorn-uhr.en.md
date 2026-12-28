# Measuring with Unicorn and a watch

## What you need

This guide is for EEG with the g.tec Unicorn and the pulse of a smartwatch. You need neither LSL nor LabRecorder for this: the Unicorn Recorder records the EEG. The app sends it the markers and stores the pulse in the session.

- the Unicorn with the program **Unicorn Recorder**
- the EEG Framework. If the watch sends over Wi-Fi, start it from the Start menu with **EEG Framework in the lab network (for tablets)**. With the normal start the program cannot be reached in the network.
- a playlist (*Prepare → Stimuli*) and a marker group. A ready-made marker group is under *Prepare → Markers* → **From a template …** → *Standard markers*. Only those with the right *Markers: Edit* see the button.
- for the pulse a watch, a chest strap or a phone that sends its values to the laptop

## Set up once

1. **Switch on the marker input in the Unicorn Recorder.** Choose input over the network (UDP) and port **1000**. The app sends every marker there. You set another computer or port in the *Presentation* under *Change target*. Click **Send test marker** there to try it out. The marker must appear in the Unicorn Recorder.
2. **Connect the watch to the laptop.** Both have to be in the same network, and the program has to be started with **EEG Framework in the lab network (for tablets)**. The app of the watch sends to `ws://<laptop>:8001/ws/heartrate`. For `<laptop>` enter the address of the laptop, it is at the top right under *Lab network* (e.g. `192.168.0.20`). If the Windows firewall asks, allow access for *Private networks*. A watch or a chest strap with Bluetooth needs none of this: start the connection under *Devices & recording* in the panel *Devices*.
3. **Prepare the appointment.** If the EEG file should be stored with the session, the appointment needs a page with the component *Recording upload*. If a page with the component *Presentation* comes before it, playlist and markers are already chosen later.

## Before every measurement

1. Switch on the Unicorn, connect it in the Unicorn Recorder and check the signal.
2. Under *Sessions* choose study and subject and start the session.
3. In the session click **Open presentation**. Session, playlist and markers are then already chosen. If the appointment does not have this component, open *Presentation* in the menu and choose all three at the top. With two screens click **Participant window**, drag the window to the second screen and click into it once.
4. On the right, in the panel *Recording*, tick **EEG with the Unicorn Recorder** and **Pulse from the watch into the session**. As soon as the watch sends, its value appears there. If it is planned for the appointment, the app then ticks it by itself.
5. First start the recording in the Unicorn Recorder, then click **Start** in the presentation. The pre-check shows what is still missing. The pulse is recorded by itself.

The marker log confirms every marker as sent. The Unicorn Recorder shows whether it arrived.

## After the measurement

1. Stop and save the recording in the Unicorn Recorder.
2. Upload the EEG file in the session, on the page with the component *Recording upload*. The recording of the pulse ends by itself with the presentation. You import the files of many sessions at once under *Devices & recording* in the panel *Files*.
3. The report of the session shows pulse and markers on one time axis. The app reads the EEG file itself, as CSV or BDF. The report then lists its channels and says whether all markers arrived. *View content* shows the curves.
4. You find the band power and your own analyses under *Evaluate*, as with a recording made with LabRecorder.

## How exact is this?

Pulse and markers get their time from the laptop. They are as exact as the transmission, so with Bluetooth to some tens of milliseconds. If two devices have to match to the millisecond, record with LSL (*Devices & recording*).

## When something does not work

| Problem | Solution |
| --- | --- |
| Pre-check: “Engine not connected” | Close the program and start it again. |
| Markers are in the log but not in the EEG file | Is the marker input (UDP) switched on in the Unicorn Recorder, with the port from the panel *Recording*? Try it with **Send test marker**. |
| “No signal from the watch yet” | Is the program started with **EEG Framework in the lab network (for tablets)**? Are watch and laptop in the same network? Does the Windows firewall allow access to port 8001? |
| You measured under the wrong identifier | *Run → Sessions* → menu **⋯** of the row → *Assign to another subject*. Answers, pulse, markers and recording go along. |
| You measure something other than pulse | If several signals arrive, choose the right one under *Pulse from the watch into the session*. *Devices & recording* shows all signals. You set name and unit under *Administration → Lab lists → Biosignal types*. |

In detail: manual, chapter 5, “Two ways to record” (**?** → *Open the manual*).
