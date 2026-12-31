# EEG Framework

A free program for lab studies with questionnaires, pictures, sounds, EEG and pulse. You plan the study, run the
sessions, record the data and analyse it, all in one program.

It is made for students and lab staff. You need no programming skills, no administrator rights, no server and no
subscription. It runs on a computer with Windows 10 or 11, in English and German. If you like, several lab computers can
share their data. The EEG Framework is free software under the [AGPL](LICENSE).

Deutsche Fassung: [README.de.md](README.de.md)

![The start page shows what is done and what comes next](docs/images/en/start-page.png)

## Download

**[Download EEG-Framework-Installer.exe](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(about 2 MB, for computers with internet)

If the lab computer has no internet, take the
[offline version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(about 50 MB, contains everything).

The other files and folders on this project page are the source code. You do not need them to use the program.

## What the program can do

- **Build a study:** groups, appointments and pages with texts, questionnaires and tasks. Two complete experiments and
  eight ready-made tasks are included.
- **Run a session:** The program leads the experimenter and the subject through the appointment page by page and saves
  the answers at every change of page.
- **Involve subjects:** They answer in the lab, on their own phone or at home. With a QR code a whole group can
  register for a study.
- **Measure:** EEG with the g.tec Unicorn and pulse with a smartwatch, if you like together in one file on the same
  time axis. Markers record when a stimulus began. Other EEG devices only work if they send over LSL (Lab Streaming
  Layer).
- **Analyse and export:** reports per session, an analysis builder for statistics and charts, add-ons for everything
  else, export for Excel, JASP, SPSS and R.
- **Protect data:** There is no cloud, the data stays on your computer or your server. Roles decide who sees what. An
  audit log records exports, deletions and changes to research data, and backups run by themselves.

In more detail, with pictures and the limits: [What the program can do](docs/FEATURES.md).

## Install in six steps

This takes about 5 minutes.

1. **Download.** Click the link above. If the browser warns you that the file is not commonly downloaded, click **…** in
   the download list of Edge, then *Keep*, *Show more* and *Keep anyway*. In Chrome choose *Keep* (the button is named
   slightly differently from version to version).
2. **Start.** Double-click **EEG-Framework-Installer** in the folder *Downloads* (blue icon with a pulse line).
3. **Windows notice.** If “Windows protected your PC” appears, click *More info* and then *Run anyway*. Both warnings
   appear because the program is new and has no paid digital signature.
4. **Install.** Choose the language, click *Next* until the button *Install* appears, and then click it. This takes about
   a minute, longer with slow internet. *Finish* starts the program.
5. **First account.** Enter a name and a password (at least 8 characters, not only digits) and click **Create
   administrator**. This account may do everything. You create further accounts later in the program.
6. **Learning path.** The welcome window offers the learning path. Step by step you build a small study and run its first
   session. This takes about 40 minutes, and you can stop at any time. *Later* skips it.

From now on you start the program from the Start menu with **EEG Framework**. When you close the window, it ends. Your
data stays saved. Updating, moving to another computer and uninstalling:
[installation in detail](docs/INSTALLATION.md).

## Help

In the program, **F1** opens the matching chapter of the manual beside the page. Under **?** at the top right you find
tours and short guides. You can also read everything here:

- [Short guides](docs/guides/), each one or two pages long
- [Manual](docs/MANUAL.md)
- [Data protection](docs/privacy.md): which data the program stores, where it is and who sees it

If something does not work, the table in the
[installation guide](docs/INSTALLATION.md#when-something-does-not-work) usually helps. Otherwise choose **Create a help
package** in the Start menu and send the file that appears on the desktop to the person who looks after the program. It
contains no answers and no passwords, but it can name identifiers of subjects.

You can also report bugs and ask questions under [Issues](https://github.com/JulianVulpius/eeg-framework/issues). You need
a free GitHub account for that. The page is public: write nothing about subjects there and do not attach a help package.

## What is where?

| Folder or file | Content |
| --- | --- |
| [`docs/`](docs/) | manual, installation guide, short guides, pictures, documents for developers |
| [`frontend/`](frontend/) | the user interface: everything you see in the window of the program |
| [`backend/`](backend/) | stores the data, checks rights, makes reports and exports |
| [`engine/`](engine/) | the measurement: EEG, watch, markers, LSL and LabRecorder |
| [`tools/`](tools/) | helper programs: start, setup, tests, building the setup files |
| [`scripts/`](scripts/), `*.bat` | start files for developers, explained in the [developer guide](docs/DEVELOPER.md) |

## For developers

[`EEG-Framework-Dev-Installer.exe`](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Dev-Installer.exe)
installs Git, Python and Node.js if they are missing, downloads this repository and sets it up. By hand it works like
this:

```bat
git clone https://github.com/JulianVulpius/eeg-framework.git
cd eeg-framework
setup.bat
```

The [developer guide](docs/DEVELOPER.md) then helps with setup, start, tests, release and project rules. The
[overview](docs/README.md#for-developers) lists all other documents.

## Licence

Copyright (C) 2026 Julian Vulpius

The EEG Framework is free software under the [GNU Affero General Public License 3.0 or later](LICENSE). You may use it,
pass it on and change it. If you pass on a changed version or offer it to others over a network, the same licence applies
to it. There is no warranty. The software it uses keeps its own licences: [third-party notices](THIRD-PARTY-NOTICES.md).

## Citation

If you use the EEG Framework in research, please cite it. GitHub also shows the reference under *Cite this repository*
(from [CITATION.cff](CITATION.cff)):

> Vulpius, J. (2026). *EEG Framework* (Version 1.1.0) [Computer software]. https://github.com/JulianVulpius/eeg-framework
