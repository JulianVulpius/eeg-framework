# First installation – short guide

## What you need

- Windows 10 or 11 and about 5 minutes. No administrator rights are needed; the program costs nothing.
- **`EEG-Framework-Installer.exe`** (blue icon with a pulse line), direct: https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe – all files: https://github.com/JulianVulpius/eeg-framework/releases/latest. It downloads the program during the installation, so the computer needs the internet.
- Without internet: **`EEG-Framework-Offline-Installer.exe`** (about 50 MB, everything inside).

## Installing

1. Download the setup file. If the browser warns that it is not commonly downloaded: in Edge **…** in the download list → **Keep** → **Show more** → **Keep anyway**, in Chrome **Keep**.
2. Double-click the setup file.
3. If Windows shows "Windows protected your PC": **More info**, then **Run anyway**. Both messages appear because the file is not signed with a paid certificate.
4. **Choose the language** (Deutsch or English).
5. **Next** until **Install** (about a minute), then **Finish**. The program starts.

Later it starts from the Start menu: **EEG Framework**. The setup also installs LabRecorder for recordings over LSL (the box is already ticked).

## First start

1. The program sets itself up (a few seconds).
2. **"Create the first administrator":** enter a name and a password (at least 8 characters, not only digits), then **Create administrator**. This account may do everything.
3. The **welcome window** offers the **learning path**: you build a small study yourself, about 40 minutes, to be interrupted at any time. *Later* skips it; continue through the **?** at the top right.

Help is under the **?** at the top right or **F1**. Closing the window ends the program; the data stays saved.

## Starting from scratch (for testing)

Only when the program has been installed before and you want to see the first start again. The old data is put aside, not deleted.

1. **Close the EEG Framework.**
2. **Remove the program:** Windows key, type `Uninstall EEG Framework`, Enter, confirm with **Yes**. At the question about the data tick nothing, *Next*, then **OK**. Or through *Settings → Apps → Installed apps → EEG Framework → … → Uninstall*.
3. **Put the old data aside:** Windows key + **R**, `%LOCALAPPDATA%\EEG Framework`, Enter. Click the folder **Daten**, **F2**, `Daten_alt`, Enter.
4. **Install** as above. The first start creates an empty data folder; then come the administrator, the welcome window and the tours, as for a newcomer. The version is shown under the **?** at the top right, at the very bottom.

**Back to the old state:** close the program, delete the new folder `Daten`, rename `Daten_alt` to `Daten`.

## When something does not work

| Problem | Solution |
| --- | --- |
| The virus protection holds the file back | Pass the file on by USB stick or ask IT to release it. |
| "A part is already running or a port is in use" | Close old windows of the program. If that does not help: restart the computer. |
| The start page stops with an error message | Close the window and start once more. |
| The program is in the wrong language | Click *Deutsch* / *English* at the top right. |
| It still does not work | Start menu → **Create a help package**. Send the file on the desktop to your support. It contains no research data and no passwords. |

In detail: the installation guide on the page of the project, https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.en.md
