; The Setup program (Inno Setup). Built by packaging/build.py.
; It installs for one Windows user, so no administrator password is needed.
; Songs live in %LOCALAPPDATA%\Worshiply and are kept when Worshiply is updated or removed.

#ifndef Version
  #define Version "1.22.2"
#endif

[Setup]
AppId={{8C0F2E2B-5E3C-4D55-9E0B-3E0F7A1C9B41}
AppName=Worshiply
AppVersion={#Version}
AppVerName=Worshiply {#Version}
AppPublisher=Worshiply
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Worshiply
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; Setup asks to close Worshiply if it is running.
AppMutex=WorshiplyApp
OutputDir=..\release
OutputBaseFilename=Worshiply-Setup-{#Version}
SetupIconFile=worshiply.ico
UninstallDisplayIcon={app}\Worshiply.exe
UninstallDisplayName=Worshiply
WizardStyle=modern
ChangesAssociations=yes
Compression=lzma2/normal
SolidCompression=yes

[Tasks]
Name: "desktopicon"; Description: "Put a Worshiply icon on the desktop"

[InstallDelete]
; Files left over from an older version.
Type: filesandordirs; Name: "{app}\_internal"
; The app was called Nnwom before: take away its old program file and shortcuts.
Type: files; Name: "{app}\Nnwom.exe"
Type: files; Name: "{autoprograms}\Nnwom.lnk"
Type: files; Name: "{autoprograms}\Nnwom songs and backups.lnk"
Type: files; Name: "{autodesktop}\Nnwom.lnk"

[Files]
Source: "..\build\dist\Worshiply\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[INI]
; A link to the website, kept next to the program and in the Start menu.
Filename: "{app}\Worshiply website.url"; Section: "InternetShortcut"; Key: "URL"; String: "https://worshiply.g0v.workers.dev"

[Icons]
Name: "{autoprograms}\Worshiply website"; Filename: "{app}\Worshiply website.url"
Name: "{autoprograms}\Worshiply"; Filename: "{app}\Worshiply.exe"
Name: "{autoprograms}\Worshiply songs and backups"; Filename: "{code:DataFolder}"
Name: "{autodesktop}\Worshiply"; Filename: "{app}\Worshiply.exe"; Tasks: desktopicon

[Registry]
; A double-clicked .wsy schedule opens in Worshiply.
Root: HKCU; Subkey: "Software\Classes\.wsy"; ValueType: string; ValueName: ""; ValueData: "Worshiply.Schedule"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\Worshiply.Schedule"; ValueType: string; ValueName: ""; ValueData: "Worshiply schedule"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Worshiply.Schedule\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\Worshiply.exe,0"
Root: HKCU; Subkey: "Software\Classes\Worshiply.Schedule\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Worshiply.exe"" ""%1"""
; Files saved when the app was called Nnwom still open here.
Root: HKCU; Subkey: "Software\Classes\.nnwom"; ValueType: string; ValueName: ""; ValueData: "Worshiply.Schedule"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\.nnwomsongs"; ValueType: string; ValueName: ""; ValueData: "Worshiply.Songs"; Flags: uninsdeletevalue
; A double-clicked .wss file adds its songs.
Root: HKCU; Subkey: "Software\Classes\.wss"; ValueType: string; ValueName: ""; ValueData: "Worshiply.Songs"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\Worshiply.Songs"; ValueType: string; ValueName: ""; ValueData: "Worshiply songs"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Worshiply.Songs\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\Worshiply.exe,0"
Root: HKCU; Subkey: "Software\Classes\Worshiply.Songs\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Worshiply.exe"" ""%1"""

[Code]
{ Songs stay in the old Nnwom folder on a laptop that already has one. }
function DataFolder(Param: String): String;
begin
  if DirExists(ExpandConstant('{localappdata}\Nnwom')) then
    Result := ExpandConstant('{localappdata}\Nnwom')
  else
    Result := ExpandConstant('{localappdata}\Worshiply');
end;

{ The last page has two big buttons instead of small tick-boxes, so they can be seen on any screen. }
var
  OpenButton, SiteButton: TNewButton;

procedure OpenWorshiply(Sender: TObject);
var
  Code: Integer;
begin
  Exec(ExpandConstant('{app}\Worshiply.exe'), '', '', SW_SHOWNORMAL, ewNoWait, Code);
end;

procedure OpenWebsite(Sender: TObject);
var
  Code: Integer;
begin
  ShellExec('open', 'https://worshiply.g0v.workers.dev', '', '', SW_SHOWNORMAL, ewNoWait, Code);
end;

function BigButton(Caption: String; OnClick: TNotifyEvent): TNewButton;
begin
  Result := TNewButton.Create(WizardForm);
  Result.Parent := WizardForm.FinishedPage;
  Result.Caption := Caption;
  Result.Width := ScaleX(260);
  Result.Height := ScaleY(38);
  Result.Font.Size := 10;
  Result.OnClick := OnClick;
end;

procedure InitializeWizard;
begin
  OpenButton := BigButton('Open Worshiply', @OpenWorshiply);
  OpenButton.Font.Style := [fsBold];
  SiteButton := BigButton('Visit the Worshiply website', @OpenWebsite);
end;

procedure CurPageChanged(CurPageID: Integer);
var
  Below: Integer;
begin
  if CurPageID = wpFinished then
  begin
    Below := WizardForm.FinishedLabel.Top + WizardForm.FinishedLabel.Height;
    if WizardForm.ClickFinishLabel.Top + WizardForm.ClickFinishLabel.Height > Below then
      Below := WizardForm.ClickFinishLabel.Top + WizardForm.ClickFinishLabel.Height;
    OpenButton.Left := WizardForm.FinishedLabel.Left;
    OpenButton.Top := Below + ScaleY(20);
    SiteButton.Left := WizardForm.FinishedLabel.Left;
    SiteButton.Top := OpenButton.Top + OpenButton.Height + ScaleY(12);
  end;
end;
