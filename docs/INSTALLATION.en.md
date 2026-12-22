# Installing the EEG Framework

This guide is for everybody who wants to **use** the EEG Framework. No programming knowledge, no Python and no
Node.js are needed. Who works on the program itself reads [`DEVELOPER.md`](DEVELOPER.md).
Deutsche Fassung: [`INSTALLATION.md`](INSTALLATION.md).

## What you need

* a computer with **Windows 10 or 11** (64 bit),
* one of the two setup files. Both install the same program:
  * **`EEG-Framework-Installer.exe`** (small): downloads the program during the installation and checks it. The
    computer needs the **internet** for that. Direct:
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe>
  * **`EEG-Framework-Offline-Installer.exe`** (about 50 MB): contains everything, e.g. for a USB stick. Direct:
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe>

  All files: <https://github.com/JulianVulpius/eeg-framework/releases/latest>
* **Microsoft Edge** or Google Chrome. Edge is on every Windows computer.

The installation needs **no** administrator rights. It applies to the Windows account it is run with.

## Installing

1. Download the setup file. If the browser warns that the file is not commonly downloaded: in **Edge** click the
   three dots **…** in the download list, then *Keep*, *Show more* and *Keep anyway*; in **Chrome** choose *Keep*. The
   warning has the same reason as the note in step 3.
2. Double-click the setup file.
3. If Windows shows a blue note **“Windows protected your PC”**: click *More info* and then *Run anyway*. The note appears because the setup file carries no bought digital
   signature. Take the file only from the page of the project or from a person you trust.
4. **Choose the language:** Deutsch or English. The choice applies to the setup **and** to the program: start page, login, manual and new accounts begin in this language. Every account can change its own language later
   (language button at the top right of the program, *Deutsch* / *English*).
5. Go through the pages with **Next**, then **Install**. This takes about a minute. On the page *Select
   additional tasks* the box *Also install LabRecorder for LSL recordings* is ticked (when the setup file contains
   it): LabRecorder is free software (MIT licence) and only needed for recordings with LSL. The EEG Framework then starts it itself.
6. On the last page *Launch EEG Framework* is ticked: **Finish** opens the program.

After that the start menu has the entry **EEG Framework** and, if chosen, a symbol on the desktop.

## The first start

The EEG Framework opens in a window of its own. At the first start it sets up its database; the start page
shows the steps, and this takes a few seconds longer than later. Then *Create the first administrator* appears:
choose a name and a password. This is your account. How to go on the program shows itself: the welcome window,
the tours and the manual (**?** at the top right or the key **F1**).

**Closing the window ends the EEG Framework.**

The start menu has a folder *EEG Framework* with five entries:

| Entry | What for |
|---|---|
| **EEG Framework** | the normal start: this computer only, nothing can be reached in the network |
| **EEG Framework in the lab network (for tablets)** | when subjects are to work on tablets in the same network; the program opens in its own window, at the top it says **Lab network**. A click shows the address and a QR code for the tablets |
| **Open the data folder** | shows where database, media and backups lie |
| **Create a help package** | when something does not work: one file with logs for support (see below) |
| **Uninstall EEG Framework** | removes the program; the data only when you tick it explicitly |

**Which version do I have?** In the program: **?** at the top right, at the very bottom of the help menu.

## Where is my data?

Program and data are separate:

| What | Where |
|---|---|
| Program | `%LOCALAPPDATA%\Programs\EEG Framework` |
| **Data**: database, media, recordings, backups, logs | `%LOCALAPPDATA%\EEG Framework\Daten` |

The data folder is opened by the entry **Open the data folder** in the start menu. `%LOCALAPPDATA%` is a folder
of your Windows account (usually `C:\Users\<name>\AppData\Local`); it is not synchronised with OneDrive. That is how it should be for research data.

**Backing up:** the EEG Framework makes backups by itself at the start (folder `backups` in the data folder; to
be set under *Administration → Backups*). For a backup outside the computer copy the whole data folder to
another drive while the EEG Framework is **closed**.

**Backing up and restoring in the app:** *Administration → Backups* lists all backups, makes a new one
(*Create backup*), downloads them and **orders** a restore: you type the name of the backup, close the EEG Framework and
start it again. The start restores the backup before the app opens. The previous state is kept as a copy in the
data folder (manual, chapter 9).

**Restoring without the app:** close the EEG Framework. Double-click `restore.bat` in the program folder: it shows the backups. Then, in a command prompt in the program folder, `restore.bat <name from the list>`.

## Installing a new version (update)

Close the EEG Framework and run the new setup file, as for the first installation. The setup replaces the
program; **the data stays as it is**.

At the first start of the new version this happens by itself:

1. **Backup before the update.** Before anything is changed in the database, the program makes a copy of it:
   `eeg_backup_vor_update_von_<old version>_<date>.zip` in the data folder under `backups`. This backup is never
   deleted automatically. If it fails (e.g. no space), the program does not start and changes nothing.
2. Then it brings the database up to date.

If the EEG Framework is still running, the setup says so and waits until it is closed.

**Never install an older version over a newer one.** Should it happen all the same, the older program does not
start: it reports “This data was last used by version …” and changes nothing. Install the version named (or a
newer one), then it goes on.

**Data folders from the development before version 1.0** cannot be taken over. The start then reports “This
database comes from a development version before 1.0” and changes nothing. Remedy: rename the folder `Daten`; the
program then begins with an empty data folder.

## Uninstalling

*Windows Settings → Apps → Installed apps → EEG Framework → Uninstall* (or the entry in the start menu). What is
removed is **the program** (and the remembered login of the window).

A window then asks what should happen to the data:

- **Tick nothing, *Next*:** the data stays. At the end a note names the folder, and a new installation finds
  everything again.
- **Tick *Also delete all local data*:** after a second question the whole data folder is deleted, **the backups
  in it too**. This cannot be undone. Copy a backup that you want to keep out of the folder first.

Data on a shared server is never deleted. If an IT department rolls out the removal without windows
(`/VERYSILENT`), the data always stays.

## Moving to another computer

1. On the old computer close the EEG Framework and copy the data folder (e.g. to a USB stick).
2. On the new computer install the EEG Framework, start it once and close it again.
3. Copy the content of the copied data folder into the data folder of the new computer (replace existing files)
   and start the EEG Framework.

## When something does not work

**First: the help package.** Start menu → *Create a help package*. It puts the file
`EEG-Framework-Hilfepaket_<date>.zip` on the desktop and shows it. Inside: version, folders, the state of the
database **in numbers** and the logs of the last starts. **Not** inside: the database, answers, media,
recordings, passwords, settings; e-mail addresses are removed from the logs. Logs can name accounts and
identifiers of subjects. So have a look inside once (`README.txt`, in an installation in German
`LIESMICH.txt`), then send the file to the person who looks after the EEG Framework. This
also works when the program itself no longer starts. While the program runs, the same package is in it too:
*Administration → Test centre → Help and practice* or *Download the help package* in the help menu (**?**) (with the right *Settings: View*).

| What happens | What helps |
|---|---|
| At the start it says “This data was last used by version …”. | An older version is installed than the one the data was last used with. Install the version named or a newer one. Nothing was changed in the data. |
| At the start “Backup before the update” fails. | Usually space is missing on the drive. Make space and start again – as long as the backup does not succeed, the database is not touched. |
| Windows shows “Windows protected your PC” and “Unknown publisher”. | *More info* → *Run anyway* (see above). The notice comes because the setup file is not signed; a certificate for that costs money. |
| A virus scanner holds the setup file back. | The file is new and unknown. Ask your IT support to release it, or hand the file over directly (USB stick) instead of by download. |
| The setup says the EEG Framework is still running. | Close the window of the EEG Framework, choose *OK* in the setup. |
| The program begins in the wrong language. | For the moment: the language button at the top right (*Deutsch* / *English*), also on the login page. For good: run the setup file once more and choose the other language on the first page – the data stays, the entries in the start menu change their language too. After the login the language of the account applies. |
| After the start the start page stops with an error message. | The message names the step and a log file in the data folder (`logs`). Close the window, start once more; if it stays, pass the message and the file on to support. |
| “A part is already running or a port is in use.” | Another program uses port 8000 or 8001, or an old window is still open. Close old windows; otherwise restart the computer. |
| A black window and the normal browser open instead of the window of its own. | Edge and Chrome are missing on the computer. The program works all the same – it runs in the black window, the browser shows the app. |
| Windows reports “MSVCP140.dll was not found”, or *Devices & recording* shows that LSL cannot be loaded. | The computer lacks the runtime “Microsoft Visual C++ Redistributable” (almost every Windows computer has it because many programs bring it). It is free from Microsoft: `https://aka.ms/vs/17/release/vc_redist.x64.exe` – installing it needs administrator rights, so ask your IT support. Everything except LSL works without it. |
| I record with LabRecorder (LSL). | With the tick in the setup LabRecorder is included: click **Start LabRecorder** in the presentation or under *Devices & recording* – the app starts it with the remote control on. Without the tick: unzip LabRecorder (free, MIT licence) into `tools\LabRecorder` of the program folder or enter its path under *Devices & recording → settings*. The recordings lie in the data folder under `lsl_recordings`. |
| Tablets in the lab are to take part (lab network). | Start menu → *EEG Framework in the lab network (for tablets)*. The first time the Windows firewall asks – allow it for *Private networks*. More in the manual, chapter 10. |

## For support: building the setup file

The setup files are built by `installer_bauen.bat` in the project folder, or by the workflow on GitHub after a tag
`v<version>`. The steps are in [`DEVELOPER.md`](DEVELOPER.md), section 6.
