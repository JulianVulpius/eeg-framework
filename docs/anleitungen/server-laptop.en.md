# Several lab computers with one server – short guide

## What you get

Several lab computers work with the same studies, subjects and sessions. The data is on a server in the same network. Devices, markers and recordings stay at each lab computer. For a single measuring station you do not need this: there the program stores everything itself.

| Setup | Fits when … |
| --- | --- |
| One lab computer | there is one measuring station. Nothing to set up. |
| Server laptop in the lab | several stations work together and the data is to stay in the lab. |
| Server of the university | the IT department provides a server with PostgreSQL or access through the VPN is needed. |

If the IT department provides the server, ask for address, database, user, password and a network share and begin at *Move the first lab computer*.

## Prepare the server laptop

About 30 minutes, once. You need administrator rights on the server laptop.

1. **Name and operation:** give Windows a fixed name, for example `EEG-SERVER`. Switch off sleep in the power options, also when the lid is closed. Encrypt the drive with BitLocker.
2. **Install PostgreSQL:** free from postgresql.org, Windows installer. Accept all suggestions, keep port 5432 and keep the password for the user `postgres` in a safe place. Untick *Stack Builder* at the end.
3. **Admit the lab network:** open the file `pg_hba.conf` in the folder `data` of PostgreSQL with the editor as administrator and add this line at the end. Then restart the laptop.

   `host eeg eeg samenet scram-sha-256`
4. **Firewall and folder:** open the *Windows PowerShell* as administrator and run these lines one after the other. The second command asks you for a password; the lab computers open the folder with this account.

   `New-NetFirewallRule -DisplayName "EEG Framework PostgreSQL" -Direction Inbound -Protocol TCP -LocalPort 5432 -Action Allow -Profile Private -RemoteAddress LocalSubnet`

   `New-LocalUser -Name "eeg-labor" -Password (Read-Host "Password" -AsSecureString) -PasswordNeverExpires`

   `New-Item -ItemType Directory C:\EEG-Medien; icacls C:\EEG-Medien /grant "eeg-labor:(OI)(CI)M"; New-SmbShare -Name eeg-medien -Path C:\EEG-Medien -ChangeAccess "eeg-labor"`
5. **Create the database:** install the EEG Framework on the server laptop too. Open *Administration → Server & computers*, enter `localhost` as the address and choose a long password of its own for the user `eeg`. Under *The database does not exist on the server yet?* enter the password of `postgres` and choose **Create the database**.

The router stays closed: no port forwarding, no remote access.

## Move the first lab computer

1. Open `\\EEG-SERVER\eeg-medien` in the Explorer, log in with the account `eeg-labor` and tick *Remember my credentials*.
2. *Administration → Server & computers*: enter the address `EEG-SERVER`, the user `eeg` with its password and the folder `\\EEG-SERVER\eeg-medien`. **Check the connection**.
3. Choose **Move the data of this computer**, close the EEG Framework and start it again.

At the start the program first backs up everything, then copies database and files and counts every table. If something does not match, everything stays as it was, and the page names the reason.

## Connect further lab computers

The same steps, but **Only connect** at the end. The computer then shows the shared data, and you log in with the shared accounts. All computers need the same version of the program.

## Phones of the subjects (optional)

Subjects fill in questionnaires on their own phone without getting into the lab network.

1. Connect the server laptop itself too: address `localhost`, folder `C:\EEG-Medien`, **Only connect**.
2. There, under *Administration → Settings → Access in the lab network*, enter the networks of the lab and switch on **Separate entrance for participants**. Then restart the EEG Framework with the Start menu entry for the lab network and leave it open.
3. In the router set up a guest Wi-Fi that reaches only the server laptop with port 8002. Not every router can do that; if it cuts the guest Wi-Fi off completely, it does not work with it.
4. At every lab computer choose **With a phone** at *Who fills in?* under *Sessions*. The QR code opens exactly this questionnaire on the server laptop.

For the team the second factor is recommended along with it: *Administration → Accounts & roles → Roles → Require a second factor*.

## If something does not work

| Problem | Solution |
| --- | --- |
| “does not answer” | Is the server switched on and in the same network? Is the network set to *Private* in Windows? Does the IP address work instead of the name? |
| “does not admit this computer” | The line in `pg_hba.conf` is missing, or the laptop was not restarted afterwards. |
| “cannot be written to” | Open the folder once in the Explorer and save the credentials. |
| Update of the program | First close it on all computers, then install the same version everywhere. The first start brings the shared database up to date and backs it up before. |
| The server has failed | Replace the server, create an empty database, switch one lab computer back to its own storage, restore the last backup and move again. Step by step: manual, chapter 9b. |

In detail: manual, chapter 9b (**?** → *Open the manual*).
