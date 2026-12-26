"""From the pre-release that is online to this build, on a real Windows and with the real parts on the internet, once: renew.py <Cookimote-Setup.exe> <pictures>. One phone in a browser, one icon."""
import os, sys, urllib.request, subprocess, time, json
sys.path.insert(0, os.path.join(os.getcwd(), 'tests', 'windows'))
from remote import *
here = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Cookimote', 'Cookimote.exe'); d = os.path.join(os.environ['APPDATA'], 'Cookimote'); settings = os.path.join(d, 'settings.json'); IN = "!!document.getElementById('app') && app.classList.contains('on') && typeof live !== 'undefined' && live"
def kept(): return json.load(open(settings, encoding='utf-8'))
def runs(): return [x for x in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Cookimote.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.split('\n') if x.lower().startswith('"cookimote.exe"')]
def silent(e, *more): return subprocess.run([e, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/LANG=en', *more]).returncode
from playwright.sync_api import sync_playwright
older = os.path.abspath('older.exe'); open(older, 'wb').write(urllib.request.urlopen('https://github.com/ngbsta/cookimote/releases/download/v3.2.0/Cookimote-Setup.exe', timeout=180).read()); import hashlib; print('      the pre-release', os.path.getsize(older), hashlib.sha256(open(older, 'rb').read()).hexdigest()[:16], 'this one', os.path.getsize(exe), flush=True)
os.makedirs(d, exist_ok=True); json.dump({'key': 'abcdefghijkmnpqrstuvwxyz23', 'lang': 'en', 'skin': 'plain', 'favs': [], 'paired': True, 'tray_note': True}, open(settings, 'w', encoding='utf-8'))
try:
    check('the pre-release is installed', silent(older, '/TASKS=autostart') == 0 and os.path.exists(here))
    if not runs(): subprocess.Popen([here])
    u = until(code, 60); shot('1-older'); check('its window shows a code', u, text()[:300])
    with sync_playwright() as pw:
        f = Phone(pw); f.g.goto(u); n = f.until("(document.querySelector('.n, #lostn b') || {}).textContent", 30); press('Allow') if n else None; check('a phone is in', f.until(IN, 40), f.text()[:300]); f.g.wait_for_timeout(2500); f.ev('closeSheet()'); check('  … with a link for an icon', f.until("location.hash.startsWith('#m=')", 20)); link = f.g.url
        k = Phone(pw); k.c.add_init_script("Object.defineProperty(navigator, 'standalone', { get: () => true })"); k.g.goto(link); check('  … and the icon is in', k.until(IN, 40), k.text()[:300]); k.g.wait_for_timeout(1500); b = f.ev('info.build'); print('      build', b, flush=True); check('  … the old screen', not f.ev("!!document.getElementById('losto')"))
        was = kept(); names = sorted(x['name'] for x in was['devices'])
        check('this one is installed over it, while it runs', silent(exe) == 0); time.sleep(3); started = bool(runs()); print('      running after the setup:', started, flush=True); started or subprocess.Popen([here]); until(runs, 30); NEW = f"{IN} && info.build !== {json.dumps(b)}"; t0 = time.time()
        for q, w in ((f, 'the phone'), (k, 'the icon')): check(f'{w}: in again by itself, with the new screens', q.until(NEW, 90) and q.ev("!!document.getElementById('losto')"), q.text()[:300]); print('      after', round(time.time() - t0, 1), 's', q.ev('info.build'), flush=True)
        shot('2-this'); check('nobody was asked', 'Allow' not in text(), text()[:300]); check('the same phones', sorted(x['name'] for x in kept()['devices']) == names, [x['name'] for x in kept()['devices']]); check('one copy runs', len(runs()) == 1, runs())
        for q, w, a in ((f, 'the phone', 'https://cookimote.github.io/'), (k, 'the icon', link)): q.g.goto('about:blank'); q.g.goto(a); check(f'{w}: closed and opened again, in', q.until(NEW, 40), q.text()[:300])
        # what is new already works with the little page as it is online
        k.g.wait_for_timeout(1200); k.ev("closeSheet(); $('p-key').click(); document.querySelector('[data-go=conn]').click(); 0"); k.g.wait_for_timeout(400); k.g.screenshot(path=os.path.join(out, 'phone-menu.png')); k.ev("document.querySelector('[data-go=cut]').click(); 0"); check('disconnected', k.until("$('lostt').textContent === 'Session ended'", 8), k.text()[:200]); k.g.screenshot(path=os.path.join(out, 'phone-ended.png')); k.g.wait_for_timeout(4000); check('  … it stays so', not k.ev('live')); k.ev("document.querySelector('#losto [data-do=again]').click(); 0"); check('  … and connected again', k.until(NEW, 30), k.text()[:200])
        check('no page errors', not f.errors and not k.errors, (f.errors[:3], k.errors[:3])); f.b.close(); k.b.close()
finally:
    g = os.path.join(d, 'cookimote.log'); print('--- the log'); print(open(g, encoding='utf-8').read()[-4000:] if os.path.exists(g) else 'there is none', flush=True)
import remote; print(f'{remote.bad} failed'); sys.exit(1 if remote.bad else 0)
