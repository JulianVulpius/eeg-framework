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
#define OwnFile ".git"
#include "ordner.iss"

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
de.Working=Git, Python, Node.js und das Projekt werden eingerichtet. Das Konsolenfenster zeigt, was geschieht ...
en.Working=Git, Python, Node.js and the project are being set up. The console window shows what happens ...
de.Failed=Die Einrichtung ist nicht fertig geworden (Code %1). Was fehlte, stand im Konsolenfenster. Das Protokoll liegt in:%n%n%2%n%nSie können die Setup-Datei noch einmal starten. Was schon da ist, wird übersprungen.
en.Failed=The setup did not finish (code %1). The console window showed what was missing. The log is in:%n%n%2%n%nYou can start the setup file again. What is already there is skipped.

[Files]
Source: "entwicklung.ps1"; Flags: dontcopy

[Code]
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
  if not Exec(ExpandConstant('{#PowerShell}'), '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\entwicklung.ps1') +
              '" -Target "' + ExpandConstant('{app}') + '" -Repo "{#RepoUrl}" -Language ' + ActiveLanguage +
              ' -Log "' + Log + '"', '', SW_SHOW, ewWaitUntilTerminated, Code) or (Code <> 0) then
    SuppressibleMsgBox(FmtMessage(CustomMessage('Failed'), [IntToStr(Code), Log]), mbError, MB_OK, IDOK);
end;
