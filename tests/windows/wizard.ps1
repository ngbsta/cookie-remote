# Clicks through the setup wizard on a real Windows with a real mouse, takes pictures and checks what is left behind.
#   wizard.ps1 <Cookimote-Setup.exe> <what> <folder for pictures>
#   what: full-<language> | dialog | scale | cancel-<stage> | over-<stage> | update | net-<case> | disk-<case> | odd
param($exe, $what, $out)
$ErrorActionPreference = 'Continue'; $ProgressPreference = 'SilentlyContinue'
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
Add-Type -ReferencedAssemblies System.Drawing @"
using System; using System.Text; using System.Threading; using System.Collections.Generic; using System.Runtime.InteropServices;
public class K { public long H; public string C, T; public bool V, E, S; public int L, U, R, B; public uint P; }
public class W {
 public delegate bool Pr(IntPtr h, IntPtr l); public delegate IntPtr Wp(IntPtr h, uint m, IntPtr w, IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumWindows(Pr p, IntPtr l); [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr h, Pr p, IntPtr l);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, StringBuilder l, uint f, uint t, out IntPtr r); [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h); [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr h); [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
 [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Q r); [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool IsHungAppWindow(IntPtr h);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p); [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c); [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); [DllImport("user32.dll")] public static extern IntPtr GetParent(IntPtr h);
 [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y); [DllImport("user32.dll")] static extern void mouse_event(uint f, int x, int y, int d, IntPtr e); [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(long p); [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, uint f); [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int t, uint f); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr h);
 [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] struct Wc { public uint s; public Wp p; public int a, b; public IntPtr i, c, d, e; public string m, n; }
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern ushort RegisterClass(ref Wc c); [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern IntPtr CreateWindowEx(uint x, string c, string t, uint s, int l, int u, int w, int h, IntPtr p, IntPtr m, IntPtr i, IntPtr q); [DllImport("user32.dll")] static extern IntPtr DefWindowProc(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport("user32.dll")] public static extern bool DestroyWindow(IntPtr h);
 [DllImport("ntdll.dll")] static extern int NtQueryInformationProcess(IntPtr h, int k, long[] b, int n, IntPtr r); [DllImport("kernel32.dll")] static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, IntPtr n, IntPtr r);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode)] static extern uint GetLongPathName(string s, StringBuilder l, uint n);
 [DllImport("user32.dll")] static extern int GetDisplayConfigBufferSizes(uint f, out uint p, out uint m); [DllImport("user32.dll")] static extern int QueryDisplayConfig(uint f, ref uint p, byte[] ps, ref uint m, byte[] ms, IntPtr t); [DllImport("user32.dll")] static extern int DisplayConfigGetDeviceInfo(int[] i); [DllImport("user32.dll")] static extern int DisplayConfigSetDeviceInfo(int[] i);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern bool EnumDisplaySettings(string d, int n, byte[] m); [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int ChangeDisplaySettings(byte[] m, uint f);
 struct Q { public int L, U, R, B; } static Wp keep = (h,m,w,l) => DefWindowProc(h,m,w,l);
 static K One(IntPtr h) { var k = new K(); k.H = h.ToInt64(); var s = new StringBuilder(260); GetClassName(h, s, 260); k.C = s.ToString(); var t = new StringBuilder(2000); IntPtr z; k.S = SendMessageTimeout(h, 13, (IntPtr)2000, t, 2, 300, out z) != IntPtr.Zero; k.T = t.ToString(); k.V = IsWindowVisible(h); k.E = IsWindowEnabled(h); Q q; GetWindowRect(h, out q); k.L = q.L; k.U = q.U; k.R = q.R; k.B = q.B; GetWindowThreadProcessId(h, out k.P); return k; }
 public static List<K> Top() { var o = new List<K>(); EnumWindows((h,l) => { if (IsWindowVisible(h)) o.Add(One(h)); return true; }, IntPtr.Zero); return o; }
 public static List<K> Kids(long w) { var o = new List<K>(); EnumChildWindows((IntPtr)w, (h,l) => { if (IsWindowVisible(h)) o.Add(One(h)); return true; }, IntPtr.Zero); return o; }
 public static string Click(long w) { IntPtr h = (IntPtr)w, top = GetAncestor(h, 2); Q q; GetWindowRect(h, out q); int x = (q.L + q.R) / 2, y = (q.U + q.B) / 2; long p = ((long)y << 32) | (uint)x;
  for (int i = 0; i < 4 && WindowFromPoint(p) != h; i++) { SetForegroundWindow(top); if (i > 0) SetWindowPos(top, (IntPtr)(-1), 0, 0, 0, 0, 3); Thread.Sleep(150); }
  if (WindowFromPoint(p) != h) return "covered by " + One(GetAncestor(WindowFromPoint(p), 2)).C; SetCursorPos(x, y); Thread.Sleep(40); mouse_event(2, 0, 0, 0, IntPtr.Zero); Thread.Sleep(60); mouse_event(4, 0, 0, 0, IntPtr.Zero); return null; }
 public static IntPtr Host() { var c = new Wc(); c.p = keep; c.n = "CookimoteHost"; RegisterClass(ref c); return CreateWindowEx(0, "CookimoteHost", "", 0, 0, 0, 0, 0, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero); }
 public static long Front() { return (long)GetForegroundWindow(); }
 // How long a window takes to answer anything at all, in ms.
 public static long Answer(long w) { IntPtr z; var c = System.Diagnostics.Stopwatch.StartNew(); SendMessageTimeout((IntPtr)w, 0, IntPtr.Zero, null, 0, 20000, out z); return c.ElapsedMilliseconds; }
 static long Read(IntPtr h, long a) { var b = new byte[8]; ReadProcessMemory(h, (IntPtr)a, b, (IntPtr)8, IntPtr.Zero); return BitConverter.ToInt64(b, 0); }
 public static string Env(IntPtr h) { var i = new long[6]; NtQueryInformationProcess(h, 0, i, 48, IntPtr.Zero); long p = Read(h, i[1] + 0x20), n = Read(h, p + 0x3f0); var b = new byte[n]; ReadProcessMemory(h, (IntPtr)Read(h, p + 0x80), b, (IntPtr)n, IntPtr.Zero); return Encoding.Unicode.GetString(b).Replace('\0', '\n'); }
 public static string Long(string s) { var l = new StringBuilder(1000); GetLongPathName(s, l, 1000); return l.ToString(); }
 public static int Size(int w, int h) { var m = new byte[220]; BitConverter.GetBytes((short)220).CopyTo(m, 68); EnumDisplaySettings(null, -1, m); BitConverter.GetBytes(0x180000).CopyTo(m, 72); BitConverter.GetBytes(w).CopyTo(m, 172); BitConverter.GetBytes(h).CopyTo(m, 176); return ChangeDisplaySettings(m, 0); }
 // The scale of the screen as in the settings of Windows, in steps from the recommended one.
 public static string Scale(int steps) { uint p, m; GetDisplayConfigBufferSizes(2, out p, out m); var ps = new byte[p * 72]; var ms = new byte[m * 64]; QueryDisplayConfig(2, ref p, ps, ref m, ms, IntPtr.Zero); int lo = BitConverter.ToInt32(ps, 0), hi = BitConverter.ToInt32(ps, 4), id = BitConverter.ToInt32(ps, 8);
  var g = new int[] { -3, 32, lo, hi, id, 0, 0, 0 }; int a = DisplayConfigGetDeviceInfo(g); int b = DisplayConfigSetDeviceInfo(new int[] { -4, 24, lo, hi, id, Math.Min(steps + g[5], g[7]) }); return "scale: from " + g[5] + " to " + g[7] + ", was " + g[6] + " (" + a + " " + b + ")"; }
}
"@
[W]::SetProcessDPIAware() | Out-Null; [W]::SetThreadDpiAwarenessContext([IntPtr](-4)) | Out-Null
New-Item -ItemType Directory -Force $out | Out-Null
$script:bad = 0; $script:n = 0; $script:logs = 0; $inno = "${env:ProgramFiles(x86)}\Inno Setup 6"; $root = Split-Path (Split-Path $PSScriptRoot); $script:t0 = Get-Date
function Say($s) { "{0:mm\:ss} {1}" -f ((Get-Date) - $script:t0), $s | Out-Host }
function Check($name, $ok, $info) { if ($ok) { Say "ok    $name" } else { Say "FAIL  $name  $info"; $script:bad++; Shot "fail-$($name -replace '[^\w]+', '-')" } }

# ---- the words of a language: Inno Setup's own file, then the wizard's ----
$file = @{ en = 'Default'; tr = 'Languages\Turkish'; de = 'Languages\German'; cs = 'Languages\Czech'; sk = 'Languages\Slovak'; pl = 'Languages\Polish'; fr = 'Languages\French'; es = 'Languages\Spanish' }
function Words($l) { $w = @{}; foreach ($x in (Get-Content "$inno\Default.isl" -Encoding UTF8) + (Get-Content "$inno\$($file[$l]).isl" -Encoding UTF8) + ((Get-Content "$root\setup\languages.iss" -Encoding UTF8) -match "^$l\." -replace "^$l\.", '')) { if ($x -match '^(\w+)=(.*)$') { $w[$matches[1]] = $matches[2].Replace('%n', "`n") } }; $w }
function Plain($s) { ($s -replace '&', '' -replace '\s*[<>]\s*', '' -replace '\s+', ' ').Trim() }

# ---- windows ----
function Setups { Get-Process | Where-Object { $_.Name -like 'Cookimote-Setup*' -or $_.Name -like '_unins*' -or $_.Name -like 'unins000*' } }
function Find($class) { [W]::Top() | Where-Object { $_.C -eq $class } | Select-Object -First 1 }
function Wizard { Find 'TWizardForm' }
function Question { $s = @(Setups | ForEach-Object Id); [W]::Top() | Where-Object { $_.C -eq 'TTaskDialogForm' -or ($_.C -eq '#32770' -and $s -contains $_.P) } | Select-Object -First 1 }
function Texts($k) { if ($k) { ([W]::Kids($k.H) | Where-Object { $_.T -and $_.C -notmatch 'Button$' } | ForEach-Object T) -join ' | ' } else { '' } }
function Buttons($k) { if ($k) { [W]::Kids($k.H) | Where-Object { $_.C -match 'Button$' -and $_.T } } }
function Until($cond, $sec = 30, $step = 200) { $e = (Get-Date).AddSeconds($sec); do { if (& $cond) { return $true }; Start-Sleep -Milliseconds $step } while ((Get-Date) -lt $e); $false }
# A click of the mouse on the button with that name, in the window that $get finds. It may take a moment until it is there.
function Press($get, $t, $sec = 4) {
  $b = $null; Until { $b = Buttons (& $get) | Where-Object { $_.E -and (Plain $_.T) -eq (Plain $t) } | Select-Object -First 1; $script:hit = $b; $null -ne $b } $sec 60 | Out-Null
  if (-not $script:hit) { Say "no button '$t' among: $((Buttons (& $get) | ForEach-Object { $_.T + $(if (-not $_.E) { ' (off)' }) }) -join ', ')"; return $false }
  $why = [W]::Click($script:hit.H); if ($why) { Say "'$t' cannot be clicked: $why"; return $false }; $true }
function Shot($name, $k) { $r = if ($k) { [W]::SetForegroundWindow([IntPtr]$k.H) | Out-Null; Start-Sleep -Milliseconds 350; New-Object Drawing.Rectangle $k.L, $k.U, ($k.R - $k.L), ($k.B - $k.U) } else { [Windows.Forms.Screen]::PrimaryScreen.Bounds }; $b = New-Object Drawing.Bitmap $r.Width, $r.Height; $g = [Drawing.Graphics]::FromImage($b); $g.CopyFromScreen($r.Location, [Drawing.Point]::Empty, $r.Size); $script:n++; $b.Save(("$out\$what-{0:00}-$name.png" -f $script:n)); $g.Dispose(); $b.Dispose() }
function ShotOf($name, $get) { $k = & $get; if ($k) { Shot $name $k } else { Say "nothing to photograph for $name" } }

# ---- what there is on the PC ----
$script:work = "$env:TEMP\cookimote-setup"; $app = "$env:LOCALAPPDATA\Programs\Cookimote"; $odd = 'C:\ProgramData\cookimote-setup'; $cr = "$app\Cookimote.exe"
$menu = "$([Environment]::GetFolderPath('Programs'))\Cookimote.lnk"; $desk = "$([Environment]::GetFolderPath('Desktop'))\Cookimote.lnk"; $runkey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'; $settings = "$env:APPDATA\Cookimote\settings.json"
function Tools { Get-Process | Where-Object { $_.Name -in 'cargo', 'rustc', 'gcc', 'cc1', 'ld', 'as', 'nasm', 'windres', 'tar', 'x86_64-w64-mingw32-gcc', 'build-script-build', 'icacls' } }
function Running { Get-Process 'Cookimote' -ErrorAction SilentlyContinue }
# The row in the right-click menu: what it says, where it leads, and that nothing of it is there.
$rowkey = 'HKCU:\Software\Classes\*\shell\Cookimote'; $rowclass = 'HKCU:\Software\Classes\CLSID\{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}'; $star = Test-Path -LiteralPath 'HKCU:\Software\Classes\*'
function Row($l, $exe) { $t = (Get-Content "$PSScriptRoot\..\..\web\lang\$l.json" -Raw -Encoding UTF8 | ConvertFrom-Json).tray.menu; (Test-Path -LiteralPath $rowkey) -and (Get-ItemProperty -LiteralPath $rowkey).MUIVerb -eq $t -and (Get-ItemProperty -LiteralPath "$rowclass\LocalServer32").'(default)' -eq "`"$exe`" --send" }
function NoRow { -not (Test-Path -LiteralPath $rowkey) -and -not (Test-Path -LiteralPath $rowclass) -and (Test-Path -LiteralPath 'HKCU:\Software\Classes\*') -eq $star }
function NoNote { -not (Test-Path 'HKCU:\Software\Classes\AppUserModelId\ngbsta.Cookimote') -and -not (Test-Path 'HKCU:\Software\Classes\CLSID\{7E0B1C64-5D3F-4B0E-8C52-1F6A9D2E4B07}') }      # what Windows knows its notifications by
function RowIs { if (Test-Path -LiteralPath $rowkey) { "$((Get-ItemProperty -LiteralPath $rowkey).MUIVerb) $((Get-ItemProperty -LiteralPath "$rowclass\LocalServer32").'(default)')" } else { 'no row' } }
function Uninstaller { Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue | Get-ItemProperty | Where-Object DisplayName -like 'Cookimote*' }
function RunLine { (Get-ItemProperty $runkey -ErrorAction SilentlyContinue).'Cookimote' }
function Clean($when) {      # nothing of the setup itself is left; the uninstaller of Inno Setup leaves is-*-uninstall.tmp by design
  Check "${when}: no process is left" (-not (Tools) -and -not (Setups)) ((@(Tools) + @(Setups) | ForEach-Object Name) -join ' ')
  $x = @($script:work, $odd, "$env:TEMP\cookimote-setup.txt" | Where-Object { Test-Path -LiteralPath $_ }) + @(Get-ChildItem -LiteralPath $env:TEMP -Filter 'is-*' | Where-Object Name -notlike '*-uninstall.tmp' | ForEach-Object FullName) + @(Get-ChildItem -LiteralPath $env:TEMP -Filter 'Setup Log*' | ForEach-Object FullName)
  Check "${when}: no folder and no file is left" (-not $x) ($x -join ' ')
}
function Untouched($when) { Check "${when}: nothing is installed or registered" (-not (Test-Path $app) -and -not (Uninstaller) -and -not (Test-Path $menu) -and -not (Test-Path $desk) -and -not (RunLine) -and -not (Test-Path "$env:APPDATA\Cookimote") -and (NoRow)) (RowIs) }

# ---- steps ----
function Begin($l, $extra = '') { $script:w = Words $l; $script:logs++; $p = Start-Process $exe "/LANG=$l /LOG=`"$out\$what-$($script:logs).log`" $extra" -PassThru; if (-not (Until { Wizard } 40)) { Say 'the wizard did not come' }; Start-Sleep 1; $p }
# From the first page to the last one before it starts. There are fewer pages if a copy is installed already.
function Start-It { $w = $script:w; foreach ($i in 1..4) { if (Buttons (Wizard) | Where-Object { (Plain $_.T) -eq (Plain $w.ButtonInstall) }) { break }; Press { Wizard } $w.ButtonNext | Out-Null; Start-Sleep -Milliseconds 500 }; Press { Wizard } $w.ButtonInstall | Out-Null }
function Stage($key, $sec = 300) { $t = $script:w[$key]; Until { (Texts (Wizard)).Contains($t) } $sec 60 }
function Reach($s) {
  switch ($s) {
    'download' { Until { (Texts (Wizard)) -match 'gcc.zip|rustc.tar.xz' } 60 20 | Out-Null }
    'unpack' { Stage 'Unpacking' | Out-Null; Until { (Texts (Wizard)) -match 'rustc' } 60 60 | Out-Null }
    'compile' { Stage 'Parts' | Out-Null; Until { @(Get-Process rustc -ErrorAction SilentlyContinue).Count -gt 1 } 60 | Out-Null; Start-Sleep 12 }
    'last' { Stage 'Last' | Out-Null; Start-Sleep 12 }
    'cleaning' { Stage 'Cleaning' | Out-Null }
  }
  Say "at '$s', running: $((Tools | ForEach-Object Name | Sort-Object -Unique) -join ' '); $(Texts (Wizard))"
}
function Gone($p, $sec = 30) { $t = Get-Date; $ok = Until { $p.Refresh(); $p.HasExited -and -not (Setups) } $sec 100; Say "$(if ($ok) { 'gone' } else { 'still there' }) after $([math]::Round(((Get-Date) - $t).TotalSeconds, 1)) s"; $ok }
function Asked($when) { $w = $script:w; $ok = Until { Question } 25 50; $t = (Texts (Question)) -replace '\s+', ' '; Check "${when}: it asks in the right words" ($ok -and $t.Contains(($w.ExitSetupMessage -replace '\s+', ' ').Trim())) "'$t' $(([W]::Top() | ForEach-Object { "$($_.C) '$($_.T)' $($_.P)" }) -join '; ')"; $ok }
# Cancel, then No, and again with Yes. $how: the button, the cross of the window or the Esc key.
function Cancel($when, $p, $how = 'button', $once = $false) {
  $w = $script:w; $go = { switch ($how) { 'button' { Press { Wizard } $w.ButtonCancel | Out-Null } 'cross' { $k = Wizard; [W]::PostMessage([IntPtr]$k.H, 0x112, [IntPtr]0xF060, [IntPtr]::Zero) | Out-Null } 'esc' { [W]::SetForegroundWindow([IntPtr](Wizard).H) | Out-Null; Start-Sleep -Milliseconds 200; [Windows.Forms.SendKeys]::SendWait('{ESC}') } } }
  # A click in the very moment in which a program starts can get lost. Whoever sits there clicks again.
  $go2 = { & $go; if (-not (Until { Question } 3 50)) { Say "${when}: a second click"; & $go } }
  & $go2; if (-not (Asked $when)) { return }
  if (-not $once) {
    ShotOf "$when-question" { Question }; Press { Question } $w.ButtonNo | Out-Null; Check "${when}: No goes on" ((Until { -not (Question) } 5) -and (Wizard) -and -not $p.HasExited) ''; Start-Sleep 1; & $go2; if (-not (Asked "$when again")) { return }
  }
  Press { Question } $w.ButtonYes | Out-Null; Check "${when}: Yes closes it" (Gone $p 30) (Texts (Wizard)); Start-Sleep 1; Clean $when
}
function Silent($more = '') { $script:logs++; $s = Start-Process $exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=`"$out\$what-$($script:logs).log`" $more" -PassThru -Wait; $s.ExitCode }
function Finished { Buttons (Wizard) | Where-Object { (Plain $_.T) -eq (Plain $script:w.ButtonFinish) } }
# A copy that is installed already, and runs. Afterwards "Same" tells whether it is as it was.
function Old {
  Check 'installed' ((Silent '/LANG=sk /TASKS=desktop,autostart') -eq 0); Clean 'after a silent setup'; $j = Get-Content $settings -Raw | ConvertFrom-Json; Check 'a silent setup sets the language too' ($j.lang -eq 'sk') $j.lang; Check 'without its box there is no row in the right-click menu' (NoRow) (RowIs)
  Start-Process $cr '--tray'; Start-Sleep 6; $script:id = (Running).Id; $script:set = Get-Content $settings -Raw; Remember
}
function Remember { $script:hash = (Get-FileHash $cr).Hash; $script:time = (Get-Item $cr).LastWriteTime; $script:line = RunLine }
function Same($when, $restart) { $c = @(Running)
  Check "${when}: the installed copy is as it was" ((Get-FileHash $cr).Hash -eq $script:hash -and (Get-Item $cr).LastWriteTime -eq $script:time) "$((Get-Item $cr).LastWriteTime)"
  Check "${when}: so are the shortcuts, the start entry and the uninstaller" ((Test-Path $menu) -and (Test-Path $desk) -and (RunLine) -eq $script:line -and (Uninstaller) -and (Test-Path "$app\unins000.exe") -and (Test-Path "$app\unins000.dat")) "$(Test-Path $menu) $(Test-Path $desk) $(RunLine)"
  Check "${when}: it runs$(if ($restart) { ' again' } else { ' on' })" ($c.Count -eq 1 -and ($restart -or $c[0].Id -eq $script:id)) ($c | Out-String); $x = (Get-ChildItem $app | ForEach-Object Name | Sort-Object) -join ','; Check "${when}: nothing new in its folder" ($x -eq 'Cookimote.exe,unins000.dat,unins000.exe') $x }
function Pages($take) {      # welcome, folder, tasks, ready: the names in the texts are those on the buttons
  $w = $script:w; foreach ($s in 'welcome', 'folder', 'tasks', 'ready') { if ($s -ne 'welcome') { Press { Wizard } $w.ButtonNext | Out-Null; Start-Sleep 1 }; if ($take) { ShotOf "$s$take" { Wizard } }; $x = Texts (Wizard); if ($x -match '[<>]') { Check "${s}: no arrows in the text" $false $x } } }

switch -Wildcard ($what) {
  'full-*' {
    $p = Begin $what.Substring(5); $w = $script:w; $x = Texts (Wizard); Check 'welcome text' ($x.Replace("`r", '').Replace("`n", '').Contains($w.WelcomeLabel2.Replace('[name]', 'Cookimote').Replace("`n", ''))) $x; Pages '-'
    $x = Plain (Texts (Wizard)); Check 'the text names the button that is there' ($x.Contains((Plain $w.ButtonInstall)) -and $x.Contains((Plain $w.ButtonBack))) $x; Check 'the buttons are Back, Install, Cancel' (((Buttons (Wizard) | ForEach-Object { Plain $_.T } | Sort-Object) -join ',') -eq ((@($w.ButtonBack, $w.ButtonInstall, $w.ButtonCancel) | ForEach-Object { Plain $_ } | Sort-Object) -join ',')) ((Buttons (Wizard) | ForEach-Object T) -join ',')
    Press { Wizard } $w.ButtonInstall | Out-Null; $seen = @{}; $script:none = 0; $script:all = 0; $stages = 'Downloading', 'Unpacking', 'Parts', 'Last', 'Cleaning', 'WizardInstalling'
    $script:wait = 0
    Until { $k = Wizard; $ms = [W]::Answer($k.H); if ($ms -gt $script:wait) { $script:wait = $ms; $script:where = Texts $k }; $all = @([W]::Kids($k.H)); $x = ($all | Where-Object { $_.T -and $_.C -notmatch 'Button$' } | ForEach-Object T) -join ' | '; $b = ($all | Where-Object { $_.C -match 'Button$' -and ($_.T -or -not $_.S) } | ForEach-Object { if ($_.S) { Plain $_.T } else { '?' } }) -join ','; if (Finished) { return $true }
      if ($seen.Count -and $b -ne '?') { $script:all++; if ($b -ne (Plain $w.ButtonCancel)) { $script:none++; Say "buttons: '$b' at $x" } }; foreach ($s in $stages) { if (-not $seen[$s] -and $x.Contains($w[$s])) { $seen[$s] = 1; if ($s -in 'Downloading', 'Unpacking', 'Parts', 'Last') { Start-Sleep 2 }; ShotOf $s { Wizard }; Say $s } }; if ([W]::IsHungAppWindow([IntPtr]$k.H)) { Check 'it answers' $false $x }; $false } 600 100 | Out-Null
    Check 'every stage was seen' ($seen.Count -ge 4) ($seen.Keys -join ' '); Check 'only one button while it works, Cancel' ($script:none -eq 0 -and $script:all -gt 50) "$($script:none) of $($script:all)"; Say "the longest time without an answer: $($script:wait) ms at $($script:where)"; Check 'it never stops answering, as Windows calls it after five seconds' ($script:wait -lt 5000) "$($script:wait) ms"; Check 'finished' (Finished); ShotOf 'finished' { Wizard }; $x = Texts (Wizard); Check 'last page in the right words' ($x.Contains($w.FinishedHeadingLabel.Replace('[name]', 'Cookimote'))) $x
    Press { Wizard } $w.ButtonFinish | Out-Null; Until { -not (Setups) } 20 | Out-Null; Check 'the app starts' (Until { Running } 15); Start-Sleep 12; Clean 'after installing'
    $c = Running; Check 'one copy, from the right folder' (@($c).Count -eq 1 -and $c.Path -eq $cr) ($c | Out-String); $e = [W]::Env($c.Handle); $temp = if ($e -match '(?m)^TEMP=(.*)$') { $matches[1] }; Check 'it does not inherit the environment of the compilers' ($e.Length -gt 200 -and $e -notmatch 'cookimote-setup|CARGO_|RUSTFLAGS' -and (Test-Path $temp)) "$($e.Length) TEMP=$temp"
    $j = Get-Content $settings -Raw -Encoding UTF8 | ConvertFrom-Json; Check 'the app goes on in the language of the setup' ($j.lang -eq $what.Substring(5) -and $null -ne $j.devices -and $j.favs.Count -eq 3) $j.lang; ShotOf 'app' { Find 'CookimoteWindow' }; Check 'the right-click menu has its row, in the same language' (Row $what.Substring(5) $cr) (RowIs)
    Start-Process "$app\unins000.exe"; Until { Question } 20 | Out-Null; $x = (Texts (Question)) -replace '\s+', ' '; Check 'removing asks in the same language' ($x.Contains(($w.ConfirmUninstall.Replace('%1', 'Cookimote') -replace '\s+', ' '))) $x; ShotOf 'remove' { Question }; Press { Question } $w.ButtonYes | Out-Null
    Check 'it asks about the settings' (Until { (Texts (Question)).Contains($w.DeleteSettings) } 40) (Texts (Question)); ShotOf 'remove-settings' { Question }; Press { Question } $w.ButtonYes | Out-Null; Until { (Buttons (Question) | ForEach-Object { Plain $_.T }) -contains (Plain $w.ButtonOK) } 20 | Out-Null; ShotOf 'removed' { Question }; Press { Question } $w.ButtonOK | Out-Null; Until { -not (Setups) } 20 | Out-Null; Start-Sleep 3
    Clean 'after removing'; Untouched 'after removing'
  }
  'dialog' {
    $box = { [W]::Kids((Find 'TSetupForm').H) | Where-Object C -like '*ComboBox*' }; $open = { $script:p = Start-Process $exe -PassThru; Until { Find 'TSetupForm' } 30 | Out-Null; Start-Sleep -Milliseconds 800 }; $en = Words 'en'
    & $open; $c = & $box; $count = [W]::SendMessage([IntPtr]$c.H, 0x146, [IntPtr]::Zero, [IntPtr]::Zero).ToInt32(); Check 'eight languages to choose from' ($count -eq 8) $count; Check 'the one of Windows is selected' ($c.T -eq 'English') "$($c.T), Windows: $((Get-UICulture).Name)"
    Press { Find 'TSetupForm' } $en.ButtonCancel | Out-Null; Check 'Cancel in the dialog closes setup' (Gone $script:p 15); Clean 'after the dialog'; Untouched 'after the dialog'
    $order = 'cs', 'de', 'en', 'es', 'fr', 'pl', 'sk', 'tr'
    for ($i = 0; $i -lt 8; $i++) {
      $l = $order[$i]; $w = Words $l; & $open; $cb = [IntPtr](& $box).H; [W]::SendMessage($cb, 0x14E, [IntPtr]$i, [IntPtr]::Zero) | Out-Null; [W]::SendMessage([W]::GetParent($cb), 0x111, [IntPtr](1 * 65536), $cb) | Out-Null; Start-Sleep -Milliseconds 300; $k = Find 'TSetupForm'; $name = (& $box).T; ShotOf "language-$l" { Find 'TSetupForm' }
      Check "the first window speaks $l at once" ($k.T -eq $w.SelectLanguageTitle -and (Texts $k).Contains($w.SelectLanguageLabel) -and ((Buttons $k | ForEach-Object T | Sort-Object) -join ',') -eq (($w.ButtonOK, $w.ButtonCancel | Sort-Object) -join ',')) "$($k.T) | $(Texts $k) | $((Buttons $k | ForEach-Object T) -join ',')"
      Press { Find 'TSetupForm' } $w.ButtonOK | Out-Null; Until { Wizard } 20 | Out-Null; Start-Sleep 1; Check "only one window $l" (-not (Find 'TSetupForm')) ''; Check "it is in front $l" ([W]::Front() -eq (Wizard).H) ''
      $x = Texts (Wizard); $hit = $file.Keys | Where-Object { $x.Contains((Words $_).WelcomeLabel1.Replace('[name]', 'Cookimote')) }; Check "'$name' leads to its own wizard: $hit" ("$hit" -eq $l) "$hit"; $script:w = $w
      $p = Get-Process -Id (Wizard).P; Cancel "first page $l" $p 'button' $true }
    Untouched 'after all of them'
    foreach ($l in $file.Keys) { $p = Begin $l; $w = $script:w; $q = Start-Process $exe "/LANG=$l" -PassThru; Until { Question } 15 | Out-Null; ShotOf "second-$l" { Question }; $x = (Texts (Question)) -replace '\s+', ' '; Check "a second setup says so: $l" ($x.Contains(($w.SetupAppRunningError -replace '\s+', ' ')) -and $x.Contains((Plain $w.ButtonOK)) -and $x.Contains((Plain $w.ButtonCancel))) $x; Press { Question } $w.ButtonCancel | Out-Null; Until { $q.HasExited } 10 | Out-Null; Cancel "one after two $l" $p 'button' $true }
  }
  'scale' {      # the usual size of a notebook's screen: 1920 x 1080 at 150 %
    Say "size: $([W]::Size(1920, 1080))"; Start-Sleep 2; foreach ($s in 0, 1, 2, 3) { Say ([W]::Scale($s)); Start-Sleep 3; $p = Begin 'en'; $dpi = [W]::GetDpiForWindow([IntPtr](Wizard).H); Say "dpi $dpi"; Press { Wizard } $script:w.ButtonCancel | Out-Null; Until { Question } 10 | Out-Null; Press { Question } $script:w.ButtonYes | Out-Null; Gone $p 15 | Out-Null; if ($dpi -ge 144) { break } }
    $p = Start-Process $exe -PassThru; Until { Find 'TSetupForm' } 30 | Out-Null; Start-Sleep 1; $cb = [IntPtr]([W]::Kids((Find 'TSetupForm').H) | Where-Object C -like '*ComboBox*').H
    for ($i = 0; $i -lt 8; $i++) { [W]::SendMessage($cb, 0x14E, [IntPtr]$i, [IntPtr]::Zero) | Out-Null; [W]::SendMessage([W]::GetParent($cb), 0x111, [IntPtr](1 * 65536), $cb) | Out-Null; Start-Sleep -Milliseconds 300; ShotOf "language-$i" { Find 'TSetupForm' } }
    Press { Find 'TSetupForm' } (Words 'tr').ButtonCancel | Out-Null; Check 'Cancel closes the first window' (Gone $p 15)
    foreach ($l in $file.Keys) { $p = Begin $l; Pages "-$l"; Cancel "ready $l" $p 'button' $true }; Untouched 'scale'
  }
  'cancel-*' {
    $s = $what.Substring(7); $l = @{ download = 'de'; unpack = 'cs'; compile = 'tr'; last = 'fr'; cleaning = 'en'; install = 'pl' }[$s]
    if ($s -eq 'install') {      # something that does not quit gives us the time to press Cancel
      $h = [W]::Host(); $p = Begin $l '/TASKS=desktop,autostart'; Start-It; Check 'installing' (Until { (Texts (Wizard)).Contains($script:w.WizardInstalling) } 500 50) (Texts (Wizard)); Press { Wizard } $script:w.ButtonCancel | Out-Null; if (Asked 'install') { ShotOf 'install-question' { Question }; Press { Question } $script:w.ButtonYes | Out-Null; Check 'install: Yes closes it' (Gone $p 40) (Texts (Wizard)); Start-Sleep 1; Clean 'install' }; [W]::DestroyWindow($h) | Out-Null
    } else {
      if ($s -eq 'cleaning') { $p = Begin $l; Start-It; Stage 'Last' | Out-Null; $f = [IO.File]::Open("$($script:work)\rust\bin\cargo.exe", 'Open', 'Read', 'Read') } else { $p = Begin $l; Start-It }      # a file that is held makes it last longer
      Reach $s; if ($s -eq 'cleaning') { Check 'cleaning: the window answers' (-not [W]::IsHungAppWindow([IntPtr](Wizard).H)); Press { Wizard } $script:w.ButtonCancel | Out-Null; if (Asked 'cleaning') { $f.Close(); Press { Question } $script:w.ButtonYes | Out-Null; Check 'cleaning: Yes closes it' (Gone $p 30); Start-Sleep 1; Clean 'cleaning' }; $f.Close() } else { Cancel $s $p (@{ unpack = 'cross'; last = 'esc' }[$s], 'button' | Where-Object { $_ } | Select-Object -First 1) } }
    Untouched $s
    # and it can be installed right after that
    if ($s -eq 'download') { Check 'then it installs' ((Silent '/LANG=de') -eq 0 -and (Test-Path $cr)); Clean 'then' }
  }
  'over-*' {
    $s = $what.Substring(5); Old
    if ($s -in 'download', 'compile') { $p = Begin (@{ download = 'es'; compile = 'sk' }[$s]); Start-It; Reach $s; Cancel $s $p; Same $s $false }
    if ($s -eq 'locked') {      # The exe cannot be replaced: Windows' own question comes, and cancelling there brings everything back.
      $p = Begin 'tr'; Start-It; Stage 'Cleaning' | Out-Null; $f = [IO.File]::Open($cr, 'Open', 'Read', 'Read'); Until { Question } 60 | Out-Null; ShotOf 'locked' { Question }; Say (Texts (Question)); Press { Question } $script:w.AbortRetryIgnoreCancel | Out-Null; Start-Sleep 1; if (Question) { Say (Texts (Question)); ShotOf 'locked-then' { Question } }
      $f.Close(); Check 'locked: it closes' (Gone $p 40) (Texts (Question)); Start-Sleep 5; Clean 'locked'; Same 'locked' $true }
    if ($s -eq 'link') {      # a shortcut that cannot be written: it says so and goes on
      $p = Begin 'de' '/TASKS=desktop'; Start-It; Stage 'Cleaning' | Out-Null; $f = [IO.File]::Open($desk, 'Open', 'Read', 'Read'); Until { Question } 60 | Out-Null; ShotOf 'link' { Question }; Say (Texts (Question)); $f.Close(); Press { Question } $script:w.ButtonOK | Out-Null; Check 'link: it goes on' (Until { Finished } 20) (Texts (Wizard)); Check 'link: the exe is new' ((Get-Item $cr).LastWriteTime -ne $script:time); Press { Wizard } $script:w.ButtonFinish | Out-Null; Start-Sleep 8; Clean 'link'; Check 'link: it runs' (@(Running).Count -eq 1) }
    if ($s -eq 'portable') {      # the portable one is in use so far, also started with Windows: the installed one takes its place
      $mine = 'C:\portable\Cookimote.exe'; New-Item -ItemType Directory -Force 'C:\portable' | Out-Null; Copy-Item $cr $mine; Start-Process "$app\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES' -Wait; Start-Sleep 5; $was = Get-Content $settings -Raw | ConvertFrom-Json; Start-Process $mine '--tray'; Start-Sleep 5; $id = (Running).Id; New-ItemProperty $runkey 'Cookimote' -Value "`"$mine`" --tray" -Force | Out-Null
      $p = Begin 'tr'; Start-It; Reach 'compile'; Cancel 'portable' $p 'button' $true; Check 'cancelled: the portable one runs on' ((Running).Id -eq $id -and (RunLine) -eq "`"$mine`" --tray") (RunLine)
      $p = Begin 'tr'; Start-It; Check 'installed next to it' (Until { Finished } 500) (Texts (Wizard)); Press { Wizard } $script:w.ButtonFinish | Out-Null; Until { -not (Setups) } 20 | Out-Null; Start-Sleep 6; $c = @(Running); Check 'only the installed one runs' ($c.Count -eq 1 -and $c[0].Path -eq $cr) ($c | ForEach-Object Path); Check 'Windows starts the installed one from now on' ((RunLine) -eq "`"$cr`" --tray") (RunLine); $j = Get-Content $settings -Raw | ConvertFrom-Json; Check 'the phones stay paired, the language stays' (($j.devices | ConvertTo-Json -Depth 5) -eq ($was.devices | ConvertTo-Json -Depth 5) -and $j.lang -eq $was.lang) $j.lang; Check 'the portable one is still there' (Test-Path $mine); Clean 'portable, then' }
    if ($s -eq 'install') {      # cancelled while the new copy is being put in place: the old one comes back and is started again
      Running | Stop-Process -Force; Start-Sleep 1; $h = [W]::Host(); $p = Begin 'fr'; Start-It; Check 'installing' (Until { (Texts (Wizard)).Contains($script:w.WizardInstalling) } 500 50) (Texts (Wizard)); Press { Wizard } $script:w.ButtonCancel | Out-Null; if (Asked 'install') { Press { Question } $script:w.ButtonYes | Out-Null; Check 'install: Yes closes it' (Gone $p 40) (Texts (Wizard)); Start-Sleep 5; Clean 'install'; Same 'install' $true }; [W]::DestroyWindow($h) | Out-Null }
  }
  'update' {      # over a running copy; a language chosen before stays
    Old; $was = $script:set | ConvertFrom-Json; Running | Stop-Process -Force; Start-Sleep 1; [IO.File]::WriteAllText($settings, ($script:set -replace '"lang":\s*"sk"', '"lang": "fr"')); (Get-Item $cr).LastWriteTime = '2020-01-01'; Start-Process $cr '--tray'; Start-Sleep 6
    Check 'update' ((Silent '/LANG=pl /TASKS=desktop,autostart,menu') -eq 0); Check 'update: the row in the right-click menu, in the language of the program' (Row 'fr' $cr) (RowIs); Clean 'update'; Check 'update: the exe is new' ((Get-Item $cr).LastWriteTime.Year -gt 2020); Check 'update: the old copy was closed' (-not (Running)); $j = Get-Content $settings -Raw | ConvertFrom-Json; Check 'update: the language chosen before stays, the phones too' ($j.lang -eq 'fr' -and ($j.devices | ConvertTo-Json -Depth 5) -eq ($was.devices | ConvertTo-Json -Depth 5)) $j.lang; Check 'update: shortcuts and start entry stay' ((Test-Path $menu) -and (Test-Path $desk) -and (RunLine) -eq $script:line)
    $name = "M$([char]0xFC)zik $([char]0x97F3)$([char]0x697D) $([char]0x11F)$([char]0x10D)$([char]0x142)"; $set = $script:set -replace '"lang":\s*"sk"', '"lang": ""' -replace '"name":\s*"YouTube"', ('"name": "' + $name + '"')
    # Switched off in the window of the program. The next update leaves it like that.
    Start-Process $cr '--menu-off' -Wait; Check 'the row can be taken away' (NoRow) (RowIs); $set = $set -replace '"no_menu":\s*false', '"no_menu": true'
    [IO.File]::WriteAllText($settings, $set); $p = Begin 'pl'; Start-It; Check 'update with the wizard' (Until { Finished } 500) (Texts (Wizard)); ShotOf 'finished' { Wizard }; Press { Wizard } $script:w.ButtonFinish | Out-Null; Check 'update: it is started again' (Until { Running } 20); Start-Sleep 5; $j = Get-Content $settings -Raw -Encoding UTF8 | ConvertFrom-Json; Check 'update: without a choice it takes the one of the setup' ($j.lang -eq 'pl' -and ($j.devices | ConvertTo-Json -Depth 5) -eq ($was.devices | ConvertTo-Json -Depth 5)) $j.lang; Check 'update: names in any script stay as they were' ($set.Contains($name) -and ($j.favs | ForEach-Object name) -contains $name) (($j.favs | ForEach-Object name) -join ', '); Clean 'update again'
    Check 'update: the row that was switched off stays off' (NoRow) (RowIs); Start-Process $cr '--menu-on' -Wait; Check 'and comes back if it is wanted' (Row 'pl' $cr) (RowIs)
    Start-Process "$app\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES' -Wait; Start-Sleep 5; Check 'removed while running, settings kept' ((NoRow) -and (NoNote) -and -not (Test-Path $app) -and -not (Running) -and (Test-Path $settings) -and -not (Test-Path $menu) -and -not (Test-Path $desk) -and -not (RunLine) -and -not (Uninstaller))
  }
  'net-*' {
    $hosts = "$env:SystemRoot\System32\drivers\etc\hosts"; $old = Get-Content $hosts -Raw; Say ((Get-NetFirewallProfile | ForEach-Object { "$($_.Name) $($_.Enabled)" }) -join ', ')
    # Nothing gets through any more to and from this setup, as if the cable were pulled.
    function Cut($silent) { $s = Get-Process 'Cookimote-Setup.tmp'; $ips = @(Get-NetTCPConnection -OwningProcess $s.Id -State Established -ErrorAction SilentlyContinue | ForEach-Object RemoteAddress | Sort-Object -Unique); if (-not $silent) { Set-NetFirewallProfile -All -Enabled True -DefaultInboundAction Allow -DefaultOutboundAction Allow; foreach ($d in 'Outbound', 'Inbound') { New-NetFirewallRule -DisplayName cut -Direction $d -Program ([W]::Long($s.Path)) -Action Block | Out-Null } }; $no = (Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Select-Object -First 1).NextHop -replace '\d+$', '251'; foreach ($i in $ips) { route.exe add $i mask 255.255.255.255 $no 2>&1 | Out-Null }; $script:ips = $ips; Say "cut from $ips" }
    function Uncut { Remove-NetFirewallRule -DisplayName cut -ErrorAction SilentlyContinue; foreach ($i in $script:ips) { route.exe delete $i 2>&1 | Out-Null } }
    if ($what -eq 'net-none') {      # no connection at all, then it comes back
      "`n127.0.0.1 static.rust-lang.org`n127.0.0.1 github.com" | Add-Content $hosts; ipconfig /flushdns | Out-Null; $p = Begin 'tr'; $w = $script:w; Start-It; Until { Question } 90 | Out-Null; $x = Texts (Question); Check 'it says so' ($x.Contains($w.NoInternet)) $x; Check 'it names the button' ($x.Contains($w.Again.Replace('%1', (Plain $w.ButtonInstall)))) $x; ShotOf 'no-connection' { Question }
      Press { Question } $w.ButtonOK | Out-Null; Start-Sleep 1; ShotOf 'after' { Wizard }; [IO.File]::WriteAllText($hosts, $old); ipconfig /flushdns | Out-Null; Check 'the same button is there again' (Press { Wizard } $w.ButtonInstall); Check 'now it goes on' (Stage 'Parts' 200) (Texts (Wizard)); Cancel 'none' $p 'button' $true; Untouched 'none' }
    if ($what -eq 'net-cut') {
      $p = Begin 'cs'; $w = $script:w; Start-It; Until { (Texts (Wizard)) -match 'gcc.zip|rustc.tar.xz' } 30 60 | Out-Null; Cut; $t = Get-Date; Until { (Question) -or (Tools) } 120 | Out-Null; Say "after $([int]((Get-Date) - $t).TotalSeconds) s: $(Texts (Wizard))"; $x = Texts (Question); Check 'it says so' ($x.Contains($w.NoInternet)) $x; ShotOf 'cut' { Question }; Press { Question } $w.ButtonOK | Out-Null; Uncut; Check 'then it goes on' ((Press { Wizard } $w.ButtonInstall) -and (Stage 'Parts' 200)) (Texts (Wizard)); Cancel 'cut' $p 'button' $true; Untouched 'cut' }
    if ($what -eq 'net-hang') {      # Cancel while nothing comes any more: the window goes at once
      $p = Begin 'es'; $w = $script:w; Start-It; Until { (Texts (Wizard)) -match 'gcc.zip|rustc.tar.xz' } 30 60 | Out-Null; Cut $true; Start-Sleep 3; Say (Texts (Wizard)); Press { Wizard } $w.ButtonCancel | Out-Null; if (Asked 'hang') { Press { Question } $w.ButtonYes | Out-Null; Check 'the window goes within four seconds' (Until { -not (Wizard) } 4) (Texts (Wizard)); $q = Start-Process $exe '/LANG=es' -PassThru; Until { Question } 8 | Out-Null; if (Question) { ShotOf 'second' { Question } }; Check 'setup ends' (Until { $p.HasExited } 100); if (Question) { Press { Question } $w.ButtonOK | Out-Null }; Check 'then the next one opens' (Until { Wizard } 20); Cancel 'the next one' $q 'button' $true }; Uncut; Untouched 'hang' }
    if ($what -eq 'net-kill') {      # killed in the middle of it: the compilers go with it, and the next start clears up
      $p = Begin 'en'; Start-It; Reach 'compile'; $n = @(Tools).Count; Setups | Stop-Process -Force; Start-Sleep 2; Check "$n compilers are gone too" ($n -gt 0 -and -not (Tools)) ((Tools | ForEach-Object Name) -join ' '); Say "left: $((Get-ChildItem $env:TEMP -Filter 'is-*' | ForEach-Object Name) -join ' ') $(Test-Path $script:work)"; Set-Content "$($script:work)\old" 'x'
      $p = Begin 'fr'; Start-It; Until { (Texts (Wizard)) -match 'gcc.zip|rustc.tar.xz' } 60 60 | Out-Null; Check 'the next start throws the rest away' (-not (Test-Path "$($script:work)\old")); Cancel 'after a kill' $p 'button' $true; Untouched 'after a kill' }
  }
  'disk-*' {      # a drive of its own for the temporary folder, so that it can be filled
    "create vdisk file=C:\small.vhdx maximum=3700 type=expandable`nselect vdisk file=C:\small.vhdx`nattach vdisk`ncreate partition primary`nformat fs=ntfs quick`nassign letter=S" | Set-Content C:\dp.txt -Encoding ascii; diskpart /s C:\dp.txt | Select-Object -Last 2; New-Item -ItemType Directory S:\Temp | Out-Null; $env:TEMP = $env:TMP = 'S:\Temp'; $script:work = 'S:\Temp\cookimote-setup'
    function Free { (New-Object IO.DriveInfo 'S').AvailableFreeSpace }
    function Fill($leave) { $n = 0; while ((Free) -gt $leave + 2MB -and $n -lt 60) { $n++; $size = [long](((Free) - $leave) * 0.7); fsutil file createnew "S:\fill$n" $size 2>&1 | Out-Null }; Say "free on S: $([math]::Round((Free) / 1MB, 1)) MB after $n files" }
    $l = @{ small = 'tr'; full = 'de'; held = 'pl'; other = 'sk' }[$what.Substring(5)]
    if ($what -eq 'disk-small') { Fill 1GB; $p = Begin $l; $w = $script:w; Start-It; Until { Question } 20 | Out-Null; $x = Texts (Question); Check 'it says so before loading anything' ($x.Contains($w.NoSpace.Replace('%1', 'S:'))) $x }
    if ($what -eq 'disk-full') { $p = Begin $l; $w = $script:w; Start-It; Reach 'compile'; Fill 0; Until { Question } 300 | Out-Null; $x = Texts (Question); Check 'it says so' ($x.Contains($w.NoSpace.Replace('%1', 'S:'))) $x }
    if ($what -eq 'disk-held') { $p = Begin $l; $w = $script:w; Start-It; Stage 'Unpacking' | Out-Null; Until { Test-Path "$($script:work)\rust\bin\cargo.exe" } 120 50 | Out-Null; $h = "$($script:work)\target\release\deps\hold"; New-Item -ItemType Directory -Force (Split-Path $h) | Out-Null; $f = $null; Until { try { $script:f = [IO.File]::Open("$($script:work)\app\Cargo.lock", 'Open', 'Read', 'None'); $true } catch { $false } } 60 10 | Out-Null; $t = Get-Date; Until { Question } 60 | Out-Null; Say "after $([int]((Get-Date) - $t).TotalSeconds) s"; $x = Texts (Question); Check 'it says so' ($x.Contains($w.Held)) $x }
    if ($what -eq 'disk-other') { $p = Begin $l; $w = $script:w; Start-It; Until { Test-Path "$($script:work)\app\src\main.rs" } 200 20 | Out-Null; Add-Content "$($script:work)\app\src\main.rs" 'not rust'; Until { Question } 300 | Out-Null; $x = Texts (Question); $r = 'S:\Temp\cookimote-setup.txt'; Check 'it gives the reason and says where the details are' ($x.Contains($w.Failed) -and $x -match 'error' -and $x.Contains($r) -and (Test-Path $r) -and (Get-Content $r).Count -gt 3) $x; Get-Content $r -Tail 4 }
    Check 'it names the button' ($x.Contains($w.Again.Replace('%1', (Plain $w.ButtonInstall)))) $x; ShotOf 'failed' { Question }; Press { Question } $w.ButtonOK | Out-Null; if ($script:f) { $script:f.Close() }; Remove-Item S:\fill*; Start-Sleep 1; ShotOf 'after' { Wizard }
    # and after that it still works
    Check 'again' (Press { Wizard } $w.ButtonInstall); Check 'then it is compiled and installed' (Until { Finished } 500) (Texts (Wizard)); Press { Wizard } $w.ButtonFinish | Out-Null; Until { -not (Setups) } 20 | Out-Null; Start-Sleep 6; Clean $what; Check 'it runs' (Running)
  }
  'odd' {      # a user whose name has Turkish letters, a space and an "&"
    $o = "C:\t\$([char]0xC7)a$([char]0x11F)r$([char]0x131) $([char]0xD6)z & Co"; New-Item -ItemType Directory -Force "$o\Temp" | Out-Null; $env:TEMP = $env:TMP = "$o\Temp"; $dir = "$o\Cookimote"; $e = "$dir\Cookimote.exe"
    $s = Start-Process $exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LANG=cs /TASKS=desktop,autostart /DIR=`"$dir`" /LOG=`"$out\odd.log`"" -PassThru; Check 'the compilers work in a plain folder' (Until { Test-Path "$odd\target" } 240) ''; Say ((icacls $odd | Select-Object -First 3) -join ' '); $s.WaitForExit(); Check 'installed' ($s.ExitCode -eq 0 -and (Test-Path -LiteralPath $e)) $s.ExitCode; Clean 'odd'
    Start-Process -FilePath $e; Start-Sleep 10; $c = Running; $port = (Get-NetTCPConnection -State Listen -OwningProcess $c.Id | Select-Object -First 1).LocalPort; $r = curl.exe -s -o NUL -w '%{http_code}' "http://127.0.0.1:$port/"; Check 'runs and answers' ($r -eq '200') $r; Check 'starts with Windows' ((RunLine) -eq "`"$e`" --tray") (RunLine)
    ShotOf 'app' { Find 'CookimoteWindow' }; Start-Process -FilePath "$dir\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES' -Wait; Start-Sleep 5; Check 'removed' (-not (Test-Path -LiteralPath $dir) -and -not (Running))
    # a short name that hides such letters
    $sh = (New-Object -ComObject Scripting.FileSystemObject).GetFolder("$o\Temp").ShortPath; Say "short: $sh"; $env:TEMP = $env:TMP = $sh; $p = Begin 'sk'; Start-It; Stage 'Unpacking' | Out-Null; Start-Sleep 1; Check 'a short name does not fool it' ($sh -notmatch '~' -or (Test-Path "$odd\rust")) ''; Cancel 'odd-unpack' $p
  }
}
Say "$($script:bad) failed"
exit $script:bad
