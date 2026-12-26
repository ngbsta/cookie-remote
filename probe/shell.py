"""Right-click menu on a real Windows, as an experiment: shell.py <Cookimote.exe> <folder for pictures>"""
import ctypes, os, subprocess, sys, time, shutil
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__)); U, K, A = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.advapi32; P = ctypes.c_void_p; U.SetProcessDPIAware()
def sh(c, t=60): r = subprocess.run(c, shell=True, capture_output=True, timeout=t); return (r.stdout + r.stderr).decode('utf-8', 'replace').strip()
def ps(c, t=90): r = subprocess.run(['powershell', '-NoProfile', '-STA', '-Command', c], capture_output=True, timeout=t); return (r.stdout + r.stderr).decode('utf-8', 'replace').strip()
def low(cmd, wait=60):
    """Runs something with the trust that programs have for most people: medium."""
    K.GetCurrentProcess.restype = P; own, new, sid = P(), P(), P(); B = ctypes.byref; A.OpenProcessToken(P(K.GetCurrentProcess()), 0xf01ff, B(own)); A.DuplicateTokenEx(own, 0xf01ff, None, 2, 1, B(new)); A.ConvertStringSidToSidW('S-1-16-8192', B(sid))
    class Label(ctypes.Structure): _fields_ = [('sid', P), ('how', ctypes.c_ulong)]
    class Start(ctypes.Structure): _fields_ = [('cb', ctypes.c_ulong), ('a', P * 3), ('n', ctypes.c_ulong * 8), ('w', ctypes.c_ushort * 2), ('b', P * 4)]
    class Info(ctypes.Structure): _fields_ = [('process', P), ('thread', P), ('pid', ctypes.c_ulong), ('tid', ctypes.c_ulong)]
    l = Label(sid, 0x20); assert A.SetTokenInformation(new, 25, B(l), ctypes.sizeof(l) + A.GetLengthSid(sid)); st, i = Start(), Info(); st.cb = ctypes.sizeof(st); st.n[7] = 0
    assert A.CreateProcessAsUserW(new, None, ctypes.create_unicode_buffer(cmd), None, None, False, 0x08000000, None, None, B(st), B(i)), K.GetLastError()
    if wait: K.WaitForSingleObject(P(i.process), wait * 1000)
    return i.pid
def lowsh(cmd, wait=60): f = os.path.join(out, 'said.txt'); low(f'cmd.exe /c "{cmd} > "{f}" 2>&1"', wait); return open(f, encoding='utf-8', errors='replace').read().strip()
def shot(n):
    from PIL import ImageGrab
    ImageGrab.grab().save(os.path.join(out, n + '.png'))
LOG = os.path.join(os.environ['APPDATA'], 'Cookimote', 'cookimote.log')
def sent(): return [l.split('send ', 1)[1].strip() for l in open(LOG, encoding='utf-8').read().split('\n') if ' send ' in l] if os.path.exists(LOG) else []
def until(f, s=15):
    t = time.time()
    while time.time() - t < s:
        r = f()
        if r: return r
        time.sleep(.05)
print(ps("(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion') | select ProductName, DisplayVersion, CurrentBuild, UBR | fl | out-string"), '| EnableLUA', ps("(Get-ItemProperty HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\System).EnableLUA"), '| explorer', sh('tasklist /fi "imagename eq explorer.exe" /fo csv /nh'))
tool = os.path.join(out, 'menu.exe'); print(sh(rf'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /out:"{tool}" "{os.path.join(here, "..", "tests", "windows", "menu.cs")}"'))
d = os.path.join(os.environ['USERPROFILE'], 'Pictures', 'send me'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
for i in range(300): open(os.path.join(d, f'f{i:03}.txt'), 'w').write('x' * i)
e = os.path.join(os.environ['USERPROFILE'], 'Pictures', 'mixed'); shutil.rmtree(e, ignore_errors=True); os.makedirs(os.path.join(e, 'a folder'))
for n in ('b.jpg', 'c.pdf', 'd.xyzq', 'ç ğ 写真 🍪 & %20.txt', '-dash.txt', 'noext'): open(os.path.join(e, n), 'wb').write(b'abc')
ps(f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{e}\\link.lnk'); $s.TargetPath='{e}\\b.jpg'; $s.Save()"); open(os.path.join(e, 'web.url'), 'w').write('[InternetShortcut]\nURL=https://example.org/\n')
EXT = '.txt .jpg .pdf .mp4 .zip .xyzq .docx .exe .html'; before = lowsh(f'"{tool}" with {EXT}'); print('== open with, before'); print(before)
low(f'"{exe}" --tray', 0); print('window', until(lambda: U.FindWindowW('CookimoteHost', None))); low(f'"{exe}" --menu-on'); time.sleep(1)
print(sh(r'reg query "HKCU\Software\Classes\*\shell\Cookimote" /s')); print(sh(r'reg query "HKCU\Software\Classes\CLSID\{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}" /s'))
def menu(*n): return lowsh(f'"{tool}" list ' + ' '.join(f'"{os.path.join(e, x)}"' for x in n)).split('\n')
ROW = 'Send with Cookimote'
for n in (['b.jpg'], ['c.pdf'], ['d.xyzq'], ['noext'], ['-dash.txt'], ['link.lnk'], ['web.url'], ['a folder'], ['b.jpg', 'c.pdf'], ['a folder', 'b.jpg'], ['b.jpg', 'a folder'], ['b.jpg', 'link.lnk']): l = [x.strip() for x in menu(*n)]; print(n, 'ROW' if ROW in l else '---', 'first:', l[:3], len(l))
for n in (1, 15, 16, 100, 300): a = len(sent()); t = time.time(); r = lowsh(f'"{tool}" run "{ROW}" "{d}" {n}'); until(lambda: len(sent()) > a, 10); print(n, 'files:', r, '->', sent()[a:], f'{time.time() - t:.1f} s')
a = len(sent()); lowsh(f'"{tool}" run "{ROW}" "{e}" 9'); time.sleep(1); print('mixed folder, everything:', sent()[a:])
a = len(sent()); low(f'"{tool}" run "{ROW}" "{d}" 2', 0); low(f'"{tool}" run "{ROW}" "{d}" 3', 0); time.sleep(5); print('two at once:', sent()[a:])
sh('taskkill /f /im ' + os.path.basename(exe)); time.sleep(1); a = len(sent()); r = lowsh(f'"{tool}" run "{ROW}" "{d}" 4 9000', 20); time.sleep(2); print('while it does not run:', r, sent()[a:], 'host', U.FindWindowW('CookimoteHost', None), 'window', U.FindWindowW('CookimoteWindow', None)); print(sh('tasklist /fi "imagename eq ' + os.path.basename(exe) + '" /fo csv /nh'))
sh('taskkill /f /im ' + os.path.basename(exe)); time.sleep(1); a = len(sent()); low(f'"{tool}" run "{ROW}" "{d}" 2', 0); low(f'"{tool}" run "{ROW}" "{d}" 3', 0); time.sleep(9); print('two at once while it does not run:', sent()[a:]); print(sh('tasklist /fi "imagename eq ' + os.path.basename(exe) + '" /fo csv /nh'))
print('defaults the same:', [l for l in lowsh(f'"{tool}" with {EXT}').split('\n') if l not in before.split('\n')])
a = len(sent()); r = low(f'"{exe}" "{e}\\b.jpg" "{e}\\ç ğ 写真 🍪 & %20.txt"'); time.sleep(1); print('names on the command line:', sent()[a:])
# the real Explorer
def rect(name): r = ps(f"Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $c = New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty, '{name}'); foreach ($e in [Windows.Automation.AutomationElement]::RootElement.FindAll('Descendants', $c)) {{ $b = $e.Current.BoundingRectangle; if ($b.Width -gt 0) {{ '{{0:0}},{{1:0}},{{2:0}},{{3:0}}' -f $b.X, $b.Y, $b.Width, $b.Height; break }} }}"); return [int(float(x)) for x in r.split(',')] if r.count(',') == 3 else print('no', name, r[:200])
def click(x, y, right=False, shift=False):
    U.SetCursorPos(x, y); time.sleep(.2)
    if shift: U.keybd_event(0x10, 0x2a, 0, 0); time.sleep(.1)
    U.mouse_event(8 if right else 2, 0, 0, 0, 0); U.mouse_event(16 if right else 4, 0, 0, 0, 0); time.sleep(.3)
    if shift: U.keybd_event(0x10, 0x2a, 2, 0)
subprocess.Popen(['explorer.exe', d]); time.sleep(8); shot('1-explorer'); r = rect('f000.txt') or rect('f000')
if r:
    x, y = r[0] + 40, r[1] + r[3] // 2; click(x, y); click(x, y, True); time.sleep(3); shot('2-right-click'); U.keybd_event(0x1b, 1, 0, 0); U.keybd_event(0x1b, 1, 2, 0); time.sleep(.6)
    click(x, y, True, True); time.sleep(2); shot('3-with-shift'); m = rect(ROW); print('row in the Explorer', m); a = len(sent())
    if m: click(m[0] + 30, m[1] + m[3] // 2); print('  chosen:', until(lambda: sent()[a:], 10))
    U.keybd_event(0x1b, 1, 0, 0); U.keybd_event(0x1b, 1, 2, 0); time.sleep(.5); click(x, y); U.keybd_event(0x11, 0x1d, 0, 0); U.keybd_event(0x41, 0x1e, 0, 0); U.keybd_event(0x41, 0x1e, 2, 0); U.keybd_event(0x11, 0x1d, 2, 0); time.sleep(1); click(x, y, True, True); time.sleep(2); shot('4-all-300'); m = rect(ROW); a = len(sent())
    if m: click(m[0] + 30, m[1] + m[3] // 2); print('  all 300 chosen:', until(lambda: sent()[a:], 15))
    U.keybd_event(0x1b, 1, 0, 0); U.keybd_event(0x1b, 1, 2, 0)
# "Open with"
def add(kind):
    n = os.path.basename(exe); b = rf'HKCU\Software\Classes\Applications\{n}'
    for k, v, x in ((b, 'FriendlyAppName', ROW), (b + r'\shell\open\command', '', f'\\"{exe}\\" --send \\"%1\\"'), (b + r'\shell\open\DropTarget', 'CLSID', '{4C1D8F57-2B0E-4E0A-9A3D-7D5B1F6E2C90}'), (b + r'\DefaultIcon', '', f'{exe},0')): sh(f'reg add "{k}" {"/v " + v if v else "/ve"} /d "{x}" /f')
    if kind == 'list': sh(rf'reg add "HKCU\Software\Classes\*\OpenWithList\{n}" /f')
for kind in ('app', 'list'): add(kind); ps("Add-Type -Name S -Namespace W -MemberDefinition '[DllImport(\"shell32\")] public static extern void SHChangeNotify(int a, int b, IntPtr c, IntPtr d);'; [W.S]::SHChangeNotify(0x08000000, 0, 0, 0)"); time.sleep(2); print('== open with, added', kind, [l for l in lowsh(f'"{tool}" with {EXT}').split('\n') if l not in before.split('\n')])
subprocess.Popen(['explorer.exe', e]); time.sleep(5); r = rect('b.jpg') or rect('b')
if r:
    x, y = r[0] + 40, r[1] + r[3] // 2; click(x, y); click(x, y, True, True); time.sleep(2); m = rect('Open with'); shot('5-menu')
    if m: U.SetCursorPos(m[0] + 30, m[1] + m[3] // 2); time.sleep(2.5); shot('6-open-with'); m = rect(ROW); print('in "Open with"', m)
    for _ in range(3): U.keybd_event(0x1b, 1, 0, 0); U.keybd_event(0x1b, 1, 2, 0); time.sleep(.3)
os.startfile(os.path.join(e, '-dash.txt')); time.sleep(4); shot('7-text-opened'); os.startfile(os.path.join(e, 'd.xyzq')); time.sleep(4); shot('8-unknown-opened')
low(f'"{exe}" --menu-off'); time.sleep(1); print(sh(r'reg query "HKCU\Software\Classes\*\shell" /s')[:300], '|', sh(r'reg query "HKCU\Software\Classes\CLSID" /s /f Cookimote')[:300]); sh('taskkill /f /im ' + os.path.basename(exe))
