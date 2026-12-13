# EEG Framework

A free program for studies with EEG and other biosignals: build the study, run the sessions, record, analyse. It
runs on one Windows computer in the lab, without a server, administrator rights or a subscription. The program
speaks German and English.

Deutsche Fassung: [README.de.md](README.de.md)

![The start page shows what is done and what comes next](docs/bilder/en/startseite.png)

## Download

**[Download EEG-Framework-Installer.exe](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)**
(about 2 MB, for computers with internet)

No internet on the lab computer? Take the
[offline version](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe)
(about 50 MB, everything inside, e.g. for a USB stick).

You need Windows 10 or 11 and about 5 minutes. The files and folders above this text are the source code of the
program. To use the program you need none of them.

## Install in six steps

1. **Download.** Click the link above. The file lands in the folder *Downloads*. The browser may warn that the
   file is not commonly downloaded, because the program is new and carries no paid signature. In Edge: click the
   three dots **…** in the download list, then *Keep*, *Show more*, *Keep anyway*. In Chrome: keep the file in
   the download list (the button is named differently from version to version).
2. **Start.** In the folder *Downloads* double-click **EEG-Framework-Installer** (blue icon with a pulse line).
3. **Windows notice.** If "Windows protected your PC" appears: click *More info*, then *Run anyway*. The reason
   is the same missing signature.
4. **Install.** Choose the language (Deutsch or English), click *Next* until *Install*, then *Finish*. The
   installation downloads the program and checks it. This takes about a minute, longer with slow internet. Then
   the program starts.
5. **First account.** Enter a name and a password (at least 8 characters, not only digits) and click **Create
   administrator**. This account may do everything. Further accounts are created later in the program.
6. **Learning path.** The welcome window offers the learning path: you build a small practice study with the real
   buttons, in about 45 minutes, and can stop at any point. *Later* skips it.

From now on the program starts from the Start menu: **EEG Framework**. Closing the window ends the program. Your
data stays saved.

## Help inside the program

| You want to | Do this |
| --- | --- |
| build a first study step by step | **?** at the top right, then the entry under *Next up* |
| read a short guide | **?** → *Short guides* |
| know what the current page can do | press **F1**: the matching chapter of the manual opens beside the page |
| take a short tour of the current page | **?** → *Explain this page* |

To read outside the program: [what the program can do](docs/FEATURES.md), [short guides](docs/anleitungen/),
[manual](docs/MANUAL.md), [installation in detail](docs/INSTALLATION.en.md).

## What the program can do

- **Build a study:** groups, appointments, pages with texts, questionnaires and tasks. Two complete experiments
  and eight tasks are included.
- **Run a session:** the program leads experimenter and subject through the appointment page by page and saves at
  every step.
- **Record:** EEG from the g.tec Unicorn and pulse from a smartwatch, with markers on the same time axis.
- **Analyse and export:** reports per session, an analysis builder for statistics and charts, export for Excel,
  JASP, SPSS and R.
- **Protect data:** roles decide who sees what, every change is logged, backups run by themselves.

With pictures: [what the program can do](docs/FEATURES.md).

## When something does not work

| Problem | Solution |
| --- | --- |
| The browser or Windows warns about the file | See steps 1 and 3 above. |
| The virus protection holds the file back | Pass the file on by USB stick, or ask your IT to release it. |
| "A part is already running or a port is in use" | Close old windows of the program. If that does not help, restart the computer. |
| The start page stops with an error message | Close the window and start again. |
| The program is in the wrong language | Click *Deutsch* / *English* at the top right. |
| It still does not work | Start menu → **Create help package**. Send the file from the desktop to your support. It contains no research data and no passwords. |

Report a bug or ask a question under [Issues](https://github.com/JulianVulpius/eeg-framework/issues) (needs a free
GitHub account).

## What is where

| Folder or file | Content |
| --- | --- |
| [`docs/`](docs/) | manual, installation guide, short guides, pictures, documents for developers |
| [`frontend/`](frontend/) | the user interface: everything you see in the window of the program |
| [`backend/`](backend/) | stores the data, checks rights, makes reports and exports |
| [`engine/`](engine/) | measuring: EEG, watch, markers, LSL and LabRecorder |
| [`tools/`](tools/) | helper programs: start, setup, tests, building the setup files |
| `*.bat` | start files for developers, explained in the [developer guide](docs/DEVELOPER.md) |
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
- [Design notes](docs/ENTWICKLUNG.md): why each part is built the way it is. The code itself carries no comments.
- [Tests](docs/TESTS.md) (German): what each suite checks and what to do when one fails.
- [Data model](docs/datamodel.md), [add-ons](docs/addons.md), [data protection](docs/datenschutz.md) (German).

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
