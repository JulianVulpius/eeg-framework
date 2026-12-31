#define LabDe "EEG Framework im Labornetz (für Tablets)"
#define LabEn "EEG Framework in the lab network (for tablets)"
#define DataDe "Datenordner öffnen"
#define DataEn "Open the data folder"
#define HelpDe "Hilfepaket erstellen"
#define HelpEn "Create a help package"
#define RemoveDe AppName + " entfernen"
#define RemoveEn "Uninstall " + AppName
#define PinnedFolder "{userappdata}\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"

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

#ifndef Trial
[Dirs]
Name: "{localappdata}\EEG Framework\Daten"; Flags: uninsneveruninstall
#endif

[INI]
Filename: "{app}\sprache.ini"; Section: "Setup"; Key: "Sprache"; String: "{language}"

[InstallDelete]
Type: files; Name: "{app}\backup.bat"
Type: files; Name: "{app}\restore.bat"
Type: files; Name: "{app}\demo_data.bat"
Type: filesandordirs; Name: "{app}\scripts"
Type: filesandordirs; Name: "{app}\backend"
Type: filesandordirs; Name: "{app}\engine"
Type: filesandordirs; Name: "{app}\frontend"
Type: filesandordirs; Name: "{app}\tools"
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\docs"
#ifndef Trial
Type: files; Name: "{group}\{#LabDe}.lnk"
Type: files; Name: "{group}\{#LabEn}.lnk"
Type: files; Name: "{group}\{#DataDe}.lnk"
Type: files; Name: "{group}\{#DataEn}.lnk"
Type: files; Name: "{group}\{#HelpDe}.lnk"
Type: files; Name: "{group}\{#HelpEn}.lnk"
Type: files; Name: "{group}\{#RemoveDe}.lnk"
Type: files; Name: "{group}\{#RemoveEn}.lnk"
#endif

#ifndef Trial
[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\app_window.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\icons\app.ico"
Name: "{group}\{cm:LabNetwork}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\app_window.py"" lan"; WorkingDir: "{app}"; IconFilename: "{app}\tools\icons\app.ico"
Name: "{group}\{cm:DataFolder}"; Filename: "{localappdata}\EEG Framework\Daten"
Name: "{group}\{cm:HelpPackage}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\support_package.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\icons\app.ico"
Name: "{group}\{cm:Remove}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\app_window.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\icons\app.ico"; Tasks: desktopicon
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\app_window.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\icons\app.ico"; Tasks: not desktopicon; Check: StartsVersionOne('{autodesktop}')
Name: "{#PinnedFolder}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\app_window.py"""; WorkingDir: "{app}"; IconFilename: "{app}\tools\icons\app.ico"; Check: StartsVersionOne('{#PinnedFolder}')

[Code]
function StartsVersionOne(const Folder: String): Boolean;
var
  Link: AnsiString;
  Content: String;
begin
  Result := False;
  if not LoadStringFromFile(ExpandConstant(Folder + '\{#AppName}.lnk'), Link) then
    Exit;
  Content := String(Link);
  StringChangeEx(Content, #0, '', True);
  Result := Pos(Lowercase(ExpandConstant('{app}\tools\fenster.py')), Lowercase(Content)) > 0;
end;
#endif

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
#ifndef Trial
Type: filesandordirs; Name: "{localappdata}\eeg-framework-app"
#endif

#include "folders.iss"
