"""The row in the right-click menu on a real Windows, without the rights of an administrator: menu.py <Cookimote.exe> <folder for pictures> [part …]
parts: row count both closed explorer change. A phone is connected all the time, and what counts is what it hears. menu.cs stands in for the Explorer, but for the part of that name."""
import shutil, winreg
from pc import *
import pc
ROW, KEY, CLASS = 'Send with Cookimote', r'Software\Classes\*\shell\Cookimote', r'Software\Classes\CLSID\{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}'; here = os.path.dirname(os.path.abspath(__file__)); P = ctypes.c_void_p; U.SetProcessDPIAware()
tool = os.path.join(out, 'menu.exe'); r = subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe', '/nologo', '/out:' + tool, os.path.join(here, 'menu.cs')], capture_output=True, text=True); assert os.path.exists(tool), r.stdout
def low(cmd, wait=60):
    """Runs a line with the trust that programs have for most people, and gives back what it said."""
    said = os.path.join(out, 'said.txt'); p = lower_line(f'cmd.exe /c "{cmd} > "{said}" 2>&1"' if wait else cmd)
    if not wait: return p
    ctypes.windll.kernel32.WaitForSingleObject(P(p.h), wait * 1000); return open(said, encoding='utf-8', errors='replace').read().strip()
class lower_line(lower):
    def __init__(s, line): super().__init__(None, line)
def value(path, name=''):
    try: return winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, path), name)[0]
    except OSError: return None
def files(f): return (f.last('files') or {'l': f.info.get('files', [])})['l']
def heard(f, known, sec=12): return until(lambda: [x for x in files(f) if x['id'] not in known], sec) or []
def run(d, n, ms=1500): return low(f'"{tool}" run "{ROW}" "{d}" {n} {ms}')
def folder(name, l):
    d = os.path.join(os.environ['USERPROFILE'], 'Pictures', name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for i, n in enumerate(l): os.makedirs(os.path.join(d, n[:-1])) if n.endswith('/') else open(os.path.join(d, n), 'wb').write(b'x' * i)
    return d
MANY = folder('send me', [f'f{i:03}.txt' for i in range(300)]); ODD = ['-dash.txt', 'b.jpg', 'c.pdf', 'd.xyzq', 'no ending', 'ç ğ 写真 🍪 & %20.txt', 'ü' * 120 + '.mp4']; MIXED = folder('mixed', ['a folder/'] + ODD)
def menu_of(*l): return [x.strip() for x in low(f'"{tool}" list ' + ' '.join(f'"{os.path.join(MIXED, x)}"' for x in l)).split('\n')]
def window(): return bool(U.IsWindowVisible(P(U.FindWindowW('CookimoteWindow', None)))) if U.FindWindowW('CookimoteWindow', None) else False

def row(f):
    check('nobody has the row by himself', value(KEY, 'MUIVerb') is None and ROW not in menu_of('b.jpg')); low(f'"{exe}" --menu-on'); check('it is there once it is switched on', value(KEY, 'MUIVerb') == ROW and value(CLASS + r'\LocalServer32') == f'"{exe}" --send', (value(KEY, 'MUIVerb'), value(CLASS + r'\LocalServer32')))
    for n in ODD: check(f'  … for {n[:30]}', ROW in (l := menu_of(n)), l)
    check('  … for several', ROW in menu_of('b.jpg', 'c.pdf')); check('  … not for a folder', ROW not in (l := menu_of('a folder')), l); check('  … and it is never what a double click does', menu_of('d.xyzq')[0] != ROW)
def count(f):
    for n in (1, 15, 16, 100, 300):
        known = {x['id'] for x in files(f)}; t = time.time(); r = run(MANY, n); l = heard(f, known); took = time.time() - t - 1.5; check(f'{n} files at once: one sending with all of them', len(l) == 1 and [x[0] for x in l[0]['f']] == [f'f{i:03}.txt' for i in range(n)], (r, [len(x['f']) for x in l])); print(f'      {took:.1f} s')
    known = {x['id'] for x in files(f)}; run(MIXED, 20); l = heard(f, known); check('a folder among them is left out, and every name comes as it is', len(l) == 1 and sorted(x[0] for x in l[0]['f']) == sorted(ODD), l); check('no window came up', not window())
def both(f):
    known = {x['id'] for x in files(f)}; run(MANY, 2, 100); run(MANY, 3, 100); l = until(lambda: len(l := [x for x in files(f) if x['id'] not in known]) == 2 and l, 12) or []; check('two, one after the other', sorted(len(x['f']) for x in l) == [2, 3], l)
    known = {x['id'] for x in files(f)}; line = f'"{tool}" run "{ROW}" "{MANY}" '; low(line + '4 6000', 0); low(line + '5 6000', 0); l = until(lambda: len(l := [x for x in files(f) if x['id'] not in known]) == 2 and l, 15) or []; check('two at the same moment', sorted(len(x['f']) for x in l) == [4, 5], l)
def closed(f):
    """The program is not there. It comes by itself, stays in the background, and the phone finds what is for it."""
    stop(); check('it is closed', until(lambda: not U.FindWindowW('CookimoteHost', None))); t = time.time(); run(MANY, 6, 3000); h = until(lambda: U.FindWindowW('CookimoteHost', None), 20); check('it has started by itself', h); print(f'      {time.time() - t:.1f} s'); time.sleep(2); check('  … and stays in the background', not window())
    g = again(f); check('  … the files wait for the phone', [len(x['f']) for x in files(g)] == [6], files(g)); check('  … and only one copy of it runs', copies() == 1, copies())
    stop(); line = f'"{tool}" run "{ROW}" "{MANY}" '; low(line + '7 9000', 0); low(line + '8 9000', 0); until(lambda: U.FindWindowW('CookimoteHost', None), 20); time.sleep(4); g = again(f); check('two at the same moment while it is closed', sorted(len(x['f']) for x in files(g)) == [7, 8], files(g)); check('  … and still only one copy', until(lambda: copies() == 1, 5), copies())
def stop(): subprocess.run(['taskkill', '/f', '/im', os.path.basename(exe)], capture_output=True); time.sleep(1)
def copies(): return subprocess.run(['tasklist', '/fi', 'imagename eq ' + os.path.basename(exe), '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.count(os.path.basename(exe))
def again(f):
    """The same phone, after the program has started anew."""
    port = until(lambda: next((int(l.split()[1].rsplit(':', 1)[1]) for l in subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout.split('\n') if 'LISTENING' in l and l.split()[-1] == str(pid_of())), 0), 10); g = Phone.__new__(Phone); g.port, g.key = port, f.key; g.w = Ws('127.0.0.1', port, key=f.key); g.info = g.w.info; g.heard = []; g.lock = threading.Lock(); g.w.s.settimeout(None)
    threading.Thread(target=g.listen, daemon=True).start(); threading.Thread(target=g.beat, daemon=True).start(); pc_phone[0] = g; return g
pc_phone = [None]
# ---- the real Explorer ----
def uia(name): r = ps(f"Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $c = New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty, '{name}'); foreach ($e in [Windows.Automation.AutomationElement]::RootElement.FindAll('Descendants', $c)) {{ $b = $e.Current.BoundingRectangle; if ($b.Width -gt 0) {{ '{{0:0}},{{1:0}},{{2:0}},{{3:0}}' -f $b.X, $b.Y, $b.Width, $b.Height; break }} }}"); return [int(float(x)) for x in r.split(',')] if r.count(',') == 3 else None
def click(x, y, right=False, shift=False):
    U.SetCursorPos(x, y); time.sleep(.25)
    if shift: U.keybd_event(0x10, 0x2a, 0, 0); time.sleep(.15)
    U.mouse_event(8 if right else 2, 0, 0, 0, 0); U.mouse_event(16 if right else 4, 0, 0, 0, 0); time.sleep(.3)
    if shift: U.keybd_event(0x10, 0x2a, 2, 0)
def key(*k):
    for x in k: U.keybd_event(x, 0, 0, 0)
    for x in reversed(k): U.keybd_event(x, 0, 2, 0)
    time.sleep(.4)
def classic(name):
    """Where a row of the old menu is on the screen."""
    U.GetMenuStringW.argtypes = [P, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint]; U.GetMenuItemCount.argtypes = [P]; U.GetMenuItemRect.argtypes = [P, P, ctypes.c_uint, P]; U.SendMessageW.restype = ctypes.c_ssize_t; b = ctypes.create_unicode_buffer(300)
    for h in tops('#32768'):
        m = U.SendMessageW(P(h), 0x1e1, 0, 0); rows = [(U.GetMenuStringW(P(m), i, b, 300, 0x400), b.value.replace('&', ''))[1] for i in range(U.GetMenuItemCount(P(m)))]
        if name in rows: r = (ctypes.c_long * 4)(); U.GetMenuItemRect(None, P(m), rows.index(name), r); return [r[0], r[1], r[2] - r[0], r[3] - r[1]]
def on_screen():
    """Every window that can be seen, and the rows of those that are menus."""
    l = []; F = ctypes.WINFUNCTYPE(ctypes.c_bool, P, P); b = ctypes.create_unicode_buffer(300); U.GetMenuStringW.argtypes = [P, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint]; U.GetMenuItemCount.argtypes = [P]; U.SendMessageW.restype = ctypes.c_ssize_t
    def one(h, _):
        if U.IsWindowVisible(P(h)):
            U.GetClassNameW(P(h), b, 300); k = b.value; U.GetWindowTextW(P(h), b, 300); t = b.value; r = (ctypes.c_long * 4)(); U.GetWindowRect(P(h), r)
            if k == '#32768': m = U.SendMessageW(P(h), 0x1e1, 0, 0); t = [(U.GetMenuStringW(P(m), i, b, 300, 0x400), b.value)[1] for i in range(U.GetMenuItemCount(P(m)))]
            l.append((k, t, list(r)))
        return True
    U.EnumWindows(F(one), None); return l
def clear():
    """What a new Windows puts over everything: its questions about privacy, and that of the firewall."""
    for k, n in ((r'HKLM\SOFTWARE\Policies\Microsoft\Windows\OOBE', 'DisablePrivacyExperience'), (r'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE', 'PrivacyConsentStatus'), (r'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE', 'SkipUserOOBE')): subprocess.run(['reg', 'add', k, '/v', n, '/t', 'REG_DWORD', '/d', '1', '/f'], capture_output=True)
    subprocess.run(['netsh', 'advfirewall', 'firewall', 'add', 'rule', 'name=Cookimote test', 'dir=in', 'action=allow', 'program=' + exe, 'enable=yes'], capture_output=True)
def explorer(f):
    if value(KEY, 'MUIVerb') is None: low(f'"{exe}" --menu-on')
    for p in ('UserOOBEBroker.exe', 'WWAHost.exe', 'CloudExperienceHostBroker.exe', 'msoobe.exe', 'explorer.exe'): subprocess.run(['taskkill', '/f', '/im', p], capture_output=True)
    subprocess.Popen(['explorer.exe']); time.sleep(5); subprocess.Popen(['explorer.exe', MANY]); time.sleep(6)
    away = lambda: [U.ShowWindow(P(w), 0) for k in ('Shell_OOBEProxy', 'Windows Security', 'Shell_Dialog', '#32770', 'CASCADIA_HOSTING_WINDOW_CLASS', 'ConsoleWindowClass') for w in tops(k)]; away()      # also what the machine itself has on its screen
    h = next(iter(tops('CabinetWClass')), 0); U.SetWindowPos(P(h), P(-1), 20, 20, 1000, 640, 0); time.sleep(1); r = uia('f000.txt') or uia('f000'); shot('menu-1-explorer'); check('the Explorer is there', r)
    if not r: return
    x, y = r[0] + 40, r[1] + r[3] // 2; click(x, y); click(x, y, True); time.sleep(3); shot('menu-2-right-click'); key(0x1b); time.sleep(.8)
    def choose(name, go):
        for _ in range(3):      # a new machine puts things of its own in between, and then a click goes nowhere
            go(); m = until(lambda: classic(ROW), 4)
            if m: break
            print('      once more', flush=True); shot(name + '-not'); key(0x1b); away(); time.sleep(1.5)
        shot(name)
        if not m: print('      on the screen:', on_screen(), flush=True)
        known = {x['id'] for x in files(f)}; t = time.time(); m and click(m[0] + 40, m[1] + m[3] // 2); l = heard(f, known); print(f'      {time.time() - t:.1f} s'); return m, l
    m, l = choose('menu-3-with-shift', lambda: click(x, y, True, True)); check('Shift and a right-click: the row is there at once', m); check('  … and does it', [x[0] for x in l[0]['f']] == ['f000.txt'] if l else False, l); key(0x1b)
    def all_(): click(x + 300, y); key(0x11, 0x41); time.sleep(1.5); click(x + 300, y, True, True)      # beside the name, or it would be edited
    m, l = choose('menu-4-all', all_); check('all 300 of the folder', l and len(l[0]['f']) == 300, [len(x['f']) for x in l]); key(0x1b)
    subprocess.run(['taskkill', '/f', '/im', 'explorer.exe'], capture_output=True); subprocess.Popen(['explorer.exe'])
def change(f):
    """Another language, another folder, and away with it."""
    g = pc_phone[0] or f; g.say({'t': 'lang', 'v': 'tr'}); check('the row speaks the language of the program', until(lambda: value(KEY, 'MUIVerb') == 'Cookimote ile gönder'), value(KEY, 'MUIVerb')); g.say({'t': 'lang', 'v': 'en'}); until(lambda: value(KEY, 'MUIVerb') == ROW); stop()
    d = os.path.join(os.environ['USERPROFILE'], 'Documents', 'elsewhere ü'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); moved = os.path.join(d, os.path.basename(exe)); shutil.copy(exe, moved); low(f'"{moved}" --tray', 0); check('it was moved: the row leads to where it is now', until(lambda: value(CLASS + r'\LocalServer32') == f'"{moved}" --send', 10), value(CLASS + r'\LocalServer32'))
    known = {x['id'] for x in files(h)} if (h := again(g)) else set(); run(MANY, 2); check('  … and works there', [len(x['f']) for x in heard(h, known)] == [2], files(h)); stop(); low(f'"{moved}" --menu-off'); check('switched off, nothing of it stays behind', all(value(p, n) is None for p in (KEY, KEY + r'\DropTarget', CLASS, CLASS + r'\LocalServer32') for n in ('', 'MUIVerb', 'CLSID')) and ROW not in menu_of('b.jpg')); shutil.rmtree(d, ignore_errors=True)

if __name__ == '__main__':
    print(ps("$v = Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'; $v.ProductName + ' ' + $v.DisplayVersion + ' ' + $v.CurrentBuild + '.' + $v.UBR")); clear(); p, f = start(True, True)
    try:
        for n, part in dict(row=row, count=count, both=both, explorer=explorer, closed=closed, change=change).items():
            if n in (only or ('row', 'count', 'both', 'explorer', 'closed', 'change')): print(f'-- {n}', flush=True); part(f)
    finally: stop()
    print(f'{pc.bad} failed'); sys.exit(1 if pc.bad else 0)
