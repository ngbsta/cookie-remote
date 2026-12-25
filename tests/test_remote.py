"""Remote access from one end to the other. The PC and the phone are in networks of their own, each behind a router as they stand in homes, and between them is an internet
with nothing in it but the introduction service (Cloudflare's own runtime) and two servers that tell an address. Needs root, for the networks, and MINIFLARE (tests/hub.mjs).
    python3 test_remote.py [part ...]"""
from far import *
from common import Check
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

PARTS = dict(way=way, everything=everything)
if __name__ == '__main__':
    with sync_playwright() as pw:
        for n in sys.argv[1:] or PARTS:
            print('--', n, flush=True); PARTS[n](pw)
    c.end()
