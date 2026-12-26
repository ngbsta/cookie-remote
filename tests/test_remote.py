"""Remote access from one end to the other. The PC and the phone are in networks of their own, each behind a router as they stand in homes, and between them is an internet
with nothing in it but the introduction service (Cloudflare's own runtime) and two servers that tell an address. Needs root, for the networks, and MINIFLARE (tests/hub.mjs).
    python3 test_remote.py [part ...]"""
from far import *
from common import THEMES, Check, SAFEL
from client import Ws
import hashlib, urllib.request
c = Check(); GO = "() => !!document.getElementById('app') && document.getElementById('app').classList.contains('on')"
def state(p): return p.ev("() => document.getElementById('app') ? app.className + ' | ' + $('lostt').textContent + ' | ' + $('lostb').textContent : document.body.innerText")
def on(p, ms=15000):
    try: p.until(GO, ms); return True
    except TimeoutError: return False
def says(p, t, ms=15000):
    try: return p.until(f'() => !!document.body && document.body.innerText.includes({json.dumps(t)})', ms)
    except TimeoutError: return False
def letin(s, p):
    """The number on both sides, and yes in the window."""
    ok = s.until(lambda st: st['remote']['ask'], 10); n = (s.state['remote']['ask'] or {}).get('n', '-'); same = ok and says(p, n, 5000); s.win.send('{"t":"allow","v":true}'); return same
def far(s): return [x for x in s.state['phones'] if x['road'] == 'far']
def errors(p): return [e for e in p.errors if 'net::ERR' not in e and 'WebSocket connection' not in e]
class Place:
    """Networks, both parts on the internet, a PC and a browser."""
    def __init__(s, pw, on=True, hub={}, env={}, live=True, **net):
        s.net = Net(**net); s.hub = s.net.hub(**hub); s.door = s.net.door(); s.pc = s.net.pc(on=on, env=env, live=live); s.b = s.net.browser(pw); s.pw = pw
    def phone(s, url, **k): return Far(s.pw, s.pc, url, browser=s.b, **k)
    def let(s, **k): p = s.phone(invitation(s.pc), **k); same = letin(s.pc, p); assert on(p), state(p); return p, same
    def end(s): s.b.close(); s.pc.stop(); s.hub.stop(); s.door.stop(); s.net.close()

def way(pw):
    """How a phone gets in, and what others see of that."""
    w = Place(pw); s = w.pc; w.net.listen()
    u = invitation(s); p = w.phone(u); ok = s.until(lambda st: st['remote']['ask'], 10); a = s.state['remote']['ask'] or {}
    c('somebody with the code from the window: the PC asks', ok and a['name'] == 'iPhone' and len(a['n']) == 4, a); c('  … and both show the same number', says(p, a['n'], 5000), state(p)); c('  … until then nobody is let in', not s.state['phones'] and len(s.state['devices']) == 1)
    q = w.phone(u); c('a second one with the same code hears that it is used up', says(q, 'no longer valid'), state(q)); q.close(); c('  … the window shows another one meanwhile', invitation(s) != u); c('  … and the PC still asks about the first', (s.state['remote']['ask'] or {}).get('n') == a['n'])
    s.win.send('{"t":"allow","v":false}'); c('no: it is not let in, and hears so', says(p, 'The PC said no'), state(p)); c('  … and is not on the list', len(s.state['devices']) == 1 and not far(s), s.state['devices']); p.g.reload(); p.wait(1200); c('  … nor does it try again', says(p, 'No PC', 3000), state(p))
    p.g.goto(invitation(s)); c('  … another link, opened in the same tab: the PC asks once more', s.until(lambda st: st['remote']['ask'], 10), state(p)); s.win.send('{"t":"allow","v":false}'); says(p, 'The PC said no'); p.close()
    t0 = time.time(); p = w.phone(invitation(s)); letin(s, p); t0 = time.time(); ok = on(p); c('yes: it is in', ok, state(p)); print('      after', round(time.time() - t0, 2), 's')
    c('it is on the list, from afar', s.until(lambda st: far(s) and any(d['on'] and d['name'] == 'iPhone 2' for d in st['devices'])), (s.state['phones'], s.state['devices'])); c('  … and among the events', [e['id'] for e in s.state['log'][:2]] == ['phone-far', 'far-new'], s.state['log'][:3])
    c('the address keeps nothing but an invitation for an icon', p.until("location.hash.startsWith('#m=')", 8000) and '?' not in p.g.url, p.g.url); c('  … and nothing readable is stored', p.ev("async () => { const db = await new Promise(r => { const q = indexedDB.open('cookimote'); q.onsuccess = () => r(q.result); }), l = await new Promise(r => { const q = db.transaction('pcs').objectStore('pcs').getAll(); q.onsuccess = () => r(q.result); }); return !l[0].ticket && !l[0].me.k.extractable && await crypto.subtle.exportKey('pkcs8', l[0].me.k).then(() => false, () => true) && !JSON.stringify(localStorage).includes(l[0].slot); }"))
    # What others see
    time.sleep(.5); names = [x.encode() for x in ('iPhone', p.ev('info.pc'))]; low = b'\n'.join(w.net.letters()); every = low + b'\n'.join(x[3] for x in w.net.said if x[0] == 'udp')
    # (The word iPhone is in the first line that any browser says to any server, so only the letters count.)
    c('the service in the middle reads no names, no addresses and no keys', len(low) > 3000 and not any(n in every for n in [*names, b'ice-ufrag', b'candidate:', b'192.168.1.10', b'10.0.0.10']), [n for n in names if n in every])
    p.ev("ask({ t: 'say', s: 'a secret word' })") if p.ev("typeof ask") == 'function' else None; p.wait(300); direct = [x for x in w.net.said if x[0] == 'udp' and 3478 not in (x[1][1], x[2][1])]; c('everything else goes directly, and is sealed', len(direct) > 20 and all(x[3][:1] and (x[3][0] < 4 or 19 < x[3][0] < 64) for x in direct) and not any(b'secret word' in x[3] for x in direct), len(direct)); c('  … between these two and nobody else', {x[1][0] for x in direct} == {'203.0.113.20', '203.0.113.30'}, {x[1][0] for x in direct})
    n = len(w.net.said); t0 = time.time(); p.g.reload(); ok = on(p); print('      again after', round(time.time() - t0, 2), 's'); c('opened once more it is in at once, without a question', ok and not s.state['remote']['ask'], state(p)); c('  … as the same phone', len(s.state['devices']) == 2, s.state['devices']); c('no page errors', not errors(p), errors(p)[:3]); p.close()
    # The page that travels brings the pictures of the theme along: on the internet there is nothing but the little page.
    for n in THEMES[1:]:
        s.wear(n); q, _ = w.let(standalone=True); bad = []; q.g.on('response', lambda r: r.status >= 400 and bad.append(r.url)); q.wait(700); q.ev('closeSheet()'); q.ev("go('play')"); q.wait(1200); l = q.ev("[...document.images].filter(i=>i.src).map(i=>[i.src.slice(0,40),i.naturalWidth])"); css = q.ev("[...document.querySelectorAll('*')].flatMap(e=>[null,'::before','::after'].map(p=>getComputedStyle(e,p).backgroundImage)).filter(x=>x.includes('/theme/')).length")
        c(f'a phone that comes while {n} is worn sees all of it', q.ev('SKIN') == n and all(x[1] for x in l) and not css and not bad, (q.ev('SKIN'), [x for x in l if not x[1]][:4], css, bad[:4])); print('      the page is', round(q.ev("async () => { const db = await new Promise(r => { const q = indexedDB.open('cookimote'); q.onsuccess = () => r(q.result); }); return new Promise(r => { const q = db.transaction('pcs').objectStore('pcs').getAll(); q.onsuccess = () => r(q.result[0].ui.html.length); }); }") / 1e6, 2), 'MB'); q.close()
    w.end()

def everything(pw):
    """The tests of the touchpad, of typing, of the player and of the shortcuts, files among them, with a phone that is not at home."""
    import test_pad, test_typing, test_player, test_shortcuts
    for t in (test_pad, test_typing, test_player, test_shortcuts):
        w = Place(pw); p, _ = w.let(standalone=True); p.ev("store.set('hints', 9)"); p.wait(500); c('from afar: a new phone is asked for its name', p.ev("app.classList.contains('sheet')")); p.ev('closeSheet()'); p.wait(600); print('   ', t.__name__, flush=True)
        try: t.run(p, w.pc, lambda n, ok, i='': c('from afar: ' + n, ok, i))
        except Exception as e: c('from afar: ' + t.__name__, False, repr(e)[:600])
        c('no page errors', not errors(p), errors(p)[:3]); w.end()

def screen(pw):
    """The live screen, which starts small, on a line of 4 million bits a second and with 80 ms to the PC."""
    w = Place(pw, ms=80, rate=4); s = w.pc; p, _ = w.let(standalone=True, size=dict(width=812, height=375), safe=SAFEL); p.wait(400); p.ev('closeSheet()'); p.wait(400); size = lambda: p.ev("$('vbox').querySelector('canvas').width")
    p.ev("store.set('hints', 9); window.N = window.B = 0; const f = on.frame; on.frame = b => { N++; B += b.byteLength; f(b); }; 0"); s.set(anim=0); p.ev("go('scr')"); p.until('N > 0'); first = size(); p.wait(6000); c('the picture starts small, and is whole once it stands still', first < 1000 and size() == 1760, (first, size())); a = p.ev('B'); p.wait(2500); c('  … and then nothing more goes out', p.ev('B') == a, p.ev('B') - a)
    s.set(anim=2); p.wait(3000); a = p.ev('[N, B]'); t = time.time(); r = []
    for _ in range(8): p.wait(500); r.append(p.ev('rtt'))
    d = time.time() - t; b = p.ev('[N, B]'); c('a film runs', (b[0] - a[0]) / d > 12, (b[0] - a[0]) / d); c('  … within what mobile data can bear', (b[1] - a[1]) * 8 / d < 5e6, (b[1] - a[1]) * 8 / d); c('  … and the touchpad does not wait behind it', max(r) < 160, [round(x) for x in r])
    s.set(anim=0); p.wait(5000); c('it stands still, and is whole again', size() == 1760, size()); s.set(anim=1); p.wait(2500); c('something small moves: it stays whole', size() == 1760, size()); s.set(anim=0); c('no page errors', not errors(p), errors(p)[:3]); w.end()

def files(pw):
    """Files from the PC, for a phone that is somewhere else and for one that has come home: they arrive whole, whatever happens to the line, and nothing waits behind them."""
    from test_files import MENU
    w = Place(pw, ms=60, rate=24); s = w.pc; d = tempfile.mkdtemp(); p, _ = w.let(standalone=True); p.c.add_init_script(MENU); p.g.reload(); on(p); p.wait(600); shown = "noteE.classList.contains('on')"
    p.ev("store.set('add', 1); store.set('hints', 9); closeSheet(); const get = way.get; window.BYTES = 0; way.get = q => get(q).then(b => { if (q.startsWith('/get')) BYTES += b.byteLength; return b; }); 0"); p.wait(600)
    def make(n, size): f = os.path.join(d, n); open(f, 'wb').write(os.urandom(size)); return f
    def send(*l): s.get('/test/send?j=' + urllib.parse.quote(json.dumps(l))); p.until(shown, 9000); p.wait(700)
    whole = lambda f: p.ev('GIVEN.at(-1)')[0][3] == hashlib.sha256(open(f, 'rb').read()).hexdigest(); times = lambda n: [(p.wait(250), p.ev('rtt'))[1] for _ in range(n)]
    base = times(8); f = make('Urlaub ığüşöç 写真 🍪.mp4', 12_000_000); s.clear(); send(f); t0 = time.time(); p.tap('#noteg'); r = []
    while p.ev('GIVEN.length') < 1 and time.time() - t0 < 40: p.drag([(100, 400, 200, 430)], steps=8, ms=16); r += times(1)
    c('from afar: it arrives whole, under its own name', whole(f) and p.ev('GIVEN[0][0][0]') == os.path.basename(f), p.ev('GIVEN')); print('      ', round(12 / (time.time() - t0) * 8, 1), 'million bits a second of 24'); c('  … the touchpad works meanwhile, and does not wait behind it', len(s.log('move')) > 20 and sorted(r)[len(r) * 9 // 10] < max(base) + 90, ([round(x) for x in base], [round(x) for x in r]))
    # the line breaks in the middle, and the phone goes over to mobile data
    for i, (name, do) in enumerate((('the line breaks for a while', lambda: (w.net.go('none'), p.wait(5000), w.net.go('wifi'))), ('from Wi-Fi to mobile data', lambda: w.net.go('cell')))):
        f = make(f'break {i}.bin', 12_000_000); p.ev('BYTES = 0'); send(f); p.tap('#noteg'); p.until('notes[inbox[0].id].p > .25', 20000); do(); p.until(f'GIVEN.length === {i + 2} || !Object.keys(notes).length', 90000); c(f'{name}: it goes on where it was', whole(f) and p.ev('BYTES') < 14_500_000, p.ev('BYTES')); p.wait(500)
    w.net.go('wifi'); p.until('live', 30000); p.wait(1500)
    # beside the live screen
    p.ev("window.N = 0; const f0 = on.frame; on.frame = b => { N++; f0(b); }; go('scr')"); s.set(anim=2); p.until('N > 5', 15000); p.wait(3000); rate = lambda sec: (n := p.ev('N'), p.wait(sec * 1000), (p.ev('N') - n) / sec)[2]; f = make('beside.bin', 12_000_000); send(f); p.tap('#noteg'); p.wait(700); beside = rate(3); r = times(6); p.until('GIVEN.length === 4', 60000); p.wait(500); alone = rate(3)
    c('the live screen goes on beside it, as it does without', beside > alone * .8 and max(r) < max(base) + 60, (beside, alone, [round(x) for x in r])); print('       pictures a second:', round(beside, 1), 'beside a file,', round(alone, 1), 'without'); p.ev("go('pad')"); s.set(anim=0); p.wait(900)
    # too large for a page, and not at home
    p.ev('host.keep.most = 1e6; 0'); f = make('sehr gross.bin', 12_000_000); send(f); t = p.ev("$('note').innerText"); c('too large from afar: it says so at once, and does not begin', 'Too big to get from afar' in t and 'Get' not in p.ev("[...noteE.querySelectorAll('.btn')].filter(e => !e.hidden).map(e => e.textContent)"), t); p.tap('#noteg') if 'Done' in t else None; p.wait(500)
    s.set(anim=0); w.net.go('home'); p.until("live && info.road === 'near'", 40000); c('the phone comes home: now it can be had', p.until("inbox.length && waysIn(inbox[0]) === 'open'", 4000)); p.ev("go('more')"); p.wait(900)
    with p.c.expect_page() as q: p.g.locator('#inbox .got1 .btn').click()
    q = q.value; q.wait_for_load_state(); c('  … by the address of the PC at home, in a window of its own', q.url.startswith('http://192.168.1.10:') and q.evaluate('document.body.className') == 'in', q.url[:60])
    with q.expect_download(timeout=20000) as k: q.evaluate("document.getElementById('go').click()")
    c('  … whole as well', hashlib.sha256(open(k.value.path(), 'rb').read()).hexdigest() == hashlib.sha256(open(f, 'rb').read()).hexdigest()); q.close(); c('  … the page behind it is still connected', p.ev('live')); c('  … and the PC says that it has arrived', s.until(lambda y: y['sends'][0]['s'] == 'there', 5), s.state['sends'][0])
    p.ev("host.keep.most = 2e8; go('pad')"); p.wait(800); f = make('Film.mkv', 100_000_000); send(f); t0 = time.time(); p.tap('#noteg'); p.until("GIVEN.length === 5 || $('noteg').textContent === 'Save'", 90000); print('      100 MB at home in', round(time.time() - t0, 1), 's'); p.tap('#noteg') if p.ev('GIVEN.length') < 5 else None; p.until('GIVEN.length === 5', 5000); c('100 MB at home', whole(f)); c('no page errors', not errors(p), errors(p)[:3]); w.end()

def breaks(pw):
    """The line breaks, the phone changes its network, is locked, and comes home."""
    w = Place(pw); s = w.pc; p, _ = w.let(standalone=True); p.wait(400); p.ev('closeSheet()'); p.wait(500); p.ev("window.same = 1; 0"); back = lambda ms=25000: (time.time(), p.until("live", ms), time.time())
    # held things
    p.drag([(120, 300, 240, 340)], steps=6, hold=720, end=False); p.wait(120); held = s.get()['held']; x, y = p.mid('#keys [data-k=right]'); w.net.go('none'); t0 = time.time(); gone = False
    while time.time() - t0 < 14 and not gone: gone = s.get()['held'] == ''; p.wait(100)
    c('the line breaks while a button is held: the PC lets go of it', held == 'l' and gone, (held, s.get()['held'])); print('      after', round(time.time() - t0, 1), 's'); p.touch('touchEnd', [])
    c('  … the phone sees it too', p.until('!live', 9000)); p.wait(3000); print('      says', state(p)[:120])
    w.net.go('wifi'); a = back(); c('the same network again: back by itself, on the same page', p.ev('window.same') == 1); print('      after', round(a[2] - a[0], 1), 's')
    # from Wi-Fi to mobile data
    s.clear(); t0 = time.time(); w.net.go('cell'); p.until('!live', 9000); a = back(); c('from Wi-Fi to mobile data: back by itself', p.ev('live && window.same') == 1); print('      after', round(time.time() - t0, 1), 's'); c('  … and only once on the PC', s.until(lambda st: len(far(s)) == 1, 14), s.state['phones'])
    p.tap((187, 330)); p.wait(200); c('  … a tap arrives once', s.log('button') == ['l', 'l'], s.log())
    # locked for a while
    p.ev("Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); 0"); w.net.go('none'); p.wait(16000); t0 = time.time(); c('  … locked for long it is not here any more', s.until(lambda st: not far(s), 40), s.state['phones']); print('      after', round(16 + time.time() - t0, 1), 's'); w.net.go('wifi'); t0 = time.time(); p.ev("Object.defineProperty(document, 'hidden', { value: false, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); 0"); p.until('live && performance.now() - heard < 400', 20000); c('unlocked: back by itself', s.until(lambda st: len(far(s)) == 1), s.state['phones']); print('      after', round(time.time() - t0, 1), 's')
    p.ev("window.said = []; new MutationObserver(() => { if (/\\boff\\b/.test(app.className)) said.push($('lostt').textContent); }).observe(app, { attributes: true }); lost(); 0"); p.wait(110); w.net.still(13); t0 = time.time(); p.until('live && performance.now() - heard < 400', 20000); c('it stood still in the middle of connecting: it goes on where it was and complains about nobody', p.ev('said') == [], p.ev('said')); print('      after', round(time.time() - t0, 1), 's')
    c('from afar it shows a globe', p.ev("info.road") == 'far' and p.ev("$('road').getAttribute('aria-label')") == 'From afar', p.ev("$('road').outerHTML"))
    # home
    t0 = time.time(); w.net.go('home'); c('home: the same icon, now directly within the house', p.until("info.road === 'near' && live", 20000) and s.until(lambda st: [x['road'] for x in st['phones']] == ['near']), (p.ev('info.road'), s.state['phones'])); print('      after', round(time.time() - t0, 1), 's'); c('  … with a house', p.ev("$('road').innerHTML.includes('house') && $('road').getAttribute('aria-label') === 'At home, encrypted'"))
    c('  … and at home the picture is not economical', p.ev("(store.set('hints', 9), go('scr'), 1)") and p.wait(2500) is None and p.ev("$('vbox').querySelector('canvas').width") >= 1000, p.ev("$('vbox').querySelector('canvas').width")); p.ev("go('pad')")
    # the internet at home is gone
    w.hub.stop(); p.g.reload(); c('the introduction service is gone: it says so, and leads to the address at home', says(p, "isn't answering", 20000) and p.g.locator('a[href^="http://"]').count() == 1, state(p)); a = p.g.locator('a[href^="http://"]').first.get_attribute('href'); print('      leads to', a); c('  … which is the PC', '192.168.1.10' in a or '.local' in a, a)
    c('no page errors', not errors(p), errors(p)[:3]); w.end()

def fails(pw):
    """Everything that can be in the way says what it is."""
    w = Place(pw); s = w.pc; p, _ = w.let(standalone=True); p.wait(300); p.ev('closeSheet()'); p.wait(500); home = lambda: p.g.locator('#lostx a').count(); again = lambda: p.g.locator('#lostr').count()
    w.net.go('none'); p.until('!live', 9000); c('the phone has no internet', says(p, 'This phone has no internet', 25000), state(p)); c('  … with the address at home and another try', home() == 1 and again() == 1); w.net.go('wifi'); p.until('live', 30000); c('  … and it is back by itself', True)
    s.p.send_signal(19); p.until('!live', 12000); c('the PC sleeps', says(p, "Can't reach your PC", 40000), state(p)); s.p.send_signal(18); p.wait(300); p.g.locator('#lostr').click(); c('  … awake again, one tap', on(p, 30000), state(p))
    w.hub.stop(); p.ev('lost()'); c('the introduction service does not answer', says(p, "isn't answering", 25000), state(p)); w.hub.start(); p.wait(500); p.g.locator('#lostr').click(); c('  … and back', s.until(lambda st: st['remote']['up'], 40) and on(p, 30000), (s.state['remote'], state(p)))
    # what is there, but not through this page
    for v, t in (('lock', 'locked'), ('ask', 'permission')): s.set(shut=v); p.tap((187, 330)); p.wait(500); c(f'the PC shows {"its lock screen" if v == "lock" else "the question for an administrator"}: it says that nobody gets past it from here', t in p.ev("document.body.innerText").lower() and p.ev("app.classList.contains('sheet')") or t in p.ev("$('toast').textContent").lower(), p.ev("$('toast').textContent + ' | ' + $('sheetb').textContent")[:300]); s.set(shut=''); p.tap((187, 330)); p.wait(300); p.ev('closeSheet()'); p.wait(500)
    # the power sheet
    p.ev("$('bpw').click()") if p.ev("!!$('bpw')") else p.g.get_by_label('Power').first.click(); p.wait(500); c('the power sheet says that the PC cannot be switched on from here', 'from here' in p.ev("$('sheetb').innerText"), p.ev("$('sheetb').innerText")[:200]); p.ev('closeSheet()'); p.wait(500)
    c('no page errors', not errors(p), errors(p)[:3]); w.end()
    # networks that do not let two through
    for strict in (('phone',), ('pc', 'phone')):
        w = Place(pw, strict=strict); p = w.phone(invitation(w.pc), standalone=True); letin(w.pc, p); t0 = time.time(); c(f'no direct way ({" and ".join(strict)}): it says so, with what to do beside the PC and elsewhere', says(p, 'no direct connection', 25000) and says(p, "next to the PC", 100) and says(p, 'hotspot', 100), state(p)); print('      after', round(time.time() - t0, 1), 's'); c('  … and the PC writes down why', w.pc.until(lambda st: any(e['id'] in ('far-none', 'far-strict') for e in st['log']), 12), w.pc.state['log'][:3]); print('     ', [(e['id'], e['a']) for e in w.pc.state['log'] if e['id'] in ('far-none', 'far-strict')]); w.end()

def taken(pw):
    """Taken off the list: at the PC, from another phone, while its icon was still on its way; and a version that is no longer safe."""
    w = Place(pw); s = w.pc; p, _ = w.let(standalone=True); p.wait(300); p.ev('closeSheet()'); q, _ = w.let(standalone=True); q.wait(300); q.ev('closeSheet()'); p.wait(500); ids = lambda: [d['id'] for d in s.state['devices']]; dev = lambda x: x.ev('info.me.id'); mine = dev(p); n0 = len(ids())
    q.ev("settings()"); q.wait(500); q.g.locator('#devs').click(); q.wait(600); c('a phone lists all that are paired', q.ev("document.querySelectorAll('.fars .win').length") == n0, q.ev("$('sheetb').innerText")); n = q.ev("[...document.querySelectorAll('.fars .win b')].findIndex(e => e.textContent === %s)" % json.dumps(p.ev('info.me.name'))); b = f'.fars .btn[data-n="{n}"]'
    q.g.locator(b).click(); q.wait(200); c('  … the first tap only asks', len(ids()) == n0 and q.ev("document.querySelector('.fars .sure').textContent") == q.ev("t('devSure')")); q.g.locator(b).click(); c('  … the second one takes the lost phone off', s.until(lambda st: mine not in [d['id'] for d in st['devices']]), s.state['devices']); c('  … which is out at once, and says why', says(p, 'no longer paired', 6000), state(p)); c('  … and stays off the PC', len(far(s)) == 1, s.state['phones'])
    p.g.reload(); c('  … also when it is opened again', says(p, 'no longer paired') and p.ev("!document.getElementById('app')") or says(p, "doesn't know your PC", 100), state(p)); p.wait(500); p.g.reload(); c('  … and has nothing left', says(p, "doesn't know your PC"), state(p)); p.close()
    # at the PC, at home and with an icon that has not been opened yet
    w.net.go('home'); time.sleep(1); p = w.phone(invitation(s)); assert on(p), state(p); p.wait(1500); mine = dev(p); p.until("location.hash.startsWith('#m=')", 16000); link = p.g.url; s.win.send(json.dumps({'t': 'remove', 'id': mine})); c('taken off at the PC: out at once', says(p, 'no longer paired', 6000), state(p)); k = w.phone(link, standalone=True); c('  … its icon, which was never opened, does not get in either', says(k, "doesn't know your PC", 12000) and mine not in ids(), (state(k), s.state['remote'])); k.close(); p.close(); w.net.go('wifi')
    def again(**k): s.p.kill(); s.p.wait(); return w.net.pc(home=s.home, **k)
    s = w.pc = again(); c('a new start of the PC: it is there by itself', s.until(lambda st: st['remote']['up'], 10), s.state['remote']); c('  … and so is the phone', s.until(lambda st: len(far(s)) == 1, 40), (s.state['phones'], state(q)))
    # settings of 3.1: never switched on, not used for long, switched off because a phone was lost
    def old(**k):
        s.p.kill(); s.p.wait(); f = s.home + '/settings.json'; j = json.load(open(f)); j['remote'].update(on=False, **k); json.dump(j, open(f, 'w')); return w.net.pc(home=s.home)
    s = w.pc = old(off=['idle'], used=1); c('it was off in 3.1, and nobody had a reason: now it is there', s.until(lambda st: len(far(s)) == 1, 40), (s.state['phones'], state(q)))
    j = json.load(open(s.home + '/settings.json'))['remote']; c('  … and would still be there after a way back to 3.1', j['on'] is True and j['off'] == [] and j['used'] > time.time() * 1000 - 9e5, {k: j[k] for k in ('on', 'off', 'used')})
    s = w.pc = old(off=['phone', 'iPhone']); c('it was switched off from a phone, as another one was lost: whoever had come from afar has to pair again', says(q, 'no longer paired', 60000) and not far(s), state(q)); c('  … at home everybody stays', len(ids()) > 0, s.state['devices']); q.close()
    # a version that is not safe any more
    w.net.go('home'); time.sleep(1); q = w.phone(invitation(s), standalone=True); assert on(q), state(q); w.hub.stop(); w.hub.args[-2] = '9.9.9'; w.hub.start(); c('a version that is no longer safe: nobody gets in from outside, and the window says so', s.until(lambda st: st['remote']['old'] and not st['remote']['up'], 60), s.state['remote']); c('  … who was there is out, and is led to the address at home', says(q, 'no longer safe', 9000) and q.g.locator('#lostx a[href^="http://"]').count() == 1, state(q)); c('  … the code in the window is the one for home', s.state['local'] and s.get('/test/code')['u'].startswith('http://192.168.1.10'), s.get('/test/code')); q.g.locator('#lostx a').first.click(); q.wait(1500); c('  … where everything goes on', on(q, 9000) and q.ev('way.home'), state(q)); c('no page errors', not errors(q), errors(q)[:3]); w.end()

def house(pw):
    """Who gets in without a question: only a phone that is in this house, on a network that is trusted. And nobody can pretend that."""
    w = Place(pw); s = w.pc; asks = lambda: s.state['remote']['ask']; w.net.go('home'); time.sleep(1)
    t0 = time.time(); p = w.phone(invitation(s)); c('at home: the code is enough', on(p) and not asks(), (state(p), asks())); print('      after', round(time.time() - t0, 2), 's'); c('  … it is told as at home', p.ev('info.road') == 'near' and [x['road'] for x in s.state['phones']] == ['near'], s.state['phones']); c('  … the way to an icon is there at once, before anything else', p.until("!!document.querySelector('#sheetb .steps')", 5000)); p.ev('closeSheet()'); p.wait(600); c('  … then the name', p.ev("!!$('f1')")); p.ev('closeSheet()'); n = len(s.state['devices'])
    # the icon, whether the instructions are open or not
    c('without the instructions the address carries an invitation all the same', p.until("location.hash.startsWith('#m=')", 16000), p.g.url); link = p.g.url; p.g.locator('#bset').click(); p.wait(400); p.g.locator('#addicon').click(); p.wait(700); c('the instructions open again from the settings', p.ev("!!document.querySelector('#sheetb .steps')")); c('  … with the same invitation', p.g.url[:120] == link[:120], p.g.url[:60]); p.ev('closeSheet()'); p.wait(500); c('  … also afterwards', p.g.url[:120] == link[:120])
    c('no key that lasts stands in it', s.key.split('.')[-1] not in link and not any(x in link for x in p.ev("async () => { const db = await new Promise(r => { const q = indexedDB.open('cookimote'); q.onsuccess = () => r(q.result); }), l = await new Promise(r => { const q = db.transaction('pcs').objectStore('pcs').getAll(); q.onsuccess = () => r(q.result); }); return [l[0].slot, l[0].home || 'xxx']; }")), link[:80])
    # somebody got the link and opens it in a browser: with the page as it is now, and as it was until 3.1
    f = w.door.dir + '/door.js'; new = open(f, encoding='utf-8').read(); line = "&& !icon && !all.some"; assert new.count(line) == 1; w.net.go('wifi'); time.sleep(1)
    r = w.phone(link); c('the link in a browser: it is only for an icon, and says so', says(r, 'only for a Home Screen icon') and says(r, 'scan the QR code', 100), state(r)); c('  … the PC hears nothing of it', len(s.state['devices']) == n and not asks()); r.close()
    open(f, 'w', encoding='utf-8').write(new.replace(line, "&& false && !all.some")); r = w.phone(link); c('  … by the page of 3.1: not let in either, and it says the same', says(r, 'only for a Home Screen icon', 15000), state(r)); c('  … nothing it says counts', not s.log('move') and s.until(lambda st: not far(s), 5), s.state['phones']); r.g.reload(); c('  … and nothing is left there', says(r, 'No PC here yet'), state(r)); r.close(); open(f, 'w', encoding='utf-8').write(new)
    # the icon, first opened somewhere else, after Safari's address has got a new invitation
    def older(h):
        s.p.kill(); s.p.wait(); g = s.home + '/settings.json'; j = json.load(open(g)); [m.update(until=m['until'] - int(h * 3600e3)) for m in j['remote']['moves']]; json.dump(j, open(g, 'w')); return w.net.pc(home=s.home)
    w.net.go('home'); s = w.pc = older(13); p.until('live', 40000); c('after half a day there is a new one', p.until(f"location.hash.startsWith('#m=') && !location.href.startsWith({json.dumps(link[:120])})", 12000), p.g.url[:80]); p.g.goto('about:blank'); w.net.go('wifi'); time.sleep(1)
    q = w.phone(link, standalone=True); c('  … and an icon that was made before opens all the same, somewhere else, without a question', on(q) and not asks(), (state(q), asks())); c('  … as the same phone', len(s.state['devices']) == n, s.state['devices']); c('  … nor is it asked for its name', not q.ev("app.classList.contains('sheet')")); c('  … the window notes it', s.state['log'][0]['id'] == 'far-icon' or any(e['id'] == 'far-icon' for e in s.state['log']), s.state['log'][:3])
    q.g.locator('#bset').click(); q.wait(400); c('an icon that works offers no other one', q.g.locator('#addicon').count() == 0); q.close(); r = w.phone(link, standalone=True); c('the same one again, in another icon: used up, with what to do', says(r, "doesn't know your PC"), state(r)); r.close()
    p.g.goto(w.door.url); on(p); p.until("location.hash.startsWith('#m=')", 16000); a = p.g.url; q = w.phone(a, standalone=True); on(q); c('an icon has used it: the page gets another one', p.until(f"!location.href.startsWith({json.dumps(a[:120])})", 9000), p.g.url[:60]); q.close(); a = p.g.url; p.g.goto('about:blank'); s = w.pc = older(25); q = w.phone(a, standalone=True); c('older than a day: it is too old, with what to do', says(q, "doesn't know your PC"), state(q)); q.close()
    p.g.goto(w.door.url); on(p); [(p.g.reload(), on(p), p.wait(500)) for _ in range(5)]; j = json.load(open(s.home + '/settings.json'))['remote']; c('opened again and again: there are not more and more of them', len(j['moves']) < 3, len(j['moves'])); p.close(); s.until(lambda st: not st['phones'], 25)
    # somebody who was let in, and then taken off the list, had kept the code from the window: it does not bring him back
    w.net.go('home'); time.sleep(1); u = invitation(s); q = w.phone(u); on(q); mine = q.ev('info.me.id'); s.win.send(json.dumps({'t': 'remove', 'id': mine})); says(q, 'no longer paired', 8000); q.g.goto('about:blank'); q.g.goto(u); c('taken off the list a moment ago, with the same code once more: not in again', says(q, 'no longer valid') or says(q, "Can't reach", 9000), state(q)); c('  … and not on the list', mine not in [d['id'] for d in s.state['devices']] and not s.state['phones'], s.state['devices']); q.close(); w.net.go('wifi')
    # a network that is not trusted, one whose router speaks for everybody, one that is not known
    w.net.go('home'); time.sleep(1); log = []
    for what, k in (('that nobody was asked about', dict(nets=[['192.168.1.10', 'aabbccddee02']])), ('where the router stands for everybody', dict(nets=[['192.168.1.10', 'aabbccddee01']], card='aabbccddee01')), ('whose router keeps silent', dict(nets=[['192.168.1.10', '']], card='aabbccddee99'))):
        s.set(**k); time.sleep(.4); q = w.phone(invitation(s)); c(f'a network {what}: the PC asks', s.until(lambda st: st['remote']['ask'], 12) and not [x for x in s.state['phones']], state(q)); q.close(); c('  … and stops asking when the phone is gone', s.until(lambda st: not st['remote']['ask'], 30), asks())
    s.set(nets=[['192.168.1.10', 'aabbccddee01']], card='aabbccddee99'); time.sleep(.4); q = w.phone(invitation(s)); c('and at home again: no question', on(q) and not asks(), (state(q), asks())); m = len(s.state['devices']); q.g.goto('about:blank'); q.g.goto(invitation(s)); c('a phone that scans the code once more is still the same one', on(q) and len(s.state['devices']) == m, s.state['devices']); c('no page errors', not errors(q), errors(q)[:3]); w.end()

def strangers(pw):
    """What somebody can do who has no permission: nothing, and he does not even learn that there is a PC."""
    import socket, struct
    w = Place(pw); s = w.pc; w.net.listen(); udp = lambda: [l for l in sh('ip netns exec ck-pc ss -H -uanp', ok=True).split('\n') if 'cookimote' in l]; tcp = lambda: [l.split()[3] for l in sh('ip netns exec ck-pc ss -H -tlnp', ok=True).split('\n') if 'cookimote' in l]
    c('no door to the internet: the PC listens to nothing but its own page at home', not udp() and all(x.endswith(':2770') for x in tcp()), (udp(), tcp()))
    p, _ = w.let(standalone=True); p.wait(400); p.ev('closeSheet()'); time.sleep(.5); hub = p.ev("way.send && indexedDB && 1") and p.ev("async () => { const db = await new Promise(r => { const q = indexedDB.open('cookimote'); q.onsuccess = () => r(q.result); }), l = await new Promise(r => { const q = db.transaction('pcs').objectStore('pcs').getAll(); q.onsuccess = () => r(q.result); }); return [l[0].hub, l[0].slot]; }"); old = [json.loads(x) for x in w.net.letters() if x[:1] == b'{' and b'"letter"' in x]; sent = [x['m'] for x in old if 'from' in x]
    def knock(hub_, slot, m=None, wait=2.5):
        """Somebody else at the introduction service: what he hears."""
        def go():
            x = Ws('203.0.113.10', 8787, path=f'/1/{hub_}/{slot}', auth=False); heard = []; x.s.settimeout(wait)
            try:
                if m: x.send(json.dumps({'t': 'letter', 'm': m}))
                while True: o, d = x.recv(); heard.append(d.decode('utf-8', 'replace')); assert o != 8
            except Exception: pass
            x.close(); return heard
        return within('ck-phone', go)
    p.close(); s.until(lambda st: not far(s), 25); time.sleep(1); n = len(udp()); c('the phone is gone, and with it the way that was open', n == 0, udp())
    import base64; b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('='); nobody = b64(os.urandom(16)); a, b, d = knock(nobody, nobody), knock(hub[0], nobody), knock(nobody, hub[1]); c('a wrong PC and a wrong slot sound the same: nobody there', a == b == d and a, (a, b, d))
    says_ = knock(hub[0], hub[1], b64(os.urandom(400))); c('a letter that is no letter: silence', not says_, says_); c('  … a real one that was kept, sent once more: silence', sent and not any(knock(hub[0], hub[1], m, 1.2) for m in sent[-6:]), len(sent)); c('  … and no connection was even begun', not udp() and not far(s), udp())
    m = bytearray(base64.urlsafe_b64decode(sent[-1] + '==')); m[-9] ^= 1; c('  … one with a single changed bit: silence', not knock(hub[0], hub[1], b64(bytes(m)), 1.2)); c('nothing of it stands in the window', not s.state['remote']['ask'] and not [e for e in s.state['log'] if e['id'] in ('far-failed', 'far-asks')], s.state['log'][:3])
    # from the internet, straight to the PC and to its router
    def tries():
        r = []
        for ip in ('203.0.113.20', '192.168.1.10'):
            for port in (2770, 80, 443):
                k = socket.socket(); k.settimeout(.6)
                try: k.connect((ip, port)); r.append((ip, port))
                except OSError: pass
                k.close()
        return r
    c('from the internet nothing at the PC can be reached', within('ck-inet', tries) == [])
    # Somebody in the same Wi-Fi throws everything he can at a connection that stands
    p, _ = w.let(standalone=True); p.wait(400); p.ev('closeSheet()'); p.wait(400); port = [l.split()[3] for l in udp() if '192.168.1.10' in l][0]; at = ('192.168.1.10', int(port.rsplit(':', 1)[1]))
    def storm():
        k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); k.settimeout(.02); back = []
        for i in range(6000):
            f = [os.urandom(20 + i % 900), bytes([20 + i % 44]) + b'\xfe\xfd' + os.urandom(60), b'\0\1' + struct.pack('>H', 8) + b'\x21\x12\xa4\x42' + os.urandom(12) + os.urandom(8), b'\x16\xfe\xff\0\0\0\0\0\0\0\0\0\x30' + os.urandom(48)][i % 4]; k.sendto(f, at)
            if i % 400 == 0:
                try: back.append(k.recvfrom(2000))
                except OSError: pass
        return back
    p.ev('window.was = visits; 0'); back = within('ck-r-pc', storm); p.wait(1500); s.clear(); p.tap((187, 330)); p.wait(300); c('6000 packets of rubbish from the same network: the connection stands, and works', p.ev('live && visits === was') and s.log('button') == ['l', 'l'], (p.ev('[live, visits, was]'), s.log())); c('  … and nobody gets an answer', not back, back[:2]); c('no page errors', not errors(p), errors(p)[:3]); w.end()

def pages(pw):
    """The little page and what it keeps: a phone that is connected at home, the icon on the home screen, a new version on the PC, two PCs, no internet."""
    w = Place(pw); s = w.pc; w.net.go('home'); w.hub.stop(); s.until(lambda st: not st['remote']['up'], 20)
    # Until 3.1 the little page handed over what a phone had taken along every time it was opened. It is on the internet, and phones keep it: so the page from the PC has to cope with that by itself.
    f = w.door.dir + '/door.js'; new = open(f, encoding='utf-8').read(); line = 'if (p.slot) delete p.carried;'; assert new.count(line) == 1; open(f, 'w', encoding='utf-8').write(new.replace(line, ''))
    # a phone that uses it at home already, with settings of its own
    p = Phone(pw, s, url=f'http://192.168.1.10:{s.port}/#k={s.key}', browser=w.b, standalone=False).on(); p.ev("store.set('add', 1)"); p.wait(2200); p.ev("closeSheet()"); p.wait(500); p.ev("S.speed = 3.1; S.natural = false; save(); 0"); me = p.ev('info.me'); n = len(s.state['devices']); s.win.send('{"t":"lang","v":"tr"}'); p.until("LANG === 'tr'")
    c('connected at home, by the old way', [x['road'] for x in s.state['phones']] == ['home'] and me, s.state['phones']); w.hub.start()
    c('it goes to the page that works everywhere by itself as soon as there is a way, without a word', p.until("typeof live !== 'undefined' && !way.home && live", 60000) and not s.state['remote']['ask'], (p.g.url[:40], state(p))); c('  … as the same phone', len(s.state['devices']) == n and p.ev('info.me.id') == me['id'], s.state['devices']); c('  … with its settings and its language', p.ev('[S.speed, S.natural, LANG]') == [3.1, False, 'tr'], p.ev('[S.speed, S.natural, LANG]')); c('  … at home, and encrypted', p.until("info.road === 'near'", 4000)); p.wait(2500); c('  … and nothing is asked or shown', not p.ev("app.classList.contains('sheet')"), p.ev("$('sheetb').innerText"))
    s.win.send('{"t":"lang","v":"en"}'); p.until("LANG === 'en'")
    p.ev('S.speed = 1.2; save(); 0'); r = []
    for _ in range(2): p.g.reload(); r.append(on(p) and p.ev('[S.speed, S.natural, !!window.WAY.carried]'))
    c('what is changed there stays when the page is opened again, also with the little page of 3.1', r == [[1.2, False, True]] * 2, r); p.ev("localStorage.removeItem('carried')"); p.g.reload(); c('  … and nothing changes with the update from 3.1', on(p) and p.ev('S.speed') == 1.2, p.ev('S.speed')); p.ev('S.speed = 3.1; save(); 0'); open(f, 'w', encoding='utf-8').write(new)
    ANDROID = 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36'; link = "!!document.querySelector('link[rel=manifest]')"; r = w.phone(w.door.url, ua=ANDROID); r.wait(800); c('an Android phone can install the page, an iPhone keeps the address for its icon', r.ev(link) and not p.ev(link), (r.ev(link), p.ev(link))); r.close()
    # the icon: another memory, the same phone
    w.net.go('wifi'); p.wait(1500); p.ev("store.set('add', 1); settled = 'name'; addSheet(''); 0"); p.wait(1500); p.until("location.hash.startsWith('#m=')", 16000); icon = p.g.url; c('while the way to an icon is on the screen the address carries an invitation', '&s=' in icon, icon[:60]); p.ev('closeSheet()'); p.wait(700)
    q = w.phone(icon, standalone=True); c('the icon opens: in, without a question', on(q) and not s.state['remote']['ask'], state(q)); c('  … as the same phone, with its settings', len(s.state['devices']) == n and q.ev('info.me.id') == me['id'] and q.ev('S.speed') == 3.1, (s.state['devices'], q.ev('S.speed'))); c('  … both may be there at once', p.until('live', 30000) and s.until(lambda st: len(far(s)) == 2, 9), s.state['phones']); q.ev('S.speed = 1.2; save(); 0'); q.g.goto('about:blank'); q.g.goto(icon); c('  … an icon opens with its old address for ever: it goes on', on(q), state(q)); c('  … with what was changed since, and the little page hands nothing over a second time', q.ev('[S.speed, S.natural, !!window.WAY.carried]') == [1.2, False, False], q.ev('[S.speed, S.natural, !!window.WAY.carried]')); c('  … and there is still one phone on the list', len(s.state['devices']) == n)
    r = w.phone(icon); c('the same address on another phone: worth nothing', says(r, 'only for a Home Screen icon'), state(r)); r.close()
    # the phone that has two PCs
    t = w.net.pc(port=2771); u = invitation(t); q.g.goto('about:blank'); q.g.goto(u); letin(t, q); c('a second PC', on(q) and q.ev('info.pc') and far(t), state(q)); q.g.goto('about:blank'); q.g.goto(w.door.url); c('now it asks which one', says(q, 'Which PC') and q.g.locator('#x button').count() == 2, state(q)); q.g.locator('#x button').nth(1).click(); c('  … and goes there', on(q), state(q)); t.stop()
    # a new version on the PC
    q.g.goto('about:blank'); q.g.goto(w.door.url); says(q, 'Which PC'); import shutil; web = tempfile.mkdtemp() + '/web'; shutil.copytree(os.path.join(ROOT, 'web'), web); f = web + '/words.js'; open(f, 'a').write("\nwindow.NEWER = 1;\n"); s.p.kill(); s.p.wait(); s = w.pc = w.net.pc(on=False, home=s.home, env={'COOKIMOTE_WEB': web, 'COOKIMOTE_BUILD': '3.0.1-1'}, live=False); s.until(lambda st: st['remote']['up'], 10)
    c('a new version on the PC while the page stays open: it takes the new page', p.until("window.NEWER === 1 && live", 40000), state(p)); q.close()
    # no internet at all, and the page itself is not to be had
    p.wait(1500); c('the page is kept on the phone', p.ev("caches.keys().then(l => l.some(k => k.startsWith('cookimote-door-')))")); w.door.stop(); w.net.go('none'); p.g.reload(); c('no internet: the page opens all the same, and leads home', p.until("!!document.getElementById('app')") and says(p, 'This phone has no internet', 25000) and p.g.locator('#lostx a[href^="http://"]').count() == 1, state(p)); w.hub.stop(); w.net.go('home'); p.g.locator('#lostx a').first.click(); p.wait(1500); c('  … to the address of the PC there', on(p, 9000) and p.ev('way.home'), (p.g.url, state(p)))
    c('no page errors', not errors(p), errors(p)[:3]); w.end()

def more(pw):
    """A line that loses three packets of a hundred, one phone on the sofa while another is far away, a network nobody has been asked about, no UDP at all, and a page that has moved."""
    w = Place(pw, ms=60, loss=3, hub=dict(door='http://localhost:8090 http://localhost:8091')); s = w.pc; p, _ = w.let(standalone=True); p.wait(400); p.ev('closeSheet()'); p.wait(500); s.clear(); far0 = lambda: far(s)
    # what is typed and touched
    p.ev("openType()"); words = 'The quick brown fox jumps over the lazy dog. ' * 4; r = []
    for i, ch in enumerate(words): p.g.keyboard.type(ch); (i % 12 == 0) and r.append(p.ev('rtt')); p.wait(12)
    ok = s_until(lambda: s.get()['text'] == words, 8); c('a line that loses three of a hundred: every letter arrives, in order', ok, s.get()['text'][-60:]); print('      there and back', sorted(round(x) for x in r)); p.ev('closeType()'); p.wait(300)
    s.clear(); [p.drag([(80, 300, 260, 380)], steps=20) for _ in range(6)]; ok = s_until(lambda: len(s.log('move')) > 60, 5); c('  … and the pointer moves', ok, len(s.log('move')))
    p.ev("store.set('hints', 9); window.N = 0; const f = on.frame; on.frame = b => { N++; f(b); }; 0"); s.set(anim=2); p.ev("go('scr')"); p.until('N > 0'); p.wait(2500); a = p.ev('N'); p.wait(5000); n = (p.ev('N') - a) / 5; c('  … and a film goes on', n > 1, n); print('      pictures a second', round(n, 1)); s.set(anim=0); p.ev("go('pad')"); p.wait(600)
    # somebody on the sofa
    h, k = s.join('Sofa'); h.send('p1,4'); c('one at home and one far away, both at once', s.until(lambda st: sorted(x['road'] for x in st['phones']) == ['far', 'home']), s.state['phones']); s.clear(); h.send('m7,7'); p.tap((187, 330)); p.wait(500); l = s.log(); c('  … both are heard', [7, 7] in s.log('move') and s.log('button') == ['l', 'l'], l); p.ev("ask({ t: 'skin', v: 'oven' })"); c('  … a theme chosen far away is worn at home too', h.until('skin')['v'] == 'oven'); h.send(json.dumps({'t': 'skin', 'v': 'milk'})); c('  … and the other way round', p.until("NEXT === 'milk'", 5000)); h.close()
    # a café
    s.set(nets=[['192.168.1.10', 'aabbccddee01']]); s.until(lambda st: st['net'] == 'ok'); time.sleep(.3); s.set(nets=[['192.168.1.10', 'aabbccddee02']]); c('the PC is in a new network and asks about it', s.until(lambda st: st['net'] == 'ask'), s.state['net']); p.g.reload(); c('  … that keeps out nobody who comes from afar', on(p, 20000) and len(far(s)) == 1, state(p)); s.win.send('{"t":"net","v":false}'); s.until(lambda st: st['net'] == 'no'); p.g.reload(); c('  … nor does a no', on(p, 20000) and len(far(s)) == 1, state(p)); s.set(nets=[])
    # the page has moved
    me = p.ev('info.me.id'); n = len(s.state['devices']); w.door.stop(); w.door = w.net.door(moved='http://localhost:8091/'); there = within('ck-phone', lambda: Door(8091, 'ws://203.0.113.10:8787', w.net.STUN)); p.g.goto('about:blank'); p.g.goto(w.door.url)
    for _ in range(6):      # the page of the last time is shown at once, the new one counts from the next time on
        p.wait(1500)
        if ':8091' in p.g.url: break
        try: p.g.reload()
        except Exception: pass      # it was on its way to the new address already
    c('the page has moved: its phones go along, without a question', p.until("location.port === '8091' && !!document.getElementById('app') && app.classList.contains('on')", 30000) and not s.state['remote']['ask'] and p.ev('info.me.id') == me and len(s.state['devices']) == n, (p.g.url, s.state['remote'], state(p))); p.g.reload(); c('  … and stay there', on(p, 20000) and ':8091' in p.g.url, p.g.url); there.stop()
    c('no page errors', not errors(p), errors(p)[:3]); w.end()
    # no UDP, as in some companies
    w = Place(pw); sh('ip netns exec ck-r-phone iptables -I FORWARD -p udp -j DROP'); p = w.phone(invitation(w.pc), standalone=True); letin(w.pc, p); t0 = time.time(); c('a network that lets nothing but web pages through: it says that there is no direct way', says(p, 'no direct connection', 25000), state(p)); print('      after', round(time.time() - t0, 1), 's'); w.end()
def six(pw):
    """IPv6. Both routers give every IPv4 connection another address, so that way nobody gets through. By IPv6 every device has an address of its own, and the routers only let answers in."""
    if not os.path.exists('/proc/net/if_inet6'): print('      (this machine has no IPv6, so that is not tried)'); return
    w = Place(pw, v6=True, strict=('pc', 'phone')); s = w.pc; p, same = w.let(standalone=True); c('IPv6: in, where IPv4 finds no way', same and len(far(s)) == 1, (state(p), s.state['phones'])); log = open(s.home + '/cookimote.log').read(); print('     ', [l[26:] for l in log.split('\n') if 'addresses here' in l]); p.g.reload(); c('  … and again at once', on(p), state(p)); c('no page errors', not errors(p), errors(p)[:3]); w.end()
def s_until(f, sec):
    e = time.time() + sec
    while time.time() < e:
        if f(): return True
        time.sleep(.1)
    return bool(f())

def older(pw):
    """From an older version to this one and back. COOKIMOTE_OLDER is a folder with cookimote-3.1.0 and others in it; without it this is left out. tests/windows/updating.py does the same with the files people have."""
    import common, glob; there = sorted(glob.glob(os.environ.get('COOKIMOTE_OLDER', '-') + '/cookimote-3*')); real = common.EXE; THIS, THAT = "info.build === 'this'", "info.build !== 'this'"
    for exe in there:
        v = exe.rsplit('-', 1)[1]; common.EXE = exe; w = Place(pw, on=False, live=False); s = w.pc; w.net.go('home'); time.sleep(1)
        def has(p, what):
            try: return p.until(f"typeof live !== 'undefined' && live && {what}", 60000)
            except TimeoutError: return False
        told = lambda *l: (s.state['phones'], s.state['remote'], [state(p) for p in l])
        def put(e, **k):
            nonlocal s; s.p.kill(); s.p.wait(); common.EXE = e; s = w.pc = w.net.pc(on=False, home=s.home, live=False, **k)
        s.win.send('{"t":"remote","v":true}'); s.until(lambda st: st['remote']['up'], 10); s.win.send('{"t":"invite","id":""}'); s.until(lambda st: st['remote']['invite']); time.sleep(.3)
        f = w.phone(s.get('/test/invite')['u']); letin(s, f); c(f'{v}: a phone with remote access', on(f), state(f)); f.wait(700); f.ev('closeSheet()'); f.wait(600); f.ev('closeSheet()'); f.ev("ask({ t: 'skin', v: 'oven' }); 0"); f.wait(1500); f.ev("store.set('add', 1); addSheet(''); 0"); f.until("location.hash.startsWith('#m=')", 16000); i = w.phone(f.g.url, standalone=True); c(f'{v}: its icon', on(i), state(i)); f.ev('closeSheet()')
        h = Phone(pw, s, url=s.link(), browser=w.b, standalone=False).on(); h.ev("store.set('add', 1)"); h.wait(900); h.ev('closeSheet()'); h.wait(300); l = Phone(pw, s, url=h.g.url, browser=w.b, standalone=True).on(); names = sorted(d['name'] for d in s.state['devices']); print('     ', names)
        put(real, env={'COOKIMOTE_BUILD': 'this'})
        c(f'{v} → this one: the phone with remote access is back by itself', has(f, THIS), told(f)); c('  … and its icon', has(i, THIS), told(i)); c('  … and the icon that was made from the address at home, which stays there', has(l, THIS) and l.ev('way.home'), l.g.url)
        c('  … the page at the address at home is back too, and goes to the page that works everywhere', has(h, THIS + ' && !way.home'), h.g.url); c('  … nobody is asked anything', not s.state['remote']['ask']); c('  … the same phones, the same theme', sorted(d['name'] for d in s.state['devices']) == names and s.state['skin'] == 'oven', (s.state['devices'], s.state['skin']))
        # an icon that is made now
        h.until("location.hash.startsWith('#m=')", 16000); n = w.phone(h.g.url, standalone=True); c('  … a new icon works', on(n) and not s.state['remote']['ask'], state(n))
        w.net.go('wifi'); c('  … all of them from another network too', all(has(p, "info.road === 'far'") for p in (f, i, h, n)), told(f, i, h, n))
        put(exe); c(f'back to {v}: the phone with remote access is in', has(f, THAT), told(f)); c('  … its icon', has(i, THAT), told(i)); c('  … and what was made meanwhile: the page', has(h, THAT), told(h)); c('  … and the new icon', has(n, THAT), told(n)); w.net.go('home'); c('  … and the icon from the address at home', has(l, THAT), l.g.url); c('  … with the same phones', sorted(d['name'] for d in s.state['devices']) == names, s.state['devices'])
        put(real, env={'COOKIMOTE_BUILD': 'this'}); c('this one once more: all are in', all(has(p, THIS) for p in (f, i, h, n, l)), told(f, i, h, n, l)); c('no page errors', not any(errors(p) for p in (f, i, h, n, l)), [errors(p)[:2] for p in (f, i, h, n, l)]); w.end(); common.EXE = real
    if not there: print('      (no older version here, so that is not tried)')

# What a WebSocket can come to: held back for ever, as iCloud Private Relay does it on an iPhone, refused at once, and one that opens when nobody waits for it any more.
LINES = dict(held="window.LINES=0;window.WebSocket=class{constructor(){LINES++;this.readyState=0}send(){}close(){}}", refused="window.LINES=0;window.WebSocket=class{constructor(){LINES++;this.readyState=0;setTimeout(()=>{this.readyState=3;this.onclose&&this.onclose({})},30)}send(){}close(){}}",
    late="window.LINES=0;(()=>{const W=WebSocket;window.WebSocket=class{constructor(u){LINES++;this.readyState=0;setTimeout(()=>{if(this.over)return;const w=this.w=new W(u);w.onopen=()=>{this.readyState=1;this.onopen&&this.onopen()};w.onmessage=e=>this.onmessage&&this.onmessage(e);w.onclose=()=>{this.readyState=3;this.onclose&&this.onclose({})}},LATE)}send(m){this.w.send(m)}close(){this.over=true;this.w&&this.w.close()}}})()")
def plain(pw):
    """A phone whose browser gets no line to the introduction service, but every other page of the internet."""
    w = Place(pw); s = w.pc; asked = []
    for n, js in (('held back', LINES['held']), ('refused', LINES['refused'])):
        p = w.phone('about:blank', standalone=True); p.c.add_init_script(js); p.g.on('request', lambda r: r.method == 'POST' and asked.append(r.url)); asked.clear(); p.g.goto(invitation(s)); same = letin(s, p); t0 = time.time(); ok = on(p)
        c(f'a line that is {n}: the phone asks by plain requests, and the PC still asks with the same number', same and ok and p.ev('LINES') > 0 and len(asked) >= 1, (state(p), asked)); c('  … and it is a phone like any other', s.until(lambda st: far(s)) and p.ev("info.road") == 'far', s.state['phones'])
        p.wait(600); p.ev('closeSheet()'); p.wait(500); s.clear(); p.drag([(80, 300, 200, 340)], steps=9); c('  … the touchpad works', len(s.log('move')) > 4, len(s.log('move'))); asked.clear(); t0 = time.time(); p.g.reload(); ok = on(p); t = time.time() - t0; c('  … opened once more it does not wait for the line first', ok and t < 1.6 and len(asked) >= 1, (round(t, 2), asked, state(p)))
        p.ev('lost()'); t0 = time.time(); p.wait(100); ok = on(p); c('  … nor after the connection broke', ok and time.time() - t0 < 1.6, round(time.time() - t0, 2)); c('  … no page errors', not errors(p), errors(p)[:3]); p.close(); s.until(lambda st: not st['phones'])
    for ms, plain in ((900, False), (2600, True)):
        p = w.phone('about:blank', standalone=True); p.c.add_init_script(LINES['late'].replace('LATE', str(ms))); p.g.on('request', lambda r: r.method == 'POST' and asked.append(r.url)); asked.clear(); p.g.goto(invitation(s)); same = letin(s, p); c(f'a line that opens after {ms / 1000} s: ' + ('nobody waits for it' if plain else 'it is enough'), same and on(p) and bool(asked) == plain, (state(p), asked)); p.close(); s.until(lambda st: not st['phones'])
    # And when there is nothing at all, it still says so.
    p = w.phone('about:blank', standalone=True); p.c.add_init_script(LINES['held']); p.g.goto(invitation(s)); letin(s, p); on(p); w.hub.stop(); p.g.reload(); c('the service is not there at all: it says so', says(p, "The connection service isn't answering", 30000), state(p)); w.hub.start(); c('  … and it is in once it is back', on(p, 40000), state(p)); w.end()
PARTS = dict(plain=plain, way=way, house=house, more=more, six=six, everything=everything, screen=screen, files=files, breaks=breaks, fails=fails, taken=taken, strangers=strangers, pages=pages, older=older)
if __name__ == '__main__':
    with sync_playwright() as pw:
        for n in sys.argv[1:] or PARTS:
            print('--', n, flush=True); PARTS[n](pw)
    c.end()
