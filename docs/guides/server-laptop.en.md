# Several lab computers with one server

## What you get

Several lab computers work with the same studies, subjects and sessions. The data is on a server in the same network. Devices, markers and recordings stay at each lab computer. You do not need this for a single measuring station. There the program stores everything itself.

| Setup | Suitable if … |
| --- | --- |
| One lab computer | there is only one measuring station. You have nothing to set up. |
| Server laptop in the lab | several measuring stations work together and the data should stay in the lab. |
| Server of the university | the IT department provides a server with PostgreSQL or you need access through the VPN. |

If the IT department provides the server, ask for address, database, user, password and a network share. Then begin at *Move the first lab computer*.

## Prepare the server laptop

This takes about 30 minutes and is needed only once. You need administrator rights on the server laptop.

1. **Name and operation:** Give the laptop a fixed name in Windows, for example `EEG-SERVER`. Set the power options so that the laptop never sleeps or hibernates, not even when the lid is closed. Set the lab network to *Private* in the network settings, otherwise the firewall locks the other computers out. Encrypt the drive with BitLocker.
2. **Install PostgreSQL:** It is free, the Windows installer is on postgresql.org. Accept all suggestions, including port 5432. Keep the password for the user `postgres` in a safe place. Untick *Stack Builder* at the end.
3. **Allow the lab network:** Open Notepad as administrator and in it the file `pg_hba.conf` from the folder `data` of PostgreSQL (usually `C:\Program Files\PostgreSQL\<version>\data`). Notepad shows it only if you choose *All files* when opening. Add this line at the very end and then restart the laptop.

   `host eeg eeg samenet scram-sha-256`
4. **Firewall and folder:** Open *Windows PowerShell* as administrator and run these lines one after the other. At the second command you choose a password. The lab computers open the folder with this account.

   `New-NetFirewallRule -DisplayName "EEG Framework PostgreSQL" -Direction Inbound -Protocol TCP -LocalPort 5432 -Action Allow -Profile Private -RemoteAddress LocalSubnet`

   `New-LocalUser -Name "eeg-labor" -Password (Read-Host "Password" -AsSecureString) -PasswordNeverExpires`

   `New-Item -ItemType Directory C:\EEG-Medien; icacls C:\EEG-Medien /grant "eeg-labor:(OI)(CI)M"; New-SmbShare -Name eeg-medien -Path C:\EEG-Medien -ChangeAccess "eeg-labor"`
5. **Create the database:** Install the EEG Framework on the server laptop too. Open *Administration → Server & computers*, enter `localhost` as the address and choose a separate, long password for the user `eeg`. Under *The database does not exist on the server yet?* enter the password of `postgres` and click **Create the database**.

You change nothing in the router: no port forwarding, no remote access.

## Move the first lab computer

1. Open `\\EEG-SERVER\eeg-medien` in File Explorer, log in with the account `eeg-labor` and tick *Remember my credentials*.
2. Under *Administration → Server & computers* enter the address `EEG-SERVER`, the user `eeg` with its password and the folder `\\EEG-SERVER\eeg-medien`. Click **Check the connection**.
3. Choose **Move the data of this computer** and confirm with **Carry out at the next start**. Close the EEG Framework and start it again.

At the start the program first backs up everything. Then it copies database and files and counts every table. If something does not match, everything stays as it was, and the page names the reason.

## Connect further lab computers

Do the same, but choose **Only connect** at the end. The computer then shows the shared data, and you log in with the shared accounts. The same version of the program must be installed on all computers.

## Phones of the subjects (optional)

Subjects can fill in questionnaires on their own phone without getting into the lab network.

1. Connect the server laptop itself too: address `localhost`, folder `C:\EEG-Medien`, **Only connect**.
2. There, under *Administration → Settings → Access in the lab network*, enter the networks of the lab and switch on **Separate entrance for participants**. Then restart the EEG Framework with the Start menu entry for the lab network and leave it open.
3. In the router set up a guest Wi-Fi that reaches only the server laptop with port 8002. Not every router can do that. If yours cuts the guest Wi-Fi off completely, it does not work with it.
4. At every lab computer choose **With a phone** at *Who fills in?* under *Sessions*. The QR code opens exactly this questionnaire on the server laptop.

We then recommend the second factor for the team: *Administration → Accounts & roles → Roles → Require a second factor*.

## When something does not work

| Problem | Solution |
| --- | --- |
| “does not answer” | Is the server switched on and in the same network? Is the network set to *Private* in Windows? Does it work with the IP address instead of the name? |
| “does not allow this computer” | The line in `pg_hba.conf` is missing, or the laptop was not restarted afterwards. |
| “cannot be written to” | Open the folder once in File Explorer and save the credentials. |
| Update of the program | First close it on all computers, then install the same version everywhere. The first start backs up the shared database and brings it up to date. |
| The server has failed | Replace the server and create an empty database. Switch one lab computer back to its own storage, restore the last backup there and move again. The manual, chapter 9b, shows it step by step. |

In detail: manual, chapter 9b (**?** → *Open the manual*).
