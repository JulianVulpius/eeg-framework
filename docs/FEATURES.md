# What the EEG Framework can do

Deutsch: [FUNKTIONEN.md](FUNKTIONEN.md)

The EEG Framework accompanies a lab study from the plan to the evaluated data. It runs on one Windows computer, needs
neither a server nor the internet and costs nothing. This page shows what you can do with it, ordered by task. The line
in italics says where you find the page in the menu. The [manual](MANUAL.md) and the tours inside the program explain
the single steps.

## Plan a study

*Prepare → Studies*

A study has its groups, appointments, subjects and devices. Every group goes through its appointments in a fixed order.
So two groups can see the same parts in a different order. A study can be copied without its subjects and sessions, e.g.
for a pilot or a follow-up study. You create the subjects all at once. If you like, the program distributes them
randomly and evenly over the groups.

![The design of a study: every column is a group](bilder/en/studie.png)

## Build an appointment from ready parts

*Prepare → Appointments*

An appointment is the sequence of pages a subject goes through in one sitting. A page is made of components: text,
questionnaire, presentation, pictures, sound or video, a document to confirm, the device setup, the upload of a recording
or a task of your own. While you build, you see on the right at once what the subject sees. You add ready
questionnaires, texts, markers and two complete experiments with **From a template …**.

The same questionnaire can be asked before and after, the program stores both answers separately. A question can be set
to appear only after a fitting answer.

![An appointment with its pages and the view of the subjects](bilder/en/termin-aufbauen.png)

## Run a session

*Run → Sessions*

You choose the study and the subject, the next appointment is already filled in. The program then leads through the
session page by page, without a menu and with a bar for the progress. It saves the answers at every change of page.
An interrupted session continues with *Resume* at the same place. In subject mode, leaving the window needs a PIN
or the password.

![The page Sessions](bilder/en/sitzung-starten.png)

## Show stimuli and set markers

*Run → Presentation*

The presentation plays a playlist of pictures, sounds and videos. For every stimulus it sends a marker to the EEG
recording. Before the start a pre-check shows what is still missing. The page starts tidy. You open signals, markers,
schedule and log beside it when you need them. With two screens the participant gets a window of their own that shows
only the stimuli.

You fix the course once while planning, e.g. pauses, transition markers or a mixed order for every session. It is then
locked in the presentation. If a session differs after all, the report says so.

![Presentation with stage, film strip and panels](bilder/en/praesentation.png)

## Record EEG and pulse

*Run → Devices & recording*

You choose in the presentation what is recorded. Several at once are possible:

* **Simple:** The Unicorn Recorder records the EEG and receives the markers. The program shows the pulse of a watch live
  and stores it with the session.
* **Without EEG:** Only pulse and markers are recorded.
* **Everything in one file:** Through LSL, a common time base for measuring devices, LabRecorder records EEG, markers and
  further devices in one XDF file. LabRecorder comes with the setup, and the program starts and stops it.

The program reads recordings of the Unicorn Recorder (CSV and BDF) and EDF files of other devices by itself after the
upload. You watch any device that sends over LSL live with one click.

![Devices & recording with the pulse of the last minutes](bilder/en/puls-live.png)

## Let subjects answer on their phone or at home

*Run → Sessions* and *Run → Questionnaire for at home*

**On their own phone:** An invitation with a QR code opens exactly one questionnaire, without an account. With
self-registration a whole group scans the same QR code, gives consent and waits until the team accepts them.

**At home:** The program makes a file with the questionnaire of an appointment, and you send it by e-mail. The subject
fills it in in the browser, without an account and without internet, and sends an answer file back. The program reads the
answer into the session. The file holds only the identifier of the subject, never the name. For many subjects it adds
finished e-mail drafts, writes a reminder and also reads whole e-mails and ZIP files. Instead of files, it makes a table
with one link per subject if you wish.

![Questionnaire for at home](bilder/en/fragebogen-zu-hause.png)

## Look at every session

*Run → Sessions*

The list shows which sessions are in progress, who is up next and what is completed. For each one you see the pages
filled in, recordings and problems. From here you open and print the report of a session, of a subject or of an
appointment.

![The report of a session](bilder/en/bericht.png)

## See how the study is going

*Evaluate → Study evaluation*

Here you see the progress per subject and appointment. For every question there are the number of answers, mean, spread
and distribution per group and appointment, for the measurements the mean pulse or the EEG band power per stimulus. Every
table can be saved as CSV.

![Study evaluation: progress](bilder/en/auswertung.png)

## Build your own analysis

*Evaluate → Analysis builder*

An analysis is put together from blocks, from top to bottom: fetch data, filter, calculate, summarise, join two tables,
draw a chart, run a test. Under every block a small table shows the result. The tests are t tests, rank tests, one-way
ANOVA, chi-squared test and Cronbach's alpha. Everything beyond that you calculate with the CSV file in JASP, R or SPSS.
**Save as report** puts the whole analysis into one file.

Add-ons do what the builder cannot do. You can also have an AI write them. Add-ons calculate with a table, with
files of other programs or with the recordings themselves, e.g. for the P300 or heart rate variability. If you
like, they use Python with MNE, SciPy and NeuroKit2
([Add-ons for recordings](anleitungen/aufnahmen-auswerten.en.md)).

![An analysis in the builder](bilder/en/analyse-baukasten.png)

## Export and import data

*Evaluate → Export* and *Evaluate → Import data*

You export the answers as an Excel or CSV file, with one row per session, per subject or per answer. An explanation of the
columns gives the question and the meaning for every number. The ZIP also contains device setups and recordings. If you
like, the recordings are available as a BIDS data set, a common folder structure for brain research data. The tables
contain no names and no dates of birth. The import reads subject lists, paper questionnaires and online surveys from
CSV or Excel. If the columns have other names, you assign them in the app. Before it saves anything, it shows the old and the
new value for every row. An import can be taken back.

## Decide who may do what

*Administration → Accounts & roles*

Every account has a role, and every role has rights per area. A study role applies to one study only. Subjects can get an
account too. It shows only their own appointments and data.

A role can require a second factor at sign-in, which is a code from a free app on the phone. It can also limit the
sign-in to the lab network. Signing in with the university account (Shibboleth) is prepared.

![Roles and their rights](bilder/en/rollen.png)

## Keep the data safe

*Administration → Backups*

All data stays on the computer, in one single data folder. The program backs it up at the start (normally once a day) and
before every update. You can restore a backup on the same page.

## Work with several lab computers

*Administration → Server & computers*

Normally every computer works on its own. With a server in the same network, several lab computers share studies,
subjects and sessions. The server is a laptop in the lab or a computer of the university with the free database
PostgreSQL. Existing data moves along, and every computer can work alone again later.

## Learn the program

The start page shows the steps of a study and which one is next. In the help menu (**?**) you find tours that point at
the real buttons, short guides of one or two pages, and the manual. **F1** opens the help for the current page. The
program and all help texts are in English and German.

![The start page with the signpost](bilder/en/startseite.png)

## What it cannot do

* It runs on Windows 10 and 11 only.
* It supports the g.tec Unicorn, smartwatches and chest straps. Other EEG devices work only if they send through LSL.
* It does not clean EEG data. Band power is a rough overview without a filter and without removing artefacts.
* It has no cloud and cannot be reached from the internet. Tablets and further lab computers work in the same network.
