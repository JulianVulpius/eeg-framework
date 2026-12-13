#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef PackageUrl
  #error PackageUrl is missing (the address of EEG-Framework-windows-x64.zip of this release)
#endif
#ifndef PackageSha256
  #error PackageSha256 is missing (the SHA-256 of that file)
#endif
#ifndef OutputDir
  #define OutputDir "..\..\build\release"
#endif
#ifndef OutputName
  #define OutputName "EEG-Framework-Installer"
#endif
#ifndef PackageMegabytes
  #define PackageMegabytes "?"
#endif
#ifndef OfflineUrl
  #define OfflineUrl "https://github.com"
#endif
#define AppName "EEG Framework"
#define AppId "{{C2A3F3B4-0F1E-4D6C-8B57-6A9D2E4F1B23}"
#include "gemeinsam.iss"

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
SetupIconFile=..\symbole\installer.ico
UninstallDisplayIcon={app}\tools\symbole\app.ico
UninstallDisplayName={#AppName}
Compression=lzma2/max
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

[CustomMessages]
de.Downloading=Das EEG Framework wird heruntergeladen
en.Downloading=Downloading the EEG Framework
de.DownloadingDesc=Version {#AppVersion}, {#PackageMegabytes} MB. Die Datei wird vor der Installation geprüft.
en.DownloadingDesc=Version {#AppVersion}, {#PackageMegabytes} MB. The file is checked before it is installed.
de.DownloadFailed=Das Herunterladen hat nicht geklappt:%n%n%1%n%nOhne Internet hilft die Offline-Setup-Datei (EEG-Framework-Offline-Installer.exe) von der Seite des Projekts:%n%n{#OfflineUrl}
en.DownloadFailed=The download did not work:%n%n%1%n%nWithout internet the offline setup file (EEG-Framework-Offline-Installer.exe) from the page of the project helps:%n%n{#OfflineUrl}
de.Unpacking=Das Programm wird entpackt ...
en.Unpacking=Unpacking the program ...
de.UnpackFailed=Das Programm ließ sich nicht entpacken (Code %1). Bitte die Setup-Datei noch einmal starten oder die Offline-Setup-Datei verwenden. Ihre Daten sind davon nicht betroffen.
en.UnpackFailed=The program could not be unpacked (code %1). Please start the setup file again or use the offline setup file. Your data is not affected.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
#ifdef WithLabRecorder
Name: "labrecorder"; Description: "{cm:LabRecorderTask}"; GroupDescription: "{cm:Extras}"
#endif

[Files]
Source: "entpacken.ps1"; Flags: dontcopy

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-E -s ""{app}\tools\fenster.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DownloadPage: TDownloadWizardPage;

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := True;
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(CustomMessage('Downloading'), CustomMessage('DownloadingDesc'), @OnDownloadProgress);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID <> wpReady then
    Exit;
  DownloadPage.Clear;
  DownloadPage.Add('{#PackageUrl}', 'paket.zip', '{#PackageSha256}');
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      if not DownloadPage.AbortedByUser then
        SuppressibleMsgBox(FmtMessage(CustomMessage('DownloadFailed'), [GetExceptionMessage]), mbCriticalError, MB_OK, IDOK);
      Result := False;
    end;
  finally
    DownloadPage.Hide;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Params: String;
begin
  if CurStep <> ssPostInstall then
    Exit;
  WizardForm.StatusLabel.Caption := CustomMessage('Unpacking');
  ExtractTemporaryFile('entpacken.ps1');
  Params := '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\entpacken.ps1') +
            '" -Archive "' + ExpandConstant('{tmp}\paket.zip') + '" -Target "' + ExpandConstant('{app}') + '"';
#ifdef WithLabRecorder
  if not WizardIsTaskSelected('labrecorder') then
    Params := Params + ' -WithoutLabRecorder';
#else
  Params := Params + ' -WithoutLabRecorder';
#endif
  if not Exec('powershell.exe', Params, '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
  begin
    SuppressibleMsgBox(FmtMessage(CustomMessage('UnpackFailed'), [IntToStr(Code)]), mbCriticalError, MB_OK, IDOK);
    Exit;
  end;
  WizardForm.StatusLabel.Caption := CustomMessage('Preparing');
  Exec(ExpandConstant('{app}\python\python.exe'), '-E -s "' + ExpandConstant('{app}\tools\paket.py') + '"',
       ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and not UninstallSilent then
    MsgBox(FmtMessage(CustomMessage('DataStays'), [ExpandConstant('{localappdata}\EEG Framework\Daten')]), mbInformation, MB_OK);
end;
