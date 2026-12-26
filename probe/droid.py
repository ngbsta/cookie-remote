"""How a page gives files to an Android phone: droid.py PICTURES. The emulator runs, serve.py too."""
import json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests')); from client import Ws
APP = os.environ.get('BROWSER', 'com.android.chrome'); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def adb(*a, raw=False, t=60):
    try: r = subprocess.run(['adb', *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: return b'' if raw else 'hung'
    return r.stdout if raw else (r.stdout + r.stderr).decode(errors='replace').strip()
sh = lambda *a, **k: adb('shell', *a, **k)
def shot(n): open(f'{OUT}/{n}.png', 'wb').write(adb('exec-out', 'screencap', '-p', raw=True))
def nodes():
    sh('uiautomator', 'dump', '--windows', '/sdcard/w.xml'); x = sh('cat', '/sdcard/w.xml'); o = []
    if '<node' not in x: sh('uiautomator', 'dump', '/sdcard/w.xml'); x = sh('cat', '/sdcard/w.xml')
    for m in re.finditer(r'<node [^>]*>', x): g = dict(re.findall(r'([\w-]+)="([^"]*)"', m[0])); b = list(map(int, re.findall(r'-?\d+', g.get('bounds', '')))) or [0] * 4; o.append((g.get('text', ''), g.get('content-desc', ''), g.get('class', ''), ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2), b, g.get('package', '')))
    return o
def words(): return ' | '.join(dict.fromkeys((t or d) for t, d, c, m, b, p in nodes() if (t or d)))[:900]
def press(*names, wait=6):
    e = time.time() + wait
    while time.time() < e:
        for t, d, c, m, b, p in nodes():
            if any(n.lower() in (t.lower(), d.lower()) for n in names) and b[2] > b[0]: sh('input', 'tap', str(m[0]), str(m[1])); return True
        time.sleep(.4)
    return False
ws = None; num = 0
def attach(part):
    global ws; adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote'); e = time.time() + 20
    while time.time() < e:
        try:
            for p in json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=4).read()):
                if p.get('type') == 'page' and part in p.get('url', ''): ws = Ws('127.0.0.1', 9222, path='/devtools/page/' + p['id'], auth=False); ws.s.settimeout(30); return True
        except Exception as x: pass
        time.sleep(.5)
def ev(js):
    global num; num += 1; ws.send(json.dumps({'id': num, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True, 'awaitPromise': True}}))
    while True:
        j = ws.json()
        if j.get('id') == num: return j.get('result', {}).get('result', {}).get('value', j.get('result', {}).get('exceptionDetails'))
def cdp(method, **k):
    global num; num += 1; ws.send(json.dumps({'id': num, 'method': method, 'params': k}))
    while True:
        j = ws.json()
        if j.get('id') == num: return j.get('result') or j.get('error')
def hit(label):
    """A real touch on something in the page. Newer browsers do not show what is in it to anybody else."""
    r = ev(f"(() => {{ const e = [...document.querySelectorAll('a,button')].find(e => e.textContent.trim() === {json.dumps(label)}); if (!e) return null; e.scrollIntoView({{ block: 'center' }}); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }})()")
    if not r: return False
    cdp('Input.synthesizeTapGesture', x=r[0], y=r[1]); return True
def files(): return sh('ls -la /sdcard/Download/')
def go(u, part): sh(f"am start -a android.intent.action.VIEW -d '{u}' {APP}"); time.sleep(6); press('Use without an account', 'Accept & continue', 'No thanks', 'Got it', wait=2); return attach(part)
def way(name, label, pause=5):
    a = files(); ok = hit(label); time.sleep(1.2); shot(f'{name}-{label}-1'); w1 = words(); time.sleep(pause); shot(f'{name}-{label}-2'); w2 = words(); print(f'== {name} {label} pressed {ok}\n   first: {w1}\n   later: {w2}\n   new files: {[l for l in files().splitlines() if l not in a]}', flush=True)
    for b in ('Download anyway', 'Keep', 'Allow', 'Download'):
        if b.lower() in [x.strip().lower() for x in w2.split('|')]: press(b, wait=2); time.sleep(4); shot(f'{name}-{label}-3-{b[:4]}'); print(f'   after {b}: {words()}\n   files: {[l for l in files().splitlines() if l not in a]}', flush=True); break
    try: print('   page there:', ev('document.title + " " + location.href'), flush=True)
    except Exception as x: print('   the page is gone:', repr(x)[:100], flush=True)
print(sh('getprop', 'ro.build.version.release'), sh(f'dumpsys package {APP} | grep versionName'), flush=True)
sh("echo 'chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=*' > /data/local/tmp/chrome-command-line"); sh('am', 'set-debug-app', '--persistent', APP); sh('settings', 'put', 'global', 'development_settings_enabled', '1'); sh('pm', 'grant', APP, 'android.permission.POST_NOTIFICATIONS')
print('opened', go('http://10.0.2.2:2702/app?n=Home', '10.0.2.2')); shot('0'); print(words())
for l in ('BL', 'K3'): way('home', l, 8 if l == 'K3' else 5)
# How much a page can hold: fetched in pieces of 1 MB, each one turned into a Blob, then handed over as one file.
def mem(): t = sh(f'dumpsys meminfo {APP}', t=90); m = re.search(r'TOTAL PSS:\s+(\d+)|TOTAL\s+(\d+)', t); a = sh("dumpsys meminfo | grep -iE 'chrome|brave' | head -12"); return (int(m[1] or m[2]) // 1024 if m else '?', re.sub(r'\s+', ' ', a)[:500], sh('cat /proc/meminfo | grep MemAvailable'), sh('df -h /data | tail -1'))
print('memory', mem())
for n in (300, 700, 1200, 2000):
    go('http://10.0.2.2:2702/app?n=Home', '10.0.2.2'); t = time.time(); a = files()
    print(n, 'MB held:', ev(f"(async () => {{ window.parts = []; try {{ for (let i = 0; i < {n}; i++) {{ const a = await (await fetch('/zero?n=1048576&i=' + i)).arrayBuffer(); parts.push(new Blob([a])); }} window.whole = new File(parts, 'big{n}.bin', {{ type: 'application/octet-stream' }}); parts = null; return whole.size; }} catch (e) {{ return String(e); }} }})()"), f'{time.time() - t:.0f} s', mem(), flush=True)
    t = time.time(); print('  read back at its end:', ev("(async () => { try { return new Uint8Array(await whole.slice(-4).arrayBuffer()).join(); } catch (e) { return String(e); } })()"), 'put:', ev("(() => { const a = document.createElement('a'); a.href = URL.createObjectURL(whole); a.download = whole.name; document.body.append(a); a.click(); return true; })()"))
    e = time.time() + 120
    while time.time() < e and not re.search(rf'\s{n * 1048576}\s.*big{n}\.bin\s*$', files(), re.M): time.sleep(2)
    print('  there after', f'{time.time() - t:.0f} s', [l for l in files().splitlines() if l not in a], words()[:300], mem(), flush=True); shot(f'big-{n}'); sh('rm -f /sdcard/Download/big*')
