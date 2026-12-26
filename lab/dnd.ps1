# Looks at how notifications are to be reached on this machine: dnd.ps1 <folder for pictures>
param($out)
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms, System.Drawing
Add-Type @'
using System; using System.Text; using System.Runtime.InteropServices;
public static class N {
  [DllImport("shell32")] public static extern int SHQueryUserNotificationState(out int s);
  [DllImport("user32")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
  [DllImport("user32")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32")] public static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e);
  [DllImport("user32")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
}
'@
$R = [Windows.Automation.AutomationElement]::RootElement; $T = [Windows.Automation.Condition]::TrueCondition
function state { $s = 0; [void][N]::SHQueryUserNotificationState([ref]$s); "state $s" }
function shot($n) { $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds; $m = New-Object Drawing.Bitmap $b.Width, $b.Height; $g = [Drawing.Graphics]::FromImage($m); $g.CopyFromScreen(0, 0, 0, 0, $m.Size); $m.Save("$out\$n.png") }
function keys($l) { foreach ($k in $l) { [N]::keybd_event($k, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 40 }; [array]::Reverse($l); foreach ($k in $l) { [N]::keybd_event($k, 0, 2, [UIntPtr]::Zero) } }
function tops { foreach ($x in $R.FindAll('Children', $T)) { $c = $x.Current; "  top $($c.ClassName) | $($c.Name) | $((Get-Process -Id $c.ProcessId).Name) | $([int]$c.BoundingRectangle.X),$([int]$c.BoundingRectangle.Y) $([int]$c.BoundingRectangle.Width)x$([int]$c.BoundingRectangle.Height)" } }
function dump($e) { foreach ($x in $e.FindAll('Descendants', $T)) { $c = $x.Current; if ($c.BoundingRectangle.Width -gt 0) { "    $($c.ControlType.ProgrammaticName.Split('.')[1]) | $($c.Name) | $($c.AutomationId) | $($c.ClassName) | $([int]$c.BoundingRectangle.X),$([int]$c.BoundingRectangle.Y) $([int]$c.BoundingRectangle.Width)x$([int]$c.BoundingRectangle.Height)" } } }
state; tops; shot '1-before'
foreach ($p in 'WWAHost', 'CloudExperienceHostBroker', 'UserOOBEBroker', 'WebExperienceHostApp', 'mmc', 'SystemPropertiesComputerName', 'SystemPropertiesAdvanced', 'wsl') { Get-Process $p -ErrorAction SilentlyContinue | % { "killed $($_.Name)"; Stop-Process $_ -Force } }
Start-Sleep 2; tops; shot '2-tidied'
keys @(0x5B, 0x4E); Start-Sleep 3; shot '3-centre'; tops
$c = $R.FindAll('Children', $T) | ? { $_.Current.Name -match 'Notification' } | Select -First 1
if ($c) { "centre: $($c.Current.Name)"; dump $c
  $b = $c.FindAll('Descendants', $T) | ? { $_.Current.Name -match 'disturb' -and $_.Current.ControlType.ProgrammaticName -match 'Button' } | Select -First 1
  if ($b) { "bell: $($b.Current.Name)"; $p = $null; if ($b.TryGetCurrentPattern([Windows.Automation.TogglePattern]::Pattern, [ref]$p)) { "  toggle is $($p.Current.ToggleState)"; if ("$($p.Current.ToggleState)" -eq 'On') { $p.Toggle() }; Start-Sleep 1; "  toggle is $($p.Current.ToggleState)" } elseif ($b.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$p)) { $p.Invoke(); '  pressed' } } }
Start-Sleep 1; state; shot '4-bell'; keys @(0x1B); Start-Sleep 1
[void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]; [void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType = WindowsRuntime]
$x = New-Object Windows.Data.Xml.Dom.XmlDocument; $x.LoadXml('<toast launch="a|b"><visual><binding template="ToastGeneric"><text>From iPhone: 5 files</text><text>Second line</text></binding></visual></toast>')
$n = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'); "setting $($n.Setting)"; $n.Show([Windows.UI.Notifications.ToastNotification]::new($x)); Start-Sleep 2; shot '5-toast'; tops
$t = $R.FindAll('Children', $T) | ? { $_.Current.Name -match 'notification' } | Select -First 1; if ($t) { "toast: $($t.Current.Name)"; dump $t }
Start-Sleep 8; shot '6-gone'; keys @(0x5B, 0x4E); Start-Sleep 3; shot '7-centre'; $c = $R.FindAll('Children', $T) | ? { $_.Current.Name -match 'Notification' } | Select -First 1; if ($c) { dump $c }
