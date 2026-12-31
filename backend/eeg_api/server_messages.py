import re

from django.utils import translation

GERMAN = {
    "'{0}' allows at most {1} characters.": "„{0}“ erlaubt höchstens {1} Zeichen.",
    "'{0}' expects a date (YYYY-MM-DD or DD.MM.YYYY), got '{1}'.":
        "„{0}“ erwartet ein Datum (TT.MM.JJJJ oder JJJJ-MM-TT), eingegeben: „{1}“.",
    "'{0}' expects a date and time (YYYY-MM-DD HH:MM), got '{1}'.":
        "„{0}“ erwartet Datum und Uhrzeit (JJJJ-MM-TT HH:MM), eingegeben: „{1}“.",
    "'{0}' expects a finite number, got '{1}'.": "„{0}“ erwartet eine endliche Zahl, eingegeben: „{1}“.",
    "'{0}' expects a list of options.": "„{0}“ erwartet eine Liste von Antwortmöglichkeiten.",
    "'{0}' expects a number, got '{1}'.": "„{0}“ erwartet eine Zahl, eingegeben: „{1}“.",
    "'{0}' expects a ranking (list of all options).": "„{0}“ erwartet eine Rangfolge (alle Antwortmöglichkeiten).",
    "'{0}' expects a whole number from {1} to {2}, got '{3}'.":
        "„{0}“ erwartet eine ganze Zahl von {1} bis {2}, eingegeben: „{3}“.",
    "'{0}' expects a whole number, got '{1}'.": "„{0}“ erwartet eine ganze Zahl, eingegeben: „{1}“.",
    "'{0}' is required.": "Bitte noch „{0}“ beantworten.",
    "'{0}' expects one of: {1}.": "„{0}“ erwartet eine dieser Antworten: {1}.",
    "'{0}' expects options out of: {1} (unknown: {2}).":
        "„{0}“ erwartet Antworten aus: {1} (unbekannt: {2}).",
    "'{0}' expects true/false, got '{1}'.": "„{0}“ erwartet Ja oder Nein, eingegeben: „{1}“.",
    "'{0}' expects valid JSON.": "„{0}“ erwartet gültiges JSON.",
    "'{0}' must be at least {1}.": "„{0}“ muss mindestens {1} sein.",
    "'{0}' must be at most {1}.": "„{0}“ darf höchstens {1} sein.",
    "'{0}' must rank every option exactly once: {1}.":
        "„{0}“: Jede Antwortmöglichkeit muss genau einmal einen Rang bekommen: {1}.",
    "'{0}': choose at least {1}.": "„{0}“: Bitte mindestens {1} auswählen.",
    "'{0}': choose at most {1}.": "„{0}“: Bitte höchstens {1} auswählen.",
    "ranks must be whole numbers (1 = first)": "Ränge sind ganze Zahlen (1 = erster)",
    "every option needs a rank; missing: {0}": "Jede Antwortmöglichkeit braucht einen Rang, es fehlt: {0}",
    "ranks must be 1 to {0}, each once": "Die Ränge gehen von 1 bis {0}, jeder kommt genau einmal vor",
    "unknown options: {0}": "unbekannte Antwortmöglichkeiten: {0}",
    "use 1 (ticked) or 0 (not ticked): {0}": "1 (angekreuzt) oder 0 (nicht angekreuzt) eintragen: {0}",
    "The column '{0}' appears twice.": "Die Spalte „{0}“ kommt doppelt vor.",
    "The assignment of the columns could not be read.": "Die Zuordnung der Spalten ließ sich nicht lesen.",
    "This import can no longer be taken back.": "Dieser Import lässt sich nicht mehr zurücknehmen.",
    "Value must be a finite number.": "Der Wert muss eine endliche Zahl sein.",
    "Every value needs a numeric '{0}'.": "Jeder Wert braucht eine Nummer in „{0}“.",
    "Expected a list of values.": "Erwartet wird eine Liste von Werten.",
    "Unknown questions: {0}.": "Unbekannte Fragen: {0}.",
    "The question '{0}' no longer exists, its answer cannot be saved. All other answers are saved. Load the page again.":
        "Die Frage „{0}“ gibt es nicht mehr, ihre Antwort lässt sich nicht speichern. Alle anderen Antworten sind gespeichert. "
        "Laden Sie die Seite neu.",
    "This question is not part of the form.": "Diese Frage gehört nicht zu dem Formular.",
    "This form is already filled in here.": "Dieses Formular ist hier schon ausgefüllt.",
    "A form needs at least one answer to be saved.":
        "Ein Formular braucht mindestens eine Antwort, damit es gespeichert wird.",

    "Expected a condition with a question and an answer.":
        "Eine Bedingung braucht eine Frage und eine Antwort.",
    "The condition needs another question of the same form.":
        "Die Bedingung braucht eine andere Frage aus demselben Formular.",
    "A condition works with choices, yes or no, scales and numbers.":
        "Eine Bedingung ist nur bei Auswahlfragen, Ja/Nein-Fragen, Skalen und Zahlen möglich.",
    "Enter the smallest or the largest answer.": "Bitte die kleinste oder die größte Antwort eintragen.",
    "Choose at least one answer.": "Bitte mindestens eine Antwort wählen.",
    "The conditions of the questions refer to each other in a circle.":
        "Die Bedingungen der Fragen verweisen im Kreis aufeinander.",

    "Please choose a category. Your lab requires one for every entry.":
        "Bitte eine Kategorie wählen. Ihr Labor verlangt sie für jeden Eintrag.",
    "A form with this name already exists.": "Ein Formular mit diesem Namen gibt es schon.",
    "A question can only be used once per form.": "Eine Frage kann in einem Formular nur einmal vorkommen.",
    "A scale has at most {0} points.": "Eine Skala hat höchstens {0} Punkte.",
    "A scale needs at least two points.": "Eine Skala braucht mindestens zwei Punkte.",
    "A scale needs whole numbers as ends.": "Anfang und Ende einer Skala müssen ganze Zahlen sein.",
    "At least two options are needed.": "Mindestens zwei Antwortmöglichkeiten sind nötig.",
    "Every option may appear only once.": "Jede Antwortmöglichkeit darf nur einmal vorkommen.",
    "Enter a whole number of options (0 or more).": "Bitte eine ganze Zahl eingeben (0 oder mehr).",
    "There are fewer options than that.": "So viele Antwortmöglichkeiten gibt es nicht.",
    "The maximum must not be smaller than the minimum.": "Das Maximum darf nicht kleiner als das Minimum sein.",
    "Expected a list of options.": "Erwartet wird eine Liste von Antwortmöglichkeiten.",
    "Form '{0}' is not allowed for this table (see Questionnaires → Additional forms).":
        "Das Formular „{0}“ ist hier nicht vorgesehen (siehe Fragebögen → Zusatzformulare).",
    "Forms can only be assigned to: {0}.": "Formulare lassen sich nur hier zuordnen: {0}.",
    "Additional data can only be attached to entries of this app.":
        "Zusatzangaben lassen sich nur an Einträge dieser App hängen.",
    "Unknown table.": "Unbekannte Tabelle.",
    "The database server does not answer. Check that it is switched on and in the same network, then try again.":
        "Der Datenbankserver antwortet nicht. Prüfen Sie, ob er eingeschaltet und im selben Netz ist, und versuchen Sie es noch "
        "einmal.",
    "This address is only for participants. The study team uses the other address.":
        "Diese Adresse ist nur für Teilnehmer. Das Studienteam benutzt die andere Adresse.",
    "Your role may only log in from the lab.": "Mit Ihrer Rolle können Sie sich nur im Labor anmelden.",
    "Please set up the second factor first.": "Bitte richten Sie zuerst den zweiten Faktor ein.",
    "The code is wrong or has been used already.": "Der Code ist falsch oder wurde schon benutzt.",
    "Please log in again with user name and password.": "Bitte melden Sie sich noch einmal mit Benutzername und Passwort an.",
    "Please start the setup again.": "Bitte beginnen Sie die Einrichtung noch einmal.",
    "This code does not fit. Compare the time on both devices and try the next code.":
        "Dieser Code passt nicht. Vergleichen Sie die Uhrzeit auf beiden Geräten und nehmen Sie den nächsten Code.",
    "The second factor is not set up.": "Der zweite Faktor ist nicht eingerichtet.",
    "Your role requires the second factor.": "Ihre Rolle verlangt den zweiten Faktor.",
    "Use start, confirm, recovery or off.": "Erlaubt sind start, confirm, recovery und off.",
    "Only administrators may change the administrator role.": "Die Administratorrolle können nur Administratoren ändern.",
    "Another account already has this identifier.": "Diese Kennung gehört schon zu einem anderen Konto.",
    "This code is not known. Please check it.": "Diesen Code gibt es nicht. Bitte prüfen Sie ihn.",
    "This invitation has expired. Please ask the study team for a new one.":
        "Diese Einladung ist abgelaufen. Bitte fragen Sie das Studienteam nach einer neuen.",
    "This questionnaire has already been completed. Thank you!": "Dieser Fragebogen ist schon fertig ausgefüllt. Vielen Dank!",
    "Taking part needs your consent.": "Für die Teilnahme brauchen wir Ihre Einwilligung.",
    "Please enter a valid date.": "Bitte ein gültiges Datum eingeben.",
    "Too many people are waiting right now. Please tell the study team.":
        "Gerade warten zu viele Personen. Bitte sagen Sie dem Studienteam Bescheid.",
    "This identifier is already taken.": "Diese Kennung ist schon vergeben.",
    "Someone from the team has already dealt with this registration.":
        "Jemand aus dem Team hat diese Anmeldung schon bearbeitet.",
    "Please enter the text people agree to.": "Bitte den Text eingeben, dem die Personen zustimmen.",
    "This link has already ended.": "Dieser Link ist schon beendet.",
    "For several people the identifier must end with a number.":
        "Für mehrere Personen muss die Kennung mit einer Zahl enden.",
    "Use accept or decline.": "Erlaubt sind accept und decline.",
    "Missing right for this study.": "Dafür fehlt Ihnen in dieser Studie das Recht.",
    "This appointment has no page for the subject to fill in.":
        "In diesem Termin gibt es keine Seite, die der Proband ausfüllt.",
    "An invitation only opens the questionnaire it belongs to.": "Eine Einladung öffnet nur den zugehörigen Fragebogen.",
    "Write an address like http://192.168.1.10:8002.": "Bitte eine Adresse in der Form http://192.168.1.10:8002 angeben.",
    "Write networks like 192.168.1.0/24.": "Bitte Netze in der Form 192.168.1.0/24 angeben.",
    "This can only be changed at the computer the EEG Framework runs on.":
        "Das lässt sich nur an dem Rechner ändern, auf dem das EEG Framework läuft.",
    "Every rule needs a numeric 'definition'.": "Jede Bedingung braucht eine Frage (Nummer in „definition“).",
    "Conditions from the forms of subjects need the right \"subjects: view\".":
        "Für Bedingungen aus Formularen von Probanden brauchen Sie das Recht „Probanden: Ansehen“.",
    "content_type and a list of object_ids are required": "content_type und eine Liste von object_ids fehlen.",
    "content_type query parameter is required": "Der Parameter content_type fehlt.",
    "content_type required": "content_type fehlt.",

    "A study named '{0}' already exists.": "Eine Studie mit dem Namen „{0}“ gibt es schon.",
    "A study with this name already exists.": "Eine Studie mit diesem Namen gibt es schon.",
    "An appointment can only be added once per group.": "Ein Termin kann in einer Gruppe nur einmal vorkommen.",
    "The group belongs to a different study.": "Die Gruppe gehört zu einer anderen Studie.",
    "The appointment belongs to a different group.": "Der Termin gehört zu einer anderen Gruppe.",
    "This group belongs to a different study.": "Diese Gruppe gehört zu einer anderen Studie.",
    "This group does not belong to the chosen study.": "Diese Gruppe gehört nicht zur gewählten Studie.",
    "This appointment is not part of the study.": "Dieser Termin gehört nicht zur Studie.",
    "This appointment is not part of the chosen group.": "Dieser Termin gehört nicht zur gewählten Gruppe.",
    "Not among the appointments of the study: {0}.": "Gehört nicht zu den Terminen der Studie: {0}.",
    "Unknown group.": "Unbekannte Gruppe.",
    "Unknown appointment.": "Unbekannter Termin.",
    "The subject is already in this study.": "Der Proband ist schon in dieser Studie.",
    "The subject is already in this group.": "Der Proband ist schon in dieser Gruppe.",
    "The subject is not in the chosen group.": "Der Proband ist nicht in der gewählten Gruppe.",
    "The practice study of the tours cannot be copied.":
        "Die Übungsstudie der Rundgänge lässt sich nicht kopieren.",
    "Copying a study creates a new study: the right \"studies: edit\" is needed.":
        "Eine Kopie ist eine neue Studie. Dafür brauchen Sie das Recht „Studien: Bearbeiten“.",
    "Subject accounts have no practice study.": "Konten von Probanden haben keine Übungsstudie.",
    "Several files at once can only be images of the media library.":
        "Mehrere Dateien auf einmal können nur Bilder aus der Mediathek sein.",
    "At most {0} images.": "Höchstens {0} Bilder.",
    "Choose at least one image from the media library.": "Bitte mindestens ein Bild aus der Mediathek wählen.",
    "The list must contain every file of this gallery exactly once.":
        "Die Liste muss jede Datei dieser Galerie genau einmal enthalten.",
    "Send 'event' and 'order' (list of gallery ids).":
        "Bitte „event“ und „order“ (Reihenfolge der Galerie) senden.",
    "media_asset_ids must be a list.": "media_asset_ids muss eine Liste sein.",
    "media_asset_ids must contain ids.": "media_asset_ids muss Nummern enthalten.",

    "A study role can only give rights for {0}.": "Eine Studienrolle gibt nur Rechte für {0}.",
    "Expected {{area: level}}.": "Erwartet wird {{Bereich: Stufe}}.",
    "Unknown area '{0}'.": "Unbekannter Bereich „{0}“.",
    "Unknown level '{0}' (allowed: {1}).": "Unbekannte Stufe „{0}“ (möglich: {1}).",
    "Unknown level '{0}'.": "Unbekannte Stufe „{0}“.",
    "You cannot give '{0}: {1}'. Your own level in this study is '{2}'.":
        "Sie können „{0}: {1}“ nicht vergeben. Ihre eigene Stufe in dieser Studie ist „{2}“.",
    "This account already has this role here.": "Dieses Konto hat diese Rolle hier schon.",
    "Unknown role.": "Unbekannte Rolle.",

    "A role with this name already exists.": "Eine Rolle mit diesem Namen gibt es schon.",
    "An administrator account cannot be a subject account.":
        "Ein Konto mit Administratorrechten kann kein Probandenkonto sein.",
    "The administrator role cannot be changed.": "Die Rolle „Administrator“ lässt sich nicht ändern.",
    "The administrator role cannot be deleted.": "Die Rolle „Administrator“ lässt sich nicht löschen.",
    "The administrator role is what you already see.": "Sie sehen die App schon mit der Rolle „Administrator“.",
    "The last administrator cannot lose the administrator rights.":
        "Das letzte Konto mit Administratorrechten muss diese Rechte behalten.",
    "You cannot deactivate your own account.": "Sie können Ihr eigenes Konto nicht deaktivieren.",
    "This account is deactivated.": "Dieses Konto ist deaktiviert.",
    "This account is already linked to another subject.": "Dieses Konto gehört schon zu einem anderen Probanden.",
    "This user name is already taken.": "Diesen Benutzernamen gibt es schon.",
    "The name is too long (at most 150 characters).": "Der Name ist zu lang (höchstens 150 Zeichen).",
    "The current password is wrong.": "Das aktuelle Passwort stimmt nicht.",
    "The new password must differ from the old one.": "Das neue Passwort muss sich vom alten unterscheiden.",
    "The password is wrong.": "Das Passwort stimmt nicht.",
    "User name or password is wrong.": "Benutzername oder Passwort ist falsch.",
    "PIN or password is wrong.": "PIN oder Passwort ist falsch.",
    "Too many failed attempts. Try again in {0} s.": "Zu viele Fehlversuche. Bitte versuchen Sie es in {0} s noch einmal.",
    "An account already exists.": "Es gibt schon ein Konto.",
    "The PIN must have 4 to 8 digits.": "Die PIN muss 4 bis 8 Ziffern haben.",
    "Unknown language.": "Unbekannte Sprache.",
    "Enter a valid e-mail address.": "Bitte eine gültige E-Mail-Adresse eingeben.",
    "Enter an address or add one to your account first.":
        "Bitte eine Adresse eingeben oder zuerst eine in Ihrem Konto hinterlegen.",
    "Unknown mail template {0}": "Unbekannte E-Mail-Vorlage {0}",

    "Subject accounts may only use \"My data\".": "Probandenkonten können nur „Meine Daten“ benutzen.",
    "The subject has no account.": "Der Proband hat kein Konto.",
    "This subject already has an account.": "Dieser Proband hat schon ein Konto.",
    "This subject has no account.": "Dieser Proband hat kein Konto.",
    "This session is not released for self entry.": "Diese Sitzung ist nicht zum Selbstausfüllen freigegeben.",

    "Choose a session.": "Bitte eine Sitzung wählen.",
    "Unknown session.": "Unbekannte Sitzung.",
    "Something is already stored for this session. It can only be deleted.":
        "Zu dieser Sitzung ist schon etwas gespeichert. Sie lässt sich nur noch löschen.",
    "Type the subject identifier to confirm deleting this session.":
        "Geben Sie die Kennung des Probanden ein, um das Löschen dieser Sitzung zu bestätigen.",
    "Use 'COMPLETED' or 'STOPPED'.": "Erlaubt sind „COMPLETED“ (abgeschlossen) oder „STOPPED“ (abgebrochen).",
    "Provide 'phase' or 'event_group' and 'page_group'.": "Bitte einen Termin angeben (oder Gruppe und Termin).",
    "Provide 'phase' or both 'event_group_id' and 'target_page_group_id'.":
        "Bitte einen Termin angeben (oder Gruppe und Termin).",
    "This entry was not found. It may have been deleted in the meantime.":
        "Der Eintrag wurde nicht gefunden. Vielleicht wurde er inzwischen gelöscht.",
    "This add-on is not part of the session.": "Dieses Add-on gehört nicht zu dieser Sitzung.",
    "This component is not meant for uploading a recording.": "Dieser Baustein ist nicht für den Upload einer Aufnahme gedacht.",
    "This upload component is not part of the appointment of this session.":
        "Dieser Baustein für den Upload gehört nicht zum Termin dieser Sitzung.",
    "This document is confirmed by the study team.": "Dieses Dokument bestätigt das Studienteam.",
    "This document is not part of the session.": "Dieses Dokument gehört nicht zu dieser Sitzung.",
    "This form component is not part of the session.": "Dieses Formular gehört nicht zu dieser Sitzung.",
    "This form is filled in by the study team.": "Dieses Formular füllt das Studienteam aus.",
    "Expected a component id.": "Erwartet wird die Nummer eines Bausteins.",
    "Expected 'new' or 'link'.": "Erwartet wird „new“ (neu) oder „link“ (verknüpfen).",

    "A device setup needs its planned device configuration.":
        "Ein Geräte-Setup braucht die geplante Einstellung des Geräts.",
    "This device is already assigned.": "Dieses Gerät ist schon zugeordnet.",
    "This device is not among the devices of the study.": "Dieses Gerät gehört nicht zu den Geräten der Studie.",
    "This device is assigned to a different study.": "Dieses Gerät ist einer anderen Studie zugeordnet.",
    "Provide 'device_from_pool' or 'master_device_id' (with 'event_group_id').":
        "Bitte ein Gerät der Studie angeben (oder ein Gerät mit seiner Gruppe).",
    "This device configuration belongs to a different appointment than the session.":
        "Diese Geräteeinstellung gehört zu einem anderen Termin als die Sitzung.",
    "This device setup belongs to a different session.": "Dieses Geräte-Setup gehört zu einer anderen Sitzung.",
    "This device setup belongs to another session.": "Dieses Geräte-Setup gehört zu einer anderen Sitzung.",

    "A document needs a category.": "Ein Dokument braucht eine Kategorie.",
    "Choose a document (e.g. a PDF) from the media library.":
        "Bitte ein Dokument (z. B. ein PDF) aus der Mediathek wählen.",
    "Choose a playlist.": "Bitte eine Playlist wählen.",
    "The course of a presentation must be a set of switches.":
        "Die Einstellungen zum Ablauf der Präsentation sind nicht lesbar.",
    "The transition may take 0 to {0} seconds.": "Der Übergang darf 0 bis {0} Sekunden dauern.",
    "Choose an image, audio or video file from the media library.":
        "Bitte ein Bild, eine Audio- oder Videodatei aus der Mediathek wählen.",
    "Only images, audio and video can be shown in the session.":
        "In der Sitzung lassen sich nur Bilder, Audio und Video zeigen.",
    "Invalid JSON format for parameters.": "Die Einstellungen sind kein gültiges JSON.",
    "Cannot delete {0}: still referenced.": "{0} lässt sich nicht löschen: Es wird noch verwendet.",
    "Locked by: {0}": "Gesperrt durch: {0}",
    "{0} #{1} does not exist.": "{0} Nr. {1} gibt es nicht.",

    "A playlist needs at least one stimulus.": "Eine Playlist braucht mindestens einen Stimulus.",
    "Duration cannot be negative.": "Die Dauer kann nicht negativ sein.",
    "Expected {{role: marker id}}.": "Erwartet wird {{Rolle: Marker}}.",
    "Role '{0}' needs a marker id.": "Die Rolle „{0}“ braucht einen Marker.",
    "Role(s) {0} use a marker that is not part of this group.":
        "Diese Rollen verwenden einen Marker, der nicht zur Gruppe gehört: {0}.",
    "Marker '{0}' is not part of marker group '{1}'.": "Der Marker „{0}“ gehört nicht zur Markergruppe „{1}“.",
    "Marker value '{0}' is used twice ('{1}' and '{2}'). The recording could not tell them apart.":
        "Der Markerwert „{0}“ kommt zweimal vor („{1}“ und „{2}“). Die Aufnahme könnte sie nicht unterscheiden.",
    "Unknown role '{0}'. Roles: {1}.": "Unbekannte Rolle „{0}“. Möglich: {1}.",
    "Value '{0}' is already used by '{1}' in marker group '{2}'.":
        "Der Wert „{0}“ gehört schon zu „{1}“ in der Markergruppe „{2}“.",

    "'{0}' is not in the LSL folder (any more).": "„{0}“ liegt nicht (mehr) im LSL-Ordner.",
    "Only XDF, CSV, BDF and EDF files can be imported.": "Es lassen sich nur XDF-, CSV-, BDF- und EDF-Dateien übernehmen.",
    "The file cannot be read as a recording: {0}": "Die Datei lässt sich nicht als Aufnahme lesen: {0}",
    "Only a file name from the list is allowed.": "Erlaubt ist nur ein Dateiname aus der Liste.",
    "The file cannot be read as XDF: {0}": "Die Datei lässt sich nicht als XDF lesen: {0}",
    "The file is still being written (is LabRecorder still recording?).":
        "Die Datei wird noch geschrieben (nimmt LabRecorder noch auf?).",
    "This recording has been stopped.": "Diese Aufnahme ist beendet.",
    "This session now belongs to another subject. Your last entries are not saved yet.":
        "Diese Sitzung gehört jetzt einem anderen Probanden. Ihre letzten Eingaben sind noch nicht gespeichert.",
    "Something about these sessions has changed in the meantime. Nothing was assigned. Please look at the list again.":
        "An diesen Sitzungen hat sich inzwischen etwas geändert. Es wurde nichts zugeordnet. "
        "Bitte sehen Sie noch einmal in die Liste.",
    "Another file arrived here at the same moment and was kept. Look at it, then upload yours again if needed.":
        "Im selben Augenblick ist hier eine andere Datei angekommen, sie wurde behalten. Sehen Sie sie an und laden Sie Ihre "
        "bei Bedarf noch einmal hoch.",
    "The previous file '{0}' of this slot could not be replaced (is it open in another program?): {1}":
        "Die bisherige Datei „{0}“ ließ sich nicht ersetzen (ist sie noch in einem anderen Programm geöffnet?): {1}",
    "This recording has no file.": "Zu dieser Aufnahme gibt es keine Datei.",
    "This recording has no signals the app can read.":
        "In dieser Datei findet die App keine Signale, die sie lesen kann.",
    "The file of this recording was not found.": "Die Datei dieser Aufnahme wurde nicht gefunden.",
    "At most {0} samples per request.": "Höchstens {0} Messwerte auf einmal.",
    "Expected a list of samples.": "Erwartet wird eine Liste von Messwerten.",
    "The file has no marker column (e.g. TRIG).": "Die Datei hat keine Markerspalte (z. B. TRIG).",
    "The file is empty.": "Die Datei ist leer.",
    "Sampling rate must be between 1 and 100000 Hz.": "Die Abtastrate muss zwischen 1 und 100000 Hz liegen.",
    "Tolerance must be between 1 and 5000 ms.": "Die Toleranz muss zwischen 1 und 5000 ms liegen.",
    "Choose a study.": "Bitte eine Studie wählen.",
    "channel must be a number.": "Der Kanal muss eine Zahl sein.",
    "unknown measure or band.": "Unbekanntes Maß oder Frequenzband.",
    "This frequency band does not exist any more. Please choose another one.":
        "Dieses Frequenzband gibt es nicht mehr. Bitte ein anderes wählen.",
    "min_seconds must be a whole number.": "min_seconds muss eine ganze Zahl sein.",
    "a marker stream has no values": "Ein Markerstream hat keine Messwerte.",
    "a marker stream has no values to draw": "Ein Markerstream hat keine Werte zum Zeichnen.",
    "at most {0} channels at once": "Höchstens {0} Kanäle auf einmal.",
    "band power needs a regularly sampled stream with at least {0} Hz (this one: {1} Hz)":
        "Die Bandleistung braucht einen gleichmäßig abgetasteten Stream mit mindestens {0} Hz (dieser: {1} Hz).",
    "channel {0} does not exist (the stream has {1})": "Den Kanal {0} gibt es nicht (der Stream hat {1}).",
    "choose a stream": "Bitte einen Stream wählen.",
    "invalid channel '{0}'": "Ungültiger Kanal „{0}“.",
    "invalid marker stream '{0}'": "Ungültiger Markerstream „{0}“.",
    "invalid window length '{0}'": "Ungültige Fensterlänge „{0}“.",
    "invalid {0} '{1}'": "Ungültiger Wert für {0}: „{1}“.",
    "stream {0} is not a marker stream of this file": "Stream {0} ist kein Markerstream dieser Datei.",
    "stream {0} is not in the file": "Stream {0} ist nicht in der Datei.",
    "stream {0}: EEG without a fixed sampling rate cannot be exported":
        "Stream {0}: EEG ohne feste Abtastrate lässt sich nicht exportieren.",
    "stream {0}: format {1} cannot be exported as numbers":
        "Stream {0}: Das Format {1} lässt sich nicht als Zahlen exportieren.",
    "stream {0}: no samples": "Stream {0}: keine Messwerte.",
    "the end of the time window must be after its start": "Das Ende des Zeitfensters muss nach seinem Anfang liegen.",
    "the stream has no channels": "Der Stream hat keine Kanäle.",
    "The file is damaged: {0} values cannot be read.":
        "Die Datei ist beschädigt: {0} Werte lassen sich nicht lesen.",
    "{0} values of the file could not be read (damaged file)":
        "{0} Werte der Datei ließen sich nicht lesen (beschädigte Datei).",
    "“{0}” has no end marker in the recording (presentation stopped?) and does not count for the condition":
        "In der Aufnahme fehlt der Endmarker von „{0}“ (Präsentation abgebrochen?). Der Stimulus zählt nicht für die Bedingung.",
    "“{0}” was stopped and also shown completely, stopped runs do not count":
        "„{0}“ wurde abgebrochen und auch vollständig gezeigt. Abgebrochene Durchläufe zählen nicht mit.",
    "{0} complete runs of “{1}”": "{0} vollständige Durchläufe von „{1}“",
    "{0} stopped runs of “{1}”": "{0} abgebrochene Durchläufe von „{1}“",
    "{0} files of this session hold the same stimuli": "{0} Dateien dieser Sitzung enthalten dieselben Stimuli",
    "{0}, both count": "{0}, beide zählen.",
    "{0}, all count": "{0}, alle zählen.",
    "{0}: no value for “{1}” ({2}, {3})": "{0}: Kein Wert für „{1}“ ({2}, {3}).",
    "{0} and {1} more": "{0} und {1} weitere",
    "for some stimuli the transition is as long as the stimulus (or somebody clicked on early), so the whole stimulus "
    "counts there, from start to end":
        "Bei einigen Stimuli ist die Übergangszeit so lang wie der Stimulus (oder es wurde vorzeitig weitergeklickt). "
        "Deshalb zählt dort der ganze Stimulus vom Start bis zum Ende.",
    "only the first {0} markers of the file are used": "Es zählen nur die ersten {0} Marker der Datei.",
    "only the first {0} files were evaluated": "Ausgewertet wurden nur die ersten {0} Dateien.",
    "{0} has no channel {1}": "{0} hat keinen Kanal {1}.",
    "the file holds {0} streams of this type; {1} was evaluated, not {2}":
        "Die Datei enthält {0} Streams dieser Art. Ausgewertet wurde {1}, nicht {2}.",
    "{0}: no stream footer (recording not stopped properly?)":
        "{0}: Der Abschluss des Streams fehlt (Aufnahme nicht richtig beendet?).",
    "{0}: no footer and file too large to count the samples":
        "{0}: Der Abschluss des Streams fehlt, und die Datei ist zu groß zum Zählen der Werte.",
    "{0}: damaged samples ({1})": "{0}: beschädigte Messwerte ({1})",
    "samples of an unknown stream {0}": "Messwerte eines unbekannten Streams {0}.",
    "last chunk is incomplete (byte {0}); recording probably interrupted":
        "Der letzte Abschnitt ist unvollständig (Byte {0}), die Aufnahme wurde vermutlich unterbrochen.",
    "invalid chunk at byte {0}; everything before was read":
        "Ungültiger Abschnitt bei Byte {0}. Alles davor wurde gelesen.",
    "file ends unexpectedly ({0}); everything before was read":
        "Die Datei endet unerwartet ({0}). Alles davor wurde gelesen.",
    "the file ends early: {0} of {1} data blocks are missing (copy or recording interrupted?)":
        "Die Datei endet zu früh: {0} von {1} Datenblöcken fehlen (Kopieren oder Aufnahme abgebrochen?).",
    "the stream is too long for the band power here (more than {0} samples); use the analysis script":
        "Der Stream ist für die Bandleistung hier zu lang (mehr als {0} Messwerte). Bitte das Auswertungsskript "
        "verwenden.",
    "the window length must be 1, 2 or 4 seconds": "Die Fensterlänge muss 1, 2 oder 4 Sekunden sein.",
    "numpy is not installed (folder backend: venv\\Scripts\\python.exe -m pip install -r requirements.txt)":
        "numpy ist nicht installiert (im Ordner backend: venv\\Scripts\\python.exe -m pip install -r "
        "requirements.txt).",
    "the file does not say how many values there are per second":
        "In der Datei steht nicht, wie viele Werte es pro Sekunde gibt. Eine Spalte mit der Zeit als Zahl (Sekunden oder "
        "Millisekunden) würde genügen.",
    "the file has no values": "Die Datei enthält keine Messwerte.",
    "the header of the file is damaged": "Der Kopf der Datei ist beschädigt.",
    "the file cannot be read: {0}": "Die Datei lässt sich nicht lesen: {0}",
    "The file cannot be read: {0}": "Die Datei lässt sich nicht lesen: {0}",
    "no EEG columns": "Keine EEG-Spalten.",
    "not an XDF file (the file does not start with 'XDF:')":
        "Keine XDF-Datei (die Datei beginnt nicht mit „XDF:“).",
    "file ends inside a chunk header": "Die Datei endet mitten in einem Abschnitt (beschädigt oder unvollständig).",
    "invalid chunk length field ({0}) at byte {1}": "Ungültige Abschnittslänge ({0}) bei Byte {1}.",
    "invalid length field ({0})": "Ungültiges Längenfeld ({0}).",
    "invalid timestamp field ({0})": "Ungültiges Zeitstempelfeld ({0}).",
    "no streams": "In der Datei sind keine Signale.",
    "truncated length field": "Abgeschnittenes Längenfeld (Datei unvollständig).",
    "truncated samples chunk": "Abgeschnittene Messwerte (Datei unvollständig).",
    "unknown channel format {0}": "Unbekanntes Kanalformat {0}.",

    "There is no backup with this name.": "Eine Sicherung mit diesem Namen gibt es nicht.",
    "Not enough free disk space for the backup.": "Für die Sicherung ist nicht genug Platz auf dem Laufwerk.",
    "A backup is being written right now. Please wait a moment.":
        "Gerade wird eine Sicherung geschrieben. Bitte einen Moment warten.",
    "The backup could not be written: {0}": "Die Sicherung ließ sich nicht schreiben: {0}",
    "Only backups made by hand can be deleted here.": "Hier lassen sich nur von Hand erstellte Sicherungen löschen.",
    "This backup is scheduled to be restored. Cancel the restore first.":
        "Diese Sicherung ist zum Zurückspielen vorgemerkt. Bitte zuerst die Vormerkung aufheben.",
    "Type the name of the backup to confirm the restore.":
        "Bitte zur Bestätigung den Namen der Sicherung eintippen.",

    "Choose a CSV or Excel file.": "Bitte eine CSV- oder Excel-Datei wählen.",
    "Unknown import.": "Unbekannter Import.",
    "Choose one of: {0}.": "Bitte eines davon wählen: {0}.",
    "Expected a list of ids.": "Erwartet wird eine Liste von Nummern.",
    "Expected a whole number.": "Erwartet wird eine ganze Zahl.",
    "{0} must be a whole number.": "{0} muss eine ganze Zahl sein.",
    "\"{0}\" must be {1}, not \"{2}\".": "„{0}“ muss {1} sein, nicht „{2}“.",
    "the number of a record": "die Nummer eines Eintrags",
    "given (the number of a record)": "die Nummer eines Eintrags",
    "a list of record numbers": "eine Liste mit Nummern von Einträgen",
    "a text": "ein Text",
    "\"subject\" or \"session\"": "„subject“ oder „session“",
    "a list of rules ({{definition, operator, value}})": "eine Liste von Bedingungen ({{definition, operator, value}})",

    "The password needs at least {0} characters.": "Das Passwort braucht mindestens {0} Zeichen.",
    "The password needs at least one digit.": "Das Passwort braucht mindestens eine Ziffer.",
    "The password needs upper and lower case letters.": "Das Passwort braucht Groß- und Kleinbuchstaben.",
    "The password needs at least one special character (e.g. ! ? # %).":
        "Das Passwort braucht mindestens ein Sonderzeichen (z. B. ! ? # %).",
    "The user name needs at least {0} characters.": "Der Benutzername braucht mindestens {0} Zeichen.",
    "Expected an object of settings.": "Erwartet werden Einstellungen als Objekt.",
    "Unknown setting.": "Unbekannte Einstellung.",
    "Allowed: {0}.": "Möglich: {0}.",
    "'{0}': '{1}' cannot be combined with other options.": "„{0}“: „{1}“ lässt sich nicht mit anderen Antworten kombinieren.",
    "Not an option of this question: {0}.": "Unbekannte Antwortmöglichkeit: {0}.",
    "At least one option must stay combinable.": "Mindestens eine Antwort muss mit anderen kombinierbar bleiben.",
    "This is not a form file of the EEG Framework.": "Das ist keine Formulardatei des EEG Frameworks.",
    "This form file comes from a newer version of the EEG Framework. Please update first.":
        "Diese Formulardatei stammt aus einer neueren Version des EEG Frameworks. Bitte zuerst aktualisieren.",
    "The form in the file has no name.": "Das Formular in der Datei hat keinen Namen.",
    "The form in the file has no questions.": "Das Formular in der Datei hat keine Fragen.",
    "A form file holds at most {0} questions.": "Eine Formulardatei enthält höchstens {0} Fragen.",
    "Questions that cannot be imported: {0}": "Fragen, die sich nicht übernehmen lassen: {0}",
    "A form file has at most 2 MB.": "Eine Formulardatei ist höchstens 2 MB groß.",
    "Form not found.": "Formular nicht gefunden.",
    "Allowed: {0}-{1}.": "Möglich: {0} bis {1}.",
    "Expected a list of tour ids.": "Erwartet wird eine Liste von Rundgängen.",
    "Choose one or more of: {0}.": "Bitte eine oder mehrere davon wählen: {0}.",
    "Unknown template '{0}'.": "Unbekannte Vorlage „{0}“.",
    "the buffer around a disturbance must be a number of seconds": "Der Puffer um eine Störung muss eine Zahl in Sekunden sein.",
    "the buffer around a disturbance must lie between 0 and {0} seconds":
        "Der Puffer um eine Störung muss zwischen 0 und {0} Sekunden liegen.",
    "Unknown experiment '{0}'.": "Unbekanntes Experiment „{0}“.",
    "The code of the task '{0}' is missing.": "Der Code der Aufgabe „{0}“ fehlt.",
    "The task '{0}' is not a valid add-on: {1}": "Die Aufgabe „{0}“ ist kein gültiges Add-on: {1}",
    "Missing right to edit the areas of these templates.":
        "Für diese Vorlagen fehlt das Recht zum Bearbeiten der jeweiligen Bereiche.",
    "An experiment needs the rights to edit studies and forms.":
        "Für ein Experiment brauchen Sie die Rechte, Studien und Formulare zu bearbeiten.",
    "The component type {0} is missing (migration 0002).": "Der Bausteintyp {0} fehlt (Migration 0002).",
    "At most {0} media files.": "Höchstens {0} Mediendateien.",
    "Add-ons can only get images and audio files of the media library.":
        "Add-ons können nur Bilder und Töne aus der Mediathek bekommen.",
    "This computer already works with its own database.": "Dieser Rechner arbeitet schon mit seiner eigenen Datenbank.",
    "This computer already works with the server.": "Dieser Rechner arbeitet schon mit dem Server.",
    "Unknown action.": "Unbekannte Aktion.",
    "Not every row arrived: {0}": "Nicht jede Zeile ist angekommen: {0}",
    "A name is required.": "Bitte einen Namen eingeben.",
    "The steps must be a list.": "Die Bausteine müssen eine Liste sein.",
    "At most {0} blocks.": "Höchstens {0} Bausteine.",
    "The analysis is too large.": "Die Analyse ist zu groß.",
    "Block {0}: unknown type.": "Baustein {0}: unbekannte Art.",
    "The data source comes first, and only once.": "Die Datenquelle steht an erster Stelle und kommt nur einmal vor.",
    "Your role may not add add-ons with access to recordings.":
        "Mit Ihrer Rolle dürfen Sie keine Add-ons mit Zugriff auf Aufnahmen hinzufügen.",
    "This question no longer exists.": "Diese Frage gibt es nicht mehr.",
    "This recording does not exist (any more).": "Diese Aufnahme gibt es nicht (mehr).",
    "This signal is not in the recording (any more).": "Dieses Signal steckt nicht (mehr) in der Aufnahme.",
    "Unknown recording.": "Diese Aufnahme gibt es nicht.",
    "numpy is not installed.": "numpy ist nicht installiert.",
    "{0} is not the expected file.": "{0} ist nicht die erwartete Datei.",
    "{0} is damaged.": "{0} ist beschädigt.",
    "The package is being downloaded right now.": "Das Paket wird gerade geladen.",
    "This file is not a Python package of the EEG Framework.": "Diese Datei ist kein Python-Paket des EEG Frameworks.",
    "The package belongs to another version of the EEG Framework.":
        "Das Paket gehört zu einer anderen Fassung des EEG Frameworks.",
    "The Python package is not installed.": "Das Python-Paket ist nicht installiert.",
    "The library '{0}' is not part of the Python package.": "Die Bibliothek „{0}“ gehört nicht zum Python-Paket.",
    "action: download, cancel, remove or a file.": "action: download, cancel, remove oder eine Datei.",
    "The pictures must be lists per block.": "Die Bilder müssen je Baustein eine Liste sein.",
    "Too many or too large pictures.": "Zu viele oder zu große Bilder.",
    "Every picture must be an object.": "Jedes Bild muss ein Objekt sein.",
    "Only pictures (PNG, JPEG, WebP, SVG) are allowed.": "Erlaubt sind nur Bilder (PNG, JPEG, WebP, SVG).",
    "The recording is too long (more than {0} values).": "Die Aufnahme ist zu lang (mehr als {0} Messwerte).",
    "Only the author can change or delete this. Make a copy instead.":
        "Nur wer es angelegt hat, kann es ändern oder löschen. Legen Sie stattdessen eine Kopie an.",
    "A title is required.": "Bitte einen Titel eingeben.",
    "The study ends before it begins.": "Die Studie endet vor ihrem Beginn.",
    "The date of birth lies in the future.": "Das Geburtsdatum liegt in der Zukunft.",
    "The content is nested too deeply.": "Der Inhalt ist zu tief verschachtelt.",
    "The request is too large.": "Die Anfrage ist zu groß.",
    "The year must lie between 1900 and 2199.": "Das Jahr muss zwischen 1900 und 2199 liegen.",
    "Expected an object ({{...}}).": "Erwartet wird ein Objekt ({{...}}).",
    "An entry stays in its study.": "Ein Eintrag lässt sich nicht in eine andere Studie verschieben.",
    "An entry stays where it was recorded.": "Ein Eintrag bleibt dort, wo er erfasst wurde.",
    "A session shows this file, so it stays as it is.": "Eine Sitzung zeigt diese Datei, darum bleibt sie, wie sie ist.",
    "A band starts at 0 Hz or higher and ends above its start.":
        "Ein Frequenzband beginnt bei 0 Hz oder höher und endet über seinem Anfang.",
    "The right \"studies: view\" is missing.": "Dafür fehlt Ihnen das Recht „Studien: Ansehen“.",
    "Only administrators may change the account of an administrator.":
        "Das Konto eines Administrators können nur Administratoren ändern.",
    "This account has rights you do not have yourself. Only somebody with at least these rights can change it.":
        "Dieses Konto hat Rechte, die Sie selbst nicht haben. Ändern kann es nur jemand mit mindestens diesen Rechten.",
    "The guide has no text yet.": "Die Anleitung hat noch keinen Text.",
    "The guide is too long: at most {0} characters.": "Die Anleitung ist zu lang: höchstens {0} Zeichen.",
    "At most {0} guides.": "Höchstens {0} Anleitungen.",
    "The tests can only be started at the computer the EEG Framework runs on.":
        "Die Tests lassen sich nur an dem Rechner starten, auf dem das EEG Framework läuft.",
    "This copy contains no tests. They belong to the project folder.":
        "Diese Fassung enthält keine Tests. Sie gehören zum Projektordner.",
    "The test page did not start.": "Die Testseite ließ sich nicht starten.",
    "tools/support_package.py is missing in this copy.": "In dieser Fassung fehlt tools/support_package.py.",
    "action must be create, reset or delete.": "action muss create, reset oder delete sein.",
    "The demo study exists already.": "Die Beispielstudie gibt es schon.",
    "These names are already in the database, but they do not belong to the demo study:\n  {0}\nThe demo study was not created, "
    "so that no data of yours is taken over or deleted with it later. Please rename these entries and try again.":
        "Diese Namen gibt es in der Datenbank schon, sie gehören aber nicht zur Beispielstudie:\n  {0}\nDie Beispielstudie "
        "wurde nicht angelegt, damit keine eigenen Daten übernommen oder später mitgelöscht werden. Bitte benennen Sie diese "
        "Einträge um und versuchen Sie es noch einmal.",
    "Column": "Spalte",
    "Meaning": "Bedeutung",
    "Form": "Formular",
    "Question": "Frage",
    "Type of answer": "Art der Antwort",
    "Possible values": "Mögliche Werte",
    "Empty cell": "Leeres Feld",
    "Table": "Tabelle",
    "Whole number": "Ganze Zahl",
    "Number": "Zahl",
    "Yes or no": "Ja oder Nein",
    "Scale": "Skala",
    "Single choice": "Einfachauswahl",
    "Ranking": "Rangfolge",
    "Multiple choice": "Mehrfachauswahl",
    "Date": "Datum",
    "Date and time": "Datum und Uhrzeit",
    "YYYY-MM-DD": "JJJJ-MM-TT",
    "YYYY-MM-DD HH:MM": "JJJJ-MM-TT HH:MM",
    "to": "bis",
    "from": "ab",
    "up to": "bis",
    "Not answered or not asked in this session": "Nicht beantwortet oder in dieser Sitzung nicht gefragt",
    "Not answered, not asked or no session for this appointment":
        "Nicht beantwortet, nicht gefragt oder keine Sitzung zu diesem Termin",
    "No session for this appointment": "Keine Sitzung zu diesem Termin",
    "Without an answer there is no row": "Ohne Antwort gibt es keine Zeile",
    "Identifier of the subject": "Kennung des Probanden",
    "Study": "Studie",
    "Group of the study": "Gruppe der Studie",
    "Gender": "Geschlecht",
    "F = female, M = male, O = other": "F = weiblich, M = männlich, O = divers",
    "Not entered": "Nicht eingetragen",
    "None": "Keine",
    "No notes": "Keine Notizen",
    "Number of the session in the app, the same in every table": "Nummer der Sitzung in der App, in allen Tabellen gleich",
    "Position of the appointment in the group (1 = first)": "Platz des Termins in der Gruppe (1 = erster)",
    "Appointment": "Termin",
    "Start of the session": "Beginn der Sitzung",
    "Age in years on the day of the session": "Alter in Jahren am Tag der Sitzung",
    "Date of birth not entered": "Geburtsdatum nicht eingetragen",
    "Location": "Standort",
    "Notes on the session": "Notizen zur Sitzung",
    "Number of device setups in the session": "Zahl der Geräte-Setups in der Sitzung",
    "Number of recordings in the session": "Zahl der Aufnahmen in der Sitzung",
    "Documents the subject confirmed as read, with the time": "Dokumente, die der Proband als gelesen bestätigt hat, mit Uhrzeit",
    "Time at which the questionnaire for at home was filled in": "Zeitpunkt, zu dem der Fragebogen für zu Hause ausgefüllt wurde",
    "Not filled in at home": "Nicht zu Hause ausgefüllt",
    "Age in years on the day of the first session in this file": "Alter in Jahren am Tag der ersten Sitzung in dieser Datei",
    "Number of sessions of the subject in this file": "Zahl der Sitzungen des Probanden in dieser Datei",
    "Form, with the component or the page if it is used more than once":
        "Formular, bei mehrfacher Verwendung mit Baustein oder Seite",
    "Component of the study in which the form is used": "Baustein der Studie, in dem das Formular steht",
    "Added by hand, without a component": "Von Hand ergänzt, ohne Baustein",
    "Type of the answer": "Art der Antwort",
    "Answer. Multiple choice and ranking are a list in square brackets, a ranking begins with the first place":
        "Antwort. Mehrfachauswahl und Rangfolge stehen als Liste in eckigen Klammern, eine Rangfolge beginnt mit dem ersten "
        "Platz",
    "Where the answer comes from": "Woher die Antwort kommt",
    "runner = answered in the session, manual = added by hand, home = questionnaire for at home, read back and not changed since":
        "runner = in der Sitzung beantwortet, manual = von Hand ergänzt, home = Fragebogen für zu Hause, eingelesen und seitdem "
        "nicht geändert",
    "Device": "Gerät",
    "Time of the device setup": "Zeitpunkt des Geräte-Setups",
    "Number of planned channels": "Zahl der geplanten Kanäle",
    "Number of channels rated as good": "Zahl der als gut bewerteten Kanäle",
    "Number of channels not rated as good": "Zahl der nicht als gut bewerteten Kanäle",
    "Names of the channels that are not good": "Namen der Kanäle, die nicht gut sind",
    "Settings of the device in this session": "Einstellungen des Geräts in dieser Sitzung",
    "Place in the appointment to which the recording belongs": "Platz im Termin, zu dem die Aufnahme gehört",
    "Not assigned to a place": "Keinem Platz zugeordnet",
    "Type of the recording": "Art der Aufnahme",
    "EEG, HEART_RATE, LSL, GENERIC = document or other": "EEG, HEART_RATE = Puls, LSL, GENERIC = Dokument oder Sonstiges",
    "Category of a document": "Kategorie eines Dokuments",
    "Name of the file": "Name der Datei",
    "Place of the file in this ZIP file": "Platz der Datei in dieser ZIP-Datei",
    "Description": "Beschreibung",
    "Signals in the recording: name, channels, sampling rate, duration":
        "Signale in der Aufnahme: Name, Kanäle, Abtastrate, Dauer",
    "Not a file with signals": "Keine Datei mit Signalen",
    "Number of the pulse or signal recording": "Nummer der Puls- oder Signalaufnahme",
    "Kind of signal, e.g. heart rate": "Art des Signals, z. B. Herzfrequenz",
    "Unit": "Einheit",
    "Source of the signal": "Quelle des Signals",
    "Time of the value on the clock of the lab computer": "Zeitpunkt des Werts nach der Uhr des Laborrechners",
    "Seconds since the start of this recording": "Sekunden seit Beginn dieser Aufnahme",
    "Value": "Wert",
    "Time of the device itself": "Zeit des Geräts selbst",
    "The device sent no time": "Das Gerät hat keine Zeit gesendet",
    "Number of the presentation": "Nummer der Präsentation",
    "Position in the presentation": "Platz in der Präsentation",
    "Time on the clock of the lab computer": "Zeitpunkt nach der Uhr des Laborrechners",
    "Seconds since the start of the presentation": "Sekunden seit Beginn der Präsentation",
    "Kind of entry": "Art des Eintrags",
    "trigger = marker, other values = events of the presentation": "trigger = Marker, andere Werte = Ereignisse der Präsentation",
    "Marker value": "Markerwert",
    "No marker": "Kein Marker",
    "Text of the entry": "Text des Eintrags",
    "Whether the marker was sent": "Ob der Marker gesendet wurde",
    "Time of the same marker in the XDF file": "Zeitpunkt desselben Markers in der XDF-Datei",
    "Not sent over LSL": "Nicht über LSL gesendet",
    "1 = ticked, 0 = not ticked": "1 = angekreuzt, 0 = nicht angekreuzt",
    "1 to {0} (1 = first place)": "1 bis {0} (1 = erster Platz)",
    "true = yes, false = no": "true = ja, false = nein",
    "Rank of the option '{0}'": "Rang der Antwortmöglichkeit „{0}“",
    "Option '{0}' ticked": "Antwortmöglichkeit „{0}“ angekreuzt",
    "Answer to the question": "Antwort auf die Frage",
    "Appointment - Form - Question": "Termin - Formular - Frage",
    "Answers of all appointments side by side, explained under sessions_wide":
        "Antworten aller Termine nebeneinander, erklärt unter sessions_wide",
    "Sessions": "Sitzungen",
    "Subjects": "Probanden",
    "Answers": "Antworten",
    "Explanation of the columns": "Erklärung der Spalten",
    "This export does not fit into an Excel file. Choose CSV.": "Dieser Export passt nicht in eine Excel-Datei. Wählen Sie CSV.",
}

NOT_TEXT = frozenset({'error_code', 'code', 'params', 'blocking_models', 'field', 'fields'})
_PLACEHOLDER = re.compile(r'\{\{|\}\}|\{(\d+)\}')


def _pattern(template):
    parts, last = [], 0
    for match in _PLACEHOLDER.finditer(template):
        parts.append(re.escape(template[last:match.start()]))
        token = match.group(0)
        parts.append(re.escape(token[0]) if token in ('{{', '}}') else '(.*?)')
        last = match.end()
    parts.append(re.escape(template[last:]))
    return re.compile('^' + ''.join(parts) + '$', re.DOTALL)


def fill(template, values):
    return _PLACEHOLDER.sub(lambda m: m.group(0)[0] if m.group(1) is None else values[int(m.group(1))], template)


_EXACT = {fill(english, []): fill(german, []) for english, german in GERMAN.items()
          if not re.search(r'\{\d+\}', english)}
_TEMPLATES = sorted(((_pattern(english), german) for english, german in GERMAN.items()
                     if re.search(r'\{\d+\}', english)), key=lambda item: -len(item[0].pattern))


_POLITE = {
    'Stelle sicher': 'Stellen Sie sicher', 'Gib ein': 'Geben Sie ein', 'Lade ein': 'Laden Sie ein', 'Prüfe den': 'Prüfen Sie den',
    'Nutze stattdessen': 'Verwenden Sie stattdessen', 'Benutze stattdessen': 'Verwenden Sie stattdessen',
}
_INFORMAL = re.compile(rf"(^|\. )({'|'.join(_POLITE)})")


def german_text(text, depth=0):
    if not isinstance(text, str) or depth > 3:
        return text
    stripped = text.strip()
    if stripped in _EXACT:
        return _EXACT[stripped]
    for pattern, german in _TEMPLATES:
        match = pattern.match(stripped)
        if match:
            return fill(german, [german_text(value, depth + 1) for value in match.groups()])
    polite = _INFORMAL.sub(lambda found: found[1] + _POLITE[found[2]], stripped)
    return text if polite == stripped else polite


def translate(data, language=None):
    language = language or translation.get_language() or ''
    if not language.lower().startswith('de'):
        return data
    return _walk(data)


def _walk(value, key=None):
    if key in NOT_TEXT:
        return value
    if isinstance(value, str):
        return german_text(str(value))
    if isinstance(value, list):
        return [_walk(item) for item in value]
    if isinstance(value, dict):
        return {name: _walk(item, name) for name, item in value.items()}
    return value


class ServerMessageMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_template_response(self, request, response):
        if getattr(response, 'status_code', 200) >= 400 and hasattr(response, 'data') and response.data is not None:
            response.data = translate(response.data)
        return response
