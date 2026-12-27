# Mehrere Laborrechner mit einem Server

## Das bekommen Sie

Mehrere Laborrechner arbeiten mit denselben Studien, Probanden und Sitzungen. Die Daten liegen auf einem Server im selben Netz. Geräte, Marker und Aufnahmen bleiben am jeweiligen Laborrechner. Für einen einzigen Messplatz brauchen Sie das nicht, dort speichert das Programm alles selbst.

| Aufbau | Passt, wenn … |
| --- | --- |
| Ein Laborrechner | es nur einen Messplatz gibt. Sie müssen nichts einrichten. |
| Server-Laptop im Labor | mehrere Messplätze zusammenarbeiten und die Daten im Labor bleiben sollen. |
| Server der Hochschule | die IT einen Server mit PostgreSQL stellt oder Sie Zugang über das VPN brauchen. |

Stellt die IT den Server, lassen Sie sich Adresse, Datenbank, Benutzer, Passwort und eine Netzwerkfreigabe geben. Beginnen Sie dann bei *Ersten Laborrechner umziehen*.

## Server-Laptop vorbereiten

Das dauert etwa 30 Minuten und ist nur einmal nötig. Sie brauchen Administratorrechte auf dem Server-Laptop.

1. **Name und Betrieb:** Geben Sie dem Laptop in Windows einen festen Namen, zum Beispiel `EEG-SERVER`. Stellen Sie in den Energieoptionen ein, dass der Laptop nie in den Energiesparmodus oder Ruhezustand geht, auch nicht beim Zuklappen. Stellen Sie das Labornetz in den Netzwerkeinstellungen auf *Privat*, sonst sperrt die Firewall die anderen Rechner aus. Verschlüsseln Sie das Laufwerk mit BitLocker.
2. **PostgreSQL installieren:** Es ist kostenlos, den Windows-Installer gibt es auf postgresql.org. Übernehmen Sie alle Vorschläge, auch den Port 5432. Bewahren Sie das Passwort für den Benutzer `postgres` gut auf. Wählen Sie *Stack Builder* am Ende ab.
3. **Labornetz zulassen:** Öffnen Sie den Editor als Administrator und darin die Datei `pg_hba.conf` aus dem Ordner `data` von PostgreSQL (meist `C:\Program Files\PostgreSQL\<Version>\data`). Der Editor zeigt sie erst, wenn Sie beim Öffnen *Alle Dateien* wählen. Ergänzen Sie ganz unten diese Zeile und starten Sie den Laptop danach neu.

   `host eeg eeg samenet scram-sha-256`
4. **Firewall und Ordner:** Öffnen Sie die *Windows PowerShell* als Administrator und führen Sie diese Zeilen nacheinander aus. Beim zweiten Befehl vergeben Sie ein Passwort. Mit diesem Konto öffnen die Laborrechner den Ordner.

   `New-NetFirewallRule -DisplayName "EEG Framework PostgreSQL" -Direction Inbound -Protocol TCP -LocalPort 5432 -Action Allow -Profile Private -RemoteAddress LocalSubnet`

   `New-LocalUser -Name "eeg-labor" -Password (Read-Host "Passwort" -AsSecureString) -PasswordNeverExpires`

   `New-Item -ItemType Directory C:\EEG-Medien; icacls C:\EEG-Medien /grant "eeg-labor:(OI)(CI)M"; New-SmbShare -Name eeg-medien -Path C:\EEG-Medien -ChangeAccess "eeg-labor"`
5. **Datenbank anlegen:** Installieren Sie das EEG Framework auch auf dem Server-Laptop. Öffnen Sie *Verwaltung → Server & Rechner*, tragen Sie als Adresse `localhost` ein und vergeben Sie ein eigenes, langes Passwort für den Benutzer `eeg`. Geben Sie unter *Die Datenbank ist auf dem Server noch nicht angelegt?* das Passwort von `postgres` ein und klicken Sie auf **Datenbank anlegen**.

Am Router ändern Sie nichts: keine Portfreigabe, kein Fernzugriff.

## Ersten Laborrechner umziehen

1. Öffnen Sie im Explorer `\\EEG-SERVER\eeg-medien`, melden Sie sich mit dem Konto `eeg-labor` an und kreuzen Sie *Anmeldedaten speichern* an.
2. Tragen Sie unter *Verwaltung → Server & Rechner* die Adresse `EEG-SERVER`, den Benutzer `eeg` mit seinem Passwort und den Ordner `\\EEG-SERVER\eeg-medien` ein. Klicken Sie auf **Verbindung prüfen**.
3. Wählen Sie **Daten dieses Rechners umziehen** und bestätigen Sie mit **Beim nächsten Start ausführen**. Schließen Sie das EEG Framework und starten Sie es wieder.

Beim Start sichert das Programm zuerst alles. Dann kopiert es Datenbank und Dateien und zählt jede Tabelle nach. Stimmt etwas nicht, bleibt alles beim Alten, und die Seite nennt den Grund.

## Weitere Laborrechner verbinden

Gehen Sie genauso vor, wählen Sie am Ende aber **Nur verbinden**. Der Rechner zeigt danach die gemeinsamen Daten, und Sie melden sich mit den gemeinsamen Konten an. Auf allen Rechnern muss dieselbe Version des Programms installiert sein.

## Handys der Probanden (freiwillig)

Probanden können Fragebögen am eigenen Handy ausfüllen, ohne ins Labornetz zu kommen.

1. Verbinden Sie auch den Server-Laptop selbst: Adresse `localhost`, Ordner `C:\EEG-Medien`, **Nur verbinden**.
2. Tragen Sie dort unter *Verwaltung → Einstellungen → Zugang im Labornetz* die Netze des Labors ein und schalten Sie **Eigener Zugang für Probanden** ein. Starten Sie das EEG Framework danach über den Startmenüeintrag für das Labornetz neu und lassen Sie es offen.
3. Richten Sie im Router ein Gäste-WLAN ein, das nur den Server-Laptop mit Port 8002 erreicht. Nicht jeder Router kann das. Trennt Ihrer das Gäste-WLAN ganz ab, geht es damit nicht.
4. Wählen Sie an jedem Laborrechner unter *Sitzungen* bei *Wer füllt aus?* **Mit dem Handy**. Der QR-Code öffnet genau diesen Fragebogen auf dem Server-Laptop.

Für das Team empfiehlt sich dann der zweite Faktor: *Verwaltung → Konten & Rollen → Rollen → Zweiten Faktor verlangen*.

## Wenn etwas nicht klappt

| Problem | Lösung |
| --- | --- |
| „antwortet nicht“ | Ist der Server an und im selben Netz? Ist das Netz in Windows als *Privat* eingestellt? Klappt es mit der IP-Adresse statt des Namens? |
| „lässt diesen Rechner nicht zu“ | Die Zeile in `pg_hba.conf` fehlt, oder der Laptop wurde danach nicht neu gestartet. |
| „lässt sich nicht beschreiben“ | Öffnen Sie den Ordner einmal im Explorer und speichern Sie die Anmeldedaten. |
| Update des Programms | Schließen Sie es zuerst auf allen Rechnern und installieren Sie dann überall dieselbe Version. Der erste Start sichert die gemeinsame Datenbank und bringt sie auf den neuen Stand. |
| Der Server ist ausgefallen | Ersetzen Sie den Server und legen Sie eine leere Datenbank an. Stellen Sie einen Laborrechner wieder auf eigenen Speicher um, spielen Sie dort die letzte Sicherung zurück und ziehen Sie erneut um. Schritt für Schritt steht es im Handbuch, Kapitel 9b. |

Ausführlich: Handbuch, Kapitel 9b (**?** → *Handbuch öffnen*).
