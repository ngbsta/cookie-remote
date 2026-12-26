"""One code for home and away as somebody uses it, with the real parts on the internet: remote.py <Cookimote.exe> <folder for pictures> [here | far | phone <address>]
The question is answered in the window itself, the code is read off a picture of the window as a camera does, and the phone is Chromium with the size of one.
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
        q = Phone(pw); q.g.goto(sys.argv[4]); n = q.until("(document.querySelector('.n, #lostn b') || {}).textContent", 40); check('the phone shows a number', n, q.text()); q.g.screenshot(path=os.path.join(out, 'phone-number.png')); ok = q.until("!!document.getElementById('app') && app.classList.contains('on')", 90); q.g.screenshot(path=os.path.join(out, 'phone-end.png')); print('      ', q.text()[:500].replace('\n', ' | '), flush=True)
        if check('it is in, or says why not', ok or 'no direct connection' in q.text(), q.text()[:300]) and ok: use(q, True)
    sys.exit(1 if bad else 0)
if __name__ == '__main__':
    p, settings = start()
    try:
        net = lambda: [l for l in subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout.split('\n') if l.split() and l.split()[-1] == str(p.pid) and '127.0.0.1' not in l]
        u = until(code, 30); shot('1-window'); check('the window shows one code, and it leads to the page that works everywhere', u, text()[:600]); check('nothing speaks of remote access any more', 'Remote access' not in text()); print('      ', net(), flush=True)
        check('no port is open to the internet', all(x.split()[0] == 'TCP' or '5353' in x for x in net()), net())
        kept = json.load(open(settings)); check('the keys in the settings are locked by Windows', 'remote' in kept and not any(isinstance(v, str) and len(v) in (64, 194, 43) and v.isalnum() for v in kept['remote'].values()), {k: str(v)[:24] for k, v in kept['remote'].items()})
        if u and how == 'far':
            open(os.path.join(out, 'address.txt'), 'w').write(u); print('ADDRESS WRITTEN', flush=True); n = until(lambda: 'Let ' in text() and text(), 280); shot('4-asks'); check('somebody comes from afar', n, text()[:500])
            if n: press('Allow'); ok = until(lambda: 'connected' in text().lower() or 'iPhone' in text(), 30); time.sleep(8); shot('5-in'); print('      window:', text()[:700].replace('\n', ' | '), flush=True); time.sleep(45); shot('6-later'); log = os.path.join(os.environ['APPDATA'], 'Cookimote', 'settings.json'); print('      events', json.dumps(json.load(open(log)).get('log', []))[:1500])
        elif u:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                IN = "!!document.getElementById('app') && app.classList.contains('on')"; q = Phone(pw); t0 = time.time(); q.g.goto(u)
                # A home is a network behind a router, reached by a real network card. The machines at GitHub only have pretend ones, so there the window has to ask. (The lab builds it once without that rule.)
                if ' trusted' in open(os.path.join(os.path.dirname(settings), 'cookimote.log'), encoding='utf-8').read(): ok = q.until(IN, 25); check('on this same network: in, without a question', ok and 'Allow' not in text(), q.text()[:300])
                else:
                    n = q.until("(document.querySelector('.n, #lostn b') || {}).textContent", 25); same = until(lambda: n and n in text(), 15); shot('4-asks'); q.g.screenshot(path=os.path.join(out, 'phone-number.png')); check('no network that counts as a home: the window asks, and both show the same number', same, (n, q.text()[:200], text()[:400])); press('Allow'); t0 = time.time(); ok = q.until(IN, 25); check('allowed: it is in', ok, q.text()[:300])
                print('      after', round(time.time() - t0, 2), 's', flush=True); shot('5-in')
                if ok:
                    use(q); t0 = time.time(); q.g.reload(); check('opened again it is in at once', q.until(IN, 25)); print('      after', round(time.time() - t0, 2), 's', flush=True)
                    check('its address carries an invitation for an icon', q.until("location.hash.startsWith('#m=')", 12), q.g.url[:80])
                    q.ev("ask({ t: 'remove', id: info.me.id })"); check('taken off the list: out at once', q.until("document.body.innerText.includes('Pairing removed')", 12), q.text()[:300]); shot('6-off'); q.g.screenshot(path=os.path.join(out, 'phone-off.png'))
                q.b.close()
    finally:
        p.kill(); f = os.path.join(os.path.dirname(settings), 'cookimote.log'); print('--- the log'); print(open(f, encoding='utf-8').read()[-5000:] if os.path.exists(f) else 'there is none', flush=True)
    print(f'{bad} failed'); sys.exit(1 if bad else 0)
