"""What Windows says beside the clock when something comes from a phone, and where a click on it leads: note.py <Cookimote.exe> <folder for pictures> [part …]
parts: one many later moved closed timer window other. Needs Pillow."""
import ctypes, json, os, re, subprocess, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); PARTS = sys.argv[3:]; sys.argv = sys.argv[:3]
import pc
from pc import *
exe = pc.exe; W = ctypes.windll.user32; W.WindowFromPoint.restype = ctypes.c_void_p; W.GetForegroundWindow.restype = ctypes.c_void_p; HOME = os.environ['USERPROFILE']; INBOX = os.path.join(HOME, 'Downloads', 'Cookimote')
CORE = 'Windows.UI.Core.CoreWindow'

# ---- what is on the screen ----
def title(h): b = ctypes.create_unicode_buffer(200); W.GetWindowTextW(ctypes.c_void_p(h), b, 200); return b.value
def kind(h): b = ctypes.create_unicode_buffer(200); W.GetClassNameW(ctypes.c_void_p(h), b, 200); return b.value
def place(h): r = (ctypes.c_long * 4)(); W.GetWindowRect(ctypes.c_void_p(h), r); return tuple(r)
def cloaked(h): v = ctypes.c_int(); ctypes.windll.dwmapi.DwmGetWindowAttribute(ctypes.c_void_p(h), 14, ctypes.byref(v), 4); return bool(v.value)
def cores(name):
    """The windows of Windows' own surface, which are not among those of the programs."""
    W.FindWindowExW.restype = ctypes.c_void_p; l, h = [], None
    while len(l) < 50:
        h = W.FindWindowExW(None, ctypes.c_void_p(h), CORE, name)
        if not h: break
        l.append(h)
    return [h for h in l if W.IsWindowVisible(ctypes.c_void_p(h)) and not cloaked(h) and place(h)[2] > place(h)[0]]
def things(h):
    """What stands in a window, as screen readers see it: [kind, words, x, y, width, height]."""
    r = ps(f"Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; [Console]::OutputEncoding = [Text.Encoding]::UTF8; $e = [Windows.Automation.AutomationElement]::FromHandle([IntPtr]{h}); foreach ($x in $e.FindAll('Descendants', [Windows.Automation.Condition]::TrueCondition)) {{ $c = $x.Current; $b = $c.BoundingRectangle; if ($b.Width -gt 0) {{ \"$($c.ControlType.ProgrammaticName.Split('.')[1])|$($c.Name -replace '[\\r\\n|]', ' ')|$([int]$b.X)|$([int]$b.Y)|$([int]$b.Width)|$([int]$b.Height)\" }} }}")
    return [[k, n, *map(int, v)] for k, n, *v in (l.strip().split('|') for l in r.split('\n') if l.count('|') == 5)]
def key(*l):
    for k in l: W.keybd_event(k, 0, 0, 0); time.sleep(.05)
    for k in reversed(l): W.keybd_event(k, 0, 2, 0); time.sleep(.05)
def click(x, y): W.SetCursorPos(int(x), int(y)); time.sleep(.3); W.mouse_event(2, 0, 0, 0, 0); time.sleep(.05); W.mouse_event(4, 0, 0, 0, 0)
def quiet(): v = ctypes.c_int(); ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(v)); return v.value
def centre():
    """Opens the notification centre and gives its window."""
    for _ in range(3):
        key(0x5B, 0x4E); h = until(lambda: next(iter(cores('Notification Center')), 0), 4)
        if h: time.sleep(1.2); return h
    return 0
def away(): key(0x1B); time.sleep(.8)
def tidy():
    """A machine that has just been set up asks things, and is not to be disturbed in its first hour."""
    for p in ('WWAHost', 'UserOOBEBroker', 'CloudExperienceHostBroker', 'SystemPropertiesPerformance', 'mmc', 'wsl'): subprocess.run(['taskkill', '/f', '/im', p + '.exe'], capture_output=True)
    subprocess.run(['netsh', 'advfirewall', 'firewall', 'add', 'rule', 'name=Cookimote in the tests', 'dir=in', 'action=allow', 'program=' + exe], capture_output=True); time.sleep(1.5); print('      quiet:', quiet())
    h = centre(); shot('note-quiet'); l = things(h) if h else []; print('      the notification centre:', h, [t for t in l if t[1]][:12])
    # The bell is what the keyboard is at when it opens.
    if any('Do not disturb is on' in t[1] for t in l) or not l: key(0x20)
    time.sleep(1); shot('note-loud'); away()
def toast(sec=10):
    """The notification on the screen: its window and what it says."""
    h = until(lambda: next(iter(cores('New notification')), 0), sec)
    if not h: shot('note-none'); return None
    time.sleep(.7); return h, ' | '.join(t[1] for t in things(h) if t[0] == 'Text')
def press(h): l, t, r, b = place(h); click(l + (r - l) * .4, t + (b - t) * .62); time.sleep(.3); W.SetCursorPos(200, 60)      # where the pointer rests, the next one would stay

# ---- the Explorer ----
def shown():
    """Every folder that is open and what is selected in it."""
    r = ps("[Console]::OutputEncoding = [Text.Encoding]::UTF8; foreach ($w in (New-Object -ComObject Shell.Application).Windows()) { if ($w.Document.Folder) { $w.Document.Folder.Self.Path + '|' + ((@($w.Document.SelectedItems()) | % { $_.Name }) -join '|') } }")
    return [(l.split('|')[0], sorted(x for x in l.strip().split('|')[1:] if x)) for l in r.split('\n') if l.strip()]
def shut(): ps("(New-Object -ComObject Shell.Application).Windows() | % { $_.Quit() }"); until(lambda: not tops('CabinetWClass'), 5); time.sleep(.5)
def stands(names, what):
    """The folder is there, in front, with just these selected. In the list the Explorer may leave the ending of a name out."""
    want = sorted(names); bare = sorted(os.path.splitext(n)[0] for n in names); r = until(lambda: next((r for r in shown() if r[0].lower() == INBOX.lower() and r[1] in (want, bare)), None), 10); shot('note-' + re.sub(r'\W+', '-', what)[:40]); check(what, r, shown())
    check('  … in front of everything else', until(lambda: kind(W.GetForegroundWindow()) == 'CabinetWClass', 3), (kind(W.GetForegroundWindow()), title(W.GetForegroundWindow()))); shut()
def put(f, name, data=b'hello'): return json.loads(f.http('/up?n=' + urllib.parse.quote(name), data))['name']
def fetch(text):
    """The one in the notification centre that says this."""
    h = centre(); l = things(h) if h else []; shot('note-centre'); t = next((t for t in l if t[0] == 'Text' and text in t[1]), None); return t, [x[:2] for x in l if x[1]]
def run():
    global p, f
    p, f = start(LOW, True); return f

# ---- the parts ----
LOW = False
def one(f):
    mark = os.path.join(INBOX, 'was-run.txt'); n = put(f, 'evil & more.cmd', f'echo x > "{mark}"'.encode()); t = toast(); check('one file: a notification with its name', t and n in t[1] and 'iPhone' in t[1], t)
    if t: press(t[0]); stands([n], 'a click on it: the folder, with the file selected'); check('  … which is not run', not os.path.exists(mark))
def many(f):
    n = [put(f, f'photo {i}.txt') for i in range(5)]; t = toast(); check('five files: one notification for all of them', t and '5' in t[1] and 'photo' not in t[1], t); time.sleep(1); check('  … and only one is on the screen', len(cores('New notification')) == 1)
    if t: press(t[0]); stands(n, 'a click on it: all five are selected')
def later(f):
    n = [put(f, f'later {i}.txt') for i in range(3)]; t = toast(); check('three files, and nobody clicks', t, t); check('  … it goes away by itself', until(lambda: not (h := next(iter(cores('New notification')), 0)) or not things(h), 15)); shot('note-gone'); t, l = fetch('3 files'); check('  … and waits in the notification centre', t, l)
    if t: click(t[2] + 20, t[3] + t[5] / 2); W.SetCursorPos(200, 60); stands(n, 'a click there: the folder, with the three selected')
    away()
def moved(f):
    a, b = put(f, 'stays.txt'), put(f, 'goes.txt'); t = toast(); os.remove(os.path.join(INBOX, b))
    if check('two files, and one is deleted meanwhile', t, t) or t: press(t[0]); stands([a], 'a click: the other one is selected')
    a = put(f, 'gone.txt'); t = toast(); os.remove(os.path.join(INBOX, a))
    if check('one file, and it is deleted meanwhile', t, t) or t: press(t[0]); stands([], 'a click: only the folder')
def closed(f):
    n = put(f, 'before the end.txt'); t = toast(); check('a file, and then the program is closed', t, t); time.sleep(.5); p.kill(); time.sleep(8); t, l = fetch(n); check('  … its notification still waits', t, l)
    if t: click(t[2] + 20, t[3] + t[5] / 2); W.SetCursorPos(200, 60); stands([n], 'a click there: the folder, with the file selected')
    away(); check('  … and nothing stays running for that', until(lambda: 'Cookimote.exe' not in subprocess.run(['tasklist'], capture_output=True, text=True).stdout, 8)); run()
def timer(f):
    f.say(dict(t='power', do='timer', min=2)); t = toast(75); check('the PC will shut down in a minute: Windows says so', t, t); shot('note-timer')
    if t: press(t[0]); check('a click on it: it will not', until(lambda: (f.last('power') or {}).get('p') is None, 8), f.last('power'))
    f.say(dict(t='power', do='cancel')); check('  … and no window comes up', not tops('CookimoteWindow'), tops('CookimoteWindow'))
def window(f):
    d = os.path.join(HOME, 'a folder'); os.makedirs(d, exist_ok=True); lower(exe, f'"{exe}" "{d}"'); t = toast(); check('a folder cannot be sent: Windows says so', t, t)
    if t: press(t[0]); check('a click on it: the window comes up', until(lambda: tops('CookimoteWindow'), 8)); shot('note-window')
def other(f):
    """The program has other rights than who clicks, as when somebody runs it as administrator. Everything on these machines is one, so here it is the other way round."""
    global LOW
    p.kill(); time.sleep(1); LOW = True; f = run(); print('      with other rights than the desktop:', flush=True)
    for part in (many, timer, window): part(f)

ALL = dict(one=one, many=many, later=later, moved=moved, closed=closed, timer=timer, window=window, other=other)
if __name__ == '__main__':
    print('Windows', sys.getwindowsversion()); tidy(); run()
    try:
        for n, part in ALL.items():
            if n in PARTS or not PARTS: print(f'-- {n}', flush=True); part(f)
    finally: p.kill(); subprocess.run(['taskkill', '/f', '/im', os.path.basename(exe)], capture_output=True)
    print(f'{pc.bad} failed'); sys.exit(1 if pc.bad else 0)
