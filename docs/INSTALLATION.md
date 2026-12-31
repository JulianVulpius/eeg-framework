# Installing the EEG Framework

This guide is for everybody who wants to **use** the EEG Framework. You need no programming skills. The short version on
one page: [First installation](guides/first-installation.en.md). If you work on the program itself, read
[`DEVELOPER.md`](DEVELOPER.md). Deutsche Fassung: [`INSTALLATION.de.md`](INSTALLATION.de.md).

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
Another Windows account on the same computer sees neither the program nor the data. So everybody should use the same Windows
account on the lab computer. In the program, every person still has an account of their own. If that is not possible in your
lab, a shared server helps ([manual, chapter 9b](MANUAL.md#9b-mehrere-laborrechner-mit-einem-server)).

## Installing

1. Download the setup file. Your browser may warn you that the file is not commonly downloaded. In **Edge**, click the
   three dots **…** in the download list and then *Keep*, *Show more* and *Keep anyway*. In **Chrome**, choose *Keep*.
2. Double-click the setup file.
3. If Windows shows the blue notice **“Windows protected your PC”**, click *More info* and then *Run anyway*. This
   notice and the warning of the browser have the same reason: the setup file has no paid digital signature. So only
   take the file from the page of the project or from a person you trust.
4. **Choose the language:** Deutsch or English. It applies to the setup and to the program. Later every account can
   change its own language at the top right with *Deutsch* or *English*.
5. Go through the pages with **Next** and click **Install**. This takes about a minute. It is best to keep the suggested
   folder. On the page *Additional tasks*, an icon on the desktop and *Also install LabRecorder for LSL recordings* are
   already ticked. LabRecorder is free software (MIT licence). You need it only for recordings with LSL.
6. On the last page *Start EEG Framework* is ticked. **Finish** opens the program.

## The first start

The EEG Framework opens in a separate window. At the first start it sets up its database, which takes a few seconds
longer than later. Then *Create the first administrator* appears. Enter a name and a password. This account may do
everything. The program itself shows how to go on: with the welcome window, the tours and the manual (**?** at the top
right or the key **F1**).

**When you close the window, the EEG Framework ends.**

The Start menu has a folder *EEG Framework* with five entries:

| Entry | What for |
|---|---|
| **EEG Framework** | The normal start. Only this computer reaches the program, nothing is visible in the network. |
| **EEG Framework in the lab network (for tablets)** | When subjects should work on tablets in the same network. At the top of the window it then says **Lab network**. A click on it shows the address and a QR code for the tablets. |
| **Open the data folder** | Shows database, media and backups. |
| **Create a help package** | When something does not work. It makes one file with logs for the person who looks after the program (see below). |
| **Uninstall EEG Framework** | Removes the program. It deletes the data only if you explicitly tick that. |

**Which version do I have?** The program shows it at the bottom of the help menu (**?** at the top right).

## Where is my data?

Program and data are separate:

| What | Where |
|---|---|
| Program | `%LOCALAPPDATA%\Programs\EEG Framework` |
| **Data**: database, media, recordings, backups, logs | `%LOCALAPPDATA%\EEG Framework\Daten` |

You open the data folder from the Start menu with **Open the data folder**. `%LOCALAPPDATA%` is a folder of your Windows
account, usually `C:\Users\<name>\AppData\Local`. OneDrive does not synchronise it, and that is how it should be for
research data.

**Backing up:** The EEG Framework backs up its data by itself at the start, by default once a day. The backups are in
the data folder under `backups`. Now and then copy the whole data folder to another drive while the EEG Framework is
**closed**.

**Restoring in the app:** *Administration → Backups*, step by step in the manual, chapter 9.

**Restoring without the app:** Close the EEG Framework and double-click `scripts\restore.bat` in the program folder. A window
lists the existing backups. Then enter `scripts\restore.bat <name from the list>` in a command prompt in the program folder. The
state before stays as a copy in the data folder.

## Installing a new version (update)

**Is there a new version?** The program does not look for one. New versions are on the
[page with all files](https://github.com/JulianVulpius/eeg-framework/releases/latest). With a free GitHub account you get
a message: on the [project page](https://github.com/JulianVulpius/eeg-framework) click “Watch” and “Custom” and tick
“Releases”.

Close the EEG Framework and run the new setup file, just as at the first installation. The setup replaces the program.
**Your data stays as it is.** If the EEG Framework is still running, the setup waits until you close it.

At the first start of the new version this happens by itself:

1. **Backup before the update.** Before the program changes the database, it makes a copy in the data folder under
   `backups`: `eeg_backup_before_update_from_<old version>_<date>.zip`. This backup is never deleted automatically. If it fails
   (e.g. because there is no space), the program does not start and changes nothing.
2. **Update the database.** Then the program brings the database up to date.

**Never install an older version over a newer one.** The older program then does not start. It says “This data was last
used by version …” and changes nothing. Install the version named or a newer one.

## Uninstalling

Open *Windows Settings → Apps → Installed apps → EEG Framework → Uninstall* or choose *Uninstall EEG Framework* in the
Start menu. This removes **the program** and the login that its window has remembered.

Then a window asks what should happen to the data:

- **Tick nothing and *Next*:** The data stays. At the end a note names the folder, and a new installation finds
  everything again.
- **Tick *Also delete all local data*:** After a second question the whole data folder is deleted, **including the backups in
  it**. This cannot be undone. Copy out what you want to keep first.

Data on a shared server is never deleted. If the IT department uninstalls the program without a window (`/VERYSILENT`),
the data always stays.

## Moving to another computer

1. Close the EEG Framework on the old computer and copy the data folder, e.g. to a USB stick.
2. Install the EEG Framework on the new computer, start it once and close it again.
3. Copy the content of the old data folder into the data folder of the new computer and replace existing files. Then start the
   EEG Framework.

## When something does not work

**Make a help package first.** Open *Create a help package* in the Start menu. It puts the file
`EEG-Framework-Help-Package_<date>.zip` on the desktop. This also works when the program itself no longer starts. In the
running app you get the package under *Administration → Test centre → Help and practice* (you need the right *Settings:
View* for that).

- **It contains** version, folders, the state of the database **in numbers** and the logs of the last starts.
- **It does not contain** the database, answers, media, recordings, passwords or settings. E-mail addresses are removed from the
  logs.
- The logs can name accounts and identifiers of subjects. So have a quick look inside before you send the file to the
  person who looks after the program. `README.txt` explains the content (`LIESMICH.txt` in a German installation).

| What happens | What helps |
|---|---|
| At the start it says “This data was last used by version …”. | Install the version named or a newer one. Nothing was changed in the data. |
| At the start “Backup before the update” fails. | Usually there is not enough space on the drive. Make space and start again. As long as the backup does not succeed, the database is not touched. |
| The setup says “The folder is not empty and holds no EEG Framework”. | It only installs into an empty or new folder or over an existing EEG Framework. This way it deletes no other files. Take the suggested folder or a new one. |
| A virus scanner holds the setup file back. | The file is new and therefore unknown. Ask your IT to release it, or pass it on by USB stick. |
| The setup says the EEG Framework is still running. | Close the window of the EEG Framework and choose *OK* in the setup. |
| The program is in the wrong language. | Click *Deutsch* or *English* at the top right, this also works on the login page. To change the language for good, run the setup file once more and choose the other language. Your data stays. |
| No administrator can get into the program any more, for example because nobody knows the password. | Open the folder `%LOCALAPPDATA%\Programs\EEG Framework\backend` in the Explorer. Click into the address bar at the top, type `cmd` and press Enter. In the black window enter `venv\Scripts\python.exe manage.py create_admin`. The program asks for the *User name* and twice for a new *Password*. Nothing is shown while you type the password. The account you named is then an administrator with the new password and without a second factor. If there is no such name yet, a new account is created. |
| The program stops at the start with an error message. | The message names the step and a log file in the data folder (`logs`). Close the window and start again. If that does not help, send the message and the file to the person who looks after the program. |
| “A part is already running or a port is in use.” | An old window is still open, or another program uses port 8000 or 8001. Close old windows or restart the computer. |
| A black window and the normal browser open instead of the separate window. | Edge and Chrome are missing on the computer. The program still works: it runs in the black window, and the browser shows the app. |
| Windows reports “MSVCP140.dll was not found”, or *Devices & recording* shows that LSL cannot be loaded. | The computer lacks “Microsoft Visual C++ Redistributable”. Most computers have it already. It is free from Microsoft: `https://aka.ms/vs/17/release/vc_redist.x64.exe`. Installing it needs administrator rights, so ask your IT. Everything except LSL works without it. |
| LabRecorder is missing. | Run the setup file once more and tick it. If LabRecorder is already in another folder, enter its path under *Devices & recording → Technical*. |
