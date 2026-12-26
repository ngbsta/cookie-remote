# Opens the finished program on a real Windows, chooses every theme with a real mouse, takes pictures, and checks the frame, the page and what is kept.
#   themes.ps1 <Cookimote.exe> <folder for pictures>
param($exe, $out)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing @"
using System; using System.Drawing; using System.Threading; using System.Runtime.InteropServices;
public class T {
 struct P { public int X, Y; } struct Q { public int L, T, R, B; }
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern IntPtr FindWindow(string c, string t); [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int t, uint f);
 [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y); [DllImport("user32.dll")] static extern void mouse_event(uint f, int x, int y, int d, IntPtr e);
 [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr h, ref P p); [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out Q r); [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Q r);
 [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h); [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c);
 public static IntPtr Window() { var h = FindWindow("CookimoteWindow", null); return h != IntPtr.Zero && IsWindowVisible(h) ? h : IntPtr.Zero; }
 public static double Scale(IntPtr h) { return GetDpiForWindow(h) / 96.0; }
 public static string Size(IntPtr h) { Q q; GetClientRect(h, out q); return Math.Round(q.R / Scale(h)) + "x" + Math.Round(q.B / Scale(h)); }
 // In points of the page.
 public static void Point(IntPtr h, double x, double y, bool press) { var p = new P(); p.X = (int)(x * Scale(h)); p.Y = (int)(y * Scale(h)); ClientToScreen(h, ref p); SetForegroundWindow(h); SetWindowPos(h, (IntPtr)(-1), 0, 0, 0, 0, 3); Thread.Sleep(80);
  SetCursorPos(p.X, p.Y); if (press) { Thread.Sleep(60); mouse_event(2, 0, 0, 0, IntPtr.Zero); Thread.Sleep(50); mouse_event(4, 0, 0, 0, IntPtr.Zero); } }
 public static Bitmap Shot(IntPtr h) { Q q; GetWindowRect(h, out q); var b = new Bitmap(q.R - q.L, q.B - q.T); using (var g = Graphics.FromImage(b)) g.CopyFromScreen(q.L, q.T, 0, 0, b.Size); return b; }
 public static int[] Bar(IntPtr h) { var p = new P(); ClientToScreen(h, ref p); Q q; GetWindowRect(h, out q); return new[] { p.X - q.L, p.Y - q.T }; }
}
"@
[T]::SetThreadDpiAwarenessContext([IntPtr](-4)) | Out-Null
New-Item -ItemType Directory -Force $out | Out-Null
$script:bad = 0; $settings = "$env:APPDATA\Cookimote\settings.json"
function Check($name, $ok, $info) { if ($ok) { "ok    $name" } else { "FAIL  $name  $info"; $script:bad++ } }
function Until($cond, $sec = 30) { $e = (Get-Date).AddSeconds($sec); do { if (& $cond) { return $true }; Start-Sleep -Milliseconds 50 } while ((Get-Date) -lt $e); $false }
function Kept { try { (Get-Content $settings -Raw | ConvertFrom-Json).skin } catch { '' } }
function Hex($c) { '{0:x2}{1:x2}{2:x2}' -f $c.R, $c.G, $c.B }
function Near($a, $b, $d = 4) { $x = [Convert]::ToInt32($a, 16); $y = [Convert]::ToInt32($b, 16); -not (0, 8, 16 | Where-Object { [math]::Abs((($x -shr $_) -band 255) - (($y -shr $_) -band 255)) -gt $d }) }
# the colour of the title bar next to its words, and of the page right below it
function Colours($h) { $b = [T]::Shot($h); $o = [T]::Bar($h); $r = @((Hex $b.GetPixel([int]($b.Width * .55), [int]($o[1] * .5))), (Hex $b.GetPixel($o[0] + 4, $b.Height - $o[0] - 12))); $b.Dispose(); $r }
function Open { $script:p = Start-Process $exe -PassThru; if (-not (Until { [T]::Window() -ne [IntPtr]::Zero } 40)) { throw 'no window' }; [T]::Window() }
$bar = [ordered]@{ pixel = '0c0b26'; plain = '262626'; oven = '1f6d66'; milk = '152151' }; $at = @{ milk = 230; oven = 279; pixel = 328; plain = 377 }      # how far down in the list; test_window.py says so when they move
# A theme is chosen in two clicks: the row that opens the list, and a line in it.
function Choose($h, $n) { [T]::Point($h, 363, 428, $true); Start-Sleep -Milliseconds 400; [T]::Point($h, 293, $at[$n], $true) }

$h = Open; Check 'the page is there' (Until { $c = Colours $h; -not (Near $c[1] $c[0] 1) } 90) ''; Start-Sleep 2; Check 'the window has its size' ([T]::Size($h) -eq '720x585') ([T]::Size($h)); $c = Colours $h; Check 'starts in Milk' (Near $c[0] $bar.milk) ($c -join ' '); $foot = @{ milk = $c[1] }
$b = [T]::Shot($h); $b.Save("$out\window-first.png"); $b.Dispose()
foreach ($n in $bar.Keys) {
  Choose $h $n; Start-Sleep -Milliseconds 120; $b = [T]::Shot($h); $b.Save("$out\window-$n-changing.png"); $b.Dispose()
  Check "${n}: kept after a click" (Until { (Kept) -eq $n } 5) (Kept); [T]::Point($h, 600, 520, $false); Start-Sleep 2
  $c = Colours $h; $foot[$n] = $c[1]; Check "${n}: the title bar wears it" (Near $c[0] $bar[$n]) ($c -join ' '); $b = [T]::Shot($h); $b.Save("$out\window-$n.png"); $b.Dispose()
}
Check 'the page looks different in each' (@($foot.Values | Sort-Object -Unique).Count -eq 4) ($foot.Values -join ' ')
foreach ($n in 'oven', 'pixel', 'plain') {
  $h = [T]::Window(); Choose $h $n; Until { (Kept) -eq $n } 5 | Out-Null; Stop-Process $script:p; $script:p.WaitForExit()
  $h = Open; $seen = @(); $e = (Get-Date).AddSeconds(5); while ((Get-Date) -lt $e) { $seen += , (Colours $h); Start-Sleep -Milliseconds 25 }
  $milk = @($seen | Where-Object { (Near $_[0] $bar.milk) -or (Near $_[1] $foot.milk 6) }); Check "${n}: opens in it after a restart, not one of $($seen.Count) pictures in Milk" ($milk.Count -eq 0 -and (Near $seen[-1][0] $bar[$n])) (($milk + , $seen[-1] | Select-Object -First 3 | ForEach-Object { $_ -join ' ' }) -join ', ')
}
# Phones have their say: what one of them asks for, the other one and this window wear too, and both of them hear of a click in here.
# Two of them were paired with a version that had one key for all, and move over now.
Stop-Process $script:p; $script:p.WaitForExit(); $j = Get-Content $settings -Raw -Encoding UTF8 | ConvertFrom-Json; $j | Add-Member key 'abcdefghijkmnpqrstuvwxyz23' -Force; $j.PSObject.Properties.Remove('shared'); [IO.File]::WriteAllText($settings, ($j | ConvertTo-Json -Depth 9)); $h = Open; Start-Sleep 3
$key = 'abcdefghijkmnpqrstuvwxyz23'; $port = (Get-NetTCPConnection -State Listen -OwningProcess $script:p.Id | Select-Object -First 1).LocalPort; $was = Kept
foreach ($n in 'milk', 'oven', 'pixel', 'plain') {
  $said = python "$PSScriptRoot\phones.py" ask $port $key $n 2>&1 | Out-String; $h = [T]::Window(); $ok = Until { Near (Colours $h)[0] $bar[$n] } 5; $b = [T]::Shot($h); $b.Save("$out\window-$n-by-phone.png"); $b.Dispose()
  Check "${n}: chosen on one phone, worn by the other one and by the title bar" ($ok -and $said.Trim() -eq "$n $n $was" -and (Kept) -eq $n) "$($said.Trim()) / $((Colours $h) -join ' ') / $(Kept)"; $was = $n
}
$told = "$out\told.txt"; Remove-Item $told -ErrorAction SilentlyContinue; $q = Start-Process python "`"$PSScriptRoot\phones.py`" hear $port $key `"$told`"" -PassThru -WindowStyle Hidden; Until { (Test-Path $told) -and (Get-Content $told) -eq 'ready' } 15 | Out-Null
Choose ([T]::Window()) 'milk'; Until { (Get-Content $told) -ne 'ready' } 10 | Out-Null; Check 'chosen in the window, told to both phones' ((Get-Content $told) -eq 'milk milk' -and (Kept) -eq 'milk') "$(Get-Content $told) / $(Kept)"
# Each gets a key of its own, which Windows keeps covered: it opens the door after a restart too, and cannot be read in the settings.
$port = (Get-NetTCPConnection -State Listen -OwningProcess $script:p.Id | Select-Object -First 1).LocalPort; $own = (python "$PSScriptRoot\phones.py" move $port $key 'Living room' 2>&1 | Out-String).Trim(); Check 'a phone of an older version gets a key of its own' ($own -match '^\w+\.\w{20,}$') $own
Stop-Process $script:p; $script:p.WaitForExit(); $text = Get-Content $settings -Raw -Encoding UTF8; Check 'no key can be read in the settings' (-not $text.Contains($own.Split('.')[1]) -and -not $text.Contains($key) -and $text.Contains('Living room')) ''
$h = Open; Start-Sleep 3; $port = (Get-NetTCPConnection -State Listen -OwningProcess $script:p.Id | Select-Object -First 1).LocalPort; $x = (python "$PSScriptRoot\phones.py" key $port $own 2>&1 | Out-String).Trim(); Check 'and Windows opens it again after a restart' ($x -eq 'ok') $x
[T]::Point([T]::Window(), 372, 312, $true); Start-Sleep 1; $b = [T]::Shot([T]::Window()); $b.Save("$out\window-devices.png"); $b.Dispose()
Stop-Process $script:p; Stop-Process $q -ErrorAction SilentlyContinue
"$($script:bad) failed"; exit $script:bad
