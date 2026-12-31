#ifndef OwnFile
  #define OwnFile "sprache.ini"
#endif
#define PowerShell "{sys}\WindowsPowerShell\v1.0\powershell.exe"

[CustomMessages]
de.NotEmpty=Der Ordner ist nicht leer und enthält kein EEG Framework:%n%n%1%n%nBitte einen leeren oder neuen Ordner wählen.
en.NotEmpty=The folder is not empty and holds no EEG Framework:%n%n%1%n%nPlease choose an empty or new folder.

[Code]
function FolderUsable(const Folder: String): Boolean;
var
  Found: TFindRec;
begin
  Result := True;
  if not DirExists(Folder) or FileOrDirExists(AddBackslash(Folder) + '{#OwnFile}') then
    Exit;
  if CompareText(RemoveBackslash(Folder), RemoveBackslash(WizardForm.PrevAppDir)) = 0 then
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

function FolderProblem: String;
begin
  Result := '';
  if not FolderUsable(WizardDirValue) then
    Result := FmtMessage(CustomMessage('NotEmpty'), [WizardDirValue]);
end;

<event('NextButtonClick')>
function ChecksTheChosenFolder(CurPageID: Integer): Boolean;
begin
  Result := (CurPageID <> wpSelectDir) or (FolderProblem = '');
  if not Result then
    SuppressibleMsgBox(FolderProblem, mbError, MB_OK, IDOK);
end;

<event('PrepareToInstall')>
function ChecksTheFolderAgain(var NeedsRestart: Boolean): String;
begin
  Result := FolderProblem;
end;
