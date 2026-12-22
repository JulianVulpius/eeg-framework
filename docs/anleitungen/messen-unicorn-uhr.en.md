# Measuring with Unicorn and a watch – short guide

## What you need

For EEG with the g.tec Unicorn and pulse from a smartwatch, without LSL and without LabRecorder: the Unicorn Recorder records the EEG, the app sends the markers there and stores the pulse in the session.

- the Unicorn with the program **Unicorn Recorder**
- the EEG Framework. If the watch sends over Wi-Fi, start it with the Start menu entry **EEG Framework in the lab network (for tablets)**: with the normal start the program cannot be reached in the network.
- a playlist and a marker group (ready under *Prepare → Markers* → **From a template …** → *Standard markers*)
- for the pulse: a watch, a chest strap or a phone that sends its values to the laptop

## Set up once

1. **Switch on the marker input in the Unicorn Recorder:** input over the network (UDP), port **1000**. The app sends every marker there. Another computer or port you set in the *Presentation* under *Change target*. **Send test marker** shows whether the marker arrives.
2. **Connect the watch with the laptop:** both have to be in the same network, and the program has to be started with **EEG Framework in the lab network (for tablets)**. The app of the watch sends to `ws://<laptop>:8001/ws/heartrate`. If the Windows firewall asks, allow access for *Private networks*.
3. **Prepare the appointment:** if the EEG file is to be stored with the session, the appointment needs a page with the component *Recording upload*. With the component *Presentation* on a page before it, playlist and markers are already chosen later.

## Before every measurement

1. Switch on the Unicorn, connect it in the Unicorn Recorder and check the signal.
2. *Sessions*: choose study and subject and start.
3. In the session click **Open presentation**; session, playlist and markers are then chosen. Without this component: open *Presentation* in the menu and choose all three at the top. With two screens: click **Participant window** and drag the window to the second screen.
4. On the right, in the panel *Recording*, tick **EEG with the Unicorn Recorder** and **Pulse of the watch into the session**. As soon as the watch sends, its value appears there.
5. Start the recording in the Unicorn Recorder, then **Start** in the presentation. The pre-check shows what is still missing. The pulse is recorded along by itself.

The marker log confirms every marker as sent. Whether it arrived is shown by the Unicorn Recorder.

## After the measurement

1. Stop and save the recording in the Unicorn Recorder.
2. Upload the EEG file in the session: on the page with the component *Recording upload*. The recording of the pulse ends by itself with the presentation.
3. The report of the session shows pulse and markers on one time axis.

## How exact is this?

Pulse and markers carry the clock of the laptop. The accuracy is as good as the transmission, with Bluetooth some tens of milliseconds. If two devices have to match to the millisecond, record with LSL (*Devices & recording*).

## If something does not work

| Problem | Solution |
| --- | --- |
| Pre-check: “Engine not connected” | Close the program and start it again. |
| Markers are in the log but not in the EEG file | Is the marker input (UDP) switched on in the Unicorn Recorder, with the port from the panel *Recording*? Try it with **Send test marker**. |
| “No signal from the watch yet” | Is the program started with **EEG Framework in the lab network (for tablets)**? Are watch and laptop in the same network? Does the Windows firewall allow access to port 8001? |
| You measure something other than pulse | If several signals are sent, choose the right one under *Pulse of the watch into the session*. *Devices & recording* shows all signals. Name and unit come from *Administration → Lab lists → Biosignal types*. |

In detail: manual, chapter 5, “Two ways to record” (**?** → *Open the manual*).
