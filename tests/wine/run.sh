#!/bin/bash
# The finished exe in Wine, on a pretend screen:  xvfb-run -a -s "-screen 0 1280x800x24" bash run.sh exe|window|sound|dxgi|media|firewall
# dxgi needs a pretend graphics card too:  -s "-screen 0 1280x800x24 +extension GLX"
# Needs a Wine folder at /tmp/wp and, for "exe", an older build at /tmp/older.exe.
H="$(cd "$(dirname "$0")" && pwd)"; W=/tmp/wp/drive_c; export XDG_RUNTIME_DIR=/tmp/xr; mkdir -p /tmp/xr; chmod 700 /tmp/xr
P=""; [ "$1" = dxgi ] && P="WINEDLLOVERRIDES=dxgi=n"; [ "$1" = sound ] && P="PULSE_SERVER=unix:/tmp/xr/pulse/native"
R="env -i LC_ALL=C.UTF-8 HOME=/root PATH=/usr/bin:/bin DISPLAY=$DISPLAY XAUTHORITY=$XAUTHORITY WINEPREFIX=/tmp/wp WINEDEBUG=-all XDG_RUNTIME_DIR=/tmp/xr LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe $P /usr/lib/wine/wine64"
cp "${EXE:-/tmp/cookie-target/x86_64-pc-windows-gnu/release/cookie-remote.exe}" "$W/Cookie Remote.exe"; : > /tmp/wout.txt
case "$1" in
exe) $R notepad.exe >/dev/null 2>&1 & sleep 5; $R "C:\\Cookie Remote.exe" --tray >/tmp/wout.txt 2>&1 & sleep 5; python3 "$H/exe.py"; $R taskkill /im notepad.exe /f >/dev/null 2>&1;;
window) # a stand-in for WebView2, so everything around the page in the window really runs
  D="$W/fake/143.0.0.0/EBWebView/x64"; mkdir -p "$D"; x86_64-w64-mingw32-gcc -shared -O1 -w -o "$D/EmbeddedBrowserWebView.dll" "$H/fake_webview2.c"; x86_64-w64-mingw32-gcc -O1 -w -o "$W/post.exe" "$H/post.c"
  K='HKLM\Software\Microsoft\EdgeUpdate\ClientState\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'; $R reg add "$K" /v EBWebView /t REG_SZ /d 'C:\fake\143.0.0.0' /f /reg:32 >/dev/null 2>&1
  python3 "$H/window.py"; $R reg delete "$K" /f /reg:32 >/dev/null 2>&1;;
sound) # a pretend speaker
  pulseaudio -n --daemonize=no --exit-idle-time=-1 --disallow-exit -L "module-null-sink sink_name=tv" -L "module-null-sink sink_name=desk" -L "module-native-protocol-unix auth-anonymous=1" >/tmp/pa.log 2>&1 & A=$!; sleep 2
  $R reg add 'HKCU\Software\Wine\Drivers' /v Audio /t REG_SZ /d pulse /f >/dev/null 2>&1; $R "C:\\Cookie Remote.exe" --tray >/tmp/wout.txt 2>&1 & sleep 7; timeout 40 python3 "$H/sound.py"
  $R reg delete 'HKCU\Software\Wine\Drivers' /v Audio /f >/dev/null 2>&1; kill $A;;
media) # pretend players
  x86_64-w64-mingw32-gcc -shared -O1 -w -o "$W/media.dll" "$H/fake_media.c" -luuid -lole32; K='HKLM\Software\Microsoft\WindowsRuntime\ActivatableClassId'; x86_64-w64-mingw32-gcc -O1 -w -o "$W/mediakeys.exe" "$H/mediakeys.c"; for c in Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager Windows.Storage.Streams.DataReader; do $R reg add "$K\\$c" /v DllPath /t REG_SZ /d 'C:\media.dll' /f >/dev/null 2>&1; done
  python3 "$H/media.py" once; $R "C:\\mediakeys.exe" >/dev/null 2>&1 & $R "C:\\Cookie Remote.exe" --tray >/tmp/wout.txt 2>&1 & sleep 5; timeout 100 python3 "$H/media.py"; $R taskkill /im mediakeys.exe /f >/dev/null 2>&1
  for c in Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager Windows.Storage.Streams.DataReader; do $R reg delete "$K\\$c" /f >/dev/null 2>&1; done;;
firewall) # what the Fix button does with an administrator's rights
  x86_64-w64-mingw32-gcc -shared -O1 -w -o "$W/fw.dll" "$H/fake_firewall.c" -luuid -loleaut32; K='HKLM\Software\Classes\CLSID'; for c in E2B3C97F-6AE1-41AC-817A-F6F92166D7DD 2C5BC43E-3369-4C33-AB0C-BE9469677AF4; do $R reg add "$K\\{$c}\\InprocServer32" /ve /t REG_SZ /d 'C:\fw.dll' /f >/dev/null 2>&1; done
  t() { if [ "$(tr -d '\r' < "$W/fw.log" | tr '\n' '|')" = "$2" ]; then echo "ok    $1"; else echo "FAIL  $1"; cat "$W/fw.log"; fi; }
  : > "$W/fw.log"; rm -f "$W/fw_have"; $R "C:\\Cookie Remote.exe" --allow-phones >/dev/null 2>&1; t "blocking rule off, new rule for this network only" 'blocking on=0|new name=Cookie Remote|new text=Lets phones on the same network reach Cookie Remote.|new app=C:\Cookie Remote.exe|new dir=1|new action=1|new from=LocalSubnet|new profiles=2147483647|new on=-1|new added=1|'
  : > "$W/fw.log"; : > "$W/fw_have"; $R "C:\\Cookie Remote.exe" --allow-phones >/dev/null 2>&1; t "its own rule is not made twice" 'blocking on=0|own on=-1|'
  for c in E2B3C97F-6AE1-41AC-817A-F6F92166D7DD 2C5BC43E-3369-4C33-AB0C-BE9469677AF4; do $R reg add "$K\\{$c}\\InprocServer32" /ve /t REG_SZ /d 'C:\windows\system32\hnetcfg.dll' /f >/dev/null 2>&1; done;;
dxgi) # Wine's own dxgi under another name, the stand-in in front of it
  x86_64-w64-mingw32-gcc -shared -O1 -w -o "$W/dxgi.dll" "$H/fake_dxgi.c" "$H/dxgi.def" -luuid; sed 's/Wine builtin DLL/Wine other   DLL/' /usr/lib/x86_64-linux-gnu/wine/x86_64-windows/dxgi.dll > "$W/windows/system32/dxgi_wine.dll"; rm -f "$W/dxgi.log"
  $R "C:\\Cookie Remote.exe" --tray >/tmp/wout.txt 2>&1 & sleep 6; timeout 60 python3 "$H/dxgi.py"; cat "$W/dxgi.log"; $R taskkill /im "Cookie Remote.exe" /f >/dev/null 2>&1; rm -f "$W/dxgi.dll";;
esac
$R taskkill /im "Cookie Remote.exe" /f >/dev/null 2>&1; grep -v "^ALSA\|^$" /tmp/wout.txt | tail -5
