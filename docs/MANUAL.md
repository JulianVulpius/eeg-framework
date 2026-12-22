# EEG Framework manual

This manual describes the work with the app from the point of view of the roles in a lab. Installation:
[`INSTALLATION.en.md`](INSTALLATION.en.md). Data protection (German): [`datenschutz.md`](datenschutz.md).
Components of your own: [`addons.md`](addons.md). For developers: [`DEVELOPER.md`](DEVELOPER.md). Deutsch:
[`HANDBUCH.md`](HANDBUCH.md).

In the app **?** → *Open the manual* opens this manual with a table of contents and a search. **F1** opens the
matching chapter on every page, in a drawer beside the page.

---

## Getting started: the way to the first study {#einstieg-der-weg-zur-ersten-studie}

For everybody who works with the app for the first time. Unknown words are explained in the
[glossary](#glossar) at the end.

![The start page with the signpost: it shows the steps of a study and the next step](bilder/en/startseite.png)

**Four helpers**

| Help | Where | What for |
|---|---|---|
| **Signpost** | Start page (click *EEG Framework* at the top left) | Shows for your study what is done and what comes next. One click takes you to the right page. |
| **Help for this page** | Key **F1** or **?** at the top right | Opens the chapter of this manual for the current page in a drawer beside the page. The page and what you have typed stay as they are. |
| **Tours** | **?** at the top right | Point at the real buttons and wait at important steps until you have done them yourself. *Explain this page* shows what the current page can do. In the *learning path* you create a small study yourself, from the first question to an analysis of your own. Its entries start with “Learning path” and can be removed again with one click. |
| **Short guides** | **?** → *Short guides* | One or two pages to read, download and print, e.g. *The first study* or *Measuring with Unicorn and a watch*. The same page holds the whole learning path and the keyboard shortcuts. |

**The way in eight steps**

1. **Start the app.** Choose **EEG Framework** in the Start menu (or the symbol on the desktop). A window of its
   own opens: first the start page, then the app. Log in there. Closing the window ends the program. If the entry
   is missing, the program is not installed yet: [`INSTALLATION.en.md`](INSTALLATION.en.md).
2. **Practise first.** At the first login the app offers the **learning path**: about 45 minutes, in stages. What
   a single page can do is shown by **?** → *Explain this page*. Ready questionnaires, texts and markers come
   with **From a template …** at the top of the pages *Forms*, *Components* and *Marker groups*
   ([chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
3. **Define the procedure.** Think on paper first what happens at one appointment, one thing after the other
   (welcome, consent, questionnaire, measurement, closing). In the app this becomes: **components** (a text, a
   questionnaire …) → **pages** → an **appointment**. Then create the **study**, form **groups** (tab *Groups*)
   and give every group its appointments (tab *Schedule per group*). Details:
   [chapter 3](#3-eine-studie-aufbauen-studienleitung), questionnaires:
   [chapter 4](#4-formulare-und-zusatzangaben). Faster: under *Study setup → Appointments* **From a template …**
   creates a whole ready appointment
   ([chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
4. **Assign subjects.** Create them under *Master data → Subjects*, with an identifier such as `P-001` instead
   of the name, and assign them to a group in the study (tab *Subjects*). Without a group no session can be
   started.
5. **Choose devices** (only when something is measured). Add the Unicorn EEG or the smartwatch to the tab
   *Device pool* of the study. A new installation already has both, the *Unicorn Hybrid Black* with its eight
   channels in the right order. Change or delete them: *Master data → Device models*. Whether a device is
   connected and delivers data is shown by *Biosignals & LSL*.
6. **Rehearse.** Play everything through once with yourself or a colleague, at the measuring station and with the
   real devices. Only then invite the first subjects.
7. **Run the sessions.** *Run → Start a session*: choose study, subject and appointment, start, and go
   through page by page. The app saves at every change of page. Details:
   [chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung).
8. **Evaluate, export, back up.** *Evaluate → Study evaluation* shows progress and answers,
   *Evaluate → Export* delivers files for Excel, SPSS, JASP or R
   ([chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import), [chapter 7](#7-auswertung)). Back up at the
   end of every day of measuring: [chapter 9](#9-sicherung-und-wiederherstellung).

Steps 3 to 5, 7 and 8 are shown by the signpost with your current state: *Done*, *Next*, *Open*. It can be
folded; the app remembers that.

**When something does not work**

* **F1** first: the chapter for the page usually explains what is missing.
* A message of the app says what did not work and why. Please read all of it. The most frequent ones are in
  [chapter 12](#12-haufige-fragen).
* Answers are not lost when the window is closed: an interrupted session continues at the same place.
* If it stays unclear: note the page, what you clicked and what the message says (a photo of the screen is
  enough), and pass that on to your support.

## How do I …? {#wie-mache-ich}

The most frequent tasks and where they are in the app. Even faster: **Ctrl+K** and type a few letters.

| I want to … | Where in the app | More |
|---|---|---|
| start or end the app | Start menu → **EEG Framework**; closing the window ends it | [Chapter 1](#1-erste-schritte) |
| practise without risk | **?** → *Explain this page* or *Next up* (practice study) | [Chapter 1](#1-erste-schritte) |
| create everything once myself, from zero | **?** → *Tours* → learning path; afterwards *Clean up the learning path* there | [Chapter 1](#1-erste-schritte) |
| take over ready questionnaires, texts or markers | **From a template …** on *Forms*, *Components*, *Marker groups* | [Chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| set where messages appear, text size or density | account at the top right → *Appearance & handling* | [Chapter 1](#1-erste-schritte) |
| use the app in full screen | button with the four corners at the top right or **F11** | [Chapter 1](#1-erste-schritte) |
| see all keyboard shortcuts | key **?** (not while typing) or **?** → *Keyboard shortcuts* | [Chapter 1](#1-erste-schritte) |
| see what to do next | Start page → **Signpost** | [Getting started](#einstieg-der-weg-zur-ersten-studie) |
| create a new study | *Study setup → Studies* → **New study** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| take over a ready appointment (whole experiment) | *Study setup → Appointments* → **From a template …** | [Chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| use an existing study as a template | *Study setup → Studies* → **Create a copy** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| show a text or a consent form | *Study setup → Components* (text, or document with reading confirmation) → add it to a page | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| build a questionnaire | *Questions & forms → Questions* → *Questions & forms → Forms* → component “questionnaire” | [Chapter 4](#4-formulare-und-zusatzangaben) |
| pass a questionnaire to another lab or take one over | *Questions & forms → Forms* → *Save as file* (arrow down); there *Form from file …* | [Chapter 4](#4-formulare-und-zusatzangaben) |
| let “None of these” or “Prefer not to say” stand alone | question of the type multiple choice → *Options that stand alone* | [Chapter 4](#4-formulare-und-zusatzangaben) |
| define the procedure of an appointment | *Study setup → Pages* → *Study setup → Appointments* | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| form groups (e.g. control and intervention) | Open the study → tab *Groups*; the appointments of each group in the tab *Schedule per group* | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| create and assign subjects | *Master data → Subjects*; assign: open the study → tab *Subjects* | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| understand what master data and categories are for | help menu (**?**) → tours *Master data* and *Categories*; above every list a sentence explains it | [Chapter 3c](#3c-stammdaten-und-kategorien) |
| show pictures, sounds or videos | *Stimuli & playlists → Stimuli* → *Stimuli & playlists → Playlists* | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| write markers (markers) into the EEG | *Marker management*; they are sent in the *Presentation* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| check whether EEG or smartwatch deliver data | *Run → Biosignals & LSL* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| start LabRecorder | button *Start LabRecorder* in the presentation or under *Biosignals & LSL* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| start or continue a session | *Run → Start a session* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| let the subject fill in alone | when starting the session: *Start in subject mode* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| have a questionnaire filled in at home | *Run → Questionnaire for at home*: make the file, send it by e-mail, read the answer | [Chapter 5a](#5a-fragebogen-fur-zu-hause) |
| see which sessions are still missing | Start page → signpost, or *Study evaluation → Progress* | [Chapter 7](#7-auswertung) |
| read or print a session | *Evaluate → Session history* → report | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| correct a wrong answer | Open the session in the launcher again (*Resume session*) | [Chapter 12](#12-haufige-fragen) |
| enter paper questionnaires afterwards | *Evaluate → Import data* | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| get data for Excel, SPSS, JASP or R | *Evaluate → Export* or the CSV buttons of the study evaluation | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| compare groups or appointments | *Evaluate → Study evaluation* | [Chapter 7](#7-auswertung) |
| back up or restore the data | *Administration → Backups* | [Chapter 9](#9-sicherung-und-wiederherstellung) |
| create an account for a colleague | *Administration → Users* (administration only) | [Chapter 8](#8-administration) |
| set rules for passwords and user names | *Administration → Settings → Security* | [Chapter 8](#8-administration) |
| set the look for the whole lab | *Administration → Settings → Look for everybody* | [Chapter 8](#8-administration) |
| hide unused parts (e.g. pulse & signals live, take-home questionnaire, EEG) | *Administration → Show and hide areas* | [Chapter 8](#8-administration) |
| check whether the installation is in order | *Administration → Test centre → System check* | [Chapter 8a](#8a-testzentrum) |
| work with a tablet in the lab | Start menu → *EEG Framework in the lab network (for tablets)* | [Chapter 10](#10-laborbetrieb-im-netzwerk) |

## 1. First steps {#1-erste-schritte}

**Starting and ending.** Choose **EEG Framework** in the Start menu (or the symbol on the desktop). The program
opens in a window of its own, without address bar and tabs. A start page shows what is being started; as soon as
everything runs, the app appears. **Closing the window ends the program.** A second start while it runs only opens
another window. If the start does not work, the start page names the step, the last messages and the file with the
details (folder `logs`). The window remembers the login separately from your browser.

**Program and data.** Database, media, recordings, backups and logs lie in the **data folder**
(`%LOCALAPPDATA%\EEG Framework\Daten`; in the Start menu: *Open the data folder*), separate from the program. A
new version is installed over the old one and leaves the data as it is. Who works on the program itself uses the
project folder with `setup.bat` and `start.bat` instead of the installation: [`DEVELOPER.md`](DEVELOPER.md).

* **Which version is running?** At the bottom of the help menu (**?** at the top right) and under
  *Administration → Settings → This installation*. That place also says where program and data lie.
* **Update:** when a newer version starts for the first time, it makes a backup **before** any change to the
  database (`eeg_backup_vor_update_…zip` in the folder `backups`; it is never deleted automatically). An
  **older** program does not start on the data of a newer version: it names the version that is needed and
  changes nothing.
* **In the Start menu** there are also *EEG Framework in the lab network (for tablets)*, *Open the data folder*
  and *Create a help package*.
* **Help package:** when something does not work, *Create a help package* collects the logs and technical details
  in **one** file on the desktop, to be sent to your support. Not included are the database, answers, media,
  recordings, passwords and settings; e-mail addresses are removed from the logs. Logs can, however, name accounts
  and identifiers of subjects. The file `README.txt` in the package says what is inside (in an installation in
  German: `LIESMICH.txt`). In the running app: *Administration → Settings → Help and practice* → **Download the
  help package** (right *Settings: View*).
* **Demo study:** *Administration → Settings → Help and practice* creates the demo study “Emotionsstudie 2026”,
  creates it again or removes it (right *Settings: Edit*). Best on a practice computer only: the subjects are
  invented, but they stand among your own data.

**Without Edge and Chrome.** The window of its own is the “app mode” of Microsoft Edge (part of Windows 10 and 11)
or Google Chrome. If both are missing, a black window opens and the app appears in the default browser. Keep the
black window open: closing it ends the program. Tablets in the lab network use their browser (chapter 10).

**Logging in.** At the very first start you create the first administration account. Further accounts are given
out by the administration (*Administration → Users*) with a start password that has to be changed at the first
login. After several wrong passwords the account is locked for a short time; after a longer time without activity
the app logs out (both under *Administration → Settings*). How long a password has to be and whether it needs
digits, upper and lower case letters or special characters is set by the administration (*Administration →
Settings → Security*). While a new password is typed, a list below the field ticks off the rules that are met. The
**eye** at the right of a password field shows what you typed; a second click hides it again.

**Interface.** On the left is the menu with the areas your role may use. At the top right: the **magnifying
glass** (quick search), **?** (help), **four corners** (full screen; a second click, **F11** or Esc ends it),
language and your account (password, PIN for the subject mode, *Appearance & handling*, light/dark, log out). At
the top of the menu the most frequent pages stand in the order of the work: under **Run** *Start a session*,
*Presentation*, *Pulse & signals live*, *Biosignals & LSL* and *Questionnaire for at home*; under **Evaluate**
*Session history*, *Study evaluation*, *Analysis builder*, *Import data* and *Export*.

**Appearance & handling.** With your account at the top right → *Appearance & handling* (or at the very top of
*My account*) you set:

* **where messages appear** (six places: at the top or bottom, left, centre or right),
* **how long** they stay (short, normal, long; errors always stay longer),
* the **text size** (normal, large, very large),
* the **density** (compact shows more rows on small screens),
* whether there are **animations**,
* whether lists show an **ID column** (the internal number of an entry, useful for questions).

Light, dark or as Windows is chosen in the menu under your name. *Show a sample message* shows at once what it
looks like; *Reset* sets everything back. The settings belong to your account and apply on every computer you log
in on. Messages have a **cross** at the right; with the mouse on them they stay. When the administration has set a
**lab standard** (*Administration → Settings → Look for everybody*), everything you do not choose yourself follows
it, the login page as well. *Reset* then goes back to the lab standard.

**Lists.** The button at the top right names what it creates (**New study**, **New subject** …); the dialog carries
the same name. The column **Creator** only appears when entries come from more than one account. The descriptions
of the shipped component types, biosignal types and roles are shown in the language of the app as long as nobody
changed them. In a window narrower than 900 pixels the menu starts closed; the button with the three lines at the
top left opens it.

**Keyboard shortcuts.** The key **?** (not while typing into a field) or **?** → *Short guides* → tab *Keyboard
shortcuts* shows all keyboard shortcuts: Ctrl+K quick search, F1 help for this page, F11 full screen, Esc closes
dialogs and tours, arrow keys in tabs and lists. Below them *Terms explained* opens the glossary beside the page.

**Signpost.** The start page (click *EEG Framework* at the top left) shows the way for one study in five steps:
*Define the procedure*, *Assign subjects*, *Choose devices*, *Run the sessions*, *Evaluate and export*. Every
step carries its state (*Done*, *Next*, *Open*, *Optional*) with the numbers that go with it (e.g. “Completed: 9
of 12”), buttons to the matching pages and *Read in the manual*. With several studies you choose the study at the
top of the signpost. *Fold signpost* makes it small, *Unfold signpost* brings it back. The app remembers choice
and state. It is visible to everybody who may open studies. It only counts what is in the app: whether your
procedure is right in content you check when rehearsing.

**Help for this page.** **F1** or **?** → *Help for this page* opens the chapter of this manual for the current
page in a **drawer at the right edge**. The page stays as it is, also an open dialog with what you have typed. At
the top of the drawer you change the chapter; *Open the whole manual* shows the manual with table of contents and
search in a new window. **F1** once more or the **cross** closes the help. During a tour F1 has no effect.

**Language.** The app, the manual and the tours exist in English and German. Before the login the language chosen
during the installation applies. Every account remembers its own language; change it with the language button at
the top right (*Deutsch* / *English*). The first account takes the language the page was shown in when it was
created.

**Quick search.** **Ctrl+K** (or the magnifying glass at the top right) opens a search field: type a few
letters, choose with ↑ ↓, Enter opens. It finds all pages your role may open, also studies (opens the study) and
subjects by their **identifier** (opens the list of subjects, filtered to this identifier). The quick search
deliberately does not search for names of subjects.

**Dialogs and unsaved input.** If you have already entered something in a dialog and press Esc, click the
**cross** or next to the dialog, the app asks: *There is unsaved input. Discard it?* *Keep editing* leaves
everything as it is. Without input the dialog closes at once.

**Error messages.** When something fails, the message names the reason: *The server cannot be reached* (close
the window and start again; on a tablet: is the device in the same network?), *did not answer in time*, *not
found*, *too large* or *The server reports an error* (details in the file `backend.log` in the folder `logs` of
the data folder). If a page stops because of a program error, a note appears, and the error is recorded in the log
of the server (lines with “Browser error”).

**Tours.** At the first login the app offers the **learning path** (and, for whoever may administrate, the way
*For the administration*). A click on the card starts the first tour. *Later* (also Esc or a click beside the
dialog) closes the welcome. Then a note points at the **?** at the top right, and the question mark pulses until
you have opened the help menu once. The help menu shows three things:

* *Help for this page*: the chapter of the manual,
* *Explain this page*: a short tour of the current page,
* *Next up*: the next tour of the learning path with its progress (“3 of 16 done”).

Below them are the ways to the *Tours*, the *Short guides* and the manual.

A tour consists of steps. Every step highlights an element and explains it. Steps with a pulsing dot wait for
your action (e.g. “choose a study”) and then go on by themselves. If the action was already done when the step
came (e.g. because the page chose the only appointment itself), the step says *This is already done*; then *Next*
goes on. *Skip step* goes on without the action, the **cross** or the Esc key ends the tour. The last step offers
the next tour with *Go on with …*.

The whole learning path is shown by **?** → *Tours* (the page *Guides*, tab *Tours*): finished tours carry a
check, the next one is marked; *Reset progress* removes the checks. There is a short explaining tour for every
area: start page, start a session, session history & reports, evaluation, analysis builder, import & export,
questionnaire for at home, build a study, master data, forms & additional data, categories, stimuli & playlists,
markers, presentation & markers, LSL & smartwatch, pulse & signals live, my account & display and administration.

**The learning path.** These 16 hands-on tours lead through everything you have to do in the lab yourself:
*Basics*, *Create the first question*, *Build a form*, *Build an appointment* (an appointment with a page and a
questionnaire, from the top down), *Create the study* (with group and schedule), *Create a subject*, *Your first
own session*, *Open a report*, *Evaluation*, *Export data*, *Create a stimulus*, *Create a playlist*, *Take over
markers*, *Play the presentation* (without an EEG device), *Make a questionnaire for at home* and *Build your own
analysis*. About 45 minutes altogether, in stages. Every step waits until you have opened or saved the dialog.

You create **real entries**. The tours suggest names that start with “Learning path” (subjects: “LP-001”). **?** →
*Tours* → *Clean up the learning path* removes exactly these entries of your account again (the app first says
what it removes); entries with other names stay. For the administration there are tours of the same kind: *Create
a role*, *Create an account*, *Set up security*, *Make a backup*. The tours are only offered to accounts that may
create the entries.

**Practice study.** **?** → *Tours* → *Create practice study* (or automatically the first hands-on tour) creates
a small study only for your account: “Übung – Studie (your name)” with one group, one appointment (welcome and a
short questionnaire with a scale, a number, the multiple choice “Koffein heute” and text), two practice subjects
(`UEB-…`) and one session that is already finished. Other accounts do not see it. *Delete practice study* removes
it with everything you did in it.

## 1a. Short guides {#1a-kurze-anleitungen}

**?** → *Short guides* opens the page *Guides* with three tabs: *Short guides*, *Tours* (the learning path with
the practice study) and *Keyboard shortcuts*. The short guides are one or two pages long each: **First
installation**, **The first study**, **Measuring with Unicorn and a watch** (EEG with the Unicorn Recorder, pulse
from the watch, without LSL), **Building your own analysis**, **Creating add-ons with AI** and **Two ready
experiments**.

* **Read** shows the guide in the app; *To the page in the app* leads to where it is needed.
* **Download** saves it as one file that opens with a double click in every browser, to pass on by e-mail or on a
  USB stick.
* **Print / save as PDF** prints the guide alone, without the menu. For a PDF file choose *Save as PDF* as the
  printer in the print window.

The guide **First installation** also lies as a file next to the setup file:
`EEG-Framework-Installation-Guide.html` (German: `…-Anleitung.html`).

**From this lab.** Under the guides that come with the program are those your lab writes itself: where the caps
are kept, whom to ask, what applies in the measuring room. Everybody who works with the app can read and download
them.

* **Who may write:** under *Administration → Roles* there is the area **Guides of the lab**. *Edit* writes and
  sees drafts, *Delete* deletes. The template *Studienleitung* brings *Edit* along, administrators may do
  everything.
* **Writing:** **Write an own guide** shows the text on the left and the view on the right at once. The text is
  plain text with a few signs: two hash signs before a heading, a hyphen before a list item, a number with a full
  stop before a step. A small help is under the field, and a new guide starts with an outline to write over.
* **Publishing:** without the tick *Visible for everybody* a guide stays a draft.
* Please do not write names or data of subjects into it.

## 2. Roles at a glance {#2-rollen-im-uberblick}

| Role | typical tasks | most important areas |
|---|---|---|
| **Administration** | accounts, roles, settings, backup, audit log | everything |
| **Study lead** | build studies, forms, stimuli, subjects | studies, forms, stimuli, subjects, evaluation |
| **Experimenter** | run sessions, create subjects, presentation, recordings | start a session, presentation, history |
| **Evaluation only** | read reports, export, evaluate | history, reports, export, evaluation |
| **Subject account** | fill in own questionnaires, look at own data | *My data* |

Rights exist per area in four levels (none, view, edit, delete). In addition a **study role** can give rights
for one study only (or one group) – e.g. “experimenter only in study A”.

**Finer settings.** The role editor shows the areas in two tables: *Work in the lab* and *Administration*.

* The administration is split into areas of their own: *Accounts*, *Roles*, *Settings*, *Show and hide areas*,
  *Backups*, *Audit log and outbox*, *Test centre*. So a person can, for example, make backups without managing
  accounts.
* *Analysis builder*, *Add-ons*, *Biosignals & LSL* and *Import data* are areas of their own as well.
* Under *Studies*, **Set tabs one by one** opens one row per tab of a study: General, Appointments, Groups,
  Schedule per group, Subjects, Device pool and, behind *More*, Logo & poster, Media gallery, Staff, Study roles.
  Without a level of its own a tab follows the area *Studies*. *View* shows the tab, *Edit* changes it, *Delete*
  removes entries in it. The same holds for study roles in the tab *Study roles* of a study.
* For *Sessions* and *Subjects*, **own only** limits the level to entries the person created.

Nobody hands out more than they have: levels above one's own rights are locked in the editor, and the server refuses
them. Whoever has Edit in the area *Roles* may create, change and **copy** roles – without being an administrator.
Under *Administration → Users* every role of an account gets a date **Valid until** (empty = no end); after it the
role gives no rights any more. The same exists for the staff of a study. The eye in the row of an account shows all
rights of that person together: roles with their end, the level per area and the study roles.

**Sign-in per role.** Below the table of rights every role has, the administrator too:

* **Signing in allowed:** *from anywhere*, *only from the lab network* or *only at the computer itself*. Which networks
  belong to the lab is set under *Administration → Settings → Access in the lab network*. Signing in at the computer
  itself always works, so nobody locks themselves out.
* **Require a second factor:** whoever has the role sets up an authenticator app at the next sign-in
  ([chapter 8](#8-administration)).

## 3. Building a study (study lead) {#3-eine-studie-aufbauen-studienleitung}

**Terms.**

![A study, tab for the procedure per group: every group goes through its appointments in a fixed order](bilder/en/studie.png)

* **Component** (*Study setup → Components*): one element of a page – text, questionnaire, document with reading
  confirmation, device setup, upload of a recording, gallery, add-on of your own.
* **Page** (*Study setup → Pages*): groups components and defines who sees it: everybody, only the subject or only
  the study team.
* **Appointment** (*Study setup → Appointments*): the sequence of pages a subject goes through in one sitting,
  e.g. “preliminary talk”, “measurement A”.
* **Study** (*Study setup → Studies*): name, period, place, logo/poster; in it **groups** (study arms) with their
  appointments in an order (crossover is possible), the **subjects** of the groups, the **device pool** and the
  **study roles**.

**Building an appointment.** Under *Study setup → Appointments* a click on the name (or the symbol with the
blocks) opens the builder of the appointment. On the left are the pages in their order with their components, on
the right the chosen page as it appears in the session. A new appointment opens the builder right after it was
created.

* Create a **new page** or insert an existing one.
* Create a **new component** on a page (text or questionnaire from a form) or insert an existing one.
* Change the order with the arrows.
* Take pages or components out again. They stay in the lists *Pages* and *Components*.
* The pencil opens the component for editing and leads back afterwards.

Every change is saved at once. If a page also belongs to other appointments, the page says so: changes to its
components then apply there as well.

**Preview.** The eye in the lists *Components*, *Pages* and *Appointments* (and in the tab *Schedule
per group*) shows the content as the subject sees it in the session, for appointments page by page. You may try
everything; nothing is saved. Device setup and upload appear as placeholders, an add-on can be started with **Try
it**.

**Recommended order.**

1. Master data: locations, device models (e.g. Unicorn with channels and default settings), subjects.
2. Forms (chapter 4): questions → forms.
3. Create an appointment and build it (see above). The way through the lists works too: components → pages → appointments.
4. Create the study, assign appointments, form groups, assign subjects, define the devices per appointment.
5. Play it through completely once with your own practice study or a test subject.

**Important:** when a session starts, the pages of the appointment are **frozen**. Later changes to pages, components
or forms do not change sessions that have already started. So reports always show what the subject really saw.

**Copy instead of building anew.** In the lists of components, pages and appointments **Create a copy** makes an
independent copy (“name (Kopie)”). The original stays as it is. For a page or an appointment the copy refers to
the same components or pages.

In the list of studies **Create a copy** copies the **structure** of a study under a new name: description, place
and period, appointments, groups with their procedure, devices with their settings, study roles, gallery and the
forms of the study. **Not** copied are subjects, sessions, recordings and who works in the study: the new study
starts empty, e.g. for a follow-up study or a pilot run. This needs the right *Studies: Edit*; the copy is listed
in the audit log.

**Preview of a text component.** When editing a text component, *Preview: how the text looks in the session* below
the editor shows how the text will look for the subject later.

**Stimuli and markers.** Under *Stimuli & playlists → Stimuli* there are pictures, sounds, videos and tasks with a
duration and optionally a start code of their own; *Stimuli & playlists → Playlists* put them in order (also
shuffled). Under *Marker management* you define marker values, groups, pairs and keyboard shortcuts. Without a
file of your own, **Use the sample picture** or **Use the sample tone** makes a simple picture or a short tone to
try things out when you create a picture or a sound, e.g. in the tour *Create a stimulus*.

**Add-ons.** Tasks of your own (e.g. reaction time) as one HTML file. The app supplies a template with which an
AI can write the add-on; check it in the test window before use. Details: [`addons.md`](addons.md).

## 3b. Ready content: questionnaires, texts, markers, tasks and experiments {#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente}

The app brings ready parts to start with. They are where you need them:

| where | button | what there is |
|---|---|---|
| *Questions & forms → Forms* | **From a template …** | the seven ready questionnaires |
| *Study setup → Components* | **From a template …** | welcome, instruction, goodbye, consent (sample), the eight ready tasks |
| *Marker management → Marker groups* | **From a template …** | standard markers, markers with disturbances |
| *Study setup → Appointments* | **From a template …** | the two ready experiments (a whole appointment each) |

Tick, then **Add** (for the experiments: **Add** on the card). Afterwards they are ordinary entries that you
change, rename or delete. Nothing is added twice: what is
there already says *already there*; adding again changes nothing of what you made of a template. The button is
shown to whoever may create entries on that page.

| Template | what is created |
|---|---|
| Demographics | form: age, gender, handedness, education, first language, glasses |
| Condition before the measurement | form: sleep, tiredness (scale), caffeine today (multiple choice), last meal, medication |
| How it went | form: effort and concentration (scales), discomfort, comment |
| EEG protocol for the experimenter | form: cap size, signal quality before the start, room temperature, disturbances |
| Before an EEG measurement | form: neurological condition, regular medication, writing hand, vision aid, hair without hair products, metal at the head, alcohol, nicotine |
| Sleep last night | form: hours of sleep (last night and usual), minutes to fall asleep, how often woken up, sleep quality and how rested (scales) |
| How I feel right now (short) | form: relaxed, comfortable, tired – three scales from 1 to 10, shown as one small table in the session; for before and after a measurement |
| Informed consent (sample) | text component with placeholders and a questionnaire component with the required question “I agree to take part” |
| Welcome, instruction, goodbye | three text components |
| Standard markers | marker group: stimulus, transition and pause (start/end, values 1–6) with the roles of the presentation set, key M for a manual marker (9) |
| Markers with disturbances | marker group: the standard markers plus keys for disturbances – B movement, G noise, V visual, S other, E end of the disturbance (values 91–94 and 99). The analysis builder can leave these times out (section 7a) |

The names start with “Template – …” and come in the language of your account. Replace the sample text of the
consent with the text of your ethics committee. The questions are general and written for this project.
Published questionnaires with a licence you enter yourself. It needs the right *Studies: Edit* (texts, consent),
for forms *Questions & forms: Edit*, for the markers *Markers: Edit*. A whole example study with pictures, subjects and
sessions is created under *Administration → Settings → Help and practice* (only on a practice computer). The keys for disturbances work in the
presentation of the stimuli, not while an add-on task is running.

**Ready tasks.** Under *Components → From a template …* there are eight tasks the app brings along. **Add** creates a
component of the type add-on (“Template – …”) that you put on a page like any component. Every task sends its
markers itself and saves its results as answers, plus every trial as a list (“single values”) that the analysis
builder turns into rows with *Reshape → Unpack a list*.

| Task | what it does | Markers |
|---|---|---|
| Resting EEG (eyes open / eyes closed) | fixation cross, sections with eyes open and closed in turn, a tone at each change | 21, 22, 29 |
| Breathing guide | a circle grows and shrinks in the rhythm of breathing, e.g. 6 breaths per minute | 71, 72, 73, 79 |
| Oddball (tones) | frequent and rare tones; press the space bar at the rare one or count silently | 31, 32, 33 |
| Go/No-Go | press at the green circle, not at the orange square – hits, false alarms, reaction time | 41, 42, 43 |
| Stroop (colour and word) | colour words written in a matching or a different colour; the result is the difference of the reaction times | 51–54 |
| n-back (letters) | press when the letter is the same as n steps before (n = 1 to 3) | 61, 62, 63 |
| Rate and rank stimuli | the assigned pictures and sounds one after the other, a rating after each (and up to three further questions), a ranking to drag at the end | 80–84, 89 |
| Paired comparison | every stimulus against every other: which one is liked better? Gives a ranking and shows how consistently somebody judges | 85, 86 |

* Durations, counts and texts are changed in the component (*Study setup → Components*). **Test run** tries the
  task without saving anything. What the person sees follows the language of the app; the settings in the
  component are labelled in German.
* “Rate and rank stimuli” and “Paired comparison” need pictures or sounds from the media library (*Images and sounds
  for the add-on*). The order of the stimuli is random, as assigned or **taking turns**: every session starts one
  stimulus later. That balances the position of the stimuli but is not a fully counterbalanced design.
* The markers are made in the browser at the moment a stimulus appears or a tone starts. That is enough for an
  overview of sections; event-related potentials to the millisecond need a lab setup that measures the delay of
  screen and sound output.
* It needs the right *Studies: Edit*.

**Ready experiments.** Under *Study setup → Appointments* **From a template …** offers two
whole experiments: **Alpha with eyes closed** and **Comparing stimuli**. **Add** makes an appointment
“Template – Experiment: …” (if it does not exist yet); you add it to a study like any appointment (study → tab
*Appointments*). The appointment has a welcome, a
short question about how the person feels, the device setup, the task and the page for the recording
(experimenter only); “Comparing stimuli” also asks how the person feels afterwards. The task and the form are
created along with it when they are missing. Groups, devices and subjects you set in the study. For the analysis the analysis builder has the template of the same name, to practise with
invented data there are the practice templates under *New analysis*. It needs the rights *Studies: Edit* and *Questions & forms: Edit*. Step
by step: the short guide **Two ready experiments**.

## 3c. Master data and categories {#3c-stammdaten-und-kategorien}

**Master data** (menu *Master data*) exists independently of a study. You create it once and then pick it in many
studies instead of typing it again each time. Above every list a sentence says what it is for.

| Page | What for | Where it is used |
|---|---|---|
| Subjects | identifier, if wanted name and date of birth (right of its own: *Subjects*) | study → tab *Subjects*, sessions |
| Locations | rooms or labs where you measure | details of a study, session history, reports |
| Device models | devices with their EEG channels in the order of the device and default settings | device pool of the study, component *Device setup* |
| Manufacturers | manufacturers of the device models | device models |
| EEG channels | electrode positions, e.g. Fz, Cz, Pz (10-20 system) | device models |
| Kinds of biosignals | e.g. heart rate with its unit; the unit is stored with every recording. The kinds that come with the app are shown in the language of the account as long as their name is unchanged | biosignal recordings, e.g. from the smartwatch |
| Frequency bands | the bands of your lab | without a further setting documentation only – the band power then uses delta 1–4, theta 4–8, alpha 8–13, beta 13–30 and gamma 30–45 Hz. *Administration → Settings → Calculate the band power with the frequency bands of the lab* switches over: report, study evaluation and analysis builder then use this list (up to 12 bands; they may overlap). *Relative* then means: share of the power between the lowest and the highest band edge. The page shows at the top what is counted with at present |
| Component types | kinds of components, tied to the program | components – do not change the identifier |

Locations, manufacturers, frequency bands, channels and subjects can get additional forms of their own through the
registry, e.g. “Room temperature” for a location (section 4).

**Categories** (menu *Master data → Categories*) are labels for order, e.g. studies into “Pilot” and “Main study”.
At the top of the page you choose under *Categories for* what is sorted.
Every kind of entry has its own list. Above every list it says what it sorts and where the category is chosen, with
a link there; the column *Used* counts the entries with this category.

* A category is chosen in the dialog of the entry (field *Category*); the column *Category* of the lists filters by it.
* **Form categories** are more than order: with them the registry decides which table gets which additional forms
  and which of them are required.
* **Other recording:** whoever uploads an other recording in a session (component *Recording upload*) has to
  choose one of these categories. Create fitting ones, e.g. “Video”.
* *Administration → Settings → Categories are required* asks for a category in every dialog.
* Before deleting, the app shows which entries carry the category.

The tours *Master data* and *Categories* in the help menu (**?**) show both on the real pages, as do *Stimuli &
playlists* and *Markers*.

## 4. Forms and additional information {#4-formulare-und-zusatzangaben}

A form has two uses: as a **questionnaire in the session** (component “questionnaire”) or as **additional data
(metadata)** on an entry, for example the handedness of a subject (see *Additional forms on tables* below).

**Questions** (*Questions & forms → Questions*) have a type:

| Type | Input in the session | stored as | Limits |
|---|---|---|---|
| Text | text field | text | max. length |
| Whole number / number | number field | number | min / max |
| Yes/No | tick | true / false | – |
| Scale (Likert) | points, e.g. 1–5, with labels at the ends; from 12 points (e.g. 0–100) a slider | number | range (max. 101 points) |
| Single choice | one option | the option | – |
| **Multiple choice** | any number of options | list of the options | at least / at most ticked |
| Ranking | move options up/down | list in ranked order | – |
| **Date** | date field | `YYYY-MM-DD` | – |
| **Date and time** | date + time | `YYYY-MM-DDTHH:MM` | – |
| JSON | text field | JSON (e.g. results of an add-on) | – |

**Slider.** A scale with 12 or more points, e.g. 0–100, is shown as a slider, in the session and in
the questionnaire for at home. The slider only counts as answered once somebody has moved or clicked it; so no
answer is made “by accident” in the middle. Several scales with the same points and labels in a row are shown as
one table (matrix); sliders stay single.

**Options that stand alone.** For a multiple choice you tick in the dialog of the question which options
allow no others next to them, typically “None of these” or “Prefer not to say”. Whoever ticks one of them in the
session or in the questionnaire for at home clears all others; ticking another option afterwards clears it again.
The server refuses an answer that mixes both (also in an import). Such options are set apart by a thin line. An
example is the caffeine question of the practice study and of the template “Condition”.

**Forms** (*Questions & forms → Forms*) are lists of questions in a fixed order; every question in them
is **required** or optional. In the session a form appears through the component “questionnaire”; several scales
with the same range are shown as a matrix.

**A form as a file.** The button *Save as file* (arrow down) in the row of a form saves it with all questions and
their settings as `<name>.eeg-form.json`, without answers and without people. In another installation *Form from file …*
opens the file and first shows what will happen: **new**, **exists – used as well** (same name, same settings) or
**new, other name** (same name, other settings; then “Name (2)”). Only *Import* creates anything; nothing that exists
is changed. Saving needs the right to read forms, taking over the right to edit them. The category of each question
travels along; new questions land in the category of that name, without one in “From file”. The category
of the form travels along as well.

**Copy a form.** The button *Copy* (two sheets on top of each other) in the row of a form creates “Name (2)” with the same questions, the
same order, the same required flags and the same category, e.g. for a variant of a questionnaire. The questions
are shared, not doubled.

**Additional forms on tables (metadata).** Forms can also be attached to entries of other tables, e.g. to stimuli
(“valence”, “arousal”), places, studies, playlists, marker groups, manufacturers, channels, sessions and
**subjects** (e.g. handedness, visual aid). Which table gets which form **category** is defined by the
**registry** (*Questions & forms → Registry*). There a category can also be **required**: entries without such a
form show a warning triangle in their table, and *Only incomplete* filters exactly these entries. For sessions the history
shows the note “required form” and the data filter *Required form missing*.

In every table with additional forms:

* Buttons of the row: label = look at forms, form sheet = add/edit, warning triangle = required form missing.
* **Filter**: search entries by answers (text contains, number greater/smaller, date before/after, option
  ticked), several rules with AND/OR.
* **CSV**: all additional forms of the table as a file – one row per entry, one column per question (multiple
  choice and ranking: one column per option). The same file can be changed and read in again through *Import
  data → Forms of a table*.

Forms of subjects can only be read with the right *Subjects*; the person themselves sees them under *My data*.

## 5. Running a session (experimenter) {#5-eine-sitzung-durchfuhren-versuchsleitung}

**Two ways to record.**

![Start a session: choose study, subject, group and appointment](bilder/en/sitzung-starten.png)

* *Simple:* the Unicorn Recorder records the EEG, the presentation sends every marker straight to it, and the file
  is uploaded in the session afterwards. The app stores the pulse of a watch or another signal in the session. This
  needs neither LSL nor LabRecorder.
* *Everything in one file:* with LSL and LabRecorder EEG, markers and further devices land in one XDF file with a
  common time base (*Biosignals & LSL*). This is needed when two devices have to match to the millisecond.

Both also work at once, and without EEG just as well, for example pulse and markers only. You choose it in the
presentation under **What is recorded?**:

* **EEG with the Unicorn Recorder:** the card shows where the markers go (standard: this computer, port 1000). *Send
  test marker* sends one marker to try it out; it must be visible in the Unicorn Recorder. If the Unicorn Recorder
  runs on another computer or with another port, *Change target* helps.
* **Pulse of the watch into the session:** the recording starts and stops with the presentation. A session has to be
  chosen for it. If the watch does not send yet, the pre-check points it out.
* **All devices into one file (LSL):** LabRecorder starts and stops with the presentation.

If nothing is ticked, the markers are only in the log of the session. They are always there.

Whoever never needs LSL hides *EEG & biosignals* under *Administration → Show and hide areas*; the presentation
then no longer offers an LSL recording.

**The procedure.**

1. **Start the session** (*Run → Start a session*): study (if there is only one, it is already chosen) → subject
   (create new subjects right here) → group (automatic with only one group) → appointment (automatic with only one
   appointment). Place and *Show pages for* (everybody, subject only, experimenter only) are folded under *More*.
   Options: *Subject fills in* (later with an account of their own), *Start in subject mode* (locked window).
2. **The session** leads through page by page. Answers are saved at every change of page; an interrupted session
   continues at the same place when it is opened again. The app shows invalid input and missing required
   questions at once. Who closes or reloads the page with answers that are not saved yet is asked first. If a
   session cannot be loaded (deleted, server not reachable), the app says so and offers *Try again*.
3. **Presentation** (*Run → Presentation*, best on a second screen): link the session, choose playlist and marker
   group, wait for the pre-check, start. The three fields also search by study, subject and category while you
   type. The cards *Markers of the run* and *Markers by hand* appear as soon as a marker group is chosen. Every
   marker appears in the log with its confirmation. Photodiode, transitions, breaks and the black screen are
   folded under **Options**. The pre-check shows only what is still missing: grey with an empty circle = still to
   be chosen, red = a real problem (e.g. engine not connected). What is fine is folded below; when everything is
   met it says *Everything is ready*.
4. **LSL recording** (optional): LabRecorder writes EEG, markers and smartwatch into an XDF file. The app starts
   and stops the recording and assigns the file to the session. Details: *Biosignals & LSL* below.
5. **Device setup** in the session: document channel quality and changed settings.
6. **Notes** on the session (incidents, deviations) in the history or the report.

**Biosignals & LSL.** The page leads in three steps: **1 Connect the devices** (start a source; what is connected
appears as a stream), **2 Check the signal** (live curves), **3 Record** (start the recording and assign files to
a session). The line at the very top says whether LSL is ready and LabRecorder is running. Network, folder and
versions are folded under *Settings and technical details*.

* **LabRecorder:** if it is not running, the button **Start LabRecorder** starts it, with the remote control on.
  The app looks for LabRecorder in the program (the setup brings it along) and in the usual places. Another place
  you enter under *Settings and technical details*.
* **In the presentation** the LSL recording appears as soon as *All devices into one file (LSL)* is ticked. If the
  recording is to run before it or go on after it, untick *Start and stop with the presentation* and start it by
  hand.
* **Several computers:** in the mode *Local* LabRecorder records only the streams of this computer. In the mode *Lab*
  streams of other computers go into the file too; the check names them before the start.
* **Free space:** the check shows the free space of the recording folder. Below 1 GB a warning appears with the
  approximate hours of EEG that still fit. Below 100 MB the recording does not start, because a full drive would
  stop it in the middle of the session.
* **Pulse & signals live** shows the pulse of the smartwatch without LSL and records it into a session. When a
  watch, a phone or a small program sends another signal (e.g. skin conductance), it appears there as a further
  signal to choose. Name and unit come from *Master data → Biosignal types* (same code). If the device sends over
  Wi-Fi, the program has to be started with **EEG Framework in the lab network (for tablets)**; with the normal
  start it cannot be reached in the network.

**Questionnaire at home.** If the subject is to fill in a questionnaire before the appointment, this works
without an account by e-mail: [chapter 5a](#5a-fragebogen-fur-zu-hause).

**Subject mode.** The window shows only this session; leaving it needs the PIN or the password.

## 5a. Questionnaire for at home {#5a-fragebogen-fur-zu-hause}

Subjects can fill in the questionnaire of an appointment **at home** – without an account, without an
installation, without the internet. The EEG Framework stays on your computer; only a file is sent by e-mail.
Everything about it is on one page: *Run → Questionnaire for at home*.

![Questionnaire at home: make the file, send it, read the answer in](bilder/en/fragebogen-zu-hause.png)

**How it works**

1. **Make the file.** Choose study and appointment. The list shows all subjects of the study with their state
   (*no file yet*, *file made, no answer yet*, *answer read*, *started in the lab*). Tick subjects and **Make the
   file** – for one subject this gives `Fragebogen_<identifier>_Termin<no>.html`, for several a ZIP file with
   one file per subject. Optional: **Answer to (e-mail address)** (it then stands at the end of the
   questionnaire) and **Note for the subjects** for the first page, e.g. “please fill in by Friday”. The session is created in
   the process if it does not exist yet.
2. **Send it by e-mail.** Send the file to the subject as an attachment with your own mail program. Open it
   yourself once before (double-click) – this is how the subject sees it. **Show e-mail template** gives you subject and
   text with instructions and a deadline, to copy or straight in the mail program; you attach the file yourself.
3. **The subject fills it in.** They open the attachment in the browser of their computer, answer the questions
   page by page (German or English; required questions and limits are checked as in the lab; a break is
   possible) and choose **Save the answer file** at the end. They send the file
   `Antwort_<identifier>_Termin<no>.json` back as an attachment.
4. **Read the answer.** On the same page, under *Read the answer*, choose the answer files (several at once are
   possible) and **Check**: the app shows for every file which subject and appointment it belongs to and what
   would be saved. Only **Save answer(s)** writes the answers into the session. There they then stand exactly as if they
   had been entered in the lab (report, export, evaluation).

**What goes into the file.** The texts and questionnaires of the pages subjects may see (scope *all* or *subject
only*), with all types of questions. **Not** in the file: pages for the team only, pictures/sound/video,
documents with reading confirmation, galleries, components of your own (add-ons), device setup and recordings –
all of that needs the lab computer and stays for the appointment in the lab. Before making the file the page
names what is in it and what stays for the lab. So an appointment can begin at home (questionnaire) and go on in
the lab (measurement).

**Data protection.** The file and the answer contain only the **identifier** of the subject, never the name and
never the group. The file loads nothing from the internet and sends nothing there; the answers leave the
subject's computer only with their e-mail. E-mails themselves are not encrypted – hence the identifier instead
of the name.

**When something does not work**

| What happens | What helps |
|---|---|
| The mail program refuses the HTML attachment. | Put the file into a ZIP file (right-click → *Send to → Compressed (zipped) folder*) or share it through the university cloud. |
| The subject cannot send an attachment back. | Open *The attachment does not work?* at the end of the questionnaire: the **answer code** (text between `EEG-ANTWORT:` and `:ENDE`) goes into the e-mail. On the page choose *Paste an answer code from an e-mail* and paste the text of the e-mail. |
| The subject sends back the questionnaire itself instead of the answer file. | The app recognises that and says so. The subject opens the file once more – their input is still there – and chooses *Save the answer file* at the end. |
| The attachment cannot be filled in on a phone. | The file is made for the browser on a computer (Firefox, Chrome, Edge, Safari). |
| The session already holds another answer. | It stays as it is; the check shows it. Only with the tick *Replace answers that are already in the session by those of the file* is it overwritten. |
| “The session was reset …” | When a session is reset, files made before lose their validity. Make a new file and send it. |
| A file went to the wrong subject. | The answer always lands in the session the file was made for – recognisable by the identifier in the head of the questionnaire and in the check. If in doubt, reset the session and make new files. |

In the history (*Session history*) and in the report a session shows whether a file was made and whether the
answer has been read already (envelope). The right *Sessions: Edit* is needed – also as a study role.

## 6. After the session: history, reports, export, import {#6-nach-der-sitzung-verlauf-berichte-export-import}

* **History** (*Evaluate → Session history*): all sessions by study, subject and appointment; filters for period,
  appointment and status, under *More filters* for place, data (no recording, marker deviation, open reading
  confirmation, channel problems, notes, required form missing), text in the notes and additional data. The
  status shows filled-in pages, recordings, LSL matching and problems. *Export* at the top right takes the
  filtered sessions along; *Expand all* opens and closes again.
* **Reports**: single report of a session, report per subject or per appointment – printable. They are opened from
  the history; a bookmark to a report page without a chosen session shows a note with the way back to the
  history.
* **Export** (*Evaluate → Export*): ZIP with answers (wide: one row per session; long: one row per answer),
  device setups, files, an evaluation script for XDF and, if wanted, a BIDS data set. No names, no date of birth
  (only the age at the session).
* **Import** (*Evaluate → Import data*): lists of subjects, questionnaire answers (e.g. paper sheets),
  additional information per session (e.g. results from MNE/EEGLAB/R) and forms of a table – as CSV or Excel.
  Always *Check* first: the app shows for every row what would happen; only *Import* saves. The mode that fills
  gaps only fills empty fields, the mode that overwrites replaces existing values. Empty cells never delete
  anything.

![The report of a session with the answers of the subject](bilder/en/bericht.png)

## 7. Evaluation {#7-auswertung}

*Evaluate → Study evaluation*, choose a study:

![The study evaluation, progress tab: state of every subject per appointment](bilder/en/auswertung.png)

* **Progress**: per subject and appointment missing / empty / started / complete – also planned appointments.
* **Questions**: per question, group and appointment: n, mean, SD, median, range (numbers, scales), distribution
  (choice; multiple choice as the share of those who answered), mean rank (rankings), earliest/latest date. With
  *Split by* you separate the answers by the answer to another question – from the additional form of the
  subject (e.g. “handedness”) or from a form of the session (e.g. “condition A/B”). Groups are combined in the
  process, appointments stay separate; sessions without an answer stand under *no answer*. Offered are questions with
  few possible answers (yes/no, choice, scale, text, whole number); the CSV file has the condition as its last
  column.
* **Biosignals**: mean of a stream (e.g. heart rate) or EEG band power (delta to gamma) per stimulus, group and
  appointment – or per **condition**: if you choose a question of the additional forms of the stimuli (e.g. “valence”)
  at *Summarise by*, all stimuli with the same answer are combined.

Every table is available as CSV for R, SPSS, JASP or Python. The evaluation describes; tests you calculate with
these programs.

## 7a. Analysis builder {#7a-analyse-baukasten}

*Evaluate → Analysis builder*. Here you build analyses yourself, block by block and like a recipe
from top to bottom. Under every block there is a small table: it shows what the step did to the data.

![An analysis in the builder: blocks from top to bottom, the result under each](bilder/en/analyse-baukasten.png)

1. **New analysis** → choose a template and give it a name. The templates stand in three groups: *For
   your data* (empty, questionnaire, heart rate, alpha power, LabChart file, *Alpha with eyes closed*, *Comparing
   stimuli*), *Practice with the tours* and **Examples: every function once** – five ready analyses with an invented
   example study (see below) that together show every block, every calculation, every chart and every test.
2. In the first block **Data** choose the kind and the study, if you like also group and appointment.
3. **+ Add a block** adds further blocks. The choice opens as a window in the middle, the new block
   appears at the end and comes into view. ↑ and ↓ change the order, the cross removes one.
4. **Result as CSV** saves the table of the last block, e.g. for JASP, R or Excel.
5. **Save as report** puts the whole analysis into one file: every block with its settings, the first
   rows of its table, the chart as a picture and the result of a test, at the end the result table. The file opens
   with a double click in the browser and can be printed (also as a PDF).

The blocks:

* **Data**: questionnaire answers (one row per session, one column per question), heart rate of the smartwatch
  or EEG band power of the Unicorn (one row per session and section between two markers, usually a
  stimulus). The band power is a rough overview without a filter and without removal of artefacts.
  **Example study**: 30 invented people in three groups (training, relaxation, control) with age, sex,
  coffee, sleep and five questions on well-being (the third worded the other way round, one answer missing), and a
  measurement at rest, task and recovery (heart rate, share of alpha, in the task reaction time with two people far
  too slow, and errors). The five examples: *Scoring a questionnaire*, *Repeated measurement*, *Relationships*,
  *Reaction times*, *Frequencies*. Only *Unpack a list* is missing, because it needs the list of an add-on.
  **Practice data** are invented numbers to try things out – 20 people in two groups, a questionnaire
  and a measurement, also a resting EEG with eyes open and closed and a study with rated songs. None of
  it comes from your studies. The EEG band power can fetch **all bands** at once (one column per band)
  and **leave out disturbances**: markers whose text contains a word (e.g. “Disturbance”) start no section of
  their own; the time from such a marker to the next one that says “end” does not count, plus a buffer before and
  after (1 s, at most 30 s). Without an end only the buffer around the marker is left out. Below the block you
  read how many seconds were left out. For heart rate and EEG you can also add a **property of the stimuli** as the
  column “Condition” – a question of the additional form of the stimuli, e.g. the genre.
* **Filter rows**: keep only rows that meet a condition (is, greater than, contains, is empty …), also
  *without outliers* (values outside 1.5 box lengths, as in the box plot).
* **Choose columns**: keep only the columns you need – and rename them if you like.
* **Calculate a new column**: mean or sum of several columns (e.g. a scale score), difference, ratio,
  reversing a scale or z score. If a value is missing in a row, the new column stays empty there. For the mean you
  can enter how many answers must be there at least – then it is calculated from those that exist.
  Further calculations: **rank** (1 = largest or smallest value, equal values share the mean rank), **change
  from rest** (difference or percent to a reference value of the same person, e.g. alpha minus alpha at rest),
  **make classes** (e.g. age groups), **recode** (replace values, e.g. yes becomes 1) and **mark outliers**. Rank,
  z score and outliers can be worked out *per group*, e.g. per person.
* **Reshape**: *Wide* turns the values of one column into columns of their own (one row per person,
  one column per condition – what the paired test needs), *Long* stacks several columns. If there are several
  rows for a person and condition, *Wide* averages them and says so. *Unpack a list* turns the single
  values of an add-on into one row per trial or stimulus.
* **Summarise**: per group (up to three columns) n, mean, SD, standard error, median, minimum and
  maximum, or count only. Also the **relationship of two columns per group** (n, r, Spearman's ρ and
  Kendall's τ), e.g. for every person how well rating and measurement fit together.
* **Join**: adds the columns of a second table – e.g. the answers of the questionnaire to every heart
  rate row. The app joins by the session by itself (otherwise by the subject); other columns you choose yourself.
  The second table may have only one row per key; rows without a partner stay with empty columns or are left out.
  The second table can also be the **result of another analysis**: so you first summarise a measurement per
  person (an analysis of its own) and then add it to the questionnaire. The other analysis is run with its own
  data; it may not add a further analysis itself.
* **Sort** and **Chart**. The charts:
  **bars or line** (several rows of the same category are averaged);
  **means with error bars** (± one standard error or the 95 % range of the mean, the numbers below);
  **histogram** for the distribution of one column; **box plot** for distributions (box = middle half, line =
  median, circles = outliers, the numbers of the boxes below). The box plot needs the single rows, so use it before
  summarising. The **scatter plot** shows the relationship of two number columns: every point one row, with the
  dashed line of best fit and below it n, r, r², p, slope, intercept, Spearman's ρ and Kendall's τ (for ranks and
  short scales; τ up to 2000 rows), with “Colours by” for every group and for all together. **Save as picture**
  under every chart stores it as a PNG file, always light (dark writing on white), also in the dark theme; the
  same holds for the pictures in the report.
* **Test**: checks a difference with a t test. *Two groups of different people* (Welch t test): a number
  column and the column with the groups; with more than two groups you choose two. *The same people twice* (paired
  t test): two number columns, e.g. before and after. The result is written as a sentence (means, difference with
  its 95 % range, t, df, p and the effect size d), below it one sentence on what it means, and the numbers as a
  table. The test is two-sided and needs **one row per person** – the builder warns when a subject appears several
  times, with fewer than ten values and with several tests in one analysis. t, df, p and the 95 % range are the
  numbers R (`t.test`) gives as well. d is Cohen's d with the pooled standard deviation, for the paired test d_z
  (mean difference divided by the spread of the differences); some programs standardise differently for the Welch
  test – with groups of the same size the result is the same. **More tests**:

  | Test | what for | Result |
  |---|---|---|
  | One-sample t test | one group against a fixed value, e.g. against 0 | t, df, p, 95 % range, d |
  | Mann-Whitney U test | two groups without a normal distribution, e.g. ranks or short scales | U, p, r (rank-biserial) |
  | Wilcoxon test | the same people twice without a normal distribution | W, p, r (rank-biserial) |
  | One-way ANOVA | more than two groups of different people | F, df, p, η² – says *that* groups differ, not which ones |
  | Chi-squared test | two features with categories, e.g. group and yes/no | χ², df, p, Cramér's V, the cross table |
  | Cronbach's alpha | do the questions of a scale fit together? | α, per question the item-rest correlation and α without that question |

  The rank tests work like R: exact without equal values and with fewer than 50 values, otherwise with the normal
  approximation (corrected for equal values and continuity). The chi-squared test uses the Yates correction for a
  2×2 table and warns about small expected counts. All numbers were checked against SciPy.

Every change is saved by itself. Everyone with the right *Reports: view* sees the analyses of the team and
builds their own; only whoever created an analysis can change or delete it – the others make a copy. The
builder describes, draws and runs the tests above; everything beyond that (comparisons after an ANOVA, several
factors, repeated measures with more than two points in time, regression with several predictors, mixed models)
you calculate with the CSV file in JASP, R or SPSS. To try it out: *Build your own analysis* on the learning path
and the practice templates under *New analysis* (*Practice with invented data*) – *Join a questionnaire and a measurement* (join two
tables, draw the relationship, check the difference between the groups), *Alpha with eyes closed* (summarise per
person, reshape, paired test) and *Comparing stimuli* (change from rest, and why you do not throw all points
of all people into one pot).

**Add-ons**: At the bottom of the page are own blocks from an HTML file, e.g. written by an AI
(*Copy AI template*, guide in `docs/addons.md`). Two examples come with the app and are added with one click:
**LabChart-Text einlesen** reads text exports of LabChart Lightning (EMG practical course) and calculates mean,
RMS, maximum and minimum per section and channel – for that choose the kind *Read a file with an add-on* in the
block **Data** and read the files; the table is saved with the analysis, the file is not. **Prozent vom Maximum**
converts a column into per cent of its maximum (% MVC). Add-ons run sealed off in the browser, without internet.
An add-on may give the data for **one chart** (line or bars) beside its table; the app draws it above the
table. “LabChart-Text einlesen” shows the curve of the first file that way (setting *Kurve zeigen*). An example that
exists in a newer version is brought up to date by the button *… – new version* (with the circular arrow).

**Create an add-on with AI**: You can describe what you need but cannot program? The assistant
*Create an add-on with AI* (at the add-ons) leads to your own block in four steps:

1. **Describe** – in plain words what the add-on should do (examples to click help).
2. **Ask the AI** – *Copy the order for the AI*, paste it into an AI (e.g. ChatGPT, Gemini, Copilot, Claude or the
   AI of your university) and send it. No research data and no names belong into the AI.
3. **Paste the answer** – paste the whole answer of the AI. The app checks it at once; on a problem,
   *Copy the problem for the AI* gives the text you hand back to the AI.
4. **Try it out and save** – the app tries the add-on on an example table (or your file).

To read up: the short guide **Creating add-ons with AI**; *Insert an example answer (to practise)* in the assistant tries the way without an AI.

## 8. Administration {#8-administration}

* **Accounts** (*Administration → Users*): create, start password, print an access sheet with QR code, lock.
* **Roles** (*Administration → Roles*): rights per area; viewing the app as a role shows it with the rights of
  that role. Study roles you create in the study concerned.
* **Settings**: automatic logout, lock after failed attempts, categories as required, retention of audit log
  and outbox, **automatic backup** (chapter 9).
* **Security** (*Administration → Settings*): minimum length of passwords (6–64, default 8, recommended 10 or
  more), if wanted a digit, upper and lower case letters and a special character, minimum length of user names
  (1–30, default 3; also for accounts of subjects). The rules apply to every new password and every new user
  name; existing passwords stay valid until they are changed – nobody is locked out. Start passwords are made to
  fit the rules. An example stands below the fields.
* **Second factor** (*My account*): in addition to the password the sign-in asks for a code from an authenticator app on
  the phone, for example Aegis, Google Authenticator or Microsoft Authenticator. It costs nothing and needs no internet.
  Every account can switch it on; a role can require it ([chapter 2](#2-rollen-im-uberblick)). The setup gives eight
  recovery codes in case the phone is missing. If they are gone too, the administration resets the second factor under
  *Administration → Users*. If a code does not fit, phone and lab computer usually show different times.
* Signing in with the university account (Shibboleth): works with a web server in front that the IT sets up. Guide:
  [`hochschul-login.en.md`](hochschul-login.en.md).
* **Show and hide areas** (*Administration → Show and hide areas*): what
  your lab does not use you hide – stimuli &
  presentation, markers, EEG & biosignals (with devices, manufacturers, channels, frequency bands and biosignal
  types), pulse & signals live, take-home questionnaire, analysis builder, import data. Whoever only runs questionnaire
  studies then sees no EEG any more. Hidden areas are left out of the menu, the
  search and the tours – for all accounts. The data stays, the rights of the roles do not change, and a
  link to a hidden page keeps working (a note at the top says so). Switching on brings everything back.
* **Look for everybody** (*Administration → Settings*): the lab standard for place and duration of
  messages, text size, density and animations. It applies to every account that chose nothing else under
  *Appearance & handling*, and to the login page; a personal choice wins.
* **Audit log**: logins, rights, deletions, exports, imports, settings – can be exported as CSV.
* **E-mails**: notifications (new account, released questionnaire, password reset) – depending on the setting
  as a file in the folder `outbox` or through a mail server.

![Roles: rights per area](bilder/en/rollen.png)

## 8a. Test centre {#8a-testzentrum}

*Administration → Test centre* (administrators only). At the top stands the **system check**. It changes nothing
and checks: program and version, database (for errors), state of the database, data folder (writable?), free space
(below 1 GB a note, below 100 MB an error), backups (how old is the newest?), engine, Lab Streaming Layer and
LabRecorder. Green is in order, amber a note, red an error. Every line says what to do. When "EEG & biosignals" is
hidden, LSL and LabRecorder are skipped.

The **test runs** below exist only in the project folder of developers: they need Node.js, the test browser and
the test files. An installed copy brings only the system check; the page says so then. In the project folder the
page shows the last test runs with their result, and **Open the test page** opens the test page in a new window:
*Quick test* (1–2 minutes), *Everything* (about 15 minutes), *Self-test*.

* The tests can only be started **at the computer the EEG Framework runs on**, not over the network.
* The *start probe* and building the setup program need a closed app: open the test page first, then close the
  app. The window of the tests stays open.
* Details: [`DEVELOPER.md`](DEVELOPER.md), section 5.

## 9. Backup and restore {#9-sicherung-und-wiederherstellung}

**In the app** (administration only): *Administration → Backups* shows all backups, creates a new one (with or
without media), downloads one and deletes those made by hand. A **restore** is ordered there; type the name of the
backup to confirm. It is carried out at the next start of the app, before anything uses the database. Afterwards
the page reports whether it worked. Until the restart the order can be cancelled. Everything is in the log.

**Reminder.** When the last backup is older than seven days, or there is none yet, the start page shows
administrators a card *Time for a backup* with the way to *Backups*. The limit is at least seven days, otherwise
twice the interval of the automatic backup (28 for “every 14 days”). *Later* hides the card until the next login.
Most common reason: the lab computer ran for a long time without a restart (the automatic backup is made at the
start), or the automatic backup is switched off.

* **Automatic:** before the start the program backs up database, media and XDF files into the folder `backups` of
  the data folder if the last automatic backup is older than set (default: daily; the newest 14 stay, older
  automatic ones are deleted). Setting and state: *Administration → Settings*.
* **By hand:** *Administration → Backups* → **Create backup**. The app never deletes these backups by itself.
* **Restore without the app:** close all windows of the app. In the program folder
  (`%LOCALAPPDATA%\Programs\EEG Framework`) `restore.bat` shows the backups and their folder;
  `restore.bat <name from the list>` in a command prompt restores one. The previous state is kept in the data
  folder.
* **In the project folder** (developers): `backup.bat` and `restore.bat backups\<file>.zip`, see
  [`DEVELOPER.md`](DEVELOPER.md), section 7.
* **Before an update** the start backs up the database by itself (`eeg_backup_vor_update_von_<version>_…zip`,
  without media, because an update does not change them). These backups count as “by hand” and are never tidied
  up.
* Copy backups regularly to another, encrypted drive.
* **Disk space:** *Administration → Settings* shows the size of all backups and the free space of the drive and
  warns when it runs short. If the space is not enough for a backup (plus 500 MB reserve), the automatic backup is
  skipped; the app starts all the same. Remedy: move old backups to another drive, reduce *Number to keep* or
  switch off *Include media and XDF files*.

## 9a. After changes: the tests {#9a-nach-anderungen-die-tests}

This chapter only concerns those who work on the program itself (project folder). After every change to texts,
batch files or code: *Administration → Test centre* → **Open the test page**, tick **Quick test** (before handing
the program on **Everything**), then *Start the chosen tests*. Every step turns green or red. Do not ignore red:
the message names file, line and what to do. The tests change no real data. Which tests exist and what to do when
one is red: [`TESTS.md`](TESTS.md) (German) and [`DEVELOPER.md`](DEVELOPER.md).

## 9b. Several lab computers with one server {#9b-mehrere-laborrechner-mit-einem-server}

Normally every computer keeps its own data. If several lab computers are to work with the same studies, subjects and
sessions, the data is on a **server** in the same network: on a laptop of its own in the lab or on a server of the
university. The free database PostgreSQL runs on the server, together with a shared folder for pictures, videos and
recordings. Devices, markers and LSL stay at each lab computer. The short guide *Several lab computers with one
server* prepares the server (**?** → *Short guides*).

*Administration → Server & computers* shows what this computer works with and which computers are connected right
now. It can only be changed at the computer itself, not from a tablet, and only with the right *Server & computers*.

* **Connect:** enter address, database, user, password and the shared folder, then **Check the connection**. The app
  says whether the server is empty or already holds data.
* **Move the data of this computer** (only to an empty server): everything moves, including accounts, pictures and
  recordings. **Only connect:** the computer works with the data of the server; its own data stays unchanged on the
  computer.
* **When it applies:** at the next start. Until then the order can be cancelled. Before a move the program writes a
  backup, afterwards it counts every table. If something does not work, everything stays as it was, and the page
  names the reason.
* **Back to this computer:** the computer keeps its own data again, if you like with a copy of the data from the
  server.
* **Backups** hold the shared database. Every lab computer writes its own into its data folder. A backup can be
  restored on the server and on a single computer. On the server this concerns everybody: the program has to be
  closed on the other computers.
* **Updates:** all computers need the same version. A computer with an older version does not start, so that it does
  not damage the data. An update changes the shared database only when the program is closed on the other computers;
  a backup is made before.
* **If the server fails for a short time:** the app says so at every input. A running presentation goes on. Its
  markers and the pulse are saved later, as soon as the server is back. If it ends before that, save the log by hand
  with “CSV”; the page shows that entries are missing.
* **If the server is lost:** in the folder `backend` of the program (`%LOCALAPPDATA%\Programs\EEG Framework`) run
  `venv\Scripts\python.exe manage.py server_check --local`. The computer then starts with its own database again.
  Restore the last backup there under *Backups*, prepare the new server and move again.
* **Encryption:** the login to the server is always protected. The data on the way is only protected if the server
  has a certificate (*Connect encrypted only*). In a lab network of its own the network itself is the protection; in
  the network of the university please encrypt.

## 10. Lab operation in the network {#10-laborbetrieb-im-netzwerk}

For tablets in the lab network the Start menu has the entry **EEG Framework in the lab network (for tablets)**.
It opens the window of its own like the normal start; at the top it says **Lab network** (on a narrow screen in
the help menu **?**). A click shows the address for the tablets and a QR code the camera of the tablet can read.
The first time the Windows firewall asks whether access is allowed: allow it for *Private networks*. Closing the
window ends everything, for the tablets too. The normal entry *EEG Framework*, by contrast, starts **for this
computer only**: nothing can be reached in the network. If the program already runs that way, the lab network
entry says so and opens no second window; close the window first.

The presentation with markers stays at the lab computer. On tablets *Biosignals & LSL* shows the state of the
engine of the lab computer (LSL, streams, sources, live view) as **view only**: settings, starting and stopping
sources and recordings work only at the lab computer, and the pairing code of the smartwatch bridge appears only
there. Use it only in a trusted network (no encryption). In the project folder: `start.bat lan`, see
[`DEVELOPER.md`](DEVELOPER.md).

**Subjects on their own phone.** In the lab network *Start a session* has the box **Subject fills in on their own phone**.
*Create invitation* shows a QR code and a code to type; both can be printed as a sheet. The invitation opens only the
questionnaire of this session, without an account and without a name. It is valid for 14 days and ends as soon as all pages
are filled in. *Withdraw* makes it invalid at once. In the *Session history* *Subject fills in* opens the invitation again.

**Separate entrance for participants.** If phones are to join a guest Wi-Fi and not the lab network, switch on the separate
entrance under *Administration → Settings → Access in the lab network* and restart. The EEG Framework then opens port 8002
in addition. Only invitations and subject accounts work there; the team cannot sign in there, not even with the right
password. In the router, open only this computer with port 8002 to the guest Wi-Fi. Also enter the **Networks of the lab**,
otherwise the guest Wi-Fi counts as the lab too.

## 11. My data (subjects) {#11-meine-daten-probanden}

Subjects with an account of their own see under *My data* their appointments, the questionnaires they may fill
in themselves (*Fill in*), their saved answers, their details in the profile and the additional information of
the study team. For changes or deletion they turn to the study team.

An account is not needed for this: with an invitation ([chapter 10](#10-laborbetrieb-im-netzwerk)) a subject fills in exactly
one questionnaire.

## 12. Frequent questions {#12-haufige-fragen}

| Question | Answer |
|---|---|
| A menu entry is missing. | Your role has no right for this area – the administration can give it. |
| I changed a template, but the session shows the old version. | Intended: sessions that have started are frozen. New sessions use the new version. |
| A tour is stuck. | It waits for your action (pulsing dot). *Skip step* goes on, **?** starts it anew. |
| An element in the tour cannot be seen. | The page has changed or your role does not see the button – the step is explained in the middle. |
| Can I break something in the practice study? | No. It concerns only itself and is removed with *Delete practice study*. |
| How do I get the data into R/SPSS? | *Evaluate → Export* (ZIP) or the CSV files of the study evaluation. |
| After a change to the program the app no longer starts or a page is empty. | Only in the project folder: `test.bat schnell`. The message names file and line. See [`TESTS.md`](TESTS.md). |
| How do I find a page quickly? | **Ctrl+K** – type a few letters, Enter. |
| At the start “A part is already running or a port is in use” appears. | An old window of the program is still open. Close all windows and start again. If that does not help, restart the computer. |
| I need the same study once more (follow-up study, pilot). | *Study setup → Studies* → **Create a copy**: copies the structure without subjects and sessions. |
| “The server cannot be reached.” | The program window at the lab computer was closed, or the device is not in the same network. Start the program or check the network, then repeat the action. |
| “An unexpected error occurred in the app.” | Reload the page (F5). If it happens again: the line “Browser error” in the file `backend.log` (folder `logs`) names page and error. |
| I would rather work in my browser (e.g. Firefox). | In the program folder (`%LOCALAPPDATA%\Programs\EEG Framework`) double-click `tools\starten.bat`: a black window starts everything and opens the app in the default browser. |
| In the window of the EEG Framework I have to log in again. | Once: the window has its own browser profile and does not know the login from your browser. |
| I closed the window – is anything still running? | No. All parts of the EEG Framework end with the window. A second open window keeps the EEG Framework running. |
| Can a subject take part from home? | For questionnaires yes: *Questionnaire for at home* makes a file for the e-mail, the answer is read in ([chapter 5a](#5a-fragebogen-fur-zu-hause)). Measurements stay in the lab. |
| My phone with the authenticator app is gone. | Sign in with a recovery code and choose **Set up a new phone** under *My account*. Without codes an administrator resets the second factor under *Administration → Users*. |
| “Your role may only sign in from the lab.” | The role is limited to the lab network or the computer itself, or the network is missing under *Administration → Settings → Access in the lab network*. |
| Which version do I have? | **?** at the top right – at the very bottom of the help menu. With folders: *Administration → Settings → This installation*. |
| Something does not work. What do I send to support? | The help package: Start menu → *Create a help package*. It puts a file on the desktop, without database, answers and passwords. Have a look inside first (`README.txt`). |
| At the start it says “This data was last used by version …”. | An **older** version was installed over a newer one on this computer. Install the version named (or a newer one) – nothing was changed in the data. |
| Where is my data (installed version)? | In the data folder: start menu → *Open the data folder* (`%LOCALAPPDATA%\EEG Framework\Daten`). The program itself contains no data. |
| How do I install a new version? | Close the EEG Framework, run the new setup file. The program is replaced, the data stays; at the next start the database is brought up to date ([`INSTALLATION.en.md`](INSTALLATION.en.md)). |
| I uninstalled the EEG Framework – is the data gone? | No. Uninstalling removes only the program and names the data folder at the end. Who no longer needs the data deletes the folder by hand. |
| The subject made a typing mistake. | Open the session in the launcher again (*Resume session*) and change the answer – or by import in the mode that overwrites (right *Sessions: Edit*). |
| The app is in the wrong language. | Change it with the language button at the top right (*Deutsch* / *English*, also on the login page); the account remembers it. The start page and new accounts begin in the language chosen during the installation – run the setup file again to change it. |

## Glossary {#glossar}

The words of the app in plain words, in alphabetical order. In the help menu (**?**) *Terms explained* opens this
chapter beside the page.

| Term | Meaning |
|---|---|
| Add-on | component of your own as an HTML file, e.g. a reaction-time task |
| Additional data | the filled-in additional forms of an entry, e.g. the handedness of a subject |
| Additional form | form that is attached to an entry of a table (registry), e.g. “handedness” on the subject |
| Analysis builder | page on which you put analyses together from blocks – like a recipe, with a preview under every step |
| Answer file | the file a questionnaire for at home produces at the end (`Antwort_….json`); the subject sends it back by e-mail |
| Appointment | the sequence of pages a subject goes through in one sitting, e.g. “preliminary talk”, “measurement A”; every group goes through its appointments in a fixed order |
| Backup | copy of all data as a ZIP file, to restore everything after a mistake |
| BIDS | common folder structure for data from brain research; the export can produce it if wanted |
| Category | label that puts entries in order, e.g. “Pilot”; every kind of entry has its own list |
| Component | one element of a page: a text, a questionnaire, a document with reading confirmation, the device setup … |
| CSV | simple table file that Excel, SPSS, JASP, R and Python read |
| Device model | a type of device, e.g. the Unicorn, with its channels and default settings |
| Device pool | the devices that may be used in a study |
| Download folder | the folder in which the browser puts downloaded files – usually “Downloads” |
| EEG channel | one electrode position on the head, e.g. Cz; a device measures several channels at once |
| Engine | small helper program on the lab computer, sends markers and provides LSL; starts with the app |
| Export | save the answers of many sessions as one file (CSV or ZIP), e.g. for Excel, SPSS or R |
| Form | list of questions in a fixed order; as the component “questionnaire” it appears in a session |
| Frequency band | range of brain waves, e.g. alpha 8–13 Hz |
| Group | study arm, e.g. “control” and “intervention”; goes through its appointments in a fixed order |
| Identifier | the short code of a subject, e.g. `P-001`; exports contain only the identifier, never the name |
| Kind of biosignal | what is measured besides the EEG, e.g. heart rate in beats per minute |
| LabRecorder | free program that records EEG, markers and smartwatch together in one XDF file |
| Learning path | the hands-on tours (**?** → *Tours*); their entries (names “Learning path …”) are removed there by *Clean up the learning path* |
| Location | room or lab in which you measure |
| LSL / XDF | Lab Streaming Layer: common time base for EEG, markers and smartwatch; XDF is the file format of the recording |
| Marker | mark in the EEG recording: a name and a value that records exactly when a stimulus began. Labs often call it a “trigger” – also its name with the Unicorn (column TRIG) |
| Master data | what exists independently of a study: subjects, locations, devices, channels |
| Page | groups components; what the subject sees in front of them at one time |
| Playlist | order of stimuli for the presentation |
| Practice study | personal study of the tours, removed completely when it is deleted |
| Presentation | shows the stimuli of a playlist and sends the markers to the recording while doing so |
| Question | a single question with its type: text, number, scale, choice, date … |
| Questionnaire for at home | file with the questionnaire of an appointment for the e-mail; the subject fills it in in the browser, without an account and without the internet |
| Quick search | magnifier at the top or Ctrl+K: finds pages, studies, subjects and devices |
| Registry | decides which entries (e.g. subjects) get additional forms of which category |
| Report | summary of a session to view and print; as PDF: Ctrl+P → “Save as PDF” |
| Required form | category of additional forms that every entry of a table should have |
| Role | decides what an account may do, e.g. “Experimenter” |
| Session | one appointment of one subject: started once, filled in page by page, completed |
| Signpost | card on the start page: the steps of a study with their state and the next step |
| Stimulus | a picture, sound, video or task that is shown to the subject |
| Study | your research project in the app: groups, appointments, subjects, devices |
| Study role | rights for one study only, e.g. “experimenter only in study A” |
| Subject | the person who takes part in the study |
| Subject mode | locked window in which the subject sees only their session; leaving it needs the PIN or the password |
| Template | ready questionnaire, text, set of markers, ready task or whole experiment to take over (**From a template …** on the page concerned, experiments under *Appointments*) |
| Tour | guided explanation in the app (**?**) that points at the real buttons |
| Trigger | another name for marker (see there) |
