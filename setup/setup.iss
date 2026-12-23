; The setup wizard, for Inno Setup 6.7 or newer. It brings the source code, not a finished exe: the compilers are downloaded,
; Cookie Remote is compiled on this PC and installed for the current user, and the compilers are deleted again.
; An administrator is not needed. "source.zip" has to be next to this file, see .github/workflows/release.yml.
#define Version GetEnv("VERSION")
#define Rust "1.100.1"
#define Target "x86_64-pc-windows-gnu"
#define Dist "https://static.rust-lang.org/dist/"

[Setup]
AppId={{6B1F7C52-0C53-4C8B-9A57-3D0B6C0F6E21}
AppName=Cookie Remote
AppVersion={#Version}
AppVerName=Cookie Remote {#Version}
AppPublisher=ngbsta
AppPublisherURL=https://github.com/ngbsta/cookie-remote
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Cookie Remote
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17134
CloseApplications=no
SetupLogging=yes
ArchiveExtraction=full
UninstallDisplayIcon={app}\Cookie Remote.exe
OutputDir=..\out
OutputBaseFilename=Cookie-Remote-Setup
SetupIconFile=..\assets\cookie.ico
WizardStyle=modern dark polar includetitlebar hidebevels
WizardBackColor=#131d45
WizardImageBackColor=#131d45
WizardSmallImageBackColor=#131d45
WizardImageFile=wizard-202.png,wizard-336.png,wizard-534.png
WizardSmallImageFile=small-58.png,small-92.png,small-147.png
ShowLanguageDialog=auto

[Languages]
Name: en; MessagesFile: compiler:Default.isl
Name: tr; MessagesFile: compiler:Languages\Turkish.isl

[Messages]
en.WelcomeLabel2=Your phone becomes the touchpad, keyboard, player remote and live screen of this PC.%n%n[name] is compiled on this PC. The compilers are downloaded for that (about 250 MB) and deleted when it is done. It takes a few minutes and needs 3 GB of free space meanwhile.
tr.WelcomeLabel2=Telefon bu bilgisayarın touchpad'i, klavyesi, oynatıcı kumandası ve canlı ekranı olur.%n%n[name] bu bilgisayarda derlenir. Bunun için derleyiciler indirilir (yaklaşık 250 MB), iş bitince silinir. Birkaç dakika sürer ve bu sırada 3 GB boş yer gerekir.
tr.ReadyLabel2a=Kuruluma başlamak için Kur üzerine, ayarları gözden geçirip değiştirmek için Önceki üzerine tıklayın.
tr.ReadyLabel2b=Kuruluma başlamak için Kur üzerine tıklayın.
en.FinishedHeadingLabel=[name] is installed
tr.FinishedHeadingLabel=[name] kuruldu
en.FinishedLabel=You find it in the Start menu.%n%nIf Windows asks about network access, allow it. Otherwise the phone cannot reach this PC.
tr.FinishedLabel=Başlat menüsünden açılabilir.%n%nWindows ağ erişimi için izin sorarsa izin verin. Yoksa telefon bu bilgisayara ulaşamaz.

[CustomMessages]
en.AutoStart=Start with Windows
tr.AutoStart=Windows ile başlat
en.Downloading=Downloading the compilers
tr.Downloading=Derleyiciler indiriliyor
en.DownloadingSub=They are only kept until Cookie Remote is compiled.
tr.DownloadingSub=Cookie Remote derlenince silinecekler.
en.Compiling=Compiling Cookie Remote
tr.Compiling=Cookie Remote derleniyor
en.CompilingSub=This takes a few minutes. You can keep using your PC.
tr.CompilingSub=Birkaç dakika sürer. Bu sırada bilgisayar kullanılabilir.
en.Unpacking=Unpacking the compilers...
tr.Unpacking=Derleyiciler açılıyor...
en.Parts=Compiling the parts...
tr.Parts=Parçalar derleniyor...
en.Last=Putting it all together...
tr.Last=Hepsi birleştiriliyor...
en.Cleaning=Deleting the compilers...
tr.Cleaning=Derleyiciler siliniyor...
en.NoSpace=Compiling needs 3 GB of free space on drive %1.
tr.NoSpace=Derlemek için %1 sürücüsünde 3 GB boş yer gerekiyor.
en.Failed=Cookie Remote could not be compiled.%n%n%1%n%nClick Install to try again. Details are in:%n%2
tr.Failed=Cookie Remote derlenemedi.%n%n%1%n%nYeniden denemek için Kur üzerine tıklayın. Ayrıntılar burada:%n%2
en.DeleteSettings=Also delete the settings, favourites and paired phones?
tr.DeleteSettings=Ayarlar, favoriler ve eşleştirilmiş telefonlar da silinsin mi?

[Tasks]
Name: desktop; Description: {cm:CreateDesktopIcon}; Flags: unchecked
Name: autostart; Description: {cm:AutoStart}; Flags: unchecked

[Files]
Source: source.zip; Flags: dontcopy
Source: {code:Built}; DestDir: {app}; DestName: Cookie Remote.exe; Flags: external ignoreversion

[Icons]
Name: {autoprograms}\Cookie Remote; Filename: {app}\Cookie Remote.exe
Name: {autodesktop}\Cookie Remote; Filename: {app}\Cookie Remote.exe; Tasks: desktop

[Registry]
Root: HKCU; Subkey: Software\Microsoft\Windows\CurrentVersion\Run; ValueType: string; ValueName: Cookie Remote; ValueData: """{app}\Cookie Remote.exe"" --tray"; Tasks: autostart

[Run]
Filename: {app}\Cookie Remote.exe; Description: {cm:LaunchProgram,Cookie Remote}; Flags: nowait postinstall skipifsilent

[Code]
const
  Parts = 54;      // so many lines "Compiling ..." come, the last one shortly before everything is put together
  GccSha = '5c7dce6762be3e0dba648a9317790444c0e2f1ef3e677315c115727d7a549539';

var
  Loading: TDownloadWizardPage;
  Working: TOutputProgressWizardPage;
  Work, Trouble: String;
  Tools, Done: Boolean;
  Part, Place, Room: Integer;

function SetEnv(Name, Value: String): Boolean; external 'SetEnvironmentVariableW@kernel32.dll stdcall';
function UnsetEnv(Name: String; Null: Longint): Boolean; external 'SetEnvironmentVariableW@kernel32.dll stdcall';
function SetTimer(Wnd, Id, Ms, Proc: Longword): Longword; external 'SetTimer@user32.dll stdcall';
function KillTimer(Wnd, Id: Longword): Boolean; external 'KillTimer@user32.dll stdcall';

function Built(Param: String): String;
begin
  Result := Work + '\target\release\cookie-remote.exe';
end;

procedure InitializeWizard;
begin
  Loading := CreateDownloadPage(CustomMessage('Downloading'), CustomMessage('DownloadingSub'), nil);
  Loading.ShowBaseNameInsteadOfUrl := True;
  Working := CreateOutputProgressPage(CustomMessage('Compiling'), CustomMessage('CompilingSub'));
end;

// The compilers do not cope with spaces and letters like those of a Turkish name in their own path. Then a folder at the
// top of the drive is used, which only its owner can open.
procedure ChooseWorkFolder;
var
  I, Code: Integer;
begin
  Work := ExpandConstant('{tmp}\w');
  for I := 1 to Length(Work) do
    if (Work[I] <= ' ') or (Work[I] > '~') or (Work[I] = '&') then begin
      Work := ExpandConstant('{sd}\cookie-remote-setup');
      DelTree(Work, True, True, True);
      if not CreateDir(Work) or not Exec(ExpandConstant('{sys}\icacls.exe'), Work + ' /inheritance:r /grant *S-1-3-4:(OI)(CI)F', '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
        RaiseException(Work);
      Exit;
    end;
  ForceDirectories(Work);
end;

procedure Heard(const S: String; const Error, FirstLine: Boolean);
var
  T: String;
begin
  Log(S);
  T := Trim(S);
  if Pos('error', T) = 1 then
    if Trouble = '' then Trouble := T;
  if Pos('Compiling ', T) = 1 then begin
    Part := Part + 1;
    if Part < Parts then
      Working.SetText(CustomMessage('Parts'), Copy(T, 11, Pos(' v', T) - 11))
    else
      Working.SetText(CustomMessage('Last'), '');
    if (Part < Parts) and (Place < 200 + 200 * Part div Parts) then Place := 200 + 200 * Part div Parts;
  end;
end;

// Some parts take very long and say nothing meanwhile. So the bar goes on by itself, ever slower, and never back.
procedure Tick(Wnd, Msg, Id, Time: Longword);
begin
  if Part = 0 then Exit;
  if Place < 985 then Place := Place + 1 + (985 - Place) div 160;
  Working.SetProgress(Place, 1000);
end;

procedure Tool(const Exe, Params, Folder: String);
var
  Code: Integer;
begin
  Log(Exe + ' ' + Params);
  if not ExecAndLogOutput(Exe, Params, Folder, SW_SHOWNORMAL, ewWaitUntilTerminated, Code, @Heard) then
    RaiseException(ExtractFileName(Exe) + ': ' + SysErrorMessage(Code));
  if Code <> 0 then begin
    if Trouble = '' then Trouble := ExtractFileName(Exe) + ' (' + IntToStr(Code) + ')';
    RaiseException(Trouble);
  end;
end;

procedure Fetch(const Name, Sha: String);
begin
  Loading.Add('{#Dist}' + Name + '-{#Rust}-{#Target}.tar.xz', Name + '.tar.xz', Sha);
end;

function Opened(const ArchiveName, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  if ProgressMax > 0 then Working.SetProgress(Place + Room * Progress div ProgressMax, 1000);
  Result := True;
end;

// Setup opens the outer layer, as an older Windows cannot. That leaves a .tar, which every Windows can.
procedure Unpack(const Name: String; Share: Integer);
begin
  Room := Share;
  Working.SetText(CustomMessage('Unpacking'), Name);
  ExtractArchive(ExpandConstant('{tmp}\') + Name + '.tar.xz', Work, '', True, @Opened);
  Tool(ExpandConstant('{sys}\tar.exe'), '-xf ' + Name + '.tar -C rust --strip-components=2', Work);
  DeleteFile(Work + '\' + Name + '.tar');
  Place := Place + Share;
end;

procedure Compile;
var
  I: Integer;
  Timer: Longword;
  Names: TArrayOfString;
begin
  Trouble := ''; Part := 0; Place := 0;
  Working.SetText(CustomMessage('Unpacking'), '');
  Working.SetProgress(0, 1000);
  Working.Show;
  Timer := SetTimer(0, 0, 400, CreateCallback(@Tick));
  try
    if not Tools then begin
      ForceDirectories(Work + '\rust');
      ForceDirectories(Work + '\app');
      ForceDirectories(Work + '\tmp');
      Room := 80;
      ExtractArchive(ExpandConstant('{tmp}\gcc.zip'), Work, '', True, @Opened);
      Place := 80;
      Unpack('rustc', 80);
      Unpack('cargo', 10);
      Unpack('rust-std', 20);
      Unpack('rust-mingw', 10);
      ExtractTemporaryFile('source.zip');
      ExtractArchive(ExpandConstant('{tmp}\source.zip'), Work + '\app', '', True, nil);
      Tools := True;
    end;
    // Only for this setup and what it starts. Settings of other compilers on this PC stay out of it.
    Names := ['RUSTC', 'RUSTC_WRAPPER', 'RUSTDOC', 'RUSTUP_HOME', 'RUSTUP_TOOLCHAIN', 'CARGO_ENCODED_RUSTFLAGS', 'CARGO_BUILD_TARGET', 'CARGO_BUILD_RUSTFLAGS', 'CC', 'CXX', 'AR', 'CFLAGS', 'WINDRES'];
    for I := 0 to GetArrayLength(Names) - 1 do UnsetEnv(Names[I], 0);
    SetEnv('PATH', Work + '\rust\bin;' + Work + '\w64devkit\bin;' + ExpandConstant('{sys};{win}'));
    SetEnv('CARGO_HOME', Work + '\cargo');
    SetEnv('CARGO_TARGET_DIR', Work + '\target');
    SetEnv('CARGO_TERM_COLOR', 'never');
    SetEnv('TEMP', Work + '\tmp');
    SetEnv('TMP', Work + '\tmp');
    // Rust brings its own linker with everything it needs. Otherwise it takes the one of the C compiler, which lacks a part.
    SetEnv('CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER', Work + '\rust\lib\rustlib\{#Target}\bin\self-contained\x86_64-w64-mingw32-gcc.exe');
    SetEnv('RUSTFLAGS', '-C link-self-contained=yes');
    Place := 200;
    Tool(Work + '\rust\bin\cargo.exe', 'build --release --locked', Work + '\app');
    Working.SetProgress(1000, 1000);
    Done := True;
  finally
    KillTimer(0, Timer);
    Working.Hide;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Free, Total: Int64;
begin
  Result := True;
  if (CurPageID <> wpReady) or Done then Exit;
  try
    if Work = '' then ChooseWorkFolder;
    if not Tools then begin
      if GetSpaceOnDisk64(ExtractFileDrive(Work), Free, Total) and (Free < 3221225472) then
        RaiseException(FmtMessage(CustomMessage('NoSpace'), [ExtractFileDrive(Work)]));
      Loading.Clear;
      Loading.Add('https://github.com/skeeto/w64devkit/releases/download/v1.23.0/w64devkit-1.23.0.zip', 'gcc.zip', GccSha);
      Fetch('rustc', 'd22d212fae56034ed225dc690816add8c5c66e79ef9b1bf2099487abec7a7e35');
      Fetch('cargo', 'bd14749fe374b07fec634468ca97030abe0fbe881ac5bbee4b526ece1a17d09c');
      Fetch('rust-std', '3a0f58898d137dd68c8cfc3533989914420d7f4135cde62fbefec2d9a83058d6');
      Fetch('rust-mingw', '57952de9d26e918229a67875aac81729e18932592af6c21a2de1224594da63a6');
      Loading.Show;
      try
        Loading.Download;
      finally
        Loading.Hide;
      end;
    end;
    Compile;
  except
    Result := False;
    if not Loading.AbortedByUser then
      SuppressibleMsgBox(FmtMessage(CustomMessage('Failed'), [GetExceptionMessage, ExpandConstant('{log}')]), mbCriticalError, MB_OK, IDOK);
  end;
end;

// Asks a running Cookie Remote to close, as its own Quit does. Its exe could not be replaced or deleted otherwise.
procedure QuitRunning;
var
  I: Integer;
  Wnd: HWND;
begin
  for I := 1 to 60 do begin
    Wnd := FindWindowByClassName('CookieRemoteHost');
    if Wnd = 0 then Break;
    if I = 1 then PostMessage(Wnd, $8004, 0, 0);
    Sleep(100);
  end;
  if I > 1 then Sleep(700);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then QuitRunning;
  if CurStep = ssPostInstall then begin
    WizardForm.StatusLabel.Caption := CustomMessage('Cleaning');
    DelTree(Work, True, True, True);
  end;
end;

procedure DeinitializeSetup;
begin
  if (Work <> '') and DirExists(Work) then DelTree(Work, True, True, True);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Line: String;
begin
  if CurUninstallStep = usUninstall then begin
    QuitRunning;
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Cookie Remote', Line) and (Pos(Lowercase(ExpandConstant('{app}\')), Lowercase(Line)) > 0) then
      RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Cookie Remote');
  end;
  if (CurUninstallStep = usPostUninstall) and (SuppressibleMsgBox(CustomMessage('DeleteSettings'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES) then begin
    DelTree(ExpandConstant('{userappdata}\Cookie Remote'), True, True, True);
    DelTree(ExpandConstant('{localappdata}\Cookie Remote'), True, True, True);
  end;
end;
