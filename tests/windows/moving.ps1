# From a version that was called Cookie Remote to this one, on a real Windows: nothing people had is lost, and nothing is left behind.
#   moving.ps1 <Cookimote-Setup.exe> <Cookimote.zip> <what> <older version>
#   what: setup-setup | portable-portable | setup-portable | portable-setup | cancelled
param($setup, $zip, $what, $version)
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
# The row in the right-click menu: what it says, where it leads, and that nothing of it is there.
$rowkey = 'HKCU:\Software\Classes\*\shell\Cookimote'; $rowclass = 'HKCU:\Software\Classes\CLSID\{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}'; $star = Test-Path -LiteralPath 'HKCU:\Software\Classes\*'
function Row($l, $exe) { $t = (Get-Content "$PSScriptRoot\..\..\web\lang\$l.json" -Raw -Encoding UTF8 | ConvertFrom-Json).tray.menu; (Test-Path -LiteralPath $rowkey) -and (Get-ItemProperty -LiteralPath $rowkey).MUIVerb -eq $t -and (Get-ItemProperty -LiteralPath "$rowclass\LocalServer32").'(default)' -eq "`"$exe`" --send" }
function NoRow { -not (Test-Path -LiteralPath $rowkey) -and -not (Test-Path -LiteralPath $rowclass) -and (Test-Path -LiteralPath 'HKCU:\Software\Classes\*') -eq $star }
function RowIs { if (Test-Path -LiteralPath $rowkey) { "$((Get-ItemProperty -LiteralPath $rowkey).MUIVerb) $((Get-ItemProperty -LiteralPath "$rowclass\LocalServer32").'(default)')" } else { 'no row' } }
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

# ---- how it was ----
foreach ($k in $run, $task) { if (-not (Test-Path $k)) { New-Item -Force $k | Out-Null } }
$from = $what.Split('-')[0]; if ($what -eq 'cancelled') { $from = 'setup' }
New-Item -ItemType Directory -Force C:\portable, C:\downloads | Out-Null; [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
$site = "https://github.com/ngbsta/cookimote/releases/download/v$version"
Invoke-WebRequest "$site/Cookie-Remote.zip" -OutFile C:\downloads\old.zip -UseBasicParsing; Expand-Archive C:\downloads\old.zip C:\portable
Expand-Archive $zip C:\portable
if ($from -eq 'setup') {
  Invoke-WebRequest "$site/Cookie-Remote-Setup.exe" -OutFile C:\downloads\old.exe -UseBasicParsing
  Check "$version is installed" ((Setup C:\downloads\old.exe '/LANG=cs /TASKS=desktop,autostart') -eq 0 -and (Test-Path $there)) ''; $first = $there
} else {
  New-Item -ItemType Directory -Force "$env:APPDATA\$old" | Out-Null; [IO.File]::WriteAllText("$env:APPDATA\$old\settings.json", '{"lang":"cs"}'); $first = $mine
  New-ItemProperty $run $old -Value "`"$mine`" --tray" -Force | Out-Null
}
Start-Process $first '--tray'; Start-Sleep 7; $was = Kept $old; $port = Port; $song = "M$([char]0xFC)zik $([char]0x97F3)$([char]0x697D)"
$skin = if ($version -like '1.*') { 'milk' } else { 'oven' }
Check 'a phone uses it' ((Phone use $port $was.key $skin $song) -eq 'ok') (Phone use $port $was.key $skin $song); Start-Sleep 1; $was = Kept $old; $text = Get-Content "$env:APPDATA\$old\settings.json" -Raw
# In one case it was switched off in Task Manager, in the others it is on.
$off = $what -eq 'setup-setup' -and $version -like '2.*'; $state = if ($off) { [byte[]](3, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8) } else { [byte[]](2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0) }
New-ItemProperty $task $old -Value $state -PropertyType Binary -Force | Out-Null; $before = Switch-Of $old

# ---- the way over, with the older one running ----
$to = $what.Split('-')[-1]; $id = (All)[0].Id
if ($what -eq 'cancelled') {
  # Killed while it compiles, as by a power cut: what was there goes on as if nothing had been.
  $p = Start-Process $setup '/VERYSILENT /SUPPRESSMSGBOXES /LANG=pl' -PassThru; Check 'it compiles' (Until { @(Get-Process rustc -ErrorAction SilentlyContinue).Count -gt 1 } 200) ''; Start-Sleep 5
  Get-Process | Where-Object { $_.Name -like 'Cookimote-Setup*' } | Stop-Process -Force; Start-Sleep 3
  Check 'the older one runs on' ((All).Count -eq 1 -and (All)[0].Id -eq $id -and (All)[0].Path -eq $there) ((All) | Out-String)
  Check 'and is as it was' ((Entry $old) -and -not (Entry $new) -and @(Listed).Count -eq 1 -and (Test-Path "$desk\$old.lnk") -and -not (Test-Path "$programs\$new") -and (Get-Content "$env:APPDATA\$old\settings.json" -Raw) -eq $text) ''
  # The settings cannot be read at the moment in which the new one starts for the first time. It must not begin with empty ones.
  $f = [IO.File]::Open("$env:APPDATA\$old\settings.json", 'Open', 'Read', 'None'); Start-Process $next '--tray'; Start-Sleep 9
  $k = Kept $new; Check 'while the old settings are locked, none are made up' (-not $k.key -and -not $k.devices) ($k | Out-String); $f.Close()
  All | Stop-Process -Force; Start-Sleep 1; Start-Process $next '--tray'; Start-Sleep 7; $here = $next; $to = 'portable'
} elseif ($to -eq 'setup') {
  Check 'the new one is installed over it' ((Setup $setup '') -eq 0 -and (Test-Path $here)) ''
  Check 'the older one was closed' (-not (All)) ((All) | Out-String); Start-Process $here '--tray'; Start-Sleep 7
} else { $here = $next; Start-Process $here '--tray'; Start-Sleep 9 }

# ---- how it is now ----
Check $(if ($to -eq 'setup') { 'the right-click menu has its row' } else { 'nobody has a row in the right-click menu without asking for it' }) $(if ($to -eq 'setup') { Row 'cs' $here } else { NoRow }) (RowIs)
$c = All; Check 'only the new one runs' ($c.Count -eq 1 -and $c[0].Path -eq $here) ($c | ForEach-Object Path | Out-String)
$port = Port; $x = Phone key $port $was.key; Check 'the phone gets in without pairing again' ($x -eq 'ok') $x
$own = Phone move $port $was.key 'Living room'; Check 'and gets a key of its own' ($own -match '^\w+\.\w{20,}$') $own; $two = Phone move $port $was.key 'Kitchen'; Start-Sleep 1
$now = Kept $new; Check 'both are on the list' (($now.devices | ForEach-Object name | Sort-Object) -join ',' -eq 'Kitchen,Living room') ($now.devices | ConvertTo-Json);  Check 'language, theme and favourites are there' ($now.lang -eq 'cs' -and ($now.skin -eq $skin) -and ($now.favs | ConvertTo-Json) -eq ($was.favs | ConvertTo-Json) -and $now.favs[0].name -eq $song) "$($now.lang) $($now.skin) $($now.favs[0].name)"
Check 'the old settings are untouched' ((Get-Content "$env:APPDATA\$old\settings.json" -Raw) -eq $text) ''
Check 'one entry in the list of programs that start with Windows, the new one' ((Entry $new) -eq "`"$here`" --tray" -and -not (Entry $old)) "$(Entry $new) / $(Entry $old)"
Check "switched $(if ($off) { 'off' } else { 'on' }) in Task Manager, as before" ((Switch-Of $new) -eq $before -and -not (Switch-Of $old)) "$(Switch-Of $new) / $(Switch-Of $old)"
if ($to -eq 'setup') {
  $l = @(Listed); Check 'one line in the list of apps' ($l.Count -eq 1 -and $l[0].DisplayName -like "$new*" -and $l[0].InstallLocation.TrimEnd('\') -eq "$programs\$new") ($l | Out-String)
  Check 'nothing of the old installation is left' (-not (Test-Path "$programs\$old") -and -not (Test-Path "$menu\$old.lnk") -and -not (Test-Path "$desk\$old.lnk")) "$(Test-Path "$programs\$old") $(Test-Path "$menu\$old.lnk") $(Test-Path "$desk\$old.lnk")"
  Check 'the new shortcuts are there' ((Test-Path "$menu\$new.lnk") -and ($from -ne 'setup' -or (Test-Path "$desk\$new.lnk"))) ''
}
Start-Sleep 6; Check 'what the old window kept is gone' (-not (Test-Path "$env:LOCALAPPDATA\$old")) ''
Sign-In; $c = All; if ($off) { Check 'after signing in: it stays switched off' (-not $c) ($c | Out-String); Start-Process $here '--tray'; Start-Sleep 6 } else { Check 'after signing in: one copy, the new one' ($c.Count -eq 1 -and $c[0].Path -eq $here) ($c | ForEach-Object Path | Out-String) }
if ($what -eq 'setup-portable') { Check 'the old installation can still be removed' ((Setup "$programs\$old\unins000.exe" '') -ne $null -and (Until { -not (Test-Path $there) } 30) -and -not (Listed)) (Listed | Out-String); Start-Sleep 2; if (-not (All)) { Start-Process $here '--tray'; Start-Sleep 6 }; $x = Phone key (Port) $was.key; Check 'and the phones do not notice' ($x -eq 'ok') $x }

# ---- the way back ----
Start-Process $mine '--tray'; Start-Sleep 8; $c = All; Check 'an older one that is opened takes its place, never both' ($c.Count -eq 1 -and $c[0].Path -eq $mine) ($c | ForEach-Object Path | Out-String)
$x = Phone key (Port) $was.key; Check 'and knows its phones' ($x -eq 'ok') $x; Start-Process $here '--tray'; Start-Sleep 9; $c = All; Check 'and the new one takes over again' ($c.Count -eq 1 -and $c[0].Path -eq $here) ($c | ForEach-Object Path | Out-String)
$x = (Phone key (Port) $own), (Phone key (Port) $two) -join ' '; Check 'the keys of their own open the door after all of that' ($x -eq 'ok ok') $x

# ---- the end ----
if ($to -eq 'setup') {
  Setup "$programs\$new\unins000.exe" '' | Out-Null; Until { -not (Test-Path $here) } 30 | Out-Null; Start-Sleep 3
  Check 'removed: neither name is left' ((NoRow) -and -not (All) -and -not (Listed) -and -not (Entry $old) -and -not (Entry $new) -and -not (Test-Path "$programs\$new") -and -not (Test-Path "$menu\$new.lnk") -and -not (Test-Path "$desk\$new.lnk")) "$(Entry $old) $(Entry $new) $(Listed | Out-String)"
  Check 'without a question the settings stay' ((Test-Path "$env:APPDATA\$new\settings.json") -and (Test-Path "$env:APPDATA\$old\settings.json")) ''
}
All | Stop-Process -Force -ErrorAction SilentlyContinue; Say "$($script:bad) failed"; exit $script:bad
