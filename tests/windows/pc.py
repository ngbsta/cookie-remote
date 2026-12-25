"""What only a real Windows can show, seen from a phone: pc.py <Cookimote.exe> <folder for pictures> [clip desk unknown web vlc …]
Without names it does those that need nothing installed. Needs Pillow, and ffmpeg for the others. Each part is a function of its own; the players are in players.py and are installed when their turn comes."""
import ctypes, io, json, os, subprocess, sys, threading, time, urllib.error, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from client import Ws, join
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); only = sys.argv[3:]; os.makedirs(out, exist_ok=True); U = ctypes.windll.user32; bad = 0
def check(name, ok, info=''):
    global bad; print('ok   ' if ok else 'FAIL ', name, '' if ok else str(info)[:600], flush=True); bad += not ok
def until(f, sec=8):
    e = time.time() + sec
    while time.time() < e:
        r = f()
        if r: return r
        time.sleep(.05)
def ps(code):
    """Windows PowerShell, which has the clipboard at hand. Texts travel in files, so that no letter is lost."""
    r = subprocess.run(['powershell', '-NoProfile', '-STA', '-Command', 'Add-Type -AssemblyName System.Windows.Forms, System.Drawing; ' + code], capture_output=True, text=True, timeout=60); return (r.stdout + r.stderr).strip()
def stem(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid); b = ctypes.create_unicode_buffer(600); n = ctypes.c_ulong(600); ctypes.windll.kernel32.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, b, ctypes.byref(n)); ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(h)); return os.path.basename(b.value).lower()
class Phone:
    """A phone that speaks every second, as long as it is there."""
    def __init__(s, port, key, name='iPhone'):
        s.port = port; s.w, said, s.key = join('127.0.0.1', port, name, shared=key); s.info = said[-1]; s.heard = []; s.lock = threading.Lock(); assert s.key, said
        s.w.s.settimeout(None); threading.Thread(target=s.listen, daemon=True).start(); threading.Thread(target=s.beat, daemon=True).start()
    def listen(s):
        try:
            while True: m = s.w.json(); m['_at'] = time.time(); s.heard.append(m)
        except Exception: pass
    def beat(s):
        n = 0
        while True: n += 1; s.say(f'p{n},5'); time.sleep(1)
    def say(s, m):
        with s.lock: s.w.send(m if isinstance(m, str) else json.dumps(m))
    def last(s, kind): return next((m for m in reversed(s.heard) if m.get('t') == kind), None)
    def http(s, path, data=None):
        try: return urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{s.port}{path}{"&" if "?" in path else "?"}s={s.w.token}', data=data), timeout=30).read()
        except urllib.error.HTTPError as e: return e.code
class lower:
    """Starts a program with the trust that programs have for most people: medium, not high like everything here."""
    def __init__(s, path):
        K, A, P = ctypes.windll.kernel32, ctypes.windll.advapi32, ctypes.c_void_p; K.GetCurrentProcess.restype = P; own, new, sid = P(), P(), P(); B = ctypes.byref
        A.OpenProcessToken(P(K.GetCurrentProcess()), 0xf01ff, B(own)); A.DuplicateTokenEx(own, 0xf01ff, None, 2, 1, B(new)); A.ConvertStringSidToSidW('S-1-16-8192', B(sid))
        class Label(ctypes.Structure): _fields_ = [('sid', P), ('how', ctypes.c_ulong)]
        class Start(ctypes.Structure): _fields_ = [('cb', ctypes.c_ulong), ('a', P * 3), ('n', ctypes.c_ulong * 8), ('w', ctypes.c_ushort * 2), ('b', P * 4)]
        class Info(ctypes.Structure): _fields_ = [('process', P), ('thread', P), ('pid', ctypes.c_ulong), ('tid', ctypes.c_ulong)]
        l = Label(sid, 0x20); assert A.SetTokenInformation(new, 25, B(l), ctypes.sizeof(l) + A.GetLengthSid(sid)), ctypes.GetLastError(); st, i = Start(), Info(); st.cb = ctypes.sizeof(st)
        assert A.CreateProcessAsUserW(new, path, None, None, None, False, 0, None, None, B(st), B(i)), ctypes.GetLastError(); s.pid, s.h = i.pid, i.process
    def kill(s): ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(s.h), 1)
def start(low=False):
    """`low`: without the rights of an administrator, which everything has here."""
    d = os.path.join(os.environ['APPDATA'], 'Cookimote'); os.makedirs(d, exist_ok=True); key = 'abcdefghijkmnpqrstuvwxyz23'
    json.dump({'key': key, 'lang': 'en', 'skin': 'milk', 'favs': [], 'paired': True, 'tray_note': True}, open(os.path.join(d, 'settings.json'), 'w')); p = lower(exe) if low else subprocess.Popen([exe]); time.sleep(5 if low else 4); pid = p.pid
    ports = [int(l.split()[1].rsplit(':', 1)[1]) for l in subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout.split('\n') if 'LISTENING' in l and l.split()[-1] == str(pid)]; return p, Phone(ports[0], key)

def clip(f):
    words = 'Grüße aus Brno 🍪👨‍👩‍👧\nこんにちは、世界\n\n  third line\twith a tab, "quotes" & <b>'; tmp = os.path.join(out, 'words.txt')
    def put(t): open(tmp, 'w', encoding='utf-8', newline='').write(t); return ps(f"Set-Clipboard -Value ([IO.File]::ReadAllText('{tmp}', [Text.Encoding]::UTF8))")
    def get(): ps(f"[IO.File]::WriteAllText('{tmp}', [Windows.Forms.Clipboard]::GetText(), [Text.Encoding]::UTF8)"); return open(tmp, encoding='utf-8-sig', newline='').read()
    put(words.replace('\n', '\r\n')); r = f.http('/clip'); check('the text on the clipboard of Windows', r == b't' + words.encode(), r)
    check('text for it is taken', f.http('/clip?k=t', ('x' + words).encode()) == b'{}'); g = get(); check('  … and is there as Windows writes it', g == ('x' + words).replace('\n', '\r\n'), repr(g)); r = ps("([Windows.Forms.Clipboard]::GetDataObject().GetFormats()) -join ','"); check('  … marked so that no history keeps it', 'CanIncludeInClipboardHistory' in r and 'CanUploadToCloudClipboard' in r, r); r = f.http('/clip'); check('  … and what a phone put there needs no question', r == b't' + ('x' + words).encode(), r)
    ps("$b = New-Object Drawing.Bitmap 300, 200; $g = [Drawing.Graphics]::FromImage($b); $g.Clear([Drawing.Color]::FromArgb(200, 60, 40)); $g.FillRectangle([Drawing.Brushes]::Blue, 0, 0, 20, 10); [Windows.Forms.Clipboard]::SetImage($b)"); r = f.http('/clip'); m = Image.open(io.BytesIO(r[1:])).convert('RGB') if r[:1] == b'i' else None; check('a picture on it, the right way up', m and m.size == (300, 200) and m.getpixel((5, 5)) == (0, 0, 255) and m.getpixel((150, 190)) == (200, 60, 40), r[:40])
    b = io.BytesIO(); p = Image.new('RGBA', (120, 80), (10, 170, 120, 255)); p.paste((255, 0, 0, 255), (0, 0, 10, 10)); p.save(b, 'PNG'); check('a picture for it is taken', f.http('/clip?k=i', b.getvalue()) == b'{}'); png = os.path.join(out, 'clip.png'); r = ps(f"$i = [Windows.Forms.Clipboard]::GetImage(); if ($i) {{ $i.Save('{png}') }}; ([Windows.Forms.Clipboard]::GetDataObject().GetFormats()) -join ','"); m = Image.open(png).convert('RGB') if os.path.exists(png) else None; check('  … and other programs can paste it, the right way up', m and m.size == (120, 80) and m.getpixel((2, 2)) == (255, 0, 0) and m.getpixel((100, 70)) == (10, 170, 120), r); check('  … it comes back as it was', f.http('/clip') == b'i' + b.getvalue()); check('what is no picture is refused', f.http('/clip?k=i', b'no picture at all') == 500)
    for mark in ('ExcludeClipboardContentFromMonitorProcessing', 'Clipboard Viewer Ignore', 'CanIncludeInClipboardHistory'):
        ps(f"$d = New-Object Windows.Forms.DataObject; $d.SetData('UnicodeText', 'hunter2'); $m = New-Object IO.MemoryStream (,[byte[]](0, 0, 0, 0)); $d.SetData('{mark}', $m); [Windows.Forms.Clipboard]::SetDataObject($d, $true)"); a, b_ = f.http('/clip'), f.http('/clip?sure=1'); check(f'a password is marked with "{mark}": asks first', a == b's' and b_ == b'thunter2', (a, b_))
    ps(f"Set-Clipboard -Path '{tmp}'"); check('files are named as such', f.http('/clip') == b'f', f.http('/clip')); ps('[Windows.Forms.Clipboard]::Clear()'); check('nothing is nothing', f.http('/clip') == b'n', f.http('/clip'))
    n = subprocess.Popen(['notepad.exe']); h = until(lambda: U.FindWindowW('Notepad', None)); time.sleep(1.5); U.SetForegroundWindow(h); time.sleep(.5); f.http('/clip?k=t&paste=1', 'typed by nobody, ğüş'.encode()); time.sleep(1); e = U.FindWindowExW(h, None, 'Edit', None) or U.FindWindowExW(U.FindWindowExW(h, None, 'NotepadTextBox', None) or h, None, 'RichEditD2DPT', None); b = ctypes.create_unicode_buffer(500); U.SendMessageW(e, 13, 500, b); check('it is pasted where the caret is', b.value.strip() == 'typed by nobody, ğüş', (e, b.value)); n.kill()

def shot(name):
    from PIL import ImageGrab
    ImageGrab.grab().save(os.path.join(out, name + '.png'))
def tray(f):
    """The menu beside the clock, in two languages: the one that a phone has just chosen counts there too."""
    h = until(lambda: U.FindWindowW('CookimoteHost', None)); check('the window that hears of clicks beside the clock is there', h); words = {}; mine = pid_of()
    for l in ('en', 'de', 'tr'):
        f.say({'t': 'lang', 'v': l}); time.sleep(.6); U.SetCursorPos(300, 420); U.PostMessageW(ctypes.c_void_p(h), 0x8001, 0, 0x7b); m = until(lambda: next((x for x in tops('#32768') if owner(x) == mine), 0), 4); check(f'its menu opens ({l})', m)
        if m:
            time.sleep(.4); shot(f'tray-{l}'); menu = U.SendMessageW(ctypes.c_void_p(m), 0x1e1, 0, 0); U.GetMenuItemCount.argtypes = [ctypes.c_void_p]; U.GetMenuStringW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint]; b = ctypes.create_unicode_buffer(200); words[l] = [(U.GetMenuStringW(menu, i, b, 200, 0x400), b.value)[1] for i in range(U.GetMenuItemCount(menu))]
            U.PostMessageW(ctypes.c_void_p(m), 0x100, 0x1b, 0); until(lambda: not any(owner(x) == mine for x in tops('#32768')), 3)
    w = {l: json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'web', 'lang', l + '.json'), encoding='utf-8'))['tray'] for l in words}; print('     ', words); check('  … in the language that the phone chose, with the way to the log', len(words) == 3 and all([w[l][k] for k in ('open', 'copy', 'log')] == words[l][:3] and w[l]['quit'] == words[l][-1] for l in words), words); f.say({'t': 'lang', 'v': 'en'}); time.sleep(.4)
def tops(kind):
    """All windows of that kind, visible ones only."""
    l = []; F = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p); b = ctypes.create_unicode_buffer(100)
    U.EnumWindows(F(lambda h, _: (U.GetClassNameW(ctypes.c_void_p(h), b, 100), l.append(h) if b.value == kind and U.IsWindowVisible(ctypes.c_void_p(h)) else 0) and True), None); return l
def owner(h): n = ctypes.c_ulong(); U.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(n)); return n.value
def pid_of(): return owner(U.FindWindowW('CookimoteHost', None))
def admin(f):
    """The program as it runs for most people, without the rights of an administrator, and a window that has them."""
    note = subprocess.Popen(['notepad.exe']); h = until(lambda: next((x for x in tops('Notepad')), 0)); time.sleep(1); f.say({'t': 'wins'}); l = (until(lambda: f.last('wins')) or {}).get('l', []); a = next((x for x in l if x['app'].lower().startswith('notepad')), {}); check('a window of an administrator is marked in the list', a.get('admin') is True, l)
    r = (ctypes.c_long * 4)(); U.GetWindowRect(ctypes.c_void_p(h), r); U.SetForegroundWindow(ctypes.c_void_p(h)); time.sleep(.5); U.SetCursorPos((r[0] + r[2]) // 2, (r[1] + r[3]) // 2); n = len(f.heard); f.say('tnobody'); time.sleep(1); f.say('cl'); check('typing and clicking there: the phone hears that Windows does not let it', until(lambda: any(m.get('t') == 'barred' for m in f.heard[n:]), 3), [m.get('t') for m in f.heard[n:]]); shot('admin'); note.kill(); time.sleep(.5)
    f.say({'t': 'wins'}); time.sleep(.6); n = len(f.heard); U.SetCursorPos(10, 300); f.say('m0,1'); f.say('cl'); time.sleep(.5); check('  … and nothing of it elsewhere', not any(m.get('t') == 'barred' for m in f.heard[n:]))
def crash(f):
    """Something inside breaks. What stays of it is a line in the log, without a word about anybody."""
    K = ctypes.windll.kernel32; K.OpenProcess.restype = ctypes.c_void_p; h = K.OpenProcess(0x1fffff, False, pid_of()); K.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]; K.CreateRemoteThread.restype = ctypes.c_void_p
    t = K.CreateRemoteThread(h, None, 0, 0x10, None, 0, None); check('a fault was put into it', t); gone = K.WaitForSingleObject(ctypes.c_void_p(h), 20000) == 0; check('  … it ended', gone); log = open(os.path.join(os.environ['APPDATA'], 'Cookimote', 'cookimote.log'), encoding='utf-8').read(); l = [x for x in log.split('\n') if ' crash ' in x]; print('     ', l); check('  … and the log says where', len(l) == 1 and '0xc0000005' in l[0].lower(), log[-600:])

ALL = dict(clip=clip, tray=tray)
if __name__ == '__main__':
    sys.modules['pc'] = sys.modules['__main__']; import players; ALL.update(desk=players.desk, unknown=players.unknown, web=players.web, edge=players.edge, firefox=players.firefox, **{n: (lambda f, n=n: players.run(f, n)) for n in players.PLAYERS})
    p, f = start()
    try:
        for n, part in ALL.items():
            if n in (only or ('clip', 'tray', 'desk', 'unknown')): print(f'-- {n}', flush=True); part(f)
        if 'crash' in only or not only: print('-- crash', flush=True); crash(f)
        if 'admin' in only or not only: p.kill(); time.sleep(1); print('-- admin', flush=True); p, f = start(True); admin(f)
    finally: p.kill(); subprocess.run(['taskkill', '/f', '/im', os.path.basename(exe)], capture_output=True)
    print(f'{bad} failed'); sys.exit(1 if bad else 0)
