# EEG Framework manual

This manual explains every page of the app, ordered by the tasks in a lab. Installation:
[`INSTALLATION.md`](INSTALLATION.md). Data protection: [`privacy.md`](privacy.md). Your own
components: [`addons.md`](addons.md). For developers: [`DEVELOPER.md`](DEVELOPER.md). Deutsch:
[`MANUAL.de.md`](MANUAL.de.md).

---

<a id="einstieg-der-weg-zur-ersten-studie"></a>

## Getting started: the way to the first study

The [glossary](#glossar) at the end explains unknown words.

![The start page with the signpost: it shows the steps of a study and the next step](images/en/start-page.png)

**Four helpers:**

| Help | Where | What for |
|---|---|---|
| **Signpost** | Start page (click *EEG Framework* at the top left) | Shows for your study what is done and what comes next. One click takes you to the right page. |
| **Help for this page** | Key **F1** or **?** at the top right | Opens the chapter of this manual for the current page in a drawer beside the page. **?** → *Open the manual* opens the whole manual with a table of contents and a search. |
| **Tours** | **?** at the top right | Point at the real buttons and wait at important steps until you have done them yourself. *Explain this page* shows what the current page can do. In the *learning path* you build a small study yourself, from the first question to your own analysis. |
| **Short guides** | **?** → *Short guides* | One or two pages to read, download and print, e.g. *The first study* or *Measuring with Unicorn and a watch*. The same page has the whole learning path and the keyboard shortcuts. |

**The way in eight steps:**

1. **Start the app.** Choose **EEG Framework** in the Start menu (or the icon on the desktop) and log in. If the entry
   is missing, the program is not installed yet: [`INSTALLATION.md`](INSTALLATION.md).
2. **Practise first.** At the first login the app offers the **learning path**. It takes about 40 minutes, and you can
   do it in stages.
3. **Define the procedure.** First plan on paper what happens one after another at an appointment (welcome, consent,
   questionnaire, measurement, closing). Then create the **study**. In the tab *Design* every column is a **group**
   with its appointments. An **appointment** is made of **pages**, a page of **components** (a text, a
   questionnaire …). Details: [chapter 3](#3-eine-studie-aufbauen-studienleitung), questionnaires: [chapter
   4](#4-formulare-und-zusatzangaben). A ready-made appointment or questionnaire is quicker: **From a template …**
   ([chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente)).
4. **Add subjects.** In the study, **Add subjects** (tab *Subjects*) creates as many at once as you need and
   distributes them over the groups. They get identifiers such as `P-001`, a name is not needed. Without a group no
   session can be started.
5. **Choose devices** (only if you measure). In the design of the study, click *Device* at the appointment and choose
   the Unicorn or the smartwatch. Both are already set up. *Devices & recording* shows whether a device is connected
   and sends data.
6. **Rehearse.** Go through everything once with yourself or someone from the team, in the lab and with the real
   devices. Only then invite subjects.
7. **Run the sessions.** Under *Run → Sessions* choose study and subject, start, and go through page by page. The app
   saves at every change of page ([chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung)).
8. **Evaluate, export, back up.** *Evaluate → Study evaluation* shows progress and answers ([chapter
   7](#7-auswertung)), *Evaluate → Export* creates files for Excel, SPSS, JASP or R ([chapter
   6](#6-nach-der-sitzung-verlauf-berichte-export-import)). Make a backup at the end of every measuring day ([chapter
   9](#9-sicherung-und-wiederherstellung)).

**When something does not work:**

* Press **F1**. The chapter for the page usually explains what is missing.
* Read a message from the app to the end. It says what did not work and why. The most common ones are in
  [chapter 12](#12-haufige-fragen).
* If the window is closed in the middle of a session, the session continues at the same place later. Everything up to the
  last click on *Continue* is saved.
* If it is still unclear, note the page, your last click and the text of the message (a photo of the screen is
  enough). Pass that on to the person who looks after the program.

<a id="wie-mache-ich"></a>

## How do I …?

The quickest way to a page is **Ctrl+K** and a few letters.

| I want to … | Where in the app | More |
|---|---|---|
| start or end the app | Start menu → **EEG Framework**. Close the window to end it | [Chapter 1](#1-erste-schritte) |
| practise without risk | open *Sessions*, *Studies* or *Study evaluation* → **?** → *Explain this page* (practice study) | [Chapter 1](#1-erste-schritte) |
| build everything myself once, from scratch | **?** → *Tours* → learning path, afterwards *Clean up the learning path* there | [Chapter 1](#1-erste-schritte) |
| use ready-made questionnaires, texts or markers | *Prepare → Questionnaires*, *Appointments → Components* or *Markers* → **From a template …** | [Chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| set where messages appear, text size or density | account at the top right → *Appearance & handling* | [Chapter 1](#1-erste-schritte) |
| use the app in full screen | button with the four corners at the top right or **F11** | [Chapter 1](#1-erste-schritte) |
| see all keyboard shortcuts | key **?** (not while typing) or **?** → *Short guides* → *Keyboard shortcuts* | [Chapter 1](#1-erste-schritte) |
| see what to do next | Start page → **Signpost** | [Getting started](#einstieg-der-weg-zur-ersten-studie) |
| create a new study | *Prepare → Studies* → **New study** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| use a ready-made appointment (whole experiment) | *Prepare → Appointments* → **From a template …** | [Chapter 3b](#3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente) |
| use an existing study as a template | *Prepare → Studies* → menu **⋯** → *Create a copy* | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| show a text or a consent form | *Prepare → Appointments* → open the appointment → **New component** (text, or document with reading confirmation) | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| build a questionnaire | *Prepare → Questionnaires* → **New form**, then in the appointment as the component “questionnaire” | [Chapter 4](#4-formulare-und-zusatzangaben) |
| give a questionnaire to another lab or use one of theirs | *Prepare → Questionnaires* → menu **⋯** → *Save as file*, in the other lab *Form from file …* | [Chapter 4](#4-formulare-und-zusatzangaben) |
| make “None of these” or “Prefer not to say” an answer that can only be ticked alone | question of the type multiple choice → *Options that stand alone* | [Chapter 4](#4-formulare-und-zusatzangaben) |
| define the procedure of an appointment | *Prepare → Appointments* → click its name | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| form groups (e.g. control and intervention) | Open the study → tab *Design* → **New group** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| create subjects and add them to the study (also many at once) | Open the study → tab *Subjects* → **Add subjects** | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| let subjects register themselves (QR code) | Open the study → tab *Subjects* → **Self-registration** | [Chapter 10](#10-laborbetrieb-im-netzwerk) |
| understand what lab lists and categories are for | *Administration → Lab lists* (for categories the tab *Categories*) → **?** → *Explain this page* | [Chapter 3c](#3c-laborlisten-und-kategorien) |
| show pictures, sounds or videos | *Prepare → Stimuli* → **Add several**, putting them into a playlist right away | [Chapter 3](#3-eine-studie-aufbauen-studienleitung) |
| write markers into the EEG | *Prepare → Markers*, they are sent in the *Presentation* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| check whether the EEG or the smartwatch sends data | *Run → Devices & recording* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| start LabRecorder | button *Start LabRecorder* in the presentation or under *Devices & recording* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| start or continue a session | *Run → Sessions* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| let the subject fill in alone | when starting the session: *Who fills in?* → *On this computer, locked* | [Chapter 5](#5-eine-sitzung-durchfuhren-versuchsleitung) |
| have a questionnaire filled in at home | *Run → Questionnaire for at home*: create the file, send it by e-mail, read in the answer | [Chapter 5a](#5a-fragebogen-fur-zu-hause) |
| see which sessions are still missing | Start page → signpost, or *Study evaluation → Progress* | [Chapter 7](#7-auswertung) |
| read or print a session | *Run → Sessions* → report | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| correct a wrong answer | *Run → Sessions* → menu **⋯** → *View or change answers* | [Chapter 12](#12-haufige-fragen) |
| assign a session to the right subject | *Run → Sessions* → menu **⋯** → *Assign to another subject* | [Chapter 12](#12-haufige-fragen) |
| enter paper questionnaires later | *Evaluate → Import data* | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| get data for Excel, SPSS, JASP or R | *Evaluate → Export* or the CSV buttons of the study evaluation | [Chapter 6](#6-nach-der-sitzung-verlauf-berichte-export-import) |
| compare groups or appointments | *Evaluate → Study evaluation* | [Chapter 7](#7-auswertung) |
| back up or restore the data | *Administration → Backups* | [Chapter 9](#9-sicherung-und-wiederherstellung) |
| create an account for someone in the team | *Administration → Accounts & roles* → **New account** (only with the right to do so) | [Chapter 8](#8-administration) |
| set rules for passwords and user names | *Administration → Settings → Security* | [Chapter 8](#8-administration) |
| set the appearance for the whole lab | *Administration → Settings → Appearance for everybody* | [Chapter 8](#8-administration) |
| hide unused parts (e.g. pulse from the watch, questionnaire for at home, EEG) | *Administration → Settings → Show and hide areas* | [Chapter 8](#8-administration) |
| check whether the installation is in order | *Administration → Test centre → System check* | [Chapter 8a](#8a-testzentrum) |
| work with a tablet in the lab | Start menu → *EEG Framework in the lab network (for tablets)* | [Chapter 10](#10-laborbetrieb-im-netzwerk) |

<a id="1-erste-schritte"></a>

## 1. First steps

**Starting and ending.** Choose **EEG Framework** in the Start menu (or the icon on the desktop). The program opens in
a separate window and first shows what is being started. **When you close the window, the program ends.** If you have
opened it several times, it ends with the last window. If the start fails, the window names the step that failed, the
last messages and the file with the details (folder `logs`). The window remembers the login separately from your
browser.

**Program and data.** Database, media, recordings, backups and logs are in the **data folder** (`%LOCALAPPDATA%\EEG
Framework\Daten`; in the Start menu: *Open the data folder*), separate from the program.

* **Which version is running?** You find it at the bottom of the help menu (**?** at the top right) and, with the
  folders of program and data, under *Administration → Test centre → This installation*.
* **Update:** Close the program and run the new setup file. Your data stays as it is. At its first start, the new
  version makes a backup before it changes the database. An **older** program does not start with the data of a newer
  version. It names the version you need and changes nothing.
* **Help package:** If something does not work, *Create a help package* in the Start menu collects the logs and
  technical details in **one** file on the desktop. Send it to the person who looks after the program. It does not
  contain the database, answers, media, recordings, passwords or settings. E-mail addresses are removed, but names of
  accounts and identifiers of subjects may appear. So have a look inside first. `README.txt` in the package explains
  the content (`LIESMICH.txt` in a German installation). In the running app you get the package under *Administration
  → Test centre → Help and practice* → **Download the help package** (right *Settings: View*).
* **Demo study:** Under *Administration → Test centre → Help and practice* you can create the demo study
  “Emotionsstudie 2026”, create it again or remove it (right *Settings: Edit*). It is best to use a practice computer,
  because the invented subjects appear among your own data.

**Without Edge and Chrome.** The separate window needs Microsoft Edge (part of Windows 10 and 11) or Google Chrome. If
both are missing, a black window and the app in your normal browser open. Keep the black window open. When you close
it, the program ends.

**Logging in.** At the very first start you create the first account, which may do everything. Further accounts are
created under *Administration → Accounts & roles*. Each gets a start password that has to be changed at the first
login. By default an account is locked for five minutes after five wrong passwords. Wrong entries while you are logged in
count too, for example when you change your password. After 30 minutes without input the app logs you out, except during a
presentation, a recording or subject mode. If a questionnaire is open in a session and every required question is answered,
the app saves it first. An incomplete questionnaire is lost. You set these times and the rules for passwords under *Administration →
Settings* ([chapter 8](#8-administration)). The **eye** at the right of a password field shows what you have typed.

**Interface.** The menu on the left follows the order of the work. It shows only what your role may use:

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

**Appearance & handling.** Under your account at the top right you set where and how long messages appear, the size of
text and spacing, whether there are animations and whether lists show an **ID column** (the internal number of an
entry, useful when you ask for help). Error messages always stay longer, and no message disappears while the mouse
points at it. All of this belongs to your account and applies on every computer where you log in. What you do not choose
yourself follows the standard of the lab (*Administration → Settings → Appearance for everybody*). *Reset* goes back to
it. You choose light, dark or the Windows setting in the menu under your name. That choice applies only on the computer
where you make it.

**Lists.** All lists work the same way:

* A click on the **name** opens the entry.
* **One search field** searches all columns. Next to it are filters, e.g. for the category, and the number of entries.
* A click on a **column** sorts, a second click reverses the order. The app hides empty columns.
* The most common buttons are on the right of each row, everything else is in the menu **⋯**.
* The button at the top right names what it creates (**New study**, **New subject** …).
* Search and sorting are kept until you close the app.

Long lists first show 50 entries and a button for more at the bottom. The column **Creator** only appears when
entries come from more than one account. If the window is narrower than 900 pixels, the menu stays closed. The
button with the three lines at the top left opens it over the page.

**Deleting.** Before deleting, the app says what it deletes along with the entry. If the entry is still needed, the
app names the places, and one click takes you there. Every session that is still running also needs its questions,
forms, upload components, playlists and marker groups. Finish the session, delete it or start it over without the
entry, then the entry can be deleted. An upload component keeps waiting for its file after the session is finished.

**Keyboard shortcuts.** Ctrl+K opens the quick search, F1 the help for this page, F11 full screen. Esc closes dialogs
and tours, with the arrow keys you move through tabs and lists. The key **?** (not while typing into a field) opens
the full list. Below it, *Terms explained* opens the glossary beside the page.

**My studies.** If you work on several studies, the start page (click *EEG Framework* at the top left) lists them: how
many sessions are completed, what comes next and whether someone is waiting to be accepted. The study in which
something happened last is at the top. The list shows studies that you created or in which you have a study role. If
you have none of your own, it shows all studies you may see. A click shows the signpost of the study below.

**Signpost.** The start page shows the way for one study in five steps: *Define the procedure*, *Assign subjects*,
*Choose devices*, *Run the sessions*, *Evaluate and export*. The next step is large at the top, the others open with a
click. Every step has its state (*Done*, *Next*, *Open*, *Possible* or *Optional*) with the numbers (e.g. “Completed: 9
of 12”) and buttons to the matching pages. *Fold signpost* makes it small, and the app remembers that. Everyone who
may open studies sees it. It only counts what is in the app. Whether your procedure makes sense only shows when you
rehearse.

**Help for this page.** **F1** opens the matching chapter of this manual in a **drawer at the right edge**. The page
stays as it is, even an open dialog with what you have typed. At the top of the drawer you change the chapter. **F1**
once more or the **cross** closes it. During a tour F1 has no effect.

**Language.** The app, the manual and the tours exist in English and German. You change the language at the top right
with *Deutsch* or *English*, and your account remembers it. Before the login and for new accounts, the language chosen
during the installation applies.

**Quick search.** **Ctrl+K** (or the magnifying glass at the top right) opens a search field. Type a few letters,
choose with ↑ ↓ and open the result with Enter. The search finds pages, studies, devices and subjects by their
**identifier**. It deliberately does not search for the names of subjects.

**Saving.** There are three cases, and you can recognise each of them:

* **Saved at once** is everything you build step by step: appointments, pages, forms and the design of a study. At
  the top it says *Everything saved*.
* **Settings, roles and your account:** After the first change, a bar *Not saved* appears at the bottom with
  **Save** and **Discard**.
* **Dialogs** save with their button. If you have already entered something and want to close the dialog (with Esc,
  the **cross** or a click beside it), the app asks first.

If you leave a page with unsaved changes or answers, the app asks as well. When you close the window, it also asks as long
as something is still on its way to the server. If you are no longer logged in when you save, the page stays with your
input: log in in another window and save once more.

**Error messages.** If something fails, the message names the reason: *The server cannot be reached* (start the
program once more, on a tablet check that it is in the same network. If the page still holds something unsaved, leave it
open and save once more afterwards), *did not answer in time*, *not found*,
*too large* or *The server reports an error* (details in the file `backend.log` in the folder `logs` of the data
folder). If a page stops because of a program error, a note appears, and the error is in the log of the server
(lines with “Browser error”).

**Tours.** At the first login the app offers the **learning path** (and to everyone with administration rights, the path
*For the administration*). A click on the card starts the first tour, *Later* closes the welcome. After that,
everything is in the help menu under the **?** at the top right:

* *Help for this page*: the chapter of the manual,
* *Explain this page*: a short tour of the current page,
* *Next up*: the next tour of the learning path with its progress (“3 of 15 done”),
* *Tours*, *Short guides* and *Open the manual*: the full overview.

A tour highlights one element after the other and explains it. Steps with a pulsing dot wait for your action (e.g.
“choose a study”) and then go on by themselves. If it says *This is already done*, click *Next*. *Skip step* goes on
without the action, the **cross** or the Esc key ends the tour.

**?** → *Tours* shows the whole learning path: finished tours have a tick, the next one is marked. *Reset progress*
removes the ticks.

**The learning path.** 15 hands-on tours cover everything you have to do in the lab yourself, from the first
questionnaire to your own analysis. Together they take about 40 minutes, and you can do them in stages. You do not
need an EEG device for them.

You create **real entries**. The tours suggest names that start with “Learning path” (subjects: “LP-001”). **?** →
*Tours* → *Clean up the learning path* removes exactly these entries of your account again. First the app says what it
will remove. Entries with other names stay. The app only offers tours whose entries your account may create.
Administrators have five of their own: *Create a role*, *Create an account*, *Set up security*, *Make a backup* and
*Administration*.

**Practice study.** **?** → *Tours* → *Create practice study* (or automatically the first hands-on tour) creates a
small study only for your account: “Practice: Study (your name)” with one group, one appointment, two practice subjects
(`UEB-…`) and one finished session. Other accounts do not see it, only administrators do. *Delete practice study*
removes it with everything you did in it.

<a id="1a-kurze-anleitungen"></a>

## 1a. Short guides

**?** → *Short guides* opens the page *Guides* with three tabs: *Short guides* of one or two pages each, *Tours* (the
learning path with the practice study) and *Keyboard shortcuts*.

* **Read** shows the guide in the app. *To the page in the app* takes you to where you need it.
* **Download** saves it as one file that opens with a double click in every browser. This is how you pass it on by
  e-mail or on a USB stick.
* **Print / save as PDF** prints the guide alone, without the menu. For a PDF file, choose the printer *Save as PDF*
  in the print window.

The guide **First installation** is also a file next to the setup file: `EEG-Framework-Installation-Guide.html`
(German: `…-Anleitung.html`).

**From this lab.** Below the guides that come with the program are those of your lab, for example: Where are the caps,
whom do you ask, what applies in the measuring room? Everyone who works with the app can read and download them. Do
not write names or data of subjects into them.

* **Who may write:** Under *Administration → Accounts & roles → Roles* there is the area **Guides of the lab**.
  With *Edit* you write guides and see drafts, with *Delete* you remove them. The role *Studienleitung* has *Edit*
  from the start, administrators may do everything.
* **Writing:** **Write your own guide** shows the text on the left and the result on the right at once. A new guide
  starts with an outline that you overwrite. Below the field you see which signs make headings and lists.
* **Publishing:** Without the tick *Visible for everybody* a guide stays a draft.

<a id="2-rollen-im-uberblick"></a>

## 2. Roles at a glance

| Role | Typical tasks | Most important areas |
|---|---|---|
| **Administrator** | accounts, roles, settings, backups, audit log | everything |
| **Studienleitung** (study lead) | build studies, forms, stimuli, subjects | studies, forms, stimuli, subjects, evaluation |
| **Versuchsleitung** (experimenter) | run sessions, create subjects, presentation, recordings | sessions, presentation |
| **Nur Auswertung** (evaluation only) | read reports, export, evaluate | reports, study evaluation, export, analysis builder |
| **Subject account** | fill in questionnaires, look at own data | *My data* |

The first four roles come with the app, under their German names. You can change all of them except *Administrator*
and add your own. A subject account has no role, it belongs to a subject. Every area has four levels (no access, view,
edit, delete). A **study role** gives rights for one study or one group only, e.g. “experimenter only in study A”.

**Studies are separate.** An account that has only study roles sees only its studies: their design, their subjects,
sessions, answers and recordings. If the study role applies to one group only, it sees the subjects and sessions of that
group. If a subject belongs to several studies, only the sessions of the own study are listed there.

* A role of the account (*Administration → Accounts & roles*) applies to all studies. Whoever may view for example
  *Sessions*, *Reports* or *Export* there sees the sessions of all studies. A study role only adds rights, it takes nothing away.
* Such an account creates new subjects in its study, and the app suggests a free identifier. Somebody who may see all
  subjects adds a subject from another study.
* If somebody should evaluate or export only their own study, give the account, besides the study role, a role with
  *Reports* and *Export* and with *Sessions* and *Subjects* on *View*, both with **own only**. It then sees the names of
  the other studies, but not their sessions and subjects.
* Templates are there for everybody: appointments, pages, components, questionnaires, stimuli, playlists, markers,
  devices and the media library.

**Finer settings.** The role editor shows one row per area. *Show explanations* says what belongs to each.

* The administration consists of separate areas: *Accounts*, *Roles*, *Settings*, *Show and hide areas*, *Backups*,
  *Server & computers*, *Audit log and outbox*, *Test centre*. So someone can make backups without managing accounts.
* *Add-ons with access to recordings* has the same level as the *Analysis builder* until you set its own. With *View*
  someone may evaluate recordings with an add-on, with *Edit* they may add such add-ons.
* Under *Studies*, **Set the parts of a study one by one** opens one row per part of a study: Details, Appointments of
  the study, Groups, Schedule per group, Subjects of the study, Devices of the study and, behind *More*, Logo &
  poster, Media gallery, Staff, Study roles. A part without its own level has the level of the area *Studies*. *View*
  shows it, *Edit* changes it, *Delete* removes entries in it. You set the parts of a study role in the same way.
* For *Sessions* and *Subjects*, **own only** limits the level to entries that someone has created themselves. This
  applies everywhere, also to recordings, import, export, evaluation and files.

Nobody can hand out more rights than they have. Nor can you change an account that has more rights than your own, not
even its password. Whoever has the level *Edit* in the area *Roles* may create, change and copy roles (**Copy as new
role**), even without being an administrator.

**Roles for a limited time.** Under *Administration → Accounts & roles* you can give every role of an account a date
**Valid until** (empty means no end), except the role *Administrator*. After that the role gives no more rights. The
same works for the staff of a study. The eye in the row of an account shows all rights of that person together.

**Login per role.** Below the table of rights you set for every role, including the administrator:

* **Login allowed:** *from anywhere*, *only from the lab network* or *only at the computer itself*. Which networks
  belong to the lab is set under *Administration → Settings → Access in the lab network*. If an account has several
  roles, the strictest applies. Logging in at the computer itself always works, so nobody locks themselves out.
* **Require a second factor:** Everyone with this role sets up an authenticator app at the next login
  ([chapter 8](#8-administration)).

<a id="3-eine-studie-aufbauen-studienleitung"></a>

## 3. Building a study (study lead)

**Terms.**

![A study, tab “Design”: every column is a group with its appointments from top to bottom](images/en/study.png)

* **Study:** your project with period, location, groups, appointments, subjects and team.
* **Group:** part of the subjects who go through the same appointments, e.g. “control” or “intervention”. Every group
  has its own order, so a crossover is possible too.
* **Appointment:** the sequence of pages a subject goes through in one sitting, e.g. “preliminary talk” or
  “measurement A”.
* **Page:** groups components and defines who sees it: everyone, only the subject or only the study team.
* **Component:** one element of a page, e.g. text, questionnaire, presentation, pictures, sound or video, document
  with reading confirmation, device setup, upload of a recording or your own add-on.

**A study in five tabs.** *Prepare → Studies* → **New study** asks for name and period and then opens the design.
[Getting started](#einstieg-der-weg-zur-ersten-studie) shows the best order of the steps.

* **Overview:** the signpost of this study with what is done and what comes next.
* **Design:** every column is a group, with its appointments from top to bottom.
    * The search field at the bottom of the column adds an appointment. To create a new one, type in its name.
    * A click on the appointment opens it, the arrows change the order.
    * If an appointment has no pages yet, it says so, and **Add pages** takes you straight to its design.
    * At *Device* you choose what you measure with at this appointment. A click on the device shows channels and
      settings. A device planned later is required in new sessions only.
    * **New group** adds another column. Without it there is only the group *All subjects*.
* **Subjects:** who takes part, in which group and how far they are.
    * **Add subjects** picks existing ones or creates new ones, also many at once: from the first identifier (`S-041`)
      and the number (200 at most) the app makes `S-041`, `S-042` and so on. The app suggests how it goes on after
      the last identifier of this study. You add a list from Excel there with *Read in a list*.
    * Choose one group for all of them, or let the app distribute them randomly and evenly. **Randomise** distributes
      subjects who are already in the study. Everyone without a group is already ticked there.
    * In the list, the field *Group* changes the assignment at once. Tick several subjects to move them into a group
      together.
* **Team:** staff with study roles that only apply in this study.
* **Details & media:** name, period, location, description, logo, poster and media gallery.

![Add subjects: twenty new ones at once, distributed randomly across two groups](images/en/add-subjects.png)

**Building an appointment.** Click an appointment in the design of the study or under *Prepare → Appointments*. It
opens on its own page. On the left are the pages in their order with their components, on the right is the chosen page
as it appears in the session.

![An appointment with its pages and the view of the subjects](images/en/appointment-design.png)

* Type a name at the bottom and click **New page**. The search field below it inserts an existing page.
* **New component** asks what to show: text, questionnaire, presentation, pictures, document … You upload pictures
  and documents in the same dialog. The app suggests the name.
* The component **Pictures, sound or video** holds one file or several pictures. With several pictures you choose
  whether they appear as a grid or as a slideshow. You can require a film or sound to be played to the end. Then it cannot
  be fast-forwarded either.
* A click on a component changes it. A new questionnaire is empty at first. **Add questions** beside it opens it,
  *Back* returns to the appointment. Later the menu **⋯** takes you to its questions.
* The arrows change the order. With the menu **⋯** you take pages or components out. They are kept in the lists
  *Pages* and *Components*.

Every change is saved at once. If a page also belongs to other appointments, the app says so. Changes to its
components then apply there as well. If there already are sessions of the appointment, a note at the top says how many.
They stay as they are, your changes only apply to new sessions. The form shows this note as well.

**Asking the same before and after.** Simply put the same questionnaire on two pages of the appointment. Every page
stores its own answers. Report and export add the name of the page, e.g. *Mood · Before* and *Mood · After*. So
give the pages different names. The same goes for uploads, documents with reading confirmation, presentations and
add-ons.

**Preview.** The menu **⋯** in the lists *Appointments*, *Pages* and *Components* (and at every appointment in the
design) shows the content as the subject sees it in the session. You can try everything, nothing is saved. Device
setup, upload and presentation appear as placeholders. You start an add-on with **Try it**.

**Important:** When a session starts, the pages of the appointment are **frozen**. Later changes to pages,
components or forms do not affect sessions that have already started. So reports always show what the subject
really saw.

**Copying instead of building anew.** In the lists of components, pages and appointments, *Create a copy* (menu **⋯**)
makes an independent copy (“name (Kopie)”). The copy of a page or an appointment uses the same components or pages.

In the list of studies, *Create a copy* copies the **structure** of a study: description, location and period,
appointments, groups with their schedule, devices with their settings, study roles, gallery and the forms of the
study. Subjects, sessions, recordings and staff are **not** copied. You need the right *Studies: Edit*. The copy is
listed in the audit log.

**Stimuli and playlists.** Under *Prepare → Stimuli* there are pictures, sounds, videos and tasks with their duration.
Every stimulus can have a start marker of its own.

* **Add several** takes many files at once. Name and kind come from the file, the duration applies to all pictures. If
  you like, all of it goes straight into a playlist.
* A **playlist** puts stimuli in order, also of different kinds. When you create a single picture or sound, **Use the
  sample picture** or **Use the sample tone** makes a simple file to try things out with.

**Markers.** Under *Prepare → Markers* a **marker group** holds everything a presentation sends. **New marker** in the
dialog of the group creates a single point in time or a section with start and end. The app suggests the next free
value. If a key should set the marker by hand, enter it in the row of the marker.

**Presentation in an appointment.** The component *Presentation* connects an appointment with a playlist and a marker
group. In the session, the experimenter opens the presentation with it, and session, playlist and markers are already
chosen. Afterwards the session shows whether everything was shown.

**Set the course** in the dialog of this component defines how the presentation runs: mix the order for each session,
transition markers, wait after each stimulus, square for the photodiode and pause. It then runs the same way for every
subject. If you leave it open, the experimenter sets the course before every start. With a mixed order every session
gets its own order. It stays the same even if you open the presentation again, and the report lists it.

**Add-ons.** An add-on is a task of your own (e.g. a reaction time test) in one HTML file. The app gives you a
template with which an AI can write the add-on. Check it in the test window before you use it. Details:
[`addons.md`](addons.md).

<a id="3b-fertige-inhalte-fragebogen-texte-marker-aufgaben-und-experimente"></a>

## 3b. Ready-made content: questionnaires, texts, markers, tasks and experiments

The app comes with ready-made parts. The button **From a template …** offers them where you need them:

| Where | What there is |
|---|---|
| *Prepare → Questionnaires* | seven questionnaires: demographics, condition, well-being, sleep, EEG preconditions, EEG protocol … |
| *Prepare → Appointments → Components* | welcome, instruction, goodbye, consent (sample), eight tasks |
| *Prepare → Markers* | standard markers, markers with disturbances |
| *Prepare → Appointments* or study → tab *Design* | two experiments (a whole appointment each) |

Tick what you want and click **Add**. Afterwards they are ordinary entries that you can change, rename or delete.
Their names start with “Template: …” and come in the language of your account. Nothing is created twice: what exists
is marked *already there*, and your changes to it are kept.

The questions are general and were written for this project. You enter published questionnaires with a licence
yourself. Replace the sample consent with the text that your ethics committee has approved.

**Rights.** For texts, consent and tasks you need the right *Studies: Edit*, for forms *Forms: Edit*, for markers
*Markers: Edit* and for the experiments the first two.

**Ready-made markers.** *Standard markers* contains start and end of stimulus, transition and pause (values 1 to 6),
already set up for the presentation, plus key M for a manual marker (value 9). *Markers with disturbances* adds keys
for disturbances: B movement, G noise, V visual, S other, E end of the disturbance (values 91 to 94 and 99). They work
in the presentation of the stimuli, not while an add-on task is running. The analysis builder can leave these times
out ([chapter 7a](#7a-analysebaukasten)).

**Ready-made tasks.** **Add** creates a component of the type add-on that you put on a page like any other component.
Every task sends its markers itself, saves its results as answers and every single trial as a list (“single values”).
The analysis builder turns this list into rows with *Reshape → Unpack a list*.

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

* You change durations, counts and texts in the component. With **Test run** you try the task without saving anything.
  Subjects see it in the language of the app. Its settings and results keep the language the app had when you added
  the task.
* “Rate and rank stimuli” and “Paired comparison” need pictures or sounds. Upload them in the component under *Images
  and sounds for the add-on*. The order of the stimuli is random, as assigned or **taking turns**: every session
  starts one stimulus later. That balances the position of the stimuli, but it is not a fully counterbalanced design.
* The markers are made in the browser at the moment a stimulus appears or a tone starts. That is enough for whole
  sections. For event-related potentials that have to be right to the millisecond, you need a lab setup that
  measures the delay of screen and sound.

**Ready-made experiments.** **Alpha with eyes closed** and **Comparing stimuli** each bring a whole appointment:
welcome, a short question about how the person feels, device setup, task and a page for the recording that only the
experimenter sees. “Comparing stimuli” asks how the person feels once more afterwards. The app creates the task and
the form too if they are missing. You set groups, devices and subjects in the study. For the analysis, the analysis
builder has a template with the same name. The guide **Two ready-made experiments** shows it step by step.

<a id="3c-laborlisten-und-kategorien"></a>

## 3c. Lab lists and categories

**Lab lists** (*Administration → Lab lists*) apply to all studies. You create an entry once and then only choose it.

| Page | What for | Where it is used |
|---|---|---|
| Locations | rooms or labs where you measure | details of a study, sessions, reports |
| Device models | devices with their EEG channels in the order of the device and default settings. *Unicorn Hybrid Black* and *Smartwatch* are already there | design of a study, component *Device setup* |
| Manufacturers | manufacturers of the device models | device models |
| EEG channels | electrode positions, e.g. Fz, Cz, Pz (10-20 system) | device models |
| Frequency bands | the bands of your lab, up to 12, they may overlap | reports, study evaluation and analysis builder, see below |
| Biosignal types | e.g. heart rate with its unit. The unit is stored with every recording | biosignal recordings, e.g. from the smartwatch |
| Categories | labels for sorting, see below | every entry with the field *Category* |

**Frequency bands.** The switch *Calculate the band power with the frequency bands of the lab* above the list
decides what the app calculates with. If it is off, the bands are delta 1 to 4, theta 4 to 8, alpha 8 to 13, beta
13 to 30 and gamma 30 to 45 Hz. If it is on, your list applies. *Relative* then means the share of the power
between the lowest and the highest band edge.

**Subjects** have their own page (*Run → Subjects*) and their own right, because their details are personal data. A
click on the identifier opens everything about a subject: *Details* (name and date of birth are optional), *Notes*
and *Account*. An identifier is enough. `p-001` and `P-001` count as the same identifier.

Locations, manufacturers, frequency bands, channels and subjects can have their own additional forms, e.g. “Room
temperature” for a location ([chapter 4](#4-formulare-und-zusatzangaben)).

**Categories** (*Administration → Lab lists → Categories*) are labels for sorting, e.g. studies into “Pilot” and “Main
study”. At the top of the page, *Categories for* sets what you sort. Every kind of entry has its own list. The column
*Used* counts the entries with this category.

* You choose a category in the entry itself (field *Category*). Every list can be filtered and sorted by it.
* **Forms:** Here categories do more than sort. With them you set under *Additional forms* which entries get which
  forms and which of them are required.
* **Other recording:** Whoever uploads another kind of recording in a session (component *Recording upload*) has to
  choose one of these categories. Create suitable ones, e.g. “Video”.
* The tick *Categories are required* above the list demands a category for every new entry.
* Before deleting, the app shows which entries have the category.

<a id="4-formulare-und-zusatzangaben"></a>

## 4. Forms and additional data

You can use a form in two ways: as a **questionnaire in the session** (component “questionnaire”) or for **additional
data (metadata)** on an entry, for example the handedness of a subject.

**Building a form.** Click **New form** under *Prepare → Questionnaires* and enter a name. The form opens on its own
page. The questions are on the left, on the right you see at once what the subjects see.

![A form with its questions and the view of the subjects](images/en/questionnaire-editor.png)

* **New question** first asks for the type and then only for what this type needs. The search field next to it adds an
  existing question. That keeps answers comparable across forms.
* Every question has the tick **Required**. Required questions must be answered before the session goes on.
* The arrows change the order. With the menu **⋯** you edit a question, copy it as a new one or take it out.
* **Show only if …** in the same menu makes a question depend on an earlier answer. *Which medication?* then only
  appears if *Medication today* was answered with *Yes*. The earlier question must be of the type choice, yes/no,
  scale or number. The condition applies in this form only. A hidden question is not required and stores nothing. Its
  cell in the export stays empty. The condition works wherever somebody fills in the form. Only an import from a table
  takes the answers as they are there.
* If a question belongs to several forms, the app says so. A change then applies everywhere.

The app saves at once. In an appointment the form appears through the component *Questionnaire*. The tab
*Questions* shows all questions of all forms.

**The types of questions:**

| Type | Input in the session | Stored as | Limits |
|---|---|---|---|
| Text | text field | text | max. length |
| Whole number / Decimal number | number field | number | min / max |
| Yes/No | two buttons *Yes* and *No*, without a click the question stays unanswered | true / false, otherwise empty | - |
| Scale (Likert) | points, e.g. 1 to 5, with labels at the ends, from 12 points (e.g. 0 to 100) a slider | number | range (max. 101 points) |
| Single choice | one option | the option | - |
| **Multiple choice** | any number of options | list of the options | at least / at most ticked |
| Ranking | move options up/down or *This order is right* | list in ranked order, otherwise empty | - |
| **Date** | date field | `YYYY-MM-DD` | - |
| **Date and time** | date and time | `YYYY-MM-DDTHH:MM` | - |
| JSON | text field. Only an add-on creates this type, *New question* does not offer it | JSON (e.g. results of an add-on) | - |

**Slider.** It only counts as answered once someone has moved or clicked it. So nobody gives an answer in the middle
by accident. If several scales with the same points and labels follow each other, the session shows them as a table.
Sliders are always shown one by one.

**Options that stand alone.** Some options of a multiple choice rule out all others, for example “None of these” or
“Prefer not to say”. You tick these options in the dialog of the question. Choosing one of them clears all others, and
the other way round. An import does not accept an answer that mixes both either.

**A form as a file.** *Save as file* (menu **⋯** in the row of a form) saves it with all questions, settings and
categories as `<name>.eeg-form.json`, without answers and without people. In another installation you open the file
with *Form from file …*. The app first shows what will happen to every question: **new**, **already there, will be
reused** (same name, same settings) or **new, different name** (same name, other settings, then “Name (2)”). Only
*Import* creates anything. The right to view forms is enough to save one. To import one, you must be allowed to edit
forms.

**Copying a form.** *Copy* in the same menu creates “Name (2)” with the same questions, required fields and category,
e.g. for a variant of a questionnaire. Both forms use the same questions, they are not duplicated.

**Additional forms on tables (metadata).** You can also attach forms to entries of other tables, e.g. to stimuli
(“valence”, “arousal”), locations, studies, playlists, marker groups, manufacturers, channels, sessions and
**subjects** (e.g. handedness, vision aid). You set which table gets which form **category** under *Prepare →
Questionnaires → Additional forms*. There a category can also be **required**: entries without such a form then show a
warning triangle in their table, and *Only incomplete* shows exactly these entries. The list of sessions shows the
note “Form missing”, and under *Data* there is the filter *Required form missing*.

In every table with additional forms:

* In the menu **⋯** of the row you can view, add and edit forms.
* **Filter:** search entries by answers (text contains, number greater or smaller, date before or after, option
  ticked). You connect several rules with AND or OR.
* **CSV:** all additional forms of the table as a file with one row per entry and one column per question (for
  multiple choice and ranking one column per option). You can change the file and read it in again under *Import data
  → Forms of a table*.

Only accounts with the right *Subjects* see forms of subjects. A subject with their own account sees theirs under
*My data*.

<a id="5-eine-sitzung-durchfuhren-versuchsleitung"></a>

## 5. Running a session (experimenter)

**Two ways to record.**

* *Simple:* The Unicorn Recorder records the EEG, the presentation sends every marker straight to it, and you
  upload the file in the session afterwards. The app stores the pulse of a watch or another signal in the session.
  You need neither LSL nor LabRecorder for this.
* *Everything in one file:* With LSL and LabRecorder, EEG, markers and further devices go into one XDF file with a
  common time base (*Devices & recording*). You need this when two devices have to match to the millisecond.

You can combine both ways, and it also works without EEG. You choose what is recorded in the presentation, in the
panel **Recording** on the right:

* **EEG with the Unicorn Recorder:** The panel shows where the markers go (default: this computer, port 1000). *Send
  test marker* sends one marker to try it out. It must appear in the Unicorn Recorder. If the Unicorn Recorder runs on
  another computer or with another port, use *Change target*. Afterwards you upload the file in the session ([chapter
  7](#7-auswertung), *Biosignals*).
* **Pulse from the watch into the session:** The recording starts and stops with the presentation. A session has to
  be chosen for it. If a watch is planned for the appointment (a device without EEG), the app ticks it by itself as
  soon as it sends. If you change it, the browser remembers your choice. The pre-check says so when a ticked watch does
  not send yet, or when a watch sends and nothing records it.
* **All devices into one file (LSL):** LabRecorder starts and stops with the presentation.

The markers are always in the log of the session, even if nothing is ticked.

If you never need LSL, hide *EEG & biosignals* under *Administration → Settings → Show and hide areas*. The
presentation then no longer offers an LSL recording.

**The procedure.**

![The page Sessions: start a new session at the top, all sessions with their state below](images/en/start-session.png)

1. **Start:** Under *Run → Sessions* choose study and subject at the top. **New** next to it creates a new subject,
   the next free identifier is already there. If the person exists already, type their identifier there. The app
   shows the name as a check, and *Save* adds them to the study. If it is another person, change the identifier. The
   next open appointment is filled in, you can change it. *Who fills in?* decides where: *On this computer*, *On this
   computer, locked* (subject mode), *With a phone* (in the lab network) or *In their own account*. *Locked* and
   *With a phone* stay chosen for the next subjects until you close the app. Location and *Show pages for*
   (everybody, subject only, experimenter only) are folded under *More details*. With *locked*, *Subject only* is
   chosen there, so pages for the experimenter are left out. The list below is even quicker: *Up next* shows who is
   due with which appointment, with a button *Start*.
2. **Run:** The session shows one page after the other and a bar for the progress at the top. What only the
   experimenter needs is at the top right under *Experimenter*: subject and group, *Note on the session*, *Stimulus
   presentation*, *Devices & recording* and *Pause*. The app saves the answers at every change of page. An interrupted
   session is at the very top of *Sessions* under *In progress*. **Resume** opens it at the same place. The last page
   has a button for the next session. It names the identifier of the next subject who still has the same appointment
   ahead and starts it with one click. The app shows invalid input and
   missing required questions at once. Decimals work with a point and with a comma (`7.5` or `7,5`), thousands without
   a separator (`1000`). If the subject already has a session at this appointment, choose *Resume session* or *Delete
   answers & start over*. Starting over deletes the answers. Recordings, device setups, reading confirmations and the
   logs of earlier presentations are kept. If you started by mistake, choose *Discard empty session* (bin) in the
   list. That works as long as nothing is saved and only needs the right *Sessions: Edit*. If somebody is filling in the
   first page at that moment, that input is lost. If a session ran under the wrong identifier, choose *Assign to another
   subject* in the menu **⋯** of the row ([chapter 12](#12-haufige-fragen)).
3. **Presentation:** If the appointment has a component *Presentation*, **Open presentation** opens it with session,
   playlist and markers, and *Back to the session* takes you to the same place. If it has not been shown completely
   yet, *Continue* asks. If something is missing at the end of the session, the last page names the pages that are
   still open. If the appointment has no such component, open *Run → Presentation*, choose session, playlist and
   marker group at the top and click **Start**.
4. **All devices into one file (LSL)** (optional): The app starts and stops LabRecorder and assigns the XDF file to
   the session.
5. **Device setup:** Record channel quality and changed settings in the session.
6. **Notes:** Write down incidents and deviations right in the running session (*Experimenter → Note on the
   session*), later under *Sessions* (*Edit notes*) or in the report. A subject in front of the same screen can read
   along. If somebody else has changed the note meanwhile, the app shows both versions one below the other when you save.

**Computer and screen stay on.** As long as a presentation, a recording, a film, a sound or an add-on is running, the
app keeps the computer and the screen awake, even if nobody touches the mouse or the keyboard. This also applies to a
picture while *Show at least* is running, and to a gallery that advances automatically. For this a window of the app
has to be visible. If the app is minimised or completely covered by another program, the setting of Windows applies.
Only an LSL recording keeps the computer awake even then. Questionnaires, subject mode and a recording in the Unicorn
Recorder alone keep nothing awake, there the setting of Windows applies as well. If somebody
closes the lid or presses the power button, or if the battery is empty, the computer still goes off. Keep a laptop
open and plugged in while you measure. Tablets and phones in the lab network follow their own setting. Set the time
until the screen goes off long enough there beforehand.

**The presentation.** The stage in the middle shows the stimuli. Below it is the playlist as a film strip: every
picture shows its duration and marker value, and a red line shows where the run is. At the bottom are **Start** and
**Stop**, the time and a sentence that says what is running and what comes next.

![Presentation: stage, film strip and panels](images/en/presentation.png)

* **Three choices at the top.** There you choose session, playlist and marker group. While you type, the fields also
  search by study, subject and category. Without a session it is a test run. If you type something new after choosing
  a session, the old one no longer applies. *Start* then stays locked until you choose a session or *No session (test
  run)*. After the first run the app remembers which marker group and which markers belong to a playlist and fills
  them in the next time. If another playlist is planned for the appointment, the pre-check warns you. If several
  presentations are planned, **Another presentation** picks the next one that is still missing after the end.
* **Pre-check.** The stage shows what is still missing. A click on a line takes you straight there. An empty grey
  circle means that you still have to choose something. Red is a real problem (e.g. engine not connected). What is
  fine is folded below.
    * If a picture, sound or film cannot be loaded, its name is shown there and the start stays locked. A click on
      the line tries again.
    * If the subject would also see the controls, there is a yellow line. A click on it switches on full screen. You
      then find *Start* on the stage.
* **Panels on the right.** You open and close *Recording*, *Signals*, *Markers*, *Options*, *Schedule* and *Log*
  one by one. **Open all** shows everything at once, **Close all** tidies up again. The browser remembers what was
  open.
* **Options.** Here are the mixed order, transition markers, the wait after each stimulus (black screen), the square
  for the photodiode and the pause. If the study has fixed the course, they are locked. **Change for this session**
  unlocks them, **As planned** restores the fixed course. The pre-check shows a difference, and the report names it.
  The last stimulus gets no marker *Transition start*, because no other one follows.
* **Participant window.** The button on the stage opens a second window only for the subject. Drag it to the second
  screen and click into it once, then it fills the screen. The subject sees only the stimuli, without buttons and
  without a mouse pointer. You keep the controls and a small view. Before the start the subject reads “We will start
  in a moment.”
    * If someone closes the window in the middle of a run, the stimuli continue in your window. A film goes on at
      the same place. The log notes it.
    * If the window is covered, the app warns you. The run goes on, but the subject sees nothing.
    * The experimenter clicks *Next stimulus*. If the subject should move on themselves, use *Full screen* without the
      participant window.
    * With the participant window markers arrive some milliseconds later, and the delay varies a little more. If every
      millisecond counts, use *Full screen* or check with the photodiode.
* **Sounds.** For a sound the stage only shows a note symbol. Only you see the name of the file, in the bar below.
* **Log.** Every marker is listed with its confirmation. If a film or sound does not start, the log and the bar at the
  bottom say so. You go on with *Next stimulus*.
* **If the server fails for a moment.** The presentation goes on, and the app saves the log as soon as the server is
  back. Leave the page open until then. If you leave it in the middle of a run, the app asks first.

**Devices & recording.** Here you connect watch and EEG, see their signals live and record without stimuli. The stage
shows the chosen signal large, below it every signal has a tile, and at the bottom is the button *Start recording*.

![Devices & recording: the pulse of the last minutes](images/en/live-heart-rate.png)

* **Pulse.** On the left is the current value in large digits, below it the mean, lowest and highest value. On the
  right is the curve of the last two minutes. If nothing arrives for ten seconds, it says *no signal*, and the line
  gets a gap. If two watches send at the same time, the app warns you here and at the presentation. Switch one of them
  off, because their values cannot be separated in the recording.
* **Recording.** Tick on the right what to record: *Pulse into the session*, *All devices into one file (LSL)* or
  both. For the pulse, a session has to be chosen at the top. You add details under *Device, source and notes*. While
  the engine does not answer and no signal arrives, *Start recording* stays locked. If no pulse arrives while another
  device is sending, the app says that this device is not recorded this way. Then tick *All devices into one file
  (LSL)*.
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
* **Technical.** Here are network, folder, name of the marker stream and versions.

LabRecorder and network:

* **LabRecorder:** If it is not running, the button **Start LabRecorder** starts it with the remote control switched
  on. LabRecorder comes with the setup. The app finds it there and in the usual places. You enter another place under
  *Technical*.
* **With the presentation:** LabRecorder starts and stops as soon as *All devices into one file (LSL)* is ticked
  there. If the recording should already run before that, start it under *Devices & recording*. The presentation then
  takes over and ends it when it is done.
* **Before every start** the app checks LabRecorder and the streams again. If an EEG was visible before and is gone
  now, it only starts at the second click. If the recording of another session is still running, stop that one first.
* **During the recording** the app warns you when LabRecorder no longer answers, the file no longer grows or
  LabRecorder does not record the marker stream, e.g. shortly after a restart of the engine. Markers that are missing
  from the file for this reason are shown in the log of the presentation as “not in the LSL recording”. This applies
  to recordings you started in the app. If you close the window before the file is in the session, it asks first. The
  file always goes into the session it was recorded for, even if the program was restarted in between.
* **Several computers:** In the mode *Local*, LabRecorder only records the streams of this computer. In the mode
  *Lab*, streams of other computers go into the file too. The check names them before the start.
* **Free space:** The check shows the free space of the recording folder. Below 1 GB there is a warning with the
  approximate hours of EEG that still fit. Below 100 MB the recording does not start, because a full drive would
  stop it in the middle of the session.
* **Other signals:** If a watch, a phone or a small program sends another signal (e.g. skin conductance), it gets
  its own tile. Name and unit come from *Administration → Lab lists → Biosignal types* (same code). If the device
  sends over Wi-Fi, start the program with **EEG Framework in the lab network (for tablets)**. With the normal
  start it cannot be reached in the network.

**Questionnaire for at home.** If the subject should fill in a questionnaire before the appointment, this works by
e-mail without an account: [chapter 5a](#5a-fragebogen-fur-zu-hause).

**Subject mode.** The window shows only this session. It is left with **Exit** at the top right and the PIN or the
password. After five wrong attempts the account is locked for five minutes (default). If something is still open in the
session, for example a presentation, you are on that page right afterwards. Otherwise the list of sessions opens. If the
subject should go on in subject mode, choose *Experimenter → Pause* and then *Resume*.

<a id="5a-fragebogen-fur-zu-hause"></a>

## 5a. Questionnaire for at home

Subjects can fill in the questionnaire of an appointment **at home**, without an account, without an installation and
without the internet. You only send a file by e-mail. Everything about it is on the page *Run → Questionnaire for at
home*.

![Questionnaire for at home: make the file, send it, read in the answer](images/en/questionnaire-at-home.png)

**How it works:**

1. **Make the file.** Choose study and appointment. The list shows all subjects of the study with their state (*no
   file yet*, *file made, no answer yet*, *answer read in*, *started in the lab*). If you are waiting for answers of
   an appointment, it is already chosen. Tick the subjects and click **Make the file**. For one subject you get
   `Fragebogen_<identifier>_Termin<no>.html`, for several a ZIP file with one file per subject. Two fields are
   optional: **Send answers to (e-mail address)** appears at the end of the questionnaire, **Note for the subjects**
   on the first page, e.g. “Please answer by Friday”. If the session does not exist yet, the app creates it.
2. **Send it by e-mail.** First open the file yourself with a double click. This is how the subject sees it. Then
   send it as an attachment with your own mail program. **Show e-mail template** gives you subject and text with
   instructions and a deadline, to copy or straight in the mail program. You attach the file yourself. For many
   subjects, the tick *Add e-mail drafts* helps, see below.
3. **The subject fills it in.** They open the attachment in the browser of their computer, answer the questions page
   by page (in German or English, required questions and limits are checked as in the lab, a break is possible) and
   choose **Save answer file** at the end. They send the file `Antwort_<identifier>_Termin<no>.json` back as an
   attachment.
4. **Read in the answer.** On the same page, under *Read in the answer*, choose the answer files or drop them into the
   field, also many at once. A ZIP file with answer files and saved e-mails (`.eml`) work too: the app takes out the
   answer file or the answer code itself. Then click **Check**. For every file the app shows which subject and
   appointment it belongs to and what it would save. Files with problems are at the top. Only **Save answers** writes
   the answers into the session. Report, export and evaluation then treat them like answers entered in the lab. If a
   subject has sent two answer files, the app takes the newer one and reports the older one.

**E-mails to many subjects.** With the tick **Add e-mail drafts**, the ZIP holds a folder `E-Mails` with one draft per
subject, for example `E-Mail_VP07_Termin3.eml`. Subject line, text and the right questionnaire as an attachment are
already in it. You change the text on the page before making the files. Unpack the ZIP, open a draft, enter the recipient
and send it. The app never asks for the addresses of your subjects and stores none. This works with classic Outlook and
with Thunderbird (there: *Edit As New Message*). The new Outlook and mail pages in the browser do not open such drafts
reliably. In that case, attach the files yourself.

**Reminding subjects of missing answers.** Below the list, **Write a reminder** opens a text for everyone whose answer is
still missing and names their identifiers. Anyone who has already answered every question in the lab is not included
(*completed in the lab*). You do not need a new file for this, the old one stays valid. The *since* in the list counts
from the first file, even if you make a new one later.

**Links instead of files.** If the app runs in the lab network or under a public address, the button **Links instead of
files** is next to *Make the file*. Every chosen subject gets their own link with a code and fills in the questionnaire on
the phone or on a computer. The answers are in the session at once. You get a table with identifier, link, code and
validity, for example for a mail merge, and you can **Print all sheets**. Links that are still valid keep their code.
Whoever is already done gets none. Treat the table and the sheets like a password. In the lab network the links only work
there, not at home.

**What goes into the file.** The texts and questionnaires of the pages that subjects may see, with all types of
questions. Pages for the team only, pictures, sounds, videos, documents with reading confirmation, add-ons, device
setup and recordings are **not** in the file. They need the lab computer and stay for the appointment in the lab.
Before you make the file, the page names what is in it and what stays for the lab. So an appointment can begin at home
(questionnaire) and go on in the lab (measurement).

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
| The session already holds another answer. | The existing answer stays, and the check says so. It is only overwritten with the tick *Replace answers that are already in the session by those of the file*. An empty answer in the file never deletes an existing one. |
| “The session was reset …” | When a session is reset, files made before are no longer valid. Make a new file and send it. |
| A file went to the wrong subject. | The answer always goes into the session you made the file for. The identifier at the top of the questionnaire and the check show which one that is. If in doubt, reset the session and make new files. If the answer has been read in already, assign the session to the right subject ([chapter 12](#12-haufige-fragen)). |
| “The appointment now belongs to another subject …” | You assigned the session to another subject after making the file. The file only counts for the subject you made it for. Make a new one if needed. |

An envelope under *Sessions* and in the report shows whether a file was made and whether the answer has been read in.
You need the right *Sessions: Edit*, also as a study role.

<a id="6-nach-der-sitzung-verlauf-berichte-export-import"></a>

## 6. After the session: history, reports, export, import

* **Sessions** (*Run → Sessions*): all sessions in the three parts *In progress*, *Up next* (not started yet) and
  *Completed*. The search field finds subjects, appointments, locations and notes. If a study is chosen at the top,
  the list only shows this study. *Filter* has period, appointment, location, data (without recording, marker
  deviation, open reading confirmation, channel problems, notes, required form missing) and additional data. *Export*
  at the top right exports exactly the sessions of the list. *Remove this limit* on the export page takes all of them
  again.
* **Reports:** *Report* in the row shows one session, a click on the subject all sessions of this subject, a click on
  the appointment all sessions of this appointment. You can print all of them.
* **Export** (*Evaluate → Export*): On the left you choose the sessions. *Completed sessions only* leaves out those in
  progress, under *Questionnaires* you tick which ones go into the file. On the right you choose one of five formats:
    * **Table per session (wide):** one row per session, one column per question. This is for comparing groups. You
      can also correct this table and read it in again. If the same form is part of the appointment and of the
      additional data of the session, the additional data gets columns of its own with “(2)”.
    * **Table per subject:** one row per subject, the answers of all appointments side by side. The columns are named
      “Appointment - Form - Question”. SPSS and JASP need them like this if you compare the same people under several
      conditions. A subject in two groups has a row for each.
    * **Table per answer (long):** one row per answer, for further work in R or Python.
    * **ZIP with everything:** all three tables, plus device setups, recordings, biosignals, markers and an analysis
      script for XDF.
    * **BIDS (EEG standard):** folders in the standard of brain research, for analysis with MNE or EEGLAB or for
      publishing. It contains recordings and markers, no answers. The original files are included under the
      identifier. Their headers can contain names. *Leave out the original files* keeps them out.

![The export: sessions and questionnaires on the left, format and file type on the right](images/en/export.png)

* **What the columns mean:** **Download the explanation of the columns** gives you a list of every column with its
  question and the possible values, for scales with the direction (e.g. “1 = not at all, 5 = very”). In an Excel file it
  is the second sheet, in the ZIP it is called `codebook`.
* **Kind of file:** The Excel file is preset. If you open a CSV file in Excel, Excel turns an identifier or an answer
  such as “1-2” into a date and “007” into a 7. In the Excel file both stay as they are. CSV is right when R, Python or
  SPSS reads the file. With a semicolon, decimal numbers have a comma (`7,5`), with a comma they have a point (`7.5`).
  If an answer begins like a formula (e.g. with `=`), the CSV file has a `'` in front so that Excel does not run it.
  The app removes it when the file is read in again. A cell in Excel holds 32,767 characters. If an answer is longer,
  e.g. the single values of a task with several hundred trials, the export only works as CSV.
* **Other CSV files of the app in Excel:** Tables of the evaluation, additional forms and templates for the import are
  available as CSV only. If they contain values such as “1-2”, do not open the file with a double click but in Excel
  with *Data → From Text/CSV*. Switch off the detection of data types in the preview window.
* **Next time:** The file name contains the study, the content and the time. Above **Download** you see how you last
  exported this study in this browser. *Use these settings again* restores that choice.
* **Names:** The tables contain neither names nor dates of birth, only the age at the session. Notes and recordings
  can contain names. Practice studies are missing from the export of all studies.

  Open the file in:

  | Program | Kind of file | How to do it |
  | --- | --- | --- |
  | Excel | Excel file | Double click |
  | SPSS | Excel file | *File → Import Data → Excel*, first sheet, variable names from the first row. SPSS shortens long column names and keeps the whole name as a label. |
  | JASP | Excel file | *Open → Computer*. Then check for each variable whether JASP reads it as a scale or as a group. |
  | R | Excel file or CSV | `readxl::read_excel("file.xlsx")`. CSV with semicolon: `read.csv2("file.csv", check.names = FALSE, fileEncoding = "UTF-8-BOM")`, with comma `read.csv` instead of `read.csv2`. |

* **Import** (*Evaluate → Import data*): lists of subjects, questionnaire answers (e.g. from paper), additional data
  per session (e.g. results from MNE, EEGLAB or R) and forms of a table, as CSV or Excel. *Check* first shows for
  every row what would happen. Only *Import* saves. Under *Existing values* you choose whether the app only fills
  empty fields or overwrites existing values. Empty cells never delete anything.
    * **List of subjects from Excel:** The quickest way starts in the study: tab *Subjects*, *Add subjects*, then *Read
      in a list*. The study is already chosen there.
    * **Assign columns:** If columns have other names than expected, the app asks after the check what they contain. It
      proposes questions with the same wording itself. If the appointment is missing, you choose one for all rows. *Check
      again* shows the new result. The browser remembers the assignment for the next file with the same columns. Columns
      the import does not take over are named there as well, for example a remark in the list of subjects.
    * **Before and after:** A click on the number in the column *Values* shows every change with the old and the new
      value. If existing values are replaced, a yellow note above the list says so.
    * **Rows with errors:** The import skips rows with errors. *Download rows with errors* gives them as a file of
      their own with the reason in the last column. Correct them there and read in only this file again.
    * **Undoing:** After the import you find *Undo the import*. Created subjects and sessions disappear again,
      replaced values come back. Whatever somebody has changed in the meantime stays. This works only while the page
      is open, and for one day at most.
    * **Paper questionnaires:** Choose *Questionnaire answers* and the study, tick *Create missing sessions* and
      download the template. It contains every assigned subject with every appointment and every question. The import
      skips rows without answers.

![Reading in a survey: the app asks what the unknown columns contain and proposes questions with the same wording](images/en/import-mapping.png)

You read in surveys from other programs as *Questionnaire answers*. Ask for the identifier in the survey, otherwise the
app does not know whom a row belongs to.

| Survey from | How to download the answers there | What to watch for |
| --- | --- | --- |
| LimeSurvey | *Export responses*, format CSV or Excel, headings as “Full question text”, responses as “Full answers” | The app cannot use answer codes such as `A4` |
| SoSci Survey | “Collected Data”, there “Download Data”, format CSV | The columns there are named after variables, e.g. `AB01`. Assign them the first time. A second row with labels is reported as a row with an error and skipped |
| Google Forms | Tab *Responses*, menu with the three dots, *Download responses (.csv)* | The CSV file is in a ZIP, unpack it first. The app recognises several answers in one cell |

The names of the menus come from the instructions of these programs (as of December 2026) and may change.

![The report of a session with the answers of the subject](images/en/report.png)

<a id="7-auswertung"></a>

## 7. Evaluation

Choose a study under *Evaluate → Study evaluation*. The page has three tabs:

![The study evaluation, tab “Progress”: state of every subject per appointment](images/en/analysis.png)

* **Progress:** For every subject and appointment you see whether the session is missing, created (still empty),
  in progress or complete. Planned appointments are included.
* **Questionnaires:** For every question, group and appointment you see n, mean, SD, median and range for numbers and
  scales, the distribution for a choice (for multiple choice the share of those who answered), the mean rank for
  rankings, and the earliest and latest value for a date. With *Split by* you separate the answers by the answer to
  another question, from the additional form of the subject (e.g. “handedness”) or from a form of the session (e.g.
  “condition A/B”). The app then combines the groups, appointments stay separate. Sessions without an answer are under
  *no answer*. You can choose questions with few possible answers. If a question was asked twice in a session, the
  last answer counts here.
* **Biosignals:** Mean of a signal (e.g. heart rate) or EEG band power (delta to gamma) per section, group and
  appointment. A section goes from one marker to the next and has the name of its marker, e.g. “Start: Picture 1”. If
  you choose a question from the additional forms of the stimuli (e.g. “valence”) at *Summarise by*, the app
  combines all stimuli with the same answer into one **condition**.
    * **What counts for a condition:** A stimulus counts from its start marker to its end marker. With transition
      markers, only the part between them counts. If the transition is as long as the stimulus, or somebody moved on
      early, nothing is left between them. Then the whole stimulus counts, and the app says so. A pause does not count
      if pause markers are switched on. A key press does not interrupt the stimulus. If the end marker is missing
      because the presentation was stopped, the stimulus does not count. The result says that as well. No transition
      follows the last stimulus, so it counts up to its end.
    * **Stopping and repeating:** If you stopped a presentation and also showed it completely in the same session, only
      the complete run counts. If there is only the stopped one, the stimuli that ran to their end in it count. Two
      complete runs both count. The result says for whom it was like that. If the app knows of no presentation for a
      file, it only says that two files hold the same stimuli. Both count then.
    * **Markers without a name:** They arrive like this if the presentation did not run in this session. Then the app
      looks for the marker value in the playlist of the appointment first, otherwise among all stimuli with an answer
      to the chosen question. It recognises end, transition and pause by the marker group of the component. If its
      end marker is not in the file, a marker counts up to the next one.
    * **Missing values:** If a subject has a recording but no value for a condition, the result names the identifier.
    * **How the app calculates:** Every stimulus gives one value. They become the mean of the session, and the
      sessions become the result.
    * **Which files the app reads:** XDF from LabRecorder, CSV and BDF from the Unicorn Recorder and EDF from other
      devices. Upload the file in the session and leave *EEG data* as its kind. The report then shows its channels
      and markers and the curves under *View content*.
    * For an EEG the page starts with alpha band power, for other signals with the mean. Channels that are no EEG
      (trigger, battery, counter, movement) do not count.
    * Gaps in the recording are left out of the calculation, and so is a pulse of 0 (watch without contact). If a
      file is damaged, the result says so.
    * A chest strap sends more values when the pulse is fast. So that fast phases do not count too much, every value
      holds until the next one arrives, for at most 3 seconds.
    * Markers from the file get the name of the stimulus if the presentation ran in the same session.
    * A CSV file needs EEG columns (e.g. *EEG 1* or *Fz*) and an indication of time: a time column with numbers
      (seconds or milliseconds, no time of day) or the counter of the Unicorn Recorder. The uploaded file stays as it
      is.

Numbers follow the language of the app: a point in English, a comma in German. That does not change the files. Every
table is available as CSV for R, SPSS, JASP or Python. For the biosignals, data stream, channel and measure stand above
the table and in the CSV file (columns `stream`, `channel` and `measure`). This page only describes the data. You calculate tests in the
[analysis builder](#7a-analysebaukasten) or with these programs.

<a id="7a-analysebaukasten"></a>

## 7a. Analysis builder

Under *Evaluate → Analysis builder* you build analyses yourself, block by block from top to bottom. Under every block
a small table shows what the step did to the data.

![An analysis in the builder: blocks from top to bottom, the result under each](images/en/analysis-builder.png)

1. Click **New analysis** and choose a template. If you enter no name, the analysis is named after the template. The
   templates are in three groups: *For your data* (empty, questionnaire, heart rate, alpha power, LabChart file,
   *Recordings with an add-on*, *Alpha with eyes closed*, *Comparing stimuli*), *Practice with invented data* and
   **Examples: every function once** (five ready-made analyses of an invented example study that together show every
   block, every calculation, every chart and every test).
2. In the first block **Data**, choose the kind and the study and, if you like, the group and appointment.
3. **+ Add a block** adds further blocks. ↑ and ↓ change the order, the cross removes a block.
4. **Result as CSV** saves the table of the last block, e.g. for JASP, R or Excel.
5. **Save as report** saves the whole analysis in one file: every block with its settings, the first rows of its
   table, charts and test results, at the end the result table. You open the file in the browser with a double click
   and can print it, also as a PDF.

**The blocks:**

* **Data** gets the rows you calculate with. You can choose:
    * *Questionnaire answers:* one row per session, one column per question.
    * *Heart rate* of the smartwatch and *EEG band power* of the Unicorn: one row per session and section between two
      markers. If transition markers, pauses or key presses lie within a stimulus, it consists of several sections.
      The band power is a rough overview without a filter and without removing artefacts.
    * *Example study* and *practice data:* invented numbers to try things out.
    * *Evaluate recordings with an add-on:* calculates with the values of every recording (see *Add-ons for
      recordings* below).
* **Filter rows** keeps only rows that meet a condition (is, greater than, contains, is empty …). *Without outliers*
  leaves out values more than 1.5 box lengths outside the box, as in the box plot.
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
* **Summarise** works out n, mean, SD, standard error, median, minimum and maximum per group (up to three columns), or
  only counts. There is also the *relationship of two columns per group* (n, r, Spearman's ρ and Kendall's τ). For
  example, it shows for every person how well rating and measurement fit together.
* **Join** adds the columns of a second table, e.g. the answers of the questionnaire to every row with a heart rate.
  The app joins by the session, otherwise by the subject. You can choose other columns yourself. The second table may
  have only one row per session (or subject). Rows without a partner stay with empty columns or are left out.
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
  from the additional form of the stimuli, e.g. the genre. The column is filled only for the sections that count for
  the stimulus. [Chapter 7](#7-auswertung) says which ones under *Biosignals*. If a pause or a key press splits the
  stimulus, it has several such rows. *Summarise* counts every row equally, the evaluation in chapter 7 calculates
  per stimulus. The two means can differ then.
* The **example study** has 30 invented people in three groups with a questionnaire and a measurement at rest, during
  a task and in recovery. The **practice data** is 20 invented people in two groups with a questionnaire and a
  measurement, plus a resting EEG with eyes open and closed and a study with rated songs.

**The charts:**

| Chart | What it shows |
|---|---|
| Bars or line | one value per category, several rows of the same category are averaged |
| Means with error bars | means with ± one standard error or the 95 % confidence interval, with the numbers below |
| Histogram | the distribution of one column |
| Box plot | distributions: box = middle half, line = median, circles = outliers. It needs the single rows, so use it before summarising |
| Scatter plot | the relationship of two number columns with a line of best fit, below it n, r, r², p, slope, intercept, Spearman's ρ and Kendall's τ (up to 2000 rows), with “Colours by” also per group |

**Save as picture** under every chart stores it as a PNG file, always with dark writing on white.

**The tests:**

| Test | What for | Result |
|---|---|---|
| t test, two groups | two groups of different people (Welch), with more groups you choose two | t, df, p, 95 % confidence interval, d |
| t test, the same people twice | two number columns, e.g. before and after (paired) | t, df, p, 95 % confidence interval, d |
| One-sample t test | one group against a fixed value, e.g. against 0 | t, df, p, 95 % confidence interval, d |
| Mann-Whitney U test | two groups of different people without a normal distribution, e.g. ranks or short scales | U, p, r (rank-biserial) |
| Wilcoxon test | the same people twice without a normal distribution | W, p, r (rank-biserial) |
| One-way ANOVA | more than two groups of different people | F, df, p, η². It says *that* groups differ, not which ones |
| Chi-squared test | two variables with categories, e.g. group and yes or no | χ², df, p, Cramér's V, the cross table |
| Cronbach's alpha | Do the questions of a scale fit together? | α, per question the item-total r and α without that question |

* The result is written as a whole sentence. Below it are a short explanation and the numbers as a table.
  p has three decimals, close to 0.05 more.
* All tests are two-sided and need **one row per person**. The builder warns you when a subject appears several
  times, also in the scatter plot, when there are fewer than ten values and when one analysis has several tests.
  Every relationship below a scatter plot counts as one test.
* **The same people in several groups:** the Welch test, the Mann-Whitney U test and the ANOVA assume different
  people. If the column with the groups is e.g. the condition or the appointment, the same subjects are in every group,
  and p is not right. The builder points this out. Then use *Reshape → Wide* first and the test *The same people twice*
  after it. For more than two measurements compare two conditions at a time, or use the wide table as a CSV file in
  JASP, R or SPSS.
* **Without a pair:** For the paired t test and the Wilcoxon test the builder names the subjects with a value in only
  one of the two columns. They do not count.
* d is Cohen's d with the pooled standard deviation, for the paired test d_z (mean difference divided by the spread
  of the differences). Some programs calculate d differently for the Welch test. With groups of the same size the
  result is the same.
* The rank tests work like R: exact without equal values and with fewer than 50 values, otherwise with the normal
  approximation. The chi-squared test uses the Yates correction for a 2×2 table and warns about small expected
  counts. All numbers were checked against SciPy.

**Saving and sharing.** Every change is saved by itself. With the right *Analysis builder: View* you see the analyses
of the whole team, with *Edit* you build your own. Only the person who created an analysis, or somebody with the level
*Delete*, can change or delete it. Everyone else makes a copy.

**What the builder does not calculate.** Use the CSV file in JASP, R or SPSS for comparisons after an ANOVA, several
factors, repeated measures with more than two points in time, regression with several predictors and mixed models.

**Practising.** The tour *Build your own analysis* and the short guide of the same name show the way step by step.
Under *New analysis* there are three practice templates with invented data: *Join a questionnaire and a measurement*,
*Alpha with eyes closed* and *Comparing stimuli* (why you should not pool the points of all people).

**Add-ons.** At the bottom of the page are extra blocks. Each is an HTML file and runs sealed off in the browser,
without internet. It can also supply the data for a chart that the app draws. You add two examples with one click:

* **Read LabChart text** reads text exports of LabChart Lightning and calculates mean, RMS, maximum and minimum
  per section and channel. For this, choose the kind *Read a file with an add-on* in the block **Data** and then the
  files. The table is saved with the analysis, the file is not.
* **Percent of the maximum** converts a column into percent of its maximum (% MVC).

If an example says *new version*, one click brings it up to date. The examples come in the language of the app. Once
added, they keep it, also when somebody changes the language.

**Create an add-on with AI.** The assistant leads to a block of your own in four steps, without programming: describe
it, ask an AI, paste the answer, try it out. Research data and names do not belong in the AI. The guide **Creating
add-ons with AI** shows it step by step, the format is in [`addons.md`](addons.md).

**Add-ons for recordings** calculate with the measured values themselves, so with every channel of an EEG or every
heartbeat. In the block **Data** choose the kind *Evaluate recordings with an add-on*, then add-on and study, and
click **Evaluate**. The app gives the add-on one recording after the other and shows the progress. You can *Cancel*
at any time. If a recording cannot be read, the app goes on with the next one. Table and pictures are saved with
the analysis. If you change the selection afterwards, the block says that you have to evaluate again.

![The block “Data” evaluates recordings with an add-on](images/en/recording-addon.png)

* Four come with the app: *Response to markers* (averaged curve, e.g. the P300), *Heart rate per section* (with RMSSD
  if the device sends beat intervals; a stimulus counts as in [chapter 7](#7-auswertung) without transitions and
  pauses), *Signal quality* and *Response to markers (MNE)*.
* You can choose the **example recording (invented)** under *Study*. It contains a P300 at 300 ms at Pz, alpha
  waves at Oz and mains hum at C4.
* **Create with AI:** Choose *Evaluate recordings* in the assistant. Because the solution of the example recording is
  known, the app checks whether the add-on calculates correctly.
* **What the add-on sees:** values, times, channel names and markers. The app adds subject, group, appointment and
  file to the table afterwards. The recordings themselves stay unchanged.
* If an add-on returns several tables, you choose below the button which one to continue with. **Pictures** appear
  above the table, with a choice per recording, and go into the report (the first 40).
* Below the button it says when, with which version of the add-on and with which libraries the values were
  calculated.
* If the session has no file with a pulse, the app uses the pulse it has recorded itself (*Devices & recording*).

**Python for add-ons** (optional). Add-ons may also be written in Python and use NumPy, SciPy, pandas, Matplotlib,
scikit-learn, statsmodels, PyWavelets, MNE and NeuroKit2. For this, every computer needs an extra package once (69
MB). You get it with the add-ons under *Python for add-ons*, with **Get it from the internet** or **From a file (USB
stick)**. You create this file on a computer that already has the package with **Save the package for other
computers**. Everyone who may edit the *Settings* may add and remove it.

The guide **Add-ons for recordings** shows it step by step.

<a id="8-administration"></a>

## 8. Administration

* **Accounts** (*Administration → Accounts & roles*): create accounts, hand out start passwords, print an access sheet
  with a QR code, deactivate accounts. Give at least two people an account with the role *Administrator*, in case one is
  away.
* **Roles** (*Administration → Accounts & roles → Roles*): rights per area ([chapter 2](#2-rollen-im-uberblick)).
  *View as this role* shows the app with the rights of a role. You create study roles in the study, in the tab *Team*.
* **Settings:** automatic logout, lock after failed attempts, access and appearance for everybody. Otherwise a login
  stays valid for up to twelve hours, even if the window is closed. *Log out when the window is closed* changes that
  for computers several people work at. What only concerns one page is on that page: the automatic backup under
  *Backups*, the retention under *Log & e-mails*, *Categories are required* at the categories.
* **Security** (*Administration → Settings*): minimum length of passwords (6 to 64 characters, default 8, recommended
  10 or more), if you like with a digit, upper and lower case letters and a special character, plus the minimum length
  of user names (1 to 30 characters, default 3). The rules only apply to new passwords and user names, also for
  subjects. Existing ones stay valid, nobody is locked out. The app creates start passwords that fit the rules.
* **Second factor** (*My account*): In addition to the password, the login asks for a code from an authenticator app
  on the phone, for example Aegis, Google Authenticator or Microsoft Authenticator. It costs nothing and needs no
  internet. Every account can switch it on, and a role can require it. The setup gives eight recovery codes in case
  the phone is missing. If they are gone too, an administrator resets the second factor under *Administration →
  Accounts & roles*. If a code is rejected, the time on the phone or on the lab computer is usually wrong.
* **Signing in with the university account** (Shibboleth): For this, the IT department has to put a web server in
  front of the EEG Framework. Guide: [`university-login.md`](university-login.md).
* **Show and hide areas** (*Administration → Settings → Show and hide areas*): Hide what your lab does not use:
  stimuli & presentation, markers, EEG & biosignals (with devices, manufacturers, channels, frequency bands and
  biosignal types), pulse from the watch, questionnaire for at home, analysis builder or import data. Hidden areas are
  missing from the menu, the search and the tours for all accounts. Data and rights stay as they are, and a link to a
  hidden page keeps working. Switching an area on brings everything back.
* **Appearance for everybody** (*Administration → Settings*): the standard of the lab for messages, text size,
  density, animations and the ID column. It applies to the login page and to everything an account has not chosen
  itself under *Appearance & handling*.
* **Audit log** (*Administration → Log & e-mails*): logins, rights, deletions, exports, imports, settings, sessions
  assigned to another subject and changes to research data, also as CSV. *Research data changed* means: somebody
  changed an answer after the end of the session or the answer of another person, or somebody changed additional
  data, a note, the group or details of a subject, or replaced a recording. The entry names the question or the
  field, not the value. There you also set how long the app keeps entries.
* **Trash** (*Administration → Log & e-mails*): deleted and replaced recordings and deleted files of the media library lie
  in the folder `media\_trash` of the data folder, sorted by the day of the deletion. From there you fetch a file back by
  hand and upload it again. When it starts, the app empties what has been there for more than 90 days. You change the
  period under *Retention*, 0 means never. If the program was not in use for 30 days or more, the period starts anew for
  everything in the trash.
* **E-mails** (*Administration → Log & e-mails*): notifications about a new account, a released questionnaire or a
  password reset. By default every e-mail becomes a file in the folder `outbox` of the data folder. You enter a mail
  server in the file `.env` in the data folder. The template is `backend\.env.example` in the program folder.

![Roles: rights per area](images/en/roles.png)

<a id="8a-testzentrum"></a>

## 8a. Test centre

The *Test centre* is under *Administration*. At the top is the **system check**. It changes nothing and checks
program and version, database (for errors), state of the database, files (is a recording, a stimulus or a media file
missing, does a recording have another size than when it was uploaded?), data folder (writable?), free space (below 1 GB
a note, below 100 MB an error), backups (how old is the newest?), engine, Lab Streaming Layer and LabRecorder.
Green is fine, yellow is a note, red is an error. Every line says what to do. If *EEG & biosignals* is hidden, the
check leaves out LSL and LabRecorder.

The **test runs** below only exist in the project folder of developers, because they need Node.js, the test browser
and the test files. An installed program only has the system check. In the project folder the page shows the last
test runs with their result. **Open the test page** opens the test page in a new window with *Quick test* (1 to 2
minutes), *Everything* (10 to 15 minutes) and *Self-test*.

* The tests can only be started **at the computer the EEG Framework runs on**, not over the network.
* The app has to be closed for the *start probe* and for building the setup program. First open the test page, then
  close the app. The window of the tests stays open.
* Details: [`DEVELOPER.md`](DEVELOPER.md), section 5.

<a id="9-sicherung-und-wiederherstellung"></a>

## 9. Backup and restore

**In the app.** *Administration → Backups* shows all backups. There you create a new one (with or without media),
download one or delete those made by hand.

**Restoring.** Click *Restore …* at the backup, type its name and click *Restore at the next start*. Then close the
app and start it again. Until then you can cancel the restore. What was entered after the backup is then no longer in
the app, but the previous state is kept in the data folder. A backup marked *database only* holds no files: recordings
and media that were deleted or replaced since then do not come back with it. Everybody has to log in again, and the
page reports whether it worked. You need the level *Delete* in the area *Backups*. If the restore was interrupted, for
example by a power cut, the next start tidies up, and the page asks you to restore the backup once more. The app does
not accept a backup from a newer version. Update the program first.

**Reminder.** As soon as there is a study, the app reminds you of the backup. The practice study does not count. If there
is no backup yet, or the last one is older than seven days, everyone who may make backups sees the card *Time for a
backup* on the start page. If the automatic backup runs less often than every three days, the limit is twice its
interval (28 days for “every 14 days”). *Later* hides the card until the next login. It usually appears because the app
has not been restarted for a long time or because the automatic backup is switched off.

* **Automatic:** When it starts, the program backs up database, media and recordings into the folder `backups` of the
  data folder if the last automatic backup is older than set. The default is one backup a day. The newest 14 are kept,
  the app deletes older automatic ones. You set both on the page *Backups*.
* **By hand:** *Administration → Backups* → **Create backup**. The app never deletes these backups by itself.
* **Restoring without the app:** Close all windows of the app. In the program folder (`%LOCALAPPDATA%\Programs\EEG
  Framework`), `scripts\restore.bat` shows the backups and their folder. `scripts\restore.bat <name from the list>` in a command
  prompt restores one.
* **In the project folder** (developers): `scripts\backup.bat` and `scripts\restore.bat backups\<file>.zip`, see
  [`DEVELOPER.md`](DEVELOPER.md), section 7.
* **Before an update** the program backs up the database by itself (`eeg_backup_before_update_from_<version>_…zip`,
  without media, because an update does not change them). The app never deletes these backups.
* **Second place:** Copy backups regularly to another, encrypted drive.
* **Disk space:** The page *Backups* shows the size of all backups and the free space of the drive and warns you when
  it runs short. If there is not enough space for a backup plus a reserve of 500 MB, the app leaves out the automatic
  backup and starts all the same. While it starts, *Backup* then says “did not work”. Move old backups to another
  drive, reduce *Number to keep* or switch off *Include media and recordings*.

<a id="9a-nach-anderungen-die-tests"></a>

## 9a. After changes: the tests

This chapter is only for people who work on the program itself in the project folder. After every change, click **Open
the test page** under *Administration → Test centre*, tick **Quick test**, or **Everything** before you hand the
program on, and click *Start the chosen tests*. If a step turns red, the message names file, line and what to do. The
tests change no real data. More about it: [`TESTS.md`](TESTS.md) and [`DEVELOPER.md`](DEVELOPER.md).

<a id="9b-mehrere-laborrechner-mit-einem-server"></a>

## 9b. Several lab computers with one server

Normally every computer keeps its own data. If several lab computers should work with the same studies, subjects and
sessions, the data is on a **server** in the same network: on a separate laptop in the lab or on a server of the
university. The server runs the free database PostgreSQL and holds a shared folder for pictures, videos and
recordings. Devices, markers and LSL stay at each lab computer. The guide *Several lab computers with one server*
shows how to prepare the server (**?** → *Short guides*).

*Administration → Server & computers* shows what this computer works with and which computers are connected right now.
You can only change this at the computer itself, not from a tablet, and only with the level *Delete* in the area
*Server & computers*.

* **Connect:** Enter address, database, user, password and the shared folder and click **Check the connection**.
  The app says whether the server is empty or already holds data.
* **Move the data of this computer** (only to an empty server): Everything moves, including accounts, pictures and
  recordings. **Only connect:** The computer works with the data of the server. Its own data stays unchanged on the
  computer.
* **When it applies:** Confirm with *Carry out at the next start* and restart the program. Until then you can cancel
  the change. Before a move the program writes a backup, afterwards it counts every table. If something does not work,
  everything stays as it was, and the page names the reason.
* **Back to this computer:** The computer keeps its own data again, if you like with a copy of the data from the
  server.
* **Backups** contain the shared database. Every lab computer writes its own into its data folder. You can restore a
  backup on the server and on a single computer. On the server this concerns everyone: the program has to be closed on
  the other computers.
* **Updates:** All computers need the same version. A computer with an older version does not start, so that it does
  not damage the data. An update only changes the shared database once the program is closed on the other computers.
  Before that it makes a backup.
* **If the server fails for a short time:** The app says so at every input. A running presentation goes on. The app
  saves its markers and the pulse as soon as the server is back. If the presentation ends before that, the page shows
  that entries are missing. Then save the log by hand with “CSV”.
* **If the server is lost:** In the folder `backend` of the program (`%LOCALAPPDATA%\Programs\EEG Framework`) run
  `venv\Scripts\python.exe manage.py server_check --local`. The computer then starts with its own database again.
  Restore the last backup there under *Backups*, prepare the new server and move again.
* **Encryption:** The login to the server is always protected. The transferred data is only protected if the server
  has a certificate (*Connect encrypted only*). In a separate lab network, the network itself is enough protection. In
  the network of the university you should encrypt.

<a id="10-laborbetrieb-im-netzwerk"></a>

## 10. Lab operation in the network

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

**Subjects on their own phone.** In the lab network, *Sessions* offers **With a phone** under *Who fills in?*. *Create
invitation* shows a QR code and a code to type, also as a sheet to print. The invitation only opens the questionnaire
of this session, without an account and without a name. It is valid for 14 days (adjustable) and ends as soon as all
pages are filled in. *Withdraw* makes it invalid at once. If the subject is filling in a page at that moment, the answers
stay on it, and the phone says how to go on with a new invitation. In the list of sessions, *Subject fills in* opens the
invitation again. For many subjects at once: [chapter 5a](#5a-fragebogen-fur-zu-hause), *Links instead of files*.

**Self-registration by QR code.** For many people at once, for example a whole seminar, you do not have to create
anyone beforehand:

1. Open the study and click **Self-registration** and **Create link** in the tab *Subjects*. Choose the group (or
   *The team decides when accepting*) and the details you need, and paste the **Text of the consent** from your
   ethics application. The text is then fixed. For a new text you create a new link.
2. Show the QR code on the screen or print it as a sheet.
3. The person reads the text, gives consent and sends the registration. The phone then shows a large number.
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
also opens port 8002. Only invitations, self-registration and subject accounts work there. The team cannot log in
there, not even with the right password. In the router, open only this computer with port 8002 to the guest Wi-Fi.
Also enter the **Networks of the lab**, otherwise the guest Wi-Fi counts as the lab too.

<a id="11-meine-daten-probanden"></a>

## 11. My data (subjects)

Subjects with their own account see under *My data* their appointments, the questionnaires they may fill in themselves
(*Fill in*), their saved answers, the details in their profile and the additional data of the study team. For changes
or deletion they turn to the study team.

An account is not needed for this. With an invitation ([chapter 10](#10-laborbetrieb-im-netzwerk)) a subject fills
in exactly one questionnaire.

<a id="12-haufige-fragen"></a>

## 12. Frequent questions

| Question | Answer |
|---|---|
| A menu entry is missing. | Your role has no right for this area, or the area is hidden for everyone. Ask an administrator. |
| I changed a template, but the session shows the old version. | This is intended. Sessions that have started are frozen, new ones use the new version. |
| A tour is stuck. | It waits for your action (pulsing dot). *Skip step* goes on. If the button it points at is missing on the page, your role does not see it. |
| Can I break something in the practice study? | No. It is separate from all other studies. |
| At the start “A part is already running or a port is in use” appears. | An old window of the program is still open. Close all windows and start again. If that does not help, restart the computer. |
| “The server cannot be reached.” | The program window at the lab computer was closed, or the device is not in the same network. Start the program or check the network and try again. In a session, the answers are then still on the page. As soon as the server is back, tap *Continue* again. |
| “An unexpected error occurred in the app.” | Reload the page (F5). If it happens again, the line “Browser error” in the file `backend.log` (folder `logs`) names page and error. |
| I would rather work in my browser (e.g. Firefox). | In the program folder (`%LOCALAPPDATA%\Programs\EEG Framework`) double-click `tools\launch.bat`. A black window starts everything and opens the app in your browser. |
| In the window of the EEG Framework I have to log in again. | This happens only once. The window has its own browser profile and does not know the login from your browser. |
| My phone with the authenticator app is gone. | Log in with a recovery code and choose **Set up a new phone** under *My account*. Without codes an administrator resets the second factor under *Administration → Accounts & roles*. |
| I forgot my password. | An administrator sets a new one under *Administration → Accounts & roles*. If no administrator can get into the program any more, a command on the lab computer helps: [`INSTALLATION.md`](INSTALLATION.md#when-something-does-not-work). |
| “Your role may only log in from the lab.” | The role is limited to the lab network or the computer itself, or the network is missing under *Administration → Settings → Access in the lab network*. |
| At the start it says “This data was last used by version …”. | An **older** version was installed over a newer one on this computer. Install the version named or a newer one. Nothing was changed in the data. |
| Where is my data? | In the data folder: Start menu → *Open the data folder* ([chapter 1](#1-erste-schritte)). |
| I uninstalled the EEG Framework. Is the data gone? | Only if you ticked “Also delete all local data” while removing and confirmed the second question. Otherwise the data folder is still there, and a new installation finds everything again. |
| The subject made a typing mistake. | Under *Sessions* choose *View or change answers* in the menu **⋯** of the row. You change many answers at once with an import in which you choose overwriting under *Existing values*. You need the right *Sessions: Edit*. |
| A session ran under the wrong identifier. | Under *Sessions* choose *Assign to another subject* in the menu **⋯** of the row and look for the person who was really there. If they do not have this appointment yet, the session moves to them. If they do, the two swap their sessions, which fits two subjects who were mixed up. Everything in the session goes along: answers, additional data of the session, recordings, pulse, markers, devices, notes and state. Name, details of the person, group and other appointments stay. Another group only works if it has the same appointment, otherwise the dialog says what is missing. If it was a mistake, assign it back the same way. You need the right *Sessions: Edit*, and the log says who assigned what and when. |
| What does not change by itself when a session is assigned? | The name of the recording file still holds the old identifier. Report, export and BIDS name the right one. Make exports and results of the analysis builder that you saved before again. If a recording is still in the folder of LabRecorder, choose its session yourself when importing. Invitations and files for at home from before are no longer valid, make new ones if needed. If the session is open somewhere right now, the app asks there before the next answer whether the right person is filling it in. |
| The app is in the wrong language. | Change it at the top right with *Deutsch* or *English*, also on the login page. Your account remembers it. The start window and new accounts begin in the language chosen during the installation. To change it, run the setup file once more. |

<a id="glossar"></a>

## Glossary

In the app, **?** → *Short guides* → *Keyboard shortcuts* → *Terms explained* opens this chapter beside the page.

| Term | Meaning |
|---|---|
| Add-on | your own component in an HTML file, e.g. a reaction time task |
| Additional data | the filled-in additional forms of an entry, e.g. the handedness of a subject |
| Additional form | form with further details about an entry, e.g. “handedness” for a subject. Which entries get one is set under *Questionnaires → Additional forms* |
| Analysis builder | page on which you put analyses together from blocks, with a preview under every step |
| Answer file | the file a questionnaire for at home produces at the end (`Antwort_….json`). The subject sends it back by e-mail |
| Appointment | the sequence of pages a subject goes through in one sitting, e.g. “preliminary talk” or “measurement A” |
| Backup | copy of all data as a ZIP file, to restore everything after a mistake |
| BIDS | common folder structure for data from brain research, the export can create it |
| Biosignal type | what is measured besides the EEG, e.g. heart rate in beats per minute |
| Category | label for sorting entries, e.g. “Pilot”. Every kind of entry has its own list |
| Component | one element of a page: a text, a questionnaire, a document with reading confirmation, the device setup … |
| CSV | simple table file that Excel, SPSS, JASP, R and Python read |
| Device model | a type of device, e.g. the Unicorn, with its channels and default settings |
| Download folder | the folder in which the browser puts downloaded files, usually “Downloads” |
| EEG channel | one electrode position on the head, e.g. Cz. A device measures several channels at once |
| Engine | small helper program on the lab computer. It starts with the app, sends markers and provides LSL |
| Export | save the answers of many sessions as one file (Excel, CSV or ZIP), e.g. for Excel, SPSS or R |
| Form | list of questions in a fixed order. As the component “questionnaire” it appears in a session |
| Frequency band | range of brain waves, e.g. alpha with 8 to 13 Hz |
| Group | subjects with the same appointments in a fixed order, e.g. “control” and “intervention” |
| Identifier | the short code of a subject, e.g. `P-001`. Exports contain only the identifier, never the name |
| Lab lists | what applies to all studies: locations, devices, channels, frequency bands, biosignal types and categories |
| LabRecorder | free program that records EEG, markers and smartwatch together in one XDF file |
| Learning path | the hands-on tours (**?** → *Tours*). *Clean up the learning path* there removes their entries (“Learning path …”) |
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
| Required form | additional form that every entry of a kind should have, e.g. every subject. This is set for a category of forms |
| Role | decides what an account may do, e.g. “Experimenter” |
| Session | one subject going through an appointment, from the start through all pages to the end |
| Signpost | card on the start page: the steps of a study with their state and the next step |
| Stimulus | a picture, sound, video or task that is shown to the subject |
| Study | your research project in the app: groups, appointments, subjects, devices |
| Study role | rights for one study only, e.g. “experimenter only in study A” |
| Subject | the person who takes part in the study |
| Subject mode | locked window in which the subject sees only their session. It can only be left with the PIN or the password |
| Template | ready-made content to add: questionnaire, text, set of markers, task or whole experiment (**From a template …** on the page concerned, experiments under *Appointments*) |
| Tour | guided explanation in the app (**?**) that points at the real buttons |
| Trigger | another name for marker (see there) |
