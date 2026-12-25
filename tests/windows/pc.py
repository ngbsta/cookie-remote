"""What only a real Windows can show, seen from a phone: pc.py <Cookimote.exe> <folder for pictures> [clip desk unknown web vlc …]
Without names it does the first three. Needs Pillow, and ffmpeg for the others. Each part is a function of its own; the players are in players.py and are installed when their turn comes."""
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
def start():
    d = os.path.join(os.environ['APPDATA'], 'Cookimote'); os.makedirs(d, exist_ok=True); key = 'abcdefghijkmnpqrstuvwxyz23'
    json.dump({'key': key, 'lang': 'en', 'skin': 'milk', 'favs': [], 'paired': True, 'tray_note': True}, open(os.path.join(d, 'settings.json'), 'w')); p = subprocess.Popen([exe]); time.sleep(4)
    ports = [int(l.split()[1].rsplit(':', 1)[1]) for l in subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout.split('\n') if 'LISTENING' in l and l.split()[-1] == str(p.pid)]; return p, Phone(ports[0], key)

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

ALL = dict(clip=clip)
if __name__ == '__main__':
    sys.modules['pc'] = sys.modules['__main__']; import players; ALL.update(desk=players.desk, unknown=players.unknown, web=players.web, **{n: (lambda f, n=n: players.run(f, n)) for n in players.PLAYERS})
    p, f = start()
    try:
        for n, part in ALL.items():
            if n in (only or ('clip', 'desk', 'unknown')): print(f'-- {n}', flush=True); part(f)
    finally: p.kill()
    print(f'{bad} failed'); sys.exit(1 if bad else 0)
