"""Remote access as somebody uses it, with the real parts on the internet: remote.py <Cookimote.exe> <folder for pictures> [here | far | phone <address>]
The switch, the code and the question are pressed in the window itself, the code is read off a picture of the window as a camera does, and the phone is Chromium with the size of one.
`here`: the phone is a browser on this same PC. `far`: it is somewhere else, where this runs as `phone`, and gets the address through a file. Needs Pillow, zxing-cpp and Playwright."""
import ctypes, json, os, subprocess, sys, time
from PIL import ImageGrab
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); exe, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); how = (sys.argv + ['here'])[3]; os.makedirs(out, exist_ok=True); U = ctypes.windll.user32 if os.name == 'nt' else None; bad = 0
def check(name, ok, info=''):
    global bad; print('ok   ' if ok else 'FAIL ', name, '' if ok else str(info)[:700], flush=True); bad += not ok; return ok
def until(f, sec=10):
    e = time.time() + sec
    while time.time() < e:
        r = f()
        if r: return r
        time.sleep(.2)
UIA = "Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes; $h = (Get-Process cookimote | ? MainWindowHandle -ne 0 | Select -First 1).MainWindowHandle; $e = [Windows.Automation.AutomationElement]::FromHandle($h); $l = $e.FindAll('Descendants', [Windows.Automation.Condition]::TrueCondition); $l | % { $r = $_.Current.BoundingRectangle; if ($r.Width -gt 0 -and $r.Width -lt 4000) { $_.Current.ControlType.ProgrammaticName + '|' + $_.Current.Name + '|' + [int]$r.X + '|' + [int]$r.Y + '|' + [int]$r.Width + '|' + [int]$r.Height } }"
def things():
    """What stands in the window, as screen readers see it."""
    r = subprocess.run(['powershell', '-NoProfile', '-Command', UIA], capture_output=True, text=True, timeout=60, encoding='utf-8', errors='replace'); l = [x.strip().split('|') for x in r.stdout.split('\n') if x.count('|') == 5]; return [(k.split('.')[-1], n, *map(int, v)) for k, n, *v in l]
def press(name, kind='Button', sec=15):
    t = until(lambda: next((t for t in things() if t[1] == name and (not kind or t[0] == kind)), None), sec)
    if not check(f'"{name}" is in the window', t, [x[:2] for x in things()][:60]): return False
    U.SetCursorPos(t[2] + t[4] // 2, t[3] + t[5] // 2); time.sleep(.15); U.mouse_event(2, 0, 0, 0, 0); time.sleep(.05); U.mouse_event(4, 0, 0, 0, 0); time.sleep(.6); return True
def text(): return '\n'.join(t[1] for t in things())
def shot(n): ImageGrab.grab().save(os.path.join(out, n + '.png'))
def code():
    """What a camera reads off the window."""
    import zxingcpp
    m = ImageGrab.grab(); r = zxingcpp.read_barcodes(m.resize((m.width * 2, m.height * 2))); return next((b.text for b in r if '#i=' in b.text), None)
def start():
    d = os.path.join(os.environ['APPDATA'], 'Cookimote'); os.makedirs(d, exist_ok=True); f = os.path.join(d, 'settings.json')
    json.dump({'key': 'abcdefghijkmnpqrstuvwxyz23', 'lang': 'en', 'skin': 'milk', 'favs': [], 'paired': True, 'tray_note': True}, open(f, 'w')); p = subprocess.Popen([exe]); time.sleep(5); return p, f
class Phone:
    def __init__(s, pw):
        s.b = pw.chromium.launch(args=['--disable-features=LocalNetworkAccessChecks']); s.c = s.b.new_context(viewport=dict(width=375, height=812), device_scale_factor=2, is_mobile=True, has_touch=True, locale='en-GB', user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1'); s.g = s.c.new_page(); s.errors = []; s.g.on('pageerror', lambda e: s.errors.append(str(e)))
    def ev(s, js): return s.g.evaluate(js)
    def text(s): return s.ev('document.body.innerText')
    def until(s, js, sec=20):
        def f():
            try: return s.ev(js)
            except Exception: return False
        e = time.time() + sec
        while time.time() < e:
            r = f()
            if r: return r
            s.g.wait_for_timeout(50)
def use(p, away=False):
    """Everything a phone does, once it is in. `away`: the PC is not this one."""
    print('      road', p.ev('info.road'), 'there and back', p.until("$('ms').textContent"), flush=True); p.g.screenshot(path=os.path.join(out, 'phone-in.png'))
    p.g.wait_for_timeout(600); p.ev('closeSheet()'); p.g.wait_for_timeout(600)
    def at(): q = (ctypes.c_long * 2)(); U.GetCursorPos(ctypes.byref(q)); return q[0]
    if not away: U.SetCursorPos(200, 200)
    p.ev("for (let i = 0; i < 20; i++) send('m8,0'); 0"); p.g.wait_for_timeout(500); check('the pointer moves', away or at() > 260, away or at())
    p.ev("store.set('hints', 9); store.set('add', 3); window.N = 0; const f = on.frame; on.frame = b => { N++; f(b); }; go('scr')"); check('the live screen comes', p.until('N > 0', 15)); p.g.wait_for_timeout(2500); p.g.screenshot(path=os.path.join(out, 'phone-screen.png')); print('      pictures', p.ev('N'), flush=True)
    r = p.ev("way.put(new File([new Uint8Array(3e6).map((_, i) => i * 7)], 'from afar.bin'), 'from afar.bin', () => {}).then(n => n, e => 'failed ' + JSON.stringify(e))"); f = os.path.join(os.environ.get('USERPROFILE', ''), 'Downloads', 'Cookimote', 'from afar.bin'); check('a file arrives, whole', r == 'from afar.bin' and (away or (os.path.getsize(f) == 3_000_000 and open(f, 'rb').read() == bytes((i * 7) & 255 for i in range(3_000_000)))), r)
    check('text goes to the clipboard of the PC', p.ev("way.post('/clip?k=t', 'from afar 🍪').then(() => 1, e => JSON.stringify(e))") == 1); check('  … and comes back', bytes(p.ev("way.get('/clip').then(b => [...new Uint8Array(b)])")).decode() == 'tfrom afar 🍪'); p.ev("go('pad')"); check('no page errors', not p.errors, p.errors)
if __name__ == '__main__' and how == 'phone':
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        q = Phone(pw); q.g.goto(sys.argv[4]); n = q.until("(document.querySelector('.n') || {}).textContent", 40); check('the phone shows a number', n, q.text()); q.g.screenshot(path=os.path.join(out, 'phone-number.png')); ok = q.until("!!document.getElementById('app') && app.classList.contains('on')", 90); q.g.screenshot(path=os.path.join(out, 'phone-end.png')); print('      ', q.text()[:500].replace('\n', ' | '), flush=True)
        if check('it is in, or says why not', ok or 'no direct connection' in q.text(), q.text()[:300]) and ok: use(q, True)
    sys.exit(1 if bad else 0)
if __name__ == '__main__':
    p, settings = start()
    try:
        shot('1-window'); check('the row is there, and off', 'Remote access' in text(), text()[:600]); net = lambda: [l for l in subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout.split('\n') if l.split() and l.split()[-1] == str(p.pid) and 'LISTENING' not in l and '127.0.0.1' not in l and 'TCP' in l]; check('  … and nothing goes out', not net(), net())
        press('Remote access'); ok = until(lambda: 'Ready.' in text(), 25); shot('2-on'); check('switched on: the line to the introduction service stands', ok, text()[:900]); print('      ', net(), flush=True)
        if 'New device' not in text(): press('Remote access', None)
        press('New device'); u = until(code, 15); shot('3-code'); check('the code can be read off the window', u, text()[:500])
        kept = json.load(open(settings)); check('the keys in the settings are locked by Windows', 'remote' in kept and not any(isinstance(v, str) and len(v) in (64, 194, 43) and v.isalnum() for v in kept['remote'].values()), {k: str(v)[:24] for k, v in kept['remote'].items()})
        if u and how == 'far':
            open(os.path.join(out, 'address.txt'), 'w').write(u); print('ADDRESS WRITTEN', flush=True); n = until(lambda: 'Let ' in text() and text(), 280); shot('4-asks'); check('somebody comes from afar', n, text()[:500])
            if n: press('Allow'); ok = until(lambda: 'connected' in text().lower() or 'iPhone' in text(), 30); time.sleep(8); shot('5-in'); print('      window:', text()[:700].replace('\n', ' | '), flush=True); time.sleep(45); shot('6-later'); log = os.path.join(os.environ['APPDATA'], 'Cookimote', 'settings.json'); print('      events', json.dumps(json.load(open(log)).get('log', []))[:1500])
        elif u:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                q = Phone(pw); t0 = time.time(); q.g.goto(u); n = q.until("(document.querySelector('.n') || {}).textContent", 25); check('the phone shows a number', n, q.text()); print('      after', round(time.time() - t0, 1), 's', flush=True); ok = until(lambda: n and n in text(), 15); shot('4-asks'); q.g.screenshot(path=os.path.join(out, 'phone-number.png')); check('  … and the window asks, with the same one', ok, text()[:600])
                press('Allow'); t0 = time.time(); ok = q.until("!!document.getElementById('app') && app.classList.contains('on')", 25); check('it is in', ok, q.text()[:300]); print('      after', round(time.time() - t0, 2), 's', flush=True); shot('5-in')
                if ok:
                    use(q); t0 = time.time(); q.g.reload(); check('opened again it is in at once', q.until("!!document.getElementById('app') && app.classList.contains('on')", 25)); print('      after', round(time.time() - t0, 2), 's', flush=True)
                    press('Remote access') if [t for t in things() if t[0] == 'Button' and t[1] == 'Remote access'] else None; check('switched off: the phone hears it', q.until("document.body.innerText.includes('Remote access is switched off')", 12), q.text()[:300]); shot('6-off'); q.g.screenshot(path=os.path.join(out, 'phone-off.png')); time.sleep(3); check('  … and nothing goes out any more', not net(), net())
                q.b.close()
    finally:
        p.kill(); f = os.path.join(os.path.dirname(settings), 'cookimote.log'); print('--- the log'); print(open(f, encoding='utf-8').read()[-5000:] if os.path.exists(f) else 'there is none', flush=True)
    print(f'{bad} failed'); sys.exit(1 if bad else 0)
