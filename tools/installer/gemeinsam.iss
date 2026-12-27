#define LabDe "EEG Framework im Labornetz (für Tablets)"
#define LabEn "EEG Framework in the lab network (for tablets)"
#define DataDe "Datenordner öffnen"
#define DataEn "Open the data folder"
#define HelpDe "Hilfepaket erstellen"
#define HelpEn "Create a help package"
#define RemoveDe AppName + " entfernen"
#define RemoveEn "Uninstall " + AppName

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
de.DataFolder={#DataDe}
en.DataFolder={#DataEn}
de.LabNetwork={#LabDe}
en.LabNetwork={#LabEn}
de.HelpPackage={#HelpDe}
en.HelpPackage={#HelpEn}
de.Remove={#RemoveDe}
en.Remove={#RemoveEn}
de.LabRecorderTask=LabRecorder für LSL-Aufnahmen mitinstallieren (kostenlos, MIT-Lizenz)
en.LabRecorderTask=Also install LabRecorder for LSL recordings (free, MIT licence)
de.Extras=Zusätzlich:
en.Extras=Extras:
de.Preparing=Die Installation wird abgeschlossen ...
en.Preparing=Finishing the installation ...
de.DataStays=Das Programm wurde entfernt.%n%nIhre Daten (Datenbank, Medien, Sicherungen) wurden NICHT gelöscht. Sie liegen weiter in:%n%n%1%n%nWenn Sie die Daten nicht mehr brauchen, können Sie diesen Ordner von Hand löschen.
en.DataStays=The program was removed.%n%nYour data (database, media, backups) was NOT deleted. It is still in:%n%n%1%n%nIf you no longer need the data, you can delete this folder by hand.

#ifndef Probe
[Dirs]
Name: "{localappdata}\EEG Framework\Daten"; Flags: uninsneveruninstall
#endif

[INI]
Filename: "{app}\sprache.ini"; Section: "Setup"; Key: "Sprache"; String: "{language}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\backend"
Type: filesandordirs; Name: "{app}\engine"
Type: filesandordirs; Name: "{app}\frontend"
Type: filesandordirs; Name: "{app}\tools"
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\docs"
#ifndef Probe
Type: files; Name: "{group}\{#LabDe}.lnk"
Type: files; Name: "{group}\{#LabEn}.lnk"
Type: files; Name: "{group}\{#DataDe}.lnk"
Type: files; Name: "{group}\{#DataEn}.lnk"
Type: files; Name: "{group}\{#HelpDe}.lnk"
Type: files; Name: "{group}\{#HelpEn}.lnk"
Type: files; Name: "{group}\{#RemoveDe}.lnk"
Type: files; Name: "{group}\{#RemoveEn}.lnk"
#endif

#ifndef Probe
[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\fenster.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\symbole\app.ico"
Name: "{group}\{cm:LabNetwork}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\fenster.py"" netz"; WorkingDir: "{app}"; IconFilename: "{app}\tools\symbole\app.ico"
Name: "{group}\{cm:DataFolder}"; Filename: "{localappdata}\EEG Framework\Daten"
Name: "{group}\{cm:HelpPackage}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\hilfepaket.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\symbole\app.ico"
Name: "{group}\{cm:Remove}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\fenster.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\symbole\app.ico"; Tasks: desktopicon
#endif

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
#ifndef Probe
Type: filesandordirs; Name: "{localappdata}\eeg-framework-app"
#endif

#include "ordner.iss"
