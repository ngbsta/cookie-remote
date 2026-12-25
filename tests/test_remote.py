"""Remote access from one end to the other. The PC and the phone are in networks of their own, each behind a router as they stand in homes, and between them is an internet
with nothing in it but the introduction service (Cloudflare's own runtime) and two servers that tell an address. Needs root, for the networks, and MINIFLARE (tests/hub.mjs).
    python3 test_remote.py [part ...]"""
from far import *
from common import Check, SAFEL
from client import Ws
import hashlib, urllib.request
c = Check(); GO = "() => !!document.getElementById('app') && document.getElementById('app').classList.contains('on')"
def state(p): return p.ev("() => document.getElementById('app') ? app.className + ' | ' + $('lostt').textContent + ' | ' + $('lostb').textContent : document.body.innerText")
def on(p, ms=15000):
    try: p.until(GO, ms); return True
    except TimeoutError: return False
def says(p, t, ms=15000):
    try: p.shows(t, ms); return True
    except TimeoutError: return False
def letin(s, p):
    """The number on both sides, and yes in the window."""
    ok = s.until(lambda st: st['remote']['ask'], 10); n = (s.state['remote']['ask'] or {}).get('n', '-'); same = ok and says(p, n, 5000); s.win.send('{"t":"allow","v":true}'); return same
def far(s): return [x for x in s.state['phones'] if x['road'] == 'far']
def errors(p): return [e for e in p.errors if 'net::ERR' not in e and 'WebSocket connection' not in e]
class Place:
    """Networks, both parts on the internet, a PC and a browser."""
    def __init__(s, pw, on=True, hub={}, env={}, **net):
        s.net = Net(**net); s.hub = s.net.hub(**hub); s.door = s.net.door(); s.pc = s.net.pc(on=on, env=env); s.b = s.net.browser(pw); s.pw = pw
    def phone(s, url, **k): return Far(s.pw, s.pc, url, browser=s.b, **k)
    def let(s, **k): p = s.phone(invitation(s.pc), **k); same = letin(s.pc, p); assert on(p), state(p); return p, same
    def end(s): s.b.close(); s.pc.stop(); s.hub.stop(); s.door.stop(); s.net.close()

def way(pw):
    """How a phone gets in, and what others see of that."""
    w = Place(pw, on=False); s = w.pc; w.net.listen(); time.sleep(1.5)
    c('it is there, and switched off', s.state['remote'] == dict(on=False, up=False, off=[], old=False, invite=None, ask=None), s.state['remote']); c('  … and as long as it is off, nothing goes out', not w.net.said, w.net.said[:3])
    s.win.send('{"t":"invite","id":""}'); time.sleep(.3); c('  … and nobody can be invited', not s.state['remote']['invite'])
    s.win.send('{"t":"remote","v":true}'); c('one switch, and it is there', s.until(lambda st: st['remote']['up'], 8), s.state['remote'])
    u = invitation(s); p = w.phone(u); ok = s.until(lambda st: st['remote']['ask'], 10); a = s.state['remote']['ask'] or {}
    c('somebody with the code from the window: the PC asks', ok and a['name'] == 'iPhone' and len(a['n']) == 4, a); c('  … and both show the same number', says(p, a['n'], 5000), state(p)); c('  … until then nobody is let in', not s.state['phones'] and not any(d['far'] for d in s.state['devices']))
    q = w.phone(u); c('a second one with the same code hears that it is used up', says(q, 'no longer valid'), state(q)); q.close(); c('  … and the PC still asks about the first', (s.state['remote']['ask'] or {}).get('n') == a['n'])
    s.win.send('{"t":"allow","v":false}'); c('no: it is not let in, and hears so', says(p, 'The PC said no'), state(p)); c('  … and is not on the list', len(s.state['devices']) == 1 and not far(s) and not s.state['devices'][0]['far'], s.state['devices']); p.g.reload(); p.wait(1200); c('  … nor does it try again', says(p, 'No PC', 3000), state(p)); p.close()
    t0 = time.time(); p = w.phone(invitation(s)); letin(s, p); t0 = time.time(); ok = on(p); c('yes: it is in', ok, state(p)); print('      after', round(time.time() - t0, 2), 's')
    c('it is on the list, from afar', s.until(lambda st: far(s) and any(d['far'] and d['name'] == 'iPhone 2' for d in st['devices'])), (s.state['phones'], s.state['devices'])); c('  … and among the events', [e['id'] for e in s.state['log'][:2]] == ['phone-far', 'far-new'], s.state['log'][:3])
    c('the address keeps nothing', '#' not in p.g.url and '?' not in p.g.url, p.g.url); c('  … and nothing readable is stored', p.ev("async () => { const db = await new Promise(r => { const q = indexedDB.open('cookimote'); q.onsuccess = () => r(q.result); }), l = await new Promise(r => { const q = db.transaction('pcs').objectStore('pcs').getAll(); q.onsuccess = () => r(q.result); }); return !l[0].ticket && !l[0].me.k.extractable && await crypto.subtle.exportKey('pkcs8', l[0].me.k).then(() => false, () => true) && !JSON.stringify(localStorage).includes(l[0].slot); }"))
    # What others see
    time.sleep(.5); names = [x.encode() for x in ('iPhone', p.ev('info.pc'))]; low = b'\n'.join(w.net.letters()); every = low + b'\n'.join(x[3] for x in w.net.said if x[0] == 'udp')
    # (The word iPhone is in the first line that any browser says to any server, so only the letters count.)
    c('the service in the middle reads no names, no addresses and no keys', len(low) > 3000 and not any(n in every for n in [*names, b'ice-ufrag', b'candidate:', b'192.168.1.10', b'10.0.0.10']), [n for n in names if n in every])
    p.ev("ask({ t: 'say', s: 'a secret word' })") if p.ev("typeof ask") == 'function' else None; p.wait(300); direct = [x for x in w.net.said if x[0] == 'udp' and 3478 not in (x[1][1], x[2][1])]; c('everything else goes directly, and is sealed', len(direct) > 20 and all(x[3][:1] and (x[3][0] < 4 or 19 < x[3][0] < 64) for x in direct) and not any(b'secret word' in x[3] for x in direct), len(direct)); c('  … between these two and nobody else', {x[1][0] for x in direct} == {'203.0.113.20', '203.0.113.30'}, {x[1][0] for x in direct})
    n = len(w.net.said); t0 = time.time(); p.g.reload(); ok = on(p); print('      again after', round(time.time() - t0, 2), 's'); c('opened once more it is in at once, without a question', ok and not s.state['remote']['ask'], state(p)); c('  … as the same phone', len(s.state['devices']) == 2, s.state['devices']); c('no page errors', not errors(p), errors(p)[:3])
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

PARTS = dict(way=way, everything=everything, screen=screen, breaks=breaks, fails=fails)
if __name__ == '__main__':
    with sync_playwright() as pw:
        for n in sys.argv[1:] or PARTS:
            print('--', n, flush=True); PARTS[n](pw)
    c.end()
