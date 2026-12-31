#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\build\package"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\build\setup"
#endif
#ifndef OutputName
  #define OutputName "EEG-Framework-Setup"
#endif
#ifdef Trial
  #define AppName "EEG Framework Trial"
  #define AppId "{{5E0C1C3A-6C0F-4B7B-9E64-2B7C5F7A9D10}"
  #define Packing "lzma2/fast"
#else
  #define AppName "EEG Framework"
  #define AppId "{{C2A3F3B4-0F1E-4D6C-8B57-6A9D2E4F1B23}"
  #define Packing "lzma2/max"
#endif
#include "common.iss"

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=EEG Framework
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
DisableReadyPage=no
PrivilegesRequired=lowest
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
SetupIconFile=..\icons\installer.ico
UninstallDisplayIcon={app}\tools\icons\app.ico
UninstallDisplayName={#AppName}
Compression={#Packing}
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
AppMutex=EEGFrameworkLaeuft
CloseApplications=no
ShowLanguageDialog=yes
VersionInfoVersion={#AppVersion}
VersionInfoProductName={#AppName}

#ifndef Trial
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
#if DirExists(SourceDir + "\tools\LabRecorder")
Name: "labrecorder"; Description: "{cm:LabRecorderTask}"; GroupDescription: "{cm:Extras}"
#endif
#endif

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Excludes: "\tools\LabRecorder"; Flags: recursesubdirs createallsubdirs ignoreversion
#if DirExists(SourceDir + "\tools\LabRecorder")
  #ifdef Trial
Source: "{#SourceDir}\tools\LabRecorder\*"; DestDir: "{app}\tools\LabRecorder"; Flags: recursesubdirs createallsubdirs ignoreversion
  #else
Source: "{#SourceDir}\tools\LabRecorder\*"; DestDir: "{app}\tools\LabRecorder"; Tasks: labrecorder; Flags: recursesubdirs createallsubdirs ignoreversion
  #endif
#endif

[Run]
Filename: "{app}\python\python.exe"; Parameters: "-E -s ""{app}\tools\installed_app.py"""; WorkingDir: "{app}"; Flags: runhidden; StatusMsg: "{cm:Preparing}"
#ifndef Trial
Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\app_window.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
#endif

#ifndef Trial
#include "uninstall.iss"
#endif
