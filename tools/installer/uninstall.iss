[CustomMessages]
de.RemoveTitle=EEG Framework entfernen
en.RemoveTitle=Remove the EEG Framework
de.RemoveHeading=Was soll mit Ihren Daten passieren?
en.RemoveHeading=What should happen to your data?
de.RemoveIntro=Das Programm wird entfernt. Studien, Antworten, Medien und Sicherungen auf diesem Rechner bleiben normalerweise erhalten, damit eine neue Installation sie wiederfindet.
en.RemoveIntro=The program is removed. Studies, answers, media and backups on this computer normally stay, so that a new installation finds them again.
de.RemoveCheck=Auch alle lokalen Daten löschen
en.RemoveCheck=Also delete all local data
de.RemoveFolder=Ordner: %1 (%2)
en.RemoveFolder=Folder: %1 (%2)
de.RemoveServer=Daten auf einem gemeinsamen Server werden nie gelöscht.
en.RemoveServer=Data on a shared server is never deleted.
de.RemoveNext=Weiter
en.RemoveNext=Next
de.RemoveSure=Alle Daten in diesem Ordner werden endgültig gelöscht, auch die Sicherungen darin:%n%n%1%n%nDas lässt sich nicht rückgängig machen. Wirklich löschen?
en.RemoveSure=All data in this folder will be deleted for good, including the backups in it:%n%n%1%n%nThis cannot be undone. Really delete it?
de.DataGone=Alle lokalen Daten wurden gelöscht.
en.DataGone=All local data was deleted.
de.DataLeft=Das Programm wurde entfernt. Einige Dateien ließen sich nicht löschen, vielleicht sind sie noch geöffnet. Bitte löschen Sie den Ordner von Hand:%n%n%1
en.DataLeft=The program was removed. Some files could not be deleted, maybe they are still open. Please delete the folder by hand:%n%n%1

[Code]
var
  DeleteData: Boolean;

function DataFolder: String;
begin
  Result := ExpandConstant('{localappdata}\EEG Framework\Daten');
end;

function FolderSize(const Folder: String): Int64;
var
  Found: TFindRec;
begin
  Result := 0;
  if FindFirst(Folder + '\*', Found) then
  try
    repeat
      if (Found.Name = '.') or (Found.Name = '..') then
        Continue;
      if Found.Attributes and FILE_ATTRIBUTE_REPARSE_POINT <> 0 then
        Continue;
      if Found.Attributes and FILE_ATTRIBUTE_DIRECTORY <> 0 then
        Result := Result + FolderSize(Folder + '\' + Found.Name)
      else
        Result := Result + (Int64(Found.SizeHigh) shl 32) + Found.SizeLow;
    until not FindNext(Found);
  finally
    FindClose(Found);
  end;
end;

function SizeText(const Size: Int64): String;
var
  Tenths: Int64;
begin
  if Size < 1048576 then
    Result := IntToStr((Size + 1023) div 1024) + ' KB'
  else if Size < 1073741824 then
    Result := IntToStr((Size + 524288) div 1048576) + ' MB'
  else
  begin
    Tenths := (Size * 10 + 536870912) div 1073741824;
    if ActiveLanguage = 'de' then
      Result := IntToStr(Tenths div 10) + ',' + IntToStr(Tenths mod 10) + ' GB'
    else
      Result := IntToStr(Tenths div 10) + '.' + IntToStr(Tenths mod 10) + ' GB';
  end;
end;

function AddText(Form: TSetupForm; const Text: String; Left, Top: Integer; Bold: Boolean): TNewStaticText;
begin
  Result := TNewStaticText.Create(Form);
  Result.Parent := Form;
  Result.AutoSize := False;
  Result.WordWrap := True;
  Result.Left := Left;
  Result.Top := Top;
  Result.Width := Form.ClientWidth - Left - ScaleX(20);
  if Bold then
    Result.Font.Style := [fsBold];
  Result.Caption := Text;
  Result.AdjustHeight();
end;

function AskAboutData: Boolean;
var
  Form: TSetupForm;
  Text: TNewStaticText;
  Box: TNewCheckBox;
  Button: TNewButton;
begin
  Result := False;
  Form := CreateCustomForm(ScaleX(460), ScaleY(260), False, True);
  try
    Form.Caption := CustomMessage('RemoveTitle');
    Text := AddText(Form, CustomMessage('RemoveHeading'), ScaleX(20), ScaleY(18), True);
    Text := AddText(Form, CustomMessage('RemoveIntro'), ScaleX(20), Text.Top + Text.Height + ScaleY(8), False);

    Box := TNewCheckBox.Create(Form);
    Box.Parent := Form;
    Box.Left := ScaleX(20);
    Box.Top := Text.Top + Text.Height + ScaleY(16);
    Box.Width := Form.ClientWidth - ScaleX(40);
    Box.Height := ScaleY(20);
    Box.Caption := CustomMessage('RemoveCheck');
    Box.Checked := False;

    Text := AddText(Form, FmtMessage(CustomMessage('RemoveFolder'), [DataFolder, SizeText(FolderSize(DataFolder))]),
                    ScaleX(38), Box.Top + Box.Height + ScaleY(4), False);
    Text := AddText(Form, CustomMessage('RemoveServer'), ScaleX(38), Text.Top + Text.Height + ScaleY(4), False);

    Button := TNewButton.Create(Form);
    Button.Parent := Form;
    Button.Caption := CustomMessage('RemoveNext');
    Button.Width := Form.CalculateButtonWidth([Button.Caption]);
    Button.Height := ScaleY(25);
    Button.Top := Text.Top + Text.Height + ScaleY(20);
    Button.Left := Form.ClientWidth - Button.Width - ScaleX(20);
    Button.ModalResult := mrOk;
    Button.Default := True;
    Form.ClientHeight := Button.Top + Button.Height + ScaleY(16);
    Form.ActiveControl := Button;
    Form.FlipAndCenterIfNeeded(False, nil, False);

    repeat
      Result := (Form.ShowModal() = mrOk) and Box.Checked;
      if not Result then
        Exit;
      if MsgBox(FmtMessage(CustomMessage('RemoveSure'), [DataFolder]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        Exit;
      Box.Checked := False;
    until False;
  finally
    Form.Free();
  end;
end;

procedure RemoveData;
begin
  DelTree(DataFolder, True, True, True);
  RemoveDir(ExtractFileDir(DataFolder));
  if DirExists(DataFolder) then
    MsgBox(FmtMessage(CustomMessage('DataLeft'), [DataFolder]), mbError, MB_OK)
  else
    MsgBox(CustomMessage('DataGone'), mbInformation, MB_OK);
end;

procedure InitializeUninstallProgressForm;
begin
  if not UninstallSilent and DirExists(DataFolder) then
    DeleteData := AskAboutData;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep <> usPostUninstall) or UninstallSilent or not DirExists(DataFolder) then
    Exit;
  if DeleteData then
    RemoveData
  else
    MsgBox(FmtMessage(CustomMessage('DataStays'), [DataFolder]), mbInformation, MB_OK);
end;
