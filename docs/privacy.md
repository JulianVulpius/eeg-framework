# Data protection: which data the program stores

This page describes which personal data the EEG Framework stores, where it is, who sees it and how it is deleted. It
helps you with the record of processing activities (Art. 30 GDPR) and when you talk to the data protection officer of
your institution. It is a technical description, **not legal advice**. The law of your own country applies. Deutsche
Fassung: [`privacy.de.md`](privacy.de.md).

## The most important points

* All data stays on the lab computer or on a server in the same network. There is no cloud, and nothing goes to third
  parties.
* Only use **identifiers** in studies. Name and date of birth are optional. Only roles with the right *Personal data*
  see them.
* Exports contain no names and no date of birth.
* Research data is never deleted automatically.
* The database is not encrypted. So encrypt the drive with BitLocker and protect the Windows account with a password.

## 1. Where the data is

If the program is installed, all data is in the data folder `%LOCALAPPDATA%\EEG Framework\Daten`. In the project folder
for developers it is spread over the main folder and the folders `backend` and `engine`.

| File or folder | Content |
|---|---|
| `db.sqlite3` | the database: studies, subjects, sessions, answers, accounts, audit log, outbox, settings |
| `media\` | uploaded files: recordings, documents, stimuli. `media\_trash\` holds replaced and deleted recordings and files of the media library |
| `lsl_recordings\` | XDF files from LabRecorder. After the import the originals are in `imported\` |
| `backups\` | backups with database, media and recordings |
| `db_before_restore_*`, `media_before_restore_*` | the state before a backup was restored, until you delete it by hand |
| `recording.json` | only during a recording with LabRecorder: file name and identifier of the subject, so that a restart finds the recording again |
| `outbox\` | e-mails as `.eml` files if the program does not send them itself |
| `logs\` | error logs and marker logs: times, addresses and marker values, no answers. They can name accounts, studies and identifiers of subjects, for example in a file name |
| `cache\` | intermediate results of the evaluations: calculated numbers, the texts of the markers and converted copies of uploaded CSV, BDF and EDF files, no identifiers. When a recording is deleted, its copy disappears at once. The program deletes what was not used for 90 days |
| `python-paket\` | the optional Python package for add-ons, no data |
| `.secret_key` | the key of this installation for logins. Do not pass it on |

## 1a. With a server

If several lab computers work together, the database and the files are on a server in the same network.

| Place | Content |
|---|---|
| PostgreSQL on the server | the same database as above, shared by all lab computers |
| shared folder on the server | uploaded files (otherwise `media\`) |
| `server.json` in the data folder of every lab computer | address, user and **password** of the database in plain text |
| data folder of every lab computer | its own backups of the shared database and the state before it was connected |

* **Who runs the server?** If it is in the lab, the lab is responsible for updates, for encrypting the drive, for
  backups outside the room and for a locked room. If the IT department runs it, its administrators can technically
  access the data. This belongs in the record of processing activities.
* **Access:** The server can only be reached from the lab network, never from the internet. It admits only the database
  user that was created for the EEG Framework. The browser never talks to it directly. The login and the rights of the
  program apply as before.
* **Encrypt the drives of the lab computers** (BitLocker): With the password from `server.json`, somebody in the lab
  network could read the database without being stopped by the rights of the program.
* **Transfer:** The password never travels through the network in readable form. The data is only encrypted if the
  server has a certificate (*Connect encrypted only*).
* **Old state:** After a move, the previous data is still on the lab computer. Delete it as soon as you have checked
  that everything has arrived.

## 2. Which personal data there is

| Data | Where or what exactly | Who sees it |
|---|---|---|
| Identifier of the subject (e.g. P-001) | subject, sessions, export | whoever has the right *Subjects* or *Sessions*, with a study role only in their own study |
| First name, last name, date of birth | subject | only with the right *Personal data: View*. Everybody else gets empty fields |
| Sex, age at the session | subject, export | whoever may export. The age is calculated, the date of birth is not exported |
| Answers from questionnaires, notes | sessions | whoever has the right *Sessions*, *Reports* or *Export*, with a study role only in their own study |
| Additional forms (e.g. handedness, glasses, medication) | subject | whoever sees the identifier or has the right *Studies*, *Reports* or *Export*. The person themselves sees them under *My data* |
| Biosignals (EEG, heart rate) | recordings | like the answers |
| Reading confirmations of documents | session (time and account) | like the session |
| User accounts | user name, e-mail address, roles, language, optionally the second factor and the identifier from the university | whoever may manage accounts. The program shows the key of the second factor only while it is set up |
| Subject accounts (optional) | account, linked to the subject | whoever may manage accounts. The person themselves sees only their own data |
| Invitations | code, validity, time of the first opening, session it belongs to | whoever may edit sessions |
| Self-registration | number, time and text of the consent, and until acceptance the details asked for | names and date of birth only with the right *Personal data: View* |
| Audit log | user name, IP address, action, entry concerned | whoever may read the audit log |
| Outbox | recipient, subject line and text of the e-mail, never a password | whoever may read the audit log |

## 3. Keeping and deleting

* **Audit log and outbox:** You set the period in days (*Administration → Log & e-mails*, 0 means unlimited). The
  program deletes older entries when it starts or with the button *Clean up now*. Before that you can save the audit log
  as CSV. The cleanup itself is in the audit log afterwards, too.
* The program **never** deletes **research data** (sessions, answers, recordings, reading confirmations) by itself. You
  delete it by hand, one entry at a time. The dialog first shows everything that is deleted along with it, and for a
  session it asks for the identifier of the subject. In its own database file the program overwrites deleted and emptied
  details at once. With PostgreSQL they disappear as soon as the database server uses the space again.
* **Trash:** Deleted and replaced recordings and deleted files of the media library are first kept in `media\_trash\`.
  When it starts, the program empties what has been there for more than 90 days. The day of the deletion counts. You set
  the period next to the one of the audit log, 0 means never. The audit log then shows the number of files. What was
  already in the trash when the program got this period stays for the whole period once more. The same applies if the
  program was not in use for 30 days or longer or if the clock of the computer was wrong.
  `manage.py cleanup_orphans --empty-trash` removes the files for good at once. Name this period too when somebody asks
  for erasure.
* **Subjects** can only be deleted if they have no sessions any more. This protects the research data. If the name and
  the date of birth have to go, empty these two fields instead. The identifier stays.
* **Accounts** are deactivated instead of deleted. So it can still be seen who created something.
* **Backups** contain all data, but no running logins. Only store them on encrypted drives. Of the automatic backups the
  program keeps only the number you set (*Administration → Backups*). You delete backups made by hand yourself when the
  retention period of the study is over. Deleted data is still in older backups until these are gone. So when somebody
  asks for erasure (Art. 17 GDPR), tell them this period or delete the backups concerned. New backups contain neither
  deleted data nor the folder `_trash`. Backups from before January 2027 can still contain remains of deleted details.
* **After restoring a backup**, the state before it stays as `db_before_restore_*` and `media_before_restore_*`. With a
  server it stays as `eeg_backup_before_restore_*.zip` in the folder `backups` and as a copy next to the shared folder.
  It contains all data. Delete it when you have checked the result. After a power cut during the restore, a folder
  `media_restore_*` can be left over as well.
* **Practice studies** of the tours contain only invented identifiers (`UEB-…`). Only your own account and
  administrators see them. *Delete practice study* removes them completely. Real data does not belong in them.
* **Outside the app:** Delete the XDF originals in `lsl_recordings\imported\` and old marker logs by hand when you no
  longer need them. With a questionnaire for at home, the entries stay in the subject's browser until they choose *Start over*,
  and the answer file stays in their downloads.

## 4. Protection against unauthorised access

* **Login:** Every page and every file requires a login. After several wrong passwords, also while somebody is logged
  in, the account is locked for a while. The program logs out when nobody uses it (*Administration → Settings*). Logging
  out applies to all open windows of this browser. If you close the window without logging out, you stay logged in for
  up to twelve hours. On shared computers, switch on *Log out when the window is closed* there. Start passwords have to
  be changed at the first login.
* **Rights:** In every area a role has one level: none, view, edit or delete. Study roles apply to one study only. An
  account that has only study roles sees only these studies with their subjects, sessions and recordings. A role of the
  account applies to all studies. Templates such as questionnaires, stimuli and files of the media library are visible to
  everybody who works with studies. The server checks the rights, not just the browser.
* **Second factor:** Every account can use a code from an authenticator app, and you can require it for a role. The key
  is readable in the database and so in every backup. Recovery codes are stored only as a check value.
* **Place of the login:** You can restrict roles to the lab network or to the computer itself. The program checks this
  at every request.
* **Invitation without an account:** A code opens the questionnaire of exactly one session and nothing else. Name and
  identifier do not appear there. When everything is filled in, the code is no longer valid. A slip of paper with the
  code that was left behind then gives nothing away. The table with the links for many subjects contains identifiers and
  valid access. Keep it like a password and delete it after you have sent the links. The audit log only says how many
  links there were.
* **E-mails to subjects:** The program sends no e-mails to subjects and does not know their addresses. The drafts for
  the mail program have no recipient, you enter it yourself. From saved e-mails the program only takes the answer file
  or the answer code. It does not store the sender, the text or other attachments.
* **Self-registration:** Whoever has the QR code of a study sees its name and the text of the consent and can register.
  Without consent the server accepts nothing. A subject is only created when the team accepts the person. Rejecting
  deletes all details at once. Whoever was never accepted is deleted the first time the program starts more than 30 days
  after the end of the link. At most 200 people can wait per link. The audit log only names the number.
* **Separate access for subjects** (port 8002): The team cannot log in there. A guest Wi-Fi needs only this port.
* **Subject mode:** The browser stays limited to the running session and the pages chosen at the start. Unless you
  choose otherwise, the pages of the experimenter are left out. Only the PIN or the password ends it.
* **University account** (Shibboleth): The university passes on only an identifier. Subjects do not log in this way,
  otherwise their real identity would be linked to the study data.
* **Audit log:** It records logins, locked accounts, accounts, roles, study roles, deletions, exports, imports, settings
  and changes to research data: changed answers, notes, groups and details of subjects, replaced recordings. It names
  the question or the field, not the value. For sessions, answers, subjects and recordings the program also shows who
  created them and who changed them last.

**What can be reached without a login:** the login page with the second step and the university account, entering an
invitation code, sending a self-registration and the state of your own registration. As long as there is no account, the
first administrator can be created without a login.

**Limits:**

* In the lab network the program transfers data without encryption (HTTP). Only use it in a network you trust.
* The engine has no login. In the lab network every device can read its state, e.g. LSL data streams and the live view
  of the heart rate. There are no names in it, at most the identifier in the file name of a running recording. Only the
  lab computer controls markers and recordings.
* LSL data streams can be seen by all devices in the lab network.
* The program cuts add-ons off from the internet. Chrome and Edge cannot completely block one kind of connection
  (WebRTC), though, and an add-on made to do harm could use it. Only use add-ons if you know where they come from.

## 5. Export and passing data on

* **Export** (*Evaluate → Export*): It contains identifier, sex, age at the session, answers, devices, recordings and
  markers. It contains no names and no date of birth. Every export is in the audit log. Recording files can contain
  details about people themselves, e.g. in the file name or in the header. Check them before you pass them on.
* **BIDS export:** Here the identifier consists of letters and digits only. Sex and age are included, names, dates of
  birth and times of recording are not. The originals in `sourcedata/` are named after identifier and appointment, their
  content stays unchanged. XDF files contain the header written by LabRecorder, among other things the computer name and
  the date. BDF and EDF files have a field for the person in their header, and some recording programs put names there.
  Tick *Leave out the original files* before you publish anything.
* **Import** (*Evaluate → Import data*): The program only takes over names and dates of birth with the right *Personal
  data: Edit*. Every file is checked first. The audit log shows the file name and the number of entries, not the
  content. The uploaded file is not stored. The browser only remembers what each column means, no content. The previous
  values for undoing the import are only in the open page. Keep your source file in a safe place, or delete it if it
  contains names.
* **Study evaluation and tables as CSV:** They contain identifiers and values, but no names. Treat them like the export.
  The CSV file of the additional forms contains all answers about the subjects, e.g. about medication. Treat it as
  personal data.
* **Add-ons in sessions** run sealed off and without internet (see *Limits* in section 4). They get their settings, the
  assigned pictures and sounds, the language and the number of the session, but no identifier. Their results are stored
  like answers.
* **Add-ons in the analysis builder** get the table or the files you give them, including the identifiers in them.
* **Add-ons with access to recordings** get samples, times, channel names and markers, but neither identifier nor group,
  appointment or file name. EEG data can still make it possible to recognise a person. So treat the results like the
  export, and do not write names into markers. The area *Add-ons with access to recordings* controls who may use or add
  such add-ons.
* **AI:** The program sends nothing to an AI. You only copy a task text that contains no study data. Do not write any
  personal details into it.
* **Internet:** The program does not need it. Only when you click, it downloads the Python package for add-ons
  (cdn.jsdelivr.net and files.pythonhosted.org). It transfers nothing from your studies.
* **Bluetooth:** The search for devices shows names and addresses of devices nearby but does not store them. The program
  only connects to the device you choose.
