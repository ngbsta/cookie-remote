"""From a version that is out already to this one, on a real Windows and with the real parts on the internet: whoever is paired stays paired and scans nothing. And back again.
updating.py <Cookimote.exe> <folder for pictures> <older version> [Cookimote-Setup.exe]
The older version is the file people have, from the releases. One phone comes from the page on the internet, one by the address at home, and both stay open the whole time. With a setup both are installed, otherwise
the exe is replaced. Needs what remote.py needs."""
import io, subprocess, sys, winreg, zipfile, urllib.request
from remote import *
version = sys.argv[3]; setup = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else ''; SITE = f'https://github.com/ngbsta/cookimote/releases/download/v{version}/'; FAVS = [{'name': 'Müzik 音楽', 'icon': '', 'url': 'example.org'}]
place = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Cookimote') if setup else 'C:\\portable'; here = os.path.join(place, 'Cookimote.exe'); d = os.path.join(os.environ['APPDATA'], 'Cookimote'); settings = os.path.join(d, 'settings.json'); IN = "!!document.getElementById('app') && app.classList.contains('on')"
def kept(): return json.load(open(settings, encoding='utf-8'))
def runs(): return [int(x.split('","')[1]) for x in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Cookimote.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.split('\n') if x.lower().startswith('"cookimote.exe"')]
def stop(): subprocess.run(['taskkill', '/F', '/IM', 'Cookimote.exe'], capture_output=True); until(lambda: not runs(), 10); time.sleep(1)
def silent(exe, more=()): return subprocess.run([exe, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/LANG=en', *more]).returncode
def row():
    """What the right-click menu says for files, if it has something from this program."""
    try: return winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Classes\*\shell\Cookimote'), 'MUIVerb')[0]
    except OSError: return None
def put(new):
    """This version or the older one, in the place of whatever is there. As people do it: while that one runs."""
    if setup: check(f'the setup of {"this version" if new else version} installs it', silent(setup if new else older, () if new else ('/TASKS=autostart',)) == 0 and os.path.exists(here))
    else: stop(); os.makedirs(place, exist_ok=True); open(here, 'wb').write(open(exe, 'rb').read() if new else older)
    if not runs(): subprocess.Popen([here])
    until(lambda: 'Connected' in text() or 'Waiting' in text() or 'Connect your phone' in text(), 40)
def listed(): return subprocess.run(['powershell', '-NoProfile', '-Command', "Get-ChildItem HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall | Get-ItemProperty | ? DisplayName -like 'Cookimote*' | % { $_.DisplayVersion }"], capture_output=True, text=True).stdout.split()
def back(q, name, what):
    """The page was open all the time. It finds the PC again, and has the screens of the version that is there now."""
    t0 = time.time(); ok = q.until(f"{IN} && live && info.ver === '{what}'", 90); check(f'{name}: in again by itself, with the screens of {what}', ok, q.text()[:300]); print('      after', round(time.time() - t0, 1), 's, by', q.g.url.split('#')[0], flush=True); return ok
if __name__ == '__main__':
    from playwright.sync_api import sync_playwright
    get = lambda n: urllib.request.urlopen(SITE + n, timeout=120).read(); this = open(os.path.join(ROOT := os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'Cargo.toml'), encoding='utf-8').read().split('version = "')[1].split('"')[0]
    if setup: older = os.path.abspath('older.exe'); open(older, 'wb').write(get('Cookimote-Setup.exe'))
    else: older = next(z.read(n) for z in [zipfile.ZipFile(io.BytesIO(get('Cookimote.zip')))] for n in z.namelist() if n.endswith('Cookimote.exe'))
    os.makedirs(d, exist_ok=True); json.dump({'key': 'abcdefghijkmnpqrstuvwxyz23', 'lang': 'en', 'skin': 'oven', 'favs': FAVS, 'paired': True, 'tray_note': True}, open(settings, 'w', encoding='utf-8'))
    try:
        put(False)
        with sync_playwright() as pw:
            # by the address at home, with the link that people copy
            press('Copy link'); u = subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-Clipboard'], capture_output=True, text=True).stdout.strip(); h = Phone(pw); h.g.goto(u); check(f'{version}: a phone at home', h.until(IN, 25), (u[:40], h.text()[:300])); h.g.wait_for_timeout(1500); h.ev('closeSheet()')
            # from the page on the internet
            press('Remote access'); until(lambda: 'Ready.' in text(), 25)
            if 'New device' not in text(): press('Remote access', None)
            press('New device'); v = until(code, 15); f = Phone(pw); f.g.goto(v); n = f.until("(document.querySelector('.n') || {}).textContent", 25); until(lambda: n and n in text(), 15); press('Allow'); ok = f.until(IN, 40); check(f'{version}: a phone from the page on the internet', ok, f.text()[:300]); shot('1-older'); f.g.wait_for_timeout(2500); f.ev('closeSheet()')
            was = kept(); names = sorted(x['name'] for x in was['devices']); print('      ', names, flush=True); check('two phones are on the list', len(names) >= 2, names)
            # this version
            put(True); shot('2-this'); back(f, 'the phone from the internet', this); back(h, 'the phone at home', this); check('the right-click menu has its row' if setup else 'without a setup nobody has a row in the right-click menu', row() == ('Send with Cookimote' if setup else None), row()); check('nobody was asked anything', 'Allow' not in text() and '#i=' not in f.g.url, text()[:300])
            # After a break the page tries the addresses of the PC in turn. If it finds it by another one than its own it stays as it is, the page of the older version, until somebody opens it anew.
            if not h.ev("typeof goes === 'function'"): print('      still the page of the older version: opened anew', flush=True); h.g.reload(); h.until(IN, 25)
            check('  … and the one from the address at home goes to the page that works everywhere', until(lambda: h.g.wait_for_timeout(100) or h.g.url.startswith('https://'), 60), h.g.url); check('  … where it is in', h.until(f"{IN} && live && info.road !== 'home'", 40), h.text()[:300]); shot('3-both'); h.g.wait_for_timeout(1500)
            now = kept(); check('the same phones, no more and no fewer', sorted(x['name'] for x in now['devices']) == names, [x['name'] for x in now['devices']]); check('language, theme and favourites as before', all(now[k] == was[k] for k in ('lang', 'skin', 'favs')), {k: now.get(k) for k in ('lang', 'skin', 'favs')})
            check('one copy runs', len(runs()) == 1, runs())
            if setup: check('one line in the list of apps, of this version', listed() == [this], listed())
            # and back
            put(False); shot('4-back'); back(f, 'back to the older one, the phone from the internet', version); back(h, 'back to the older one, the other phone', version); check('  … and the older one shows nothing strange', 'Remote access' in text(), text()[:400])
            if not setup: put(True); back(f, 'this version once more, the phone from the internet', this); back(h, 'this version once more, the other phone', this); check('  … still the same phones', sorted(x['name'] for x in kept()['devices']) == names, [x['name'] for x in kept()['devices']])
            f.b.close(); h.b.close()
    finally:
        stop(); f = os.path.join(d, 'cookimote.log'); print('--- the log'); print(open(f, encoding='utf-8').read()[-6000:] if os.path.exists(f) else 'there is none', flush=True)
    import remote; print(f'{remote.bad} failed'); sys.exit(1 if remote.bad else 0)
