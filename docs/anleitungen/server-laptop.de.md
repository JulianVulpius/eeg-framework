# Mehrere Laborrechner mit einem Server – kurze Anleitung

## Das bekommen Sie

Mehrere Laborrechner arbeiten mit denselben Studien, Probanden und Sitzungen. Die Daten liegen auf einem Server im selben Netz. Geräte, Marker und Aufnahmen bleiben am jeweiligen Laborrechner. Für einen einzigen Messplatz brauchen Sie das nicht: Dort speichert das Programm alles selbst.

| Aufbau | Passt, wenn … |
| --- | --- |
| Ein Laborrechner | es einen Messplatz gibt. Nichts einzurichten. |
| Server-Laptop im Labor | mehrere Messplätze zusammenarbeiten und die Daten im Labor bleiben sollen. |
| Server der Hochschule | die IT einen Server mit PostgreSQL stellt oder Zugang über das VPN gebraucht wird. |

Stellt die IT den Server, lassen Sie sich Adresse, Datenbank, Benutzer, Passwort und eine Netzwerkfreigabe geben und beginnen bei *Ersten Laborrechner umziehen*.

## Server-Laptop vorbereiten

Etwa 30 Minuten, einmalig. Sie brauchen Administratorrechte auf dem Server-Laptop.

1. **Name und Betrieb:** Windows einen festen Namen geben, zum Beispiel `EEG-SERVER`. In den Energieoptionen den Ruhezustand ausschalten, auch beim Zuklappen. Laufwerk mit BitLocker verschlüsseln.
2. **PostgreSQL installieren:** kostenlos von postgresql.org, Windows-Installer. Alle Vorschläge übernehmen, den Port 5432 lassen und das Passwort für den Benutzer `postgres` gut aufbewahren. *Stack Builder* am Ende abwählen.
3. **Labornetz zulassen:** die Datei `pg_hba.conf` im Ordner `data` von PostgreSQL mit dem Editor als Administrator öffnen und unten diese Zeile ergänzen. Danach den Laptop neu starten.

   `host eeg eeg samenet scram-sha-256`
4. **Firewall und Ordner:** die *Windows PowerShell* als Administrator öffnen und diese Zeilen nacheinander ausführen. Beim zweiten Befehl vergeben Sie ein Passwort; mit diesem Konto öffnen die Laborrechner den Ordner.

   `New-NetFirewallRule -DisplayName "EEG Framework PostgreSQL" -Direction Inbound -Protocol TCP -LocalPort 5432 -Action Allow -Profile Private -RemoteAddress LocalSubnet`

   `New-LocalUser -Name "eeg-labor" -Password (Read-Host "Passwort" -AsSecureString) -PasswordNeverExpires`

   `New-Item -ItemType Directory C:\EEG-Medien; icacls C:\EEG-Medien /grant "eeg-labor:(OI)(CI)M"; New-SmbShare -Name eeg-medien -Path C:\EEG-Medien -ChangeAccess "eeg-labor"`
5. **Datenbank anlegen:** das EEG Framework auch auf dem Server-Laptop installieren. *Verwaltung → Server & Rechner* öffnen, als Adresse `localhost` eintragen und ein eigenes, langes Passwort für den Benutzer `eeg` vergeben. Unter *Die Datenbank ist auf dem Server noch nicht angelegt?* das Passwort von `postgres` eingeben und **Datenbank anlegen** wählen.

Am Router bleibt alles zu: keine Portfreigabe, kein Fernzugriff.

## Ersten Laborrechner umziehen

1. Im Explorer `\\EEG-SERVER\eeg-medien` öffnen, mit dem Konto `eeg-labor` anmelden und *Anmeldedaten speichern* ankreuzen.
2. *Verwaltung → Server & Rechner*: Adresse `EEG-SERVER`, Benutzer `eeg` mit seinem Passwort und den Ordner `\\EEG-SERVER\eeg-medien` eintragen. **Verbindung prüfen**.
3. **Daten dieses Rechners umziehen** wählen, das EEG Framework schließen und wieder starten.

Beim Start sichert das Programm zuerst alles, kopiert dann Datenbank und Dateien und zählt jede Tabelle nach. Stimmt etwas nicht, bleibt alles beim Alten, und die Seite nennt den Grund.

## Weitere Laborrechner verbinden

Dieselben Schritte, am Ende aber **Nur verbinden**. Der Rechner zeigt danach die gemeinsamen Daten, und Sie melden sich mit den gemeinsamen Konten an. Alle Rechner brauchen dieselbe Version des Programms.

## Handys der Probanden (optional)

Probanden füllen Fragebögen am eigenen Handy aus, ohne ins Labornetz zu kommen.

1. Auch den Server-Laptop selbst verbinden: Adresse `localhost`, Ordner `C:\EEG-Medien`, **Nur verbinden**.
2. Dort unter *Verwaltung → Einstellungen → Zugang im Labornetz* die Netze des Labors eintragen und **Eigener Eingang für Teilnehmer** einschalten. Danach das EEG Framework über den Startmenü-Eintrag für das Labornetz neu starten und offen lassen.
3. Im Router ein Gäste-WLAN einrichten, das nur den Server-Laptop mit Port 8002 erreicht. Nicht jeder Router kann das; trennt er das Gäste-WLAN ganz ab, geht es damit nicht.
4. An jedem Laborrechner unter *Sitzungen* bei *Wer füllt aus?* **Mit dem Handy** wählen. Der QR-Code öffnet genau diesen Fragebogen auf dem Server-Laptop.

Für das Team empfiehlt sich dazu der zweite Faktor: *Verwaltung → Konten & Rollen → Rollen → Zweiten Faktor verlangen*.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| „antwortet nicht“ | Ist der Server an und im selben Netz? Ist das Netz in Windows als *Privat* eingestellt? Hilft statt des Namens die IP-Adresse? |
| „lässt diesen Rechner nicht zu“ | Die Zeile in `pg_hba.conf` fehlt, oder der Laptop wurde danach nicht neu gestartet. |
| „lässt sich nicht beschreiben“ | Den Ordner einmal im Explorer öffnen und die Anmeldedaten speichern. |
| Update des Programms | Zuerst auf allen Rechnern schließen, dann überall dieselbe Version installieren. Der erste Start bringt die gemeinsame Datenbank auf Stand und sichert sie vorher. |
| Der Server ist ausgefallen | Server ersetzen, leere Datenbank anlegen, auf einem Laborrechner zurück auf den eigenen Speicher wechseln, die letzte Sicherung zurückspielen und erneut umziehen. Schritt für Schritt: Handbuch, Kapitel 9b. |

Ausführlich: Handbuch, Kapitel 9b (**?** → *Handbuch öffnen*).
