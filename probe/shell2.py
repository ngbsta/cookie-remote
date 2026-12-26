"""The right-click menu in the real Explorer, and "Open with": shell2.py <Cookimote.exe> <folder for pictures>"""
import ctypes, os, subprocess, sys, time, shutil
sys.argv[1] = os.path.abspath(sys.argv[1]); src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shell.py'), encoding='utf-8').read(); exec(compile(src[:src.index("print(ps(")], 'shell.py', 'exec'))
print(ps("$v = Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'; $v.ProductName + ' ' + $v.DisplayVersion + ' ' + $v.CurrentBuild + '.' + $v.UBR"))
tool = os.path.join(out, 'menu.exe'); print(sh(rf'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /out:"{tool}" "{os.path.join(here, "..", "tests", "windows", "menu.cs")}"'))
shot('0-before'); print('oobe', [l.split('","')[0] for l in sh('tasklist /fo csv /nh').split('\n') if any(w in l.lower() for w in ('oobe', 'wwahost', 'cloudexperience', 'webexperience'))])
for p in ('UserOOBEBroker.exe', 'WWAHost.exe', 'CloudExperienceHostBroker.exe', 'msoobe.exe', 'FirstLogonAnim.exe'): sh('taskkill /f /im ' + p)
sh(rf'netsh advfirewall firewall add rule name=Cookimote dir=in action=allow program="{exe}" enable=yes'); time.sleep(2); shot('0-after')
d = os.path.join(os.environ['USERPROFILE'], 'Pictures', 'send me'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
for i in range(300): open(os.path.join(d, f'f{i:03}.txt'), 'w').write('x' * i)
e = os.path.join(os.environ['USERPROFILE'], 'Pictures', 'mixed'); shutil.rmtree(e, ignore_errors=True); os.makedirs(os.path.join(e, 'a folder'))
from PIL import Image
for n in ('photo.jpg', 'second.jpg'): Image.new('RGB', (400, 300), (200, 120, 60)).save(os.path.join(e, n))
for n in ('paper.pdf', 'words.txt', 'odd.xyzq'): open(os.path.join(e, n), 'wb').write(b'abc')
ROW = 'Send with Cookimote'; EXT = '.txt .jpg .pdf .mp4 .zip .xyzq .docx'
low(f'"{exe}" --tray', 0); print('window', until(lambda: U.FindWindowW('CookimoteHost', None))); low(f'"{exe}" --menu-on'); time.sleep(1)
for n in (1, 15, 16, 100, 300): a = len(sent()); t = time.time(); r = lowsh(f'"{tool}" run "{ROW}" "{d}" {n} 1500'); until(lambda: len(sent()) > a, 10); print(n, 'files:', r, '->', sent()[a:], f'{time.time() - t:.1f} s')
a = len(sent()); lowsh(f'"{tool}" run "{ROW}" "{e}" 9'); time.sleep(1); print('mixed folder, everything:', sent()[a:])
a = len(sent()); low(f'"{tool}" run "{ROW}" "{d}" 2', 0); low(f'"{tool}" run "{ROW}" "{d}" 3', 0); time.sleep(5); print('two at once:', sent()[a:])
sh('taskkill /f /im ' + os.path.basename(exe)); time.sleep(1); a = len(sent()); r = lowsh(f'"{tool}" run "{ROW}" "{d}" 4 4000', 20); until(lambda: len(sent()) > a, 10); print('while it does not run:', r, sent()[a:], 'host', U.FindWindowW('CookimoteHost', None), 'window', U.FindWindowW('CookimoteWindow', None))
sh('taskkill /f /im ' + os.path.basename(exe)); time.sleep(1); a = len(sent()); low(f'"{tool}" run "{ROW}" "{d}" 2', 0); low(f'"{tool}" run "{ROW}" "{d}" 3', 0); time.sleep(9); print('two at once while it does not run:', sent()[a:]); print(sh('tasklist /fi "imagename eq ' + os.path.basename(exe) + '" /fo csv /nh'))
# ---- the real Explorer ----
def uia(name): r = ps(f"Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $c = New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty, '{name}'); foreach ($e in [Windows.Automation.AutomationElement]::RootElement.FindAll('Descendants', $c)) {{ $b = $e.Current.BoundingRectangle; if ($b.Width -gt 0) {{ '{{0:0}},{{1:0}},{{2:0}},{{3:0}}' -f $b.X, $b.Y, $b.Width, $b.Height; break }} }}"); return [int(float(x)) for x in r.split(',')] if r.count(',') == 3 else print('   no', name, r[:200])
def click(x, y, right=False, shift=False, twice=False):
    U.SetCursorPos(x, y); time.sleep(.2)
    if shift: U.keybd_event(0x10, 0x2a, 0, 0); time.sleep(.15)
    for _ in range(1 + twice): U.mouse_event(8 if right else 2, 0, 0, 0, 0); U.mouse_event(16 if right else 4, 0, 0, 0, 0); time.sleep(.06)
    time.sleep(.3)
    if shift: U.keybd_event(0x10, 0x2a, 2, 0)
def key(*k):
    for x in k: U.keybd_event(x, 0, 0, 0)
    for x in reversed(k): U.keybd_event(x, 0, 2, 0)
    time.sleep(.4)
U.GetMenuStringW.argtypes = [P, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint]; U.GetMenuItemCount.argtypes = [P]; U.GetMenuItemRect.argtypes = [P, P, ctypes.c_uint, P]; U.SendMessageW.restype = ctypes.c_ssize_t
def classic(name):
    """A row of the old menu: where it is on the screen."""
    l = []; F = ctypes.WINFUNCTYPE(ctypes.c_bool, P, P); b = ctypes.create_unicode_buffer(300); U.EnumWindows(F(lambda h, _: (U.GetClassNameW(P(h), b, 300), l.append(h) if b.value == '#32768' and U.IsWindowVisible(P(h)) else 0) and True), None)
    for h in l:
        m = U.SendMessageW(P(h), 0x1e1, 0, 0); rows = [(U.GetMenuStringW(P(m), i, b, 300, 0x400), b.value.replace('&', ''))[1] for i in range(U.GetMenuItemCount(P(m)))]
        if name in rows: r = (ctypes.c_long * 4)(); U.GetMenuItemRect(None, P(m), rows.index(name), r); return [r[0], r[1], r[2] - r[0], r[3] - r[1]]
        print('   rows', rows)
def explore(folder): sh('taskkill /f /im explorer.exe'); subprocess.Popen(['explorer.exe']); time.sleep(5); subprocess.Popen(['explorer.exe', folder]); time.sleep(6)
explore(d); shot('1-explorer'); r = uia('f000.txt') or uia('f000')
if r:
    x, y = r[0] + 40, r[1] + r[3] // 2; click(x, y); click(x, y, True); time.sleep(3); shot('2-right-click'); key(0x1b); time.sleep(.8)
    click(x, y, True, True); time.sleep(1.5); shot('3-with-shift'); m = classic(ROW); a = len(sent()); t = time.time()
    if m: click(m[0] + 40, m[1] + m[3] // 2); print('chosen in the real Explorer:', until(lambda: sent()[a:], 10), f'{time.time() - t:.1f} s')
    key(0x1b); key(0x11, 0x41); time.sleep(1.5); click(x + 30, y + 60, True, True); time.sleep(2); shot('4-all-300'); m = classic(ROW); a = len(sent()); t = time.time()
    if m: click(m[0] + 40, m[1] + m[3] // 2); print('all 300:', until(lambda: sent()[a:], 15), f'{time.time() - t:.1f} s')
# ---- "Open with" ----
n = os.path.basename(exe); before = lowsh(f'"{tool}" with {EXT}').split('\n'); new = lambda: [l for l in lowsh(f'"{tool}" with {EXT}').split('\n') if l not in before]
def told(): ps("Add-Type -Name S -Namespace W -MemberDefinition '[DllImport(\"shell32\")] public static extern void SHChangeNotify(int a, int b, IntPtr c, IntPtr d);'; [W.S]::SHChangeNotify(0x08000000, 0, 0, 0)"); time.sleep(2)
def put(k, v, x): sh(f'reg add "{k}" {"/v " + v if v else "/ve"} /d "{x}" /f')
b = rf'HKCU\Software\Classes\Applications\{n}'; put(b, 'FriendlyAppName', ROW); put(b + r'\shell\open\command', '', f'\\"{exe}\\" --send \\"%1\\"'); put(b + r'\shell\open\DropTarget', 'CLSID', '{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}'); put(b + r'\DefaultIcon', '', f'{exe},0'); told(); print('== Applications only', new())
def submenu(tag, name):
    r = uia(name) or uia(name.split('.')[0])
    if not r: return
    x, y = r[0] + 40, r[1] + r[3] // 2; click(x, y); time.sleep(.3); click(x, y, True); time.sleep(2.5); m = uia('Open with'); shot(tag + '-menu')
    if m: U.SetCursorPos(m[0] + 40, m[1] + m[3] // 2); time.sleep(.2); click(m[0] + 40, m[1] + m[3] // 2); time.sleep(2.5); shot(tag + '-open-with'); return uia(ROW)
explore(e); r = submenu('5', 'photo.jpg'); print('in the submenu at once', r); m = uia('Choose another app')
if m:
    click(m[0] + 40, m[1] + m[3] // 2); time.sleep(3); shot('6-choose'); q = uia(ROW)
    if not q: q = uia('More apps') or uia('More options'); q and click(q[0] + 30, q[1] + q[3] // 2); time.sleep(1.5); shot('6-more'); q = uia(ROW)
    if q: click(q[0] + 40, q[1] + q[3] // 2); time.sleep(1); shot('6-picked'); j = uia('Just once'); a = len(sent()); j and click(j[0] + 20, j[1] + j[3] // 2); print('chosen there, just once:', until(lambda: sent()[a:], 10))
key(0x1b); key(0x1b); time.sleep(1); print('== after it was used once', new()); r = submenu('7', 'second.jpg'); print('in the submenu now', r); a = len(sent())
if r: click(r[0] + 30, r[1] + r[3] // 2); print('  chosen:', until(lambda: sent()[a:], 10))
key(0x1b); key(0x1b)
# a kind of file of our own, named for some endings
c = r'HKCU\Software\Classes\Cookimote.File'; put(c, '', ROW); put(c + r'\Application', 'ApplicationName', ROW); put(c + r'\shell\open\command', '', f'\\"{exe}\\" --send \\"%1\\"'); put(c + r'\shell\open\DropTarget', 'CLSID', '{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}'); put(c + r'\DefaultIcon', '', f'{exe},0')
for x in ('.txt', '.pdf', '.mp4', '.png'): sh(rf'reg add "HKCU\Software\Classes\{x}\OpenWithProgids" /v Cookimote.File /t REG_NONE /f')
told(); print('== named for some endings', new()); r = submenu('8', 'words.txt'); print('in the submenu of a text', r); key(0x1b); key(0x1b)
os.startfile(os.path.join(e, 'words.txt')); time.sleep(1.5); shot('9-opened-1'); time.sleep(3); shot('9-opened-2'); os.startfile(os.path.join(e, 'paper.pdf')); time.sleep(2); shot('9-opened-3'); time.sleep(3); shot('9-opened-4')
print('toasts', ps("Get-ChildItem 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts\\.txt' -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $_.Name; $_.Property }")[:800]); low(f'"{exe}" --menu-off'); sh('taskkill /f /im ' + n)
