#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef RepoUrl
  #error RepoUrl is missing (the address of the git repository)
#endif
#ifndef OutputDir
  #define OutputDir "..\..\build\release"
#endif
#ifndef OutputName
  #define OutputName "EEG-Framework-Dev-Installer"
#endif

[Setup]
AppId={{8F4E2D6A-3B1C-4E5F-9A7D-2C6B8E0F1A34}
AppName=EEG Framework (Entwicklung)
AppVersion={#AppVersion}
AppPublisher=EEG Framework
DefaultDirName={%USERPROFILE}\eeg-framework
DirExistsWarning=no
DisableProgramGroupPage=yes
DisableReadyPage=no
PrivilegesRequired=lowest
Uninstallable=no
CreateUninstallRegKey=no
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
SetupIconFile=..\symbole\installer.ico
Compression=lzma2/max
WizardStyle=modern
ArchitecturesAllowed=x64compatible
MinVersion=10.0
ShowLanguageDialog=yes
VersionInfoVersion={#AppVersion}

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
de.Working=Git, Python, Node.js und das Projekt werden eingerichtet - das Fenster mit der Konsole zeigt, was geschieht ...
en.Working=Git, Python, Node.js and the project are being set up - the window with the console shows what happens ...
de.Failed=Die Einrichtung ist nicht fertig geworden (Code %1). Was fehlte, stand im Fenster mit der Konsole; das Protokoll liegt in:%n%n%2%n%nDie Setup-Datei darf noch einmal gestartet werden - was schon da ist, wird übersprungen.
en.Failed=The setup did not finish (code %1). What was missing was shown in the window with the console; the log is in:%n%n%2%n%nThe setup file may be started again - what is already there is skipped.
de.NotEmpty=Der Ordner ist nicht leer und enthält kein EEG Framework:%n%n%1%n%nBitte einen leeren oder neuen Ordner wählen.
en.NotEmpty=The folder is not empty and holds no EEG Framework:%n%n%1%n%nPlease choose an empty or new folder.

[Files]
Source: "entwicklung.ps1"; Flags: dontcopy

[Code]
function FolderUsable(Folder: String): Boolean;
var
  Found: TFindRec;
begin
  Result := True;
  if not DirExists(Folder) or DirExists(AddBackslash(Folder) + '.git') then
    Exit;
  if FindFirst(AddBackslash(Folder) + '*', Found) then
  try
    repeat
      if (Found.Name <> '.') and (Found.Name <> '..') then
      begin
        Result := False;
        Exit;
      end;
    until not FindNext(Found);
  finally
    FindClose(Found);
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpSelectDir) and not FolderUsable(WizardDirValue) then
  begin
    MsgBox(FmtMessage(CustomMessage('NotEmpty'), [WizardDirValue]), mbError, MB_OK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Log: String;
begin
  if CurStep <> ssPostInstall then
    Exit;
  WizardForm.StatusLabel.Caption := CustomMessage('Working');
  ExtractTemporaryFile('entwicklung.ps1');
  Log := ExpandConstant('{localappdata}\EEG Framework Entwicklung\einrichtung.log');
  if not Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\entwicklung.ps1') +
              '" -Target "' + ExpandConstant('{app}') + '" -Repo "{#RepoUrl}" -Language ' + ActiveLanguage +
              ' -Log "' + Log + '"', '', SW_SHOW, ewWaitUntilTerminated, Code) or (Code <> 0) then
    SuppressibleMsgBox(FmtMessage(CustomMessage('Failed'), [IntToStr(Code), Log]), mbError, MB_OK, IDOK);
end;
