# What the EEG Framework can do

Deutsch: [FEATURES.de.md](FEATURES.de.md)

This page shows what you can do with the EEG Framework, ordered by task. The line in italics below each heading is the
way in the menu. The [manual](MANUAL.md) explains the steps one by one. What the program cannot do is [at the
end](#what-it-cannot-do).

## Plan a study

*Prepare → Studies*

A study has its groups, appointments, subjects and devices. Every group goes through its appointments in a fixed
order. So two groups can go through the same parts in a different order. You create the subjects all at once, and if
you like, the program distributes them randomly and evenly over the groups. A study can be copied without its subjects
and sessions, e.g. for a pilot or a follow-up study.

![The design of a study: every column is a group](images/en/study.png)

## Build an appointment from ready-made parts

*Prepare → Appointments*

An appointment is the sequence of pages a subject goes through in one sitting. A page is made of components: text,
questionnaire, presentation, pictures, sound or video, document with reading confirmation, device setup, upload of a
recording or a task of your own. While you build, you see on the right at once what the subject sees. You add
ready-made questionnaires, texts, markers, eight tasks such as oddball or Stroop and two complete experiments with
**From a template …**.

You can use the same questionnaire before and after a measurement, for example. The program stores both sets of
answers separately. A question can be set to appear only after a certain answer to another question.

![An appointment with its pages and the view of the subjects](images/en/appointment-design.png)

## Run a session

*Run → Sessions*

You choose the study and the subject, the next appointment is already filled in. The program then leads through the
session page by page, without a menu and with a progress bar. It saves the answers at every change of page. An
interrupted session continues at the same place with *Resume*. You write notes without leaving the page, and at the end a
button leads to the next subject. In subject mode, the window can only be left with the PIN or the password.

![The page Sessions](images/en/start-session.png)

## Show stimuli and set markers

*Run → Presentation*

The presentation plays a playlist of pictures, sounds and videos. For every stimulus it sends a marker to the EEG
recording. Before the start, a pre-check shows what is still missing. With two screens the subject gets a separate
window that shows only the stimuli.

You fix the course once while planning, e.g. pauses, transition markers or an order that is mixed anew for every
session. It is then locked in the presentation. If a session differs from it after all, the report says so.

![Presentation with stage, film strip and panels](images/en/presentation.png)

## Record EEG and pulse

*Run → Devices & recording*

You choose in the presentation what is recorded. Several at once are possible:

* **Simple:** The Unicorn Recorder records the EEG and receives the markers. The program shows the pulse of a watch
  live and saves it with the session.
* **Without EEG:** Only pulse and markers are recorded.
* **Everything in one file:** Through LSL, a common time base for measuring devices, LabRecorder records EEG, markers and
  further devices in one XDF file. LabRecorder comes with the setup, and the program starts and stops it.

The program itself reads recordings of the Unicorn Recorder (CSV and BDF) and EDF files of other devices after the
upload. With one click you see the signals of any device that sends over LSL live.

![Devices & recording with the pulse of the last minutes](images/en/live-heart-rate.png)

## Let subjects answer on their phone or at home

*Run → Sessions* and *Run → Questionnaire for at home*

**On their own phone:** An invitation with a QR code opens exactly one questionnaire, without an account. With
self-registration a whole group scans the same QR code, gives consent and waits until the team accepts them.

**At home:** The program makes a file with the questionnaire of an appointment, and you send it by e-mail. The subject
fills it in in the browser, without an account and without the internet, and sends an answer file back. The program
reads the answer into the session. The file holds only the identifier of the subject, never the name. For many
subjects it adds finished e-mail drafts. In the lab network or under a public address, you can also get a table with
one link per subject instead of the files.

![Questionnaire for at home](images/en/questionnaire-at-home.png)

## Look at every session

*Run → Sessions*

The list shows which sessions are in progress or completed and who is up next. For every session you see which pages
are filled in, which recordings there are and whether there were problems. From here you open and print the report of
a session, a subject or an appointment. If a session ran under the wrong identifier, you assign it with all its data to the
right subject.

![The report of a session](images/en/report.png)

## See how the study is going

*Evaluate → Study evaluation*

Here you see the progress per subject and appointment. For every question, the page shows the number of answers, mean,
spread and distribution per group and appointment, for the measurements the mean pulse or the EEG band power per
stimulus. Every table can be saved as a CSV file.

![Study evaluation: progress](images/en/analysis.png)

## Build your own analysis

*Evaluate → Analysis builder*

You put an analysis together from blocks, from top to bottom: load data, filter, calculate, summarise, join two
tables, draw a chart, run a statistical test. Under every block a small table shows the result. You can choose t
tests, rank tests, one-way ANOVA, the chi-squared test and Cronbach's alpha. Everything else you calculate with the
CSV file in JASP, R or SPSS. **Save as report** writes the whole analysis into one file.

Add-ons do what the builder cannot do. An AI can write them for you. Add-ons calculate with a table, with files of
other programs or with the recordings themselves, e.g. for the P300 or heart rate variability. If you like, they use
Python with MNE, SciPy and NeuroKit2 ([Add-ons for recordings](guides/analysing-recordings.en.md)).

![An analysis in the builder](images/en/analysis-builder.png)

## Export and import data

*Evaluate → Export* and *Evaluate → Import data*

You export the answers as an Excel or CSV file, with one row per session, per subject or per answer. An explanation of
the columns gives the question and the meaning for every number. The ZIP also contains device setups and recordings.
If you like, you get the recordings as a BIDS dataset, a common folder structure for brain research data. The tables
contain no names and no dates of birth.

The import reads lists of subjects, paper questionnaires and online surveys from CSV or Excel. If the columns have
other names, you assign them in the app. Before it saves anything, it shows the old and the new value for every row.
An import can be undone.

## Decide who may do what

*Administration → Accounts & roles*

An account has one or more roles, and every role has rights per area. A study role applies to one study only. Subjects
can get an account too. It shows only their own appointments and data.

For every role you can require a second factor at login, which is a code from a free app on the phone, or limit the
login to the lab network. Signing in with the university account (Shibboleth) is prepared, the IT department has to
set it up.

![Roles and their rights](images/en/roles.png)

## Keep the data safe

*Administration → Backups*

All data stays on the computer, in one single data folder. The program backs it up at the start (once a day by
default) and before every update. You restore a backup on the same page.

## Work with several lab computers

*Administration → Server & computers*

Normally every computer works on its own. With a server in the same network, several lab computers share studies,
subjects and sessions. The server is a laptop in the lab or a computer of the university with the free database
PostgreSQL. Existing data moves along, and every computer can work alone again later.

## Learn the program

The start page shows which steps of a study are done and which one is next. In the help menu (**?**) you find tours
that point at the real buttons, short guides of one or two pages, and the manual. **F1** opens the help for the
current page. The program, the short guides and the manual are available in English and German.

![The start page with the signpost](images/en/start-page.png)

## What it cannot do

* It runs only on Windows 10 and 11.
* It supports the g.tec Unicorn, smartwatches and chest straps. Other EEG devices only work if they send over LSL.
* It does not clean EEG data. Band power is a rough overview without a filter and without removing artefacts.
* It stores nothing in a cloud. It can only be reached from the internet if the IT department sets up a public address
  for it. Otherwise tablets, phones and further lab computers must be in the same network.
