# EEG Framework

A free program for studies with EEG and other biosignals. You plan a study, run its sessions, record and analyse the
data, all in one program.

It runs on a Windows computer in your lab. You need no programming skills, no administrator rights, no server and no
subscription. If you like, several lab computers can share their data. The program is available in German and English.

Deutsche Fassung: [README.de.md](README.de.md)

![The start page shows what is done and what comes next](docs/bilder/en/startseite.png)

## Download

**[Download EEG-Framework-Installer.exe](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(about 2 MB, for computers with internet)

No internet on the lab computer? Take the
[offline version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(about 50 MB, everything inside, e.g. for a USB stick).

You need Windows 10 or 11 and about 5 minutes. The other files and folders on this project page are the source
code. You do not need them to use the program.

## Install in six steps

1. **Download.** Click the link above. The file lands in the folder *Downloads*. Your browser may warn you that the
   file is not commonly downloaded. The reason is that the program is new and has no paid signature. In Edge, click
   the three dots **…** in the download list, then *Keep*, *Show more*, *Keep anyway*. In Chrome, keep the file in
   the download list (the button is named differently from version to version).
2. **Start.** Double-click **EEG-Framework-Installer** in the folder *Downloads* (blue icon with a pulse line).
3. **Windows notice.** If "Windows protected your PC" appears, click *More info*, then *Run anyway*. The reason is
   the same missing signature.
4. **Install.** Choose the language (Deutsch or English), click *Next* until *Install*, then *Finish*. The
   installer downloads the program and checks it. This takes about a minute, longer with slow internet. Then the
   program starts.
5. **First account.** Enter a name and a password (at least 8 characters, not only digits) and click **Create
   administrator**. This account may do everything. You create further accounts later in the program.
6. **Learning path.** The welcome window offers the learning path. Step by step you build a small study and run its
   first session. It takes about 40 minutes, and you can stop at any point. *Later* skips it.

From now on you start the program from the Start menu: **EEG Framework**. When you close the window, the program ends.
Your data stays saved.

## Help inside the program

| You want to | Do this |
| --- | --- |
| build a first study step by step | **?** at the top right, then the entry under *Next up* |
| read a short guide | **?** → *Short guides* |
| know what the current page can do | press **F1**, the matching chapter of the manual opens beside the page |
| take a short tour of the current page | **?** → *Explain this page* |

To read outside the program: [what the program can do](docs/FEATURES.md), [short guides](docs/anleitungen/),
[manual](docs/MANUAL.md), [installation in detail](docs/INSTALLATION.en.md).

## What the program can do

- **Build a study:** groups, appointments and pages with texts, questionnaires and tasks. Two complete experiments
  and eight tasks are included.
- **Run a session:** the program leads the experimenter and the subject through the appointment page by page. It
  saves at every step.
- **Involve subjects:** they answer in the lab, on their own phone or at home. With a QR code a whole group can
  register for a study.
- **Record:** EEG from the g.tec Unicorn and the pulse of a smartwatch, both on the same time axis. Markers note when a
  stimulus began.
- **Analyse and export:** reports per session, an analysis builder for statistics and charts, add-ons for everything
  else, export for Excel, JASP, SPSS and R.
- **Protect data:** roles decide who sees what, every change is logged, and backups run by themselves.

With pictures: [what the program can do](docs/FEATURES.md).

## When something does not work

| Problem | Solution |
| --- | --- |
| The browser or Windows warns about the file | See steps 1 and 3 above. |
| The virus protection holds the file back | Pass the file on by USB stick, or ask your IT to release it. |
| "A part is already running or a port is in use" | Close old windows of the program. If that does not help, restart the computer. |
| The start page stops with an error message | Close the window and start again. |
| The program is in the wrong language | Click *Deutsch* or *English* at the top right. |
| It still does not work | Start menu → **Create a help package**. Send the file that appears on the desktop to the person who looks after the program. It contains no answers and no passwords, but it may mention identifiers of subjects. |

You can report a bug or ask a question under [Issues](https://github.com/JulianVulpius/eeg-framework/issues). You need
a free GitHub account for that.

## What is where

| Folder or file | Content |
| --- | --- |
| [`docs/`](docs/) | manual, installation guide, short guides, pictures, documents for developers |
| [`docs/ai/`](docs/ai/) | detailed reference of all modules and tables, meant as context for AI assistants |
| [`frontend/`](frontend/) | the user interface: everything you see in the window of the program |
| [`backend/`](backend/) | stores the data, checks rights, makes reports and exports |
| [`engine/`](engine/) | measuring: EEG, watch, markers, LSL and LabRecorder |
| [`tools/`](tools/) | helper programs: start, setup, tests, building the setup files |
| `*.bat` | start files for developers, explained in the [developer guide](docs/DEVELOPER.md) |
| [`AGENTS.md`](AGENTS.md) | the rules of the project for AI assistants that work on the code |
| [`LICENSE`](LICENSE), [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) | the licence of the program and of the software it uses |
| [`CITATION.cff`](CITATION.cff), [`VERSION`](VERSION) | how to cite the program, the version number |

## For developers

[`EEG-Framework-Dev-Installer.exe`](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Dev-Installer.exe)
installs Git, Python and Node.js where missing, fetches this repository and sets it up. By hand:

```bat
git clone https://github.com/JulianVulpius/eeg-framework.git
cd eeg-framework
setup.bat
```

- [Developer guide](docs/DEVELOPER.md): setup, start, tests, release, project rules.
- [Design notes](docs/ENTWICKLUNG.md): how the program is built and why.
- [Tests](docs/TESTS.md) (German): what each suite checks and what to do when one fails.
- [Add-ons](docs/addons.md) and [data protection](docs/datenschutz.md) (German).
- [Reference for AI assistants](docs/ai/README.md): every module and table in detail. The code itself carries no
  comments, so the reasons are there.

## License

Copyright (C) 2026 Julian Vulpius

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General
Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any
later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; see the
[license](LICENSE) for details. The software it uses keeps its own licenses: [third-party notices](THIRD-PARTY-NOTICES.md).

## Citation

If you use the EEG Framework in research, please cite it. GitHub's *Cite this repository* uses
[CITATION.cff](CITATION.cff):

> Vulpius, J. (2026). *EEG Framework* (Version 1.0.0) [Computer software]. https://github.com/JulianVulpius/eeg-framework
