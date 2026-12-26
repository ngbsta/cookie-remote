﻿; The setup wizard, for Inno Setup 6.7 or newer. It brings the source code, not a finished exe: the compilers are downloaded,
; Cookimote is compiled on this PC and installed for the current user, and the compilers are deleted again.
; An administrator is not needed. "cookimote-source.zip" has to be next to this file, see .github/workflows/release.yml.
; Cancel works at every moment: it stops the compilers, deletes everything and leaves an older installation as it was.
; Until 3.0 the program was called Cookie Remote. The AppId is still the same, so Windows lists it once; "Before" is that name.
#define Version GetEnv("VERSION")
#define Rust "1.100.1"
#define Target "x86_64-pc-windows-gnu"
#define Dist "https://static.rust-lang.org/dist/"
#define Before "Cookie Remote"
#define Run "Software\Microsoft\Windows\CurrentVersion\Run"
#define Row "Software\Classes\*\shell\Cookimote"
#define RowClass "Software\Classes\CLSID\{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}"
#define Approved "Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"

[Setup]
AppId={{6B1F7C52-0C53-4C8B-9A57-3D0B6C0F6E21}
AppName=Cookimote
AppVersion={#Version}
AppVerName=Cookimote {#Version}
AppPublisher=ngbsta
AppPublisherURL=https://github.com/ngbsta/cookimote
VersionInfoVersion={#Version}
DefaultDirName={code:Home}
UsePreviousAppDir=no
DisableDirPage=no
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17134
CloseApplications=no
SetupMutex=CookimoteSetup,CookieRemoteSetup
ArchiveExtraction=full
UninstallDisplayIcon={app}\Cookimote.exe
OutputDir=..\out
OutputBaseFilename=Cookimote-Setup
SetupIconFile=..\assets\cookie.ico
WizardStyle=modern dark polar includetitlebar hidebevels
WizardBackColor=#131d45
WizardImageBackColor=#131d45
WizardSmallImageBackColor=#131d45
WizardImageFile=wizard-202.png,wizard-336.png,wizard-534.png
WizardSmallImageFile=small-58.png,small-92.png,small-147.png
ShowLanguageDialog=no

#include "languages.iss"

[Tasks]
Name: desktop; Description: {cm:CreateDesktopIcon}; Flags: unchecked
Name: autostart; Description: {cm:AutoStart}; Flags: unchecked
Name: menu; Description: {cm:MenuRow}

[Files]
Source: cookimote-source.zip; Flags: dontcopy
Source: small-92.png; Flags: dontcopy
Source: ..\licences.txt; DestDir: {app}; DestName: Licences.txt; Flags: ignoreversion
Source: ..\LICENSE.md; DestDir: {app}; Flags: ignoreversion
Source: {code:Built}; DestDir: {app}; DestName: Cookimote.exe; Flags: external ignoreversion

[Icons]
Name: {autoprograms}\Cookimote; Filename: {app}\Cookimote.exe
Name: {autodesktop}\Cookimote; Filename: {app}\Cookimote.exe; Tasks: desktop

[Registry]
Root: HKCU; Subkey: {#Run}; ValueType: string; ValueName: Cookimote; ValueData: """{app}\Cookimote.exe"" --tray"; Tasks: autostart

[Run]
Filename: {app}\Cookimote.exe; Description: {cm:LaunchProgram,Cookimote}; Flags: nowait postinstall skipifsilent

[Code]
const
  Parts = 90;      // so many lines "Compiling ..." come, the last one shortly before everything is put together

type
  TLimits = array[0..27] of Longword;      // JOBOBJECT_EXTENDED_LIMIT_INFORMATION of a 32-bit program, number 4 holds the flags
  TMembers = array[0..511] of Longint;     // JOBOBJECT_BASIC_PROCESS_ID_LIST: all, how many of them follow, their ids
  TMessage = array[0..7] of Longint;       // MSG

var
  Loading: TDownloadWizardPage;
  Working: TOutputProgressWizardPage;
  Lines: TStringList;
  Names, Shas, EnvNames, EnvValues: TArrayOfString;
  Unpacked: array[0..4] of Boolean;
  Work, Report, RunLine, Older: String;
  Busy, Fetching, Asking, Stopped, Done, Installing, Installed, Ran, RowSeen: Boolean;
  Part, Place, Room, Beat: Integer;
  Job, StopTime: Longword;

function SetEnv(Name, Value: String): Boolean; external 'SetEnvironmentVariableW@kernel32.dll stdcall';
function UnsetEnv(Name: String; Null: Longint): Boolean; external 'SetEnvironmentVariableW@kernel32.dll stdcall';
function SetTimer(Wnd, Id, Ms, Proc: Longword): Longword; external 'SetTimer@user32.dll stdcall';
function KillTimer(Wnd, Id: Longword): Boolean; external 'KillTimer@user32.dll stdcall';
function GetSystemMenu(Wnd: Longword; Reset: Boolean): Longword; external 'GetSystemMenu@user32.dll stdcall';
function EnableMenuItem(Menu, Id, Flags: Longword): Longint; external 'EnableMenuItem@user32.dll stdcall';
function EnableWindow(Wnd, Enable: Longword): Longword; external 'EnableWindow@user32.dll stdcall';
function IsWindowEnabled(Wnd: Longword): Longword; external 'IsWindowEnabled@user32.dll stdcall';
function PeekMessage(var M: TMessage; Wnd, First, Last, Remove: Longword): Longint; external 'PeekMessageW@user32.dll stdcall';
function TranslateMessage(var M: TMessage): Longint; external 'TranslateMessage@user32.dll stdcall';
function DispatchMessage(var M: TMessage): Longint; external 'DispatchMessageW@user32.dll stdcall';
function GetTickCount: Longword; external 'GetTickCount@kernel32.dll stdcall';
function GetLongPathName(ShortPath, LongPath: String; Size: Longword): Longword; external 'GetLongPathNameW@kernel32.dll stdcall';
function CreateJobObject(Security, Name: Longword): Longword; external 'CreateJobObjectW@kernel32.dll stdcall';
function AssignProcessToJobObject(Job, Process: Longword): Boolean; external 'AssignProcessToJobObject@kernel32.dll stdcall';
function SetInformationJobObject(Job, Kind: Longword; var Info: TLimits; Size: Longword): Boolean; external 'SetInformationJobObject@kernel32.dll stdcall';
function QueryInformationJobObject(Job, Kind: Longword; var Info: TMembers; Size, Null: Longword): Boolean; external 'QueryInformationJobObject@kernel32.dll stdcall';
function GetCurrentProcess: Longword; external 'GetCurrentProcess@kernel32.dll stdcall';
function GetCurrentProcessId: Longint; external 'GetCurrentProcessId@kernel32.dll stdcall';
function OpenProcess(Rights: Longword; Inherit: Boolean; Id: Longint): Longword; external 'OpenProcess@kernel32.dll stdcall';
function TerminateProcess(Process, Code: Longword): Boolean; external 'TerminateProcess@kernel32.dll stdcall';
function WaitForSingleObject(Handle, Ms: Longword): Longword; external 'WaitForSingleObject@kernel32.dll stdcall';
function ShellExecute(Wnd: Longword; Verb, Name, Params, Folder: String; Show: Longint): Longword; external 'ShellExecuteW@shell32.dll stdcall';
function CloseHandle(Handle: Longword): Boolean; external 'CloseHandle@kernel32.dll stdcall';

// Where it is installed now, or nothing.
function Installation: String;
begin
  if not RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\' + ExpandConstant('{#emit SetupSetting("AppId")}') + '_is1', 'Inno Setup: App Path', Result) then Result := '';
  Result := RemoveBackslashUnlessRoot(Result);
end;

// The same folder as last time. One with the old name is left for one next to it with the new name.
function Home(Param: String): String;
begin
  Result := Installation;
  if Result = '' then Result := ExpandConstant('{autopf}\Cookimote')
  else if CompareText(ExtractFileName(Result), '{#Before}') = 0 then Result := ExtractFilePath(Result) + 'Cookimote';
end;

// Whoever already has it is not asked where to put it.
function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (PageID = wpSelectDir) and (Installation <> '');
end;

function Built(Param: String): String;
begin
  Result := ExpandConstant('{tmp}\cookimote.exe');
end;

function OnLoad(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := not Stopped;
end;

procedure InitializeWizard;
begin
  Loading := CreateDownloadPage(CustomMessage('Downloading'), CustomMessage('DownloadingSub'), @OnLoad);
  Loading.ShowBaseNameInsteadOfUrl := True;
  Loading.AbortButton.Visible := False;      // Cancel does that and more
  Working := CreateOutputProgressPage(CustomMessage('Compiling'), CustomMessage('CompilingSub'));
  WizardForm.DiskSpaceLabel.Visible := False;      // it only knows of the finished app, the first page says what is needed
  Lines := TStringList.Create;
  Names := ['gcc', 'rustc', 'cargo', 'rust-std', 'rust-mingw'];
  Shas := ['5c7dce6762be3e0dba648a9317790444c0e2f1ef3e677315c115727d7a549539', 'd22d212fae56034ed225dc690816add8c5c66e79ef9b1bf2099487abec7a7e35',
    'bd14749fe374b07fec634468ca97030abe0fbe881ac5bbee4b526ece1a17d09c', '3a0f58898d137dd68c8cfc3533989914420d7f4135cde62fbefec2d9a83058d6', '57952de9d26e918229a67875aac81729e18932592af6c21a2de1224594da63a6'];
end;

// ---- what this setup starts, and how it stops ----

// All of it belongs to a group. Should setup be killed or crash while compiling, Windows ends the whole group with it.
procedure Group(Strict: Boolean);
var
  I: Integer;
  Limits: TLimits;
begin
  if Job = 0 then begin
    Job := CreateJobObject(0, 0);
    if not AssignProcessToJobObject(Job, GetCurrentProcess) then Log('no job');
  end;
  for I := 0 to 27 do Limits[I] := 0;
  if Strict then Limits[4] := $2000;
  SetInformationJobObject(Job, 9, Limits, 112);
end;

procedure EndGroup;
var
  I, Round, Left: Integer;
  Process: Longword;
  Members: TMembers;
begin
  for Round := 1 to 60 do begin
    if not QueryInformationJobObject(Job, 3, Members, 2048, 0) then Break;
    Left := 0;
    for I := 2 to Members[1] + 1 do
      if Members[I] <> GetCurrentProcessId then begin
        Left := Left + 1;
        Process := OpenProcess($100001, False, Members[I]);
        if Process <> 0 then begin
          TerminateProcess(Process, 1);
          WaitForSingleObject(Process, 500);
          CloseHandle(Process);
        end;
      end;
    if Left = 0 then Break;
    Sleep(30);
  end;
end;

// Environment variables only for the compilers. Afterwards everything is as before, as Cookimote is started from here too.
procedure Env(const Name, Value: String);
var
  N: Integer;
begin
  N := GetArrayLength(EnvNames);
  SetArrayLength(EnvNames, N + 1);
  SetArrayLength(EnvValues, N + 1);
  EnvNames[N] := Name;
  EnvValues[N] := GetEnv(Name);
  if Value = '' then UnsetEnv(Name, 0) else SetEnv(Name, Value);
end;

procedure EnvBack;
var
  I: Integer;
begin
  for I := GetArrayLength(EnvNames) - 1 downto 0 do
    if EnvValues[I] = '' then UnsetEnv(EnvNames[I], 0) else SetEnv(EnvNames[I], EnvValues[I]);
  SetArrayLength(EnvNames, 0);
  SetArrayLength(EnvValues, 0);
end;

// Somebody has switched off the row in the right-click menu, in the window of Cookimote. An update leaves it like that.
function RowOff: Boolean;
var
  Raw: AnsiString;
begin
  Result := not RegKeyExists(HKCU64, '{#Row}') and LoadStringFromFile(ExpandConstant('{userappdata}\Cookimote\settings.json'), Raw) and (Pos('"no_menu": true', Raw) > 0);
end;

// Its box is ticked for whoever has not said anything about it yet, and otherwise says how things are now.
procedure ShowRow;
var
  I: Integer;
begin
  if RowSeen then Exit;
  RowSeen := True;
  for I := 0 to WizardForm.TasksList.Items.Count - 1 do
    if WizardForm.TasksList.ItemCaption[I] = CustomMessage('MenuRow') then
      if RegKeyExists(HKCU64, '{#Row}') then WizardForm.TasksList.Checked[I] := True
      else if RowOff then WizardForm.TasksList.Checked[I] := False;
end;

// The pages that show the progress come without a Cancel button.
procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpSelectTasks then ShowRow;
  if not Busy then Exit;
  WizardForm.CancelButton.Visible := True;
  WizardForm.CancelButton.Enabled := not Stopped;
  EnableMenuItem(GetSystemMenu(WizardForm.Handle, False), $F060, 0);
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
var
  Answer: Integer;
begin
  if Stopped then Confirm := False;
  if not Busy then Exit;
  // Whatever is running has to come to its end first, then NextButtonClick closes the wizard.
  Cancel := False;
  if Stopped or Asking then Exit;
  Asking := True;
  Answer := MsgBox(SetupMessage(msgExitSetupMessage), mbConfirmation, MB_YESNO or MB_DEFBUTTON2);
  Asking := False;
  if Answer <> IDYES then Exit;
  Stopped := True;
  StopTime := GetTickCount;
  WizardForm.CancelButton.Enabled := False;
  Loading.SetText(CustomMessage('Stopping'), '');
  Working.SetText(CustomMessage('Stopping'), '');
  EndGroup;
end;

procedure GoOn;
begin
  if Stopped then RaiseException('stopped');
end;

procedure Show(const Text, Detail: String);
begin
  if not Stopped then Working.SetText(CustomMessage(Text), Detail);
  Working.SetProgress(Place, 1000);
end;

procedure Tick(Wnd, Msg, Id, Time: Longword);
begin
  // Inno Setup takes no clicks while another program runs. Cancel has to work then as well, from the first moment on.
  if not Asking and (IsWindowEnabled(WizardForm.Handle) = 0) then EnableWindow(WizardForm.Handle, 1);
  // A download that hangs ends only when its connection does. Nobody has to watch that.
  if Stopped and WizardForm.Visible and (GetTickCount - StopTime > 1500) then WizardForm.Hide;
  // Some parts take very long and say nothing meanwhile. So the bar goes on by itself, ever slower, and never back.
  Beat := Beat + 1;
  if Stopped or (Part = 0) or (Beat mod 20 <> 0) then Exit;
  if Place < 985 then Place := Place + 1 + (985 - Place) div 160;
  Working.SetProgress(Place, 1000);
end;

// The window lives on meanwhile, and Cancel is heard.
procedure Pause(Ms: Integer);
var
  I: Integer;
begin
  for I := 1 to Ms div 50 do begin
    if Busy then Working.SetProgress(Place, 1000);
    Sleep(50);
  end;
end;

// Folder by folder for the same reason, as these are thousands of files.
procedure Sweep(const Folder: String);
var
  Found: TFindRec;
begin
  if FindFirst(Folder + '\*', Found) then
    try
      repeat
        if ((Found.Attributes and (FILE_ATTRIBUTE_DIRECTORY or FILE_ATTRIBUTE_REPARSE_POINT)) = FILE_ATTRIBUTE_DIRECTORY) and (Found.Name <> '.') and (Found.Name <> '..') then
          Sweep(Folder + '\' + Found.Name);
      until not FindNext(Found);
    finally
      FindClose(Found);
    end;
  DelTree(Folder, True, True, True);
  if Busy then Working.SetProgress(Place, 1000);
end;

// Programs that were just stopped, and scanners, may hold on to files for a moment.
procedure Clear(const Folder: String);
var
  I: Integer;
begin
  for I := 1 to 40 do begin
    if (Folder = '') or not DirExists(Folder) then Break;
    if I > 1 then Pause(250);
    Sweep(Folder);
  end;
end;

// ---- compiling ----

// The temporary folders of a setup that was killed, or lost to a power cut. No other one is running now, see SetupMutex.
procedure ClearOld(const Temp: String);
var
  Found, Inside: TFindRec;
  Folder: String;
begin
  if not FindFirst(Temp + 'is-*.tmp', Found) then Exit;
  try
    repeat
      Folder := Temp + Found.Name;
      if CompareText(Found.Name, ExtractFileName(ExpandConstant('{tmp}'))) <> 0 then
        if FileExists(Folder + '\cookimote-source.zip') then DelTree(Folder, True, True, True)
        else if FindFirst(Folder + '\Cookimote-Setup*.tmp', Inside) then begin
          FindClose(Inside);
          DelTree(Folder, True, True, True);      // the one this setup runs from cannot be deleted
        end;
    until not FindNext(Found);
  finally
    FindClose(Found);
  end;
end;

// Always the same folder, so whatever a power cut leaves there is gone with the next attempt. The compilers do not cope
// with spaces and letters like those of a Turkish name in their own path. Then it is a folder that every PC has under the
// same name, and only its owner can open it.
procedure ChooseWorkFolder;
var
  I, N, Code: Integer;
  Temp, Name: String;
  Plain: Boolean;
  Found: TFindRec;
begin
  Temp := GetEnv('TEMP');
  SetLength(Name, 1024);
  N := GetLongPathName(Temp, Name, 1024);      // names like "JOHNSM~1" only look simple
  if (N > 0) and (N < 1024) then Temp := Copy(Name, 1, N);
  Temp := AddBackslash(Temp);
  Report := Temp + 'cookimote-setup.txt';
  DeleteFile(Report);
  ClearOld(Temp);
  Sweep(Temp + 'cookie-remote-setup');      // up to 3 GB, should a setup of an older version have been killed
  ExtractTemporaryFile('cookimote-source.zip');
  Name := Temp + 'cookimote-setup';
  Plain := True;
  for I := 1 to Length(Name) do
    if (Name[I] <= ' ') or (Name[I] > '~') or (Name[I] = '&') then Plain := False;
  if not Plain then Name := ExpandConstant('{commonappdata}\cookimote-setup');
  if DirExists(Name) then begin
    Show('Cleaning', '');
    Working.Show;
    Clear(Name);
    Working.Hide;
    GoOn;
  end;
  if not CreateDir(Name) then RaiseException(Name + ' (os error 32)');
  if not Plain then begin
    if not Exec(ExpandConstant('{sys}\icacls.exe'), Name + ' /inheritance:r /grant *S-1-3-4:(OI)(CI)F', '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then begin
      RemoveDir(Name);
      RaiseException(Name);
    end;
    if FindFirst(Name + '\*', Found) then
      try
        repeat
          if (Found.Name <> '.') and (Found.Name <> '..') then RaiseException(Name);
        until not FindNext(Found);
      finally
        FindClose(Found);
      end;
  end;
  Work := Name;
end;

procedure Heard(const S: String; const Error, FirstLine: Boolean);
var
  T: String;
begin
  Log(S);
  Lines.Add(S);
  T := Trim(S);
  if Pos('Compiling ', T) = 1 then begin
    Part := Part + 1;
    if (Part < Parts) and (Place < 200 + 200 * Part div Parts) then Place := 200 + 200 * Part div Parts;
    if Part < Parts then Show('Parts', Copy(T, 11, Pos(' v', T) - 11)) else Show('Last', '');
  end;
end;

function Tool(const Exe, Params, Folder: String): Boolean;
var
  I, Code: Integer;
  First: String;
begin
  GoOn;
  Lines.Add('> ' + Exe + ' ' + Params);
  if not ExecAndLogOutput(Exe, Params, Folder, SW_SHOWNORMAL, ewWaitUntilTerminated, Code, @Heard) then
    RaiseException(ExtractFileName(Exe) + ': ' + SysErrorMessage(Code) + ' (os error ' + IntToStr(Code) + ')');
  GoOn;
  Result := Code = 0;
  if Result then Exit;
  First := ExtractFileName(Exe) + ' (' + IntToStr(Code) + ')';
  for I := 0 to Lines.Count - 1 do
    if Pos('error', Trim(Lines[I])) = 1 then begin
      First := Trim(Lines[I]);
      Break;
    end;
  Lines.Add(First);
end;

function Archive(I: Integer): String;
begin
  if I = 0 then Result := Names[I] + '.zip' else Result := Names[I] + '.tar.xz';
end;

procedure Download;
var
  I: Integer;
  Url: String;
begin
  Loading.Clear;
  for I := 0 to 4 do begin
    if I = 0 then Url := 'https://github.com/skeeto/w64devkit/releases/download/v1.23.0/w64devkit-1.23.0.zip'
    else Url := '{#Dist}' + Names[I] + '-{#Rust}-{#Target}.tar.xz';
    if not Unpacked[I] then Loading.Add(Url, Archive(I), Shas[I]);
  end;
  Loading.Show;
  Fetching := True;
  Loading.Download;
  Fetching := False;
end;

function OnUnpack(const ArchiveName, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  if ProgressMax > 0 then Working.SetProgress(Place + Room * Progress div ProgressMax, 1000);
  Result := not Stopped;
end;

// Setup opens the outer layer of a .tar.xz, as an older Windows cannot. That leaves a .tar, which every Windows can.
procedure Unpack(I: Integer);
begin
  if (I = 0) or (I = 1) then Room := 80 else if I = 3 then Room := 20 else Room := 10;
  if not Unpacked[I] then begin
    GoOn;
    Show('Unpacking', Names[I]);
    ExtractArchive(ExpandConstant('{tmp}\') + Archive(I), Work, '', True, @OnUnpack);
    if (I > 0) and not Tool(ExpandConstant('{sys}\tar.exe'), '-xf ' + Names[I] + '.tar -C rust --strip-components=2', Work) then RaiseException(Lines[Lines.Count - 1]);
    if I > 0 then DeleteFile(Work + '\' + Names[I] + '.tar');
    DeleteFile(ExpandConstant('{tmp}\') + Archive(I));
    Unpacked[I] := True;
  end;
  Place := Place + Room;
end;

// "NoSpace", "Guarded" or "Held" if that is what a failure was about.
function Cause(const Msg: String): String;
var
  S: String;
  Free, Total: Int64;
begin
  S := Lowercase(Lines.Text + Msg);
  Result := '';
  if (GetSpaceOnDisk64(ExtractFileDrive(Work), Free, Total) and (Free < 52428800)) or (Pos('os error 112)', S) > 0) or (Pos('no space left', S) > 0) or (Pos('no space on device', S) > 0) then Result := 'NoSpace'
  else if (Pos('os error 225)', S) > 0) or (Pos('os error 226)', S) > 0) then Result := 'Guarded'
  else if (Pos('os error 5)', S) > 0) or (Pos('os error 32)', S) > 0) or (Pos('os error 33)', S) > 0) then Result := 'Held';
end;

procedure Compile;
var
  I: Integer;
  Clean: TArrayOfString;
begin
  Clear(Work + '\app');
  if not CreateDir(Work + '\app') then RaiseException('app (os error 32)');
  ExtractArchive(ExpandConstant('{tmp}\cookimote-source.zip'), Work + '\app', '', True, nil);
  // Settings of other compilers on this PC stay out of it.
  Clean := ['RUSTC', 'RUSTC_WRAPPER', 'RUSTDOC', 'RUSTUP_HOME', 'RUSTUP_TOOLCHAIN', 'CARGO_ENCODED_RUSTFLAGS', 'CARGO_BUILD_TARGET', 'CARGO_BUILD_RUSTFLAGS', 'CC', 'CXX', 'AR', 'CFLAGS', 'WINDRES'];
  for I := 0 to GetArrayLength(Clean) - 1 do Env(Clean[I], '');
  Env('PATH', Work + '\rust\bin;' + Work + '\w64devkit\bin;' + ExpandConstant('{sys};{win}'));
  Env('CARGO_HOME', Work + '\cargo');
  Env('CARGO_TARGET_DIR', Work + '\target');
  Env('CARGO_TERM_COLOR', 'never');
  Env('TEMP', Work + '\tmp');
  Env('TMP', Work + '\tmp');
  // Rust brings its own linker with everything it needs. Otherwise it takes the one of the C compiler, which lacks a part.
  Env('CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER', Work + '\rust\lib\rustlib\{#Target}\bin\self-contained\x86_64-w64-mingw32-gcc.exe');
  Env('RUSTFLAGS', '-C link-self-contained=yes');
  Place := 200;
  for I := 1 to 3 do begin
    Part := 0;
    if Tool(Work + '\rust\bin\cargo.exe', 'build --release --locked', Work + '\app') then Break;
    // A scanner that just looked at a new file is a matter of seconds, and what is compiled stays compiled.
    if (I = 3) or (Cause('') <> 'Held') then RaiseException(Lines[Lines.Count - 1]);
    Lines.Clear;
    Pause(2000);
  end;
  Part := 0;
end;

// Only the exe is needed from here on. While the rest is being deleted, Cancel still works as before.
procedure TakeOut;
var
  I: Integer;
  Folders: TArrayOfString;
begin
  if not CopyFile(Work + '\target\release\cookimote.exe', Built(''), False) then RaiseException('cookimote.exe (os error 32)');
  Place := 985;
  Folders := ['\target', '\rust', '\w64devkit', '\cargo', '\app', ''];
  for I := 0 to GetArrayLength(Folders) - 1 do begin
    GoOn;
    Show('Cleaning', '');
    Clear(Work + Folders[I]);
    Place := Place + 2;
  end;
  GoOn;
end;

procedure Make;
var
  I: Integer;
  All: Boolean;
  Free, Total: Int64;
begin
  Fetching := False;
  if Work = '' then ChooseWorkFolder;
  Lines.Clear;
  All := True;
  for I := 0 to 4 do All := All and Unpacked[I];
  if not All then begin
    if GetSpaceOnDisk64(ExtractFileDrive(Work), Free, Total) and (Free < 3221225472) then RaiseException('(os error 112)');
    Download;
  end;
  GoOn;
  Place := 0;
  Working.SetText(CustomMessage('Unpacking'), '');
  Working.SetProgress(0, 1000);
  Working.Show;
  ForceDirectories(Work + '\rust');
  ForceDirectories(Work + '\tmp');
  for I := 0 to 4 do Unpack(I);
  Compile;
  TakeOut;
end;

// ---- what went wrong, in words that help ----

function Number(const S: String; From: Integer): String;
begin
  Result := '';
  while (From <= Length(S)) and (S[From] >= '0') and (S[From] <= '9') do begin
    Result := Result + S[From];
    From := From + 1;
  end;
end;

procedure Explain(const Msg: String);
var
  I: Integer;
  Text, Kind, Code: String;
  All: TArrayOfString;
begin
  Log(Msg);
  Kind := Cause(Msg);
  if Kind = 'NoSpace' then Text := FmtMessage(CustomMessage(Kind), [ExtractFileDrive(Work)])
  else if Kind <> '' then Text := CustomMessage(Kind)
  else if Fetching then begin
    // Windows numbers these from 12000 on: "... (12007) ...". Otherwise the server gave its reason: "... 503 Service Unavailable".
    I := Pos('(12', Msg);
    if I > 0 then begin
      Code := Number(Msg, I + 1);
      case StrToIntDef(Code, 0) of
        12037, 12038, 12044, 12045, 12057, 12157, 12169, 12170, 12175, 12179: Text := CustomMessage('NotSecure');
      else
        Text := CustomMessage('NoInternet');
      end;
    end else begin
      for I := 2 to Length(Msg) - 2 do
        if (Code = '') and (Msg[I - 1] = ' ') and (Msg[I] >= '3') and (Msg[I] <= '5') and (Length(Number(Msg, I)) = 3) then Code := Number(Msg, I);
      if Code <> '' then Text := FmtMessage(CustomMessage('ServerSaid'), [Code]) else Text := CustomMessage('Damaged');
    end;
  end else begin
    SetArrayLength(All, Lines.Count + 1);
    for I := 0 to Lines.Count - 1 do All[I] := Lines[I];
    All[Lines.Count] := Msg;
    SaveStringsToUTF8File(Report, All, False);
    Text := CustomMessage('Failed') + #13#10 + Msg + #13#10#13#10 + FmtMessage(CustomMessage('Details'), [Report]);
  end;
  Kind := SetupMessage(msgButtonInstall);
  StringChangeEx(Kind, '&', '', True);
  SuppressibleMsgBox(Text + #13#10#13#10 + FmtMessage(CustomMessage('Again'), [Kind]), mbCriticalError, MB_OK, IDOK);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Timer: Longword;
  Msg: String;
begin
  Result := not Busy;
  if Busy or (CurPageID <> wpReady) or Done then Exit;
  Busy := True;
  Msg := '';
  Group(True);
  Timer := SetTimer(0, 0, 20, CreateCallback(@Tick));
  try
    Make;
    Done := True;
  except
    Msg := GetExceptionMessage;
  end;
  Part := 0;
  EnvBack;
  if Stopped then begin
    Done := False;
    EndGroup;
    Clear(Work);
  end;
  KillTimer(0, Timer);
  Group(False);
  Working.Hide;      // each of them goes back to the page from which it was shown
  Busy := False;
  Loading.Hide;
  Result := Done;
  if Stopped then begin
    if WizardForm.Visible then WizardForm.Close else PostMessage(0, $12, 0, 0);
  end else if not Done then
    Explain(Msg);
end;

// ---- installing ----

// A running copy, also one of an older version.
function Running: HWND;
begin
  Result := FindWindowByClassName('CookimoteHost');
  if Result = 0 then Result := FindWindowByClassName('CookieRemoteHost');
end;

// Asks it to close, as its own Quit does. Its exe could not be replaced or deleted otherwise.
procedure QuitRunning;
var
  I: Integer;
  Wnd, Asked: HWND;
  M: TMessage;
begin
  Asked := 0;
  for I := 1 to 120 do begin
    Wnd := Running;
    if Wnd = 0 then Break;
    if Wnd <> Asked then PostMessage(Wnd, $8004, 0, 0);
    Asked := Wnd;
    while PeekMessage(M, 0, 0, 0, 1) <> 0 do begin      // Cancel works here too
      TranslateMessage(M);
      DispatchMessage(M);
    end;
    Sleep(50);
  end;
  if I > 1 then Sleep(700);
end;

// Should the installation itself be cancelled or fail, what was here before comes back.
procedure Keep(Back: Boolean);
var
  I: Integer;
  Files: TArrayOfString;
  Kept: String;
begin
  Files := [ExpandConstant('{app}\Cookimote.exe'), ExpandConstant('{autoprograms}\Cookimote.lnk'), ExpandConstant('{autodesktop}\Cookimote.lnk')];
  for I := 0 to 2 do begin
    Kept := ExpandConstant('{tmp}\before') + IntToStr(I);
    if Back and FileExists(Kept) then CopyFile(Kept, Files[I], False);
    if not Back and FileExists(Files[I]) then CopyFile(Files[I], Kept, False);
  end;
  if not Back then RegQueryStringValue(HKCU, '{#Run}', 'Cookimote', RunLine)
  else if RunLine <> '' then RegWriteStringValue(HKCU, '{#Run}', 'Cookimote', RunLine);
  if not (Back and Ran) then Exit;
  Kept := Older + '\{#Before}.exe';
  if FileExists(Files[0]) then Kept := Files[0];
  if FileExists(Kept) then Exec(Kept, '--tray', '', SW_SHOWNORMAL, ewNoWait, I);
end;

// What an older version had under the old name. The settings stay where they are: the app takes them along when it starts.
procedure TakeOver;
var
  Line: String;
  State: AnsiString;
begin
  // Whoever has switched it off in Task Manager does not find it switched on again.
  if RegQueryBinaryValue(HKCU, '{#Approved}', '{#Before}', State) then RegWriteBinaryValue(HKCU, '{#Approved}', 'Cookimote', State);
  RegDeleteValue(HKCU, '{#Approved}', '{#Before}');
  if RegQueryStringValue(HKCU, '{#Run}', '{#Before}', Line) and not RegValueExists(HKCU, '{#Run}', 'Cookimote') then
    RegWriteStringValue(HKCU, '{#Run}', 'Cookimote', '"' + ExpandConstant('{app}\Cookimote.exe') + '" --tray');
  RegDeleteValue(HKCU, '{#Run}', '{#Before}');
  DeleteFile(ExpandConstant('{autoprograms}\{#Before}.lnk'));
  DeleteFile(ExpandConstant('{autodesktop}\{#Before}.lnk'));
  if (Older = '') or not FileExists(Older + '\{#Before}.exe') then Exit;
  DeleteFile(Older + '\{#Before}.exe');
  if CompareText(Older, ExpandConstant('{app}')) = 0 then Exit;
  DeleteFile(Older + '\unins000.exe');
  DeleteFile(Older + '\unins000.dat');
  DeleteFile(Older + '\unins000.msg');
  RemoveDir(Older);
end;

// The language chosen here is the app's first one. If one was chosen there before, that stays.
procedure FirstLanguage;
var
  Name, S: String;
  Raw: AnsiString;
begin
  Name := ExpandConstant('{userappdata}\Cookimote\settings.json');
  if LoadStringFromFile(Name, Raw) then begin
    S := UTF8Decode(Raw);      // the favourites in there may have names in any script
    if StringChangeEx(S, '"lang": ""', '"lang": "' + ActiveLanguage + '"', True) = 0 then Exit;
  end else
    S := '{"lang":"' + ActiveLanguage + '"}';
  ForceDirectories(ExtractFileDir(Name));
  SaveStringToFile(Name, UTF8Encode(S), False);
end;

// Only the program knows what belongs to the row, so it writes it and takes it away. It does that in the language it will speak.
procedure MakeRow;
var
  Code: Integer;
  Line: String;
begin
  Line := '--menu-off';
  if WizardIsTaskSelected('menu') and not (WizardSilent and (ExpandConstant('{param:TASKS|}') = '') and RowOff) then Line := '--menu-on';
  Exec(ExpandConstant('{app}\Cookimote.exe'), Line, '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then begin
    Installing := True;
    Older := Installation;
    Keep(False);
    Ran := Running <> 0;
    QuitRunning;
  end;
  if CurStep = ssPostInstall then begin
    Installed := True;
    TakeOver;
    FirstLanguage;
    MakeRow;
  end;
end;

// ---- the first window ----
// Inno Setup's own one keeps the language of Windows, whatever is chosen in it. This one speaks the chosen language at once.
var
  First: TSetupForm;
  FirstText: TNewStaticText;
  FirstBox: TNewComboBox;
  FirstOK, FirstCancel: TNewButton;
  Codes: TArrayOfString;
  Again: Boolean;

procedure FirstSpeak(Sender: TObject);
var
  I: Integer;
  T: TArrayOfString;
begin
  I := FirstBox.ItemIndex;
  T := ['Výběr jazyka průvodce instalací', 'Setup-Sprache auswählen', 'Select Setup Language', 'Seleccione el Idioma de la Instalación', 'Langue de l''assistant d''installation', 'Język instalacji', 'Výber jazyka Sprievodcu inštaláciou', 'Kurulum Yardımcısı dilini seçin'];
  First.Caption := T[I];
  T := ['Zvolte jazyk, který se má použít během instalace.', 'Wählen Sie die Sprache aus, die während der Installation benutzt werden soll:', 'Select the language to use during the installation.', 'Seleccione el idioma a utilizar durante la instalación.', 'Veuillez sélectionner la langue qui sera utilisée par l''assistant d''installation.', 'Wybierz język używany podczas instalacji:', 'Zvoľte jazyk, ktorý sa má použiť pri inštalácii.', 'Kurulum süresince kullanılacak dili seçin.'];
  FirstText.Caption := T[I];
  T := ['OK', 'OK', 'OK', 'Aceptar', 'OK', 'OK', 'OK', 'Tamam'];
  FirstOK.Caption := T[I];
  T := ['Zrušit', 'Abbrechen', 'Cancel', 'Cancelar', 'Annuler', 'Anuluj', 'Zrušiť', 'İptal'];
  FirstCancel.Caption := T[I];
end;

// Setup reads its texts only once, when it starts. In another language it has to start again. Exec refuses that to rule out endless
// rounds. Here there is only one: with /LANG this window does not come.
procedure FirstDone(Sender: TObject);
var
  I: Integer;
  S, P: String;
begin
  if Codes[FirstBox.ItemIndex] = ActiveLanguage then Exit;
  S := '/LANG=' + Codes[FirstBox.ItemIndex];
  for I := 1 to ParamCount do begin
    P := ParamStr(I);
    if (Pos('/SL5=', Uppercase(P)) <> 1) and (Pos('/SPAWNWND=', Uppercase(P)) <> 1) and (Pos('/NOTIFYWND=', Uppercase(P)) <> 1) then S := S + ' "' + P + '"';
  end;
  Again := ShellExecute(First.Handle, 'open', ExpandConstant('{srcexe}'), S, ExpandConstant('{src}'), SW_SHOWNORMAL) > 32;
  Log('Again with ' + S + ': ' + IntToStr(Ord(Again)));
end;

function InitializeSetup: Boolean;
var
  Icon: TBitmapImage;
  I: Integer;
  T: TArrayOfString;
begin
  Result := True;
  if WizardSilent or (ExpandConstant('{param:LANG|}') <> '') then Exit;
  First := CreateCustomForm(ScaleX(360), ScaleY(134), True, True);
  try
    First.ClientWidth := ScaleX(360);      // it would grow otherwise
    First.ClientHeight := ScaleY(134);
    Icon := TBitmapImage.Create(First);
    Icon.Parent := First;
    Icon.SetBounds(ScaleX(12), ScaleY(12), ScaleX(34), ScaleY(34));
    Icon.Stretch := True;
    Icon.BackColor := clNone;
    ExtractTemporaryFile('small-92.png');
    Icon.PngImage.LoadFromFile(ExpandConstant('{tmp}\small-92.png'));
    FirstText := TNewStaticText.Create(First);
    FirstText.Parent := First;
    FirstText.AutoSize := False;
    FirstText.WordWrap := True;
    FirstText.SetBounds(ScaleX(62), ScaleY(12), First.ClientWidth - ScaleX(74), ScaleY(36));
    FirstBox := TNewComboBox.Create(First);
    FirstBox.Parent := First;
    FirstBox.Style := csDropDownList;
    FirstBox.DropDownCount := 16;
    FirstBox.SetBounds(ScaleX(62), ScaleY(58), First.ClientWidth - ScaleX(74), FirstBox.Height);
    FirstCancel := TNewButton.Create(First);
    FirstCancel.Parent := First;
    FirstCancel.SetBounds(First.ClientWidth - ScaleX(92), First.ClientHeight - ScaleY(35), ScaleX(80), ScaleY(24));
    FirstCancel.ModalResult := mrCancel;
    FirstCancel.Cancel := True;
    FirstOK := TNewButton.Create(First);
    FirstOK.Parent := First;
    FirstOK.SetBounds(FirstCancel.Left - ScaleX(88), FirstCancel.Top, FirstCancel.Width, FirstCancel.Height);
    FirstOK.ModalResult := mrOk;
    FirstOK.Default := True;
    FirstOK.OnClick := @FirstDone;
    Codes := ['cs', 'de', 'en', 'es', 'fr', 'pl', 'sk', 'tr'];
    T := ['Čeština', 'Deutsch', 'English', 'Español', 'Français', 'Polski', 'Slovenčina', 'Türkçe'];
    for I := 0 to GetArrayLength(Codes) - 1 do begin
      FirstBox.Items.Add(T[I]);
      if Codes[I] = ActiveLanguage then FirstBox.ItemIndex := I;
    end;
    FirstBox.OnChange := @FirstSpeak;
    FirstSpeak(nil);
    First.Position := poScreenCenter;
    First.ActiveControl := FirstBox;
    Result := First.ShowModal = mrOk;
    if Again then Result := False;
  finally
    First.Free;
  end;
end;

procedure DeinitializeSetup;
begin
  if Installing and not Installed then Keep(True);
  Clear(Work);
  if (Report <> '') and (Installed or Stopped) then DeleteFile(Report);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Line: String;
  Code: Integer;
begin
  if CurUninstallStep = usUninstall then begin
    QuitRunning;
    if RegQueryStringValue(HKCU, '{#Run}', 'Cookimote', Line) and (Pos(Lowercase(ExpandConstant('{app}\')), Lowercase(Line)) > 0) then
      RegDeleteValue(HKCU, '{#Run}', 'Cookimote');
    // A portable copy somewhere else may have a row of its own.
    if RegQueryStringValue(HKCU64, '{#RowClass}\LocalServer32', '', Line) and (Pos(Lowercase(ExpandConstant('{app}\')), Lowercase(Line)) > 0) then begin
      RegDeleteKeyIncludingSubkeys(HKCU64, '{#Row}');
      RegDeleteKeyIncludingSubkeys(HKCU64, '{#RowClass}');
      RegDeleteKeyIfEmpty(HKCU64, 'Software\Classes\*\shell');
      RegDeleteKeyIfEmpty(HKCU64, 'Software\Classes\*');
    end;
    // By what Windows knows the notifications of this program. It takes that away itself, unless it belongs to a portable copy somewhere else.
    Exec(ExpandConstant('{app}\Cookimote.exe'), '--notes-off', '', SW_HIDE, ewWaitUntilTerminated, Code);
  end;
  if (CurUninstallStep = usPostUninstall) and (SuppressibleMsgBox(CustomMessage('DeleteSettings'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES) then begin
    DelTree(ExpandConstant('{userappdata}\Cookimote'), True, True, True);
    DelTree(ExpandConstant('{localappdata}\Cookimote'), True, True, True);
    DelTree(ExpandConstant('{userappdata}\{#Before}'), True, True, True);
    DelTree(ExpandConstant('{localappdata}\{#Before}'), True, True, True);
  end;
end;
