# From a version that was called Cookie Remote to this one, on a real Windows: nothing people had is lost, and nothing is left behind.
#   back.ps1
#   what: setup-setup | portable-portable | setup-portable | portable-setup | cancelled
param()
$ErrorActionPreference = 'Continue'; $ProgressPreference = 'SilentlyContinue'; $script:bad = 0; $script:t0 = Get-Date
function Say($s) { "{0:mm\:ss} {1}" -f ((Get-Date) - $script:t0), $s | Out-Host }
function Check($name, $ok, $info) { if ($ok) { Say "ok    $name" } else { Say "FAIL  $name  $info"; $script:bad++ } }
function Until($cond, $sec = 30) { $e = (Get-Date).AddSeconds($sec); do { if (& $cond) { return $true }; Start-Sleep -Milliseconds 200 } while ((Get-Date) -lt $e); $false }

$old = 'Cookie Remote'; $new = 'Cookimote'; $programs = "$env:LOCALAPPDATA\Programs"
$run = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'; $task = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
$menu = [Environment]::GetFolderPath('Programs'); $desk = [Environment]::GetFolderPath('Desktop')
$mine = "C:\portable\$old\$old.exe"; $next = "C:\portable\$new\$new.exe"; $there = "$programs\$old\$old.exe"; $here = "$programs\$new\$new.exe"
function All { @(Get-Process | Where-Object { $_.Name -in $old, $new }) }
function Entry($n) { (Get-ItemProperty $run -ErrorAction SilentlyContinue).$n }
function Switch-Of($n) { $b = (Get-ItemProperty $task -ErrorAction SilentlyContinue).$n; if ($b) { ($b | ForEach-Object { $_.ToString('x2') }) -join '' } }
function Listed { @(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue | Get-ItemProperty | Where-Object { $_.DisplayName -like "$old*" -or $_.DisplayName -like "$new*" }) }
function Kept($n) { $f = "$env:APPDATA\$n\settings.json"; if (Test-Path $f) { Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json } }
function Phone { python "$PSScriptRoot\phones.py" @args 2>&1 | Out-String | ForEach-Object Trim }
function Port { $p = (All | Select-Object -First 1).Id; Until { Get-NetTCPConnection -State Listen -OwningProcess $p -ErrorAction SilentlyContinue } 20 | Out-Null; (Get-NetTCPConnection -State Listen -OwningProcess $p | Select-Object -First 1).LocalPort }
function Setup($exe, $more) { (Start-Process $exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART $more" -PassThru -Wait).ExitCode }
# What Windows does when somebody signs in: everything in that list at once, unless it was switched off in Task Manager.
function Sign-In {
  All | Stop-Process -Force; Start-Sleep 2
  foreach ($n in $old, $new) { $l = Entry $n; $s = Switch-Of $n; if ($l -and -not ($s -and ([Convert]::ToInt32($s.Substring(0, 2), 16) -band 1))) { if ($l -match '^"(.*?)"\s*(.*)$') { if (Test-Path $matches[1]) { Start-Process $matches[1] $matches[2] } else { Say "leads nowhere: $l" } } } }
  Start-Sleep 9
}


# From 2.0.0 to the published 3.0.0 and back again, with both setups as people get them.
foreach ($k in $run, $task) { if (-not (Test-Path $k)) { New-Item -Force $k | Out-Null } }
New-Item -ItemType Directory -Force C:\downloads | Out-Null; [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
$site = 'https://github.com/ngbsta/cookimote/releases/download'
Invoke-WebRequest "$site/v2.0.0/Cookie-Remote-Setup.exe" -OutFile C:\downloads\old.exe -UseBasicParsing
Invoke-WebRequest "$site/v3.0.0/Cookimote-Setup.exe" -OutFile C:\downloads\new.exe -UseBasicParsing
Say "3.0.0: $((Get-FileHash C:\downloads\new.exe).Hash.ToLower())"
Check '2.0.0 is installed' ((Setup C:\downloads\old.exe '/LANG=tr /TASKS=desktop,autostart') -eq 0 -and (Test-Path $there)) ''
Start-Process $there '--tray'; Start-Sleep 7; $was = Kept $old; $song = "M$([char]0xFC)zik $([char]0x97F3)$([char]0x697D)"
$x = Phone use (Port) $was.key 'oven' $song; Check 'a phone uses it' ($x -eq 'ok') $x; Start-Sleep 1; $was = Kept $old; $text = Get-Content "$env:APPDATA\$old\settings.json" -Raw
Check '3.0.0 is installed over it' ((Setup C:\downloads\new.exe '') -eq 0 -and (Test-Path $here)) ''
Start-Process $here '--tray'; Start-Sleep 7
$x = Phone key (Port) $was.key; Check 'the phone gets in' ($x -eq 'ok') $x; $own = Phone move (Port) $was.key 'Phone'; Check 'and has a key of its own now' ($own -match '^\w+\.\w{20,}$') $own; Start-Sleep 1
Setup "$programs\$new\unins000.exe" '' | Out-Null; Until { -not (Test-Path $here) } 30 | Out-Null; Start-Sleep 3
Check '3.0.0 is removed, while it was running' (-not (All) -and -not (Listed) -and -not (Test-Path "$programs\$new")) (Listed | Out-String)
Check 'the settings of 2.0.0 are as they were' ((Get-Content "$env:APPDATA\$old\settings.json" -Raw) -eq $text) ''
Check '2.0.0 is installed again' ((Setup C:\downloads\old.exe '/LANG=tr /TASKS=desktop') -eq 0 -and (Test-Path $there)) ''
Start-Process $there '--tray'; Start-Sleep 7; $c = All; Check 'it runs' ($c.Count -eq 1 -and $c[0].Path -eq $there) ($c | ForEach-Object Path | Out-String)
$x = Phone key (Port) $was.key; Check 'the phone gets in without pairing again' ($x -eq 'ok') $x
$now = Kept $old; Check 'language, theme and favourites as before' ($now.lang -eq $was.lang -and $now.skin -eq $was.skin -and ($now.favs | ConvertTo-Json) -eq ($was.favs | ConvertTo-Json) -and $now.favs[0].name -eq $song) "$($now.lang) $($now.skin) $($now.favs[0].name)"
$l = @(Listed); Check 'one line in the list of apps, 2.0.0' ($l.Count -eq 1 -and $l[0].DisplayVersion -eq '2.0.0') ($l | Out-String)
Say "starts with Windows: 2.0 '$(Entry $old)' 3.0 '$(Entry $new)'"
$r = @(Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -like "$old*" -or $_.DisplayName -like "$new*" }); Say "firewall: $(($r | ForEach-Object { $_.DisplayName + ' ' + $_.Enabled }) -join ', ')"
All | Stop-Process -Force -ErrorAction SilentlyContinue; Say "$($script:bad) failed"; exit $script:bad
