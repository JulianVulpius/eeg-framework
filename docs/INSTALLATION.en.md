# Installing the EEG Framework

This guide is for everybody who wants to **use** the EEG Framework. You need no programming knowledge. If you work on the
program itself, read [`DEVELOPER.md`](DEVELOPER.md). Deutsche Fassung: [`INSTALLATION.md`](INSTALLATION.md).

The short version on one page: [First installation](anleitungen/erste-installation.en.md).

## What you need

* a computer with **Windows 10 or 11** (64 bit),
* **Microsoft Edge** or Google Chrome. Edge is on every Windows computer.
* one of the two setup files. Both install the same program:
  * **`EEG-Framework-Installer.exe`** is small and downloads the program during the installation. The computer needs the
    **internet** for that.
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe>
  * **`EEG-Framework-Offline-Installer.exe`** contains everything (about 50 MB), e.g. for a USB stick.
    <https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Offline-Installer.exe>

  All files: <https://github.com/JulianVulpius/eeg-framework/releases/latest>

You need **no** administrator rights. The program is only installed for the Windows account you are logged in with.

## Installing

1. Download the setup file. Your browser may warn you that the file is not commonly downloaded. Then click the three dots
   **…** in the download list in **Edge**, then *Keep*, *Show more* and *Keep anyway*. In **Chrome** choose *Keep*.
2. Double-click the setup file.
3. If Windows shows the blue notice **“Windows protected your PC”**, click *More info* and then *Run anyway*. This notice
   and the warning of the browser have the same reason: the setup file has no paid digital signature. So take the file
   only from the page of the project or from a person you trust.
4. **Choose the language:** Deutsch or English. It applies to the setup **and** to the program, so to the start page, the
   login, the manual and new accounts. In the program every account can change its own language at the top right with
   *Deutsch* or *English*.
5. Go through the pages with **Next** and click **Install**. This takes about a minute. On the page *Additional tasks*,
   *Also install LabRecorder for LSL recordings* is already ticked. LabRecorder is free software (MIT licence). You need it
   only for recordings with LSL, and the EEG Framework then starts it by itself.
6. On the last page *Start EEG Framework* is ticked. **Finish** opens the program.

After that the Start menu has the entry **EEG Framework** and, if you like, there is a symbol on the desktop.

## The first start

The EEG Framework opens in a separate window. At the first start it sets up its database. This takes a few seconds longer
than later, and the start page shows the steps. Then *Create the first administrator* appears. Choose a name and a password,
this is your account. The program itself shows how to go on: with the welcome window, the tours and the manual (**?** at the
top right or the **F1** key).

**When you close the window, the EEG Framework ends.**

The Start menu has a folder *EEG Framework* with five entries:

| Entry | What for |
|---|---|
| **EEG Framework** | The normal start. Only this computer reaches the program, nothing is visible in the network. |
| **EEG Framework in the lab network (for tablets)** | When subjects should work on tablets in the same network. The top of the window then says **Lab network**. A click on it shows the address and a QR code for the tablets. |
| **Open the data folder** | Shows where database, media and backups are. |
| **Create a help package** | When something does not work. It makes one file with logs for the person who looks after the program (see below). |
| **Uninstall EEG Framework** | Removes the program. It deletes the data only if you tick that explicitly. |

**Which version do I have?** The program shows it at the very bottom of the help menu (**?** at the top right).

## Where is my data?

Program and data are separate:

| What | Where |
|---|---|
| Program | `%LOCALAPPDATA%\Programs\EEG Framework` |
| **Data**: database, media, recordings, backups, logs | `%LOCALAPPDATA%\EEG Framework\Daten` |

You open the data folder from the Start menu with **Open the data folder**. `%LOCALAPPDATA%` is a folder of your Windows
account, usually `C:\Users\<name>\AppData\Local`. OneDrive does not synchronise it, and that is how it should be for
research data.

**Backing up:** The EEG Framework backs up its data by itself at the start. You set how often under *Administration →
Backups*. The backups are in the data folder under `backups`. Now and then copy the whole data folder to another drive while
the EEG Framework is **closed**.

**Restoring in the app:** *Administration → Backups* shows all backups. Click *Restore …* at the one you want and type its
name. Then close the EEG Framework and start it again. The backup is restored at the start. The state before stays as a copy
in the data folder (manual, chapter 9).

**Restoring without the app:** Close the EEG Framework and double-click `restore.bat` in the program folder. It shows the
backups. Then enter `restore.bat <name from the list>` in a command prompt in the program folder.

## Installing a new version (update)

Close the EEG Framework and run the new setup file, just like at the first installation. The setup replaces the program.
**Your data stays as it is.** If the EEG Framework is still running, the setup waits until you close it.

At the first start of the new version this happens by itself:

1. **Backup before the update.** Before the program changes the database, it makes a copy in the data folder under
   `backups`: `eeg_backup_vor_update_von_<old version>_<date>.zip`. This backup is never deleted automatically. If it fails
   (e.g. because there is no space), the program does not start and changes nothing.
2. **Update of the database.** Then the program brings the database up to date.

**Never install an older version over a newer one.** If it happens anyway, the older program does not start. It says “This
data was last used by version …” and changes nothing. Then install the version named or a newer one.

**Data folders from the development before version 1.0** cannot be used any more. The start then says “This database comes from
a development version before 1.0” and changes nothing. In this case rename the folder `Daten`. The program then begins with an
empty data folder.

## Uninstalling

Open *Windows Settings → Apps → Installed apps → EEG Framework → Uninstall* or take the entry in the Start menu. This removes
**the program** together with the remembered login of the window.

Then a window asks what should happen to the data:

- **Tick nothing and *Next*:** The data stays. At the end a note names the folder, and a new installation finds everything
  again.
- **Tick *Also delete all local data*:** After a second question the whole data folder is deleted, **including the backups in
  it**. This cannot be undone. Copy out what you want to keep first.

Data on a shared server is never deleted. If an IT department distributes the removal without a window (`/VERYSILENT`), the
data always stays.

## Moving to another computer

1. Close the EEG Framework on the old computer and copy the data folder, e.g. to a USB stick.
2. Install the EEG Framework on the new computer, start it once and close it again.
3. Copy the content of the old data folder into the data folder of the new computer and replace existing files. Then start the
   EEG Framework.

## When something does not work

**Make a help package first.** Open *Create a help package* in the Start menu. It puts the file
`EEG-Framework-Hilfepaket_<date>.zip` on the desktop. This also works when the program itself no longer starts. While the
program runs, the package is also under *Administration → Test centre → Help and practice* and in the help menu (**?**) with
*Download the help package* (you need the right *Settings: View* for that).

- **It contains** version, folders, the state of the database **in numbers** and the logs of the last starts.
- **It does not contain** the database, answers, media, recordings, passwords or settings. E-mail addresses are removed from the
  logs.
- The logs can name accounts and identifiers of subjects. So have a look inside once (`README.txt`, in an installation in
  German `LIESMICH.txt`) before you send the file to the person who looks after the program.

| What happens | What helps |
|---|---|
| At the start it says “This data was last used by version …”. | The installed version is older than the one the data was last used with. Install the version named or a newer one. Nothing was changed in the data. |
| At the start “Backup before the update” fails. | Usually space is missing on the drive. Make space and start again. As long as the backup does not succeed, the database is not touched. |
| Windows shows “Windows protected your PC” and “Unknown publisher”. | Click *More info* → *Run anyway*. The setup file is not signed, because a certificate for that costs money. |
| A virus scanner holds the setup file back. | The file is new and therefore unknown. Ask your IT to release it, or pass it on by USB stick instead of by download. |
| The setup says the EEG Framework is still running. | Close the window of the EEG Framework and choose *OK* in the setup. |
| The program begins in the wrong language. | Click *Deutsch* or *English* at the top right, this also works on the login page. To change it for good, run the setup file once more and choose the other language. Your data stays. After the login the language of the account applies. |
| After the start the start page stops with an error message. | The message names the step and a log file in the data folder (`logs`). Close the window and start once more. If it stays, pass on the message and the file. |
| “A part is already running or a port is in use.” | An old window is still open, or another program uses port 8000 or 8001. Close old windows or restart the computer. |
| A black window and the normal browser open instead of the separate window. | Edge and Chrome are missing on the computer. The program works all the same: it runs in the black window, and the browser shows the app. |
| Windows reports “MSVCP140.dll was not found”, or *Devices & recording* shows that LSL cannot be loaded. | The computer lacks “Microsoft Visual C++ Redistributable”. Most computers have it already. It is free from Microsoft: `https://aka.ms/vs/17/release/vc_redist.x64.exe`. Installing it needs administrator rights, so ask your IT. Everything except LSL works without it. |
| You want to record with LabRecorder (LSL). | If you left the tick in the setup, LabRecorder is included. Click **Start LabRecorder** in the presentation or under *Devices & recording*. Without the tick, unzip LabRecorder (free, MIT licence) into `tools\LabRecorder` of the program folder or enter its path under *Devices & recording → Technical*. The recordings are in the data folder under `lsl_recordings`. |
| Tablets in the lab should take part (lab network). | Start *EEG Framework in the lab network (for tablets)* from the Start menu. If the Windows firewall asks the first time, allow *Private networks*. The manual, chapter 10, has more. |

## Building the setup file yourself

Only developers need this. The setup files are built by `installer_bauen.bat` in the project folder, or by GitHub after a tag
`v<version>`. The steps are in [`DEVELOPER.md`](DEVELOPER.md), section 6.
