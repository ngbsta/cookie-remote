# How long the setup takes, and what the program needs while nothing happens: measure.ps1 <Setup.exe>
param($setup)
$env:COOKIMOTE_TEST = 1
$t = [Diagnostics.Stopwatch]::StartNew(); $p = Start-Process $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=setup.log' -PassThru -Wait; $s = $t.Elapsed.TotalSeconds; "MEASURE setup {0:n0} s, exit {1}" -f $s, $p.ExitCode
$exe = Get-ChildItem "$env:LOCALAPPDATA\Programs", $env:ProgramFiles, "$env:LOCALAPPDATA" -Filter Cookimote.exe -Recurse -ErrorAction SilentlyContinue | Select -First 1 -ExpandProperty FullName; "exe $exe $((Get-Item $exe).Length)"
Get-Process cookimote -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2
function look($what, $sec) {
  Start-Sleep 20; $a = Get-Process cookimote; $w = Get-Process msedgewebview2 -ErrorAction SilentlyContinue; $c = $a.CPU; $d = ($w | Measure CPU -Sum).Sum; Start-Sleep $sec
  $a = Get-Process cookimote; $w = Get-Process msedgewebview2 -ErrorAction SilentlyContinue
  "MEASURE {0}: program {1:n3} % of one core, {2:n1} MB private, {3:n1} MB in use; web view {4:n2} %, {5:n0} MB private in {6} processes" -f $what, (($a.CPU - $c) / $sec * 100), ($a.PrivateMemorySize64 / 1MB), ($a.WorkingSet64 / 1MB), ((($w | Measure CPU -Sum).Sum - $d) / $sec * 100), (($w | Measure PrivateMemorySize64 -Sum).Sum / 1MB), @($w).Count
}
Start-Process $exe '--tray'; look 'in the tray' 60
Start-Process $exe; look 'with its window' 60
Get-Content setup.log -Tail 5
