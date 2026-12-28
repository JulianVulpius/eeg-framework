# First installation

## What you need

- Windows 10 or 11 and about 5 minutes. You need no administrator rights, and the program costs nothing.
- One Windows account that everybody uses on the lab computer. Another Windows account sees neither the program nor the data. In the program, every person still has an account of their own.
- **`EEG-Framework-Installer.exe`** (blue icon with a pulse line): [https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe](https://github.com/JulianVulpius/eeg-framework/releases/latest/download/EEG-Framework-Installer.exe)
- The computer needs the internet during the installation. Without internet take **`EEG-Framework-Offline-Installer.exe`** (about 50 MB, everything inside) from the page with all files: [https://github.com/JulianVulpius/eeg-framework/releases/latest](https://github.com/JulianVulpius/eeg-framework/releases/latest)

## Installing

1. Download the setup file. If the browser warns you, choose **…** → **Keep** → **Show more** → **Keep anyway** in the download list of Edge, or **Keep** in Chrome.
2. Double-click the setup file in the folder *Downloads*.
3. If Windows shows “Windows protected your PC”, click **More info** and then **Run anyway**. Both messages appear because the file has no paid digital signature.
4. **Choose the language** (Deutsch or English).
5. Click **Next** until the button **Install** appears, then click it. This takes about a minute. **Finish** starts the program.

Later you start the program from the Start menu with **EEG Framework**. The setup also installs LabRecorder for recordings over LSL, the box for it is already ticked.

## First start

1. The program sets itself up (a few seconds).
2. **“Create the first administrator”:** Enter a name and a password (at least 8 characters, not only digits) and click **Create administrator**. This account may do everything.
3. The **welcome window** offers the **learning path**. Step by step you build a small study and run its first session. It takes about 40 minutes, and you can stop at any time. *Later* skips it. You can go on through the **?** at the top right.

The **?** at the top right or the key **F1** opens the help. When you close the window, the program ends. Your data stays saved.

## What your lab should settle

- **Who looks after the program in your lab?** Choose a person and tell everybody. Notes in the app and in the guides refer to this person.
- **A second administrator account:** Under *Administration → Accounts & roles* create a second account with the role *Administrator*. Then somebody can help when the first password is lost.
- **New versions:** The program does not announce them. Look at the page with all files now and then (above under *What you need*).

## Starting from scratch (for testing)

You only need this if the program has been installed before and you want to see the first start again. The old data is only renamed, not deleted.

1. **Close the EEG Framework.**
2. **Remove the program:** Press the Windows key, type `Uninstall EEG Framework`, press Enter and confirm with **Yes**. At the question about the data tick nothing, click *Next* and then **OK**. You can also do this through *Settings → Apps → Installed apps → EEG Framework → … → Uninstall*.
3. **Rename the data folder:** Press Windows key + **R**, enter `%LOCALAPPDATA%\EEG Framework` and press Enter. Click the folder **Daten**, press **F2** and call it `Daten_alt`.
4. **Install** as above. The first start creates an empty data folder. Then come the administrator, the welcome window and the tours, just like the very first time. The version is at the bottom of the menu **?** at the top right.

**Back to the old state:** Close the program, delete the new folder `Daten` and rename `Daten_alt` to `Daten`.

## When something does not work

| Problem | Solution |
| --- | --- |
| The virus protection holds the file back | Ask your IT to release the file, or copy it to the computer with a USB stick. |
| “A part is already running or a port is in use” | Close old windows of the program. If that does not help, restart the computer. |
| The window stops at the start with an error message | Close the window and start again. |
| The program is in the wrong language | Click *Deutsch* or *English* at the top right. |
| It still does not work | Start menu → **Create a help package**. Send the file that appears on the desktop to the person who looks after the program. It contains no answers and no passwords, but it can name identifiers of subjects. |

In detail: [https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.en.md](https://github.com/JulianVulpius/eeg-framework/blob/main/docs/INSTALLATION.en.md)
