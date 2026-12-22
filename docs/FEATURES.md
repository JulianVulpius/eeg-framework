# What the EEG Framework can do

Deutsch: [FUNKTIONEN.md](FUNKTIONEN.md)

The EEG Framework runs a lab study from the plan to the evaluated data. It runs on one Windows computer, needs no
server and no internet, and costs nothing. This page lists what you can do with it, ordered by task. The menu path
of each task is in italics. Each step is explained in the [manual](MANUAL.md) and in the tours inside the program.

## Plan a study

*Study setup → Studies*

A study holds its groups, appointments, subjects and devices. Every group goes through its appointments in a fixed
order, so two groups can see the same parts in a different order. A study can be copied without its subjects and
sessions, e.g. for a pilot or a follow-up study.

![A study: the procedure of every group](bilder/en/studie.png)

## Build an appointment from ready parts

*Study setup → Appointments*

An appointment is the sequence of pages a subject goes through in one sitting. A page is made of components:
text, questionnaire, picture, sound or video, a document that must be confirmed, the device setup, the upload of a
recording, or a task of your own. Ready questionnaires, texts, marker sets and two complete experiments can be
added with **From a template …**.

![The list of appointments](bilder/en/termin-aufbauen.png)

## Run a session

*Run → Start a session*

Choose the study, the subject and the appointment; the program then leads through the session page by page. Answers
are saved at every change of page, and an interrupted session continues where it stopped. In subject mode the
window shows only this session and can be left only with a PIN or the password.

![Start a session](bilder/en/sitzung-starten.png)

## Show stimuli and set markers

*Run → Presentation*

The presentation plays a playlist of pictures, sounds and videos and sends a marker for each stimulus to the EEG
recording. A pre-check lists what is still missing before the start.

## Record EEG and pulse

*Run → Pulse & signals live* and *Run → Biosignals & LSL*

You choose in the presentation what is recorded. Several at once are possible:

* Simple: the Unicorn Recorder records the EEG and receives the markers; the pulse of a watch is shown live and
  stored with the session.
* Pulse and markers only, without any EEG.
* Everything in one file: with LSL and LabRecorder, EEG, markers and further devices are written into one XDF file
  with a common time base. The setup installs LabRecorder, and the program starts and stops it.

![Pulse & signals live](bilder/en/puls-live.png)

## Let subjects answer at home

*Run → Questionnaire for at home*

The program makes a file with the questionnaire of an appointment. You send it by e-mail, the subject fills it in
in a browser, without an account and without internet, and sends an answer file back. The program reads the answer
into the session. The file contains the identifier of the subject, never the name.

![Questionnaire for at home](bilder/en/fragebogen-zu-hause.png)

## Look at every session

*Evaluate → Session history*

The history lists all sessions with their state: pages filled in, recordings, problems. From there you open the
report of a session, of a subject or of an appointment, and print it.

![The report of a session](bilder/en/bericht.png)

## See how the study is going

*Evaluate → Study evaluation*

Progress per subject and appointment; for every question the number of answers, mean, spread and distribution per
group and appointment; mean pulse or EEG band power per stimulus. Every table can be saved as CSV.

![Study evaluation: progress](bilder/en/auswertung.png)

## Build your own analysis

*Evaluate → Analysis builder*

An analysis is put together from blocks, from top to bottom: fetch data, filter, calculate, summarise, join two
tables, draw a chart, run a test. Under every block a small table shows the result. Available tests: t tests, rank
tests, one-way ANOVA, chi-square test and Cronbach's alpha. Anything beyond that you calculate from the CSV file in
JASP, R or SPSS. **Save as report** puts the whole analysis into one file.

![An analysis in the builder](bilder/en/analyse-baukasten.png)

## Take the data elsewhere

*Evaluate → Export* and *Evaluate → Import data*

The export is a ZIP file with the answers as CSV, the device setups, the recordings and, if wanted, a BIDS data
set. It contains no names and no dates of birth. The import reads subject lists and answers from CSV or Excel and
shows for every row what would happen before anything is saved.

## Decide who may do what

*Administration → Roles*

Every account has a role, and every role has rights per area. A study role gives rights for one study only.
Subjects can get an account that shows only their own appointments and data. For a single questionnaire an invitation
with a QR code for their own phone is enough, without an account.

A role can require a second factor at sign-in, a code from a free app on the phone. It can also limit the sign-in to
the lab network. Signing in with the university account (Shibboleth) is prepared.

![Roles and their rights](bilder/en/rollen.png)

## Keep the data safe

*Administration → Backups*

All data stays on the computer, in one data folder. The program makes a backup at the start, by default once a day,
and before every update. A backup is restored from the same page.

## Work with several lab computers

*Administration → Server & computers*

Every computer can work alone. With a server in the same network, several lab computers share studies, subjects and
sessions. The server is a laptop of its own in the lab or a server of the university with the free database
PostgreSQL. Existing data moves along, and every computer can work alone again later.

## Learn the program

The start page shows the steps of a study and marks the next one. The help menu (**?**) has tours that point at
the real buttons, short guides of one or two pages, and the manual. **F1** opens the help for the current page.
The program and all help texts are in English and German.

![The start page with the signpost](bilder/en/startseite.png)

## What it does not do

* It runs on Windows 10 and 11 only.
* It supports the g.tec Unicorn and smartwatches. Other EEG devices work only if they send through LSL.
* It does not clean EEG data. Band power is a rough overview without filtering and without artefact removal.
* It has no cloud. It cannot be reached from the internet; tablets and further lab computers work in the same network.
