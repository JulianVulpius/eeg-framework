# EEG Framework manual

This manual explains every page of the app, ordered by the tasks in a lab. Installation:
[`INSTALLATION.en.md`](INSTALLATION.en.md). Data protection (German): [`datenschutz.md`](datenschutz.md). Your own
components: [`addons.md`](addons.md). For developers: [`DEVELOPER.md`](DEVELOPER.md). Deutsch:
[`HANDBUCH.md`](HANDBUCH.md).

In the app, **?** → *Open the manual* opens this manual with a table of contents and a search. On every page,
**F1** opens the matching chapter in a drawer beside the page.

---

## Getting started: the way to the first study {#einstieg-der-weg-zur-ersten-studie}

This chapter is for everyone who uses the app for the first time. The [glossary](#glossar) at the end explains
unknown words.

![The start page with the signpost: it shows the steps of a study and the next step](bilder/en/startseite.png)

**Four helpers:**

| Help | Where | What for |
|---|---|---|
| **Signpost** | Start page (click *EEG Framework* at the top left) | Shows for your study what is done and what comes next. One click takes you to the right page. |
| **Help for this page** | Key **F1** or **?** at the top right | Opens the chapter of this manual for the current page in a drawer beside the page. The page and what you have typed stay as they are. |
| **Tours** | **?** at the top right | Point at the real buttons and wait at important steps until you have done them yourself. *Explain this page* shows what the current page can do. In the *learning path* you build a small study yourself, from the first question to your own analysis. Its entries start with “Learning path”, and one click removes them again. |
| **Short guides** | **?** → *Short guides* | One or two pages to read, download and print, e.g. *The first study* or *Measuring with Unicorn and a watch*. The same page also has the whole learning path and the keyboard shortcuts. |

**The way in eight steps:**

1. **Start the app.** Choose **EEG Framework** in the Start menu (or the icon on the desktop). A separate window
   opens, first with the start page, then with the app. Log in there. Closing the window ends the program. If the
   entry is missing, the program is not installed yet: [`INSTALLATION.en.md`](INSTALLATION.en.md).
2. **Practise first.** At the first login the app offers the **learning path**. It takes about 40 minutes, and you
   can do it in stages. **?** → *Explain this page* shows what a single page can do. You get ready-made
   questionnaires, texts and markers with **From a template …** at the top of the pages *Forms*, *Components* and
   *Marker groups* ([chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
3. **Define the procedure.** First write down on paper what happens at one appointment, step by step (welcome,
   consent, questionnaire, measurement, closing). In the app this becomes an **appointment** with **pages**, and on
   them **components** (a text, a questionnaire …). Then create the **study**. In the tab *Design* every column is
   a **group** with its appointments. Type in a new appointment there. A click on its name opens it. Details:
   [chapter 3](#3-eine-studie-aufbauen-studienleitung), questionnaires:
   [chapter 4](#4-formulare-und-zusatzangaben). It is faster with **From a template …** in the design, which
   creates a complete appointment
   ([chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
4. **Add subjects.** In the study, **Add subjects** (tab *Subjects*) creates as many at once as you need and
   distributes them over the groups. They get identifiers such as `P-001` instead of names. A subject without a
   group cannot start a session.
5. **Choose devices** (only if you measure). In the design of the study, click *Device* at the appointment and
   choose the Unicorn EEG or the smartwatch. Both are there from the start, the *Unicorn Hybrid Black* with its
   eight channels in the right order. You can change them under *Administration → Lab lists → Device models*.
   *Devices & recording* shows whether a device is connected and sends data.
6. **Rehearse.** Go through everything once with yourself or someone from the team, in the lab and with the real
   devices. Only then invite the first subjects.
7. **Run the sessions.** Under *Run → Sessions* choose study and subject, start, and go through page by page. The
   app saves each time you change the page. Details: [chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung).
8. **Evaluate, export, back up.** *Evaluate → Study evaluation* shows progress and answers, *Evaluate → Export*
   creates files for Excel, SPSS, JASP or R ([chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import),
   [chapter 7](#7-auswertung)). Make a backup at the end of every day of measuring:
   [chapter 9](#9-sicherung-und-wiederherstellung).

The signpost shows steps 3 to 5, 7 and 8 with their current state: *Done*, *Next*, *Open*. You can fold it, and the
app remembers that.

**When something does not work:**

* Press **F1** first. The chapter for the page usually explains what is missing.
* Read a message of the app to the end. It says what did not work and why. The most common ones are in
  [chapter 12](#12-haufige-fragen).
* Answers are not lost when the window is closed. An interrupted session continues at the same place.
* If it is still unclear, note the page, your last click and the text of the message (a photo of the screen is
  enough). Pass that on to the person who looks after the program.

## How do I …? {#wie-mache-ich}

The most common tasks and where to find them in the app. Even faster: press **Ctrl+K** and type a few letters.

| I want to … | Where in the app | More |
|---|---|---|
| start or end the app | Start menu → **EEG Framework**. Close the window to end it | [Chapter 1](#1-erste-schritte) |
| practise without risk | **?** → *Explain this page* or *Next up* (practice study) | [Chapter 1](#1-erste-schritte) |
| build everything myself once, from scratch | **?** → *Tours* → learning path, afterwards *Clean up the learning path* there | [Chapter 1](#1-erste-schritte) |
| use ready-made questionnaires, texts or markers | **From a template …** on *Forms*, *Components*, *Marker groups* | [Chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| set where messages appear, text size or density | account at the top right → *Appearance & handling* | [Chapter 1](#1-erste-schritte) |
| use the app in full screen | button with the four corners at the top right or **F11** | [Chapter 1](#1-erste-schritte) |
| see all keyboard shortcuts | key **?** (not while typing) or **?** → *Keyboard shortcuts* | [Chapter 1](#1-erste-schritte) |
| see what to do next | Start page → **Signpost** | [Getting started](#einstieg-der-weg-zur-ersten-studie) |
| create a new study | *Prepare → Studies* → **New study** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| use a ready-made appointment (whole experiment) | *Prepare → Appointments* → **From a template …** | [Chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| use an existing study as a template | *Prepare → Studies* → menu **⋯** → *Create a copy* | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| show a text or a consent form | *Prepare → Appointments* → open the appointment → **New component** (text, or document with reading confirmation) | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| build a questionnaire | *Prepare → Questionnaires* → **New form**, then in the appointment as the component “questionnaire” | [Chapter 4](#4-formulare-und-zusatzangaben) |
| give a questionnaire to another lab or use one of theirs | *Prepare → Questionnaires* → menu **⋯** → *Save as file*, in the other lab *Form from file …* | [Chapter 4](#4-formulare-und-zusatzangaben) |
| let “None of these” or “Prefer not to say” stand alone | question of the type multiple choice → *Options that stand alone* | [Chapter 4](#4-formulare-und-zusatzangaben) |
| define the procedure of an appointment | *Prepare → Appointments* → click its name | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| form groups (e.g. control and intervention) | Open the study → tab *Design* → **New group** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| create subjects and add them to the study (also many at once) | Open the study → tab *Subjects* → **Add subjects** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| let subjects register themselves (QR code) | Open the study → tab *Subjects* → **Self-registration** | [Chapter 10](#10-laborbetrieb-im-netzwerk) |
| understand what the lab lists and categories are for | help menu (**?**) → tours *Lab lists* and *Categories*. A sentence above every list explains it too | [Chapter 3c](#3c-laborlisten-und-kategorien) |
| show pictures, sounds or videos | *Prepare → Stimuli* → **Add several**, putting them into a playlist right away | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| write markers into the EEG | *Prepare → Markers*, they are sent in the *Presentation* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| check whether EEG or smartwatch send data | *Run → Devices & recording* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| start LabRecorder | button *Start LabRecorder* in the presentation or under *Devices & recording* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| start or continue a session | *Run → Sessions* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| let the subject fill in alone | when starting the session: *Who fills in?* → *On this computer, locked* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| have a questionnaire filled in at home | *Run → Questionnaire for at home*: create the file, send it by e-mail, read in the answer | [Chapter 5a](#5a-fragebogen-fur-zu-hause) |
| see which sessions are still missing | Start page → signpost, or *Study evaluation → Progress* | [Chapter 7](#7-auswertung) |
| read or print a session | *Run → Sessions* → report | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| correct a wrong answer | *Run → Sessions* → menu **⋯** → *View or change answers* | [Chapter 12](#12-haufige-fragen) |
| enter paper questionnaires later | *Evaluate → Import data* | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| get data for Excel, SPSS, JASP or R | *Evaluate → Export* or the CSV buttons of the study evaluation | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| compare groups or appointments | *Evaluate → Study evaluation* | [Chapter 7](#7-auswertung) |
| back up or restore the data | *Administration → Backups* | [Chapter 9](#9-sicherung-und-wiederherstellung) |
| create an account for someone in the team | *Administration → Accounts & roles* → **New account** (with the right to do so) | [Chapter 8](#8-administration) |
| set rules for passwords and user names | *Administration → Settings → Security* | [Chapter 8](#8-administration) |
| set the look for the whole lab | *Administration → Settings → Look for everybody* | [Chapter 8](#8-administration) |
| hide unused parts (e.g. pulse of the watch, questionnaire for at home, EEG) | *Administration → Settings → Show and hide areas* | [Chapter 8](#8-administration) |
| check whether the installation is in order | *Administration → Test centre → System check* | [Chapter 8a](#8a-testzentrum) |
| work with a tablet in the lab | Start menu → *EEG Framework in the lab network (for tablets)* | [Chapter 10](#10-laborbetrieb-im-netzwerk) |

## 1. First steps {#1-erste-schritte}

**Starting and ending.** Choose **EEG Framework** in the Start menu (or the icon on the desktop). The program opens
in a separate window without address bar and tabs. A start page shows what is being started. As soon as everything
runs, the app appears. **Closing the window ends the program.** If you start it a second time while it runs, only
another window opens. If the start does not work, the start page names the step, the last messages and the file
with the details (folder `logs`). The window remembers the login separately from your browser.

**Program and data.** Database, media, recordings, backups and logs are in the **data folder**
(`%LOCALAPPDATA%\EEG Framework\Daten`; in the Start menu: *Open the data folder*), separate from the program. You
install a new version over the old one, and your data stays as it is. If you work on the program itself, use the
project folder with `setup.bat` and `start.bat`: [`DEVELOPER.md`](DEVELOPER.md).

* **Which version is running?** You find it at the bottom of the help menu (**?** at the top right) and under
  *Administration → Test centre → This installation*. That page also shows where the program and the data are.
* **Update:** When a newer version starts for the first time, it makes a backup before it changes the database
  (`eeg_backup_vor_update_…zip` in the folder `backups`). This backup is never deleted automatically. An **older**
  program does not start with the data of a newer version. It names the version you need and changes nothing.
* **In the Start menu** there are also *EEG Framework in the lab network (for tablets)*, *Open the data folder* and
  *Create a help package*.
* **Help package:** If something does not work, *Create a help package* collects the logs and technical details in
  **one** file on the desktop. Send it to the person who looks after the program. It does not contain the database,
  answers, media, recordings, passwords or settings. E-mail addresses are removed from the logs, but names of
  accounts and identifiers of subjects may appear. The file `README.txt` in the package says what is inside
  (`LIESMICH.txt` in a German installation). In the running app you get the package under *Administration → Test
  centre → Help and practice* → **Download the help package** (right *Settings: View*).
* **Demo study:** Under *Administration → Test centre → Help and practice* you can create the demo study
  “Emotionsstudie 2026”, create it anew or remove it (right *Settings: Edit*). It is best to use a practice
  computer, because the invented subjects appear among your own data.

**Without Edge and Chrome.** The separate window is the “app mode” of Microsoft Edge (part of Windows 10 and 11) or
Google Chrome. If both are missing, a black window opens and the app appears in your normal browser. Keep the black
window open. Closing it ends the program. Tablets in the lab network use their browser (chapter 10).

**Logging in.** At the very first start you create the first account, which may do everything. Further accounts are
created under *Administration → Accounts & roles*. Each gets a start password that has to be changed at the first
login. After several wrong passwords an account is locked for a short time, and after a longer time without
activity the app logs out. An administrator sets both, and the rules for passwords (length, digits, upper and lower
case letters, special characters), under *Administration → Settings*. While you type a new password, a list below
the field ticks off the rules that are met. The **eye** at the right of a password field shows what you typed. A
second click hides it again.

**Interface.** The menu on the left follows the order of the work. It only shows what your role may use:

* **Run:** *Sessions*, *Subjects*, *Presentation*, *Devices & recording* and *Questionnaire for at home*.
* **Prepare:** *Studies*, *Appointments* (with pages and components), *Questionnaires* (with questions and
  additional forms), *Stimuli* (with playlists) and *Markers*.
* **Evaluate:** *Study evaluation*, *Analysis builder*, *Import data* and *Export*.
* **Administration** opens with a click: *Lab lists* (locations, devices, categories …), *Accounts & roles*,
  *Settings*, *Backups*, *Log & e-mails*, *Server & computers* and *Test centre*.

If a menu entry has several pages, they are tabs at the top of the page. At the top right you find the **magnifying
glass** (quick search), **?** (help), **four corners** (full screen, leave it with a second click, **F11** or Esc),
the language and your account (password, PIN for the subject mode, *Appearance & handling*, light or dark, log
out).

**Appearance & handling.** Open your account at the top right → *Appearance & handling* (or the top of *My
account*). There you set:

* **where messages appear** (six places: at the top or bottom, left, centre or right),
* **how long** they stay (short, normal or long, errors always stay longer),
* the **text size** (normal, large, very large),
* the **density** (compact shows more rows on small screens),
* whether there are **animations**,
* whether lists show an **ID column** (the internal number of an entry, useful for questions).

You choose light, dark or the Windows setting in the menu under your name. *Show a sample message* shows at once
what it looks like. *Reset* sets everything back. The settings belong to your account and apply on every computer
you log in on. Close messages with the **cross**. While the mouse points at a message, it stays. If your lab has
set a standard (*Administration → Settings → Look for everybody*), it applies to everything you do not choose
yourself, and to the login page. *Reset* then goes back to this standard.

**Lists.** All lists work the same way:

* A click on the **name** opens the entry.
* **One search field** searches all columns. Next to it are filters, e.g. for the category, and the number of
  entries.
* A click on a **column** sorts, a second click reverses the order. Columns without any value are left out.
* The most common buttons are at the right of each row, everything else is in the menu **⋯**.
* The button at the top right names what it creates (**New study**, **New subject** …).
* The app remembers search and sorting until you close it.

Long lists first show 50 entries and a button for more at the bottom. The column **Creator** only appears when
entries come from more than one account. If the window is narrower than 900 pixels, the menu stays closed. The
button with the three lines at the top left opens it over the page.

**Deleting.** Before deleting, the app says what it deletes along with the entry. If an entry is still needed, the
app names the places, and one click takes you there.

**Keyboard shortcuts.** The key **?** (not while typing into a field) or **?** → *Short guides* → tab *Keyboard
shortcuts* shows all of them: Ctrl+K quick search, F1 help for this page, F11 full screen, Esc closes dialogs and
tours, arrow keys in tabs and lists. Below them, *Terms explained* opens the glossary beside the page.

**My studies.** If you work on several studies, the start page (click *EEG Framework* at the top left) lists them.
You see how many sessions are completed, what comes next, and whether someone is waiting to be accepted. The study
in which something happened last is at the top. The list shows studies that you created or in which you have a
study role. If you have none of your own, it shows all studies you may see. One click shows the signpost of the
study below.

**Signpost.** The start page shows the way for one study in five steps: *Define the procedure*, *Assign subjects*,
*Choose devices*, *Run the sessions*, *Evaluate and export*. The next step is large at the top. The others are one
line each and open with a click. Every step has its state (*Done*, *Next*, *Open*, *Optional*) with the numbers
(e.g. “Completed: 9 of 12”), buttons to the matching pages and *Read in the manual*. *Fold signpost* makes it
small, *Unfold signpost* brings it back. The app remembers both. Everyone who may open studies sees it. The
signpost only counts what is in the app. Whether your procedure makes sense, you find out when you rehearse.

**Help for this page.** **F1** or **?** → *Help for this page* opens the chapter of this manual for the current
page in a **drawer at the right edge**. The page stays as it is, even an open dialog with what you have typed. At
the top of the drawer you change the chapter. *Open the whole manual* shows the manual with table of contents and
search in a new window. **F1** once more or the **cross** closes the help. During a tour F1 has no effect.

**Language.** The app, the manual and the tours exist in English and German. Before the login, the language chosen
during the installation applies. Every account remembers its own language. You change it at the top right with
*Deutsch* or *English*. The first account takes the language in which the page was shown when it was created.

**Quick search.** **Ctrl+K** (or the magnifying glass at the top right) opens a search field. Type a few letters,
choose with ↑ ↓ and open the result with Enter. The search finds pages, studies, devices and subjects by their
**identifier**. It does not search for names of subjects on purpose.

**Saving.** There are three cases, and you can tell them apart:

* **Saved at once** is everything you build step by step: appointments, pages, forms and the design of a study. At
  the top it says *Everything saved*.
* **Settings, roles and your account:** After the first change, a bar *Not saved* appears at the bottom with
  **Save** and **Discard**.
* **Dialogs** save with their button. If you have already entered something and want to close the dialog (with Esc,
  the **cross** or a click beside it), the app asks first.

If you leave a page with unsaved changes or answers, the app asks as well.

**Error messages.** If something fails, the message names the reason: *The server cannot be reached* (close the
window and start again, on a tablet check that it is in the same network), *did not answer in time*, *not found*,
*too large* or *The server reports an error* (details in the file `backend.log` in the folder `logs` of the data
folder). If a page stops because of a program error, a note appears, and the error is in the log of the server
(lines with “Browser error”).

**Tours.** At the first login the app offers the **learning path** (and to everyone who may administrate, the path
*For the administration*). A click on the card starts the first tour. *Later* (also Esc or a click beside the
dialog) closes the welcome. Then a note points at the **?** at the top right, and the question mark pulses until
you have opened the help menu once. The help menu shows three things:

* *Help for this page*: the chapter of the manual,
* *Explain this page*: a short tour of the current page,
* *Next up*: the next tour of the learning path with its progress (“3 of 15 done”).

Below them you get to the *Tours*, the *Short guides* and the manual.

A tour consists of steps. Every step highlights an element and explains it. Steps with a pulsing dot wait for your
action (e.g. “choose a study”) and then go on by themselves. If you had already done it before the step came, the
step says *This is already done*. Then *Next* goes on. *Skip step* goes on without the action, the **cross** or the
Esc key ends the tour. The last step offers the next tour with *Go on with …*.

**?** → *Tours* (the page *Guides*, tab *Tours*) shows the whole learning path. Finished tours have a tick, the
next one is marked. *Reset progress* removes the ticks. Every area also has a short tour that explains it: start
page, run a session, find sessions & reports, subjects, evaluation, analysis builder, import & export,
questionnaire for at home, build a study, lab lists, forms & additional data, categories, stimuli & playlists,
markers, presentation & markers, devices & recording, my account & display and administration.

**The learning path.** These 15 hands-on tours cover everything you need to do in the lab yourself: *Basics*,
*Create a questionnaire*, *Build an appointment* (an appointment with a page and a questionnaire, from the top
down), *Create the study* (with group and schedule), *Add subjects*, *Your first own session*, *Open a report*,
*Evaluation*, *Export data*, *Create a stimulus*, *Create a playlist*, *Take over markers*, *Play the presentation*
(without an EEG device), *Make a questionnaire for at home* and *Build your own analysis*. Together they take about
40 minutes, in stages. Every step waits until you have opened or saved the dialog.

You create **real entries**. The tours suggest names that start with “Learning path” (subjects: “LP-001”). **?** →
*Tours* → *Clean up the learning path* removes exactly these entries of your account again. First the app says what
it will remove. Entries with other names stay. Administrators have hands-on tours of their own: *Create a role*,
*Create an account*, *Set up security*, *Make a backup*. The app only offers tours whose entries your account may
create.

**Practice study.** **?** → *Tours* → *Create practice study* (or automatically the first hands-on tour) creates a
small study only for your account: “Übung: Studie (your name)” with one group, one appointment (welcome and a short
questionnaire with a scale, a number, the multiple choice “Koffein heute” and text), two practice subjects
(`UEB-…`) and one finished session. Other accounts do not see it. *Delete practice study* removes it with
everything you did in it.

## 1a. Short guides {#1a-kurze-anleitungen}

**?** → *Short guides* opens the page *Guides* with three tabs: *Short guides*, *Tours* (the learning path with the
practice study) and *Keyboard shortcuts*. Each short guide is one or two pages long: **First installation**, **The
first study**, **Measuring with Unicorn and a watch** (EEG with the Unicorn Recorder, pulse from the watch, without
LSL), **Building your own analysis**, **Creating add-ons with AI**, **Add-ons for recordings**, **Two ready
experiments** and **Several lab computers with one server**.

* **Read** shows the guide in the app. *To the page in the app* takes you to where you need it.
* **Download** saves it as one file that opens with a double click in every browser. You can pass it on by e-mail
  or on a USB stick.
* **Print / save as PDF** prints the guide alone, without the menu. For a PDF file, choose *Save as PDF* as the
  printer in the print window.

The guide **First installation** is also a file next to the setup file: `EEG-Framework-Installation-Guide.html`
(German: `…-Anleitung.html`).

**From this lab.** Below the guides that come with the program are those of your lab, for example: Where are the
caps, whom do you ask, what applies in the measuring room? Everyone who works with the app can read and download
them.

* **Who may write:** Under *Administration → Accounts & roles → Roles* there is the area **Guides of the lab**.
  With *Edit* you write guides and see drafts, with *Delete* you remove them. The role *Studienleitung* has *Edit*
  from the start, administrators may do everything.
* **Writing:** **Write your own guide** shows the text on the left and the result on the right. Plain text with a
  few signs is enough: two hash signs before a heading, a hyphen before a list item, a number with a full stop
  before a step. There is a small help below the field. A new guide starts with an outline that you overwrite.
* **Publishing:** Without the tick *Visible for everybody* a guide stays a draft.
* Do not write names or data of subjects into it.

## 2. Roles at a glance {#2-rollen-im-uberblick}

| Role | Typical tasks | Most important areas |
|---|---|---|
| **Administration** | accounts, roles, settings, backups, audit log | everything |
| **Study lead** | build studies, forms, stimuli, subjects | studies, forms, stimuli, subjects, evaluation |
| **Experimenter** | run sessions, create subjects, presentation, recordings | sessions, presentation |
| **Evaluation only** | read reports, export, evaluate | sessions (view only), export, evaluation |
| **Subject account** | fill in questionnaires, look at own data | *My data* |

These roles are a start. You can change them and create your own. Every area has four levels (none, view, edit,
delete). A **study role** gives rights for one study or one group only, e.g. “experimenter only in study A”.

**Finer settings.** The role editor shows the areas in two tables, *Work in the lab* and *Administration*, with one
row per area. *Show explanations* says what belongs to each area.

* The administration consists of separate areas: *Accounts*, *Roles*, *Settings*, *Show and hide areas*, *Backups*,
  *Audit log and outbox*, *Test centre*. So someone can make backups without managing accounts.
* *Analysis builder*, *Add-ons*, *Devices & recording* and *Import data* are separate areas as well.
* *Add-ons with access to recordings* has the same level as the *Analysis builder* until you set its own. With
  *View* someone evaluates recordings with an add-on, with *Edit* they add such add-ons.
* Under *Studies*, **Set the parts of a study one by one** opens one row per part of a study: Details, Appointments
  of the study, Groups, Schedule per group, Subjects of the study, Devices of the study and, behind *More*, Logo &
  poster, Media gallery, Staff, Study roles. A part without its own level has the level of the area *Studies*.
  *View* shows it, *Edit* changes it, *Delete* removes entries in it. It is the same for the study roles of a
  study.
* For *Sessions* and *Subjects*, **own only** limits the level to entries that someone created themselves. This
  holds everywhere, also for recordings, import, export, evaluation and files.

Nobody can give out more rights than they have. Higher levels are locked in the editor, and the server refuses them
too. An account with more rights than your own cannot be changed either, e.g. its password. Whoever has the level
*Edit* in the area *Roles* may create roles, change them and copy them with **Copy as new role**, even without being
an administrator. Under *Administration → Accounts & roles* you can give every role of an account a date **Valid
until** (empty means no end). After that the role gives no more rights. The same works for the staff of a study.
The eye in the row of an account shows all rights of that person together: roles with their end, the level per area
and the study roles.

**Sign-in per role.** Below the table of rights you set for every role, the administrator too:

* **Signing in allowed:** *from anywhere*, *only from the lab network* or *only at the computer itself*. You set
  which networks belong to the lab under *Administration → Settings → Access in the lab network*. Signing in at the
  computer itself always works, so nobody locks themselves out.
* **Require a second factor:** Everyone with this role sets up an authenticator app at the next sign-in
  ([chapter 8](#8-administration)).

## 3. Building a study (study lead) {#3-eine-studie-aufbauen-studienleitung}

**Terms.**

![A study, tab “Design”: every column is a group with its appointments from top to bottom](bilder/en/studie.png)

* **Study:** your project with period, place, groups, appointments, subjects and team.
* **Group:** the subjects who go through the same appointments, e.g. “control” or “intervention”. Every group has
  its own order, and a crossover is possible.
* **Appointment:** the sequence of pages a subject goes through in one sitting, e.g. “preliminary talk” or
  “measurement A”.
* **Page:** groups components and defines who sees it: everyone, only the subject or only the study team.
* **Component:** one element of a page, e.g. text, questionnaire, presentation, pictures, sound or video, document
  with reading confirmation, device setup, upload of a recording or your own add-on.

**A study in five tabs.** *Prepare → Studies* → **New study** asks for name and period and then opens the design.
Click the name of an existing study to open it.

* **Overview:** the signpost of this study with what is done and what comes next.
* **Design:** every column is a group, with its appointments from top to bottom.
    * The search field at the bottom of the column adds an appointment. If it does not exist yet, a new name
      creates it.
    * A click on the appointment opens it, the arrows change the order.
    * An appointment without pages says so, and **Add pages** takes you straight there.
    * *Device* sets what you measure with at this appointment. A click on the device shows channels and settings.
    * **New group** adds another column. If you create no groups, all subjects belong to one.
* **Subjects:** who takes part, in which group and how far they are.
    * **Add subjects** picks existing ones or creates new ones, also many at once. The first identifier (`S-041`)
      and the number (200 at most) become `S-041`, `S-042` and so on. You take over a list from Excel there with *Read
      in a list*.
    * You choose the group, or the app distributes all of them randomly and evenly. **Randomize** distributes
      subjects who are already in the study. It suggests all without a group.
    * In the list, the field *Group* changes the assignment at once. To change several subjects, tick their boxes.
* **Team:** staff with study roles that only apply in this study.
* **Details & media:** name, period, place, description, logo, poster and media gallery.

![Add subjects: twenty new ones at once, distributed randomly across two groups](bilder/en/probanden-hinzufuegen.png)

**Building an appointment.** Click an appointment in the design of the study or under *Prepare → Appointments*. It
opens on its own page. On the left are the pages in their order with their components, on the right is the chosen
page as it appears in the session.

![An appointment with its pages and the view of the subjects](bilder/en/termin-aufbauen.png)

* **New page** at the bottom creates a page, the search field next to it inserts an existing one.
* **New component** asks what to show: text, questionnaire, presentation, pictures, document … You upload pictures
  and documents in the same dialog. The app suggests the name.
* **Pictures, sound or video** takes one file or several pictures. With several pictures you choose whether they
  appear as a grid or as a slideshow.
* A click on a component changes it. A new questionnaire is empty at first. **Add questions** beside it opens it,
  *Back* returns to the appointment. Later the menu **⋯** takes you to its questions.
* The arrows change the order. With the menu **⋯** you take pages or components out. They stay in the lists *Pages*
  and *Components*.

Every change is saved at once. If a page also belongs to other appointments, the app says so. Changes to its
components then apply there as well.

**Asking the same before and after.** Simply put the same questionnaire on two pages of the appointment. Every page
stores its own answers. Report and export add the name of the page, e.g. *Mood · Before* and *Mood · After*. So
give the pages different names. The same goes for uploads, documents with reading confirmation, presentations and
add-ons.

**Preview.** The menu **⋯** in the lists *Appointments*, *Pages* and *Components* (and at every appointment in the
design) shows the content as the subject sees it in the session, for appointments page by page. You can try
everything, nothing is saved. Device setup and upload appear as placeholders. You start an add-on with **Try it**.

**Recommended order.**

1. Create the study. Type the appointments into the design and add groups if you need them.
2. Open every appointment and create pages and components. Questionnaires:
   [chapter 4](#4-formulare-und-zusatzangaben).
3. Choose the devices at the appointment if you measure.
4. Add subjects and distribute them over the groups.
5. Go through everything once with a test subject.

**Important:** When a session starts, the pages of the appointment are **frozen**. Later changes to pages,
components or forms do not affect sessions that have already started. So reports always show what the subject
really saw.

**Copy instead of building anew.** In the lists of components, pages and appointments, *Create a copy* (menu **⋯**)
makes an independent copy (“name (Kopie)”). The original stays as it is. The copy of a page or an appointment uses
the same components or pages.

In the list of studies, *Create a copy* copies the **structure** of a study under a new name: description, place
and period, appointments, groups with their procedure, devices with their settings, study roles, gallery and the
forms of the study. Subjects, sessions, recordings and staff are **not** copied. The new study starts empty, e.g.
for a follow-up study or a pilot run. You need the right *Studies: Edit*. The copy is listed in the audit log.

**Preview of a text component.** While you edit a text component, *Preview: how the text looks in the session*
below the editor shows how the subject will see it.

**Stimuli and playlists.** Under *Prepare → Stimuli* there are pictures, sounds, videos and tasks with their
duration. Every stimulus can have its own start code.

* **Add several** takes many files at once. Name and kind come from the file, the duration applies to all pictures.
  If you like, everything goes into a playlist right away.
* A **playlist** puts stimuli in order, also of different kinds. When you create a single picture or sound, **Use
  the sample picture** or **Use the sample tone** makes a simple file to try things out.

**Markers.** Under *Prepare → Markers* a **marker group** holds everything a presentation sends. **New marker** in
the dialog of the group creates a single point in time or a section with start and end. The app suggests the next
free value. You enter keys for markers by hand in the row.

**Presentation in an appointment.** The component *Presentation* connects an appointment with a playlist and a
marker group. In the session, the experimenter opens the presentation with it, and session, playlist and markers
are already chosen. Back in the session, it says whether everything was shown.

**Set the course** in the same dialog defines how things are shown: mix the order for each session, transition
markers, wait after each stimulus, square for the photodiode and pause. It then runs the same way for every
subject. If you leave it open, the experimenter sets the course before every start. With a mixed order every
session gets its own order. It stays the same even if you open the presentation again, and the report lists it.

**Add-ons.** An add-on is your own task (e.g. a reaction time test) in one HTML file. The app gives you a template
with which an AI can write the add-on. Check it in the test window before you use it. Details:
[`addons.md`](addons.md).

## 3b. Ready content: questionnaires, texts, markers, tasks and experiments {#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente}

The app comes with ready-made parts to start with. You find them where you need them:

| Where | Button | What there is |
|---|---|---|
| *Prepare → Questionnaires* | **From a template …** | the seven ready questionnaires |
| *Prepare → Appointments → Components* | **From a template …** | welcome, instruction, goodbye, consent (sample), the eight ready tasks |
| *Prepare → Markers* | **From a template …** | standard markers, markers with disturbances |
| *Prepare → Appointments* or study → tab *Design* | **From a template …** | the two ready experiments (a whole appointment each) |

Tick what you want and click **Add**. Afterwards they are ordinary entries that you can change, rename or delete.
Nothing is created twice: What is already there says *already there*. If you add a template a second time, your
changes stay. Everyone who may create entries on the page sees the button.

| Template | What it creates |
|---|---|
| Demographics | form: age, gender, handedness, education, first language, glasses |
| Condition before the measurement | form: sleep, tiredness (scale), caffeine today (multiple choice), last meal, medication |
| How it went | form: effort and concentration (scales), discomfort, comment |
| EEG protocol for the experimenter | form: cap size, signal quality before the start, room temperature, disturbances |
| Before an EEG measurement | form: neurological condition, regular medication, writing hand, vision aid, hair without hair products, metal at the head, alcohol, nicotine |
| Sleep last night | form: hours of sleep (last night and usual), minutes to fall asleep, how often woken up, sleep quality and how rested (scales) |
| How I feel right now (short) | form for before and after a measurement: relaxed, comfortable, tired, each on a scale from 1 to 10, shown as a small table in the session |
| Informed consent (sample) | a text with placeholders and a questionnaire with the required question “I agree to take part” |
| Welcome, instruction, goodbye | three texts |
| Standard markers | marker group: stimulus, transition and pause (start and end, values 1 to 6), already set up for the presentation, plus key M for a manual marker (value 9) |
| Markers with disturbances | marker group: the standard markers and keys for disturbances (B movement, G noise, V visual, S other, E end of the disturbance, values 91 to 94 and 99). The analysis builder can leave these times out (chapter 7a) |

The names start with “Template: …” and come in the language of your account. Replace the sample consent with the
text that your ethics committee has approved. The questions are general and were written for this project. You
enter published questionnaires with a licence yourself. For texts and consent you need the right *Studies: Edit*,
for forms *Forms: Edit* and for markers *Markers: Edit*. You can create a whole example study with
pictures, subjects and sessions under *Administration → Test centre → Help and practice* (only on a practice
computer). The keys for disturbances work in the presentation of the stimuli, not while an add-on task is running.

**Ready tasks.** Under *Components → From a template …* there are eight ready tasks. **Add** creates a component of
the type add-on (“Template: …”) that you put on a page like any other component. Every task sends its markers
itself and saves its results as answers. It also saves every single trial as a list (“single values”). The analysis
builder turns this list into rows with *Reshape → Unpack a list*.

| Task | What it does | Markers |
|---|---|---|
| Resting EEG (eyes open / eyes closed) | fixation cross, eyes open and closed in turn, a tone at each change | 21, 22, 29 |
| Breathing guide | a circle grows and shrinks in the rhythm of breathing, e.g. 6 breaths per minute | 71, 72, 73, 79 |
| Oddball (tones) | frequent and rare tones, press the space bar at the rare ones or count them silently | 31, 32, 33 |
| Go/No-Go | press at the green circle, not at the orange square. Result: hits, false alarms, reaction time | 41, 42, 43 |
| Stroop (colour and word) | colour words written in a matching or a different colour. Result: difference of the reaction times | 51 to 54 |
| n-back (letters) | press when the letter is the same as n steps before (n = 1 to 3) | 61, 62, 63 |
| Rate and rank stimuli | pictures and sounds one after the other, a rating and up to three more questions after each, a ranking to drag at the end | 80 to 84, 89 |
| Paired comparison | always two stimuli against each other: Which one do you like better? Result: a ranking and how consistently someone judges | 85, 86 |

* You change durations, counts and texts in the component. With **Test run** you try the task without saving
  anything. Subjects see it in the language of the app. The settings in the component are in German.
* “Rate and rank stimuli” and “Paired comparison” need pictures or sounds. Upload them in the component
  under *Images and sounds for the add-on*. The order of the stimuli is random, as assigned or **taking turns**:
  every session starts one stimulus later. That balances the position of the stimuli. It is not a fully
  counterbalanced design.
* The markers are made in the browser at the moment a stimulus appears or a tone starts. That is enough for whole
  sections. For event-related potentials that have to be right to the millisecond, you need a lab setup that
  measures the delay of screen and sound.
* You need the right *Studies: Edit*.

**Ready experiments.** Under *Prepare → Appointments*, **From a template …** offers two whole experiments: **Alpha
with eyes closed** and **Comparing stimuli**. **Add** creates an appointment “Template: Experiment …” if it does
not exist yet. You add it to a study like any other appointment (study → tab *Design*). The appointment has a
welcome, a short question about how the person feels, the device setup, the task and a page for the recording that
only the experimenter sees. “Comparing stimuli” also asks how the person feels afterwards. The app creates the task
and the form too if they are missing. You set groups, devices and subjects in the study. For the analysis, the
analysis builder has a template with the same name, and under *New analysis* there are practice templates with
invented data. You need the rights *Studies: Edit* and *Forms: Edit*. The guide **Two ready
experiments** shows it step by step.

## 3c. Lab lists and categories {#3c-laborlisten-und-kategorien}

**Lab lists** (*Administration → Lab lists*) apply to all studies. You create an entry once and then only choose
it. A sentence above every list says what it is for.

| Page | What for | Where it is used |
|---|---|---|
| Locations | rooms or labs where you measure | details of a study, sessions, reports |
| Device models | devices with their EEG channels in the order of the device and default settings | design of a study, component *Device setup* |
| Manufacturers | manufacturers of the device models | device models |
| EEG channels | electrode positions, e.g. Fz, Cz, Pz (10-20 system) | device models |
| Frequency bands | the bands of your lab, up to 12, they may overlap | reports, study evaluation and analysis builder, see below |
| Biosignal types | e.g. heart rate with its unit. The unit is stored with every recording | biosignal recordings, e.g. from the smartwatch |
| Categories | labels for order, see below | every entry with the field *Category* |

**Frequency bands.** The switch *Calculate the band power with the frequency bands of the lab* above the list
decides what the app calculates with. If it is off, the bands are delta 1 to 4, theta 4 to 8, alpha 8 to 13, beta
13 to 30 and gamma 30 to 45 Hz. If it is on, your list applies. *Relative* then means the share of the power
between the lowest and the highest band edge.

**Subjects** have their own page (*Run → Subjects*) and their own right, because their details are personal data. A
click on the identifier opens everything about a subject: *Details* (name and date of birth are optional), *Notes*
and *Account*. An identifier is enough.

Locations, manufacturers, frequency bands, channels and subjects can have their own additional forms, e.g. “Room
temperature” for a location ([chapter 4](#4-formulare-und-zusatzangaben)).

**Categories** (*Administration → Lab lists → Categories*) are labels for order, e.g. “Pilot” and “Main study” for
studies. At the top of the page, *Categories for* sets what you sort. Every kind of entry has its own list. Above
every list it says what it sorts and where you choose the category, with a link there. The column *Used* counts the
entries with this category.

* You choose a category in the entry itself (field *Category*). Every list can be filtered and sorted by it.
* **Forms:** Here categories do more than sort. With them you set under *Additional forms* which entries get which
  forms and which of them are required.
* **Other recording:** Whoever uploads an other recording in a session (component *Recording upload*) has to choose
  one of these categories. Create suitable ones, e.g. “Video”.
* The box *Categories are required* above the list asks for a category for every new entry.
* Before deleting, the app shows which entries have the category.

The tours *Lab lists* and *Categories* in the help menu (**?**) show both on the real pages, as do *Subjects*,
*Stimuli & playlists* and *Markers*.

## 4. Forms and additional information {#4-formulare-und-zusatzangaben}

You can use a form in two ways: as a **questionnaire in the session** (component “questionnaire”) or for
**additional data (metadata)** on an entry, for example the handedness of a subject (see *Additional forms on
tables* below).

**Building a form.** Click **New form** under *Prepare → Questionnaires* and enter a name. The form opens on its
own page. The questions are on the left, the view of the subjects is right beside them.

![A form with its questions and the view of the subjects](bilder/en/fragebogen-bauen.png)

* **New question** first asks for the type and then only for what this type needs. The search field next to it
  takes an existing question. That keeps answers comparable across forms.
* Every question has the box **Required**. Required questions must be answered before the subject can go on.
* The arrows change the order. With the menu **⋯** you edit a question, copy it as a new one or take it out.
* **Show only if …** in the same menu makes a question depend on an earlier answer. *Which medication?* then only
  appears if *Medication today* was answered with *Yes*. This works after questions with choices, yes/no, a scale
  or a number and applies in this form only. A hidden question is not required and stores nothing. Its cell in the
  export stays empty. The condition works wherever you fill in the form: in the session, in the questionnaire for
  at home, when you set up a device and for extra information. Only the import from a table takes the answers as
  they stand there.
* If a question belongs to several forms, the app says so. A change then applies everywhere.

The app saves at once. In an appointment the form appears through the component *Questionnaire*. The tab
*Questions* shows all questions of all forms.

**The types of questions:**

| Type | Input in the session | Stored as | Limits |
|---|---|---|---|
| Text | text field | text | max. length |
| Whole number / number | number field | number | min / max |
| Yes/No | two buttons *Yes* and *No*, without a click the question stays unanswered | true / false, otherwise empty | - |
| Scale (Likert) | points, e.g. 1 to 5, with labels at the ends, from 12 points (e.g. 0 to 100) a slider | number | range (max. 101 points) |
| Single choice | one option | the option | - |
| **Multiple choice** | any number of options | list of the options | at least / at most ticked |
| Ranking | move options up/down or *This order is right* | list in ranked order, otherwise empty | - |
| **Date** | date field | `YYYY-MM-DD` | - |
| **Date and time** | date and time | `YYYY-MM-DDTHH:MM` | - |
| JSON | text field | JSON (e.g. results of an add-on) | - |

**Slider.** A scale with 12 or more points, e.g. 0 to 100, appears as a slider, in the session and in the
questionnaire for at home. It only counts as answered once someone has moved or clicked it. So nobody gives an
answer in the middle by accident. If several scales with the same points and labels follow each other, the session
shows them as a table. Sliders stay single.

**Options that stand alone.** Some options of a multiple choice rule out all others, for example “None of these” or
“Prefer not to say”. You tick these options in the dialog of the question. Choosing one of them clears all others,
and the other way round. A thin line separates them from the rest. The app also refuses an answer that mixes both
in an import. An example is the caffeine question in the practice study and in the template “Condition”.

**A form as a file.** *Save as file* (menu **⋯** in the row of a form) saves it with all questions, settings and
categories as `<name>.eeg-form.json`, without answers and without people. In another installation you open the file
with *Form from file …*. The app first shows what will happen to every question: **new**, **exists, used as well**
(same name, same settings) or **new, other name** (same name, other settings, then “Name (2)”). Only *Import*
creates anything. What already exists stays unchanged. The right to view forms is enough to save one. To import
one, you must be allowed to edit forms.

**Copy a form.** *Copy* in the same menu creates “Name (2)” with the same questions, required fields and category,
e.g. for a variant of a questionnaire. Both forms use the same questions, they are not duplicated.

**Additional forms on tables (metadata).** You can also attach forms to entries of other tables, e.g. to stimuli
(“valence”, “arousal”), places, studies, playlists, marker groups, manufacturers, channels, sessions and
**subjects** (e.g. handedness, vision aid). You set which table gets which form **category** under *Prepare →
Questionnaires → Additional forms*. There a category can also be **required**. Entries without such a form then
show a warning triangle in their table, and *Only incomplete* shows exactly these entries. The list of sessions
shows the note “required form”, and under *Data* there is the filter *Required form missing*.

In every table with additional forms:

* In the menu **⋯** of the row you can view, add and edit forms.
* **Filter:** search entries by answers (text contains, number greater or smaller, date before or after, option
  ticked). You connect several rules with AND or OR.
* **CSV:** all additional forms of the table as a file with one row per entry and one column per question (for
  multiple choice and ranking one column per option). You can change the file and read it in again with *Import
  data → Forms of a table*.

Only accounts with the right *Subjects* see forms of subjects. A subject with their own account sees theirs under
*My data*.

## 5. Running a session (experimenter) {#5-eine-sitzung-durchfuhren-versuchsleitung}

**Two ways to record.**

* *Simple:* The Unicorn Recorder records the EEG, the presentation sends every marker straight to it, and you
  upload the file in the session afterwards. The app stores the pulse of a watch or another signal in the session.
  You need neither LSL nor LabRecorder for this.
* *Everything in one file:* With LSL and LabRecorder, EEG, markers and further devices go into one XDF file with a
  common time base (*Devices & recording*). You need this when two devices have to match to the millisecond.

Both also work at once, and without EEG just as well, for example with pulse and markers only. You choose it in the
presentation, in the panel **Recording** on the right:

* **EEG with the Unicorn Recorder:** The panel shows where the markers go (standard: this computer, port 1000).
  *Send test marker* sends one marker to try it out. You must see it in the Unicorn Recorder. If the Unicorn
  Recorder runs on another computer or with another port, use *Change target*. When you upload the file in the
  session afterwards, the app reads it by itself (see chapter 7, *Biosignals*).
* **Pulse of the watch into the session:** The recording starts and stops with the presentation. A session has to
  be chosen for it. If the watch does not send yet, the pre-check points it out.
* **All devices into one file (LSL):** LabRecorder starts and stops with the presentation.

The markers are always in the log of the session, even if nothing is ticked.

If you never need LSL, hide *EEG & biosignals* under *Administration → Settings → Show and hide areas*. The
presentation then no longer offers an LSL recording.

**The procedure.**

![The page Sessions: start a new session at the top, all sessions with their state below](bilder/en/sitzung-starten.png)

1. **Start:** Under *Run → Sessions* choose study and subject at the top. If there is only one study, it is already
   chosen. **New** next to it creates a new subject, the next free identifier is already there. The next open
   appointment is already filled in, you can change it. *Who fills in?* decides where: *On this computer*, *On this
   computer, locked* (subject mode), *With a phone* (in the lab network) or *In their own account*. Place and *Show
   pages for* (everybody, subject only, experimenter only) are folded under *More*. With *locked*, *Subject only* is
   chosen there, so pages for the study team are left out. The list below is even quicker:
   *Up next* shows who is due with which appointment, with a button *Start*.
2. **Run:** The session shows one page after the other and nothing else but a bar for the progress at the top. What
   only the study team needs is at the top right under *Study team*: subject and group, *Stimulus presentation*,
   *Devices & recording* and *Pause*. The app saves the answers each time you change the page. An interrupted
   session is at the very top of *Sessions* under *In progress*. **Resume** opens it at the same place. The app
   shows invalid input and missing required questions at once. Decimals work with a point and with a comma (`7.5` or
   `7,5`), thousands without a separator (`1000`). If you close or reload the page with unsaved
   answers, the app asks first. If the subject already has a session at this appointment, choose *Resume* or
   *Delete & start over*. The latter deletes the answers. Recordings, device setups, reading confirmations and the
   logs of earlier presentations are kept.
3. **Presentation:** If the appointment has a component *Presentation*, **Open presentation** opens it with
   session, playlist and markers, and *Back to the session* takes you to the same place. If it has not been shown
   completely yet, *Continue* asks. If something is missing at the end of the session, the last page names the open
   pages. Otherwise open *Run → Presentation*, choose session, playlist and marker group at the top and click
   **Start**. There is more below under *The presentation*.
4. **All devices into one file (LSL)** (optional): LabRecorder writes EEG, markers and smartwatch into an XDF
   file. The app starts and stops the recording and assigns the file to the session. There is more below under
   *Devices & recording*.
5. **Device setup:** Note channel quality and changed settings in the session.
6. **Notes:** Write down incidents and deviations under *Sessions* (pencil) or in the report.

**The presentation.** The stage in the middle shows the stimuli. Below it is the playlist as a film strip. Every
picture shows its duration and marker code, and a red line shows where the run is. At the bottom are **Start** and
**Stop**, the time and a sentence that says what is running and what comes next.

![Presentation: stage, film strip and panels](bilder/en/praesentation.png)

* **Three choices at the top.** Session, playlist and marker group. While you type, the fields also search by
  study, subject and category. Without a session it is a test run. After the first run the app remembers which
  marker group and which markers belong to a playlist and fills them in the next time. If the appointment plans
  another playlist, the pre-check warns you. If several presentations are planned, **Another presentation** picks
  the next one that is still missing after the end.
* **Pre-check.** The stage shows what is still missing. A click on a line takes you straight there. An empty grey
  circle means that you still have to choose something. Red is a real problem (e.g. engine not connected). What is
  fine is folded below.
    * If a picture, sound or film cannot be loaded, its name is shown there and the start stays locked. A click on
      the line tries again.
    * If the participant would also see the controls, there is a yellow line. A click on it switches on full
      screen. You then find *Start* on the stage.
* **Panels on the right.** You open and close *Recording*, *Signals*, *Markers*, *Options*, *Schedule* and *Log*
  one by one. **Open all** shows everything at once, **Close all** tidies up again. The browser remembers what was
  open.
* **Options.** Here are the mixed order, transition markers, the wait after each stimulus (black screen), the square for
  the photodiode and the break. If the study has fixed the course, they are locked. **Change for this session**
  unlocks them, **As planned** restores the fixed course. The pre-check shows a difference, and the report names
  it.
* **Participant window.** The button on the stage opens a second window only for the participant. Drag it to the
  second screen and click into it once, then it fills the screen. The participant sees only the stimuli, without
  buttons and without a mouse pointer. You keep the controls and a small view. Before the start it says “We are
  about to start.”
    * If someone closes the window in the middle of a run, the stimuli continue in your window. A film goes on at
      the same place. The log notes it.
    * If the window is covered, the app warns you. The run goes on, but the participant sees nothing.
    * The experimenter clicks *Next Stimulus*. If the participant should click on themselves, use *Fullscreen*
      without the participant window.
    * With the participant window a marker comes a few milliseconds later and a little less evenly than without it.
      If every millisecond counts, use *Fullscreen* or check with the photodiode.
* **Sounds.** For a sound the stage only shows a note symbol. Only you see the name of the file, in the bar below.
* **Log.** Every marker is listed with its confirmation. If a film or sound does not start, the log and the bar
  below say so, and *Next stimulus* continues.
* **If the server is gone for a moment.** The presentation goes on, and the app saves the log as soon as the server
  is back. Leave the page open until then. If you leave it in the middle of a run, the app asks first.

**Devices & recording.** Here you connect watch and EEG, see their signals live and record without stimuli. The
page is built like the presentation: The stage shows the chosen signal large, below it every signal has a tile, and
at the bottom there is a single button, *Start recording*.

![Devices & recording: the pulse of the last minutes](bilder/en/puls-live.png)

* **Pulse.** On the left is the current value in large digits, below it mean, lowest and highest value. On the
  right is the curve of up to two minutes. If nothing arrives for ten seconds, it says *no signal*, and the line
  gets a gap.
* **Recording.** Tick on the right what to record: *Pulse into the session*, *All devices into one file (LSL)* or
  both. For the pulse, a session has to be chosen at the top. You add details under *Device, source and notes*. If
  no pulse arrives while another device is sending, the app says that this device is not recorded this way. Then
  tick *All devices into one file (LSL)*.
* **Devices.** Here you start the connection: a watch or chest strap over Bluetooth, a watch app over Wi-Fi, the
  Unicorn over LSL or a test signal without a device. *Visible streams* lists what LabRecorder would record.
  **Watch live** next to a stream shows it at once, no matter who made the device.
* **Quality.** As soon as an EEG sends, this shows for each electrode whether the signal is good.
* **Files.** Here are the recordings of the session. Below them are the files of the recording folder (XDF, CSV, BDF
  and EDF). With *Choose files* or by dropping them in, you add files from another folder.
    * **Many sessions at once:** Every file has a field *Session*. If the file name holds identifier and appointment,
      for example `VP08_Music.csv`, the session is already filled in. This also works with the identifier alone if the
      subject had exactly one session on the day of the recording. If something is not clear, the field stays empty.
      **Import all assigned files** takes all files that have a session. Afterwards you see for every file what
      happened.
    * **One file:** Choose the session next to the file or at the top of the page and click *Import*.
    * If the file name holds the identifier of another subject, the app warns you, here and when uploading in the
      session. You can still take the file.
    * If the appointment has exactly one free place for uploading a recording, the app puts the file there and the page
      counts as done. Files from the recording folder are then in the subfolder `imported`.
* **Technical.** Network, folder, name of the marker stream and versions.

Details on LabRecorder and the network:

* **LabRecorder:** If it is not running, the button **Start LabRecorder** starts it with the remote control on. The
  setup brings LabRecorder along. The app finds it there and in the usual places. You enter another place under
  *Technical*.
* **With the presentation:** LabRecorder starts and stops as soon as *All devices into one file (LSL)* is ticked
  there. If the recording should run before that, start it under *Devices & recording*. The presentation then takes
  it over and ends it when it is done.
* **Before every start** the app checks LabRecorder and the streams again. If an EEG was visible before and is gone
  now, it only starts at the second click. If the recording of another session is still running, stop that one
  first.
* **During the recording** the app warns you when LabRecorder no longer answers or the file no longer grows. The
  file always goes into the session it was recorded for.
* **Several computers:** In the mode *Local*, LabRecorder only records the streams of this computer. In the mode
  *Lab*, streams of other computers go into the file too. The check names them before the start.
* **Free space:** The check shows the free space of the recording folder. Below 1 GB there is a warning with the
  approximate hours of EEG that still fit. Below 100 MB the recording does not start, because a full drive would
  stop it in the middle of the session.
* **Other signals:** If a watch, a phone or a small program sends another signal (e.g. skin conductance), it gets
  its own tile. Name and unit come from *Administration → Lab lists → Biosignal types* (same code). If the device
  sends over Wi-Fi, start the program with **EEG Framework in the lab network (for tablets)**. With the normal
  start it cannot be reached in the network.

**Questionnaire at home.** If the subject should fill in a questionnaire before the appointment, this works by
e-mail without an account: [chapter 5a](#5a-fragebogen-fur-zu-hause).

**Subject mode.** The window shows only this session. Leaving it needs the PIN or the password. After five wrong
attempts the account is locked for five minutes.

## 5a. Questionnaire for at home {#5a-fragebogen-fur-zu-hause}

Subjects can fill in the questionnaire of an appointment **at home**, without an account, without an installation
and without the internet. The EEG Framework stays on your computer. You only send a file by e-mail. Everything
about it is on the page *Run → Questionnaire for at home*.

![Questionnaire at home: make the file, send it, read the answer in](bilder/en/fragebogen-zu-hause.png)

**How it works:**

1. **Make the file.** Choose study and appointment. The list shows all subjects of the study with their state (*no
   file yet*, *file made, no answer yet*, *answer read*, *started in the lab*). If you are waiting for answers of an
   appointment, it is already chosen. Tick the subjects and click **Make the file**. For one subject you get `Fragebogen_<identifier>_Termin<no>.html`, for several a ZIP file with one
   file per subject. Two fields are optional: **Answer to (e-mail address)** appears at the end of the
   questionnaire, **Note for the subjects** on the first page, e.g. “please fill in by Friday”. If the session does
   not exist yet, the app creates it.
2. **Send it by e-mail.** First open the file yourself with a double click. This is how the subject sees it. Then
   send it as an attachment with your own mail program. **Show e-mail template** gives you subject and text with
   instructions and a deadline, to copy or straight in the mail program. You attach the file yourself. For many
   subjects, the tick *Add e-mail drafts* helps, see below.
3. **The subject fills it in.** They open the attachment in the browser of their computer, answer the questions
   page by page (German or English, required questions and limits are checked as in the lab, a break is possible)
   and choose **Save answer file** at the end. They send the file `Antwort_<identifier>_Termin<no>.json` back as an
   attachment.
4. **Read the answer.** On the same page, under *Read the answer*, choose the answer files or drop them into the field,
   also many at once. A ZIP file with answer files and saved e-mails (`.eml`) work too: the app takes out the answer
   file or the answer code itself. Then click **Check**. For every file the app shows which subject and appointment it
   belongs to and what it would save. Files with problems are at the top. Only **Save answers** writes the answers into
   the session. Report, export and evaluation then treat them like answers entered in the lab. If a subject has sent
   two answer files, the app takes the newer one and reports the older one.

**E-mails to many subjects.** With the tick **Add e-mail drafts**, the ZIP holds a folder `E-Mails` with one draft per
subject, for example `E-Mail_VP07_Termin3.eml`. Subject line, text and the right questionnaire as an attachment are
already in it. You change the text on the page before making the files. Unpack the ZIP, open a draft, enter the recipient
and send it. The app never asks for the addresses of your subjects and stores none. This works with classic Outlook and
with Thunderbird (there: *Edit As New Message*). The new Outlook and mail pages in the browser do not open such drafts
reliably. In that case, attach the files yourself.

**Reminding of missing answers.** Below the list, **Write a reminder** opens a text for everyone whose answer is still
missing and names their identifiers. Anyone who has already answered every question in the lab is not included (*filled in
in the lab*). You do not need a new file for this, the old one stays valid. The *since* in the list counts from the first
file, even if you make a new one later.

**Links instead of files.** If the app runs in the lab network or under a public address, the button **Links instead of
files** is next to *Make the file*. Every chosen subject gets their own link with a code and fills in the questionnaire on
the phone or on a computer. The answers are in the session at once. You get a table with identifier, link, code and
validity, for example for a mail merge, and you can **Print all sheets**. Links that are still valid keep their code.
Whoever is already done gets none. Treat the table and the sheets like a password. In the lab network the links only work
there, not at home.

**What goes into the file.** The texts and questionnaires of the pages that subjects may see (scope *all* or
*subject only*), with all types of questions. Pages for the team only, pictures, sounds, videos, documents with
reading confirmation, add-ons, device setup and recordings are **not** in the file. They need the lab computer and
stay for the appointment in the lab. Before you make the file, the page names what is in it and what stays for the
lab. So an appointment can begin at home (questionnaire) and go on in the lab (measurement).

**Data protection.** The file and the answer contain only the **identifier** of the subject, never the name and
never the group. The file loads nothing from the internet and sends nothing there. The answers leave the subject's
computer only with their e-mail. Most e-mails are not encrypted, which is why they contain the identifier instead
of the name.

**When something does not work:**

| What happens | What helps |
|---|---|
| The mail program refuses the HTML attachment. | Put the file into a ZIP file (right-click → *Send to → Compressed (zipped) folder*) or share it through the cloud of your university. |
| The subject cannot send an attachment back. | They open *The attachment does not work?* at the end of the questionnaire and copy the **answer code** (text between `EEG-ANTWORT:` and `:ENDE`) into their e-mail. On the page you choose *Paste an answer code from an e-mail* and paste the text of the e-mail. |
| The subject sends back the questionnaire itself instead of the answer file. | The app recognises that and says so. The subject opens the file once more and chooses *Save answer file* at the end. Their input is still there. |
| The attachment cannot be filled in on a phone. | The file is made for the browser on a computer (Firefox, Chrome, Edge, Safari). |
| A saved e-mail ends in `.msg`. | The app does not read this format of Outlook. Open the e-mail, save the attachment and choose it. |
| The session already holds another answer. | It stays as it is, and the check shows it. It is only overwritten with the tick *Replace answers that are already in the session by those of the file*. |
| “The session was reset …” | When a session is reset, files made before are no longer valid. Make a new file and send it. |
| A file went to the wrong subject. | The answer always goes into the session you made the file for. You recognise it by the identifier in the head of the questionnaire and in the check. If in doubt, reset the session and make new files. |

An envelope under *Sessions* and in the report shows whether a file was made and whether the answer has been read.
You need the right *Sessions: Edit*, also as a study role.

## 6. After the session: history, reports, export, import {#6-nach-der-sitzung-verlauf-berichte-export-import}

* **Sessions** (*Run → Sessions*): all sessions in the three parts *In progress*, *Up next* (not started yet) and
  *Completed*. The buttons above show only one part, the search field finds subjects, appointments, places and
  notes. If a study is chosen at the top, the list only shows this study. *Filter* has period, appointment, place,
  data (no recording, marker deviation, open reading confirmation, channel problems, notes, required form missing)
  and additional data. The state shows filled-in pages, recordings, LSL matching and problems. *Export* at the top
  right exports exactly the sessions of the list. The export page then says how many there are. *Remove this limit*
  next to it takes all of them again.
* **Reports:** *Report* in the row shows one session, a click on the subject all of their sessions, a click on the
  appointment all sessions of that appointment. You can print all of them.
* **Export** (*Evaluate → Export*): On the left you choose the sessions. *Completed sessions only* leaves out those in
  progress, under *Questionnaires* you tick which ones go into the file. On the right you choose one of five formats:
    * **Table per session (wide):** one row per session, one column per question. This is for comparing groups. You can
      also correct this table and read it in again.
    * **Table per subject:** one row per subject, the answers of all appointments side by side. The columns are named
      “Appointment - Form - Question”. SPSS and JASP need them like this if you compare the same people under several
      conditions. A subject in two groups has a row for each.
    * **Table per answer (long):** one row per answer, for further work in R or Python.
    * **ZIP with everything:** all three tables plus device setups, recordings, biosignals, markers and a script to
      evaluate XDF files.
    * **BIDS (EEG standard):** folders in the standard of brain research, for analysis with MNE or EEGLAB or for
      publishing. They contain recordings and markers, no answers. The original files are included under the
      identifier. Their headers can contain names. *Leave out the original files* keeps them out.

![The export: sessions and questionnaires on the left, format and file type on the right](bilder/en/export.png)

* **What the columns mean:** **Download the explanation of the columns** gives you a list of every column with its
  question and the possible values, for scales with the direction (e.g. “1 = not at all, 5 = very”). In an Excel file it
  is the second sheet, in the ZIP it is called `codebook`.
* **Kind of file:** an Excel file or CSV. With a semicolon, decimal numbers have a comma (`7,5`), with a comma they have
  a point (`7.5`). If an answer begins like a formula (e.g. with `=`), the CSV file has a `'` in front so that Excel does
  not run it. When the file is read in again, the app removes it.
* **Next time:** The name of the file tells the study, the content and the time. Above **Download** you see how you last
  exported this study in this browser. *Use these settings again* takes over the choice.
* **Names:** The tables contain neither names nor dates of birth, only the age at the session. Notes and recordings can
  contain names. Practice studies are left out of the export of all studies.

  Open the file in:

  | Program | Kind of file | How to do it |
  | --- | --- | --- |
  | Excel | Excel file | Double click. German Excel opens a CSV file with semicolon the same way. |
  | SPSS | Excel file | *File → Import Data → Excel*, first sheet, variable names from the first row. SPSS shortens long column names and keeps the whole name as a label. |
  | JASP | Excel file | *Open → Computer*. Then check for each variable whether JASP reads it as a scale or as a group. |
  | R | Excel file or CSV | `readxl::read_excel("file.xlsx")`. CSV with semicolon: `read.csv2("file.csv", check.names = FALSE, fileEncoding = "UTF-8-BOM")`, with comma `read.csv` instead of `read.csv2`. |

* **Import** (*Evaluate → Import data*): lists of subjects, questionnaire answers (e.g. from paper), additional
  information per session (e.g. results from MNE, EEGLAB or R) and forms of a table, as CSV or Excel. *Check* first
  shows for every row what would happen. Only *Import* saves. The mode that fills gaps only fills empty fields, the
  mode that overwrites replaces existing values. Empty cells never delete anything.
    * **List of subjects from Excel:** The quickest way starts in the study: tab *Subjects*, *Add subjects*, then *Read
      in a list*. The study is already chosen there.
    * **Assign columns:** If columns have other names than expected, the app asks after the check what they contain. It
      proposes questions with the same wording itself. If the appointment is missing, you choose one for all rows. *Check
      again* shows the new result. The browser remembers the assignment for the next file with the same columns.
    * **Before and after:** A click on the number in the column *Values* shows every change with the old and the new
      value. If existing values are replaced, a yellow note above the list says so.
    * **Rows with errors:** The import skips rows with errors. The link for downloading the rows with errors gives them as
      a file of their own with the reason in the last column. Correct them there and read in only this file again.
    * **Taking back:** After the import you find *Take the import back*. Created subjects and sessions disappear again,
      replaced values come back. Whatever somebody has changed in the meantime stays. This works only while the page is
      open.
    * **Paper questionnaires:** Choose *Questionnaire answers* and the study, tick the box for creating missing sessions
      and download the template. It contains every assigned subject with every appointment and every question. The import
      skips rows without answers.

![Reading in a survey: the app asks what the unknown columns contain and proposes questions with the same wording](bilder/en/import-zuordnen.png)

You read in surveys from other programs as *Questionnaire answers*. Ask for the identifier in the survey, otherwise the
app does not know whom a row belongs to.

| Survey from | How to download the answers there | What to watch for |
| --- | --- | --- |
| LimeSurvey | *Export responses*, format CSV or Excel, headings as “Full question text”, responses as “Full answers” | The app cannot use answer codes such as `A4` |
| SoSci Survey | “Collected Data”, there “Download Data”, format CSV | The columns there are named after variables, e.g. `AB01`. Assign them the first time. A second row with labels is reported as a row with an error and skipped |
| Google Forms | Tab *Responses*, menu with the three dots, *Download responses (.csv)* | The CSV file is in a ZIP, unpack it first. The app recognises several answers in one cell |

The names of the menus come from the instructions of these programs (as of December 2026) and may change.

![The report of a session with the answers of the subject](bilder/en/bericht.png)

## 7. Evaluation {#7-auswertung}

Choose a study under *Evaluate → Study evaluation*. The page has three tabs:

![The study evaluation, progress tab: state of every subject per appointment](bilder/en/auswertung.png)

* **Progress:** For every subject and appointment you see whether the session is missing, empty, started or
  complete. Planned appointments are included.
* **Questions:** For every question, group and appointment you see n, mean, SD, median and range for numbers and
  scales, the distribution for a choice (for multiple choice the share of those who answered), the mean rank for
  rankings, and the earliest and latest value for a date. With *Split by* you separate the answers by the answer to
  another question, from the additional form of the subject (e.g. “handedness”) or from a form of the session (e.g.
  “condition A/B”). The app combines the groups then, appointments stay separate. Sessions without an answer are
  under *no answer*. You can choose questions with few possible answers. If a question was asked twice in a
  session, the last answer counts here.
* **Biosignals:** Mean of a signal (e.g. heart rate) or EEG band power (delta to gamma) per stimulus, group and
  appointment. If you choose a question from the additional forms of the stimuli (e.g. “valence”) at *Summarise
  by*, the app combines all stimuli with the same answer into one **condition**.
    * **Which files the app reads:** XDF from LabRecorder, CSV and BDF from the Unicorn Recorder and EDF from other
      devices. Upload the file in the session and leave *EEG data* as its kind. The report then shows its channels
      and markers and the curves under *View content*.
    * For an EEG the page starts with alpha band power, for other signals with the mean. Channels that are no EEG
      (trigger, battery, counter, movement) do not count.
    * Gaps in the recording are left out of the calculation, and so is a pulse of 0 (watch without contact). If a
      file is damaged, the result says so.
    * Markers from the file get the name of the stimulus if the presentation ran in the same session.
    * A CSV file needs EEG columns (e.g. *EEG 1* or *Fz*) and something about time: a time column or the counter of
      the Unicorn Recorder. The uploaded file stays as it is.

Every table is available as CSV for R, SPSS, JASP or Python. This page only describes the data. You calculate tests
in the [analysis builder](#7a-analysebaukasten) or with these programs.

## 7a. Analysis builder {#7a-analysebaukasten}

Under *Evaluate → Analysis builder* you build analyses yourself, block by block from top to bottom like a recipe. A
small table under every block shows what the step did to the data.

![An analysis in the builder: blocks from top to bottom, the result under each](bilder/en/analyse-baukasten.png)

1. Click **New analysis** and choose a template. Without a name of its own the analysis is called like the
   template. The templates are in three groups: *For your data* (empty, questionnaire, heart rate, alpha power,
   LabChart file, *Recordings with an add-on*, *Alpha with eyes closed*, *Comparing stimuli*), *Practice with invented data* and **Examples: every
   function once** (five ready analyses of an invented example study that together show every block, every
   calculation, every chart and every test).
2. In the first block **Data**, choose the kind and the study and, if you like, the group and appointment.
3. **+ Add a block** adds further blocks. ↑ and ↓ change the order, the cross removes a block.
4. **Result as CSV** saves the table of the last block, e.g. for JASP, R or Excel.
5. **Save as report** puts the whole analysis into one file: every block with its settings, the first rows of its
   table, charts and test results, at the end the result table. You open the file in the browser with a double
   click and can print it, also as a PDF.

**The blocks:**

* **Data** gets the rows you calculate with. You can choose:
    * *Questionnaire answers:* one row per session, one column per question.
    * *Heart rate* of the smartwatch and *EEG band power* of the Unicorn: one row per session and section between
      two markers, usually a stimulus. The band power is a rough overview without a filter and without removal of
      artefacts.
    * *Example study* and *practice data:* invented numbers to try things out (see below).
    * *Evaluate recordings with an add-on:* calculates with the values of every recording (see *Add-ons for
      recordings* below).
* **Filter rows** keeps only rows that meet a condition (is, greater than, contains, is empty …). *Without
  outliers* leaves out values outside 1.5 box lengths, as in the box plot.
* **Choose columns** keeps only the columns you need. You can rename them.
* **Calculate a new column** works out mean, sum, difference, ratio or z score, or reverses a scale. If a value is
  missing in a row, the new column stays empty there. For the mean you can set how many answers must be there at
  least. Further calculations:
    * *Rank:* 1 is the largest or the smallest value, equal values share the mean rank.
    * *Change from rest:* difference or percent to a reference value of the same person, e.g. alpha minus alpha at
      rest.
    * *Make classes*, e.g. age groups.
    * *Recode:* replaces values, e.g. “yes” with 1.
    * *Mark outliers.*
    * Rank, z score and outliers can be worked out per group, e.g. per person.
* **Reshape** rearranges the table. *Wide* turns the values of one column into separate columns, so one row per
  person and one column per condition. The paired test needs this. If there are several rows for a person and
  condition, *Wide* averages them and says so. *Long* stacks several columns. *Unpack a list* turns the single
  values of an add-on into one row per trial or stimulus.
* **Summarise** works out n, mean, SD, standard error, median, minimum and maximum per group (up to three columns),
  or only counts. There is also the *relationship of two columns per group* (n, r, Spearman's ρ and Kendall's τ).
  It shows, for example, how well rating and measurement fit together for every person.
* **Join** adds the columns of a second table, e.g. the answers of the questionnaire to every row with a heart
  rate. The app joins by the session, otherwise by the subject. You can choose other columns yourself. The second
  table may have only one row per key. Rows without a partner stay with empty columns or are left out.
    * The second table can also be the *result of another analysis*. This way you first summarise a measurement per
      person and then add it to the questionnaire. The other analysis uses its own data and must not add a further
      analysis itself.
* **Sort** puts the rows in order by one column.
* **Chart** draws the table, **Test** checks a difference. Both are explained below.

**More about the data:**

* The *EEG band power* can fetch **all bands** at once, with one column per band.
* **Leave out disturbances:** Markers whose text contains a certain word (e.g. “Disturbance”) do not start their
  own section. The time from such a marker to the next one with “end” does not count, nor does a buffer before and
  after it (1 s, at most 30 s). If the end is missing, only the buffer is left out. Below the block you see how
  many seconds were left out.
* For heart rate and EEG you can add a **property of the stimuli** as the column “Condition”. This is a question
  from the additional form of the stimuli, e.g. the genre.
* The **example study** has 30 invented people in three groups (training, relaxation, control) with age, sex,
  coffee, sleep and five questions on well-being. The third question is worded the other way round, and one answer
  is missing. There is also a measurement at rest, during a task and in recovery. The five examples are *Scoring a
  questionnaire*, *Repeated measurement*, *Relationships*, *Reaction times* and *Frequencies*. Only *Unpack a list*
  does not appear, because it needs the list of an add-on.
* The **practice data** are 20 invented people in two groups with a questionnaire and a measurement, a resting EEG
  with eyes open and closed, and a study with rated songs.

**The charts:**

| Chart | What it shows |
|---|---|
| Bars or line | one value per category, several rows of the same category are averaged |
| Means with error bars | means with ± one standard error or the 95 % range, with the numbers below |
| Histogram | the distribution of one column |
| Box plot | distributions: box = middle half, line = median, circles = outliers. It needs the single rows, so use it before summarising |
| Scatter plot | the relationship of two number columns with a line of best fit, below it n, r, r², p, slope, intercept, Spearman's ρ and Kendall's τ (up to 2000 rows), with “Colours by” also per group |

**Save as picture** under every chart stores it as a PNG file, always with dark writing on white.

**The tests:**

| Test | What for | Result |
|---|---|---|
| t test, two groups | two groups of different people (Welch), with more groups you choose two | t, df, p, 95 % range, d |
| t test, the same people twice | two number columns, e.g. before and after (paired) | t, df, p, 95 % range, d |
| One-sample t test | one group against a fixed value, e.g. against 0 | t, df, p, 95 % range, d |
| Mann-Whitney U test | two groups without a normal distribution, e.g. ranks or short scales | U, p, r (rank-biserial) |
| Wilcoxon test | the same people twice without a normal distribution | W, p, r (rank-biserial) |
| One-way ANOVA | more than two groups of different people | F, df, p, η². It says *that* groups differ, not which ones |
| Chi-squared test | two features with categories, e.g. group and yes or no | χ², df, p, Cramér's V, the cross table |
| Cronbach's alpha | Do the questions of a scale fit together? | α, per question the item-rest correlation and α without that question |

* The result is written as a sentence, below it a sentence on what it means and the numbers as a table.
* All tests are two-sided and need **one row per person**. The builder warns you when a subject appears several
  times, when there are fewer than ten values and when one analysis has several tests.
* d is Cohen's d with the pooled standard deviation, for the paired test d_z (mean difference divided by the spread
  of the differences). Some programs calculate d differently for the Welch test. With groups of the same size the
  result is the same.
* The rank tests work like R: exact without equal values and with fewer than 50 values, otherwise with the normal
  approximation. The chi-squared test uses the Yates correction for a 2×2 table and warns about small expected
  counts. All numbers were checked against SciPy.

**Saving and sharing.** Every change is saved automatically. Everyone with the right *Reports: view* sees the
analyses of the team and can build their own. Only the person who created an analysis can change or delete it. The
others make a copy.

**What the builder does not calculate.** Comparisons after an ANOVA, several factors, repeated measures with more
than two points in time, regression with several predictors and mixed models: use the CSV file in JASP, R or SPSS
for these.

**Practising.** *Build your own analysis* on the learning path shows the way step by step. The practice templates
under *New analysis* are *Join a questionnaire and a measurement* (join two tables, draw the relationship, check
the difference between the groups), *Alpha with eyes closed* (summarise per person, reshape, paired test) and
*Comparing stimuli* (change from rest, and why you should not throw all points of all people into one pot).

**Add-ons.** At the bottom of the page are your own blocks. Each is an HTML file, written by an AI for example
(*Copy AI template*, guide in [`addons.md`](addons.md)). Add-ons run sealed off in the browser, without internet.
Besides the table, they may supply the data for a chart, which the app draws above it. You add two examples with
one click:

* **LabChart-Text einlesen** reads text exports of LabChart Lightning and calculates mean, RMS, maximum and minimum
  per section and channel. For this, choose the kind *Read a file with an add-on* in the block **Data** and then
  the files. The table is saved with the analysis, the file is not. *Kurve zeigen* draws the curve of the first
  file.
* **Prozent vom Maximum** converts a column into per cent of its maximum (% MVC).

If an example says *new version*, one click brings it up to date.

**Create an add-on with AI.** You do not need to know how to program. It is enough to describe what you need. The
assistant *Create an add-on with AI* takes you to your own block in four steps:

1. **Describe:** Write in plain words what the add-on should do. There are examples to click.
2. **Ask the AI:** Click *Copy the order for the AI*, paste it into an AI (e.g. ChatGPT, Gemini, Copilot, Claude or
   the AI of your university) and send it. Never give research data or names to the AI.
3. **Paste the answer:** Paste the whole answer of the AI. The app checks it at once. If it finds a problem, *Copy
   the problem for the AI* copies a text that you give back to the AI.
4. **Try it out and save:** The app tries the add-on on an example table or on your file.

With *Insert an example answer (to practise)* you try the way without an AI. The guide **Creating add-ons with AI**
explains everything.

**Add-ons for recordings** calculate with the measured values themselves, so with every channel of an EEG or every
heartbeat. In the block **Data** choose the kind *Evaluate recordings with an add-on*, then add-on and study, and
click **Evaluate**. The app gives the add-on one recording after the other and shows the progress. You can *Cancel*
at any time. If a recording cannot be read, the app goes on with the next one. Table and pictures are saved with
the analysis. If you change the selection afterwards, the block says that you have to evaluate again.

![The block “Data” evaluates recordings with an add-on](bilder/en/aufnahme-addon.png)

* Four come with the app: *Reaktion auf Marker* (averaged curve, e.g. the P300), *Puls pro Abschnitt* (heart rate,
  with RMSSD if the device sends beat intervals), *Signalqualität* (signal quality) and *Reaktion auf Marker
  (MNE)*.
* You can choose the **example recording (invented)** under *Study*. It contains a P300 at 300 ms at Pz, alpha
  waves at Oz and mains hum at C4.
* **Create with AI:** Choose *Evaluate recordings* in the assistant. Five topics to click fill in the description.
  In step 4 the add-on calculates with the example recording, and the app compares the result with the known
  solution.
* **What the add-on sees:** values, times, channel names and markers. The app adds subject, group, appointment and
  file to the table afterwards. The recordings themselves stay unchanged.
* If an add-on returns several tables, you choose below the button which one to continue with. **Pictures** appear
  above the table, with a choice per recording, and go into the report (the first 40).
* Below the button it says when, with which version of the add-on and with which libraries the values were
  calculated.
* If the session has no file with a pulse, the app uses the pulse it recorded itself (*Devices & recording*).

**Python for add-ons** (optional). Add-ons may also be written in Python and use NumPy, SciPy, pandas, Matplotlib,
scikit-learn, statsmodels, PyWavelets, MNE and NeuroKit2. For this, every computer needs an extra package once (69
MB). You get it with the add-ons under *Python for add-ons*, with **Get it from the internet** or **From a file
(USB stick)**. You create this file on a computer that already has the package with **Save the package for other
computers**. Everyone who may edit the *Settings* may add and remove it. Python also runs sealed off in the browser
and without internet.

The guide **Add-ons for recordings** explains everything.

## 8. Administration {#8-administration}

* **Accounts** (*Administration → Accounts & roles*): create accounts, set a start password, print an access sheet
  with QR code, lock accounts.
* **Roles** (*Administration → Accounts & roles → Roles*): rights per area. *View as this role* shows the app with
  the rights of a role. You create study roles in the study concerned.
* **Settings:** automatic logout, lock after failed attempts, access and look for everybody. What only concerns one
  page is on that page: the automatic backup under *Backups*, the retention under *Log & e-mails*, *Categories are
  required* at the categories.
* **Security** (*Administration → Settings*): minimum length of passwords (6 to 64 characters, preset 8,
  recommended 10 or more), if you want with a digit, upper and lower case letters and a special character, and the
  minimum length of user names (1 to 30 characters, preset 3). The rules only apply to new passwords and user
  names, also for subjects. Existing ones stay valid, nobody is locked out. The app creates start passwords that
  fit the rules.
* **Second factor** (*My account*): In addition to the password, the sign-in asks for a code from an authenticator
  app on the phone, for example Aegis, Google Authenticator or Microsoft Authenticator. It costs nothing and needs
  no internet. Every account can switch it on, and a role can require it ([chapter 2](#2-rollen-im-uberblick)). The
  setup gives eight recovery codes in case the phone is missing. If they are gone too, an administrator resets the
  second factor under *Administration → Accounts & roles*. If a code does not fit, the clocks of phone and lab
  computer usually differ.
* **Signing in with the university account** (Shibboleth): This needs a web server in front, which the IT
  department sets up. Guide: [`hochschul-login.en.md`](hochschul-login.en.md).
* **Show and hide areas** (*Administration → Settings → Show and hide areas*): Hide what your lab does not use:
  stimuli & presentation, markers, EEG & biosignals (with devices, manufacturers, channels, frequency bands and
  biosignal types), pulse of the watch, questionnaire for at home, analysis builder or import data. A lab that only
  works with questionnaires then no longer sees any EEG. Hidden areas are missing from the menu, the search and the
  tours for all accounts. Data and rights stay as they are, and a link to a hidden page keeps working. Switching an
  area on brings everything back.
* **Look for everybody** (*Administration → Settings*): the lab standard for place and duration of messages, text
  size, density and animations. It applies to the login page and to every account that chose nothing else under
  *Appearance & handling*.
* **Audit log** (*Administration → Log & e-mails*): logins, rights, deletions, exports, imports and settings, also
  as CSV. There you also set how long the app keeps entries.
* **E-mails:** notifications (new account, released questionnaire, password reset), depending on the setting as a
  file in the folder `outbox` or through a mail server.

![Roles: rights per area](bilder/en/rollen.png)

## 8a. Test centre {#8a-testzentrum}

The *Test centre* is under *Administration*. At the top is the **system check**. It changes nothing and checks
program and version, database (for errors), state of the database, data folder (writable?), free space (below 1 GB
a note, below 100 MB an error), backups (how old is the newest?), engine, Lab Streaming Layer and LabRecorder.
Green is fine, yellow is a note, red is an error. Every line says what to do. If *EEG & biosignals* is hidden, the
check leaves out LSL and LabRecorder.

The **test runs** below only exist in the project folder of developers, because they need Node.js, the test browser
and the test files. An installed program only has the system check. In the project folder the page shows the last
test runs with their result. **Open the test page** opens the test page in a new window with *Quick test* (1 to 2
minutes), *Everything* (about 15 minutes) and *Self-test*.

* The tests can only be started **at the computer the EEG Framework runs on**, not over the network.
* The app has to be closed for the *start probe* and for building the setup program. First open the test page, then
  close the app. The window of the tests stays open.
* Details: [`DEVELOPER.md`](DEVELOPER.md), section 5.

## 9. Backup and restore {#9-sicherung-und-wiederherstellung}

**In the app.** *Administration → Backups* shows all backups. There you create a new one (with or without media),
download one or delete those made by hand. You also order a **restore** there and type the name of the backup to
confirm. It runs at the next start of the app, before anything uses the database. Afterwards the page reports
whether it worked. Until the restart you can cancel the order. Everything is in the log.

**Reminder.** If there is no backup yet, or the last one is older than seven days, everyone who may make backups
sees the card *Time for a backup* on the start page. If there is more time between two automatic backups, the limit
is twice this interval (28 days for “every 14 days”). *Later* hides the card until the next login. Usually the lab
computer ran for a long time without a restart, because the automatic backup is made at the start, or the automatic
backup is switched off.

* **Automatic:** Before the start, the program backs up database, media and recordings into the folder `backups` of
  the data folder if the last automatic backup is older than set. The preset is one backup a day. The newest 14
  stay, the app deletes older automatic ones. Setting and state are at the top of the page *Backups*.
* **By hand:** *Administration → Backups* → **Create backup**. The app never deletes these backups by itself.
* **Restore without the app:** Close all windows of the app. In the program folder
  (`%LOCALAPPDATA%\Programs\EEG Framework`), `restore.bat` shows the backups and their folder.
  `restore.bat <name from the list>` in a command prompt restores one. The previous state is kept in the data
  folder.
* **In the project folder** (developers): `backup.bat` and `restore.bat backups\<file>.zip`, see
  [`DEVELOPER.md`](DEVELOPER.md), section 7.
* **Before an update:** The program backs up the database by itself (`eeg_backup_vor_update_von_<version>_…zip`,
  without media, because an update does not change them). These backups count as “by hand” and are never deleted
  automatically.
* **Second place:** Copy backups regularly to another, encrypted drive.
* **Disk space:** The page *Backups* shows the size of all backups and the free space of the drive and warns you
  when it runs short. If there is not enough space for a backup and a reserve of 500 MB, the app leaves out the
  automatic backup and starts all the same. Then move old backups to another drive, reduce *Number to keep* or
  switch off *Include media and recordings*.

## 9a. After changes: the tests {#9a-nach-anderungen-die-tests}

This chapter is only for people who work on the program itself in the project folder. After every change to texts,
batch files or code, click **Open the test page** under *Administration → Test centre*. Tick **Quick test**, or
**Everything** before you hand the program on, and click *Start the chosen tests*. Every step turns green or red.
If one is red, the message names file, line and what to do. The tests change no real data. More about it:
[`TESTS.md`](TESTS.md) (German) and [`DEVELOPER.md`](DEVELOPER.md).

## 9b. Several lab computers with one server {#9b-mehrere-laborrechner-mit-einem-server}

Normally every computer keeps its own data. If several lab computers should work with the same studies, subjects
and sessions, the data is on a **server** in the same network, on a separate laptop in the lab or on a server of
the university. The free database PostgreSQL runs on the server, together with a shared folder for pictures, videos
and recordings. Devices, markers and LSL stay at each lab computer. The guide *Several lab computers with one
server* shows how to prepare the server (**?** → *Short guides*).

*Administration → Server & computers* shows what this computer works with and which computers are connected right
now. You can only change this at the computer itself, not from a tablet, and only with the right *Server &
computers*.

* **Connect:** Enter address, database, user, password and the shared folder and click **Check the connection**.
  The app says whether the server is empty or already holds data.
* **Move the data of this computer** (only to an empty server): Everything moves, including accounts, pictures and
  recordings. **Only connect:** The computer works with the data of the server. Its own data stays unchanged on the
  computer.
* **When it applies:** at the next start. Until then you can cancel the order. Before a move the program writes a
  backup, afterwards it counts every table. If something does not work, everything stays as it was, and the page
  names the reason.
* **Back to this computer:** The computer keeps its own data again, if you like with a copy of the data from the
  server.
* **Backups** contain the shared database. Every lab computer writes its own into its data folder. You can restore
  a backup on the server and on a single computer. On the server this concerns everyone, so the program has to be
  closed on the other computers.
* **Updates:** All computers need the same version. A computer with an older version does not start, so that it
  does not damage the data. An update only changes the shared database when the program is closed on the other
  computers. A backup is made before.
* **If the server fails for a short time:** The app says so at every input. A running presentation goes on. The app
  saves its markers and the pulse as soon as the server is back. If the presentation ends before that, the page
  shows that entries are missing. Then save the log by hand with “CSV”.
* **If the server is lost:** In the folder `backend` of the program (`%LOCALAPPDATA%\Programs\EEG Framework`) run
  `venv\Scripts\python.exe manage.py server_check --local`. The computer then starts with its own database again.
  Restore the last backup there under *Backups*, prepare the new server and move again.
* **Encryption:** The login to the server is always protected. The data on the way is only protected if the server
  has a certificate (*Connect encrypted only*). In a separate lab network, the network itself is enough protection.
  In the network of the university you should encrypt.

## 10. Lab operation in the network {#10-laborbetrieb-im-netzwerk}

For tablets in the lab network, the Start menu has the entry **EEG Framework in the lab network (for tablets)**.
The program opens like in the normal start, and at the top it says **Lab network** (on a narrow screen in the help
menu **?**). A click on it shows the address for the tablets and a QR code that the camera of the tablet can read.
The first time, the Windows firewall asks whether to allow access. Allow it for *Private networks*. When you close
the window, the program ends for the tablets too. With the normal entry *EEG Framework* the program runs **for this
computer only** and cannot be reached in the network. If it already runs that way, close the window first and then
start the entry for the lab network.

The presentation with markers stays at the lab computer. On tablets, *Devices & recording* is **view only**: You
see the state of the lab computer with streams, sources and signals. You can only change settings, start sources
and record at the lab computer. The pairing code for the watch appears only there too. The connection in the lab
network is not encrypted, so only use a network you trust. In the project folder: `start.bat lan`, see
[`DEVELOPER.md`](DEVELOPER.md).

**Subjects on their own phone.** In the lab network, *Sessions* offers **With a phone** under *Who fills in?*.
*Create invitation* shows a QR code and a code to type. You can print both as a sheet. The invitation only opens
the questionnaire of this session, without an account and without a name. It is valid for 14 days and ends as soon
as all pages are filled in. *Withdraw* makes it invalid at once. In the list of sessions, *Subject fills in* opens
the invitation again. You make invitations for many subjects at once under *Questionnaire for at home* with *Links
instead of files* ([chapter 5a](#5a-fragebogen-fur-zu-hause)).

**Self-registration by QR code.** For many people at once, for example a whole seminar, you do not have to create
anyone beforehand:

1. Open the study and click **Self-registration** and **Create link** in the tab *Subjects*. Choose the group (or
   *The team decides when accepting*) and the details you need, and paste the **Text of the consent** from your
   ethics application. The text is then fixed. For a new text you create a new link.
2. Show the QR code on the screen or print it as a sheet.
3. The person reads the text, gives consent and sends the form. The phone then shows a large number.
4. In the list *Waiting* the person appears by itself with the same number. **Accept** creates them as a subject,
   with the next free identifier and in their group. **Accept all** handles the whole list, **Decline** deletes the
   registration with all details.
5. The phone continues by itself: It shows the identifier and opens the questionnaire of the first appointment. If
   the first appointment has no page for subjects, it says that the team takes over.

*End link* closes the registration. People already waiting can still be accepted. *Accepted* shows who agreed to
which text and when. On a shared tablet, *Register another person on this device* starts again. Everyone who may
edit the subjects of the study may create the link. Everyone who may start sessions may accept. Check with your
ethics committee beforehand whether consent on a phone is enough, especially with minors.

**Separate entrance for participants.** If phones should join a guest Wi-Fi and not the lab network, switch on the
separate entrance under *Administration → Settings → Access in the lab network* and restart. The EEG Framework then
also opens port 8002. Only invitations, self-registration and subject accounts work there. The team cannot sign in
there, not even with the right password. In the router, open only this computer with port 8002 to the guest Wi-Fi.
Also enter the **Networks of the lab**, otherwise the guest Wi-Fi counts as the lab too.

## 11. My data (subjects) {#11-meine-daten-probanden}

Subjects with their own account see under *My data* their appointments, the questionnaires they may fill in
themselves (*Fill in*), their saved answers, their details in the profile and the additional information of the
study team. For changes or deletion they turn to the study team.

An account is not needed for this. With an invitation ([chapter 10](#10-laborbetrieb-im-netzwerk)) a subject fills
in exactly one questionnaire.

## 12. Frequent questions {#12-haufige-fragen}

| Question | Answer |
|---|---|
| A menu entry is missing. | Your role has no right for this area, or the area is hidden for everyone. Ask an administrator. |
| I changed a template, but the session shows the old version. | This is intended. Sessions that have started are frozen, new ones use the new version. |
| A tour is stuck. | It waits for your action (pulsing dot). *Skip step* goes on, **?** starts it anew. |
| An element in the tour cannot be seen. | The page has changed, or your role does not see the button. The step then appears in the middle. |
| Can I break something in the practice study? | No. It only concerns itself and is removed with *Delete practice study*. |
| How do I get the data into R or SPSS? | *Evaluate → Export* (ZIP) or the CSV files of the study evaluation. |
| After a change to the program the app no longer starts or a page is empty. | This only concerns the project folder. Run `test.bat schnell`. The message names file and line. More about it: [`TESTS.md`](TESTS.md). |
| How do I find a page quickly? | Press **Ctrl+K**, type a few letters and press Enter. |
| At the start “A part is already running or a port is in use” appears. | An old window of the program is still open. Close all windows and start again. If that does not help, restart the computer. |
| I need the same study once more (follow-up study, pilot). | *Prepare → Studies* → menu **⋯** → *Create a copy* copies the structure without subjects and sessions. |
| “The server cannot be reached.” | The program window at the lab computer was closed, or the device is not in the same network. Start the program or check the network and try again. |
| “An unexpected error occurred in the app.” | Reload the page (F5). If it happens again, the line “Browser error” in the file `backend.log` (folder `logs`) names page and error. |
| I would rather work in my browser (e.g. Firefox). | In the program folder (`%LOCALAPPDATA%\Programs\EEG Framework`) double-click `tools\starten.bat`. A black window starts everything and opens the app in your browser. |
| In the window of the EEG Framework I have to log in again. | This happens only once. The window has its own browser profile and does not know the login from your browser. |
| I closed the window. Is anything still running? | No. When the last window closes, all parts of the EEG Framework end. |
| Can a subject take part from home? | For questionnaires yes: *Questionnaire for at home* makes a file for the e-mail, and you read in the answer ([chapter 5a](#5a-fragebogen-fur-zu-hause)). Measurements stay in the lab. |
| My phone with the authenticator app is gone. | Sign in with a recovery code and choose **Set up a new phone** under *My account*. Without codes an administrator resets the second factor under *Administration → Accounts & roles*. |
| “Your role may only sign in from the lab.” | The role is limited to the lab network or the computer itself, or the network is missing under *Administration → Settings → Access in the lab network*. |
| Which version do I have? | It is at the very bottom of the help menu (**?** at the top right) and, with the folders, under *Administration → Test centre → This installation*. |
| Something does not work. What do I send to the person who looks after the program? | The help package: Start menu → *Create a help package*. It puts a file on the desktop, without database, answers and passwords. `README.txt` says what is inside. |
| At the start it says “This data was last used by version …”. | An **older** version was installed over a newer one on this computer. Install the version named or a newer one. Nothing was changed in the data. |
| Where is my data? | In the data folder: Start menu → *Open the data folder* (`%LOCALAPPDATA%\EEG Framework\Daten`). The program itself contains no data. |
| How do I install a new version? | Close the EEG Framework and run the new setup file. The program is replaced, the data stays. At the next start it brings the database up to date ([`INSTALLATION.en.md`](INSTALLATION.en.md)). |
| I uninstalled the EEG Framework. Is the data gone? | Only if you ticked “Also delete all local data” while removing and confirmed the second question. Otherwise the data folder is still there, and a new installation finds everything again. |
| The subject made a typing mistake. | Under *Sessions* choose *View or change answers* in the menu **⋯** of the row. To change many answers at once, import them in the mode that overwrites. You need the right *Sessions: Edit*. |
| The app is in the wrong language. | Change it at the top right with *Deutsch* or *English*, also on the login page. Your account remembers it. The start page and new accounts begin in the language chosen during the installation. To change it, run the setup file again. |

## Glossary {#glossar}

The words of the app explained simply, in alphabetical order. In the help menu (**?**) *Terms explained* opens this
chapter beside the page.

| Term | Meaning |
|---|---|
| Add-on | your own component in an HTML file, e.g. a reaction time task |
| Additional data | the filled-in additional forms of an entry, e.g. the handedness of a subject |
| Additional form | form with further details about an entry, e.g. “handedness” on the subject. You set which entries get one under *Questionnaires → Additional forms* |
| Analysis builder | page on which you put analyses together from blocks, with a preview under every step |
| Answer file | the file a questionnaire for at home produces at the end (`Antwort_….json`). The subject sends it back by e-mail |
| Appointment | the sequence of pages a subject goes through in one sitting, e.g. “preliminary talk” or “measurement A” |
| Backup | copy of all data as a ZIP file, to restore everything after a mistake |
| BIDS | common folder structure for data from brain research, the export can create it |
| Category | label that puts entries in order, e.g. “Pilot”. Every kind of entry has its own list |
| Component | one element of a page: a text, a questionnaire, a document with reading confirmation, the device setup … |
| CSV | simple table file that Excel, SPSS, JASP, R and Python read |
| Device model | a type of device, e.g. the Unicorn, with its channels and default settings |
| Download folder | the folder in which the browser puts downloaded files, usually “Downloads” |
| EEG channel | one electrode position on the head, e.g. Cz. A device measures several channels at once |
| Engine | small helper program on the lab computer. It starts with the app, sends markers and provides LSL |
| Export | save the answers of many sessions as one file (CSV or ZIP), e.g. for Excel, SPSS or R |
| Form | list of questions in a fixed order. As the component “questionnaire” it appears in a session |
| Frequency band | range of brain waves, e.g. alpha with 8 to 13 Hz |
| Group | subjects with the same appointments in a fixed order, e.g. “control” and “intervention” |
| Identifier | the short code of a subject, e.g. `P-001`. Exports contain only the identifier, never the name |
| Kind of biosignal | what is measured besides the EEG, e.g. heart rate in beats per minute |
| Lab lists | what applies to all studies: locations, devices, channels, frequency bands, biosignal types and categories |
| LabRecorder | free program that records EEG, markers and smartwatch together in one XDF file |
| Learning path | the hands-on tours (**?** → *Tours*). *Clean up the learning path* removes their entries (“Learning path …”) there |
| Location | room or lab in which you measure |
| LSL / XDF | Lab Streaming Layer, a common time base for EEG, markers and smartwatch. XDF is the file format of the recording |
| Marker | mark in the EEG recording: a name and a value that records exactly when a stimulus began. Labs often call it a “trigger”, and so does the Unicorn (column TRIG) |
| Page | what the subject sees in front of them at one time, made of components |
| Playlist | order of stimuli for the presentation |
| Practice study | your personal study to practise with. When you delete it, it disappears completely |
| Presentation | shows the stimuli of a playlist and sends the markers to the recording while doing so |
| Question | a single question with its type: text, number, scale, choice, date … |
| Questionnaire for at home | file with the questionnaire of an appointment that you send by e-mail. The subject fills it in in the browser, without an account and without the internet |
| Quick search | magnifying glass at the top or Ctrl+K: finds pages, studies, subjects and devices |
| Report | summary of a session to view and print, as PDF with Ctrl+P → “Save as PDF” |
| Required form | category of additional forms that every entry of a table should have |
| Role | decides what an account may do, e.g. “Experimenter” |
| Session | one appointment of one subject: started once, filled in page by page, completed |
| Signpost | card on the start page: the steps of a study with their state and the next step |
| Stimulus | a picture, sound, video or task that is shown to the subject |
| Study | your research project in the app: groups, appointments, subjects, devices |
| Study role | rights for one study only, e.g. “experimenter only in study A” |
| Subject | the person who takes part in the study |
| Subject mode | locked window in which the subject sees only their session. Leaving it needs the PIN or the password |
| Template | ready questionnaire, text, set of markers, task or whole experiment that you can use as it is or change (**From a template …** on the page concerned, experiments under *Appointments*) |
| Tour | guided explanation in the app (**?**) that points at the real buttons |
| Trigger | another name for marker (see there) |
