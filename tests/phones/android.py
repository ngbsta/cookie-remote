"""A finger on an emulated Android device: Chrome, Google's own keyboard, turning, unfolding, the Back button and the home screen.
android.py PICTURES [--files]; the emulator runs already and adb reaches it. --files: only what the PC sends."""
import hashlib, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from serve import Pc, make
from client import Ws
from common import Check
APP = os.environ.get('BROWSER', 'com.android.chrome')      # or another one that is built on the same engine
OLD = '--old' in sys.argv; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); check = Check()
def adb(*a, raw=False, t=60):
    try: r = subprocess.run(['adb', *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: print('adb hung', a, flush=True); subprocess.run(['adb', 'reconnect', 'offline'], capture_output=True, timeout=20); r = subprocess.run(['adb', *a], capture_output=True, timeout=t)      # an emulator without a graphics card stands still now and then
    return r.stdout if raw else (r.stdout + r.stderr).decode(errors='replace').strip()
sh = lambda *a, **k: adb('shell', *a, **k)
def shot(n): open(f'{OUT}/{n}.png', 'wb').write(adb('exec-out', 'screencap', '-p', raw=True))
def until(f, s=10):
    e = time.time() + s
    while time.time() < e:
        try:
            r = f()
            if r: return r
        except Exception: pass
        time.sleep(.25)
def nodes():
    """Everything on the glass, the keyboard too: (text, name, class, middle, edges)."""
    said = sh('uiautomator', 'dump', *([] if OLD else ['--windows']), '/sdcard/w.xml'); x = sh('cat', '/sdcard/w.xml'); o = []
    if '<node' not in x: print('dump:', said[:300], x[:200], flush=True)
    if '<node' not in x: sh('uiautomator', 'dump', '/sdcard/w.xml'); x = sh('cat', '/sdcard/w.xml')
    for m in re.finditer(r'<node [^>]*>', x):
        g = dict(re.findall(r'([\w-]+)="([^"]*)"', m[0])); b = list(map(int, re.findall(r'-?\d+', g.get('bounds', '')))) or [0] * 4
        o.append((g.get('text', ''), g.get('content-desc', ''), g.get('class', ''), ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2), b, g.get('package', '')))
    return o
def press(*names, wait=8, among=None):
    """Presses the first thing that carries one of these names."""
    def f():
        l = among() if among else nodes()
        for n in names:
            for t, d, c, m, b, p in l:
                if n.lower() in (t.lower(), d.lower()) and b[2] > b[0]: return m
    m = until(f, wait)
    if m: tap(*m)
    return bool(m)
def tap(x, y): sh('input', 'tap', str(round(x)), str(round(y))); time.sleep(.35)
def swipe(*p, ms=300): sh('input', 'swipe', *[str(round(v)) for v in p], str(ms)); time.sleep(.3)
def path(points, ms=14):
    """One finger along many points, without lifting."""
    c = [f'input motionevent DOWN {round(points[0][0])} {round(points[0][1])}'] + [f'input motionevent MOVE {round(x)} {round(y)}' for x, y in points[1:]] + [f'input motionevent UP {round(points[-1][0])} {round(points[-1][1])}']
    sh(' && '.join(c)); time.sleep(.5)
class Page:
    """The page's own view of things, over Chrome's debugging port."""
    def __init__(s): s.ws = s.last = None; s.n = 0
    def attach(s):
        adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote')
        def f():
            for p in json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=4).read()):
                if p.get('type') == 'page' and '10.0.2.2' in p.get('url', ''): return p
        p = until(f, 20)
        if not p: return False
        s.ws = Ws('127.0.0.1', 9222, path='/devtools/page/' + p['id'], auth=False); s.ws.s.settimeout(40); return True
    def ev(s, js):
        try: return s.ask(js)
        except (EOFError, OSError): print('the line to the browser broke', flush=True); s.attach(); return s.ask(js)
    def ask(s, js):
        s.n += 1; s.ws.send(json.dumps({'id': s.n, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True, 'awaitPromise': True, 'includeCommandLineAPI': True}}))
        while True:
            j = s.ws.json()
            if j.get('id') == s.n: return j.get('result', {}).get('result', {}).get('value', j.get('result', {}).get('exceptionDetails'))
    def on(s, js, sec=10): return until(lambda: s.ev(js), sec)
    def origin(s):
        """Where the page begins on the glass, and how many pixels one of its own has."""
        d = s.ev('devicePixelRatio')
        if s.ev('!!document.fullscreenElement'): return 0, 0, d      # what the phone says of the page may be older than that
        w = until(lambda: next((n for n in nodes() if n[2] == 'android.webkit.WebView'), None), 3 if s.last == 0 else 10)
        if w: s.last = w
        if s.last: return s.last[4][0], s.last[4][1], d
        # Newer ones keep the page to themselves as long as nobody reads it out. So a touch that the page itself does not get to hear of tells where it is.
        s.last = 0
        s.ev("if (!window.ears) { ears = 1; for (const n of ['pointerdown', 'pointerup', 'touchstart', 'touchend', 'mousedown', 'mouseup', 'click']) addEventListener(n, e => { if (!window.probing) return; if (n === 'pointerdown') probed = [e.clientX, e.clientY]; e.stopImmediatePropagation(); e.preventDefault(); }, { capture: true, passive: false }); } probing = true; probed = null; 0")
        x, y = (int(v) // 2 for v in re.findall(r'(\d+)x(\d+)', sh('wm', 'size'))[-1]); p = None
        for _ in range(4):      # a slow emulator loses a touch now and then
            tap(x, y); p = until(lambda: s.ev('probed'), 3)
            if p: break
        time.sleep(.3); s.ev('probing = false; 0'); return (x - p[0] * d, y - p[1] * d, d) if p else (0, 0, d)
    def where(s, sel): return s.ev(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }})()")
    def at(s, sel, fx=.5, fy=.5): x, y, d = s.origin(); r = s.where(sel); return x + (r[0] + r[2] * fx) * d, y + (r[1] + r[3] * fy) * d
    def tap(s, sel): tap(*s.at(sel))
pc = Pc('10.0.2.2'); g = Page(); link = lambda: pc.ticket()
def open_url(u): return sh(f"am start -a android.intent.action.VIEW -d '{u}' {APP}")
def text(): return pc.get()['text']
def keys():
    """Where the keys of the keyboard on the glass are."""
    return {(d or t).lower(): m for t, d, c, m, b, p in nodes() if 'inputmethod' in p and (d or t)}
def gone(): return g.on("!app.classList.contains('sheet')", 6)
def edge():
    """Where on the glass the keyboard begins, or the strip the browser lays over it."""
    m = re.search(r'type=(?:ime|ITYPE_IME)[^\n]*?frame=\[\d+,(\d+)\]\[\d+,\d+\][^\n]*?visible=true', sh('dumpsys', 'window')); nodes()
    s = re.findall(r'resource-id="([^"]*accessory[^"]*)"[^>]*?bounds="\[-?\d+,(\d+)\]', sh('cat', '/sdcard/w.xml')); print('STRIP', s, flush=True); return min([int(m[1]) if m else 9999, *(int(t) + round(8 * g.ev('devicePixelRatio')) for _, t in s)])      # it begins with its shadow
def above(n):
    """The page's own keys stand on the keyboard, and nothing covers them."""
    shot(n); y, e = g.at('#type', .5, 1)[1], edge(); print('EDGE', n, round(y), e, g.ev("JSON.stringify([innerHeight, visualViewport.height, host.free(visualViewport.height), !!document.fullscreenElement, app.className])"), flush=True); check(f'{n}: the typing bar stands on the keyboard', (0 if g.ev('host.chrome') < 113 and not g.ev('S.corr') else e - 12) < y < e + 8, [y, e])      # Chrome 109 takes the keyboard off twice for a password, and hears a finger only above that: there it stands higher
def fits(n):
    """Nothing may stick out, and the picture shows it."""
    shot(n); bad = g.ev("[...document.querySelectorAll('button,h1,p,input')].filter(e => { const r = e.getBoundingClientRect(); return r.width && e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && !e.closest('.scroll,#sheetb') && (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1); }).map(e => e.id || e.textContent).join(', ')"); check(f'{n}: nothing sticks out', not bad, bad)

print(sh('getprop', 'ro.build.version.release'), sh(f'dumpsys package {APP} | grep versionName'), sh('dumpsys package com.google.android.inputmethod.latin | grep versionName'), sh('settings', 'get', 'secure', 'default_input_method'), flush=True)
sh("echo 'chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=*' > /data/local/tmp/chrome-command-line"); sh('am', 'set-debug-app', '--persistent', APP); sh('settings', 'put', 'global', 'development_settings_enabled', '1')
for a in ('window_animation_scale', 'transition_animation_scale'): sh('settings', 'put', 'global', a, '0')
sh('settings', 'put', 'secure', 'immersive_mode_confirmations', 'confirmed'); sh('pm', 'grant', APP, 'android.permission.POST_NOTIFICATIONS'); sh('settings', 'put', 'system', 'accelerometer_rotation', '0'); sh('settings', 'put', 'secure', 'show_ime_with_hard_keyboard', '1')
print(open_url(link()), flush=True); time.sleep(8); shot('0-first'); press('Use without an account', 'Accept & continue', 'No thanks', 'Got it', wait=5)
check('the page opens', g.attach()); check('connects', g.on("document.querySelector('#app.on') !== null", 15)); print(g.ev("JSON.stringify([innerWidth, innerHeight, devicePixelRatio, screen.width, screen.height, navigator.userAgent, isSecureContext, host.menu, host.kind, host.droid, 'vibrate' in navigator, typeof navigator.wakeLock])"), flush=True)
time.sleep(1.5); shot('1-name'); check('asked for a name, with one that fits', 'Android' in (g.ev("($('f1') || {}).value") or ''), g.ev("($('f1') || {}).value"))
g.tap('#ok'); g.on('!!document.fullscreenElement && innerHeight <= screen.height', 12); time.sleep(3); shot('2-hint'); check('it is as large as the glass, not larger', g.ev('innerHeight <= screen.height'), g.ev('[innerHeight, screen.height]')); check('the first touch gave the page the whole screen', g.ev('!!document.fullscreenElement')); print('INSETS', g.ev("JSON.stringify([innerWidth, innerHeight, getComputedStyle(document.documentElement).getPropertyValue('--st'), getComputedStyle(document.documentElement).getPropertyValue('--sb'), history.length, JSON.stringify(history.state)])"))
if g.ev("app.classList.contains('sheet')"): sh('input', 'keyevent', '4'); check('Back closes the sheet', gone() or [print('AGAIN Back'), sh('input', 'keyevent', '4')] and gone()); time.sleep(1.5); tap(*g.at('#pad')); time.sleep(3)
fits('3-pad')

# What the page hears of its whole screen, for when that does not come back.
EARS = '''(() => { if (window.heard) return; window.heard = []; const h = n => heard.push([Math.round(performance.now()), n, Math.min(screen.width, screen.height), innerHeight, document.fullscreenElement ? 'whole' : '', document.hidden ? 'hidden' : '', document.hasFocus() ? '' : 'no focus'].join(' ').trim());
    for (const n of ['fullscreenchange', 'fullscreenerror', 'visibilitychange', 'touchend']) document.addEventListener(n, () => h(n), true); for (const n of ['resize', 'focus', 'blur']) addEventListener(n, () => h(n), true); })()'''
g.ev(EARS)
N = [0]
def why(n):
    N[0] += 1; shot(f'f-why{N[0]}'); print('WHY', n, 'ears', g.ev('typeof window.heard'), 'page is', g.ev('Math.round(performance.now() / 1000)'), 's old, visits', g.ev('visits'), g.ev("[document.visibilityState, document.hasFocus(), innerWidth, innerHeight, screen.width, screen.height, visualViewport.height, app.className].join(' ')"), 'pad at', g.at('#pad'), 'origin', g.origin(), flush=True)
    print('   nodes', [(x[2], x[4]) for x in nodes() if 'WebView' in x[2]][:4], sh('dumpsys', 'window').split('mCurrentFocus')[-1][:120], flush=True)
    g.ev("window.all = []; for (const n of ['pointerdown', 'pointerup', 'pointercancel', 'touchstart', 'touchmove', 'touchend', 'touchcancel', 'mousedown', 'mouseup', 'click', 'contextmenu']) addEventListener(n, e => all.push(n + '@' + Math.round(e.clientX ?? (e.changedTouches[0] || {}).clientX) + ',' + Math.round(e.clientY ?? (e.changedTouches[0] || {}).clientY)), true); 0")
    tap(*g.at('#pad')); time.sleep(1.5); print('   a tap gives', g.ev("all.splice(0).join(' ')"), 'whole', g.ev('!!document.fullscreenElement'), flush=True)
    pc.clear(); a = g.at('#pad', .3, .4); b = g.at('#pad', .7, .6); swipe(*a, *b); time.sleep(1); print('   a swipe gives', g.ev("all.splice(0).join(' ')")[:400], 'moves', sum(m[0] for m in pc.log('move')), 'whole', g.ev('!!document.fullscreenElement'), flush=True)
    g.tap('#bkb'); time.sleep(2); print('   the keyboard button gives', g.ev("all.splice(0).join(' ')")[:400], g.ev('app.className'), 'whole', g.ev('!!document.fullscreenElement'), flush=True); sh('input', 'keyevent', '4'); time.sleep(1.5); g.ev("app.classList.contains('typing') && $('bkbx').click()"); time.sleep(1)
    print('   asked by hand', g.ev("document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => 'granted', e => '' + e)"), flush=True); time.sleep(1.5); print('   whole', g.ev('!!document.fullscreenElement'), 'then a swipe', (pc.clear(), swipe(*g.at('#pad', .3, .4), *g.at('#pad', .7, .6)), time.sleep(1), sum(m[0] for m in pc.log('move')))[-1], g.ev("all.splice(0).join(' ')")[:300], flush=True)
def whole(n):
    """Whatever has ended the whole screen: the next touch gives it back."""
    is_ = lambda: g.ev('!!document.fullscreenElement')
    if not is_(): tap(*g.at('#pad'))
    ok = until(is_, 5); check(f'{n}: the whole screen, at the latest after a touch', ok, g.ev("(window.heard || []).slice(-40).join(' | ')")); g.ev('window.heard && (heard.length = 0)')
    if not ok: why(n)

# the touchpad
pc.clear(); a = g.at('#pad', .3, .4); b = g.at('#pad', .7, .6); swipe(*a, *b); check('a finger moves the pointer', until(lambda: sum(m[0] for m in pc.log('move')) > 100, 6), pc.log()[-4:]); pc.clear(); tap(*g.at('#pad')); check('a tap is a click', until(lambda: pc.log('button'), 6), pc.log())

# files from the PC: among the downloads of the phone, whatever the browser asks in between
DOWN = '/sdcard/Download'
def there():
    """What is among the downloads: names and what is in them."""
    return {l[66:].rsplit('/', 1)[-1]: l[:64] for l in sh(f'sha256sum {DOWN}/*').split('\n') if re.match(r'[0-9a-f]{64}  ', l)}
def front(): return APP in (re.search(r'(?:topResumed|mResumed)Activity[^\n]*', sh('dumpsys', 'activity', 'activities')) or [''])[0]
def back(n):
    """Whatever has come over the page goes away with the phone's own Back, and the page is there again. A browser may open a PDF by itself, for one."""
    was = not front()
    for i in range(4):      # one Back too many would take the whole screen away, as by hand
        if until(lambda: front() and g.ev('document.visibilityState') == 'visible', 6 if i else .5): break
        sh('input', 'keyevent', '4'); time.sleep(1)
    if not g.on('live', 8): g.attach()
    check('  … and the page is still there, and connected', g.on("live && document.visibilityState === 'visible' && document.querySelector('#app.on') !== null", 15), n); g.ev(EARS); whole('  …'); return was
def take(n, name, files, sec=80):
    l = [make(x) for x in files]; pc.get('/test/send?j=' + urllib.parse.quote(json.dumps(l))); want = {os.path.basename(x): hashlib.sha256(open(x, 'rb').read()).hexdigest() for x in l}
    check(f'{name}: the notice', g.on("noteE.classList.contains('open')", 15)); time.sleep(1); shot(f'{TURN}{n}1-notice'); says = g.ev("$('notes').textContent"); g.tap('#noteg'); asked = []; e = time.time() + sec; time.sleep(1.5)
    if g.ev("noteE.classList.contains('open') && notes[noteOf].at === 'new'") and front(): print('AGAIN', name, flush=True); g.tap('#noteg'); time.sleep(1.5)      # a slow emulator loses a touch now and then
    shot(f'{TURN}{n}2-taken')
    while time.time() < e and any(there().get(k) != v for k, v in want.items()):
        for w in ('Keep', 'Allow', 'Download anyway', 'Download', 'Continue', 'OK'):
            if front(): looks = g.ev('document.hasFocus()')
            if press(w, wait=.1): asked.append((w, looks)); time.sleep(1); shot(f'{TURN}{n}3-{len(asked)}'); break
        else:
            if front() and g.ev("noteE.classList.contains('open') && notes[noteOf].at === 'here'"): asked.append(('(the next one)', g.ev("$('noteg').textContent"))); g.tap('#noteg'); time.sleep(1)
        time.sleep(.5)
    h = there(); ok = all(h.get(k) == v for k, v in want.items()); check(f'{name}: among the downloads, whole and under its own name', ok, (list(want), h)); print('      the notice said:', repr(says), ' the browser asked:', asked, flush=True)
    if not ok: print('      ', g.ev('JSON.stringify([inbox, notes])'), sh('ls', '-la', DOWN), sh('content', 'query', '--uri', 'content://media/external/downloads', '--projection', '_display_name:_size:is_pending'), flush=True)
    check('  … said beforehand if the browser is going to warn', not any(w in ('Keep', 'Download anyway') for w, _ in asked) or '. ' in says, says); shot(f'{TURN}{n}4-after')
    print('      still with the PC:', g.ev('JSON.stringify(inbox.map(x => [x.f[0][0], x.s, notes[x.id].at]))'), flush=True)
    if back(f'{TURN}{n}'): print('      the browser had opened something over the page', flush=True)
TURN = 'fh'
def files():
    sh(f'rm -rf {DOWN}/*'); print('FILES on a page', 'with https' if g.ev('isSecureContext') else 'without https', flush=True)
    take('a', 'a photo', ['Fotoğraf ığü 写真 🍪.png']); take('b', 'a document', ['-Vertrag & Anlage %20 (2).docx']); take('c', 'three at once', ['eins.docx', 'zwei.zip', 'drei.mp4'], 200); take('d', 'a PDF', ['Bilet.pdf'])
    # more than a page may hold: the browser fetches it by itself
    most = g.ev('host.keep.most'); g.ev("host.keep.most = 1e6; store.set('addr', []); 0"); take('e', 'a large one', ['40M Film.mkv'], 90); g.ev(f'host.keep.most = {most}; 0')
    was = g.ev('inbox.length'); pc.get('/test/send?j=' + urllib.parse.quote(json.dumps([make('nicht jetzt.docx')]))); g.on("noteE.classList.contains('open')", 15); time.sleep(.5); g.tap('#notel'); time.sleep(.8)
    if g.ev("noteE.classList.contains('on') && notes[noteOf].at === 'new'"): print('AGAIN Later', flush=True); g.tap('#notel'); time.sleep(.8)      # a slow emulator loses a touch now and then
    print('MOVES', (pc.clear(), swipe(*g.at('#pad', .3, .4), *g.at('#pad', .7, .6)), time.sleep(1), sum(m[0] for m in pc.log('move')))[-1], flush=True)
    check('"Later": it waits, and nothing was loaded', g.ev(f"!noteE.classList.contains('on') && inbox.length === {was + 1}") and 'nicht jetzt.docx' not in there(), g.ev('JSON.stringify([was, inbox, notes])'.replace('was', str(was)))); g.ev("over(inbox.find(x => x.f[0][0].startsWith('nicht')).id, 'no')"); whole('"Later"')
files()
if '--files' in sys.argv:
    # The same as if the page had come over https. Then the browser does not warn.
    sh("echo 'chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=* --unsafely-treat-insecure-origin-as-secure=http://10.0.2.2:2700' > /data/local/tmp/chrome-command-line"); sh('am', 'force-stop', APP); time.sleep(1)
    def there_again():
        for _ in range(3):      # a slow emulator takes its time to start a browser
            open_url(link()); time.sleep(8); press('Got it', 'No thanks', wait=2)
            try:
                if g.attach() and g.on("document.querySelector('#app.on') !== null", 30): return g.ev('isSecureContext')
            except (EOFError, OSError): pass
        return False
    check('once more, as with https', there_again()); time.sleep(2); g.ev('closeSheet()'); time.sleep(1); tap(*g.at('#pad')); time.sleep(2); TURN = 'fs'; files(); pc.stop(); check.end()

# the real keyboard
pc.set(text=''); g.tap('#bkb'); k = until(lambda: (lambda k: k if 'q' in k and 'a' in k else None)(keys()), 15) or {}; shot('4-keyboard'); check('the keyboard comes up', bool(k), [n for n in nodes() if 'inputmethod' in n[5]][:12]); print('KEYS', sorted(k)[:70], flush=True); print('VIEW', g.ev('JSON.stringify([innerHeight, visualViewport.height, !!document.fullscreenElement])'))
above('4-keyboard')
def word(w):
    for c in w: tap(*k[{' ': 'space'}.get(c, c)] if {' ': 'space'}.get(c, c) in k else next(m for n, m in k.items() if n.startswith('space')))
if k:
    g.ev("window.keyed = []; for (const n of ['keydown', 'beforeinput', 'input', 'compositionend']) document.addEventListener(n, e => keyed.push([n, e.inputType || e.key || '', e.data ?? '', e.isComposing]), true); 0")
    def tries(name, go, ok, was=''):
        """A slow emulator loses a touch now and then, or makes a long one of it. What goes wrong every time is ours."""
        for _ in range(3):
            pc.set(text=was); g.ev('forget(); keyed.length = 0'); go()
            if until(ok, 8): return check(name, True)
            print('AGAIN', name, repr(text()), g.ev('JSON.stringify(keyed.slice(-40))'), flush=True)
        check(name, False, text())
    tries('letters arrive', lambda: word('hello '), lambda: text().lower() == 'hello '); word('teh '); until(lambda: text().endswith(' ') and len(text()) == 10, 10); time.sleep(1); print('TEXT', repr(text())); check('what the keyboard makes of a word arrives', len(text()) > 7 and g.ev("tidy($('tc').value)") == ' ' + text(), [text(), g.ev("$('tc').value")])      # not every version corrects before it has learned, and a slow machine loses a touch before we see it
    d = next((m for n, m in k.items() if n in ('delete', 'backspace')), None); n = next((m for n, m in k.items() if n in ('enter', 'new line', 'return')), None)
    if d:
        tries('Backspace deletes', lambda: (word('four'), tap(*d), tap(*d)), lambda: text().lower() == 'fo')
        tries('holding it deletes all', lambda: (word('four more '), swipe(*d, *d, ms=5000)), lambda: text() == '')
        tries('Backspace on a text that was there before, and letters after it', lambda: (tap(*d), tap(*d), word('xy')), lambda: text().lower() == 'abcdxy', 'abcdef')
    if n: tries('Enter ends the line on the PC, and typing goes on', lambda: (word('on'), tap(*n), time.sleep(.5), word('off')), lambda: text().lower() == 'on\noff')
    r = [k[c] for c in 'water']
    for _ in range(3):      # an emulator that stands still for a moment makes a long press out of it
        pc.set(text=''); g.ev('forget()'); path([(r[i][0] + (r[i + 1][0] - r[i][0]) * j / 3, r[i][1] + (r[i + 1][1] - r[i][1]) * j / 3) for i in range(4) for j in range(3)] + [r[4]]); time.sleep(1); print('SWIPED', repr(text()))
        if len(text().strip()) >= 3: break
    check('a swiped word arrives', len(text().strip()) >= 3, text()); word('ok'); time.sleep(.5); print('THEN', repr(text())); shot('5-typed')
    g.tap('#bcorr'); time.sleep(2); above('5-exact'); l = keys(); tries('without corrections the letters stay as they are', lambda: [tap(*l[c]) for c in 'teh' if c in l], lambda: text() == 'teh')
    if n: tries('  … and Enter works there too', lambda: ([tap(*l[c]) for c in 'on' if c in l], tap(*n)), lambda: text() == 'on\n')
    g.tap('#bcorr'); time.sleep(1.5); g.ev('forget()')
    e = next((m for n, m in k.items() if 'emoji' in n), None)
    if e:
        tap(*e); time.sleep(2); shot('6-emoji'); l = [n for n in nodes() if 'inputmethod' in n[5] and any(ord(c) > 0x1f000 for c in n[0] + n[1])]
        if l: pc.set(text=''); g.ev('forget()'); tap(*l[0][3]); time.sleep(.6); check('an emoji arrives', any(ord(c) > 0x2000 for c in text()), repr(text()) + str(l[0][:2]))
    sh('input', 'keyevent', '4'); time.sleep(1); check('Back closes the keyboard, and typing ends with it', not any('inputmethod' in n[5] and n[1].lower() == 'q' for n in nodes()) and g.on("!app.classList.contains('typing')", 3)); print('TYPING', g.ev("app.className")); shot('7-keyboard-gone')
    if g.ev("app.classList.contains('typing')"): g.tap('#bkbx'); time.sleep(.6)

# the clipboard, on a page the browser does not trust
WORDS = 'Grüße 🍪 こんにちは\nsecond line'; g.ev("go('more')"); time.sleep(1); g.ev("inView($('more').querySelector('.clipr').parentElement.querySelector('.two.clip'))"); time.sleep(.6); pc.set(clip={'text': WORDS}, clear=1); g.tap('#more [data-clip=out]'); time.sleep(1.2); print('SAYS', g.ev("$('toast').textContent"), g.ev("app.className")); shot('7-clip'); check('one tap and the text of the PC is on the phone', 'Copied' in (g.ev("$('toast').textContent") or ''))
if g.ev("app.classList.contains('sheet')"): g.ev('closeSheet()'); time.sleep(1)
pc.set(clip=None); g.tap('#more [data-clip=in]'); time.sleep(1.5); check('the box waits for it', g.ev("document.activeElement.className") == 'drop', g.ev("document.activeElement.className")); shot('7-paste'); sh('input', 'keyevent', '279'); time.sleep(1.5); check('pasted there it is on the PC, as it was', pc.get()['clip'] == ['text', WORDS], pc.get()['clip']); shot('7-pasted'); g.ev("document.activeElement.blur(); go('pad')"); time.sleep(1.5)

# the other views, upright and sideways, and the connection stays the same through all of it
visits, born = g.ev('visits'), g.ev('performance.timeOrigin')
def turn(r): sh('settings', 'put', 'system', 'user_rotation', str(r)); time.sleep(2.2)
def views(n):
    for v in ('pad', 'play', 'more', 'scr'):
        g.ev(f"go('{v}')"); time.sleep(1.6 if v != 'scr' else 3); fits(f'{n}-{v}')
        if v == 'scr': check(f'{n}: a picture of the screen comes', g.on("document.querySelector('#plane canvas, #plane img') !== null", 6), g.ev("$('smsgt').textContent")); g.ev("go('pad')"); time.sleep(.5)
whole('typed and pasted'); views('phone'); turn(1); views('phone-sideways'); turn(0); whole('turned')
for n, w, h, d in [('fold-closed', 904, 2316, 420), ('fold-open', 1812, 2176, 420), ('tablet', 1600, 2560, 320), ('small', 720, 1280, 320), ('qhd', 1440, 3120, 560)]:
    sh('wm', 'size', f'{w}x{h}'); sh('wm', 'density', str(d)); time.sleep(4)
    if not until(lambda: g.ev('1') == 1, 5): g.attach()
    print(n, g.ev('JSON.stringify([innerWidth, innerHeight, devicePixelRatio, app.className])'), flush=True); views(n); whole(n)
    if n in ('fold-open', 'tablet'):
        sh('wm', 'size', f'{h}x{w}'); time.sleep(4); until(lambda: g.ev('1') == 1, 5) or g.attach(); print(g.ev('JSON.stringify([innerWidth, innerHeight])')); views(n + '-sideways')
sh('wm', 'size', 'reset'); sh('wm', 'density', 'reset'); time.sleep(5); g.attach(); same = g.ev('performance.timeOrigin') == born; print('SAME PAGE', same); check('the connection was never lost' if same else 'Android threw the page away, and it came back by itself', g.ev('visits') == visits if same else g.on("document.querySelector('#app.on') !== null", 15), [visits, g.ev('visits')])

# letters made larger in the settings of the phone
sh('settings', 'put', 'system', 'font_scale', '1.5'); time.sleep(3); g.attach(); g.on("document.querySelector('#app.on') !== null", 15); print('LARGE', g.ev("JSON.stringify([innerWidth, devicePixelRatio, getComputedStyle(document.querySelector('#keys .k')).fontSize])")); views('large-letters'); sh('settings', 'put', 'system', 'font_scale', '1.0'); time.sleep(3); g.attach()

# Back leaves only when it is pressed twice
g.ev("go('pad')"); tap(*g.at('#pad')); time.sleep(.5); g.ev("settings()"); time.sleep(.8); time.sleep(2); sh('input', 'keyevent', '4'); check('Back closes the settings', gone() or [print('AGAIN Back'), sh('input', 'keyevent', '4')] and gone()); time.sleep(2); print('FULL', g.ev('!!document.fullscreenElement')); shot('8-after-back')
for i in range(3):
    f = sh("dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity'"); print('BACK', i, g.ev("JSON.stringify([!!document.fullscreenElement, $('toast').textContent, JSON.stringify(history.state)])") if APP in f else f, flush=True)
    if APP not in f: break
    sh('input', 'keyevent', '4'); time.sleep(2); shot(f'9-back-{i}')

# three buttons at the bottom of the phone instead of a line for gestures
sh('cmd', 'overlay', 'enable-exclusive', '--category', 'com.android.internal.systemui.navbar.threebutton'); time.sleep(4); sh('am', 'force-stop', APP); time.sleep(1); open_url(link()); time.sleep(8); g.attach(); g.on("document.querySelector('#app.on') !== null", 20); time.sleep(2); g.ev('closeSheet()'); time.sleep(1); tap(*g.at('#pad')); time.sleep(4); g.ev('closeSheet()'); time.sleep(1)
print('BUTTONS', g.ev("JSON.stringify([innerHeight, screen.height, !!document.fullscreenElement])")); 
for _ in range(3):
    if 'q' in keys(): break
    if not g.ev('typing()'): g.tap('#bkb')
    until(lambda: 'q' in keys(), 12)
time.sleep(1); above('a-three-buttons')
pc.stop(); check.end()
