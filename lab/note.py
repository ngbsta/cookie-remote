"""What becomes of a click on a notification: note.py <Cookimote.exe> <folder for pictures>"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests', 'windows')); sys.argv = [sys.argv[0], *sys.argv[1:3]]
import pc
from pc import *
UIA = "Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $r = [Windows.Automation.AutomationElement]::RootElement; $l = $r.FindAll('Children', [Windows.Automation.Condition]::TrueCondition); foreach ($x in $l) { $b = $x.Current.BoundingRectangle; if ($b.Width -gt 0) { \"$($x.Current.ClassName)|$($x.Current.Name)|$([int]$b.X)|$([int]$b.Y)|$([int]$b.Width)|$([int]$b.Height)\" } }"
def tops_(): r = subprocess.run(['powershell', '-NoProfile', '-Command', UIA], capture_output=True, text=True, timeout=60, encoding='utf-8', errors='replace'); return [l.strip().split('|') for l in r.stdout.split('\n') if l.count('|') == 5]
def click(x, y): U.SetCursorPos(int(x), int(y)); time.sleep(.3); U.mouse_event(2, 0, 0, 0, 0); time.sleep(.05); U.mouse_event(4, 0, 0, 0, 0)
def toast(sec=12):
    return until(lambda: next((t for t in tops_() if t[1] == 'New notification' or 'Toast' in t[0]), None), sec)
print('Windows', sys.getwindowsversion()); p, f = start()
subprocess.run(['taskkill', '/f', '/im', 'mmc.exe'], capture_output=True)
try:
    for turn in range(3):
        print('sent', f.http(f'/up?n=note{turn}.txt', b'hello')); t = toast(); shot(f'{turn}-toast'); print('the notification', t, 'windows', [w[:2] for w in tops_()])
        if not t: continue
        x, y, w, h = map(int, t[2:]); click(x + w * .4, y + h * .55); time.sleep(4); shot(f'{turn}-clicked'); print('after the click', [w[:2] for w in tops_()], 'Explorer:', tops('CabinetWClass')); subprocess.run(['powershell', '-NoProfile', '-Command', "(New-Object -ComObject Shell.Application).Windows() | % { $_.Quit() }"], capture_output=True); time.sleep(1.5)
finally: p.kill()
