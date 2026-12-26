"""The screen while there is no connection, and the ways back from it: what the phone knows of a PC survives everything, a phone that was taken off the list may ask to come back, the six digits
work from anywhere, and somebody can leave a PC for another one. Needs root, for the networks, and MINIFLARE (tests/hub.mjs).
    python3 test_offline.py [part ...]"""
import test_remote as R
from test_remote import *
from client import Ws
c = R.c
KNOWN = "async () => { const db = await new Promise(r => { const q = indexedDB.open('cookimote'); q.onsuccess = () => r(q.result); }); return new Promise(r => { const q = db.transaction('pcs').objectStore('pcs').getAll(); q.onsuccess = () => r(q.result.map(p => ({ hub: p.hub, slot: p.slot || '', ticket: !!p.ticket, name: p.name || '', gone: !!p.gone, page: !!p.ui }))); }); }"
def known(p): return p.ev(KNOWN)
def title(p): return p.ev("() => { const e = document.getElementById('lostt'); return e && e.checkVisibility() ? e.textContent.replace(/[\\u00a0\\u2060]/g, m => m === '\\u00a0' ? ' ' : '') : ''; }")
def shows(p, t, ms=15000):
    """The title of the screen."""
    e = time.time() + ms / 1000
    while time.time() < e:
        try:
            if title(p) == t: return True
        except Exception as x:
            if 'context was destroyed' not in str(x) and 'navigation' not in str(x): raise
        p.wait(40)
    return False
def buttons(p): return p.ev("() => [...document.querySelectorAll('#lost button, #lost a, #code')].filter(e => e.checkVisibility()).map(e => e.dataset.do || e.id || 'home')")
def press(p, what, ms=6000): p.g.locator(f'#losto [data-do={what}]').first.click(timeout=ms)
def txt(p, i): return p.ev("i => document.getElementById(i).textContent", i)
def rows(p): return p.ev("() => [...document.querySelectorAll('#losto .dev')].map(e => [e.querySelector('b').textContent, e.querySelector('.dn span').textContent])")
def digits(s):
    """What the window shows once somebody has asked for a code."""
    was = (s.state.get('code') or {}).get('d'); s.win.send('{"t":"code"}'); ok = s.until(lambda st: st['code'] and st['code']['d'] != was, 5); assert ok, s.state.get('code'); time.sleep(.5); return s.state['code']['d']
def types(p, d): p.g.locator('#code').fill(''); p.g.locator('#code').press_sequentially(d)
def fault(p, t, ms=12000): return p.until(f"() => document.getElementById('codee').textContent.replace(/\\u2060/g, '').startsWith({json.dumps(t)})", ms)
def fine(p, n=''): c('no page errors' + n, not errors(p), errors(p)[:3])
AWAY, GONE, USED, NEW, ASKS, NO = 'LIVING-ROOM-PC is offline', 'Pairing removed', 'This invitation has expired', 'New connection', 'Waiting for approval', 'Access request denied'

def records(pw):
    """What a phone knows of a PC is never given up, whatever link somebody opens and whatever the PC says."""
    w = Place(pw); s = w.pc; w.net.go('home'); time.sleep(1); u = invitation(s); p = w.phone(u); assert on(p), state(p); p.wait(800); a = known(p); c('paired once', len(a) == 1 and a[0]['slot'] and a[0]['name'] == 'LIVING-ROOM-PC', a)
    p.g.goto('about:blank'); p.g.goto(u); c('the same QR code again, with the PC on: straight in', on(p) and known(p) == a and not s.state['remote']['ask'], (state(p), known(p))); c('  … as the same phone', len(s.state['devices']) == 2, s.state['devices'])
    v = invitation(s); p.g.goto('about:blank'); p.g.goto(v); c('a new one, which it does not need: its own key counts', on(p) and known(p)[0]['slot'] == a[0]['slot'] and len(s.state['devices']) == 2, known(p)); q = w.phone(v); c('  … and the invitation is still good for somebody else', on(q) and known(q)[0]['slot'] != a[0]['slot'], state(q)); q.close()
    s.p.kill(); s.p.wait(); p.g.goto('about:blank'); p.g.goto(u); c('the same with the PC off: it says that the PC is offline', shows(p, AWAY), title(p)); c('  … and everything it knows is still there', known(p)[0]['slot'] == a[0]['slot'] and known(p)[0]['page'], known(p)); c('  … with a button for another try, the address at home and a new connection', buttons(p) == ['again', 'home', 'new'], buttons(p)); c('  … it says when it tries again', p.until("/^(Next attempt: \\d+.s|Trying)$/.test(document.getElementById('lostw').textContent)", 5000))
    s = w.pc = w.net.pc(home=s.home); c('  … and is back by itself, without a code', on(p, 40000), state(p)); fine(p); p.close()
    # an old link on a phone that knows nothing
    q = w.phone(u); c('a used QR code on another phone: it has expired', shows(q, USED), title(q)); c('  … with a way on', buttons(q) == ['new'] and 'connect to a saved' not in q.text(), (buttons(q), q.text())); c('  … nothing of it is kept', not known(q), known(q)); q.close()
    fine(q); w.end()

def gone(pw):
    """Taken off the list at the PC: the phone keeps its key, and may ask to come back."""
    w = Place(pw); s = w.pc; w.net.go('home'); time.sleep(1); p = w.phone(invitation(s)); assert on(p), state(p); p.wait(600); p.ev("ask({ t: 'name', v: 'Kitchen' })"); s.until(lambda st: any(d['name'] == 'Kitchen' for d in st['devices'])); a = known(p); ids = lambda: [d['id'] for d in s.state['devices']]; mine = p.ev('info.me.id')
    p.until("location.hash.startsWith('#m=')", 16000); link = p.g.url; k = w.phone(link, standalone=True); assert on(k), state(k); k.wait(500); c('the icon is in as the same device', ids().count(mine) == 1 and len(ids()) == 2, s.state['devices'])
    def remove(): s.win.send(json.dumps({'t': 'remove', 'id': mine})); return s.until(lambda st: mine not in [d['id'] for d in st['devices']])
    remove(); c('taken off the list: both say so', shows(p, GONE) and shows(k, GONE), (title(p), title(k))); c('  … with two ways back', buttons(k) == ['beg', 'new'], buttons(k)); c('  … and both still have their key', known(p)[0]['slot'] == a[0]['slot'] and known(p)[0]['gone'], known(p))
    k.g.goto('about:blank'); k.g.goto(link); c('the icon is opened anew, with its used invitation in the address: the same screen', shows(k, GONE) and buttons(k) == ['beg', 'new'], (title(k), buttons(k))); c('  … nobody was asked anything by that', not s.state['remote']['ask'])
    # yes
    press(k, 'beg'); ok = s.until(lambda st: st['remote']['ask'], 10); q = s.state['remote']['ask'] or {}; c('it asks to come back: the window says who, by the name it had', ok and q['name'] == 'Kitchen' and q.get('back') is True, q); c('  … both show the same number', shows(k, ASKS) and k.ev("document.querySelector('#lostn b').textContent") == q.get('n') and k.ev("document.querySelector('#lostn .hear').textContent") == ' '.join(q.get('n', '')), (title(k), txt(k, 'lostn')))
    c('  … and names the PC', 'LIVING-ROOM-PC' in k.ev("document.getElementById('lostb').textContent")); s.win.send(json.dumps({'t': 'allow', 'v': True, 'n': q.get('n')})); c('yes: it is in', on(k), state(k)); c('  … on the list under its old name, as the same device', [d['name'] for d in s.state['devices'] if d['id'] == mine] == ['Kitchen'], s.state['devices']); c('  … the window notes it', any(e['id'] == 'far-back' and e['a'] == ['Kitchen'] for e in s.state['log']), s.state['log'][:3])
    p.g.reload(); c('the browser of the same phone was not asked about: it has to ask for itself', shows(p, GONE), title(p)); press(p, 'beg'); s.until(lambda st: st['remote']['ask'], 10); s.win.send('{"t":"allow","v":true}'); c('  … and then belongs to the same device', on(p) and len(ids()) == 2, s.state['devices']); k.g.reload(); c('opened again: in at once', on(k), state(k))
    # nobody answers, and it asks again and again
    remove(); shows(k, GONE); press(k, 'beg'); s.until(lambda st: st['remote']['ask'], 10); n = s.state['remote']['ask']['n']; press(k, 'stop'); c('it takes the question back: the window stops asking', s.until(lambda st: not st['remote']['ask'], 6) and shows(k, GONE), (s.state['remote'], title(k)))
    press(k, 'beg'); c('at once again: it has to wait, and says how long', shows(k, GONE) and k.until("/not answered.*\\d+ s/.test(document.getElementById('lostw').textContent.replace(/\\u00a0/g, ' '))", 8000), txt(k, 'lostw')); c('  … and the window stays quiet', not s.state['remote']['ask'])
    press(p, 'beg'); c('  … also for the other place on the same phone', p.until("/not answered/.test(document.getElementById('lostw').textContent)", 8000) and not s.state['remote']['ask'])
    j = json.load(open(s.home + '/settings.json'))['remote']['gone']; c('the PC remembers how often', [g['asked'] for g in j if g['slot'] == known(k)[0]['slot']] == [1] and all(g['name'] == 'Kitchen' for g in j if g['device'] == mine), [{x: g.get(x) for x in ('asked', 'name', 'shut')} for g in j])
    def later(**k_):
        s.p.kill(); s.p.wait(); f = s.home + '/settings.json'; j = json.load(open(f)); [g.update(again=0, **k_) for g in j['remote']['gone']]; json.dump(j, open(f, 'w')); n = w.net.pc(home=s.home); n.until(lambda y: y['remote']['up'], 20); return n
    # no
    s = w.pc = later(); press(k, 'beg'); s.until(lambda st: st['remote']['ask'], 12); q = s.state['remote']['ask'] or {}; s.win.send(json.dumps({'t': 'allow', 'v': False, 'n': q.get('n')})); c('no: it hears so', shows(k, NO), title(k)); c('  … and only a new connection is left', buttons(k) == ['new'], buttons(k)); c('  … it is not on the list', mine not in ids())
    k.g.reload(); shows(k, GONE); press(k, 'beg'); c('it asks once more: turned away without a question', shows(k, NO) and not s.state['remote']['ask'], title(k)); press(p, 'beg'); c('  … and so is every other place on that phone', shows(p, NO) and not s.state['remote']['ask'], title(p))
    p.g.goto('about:blank'); p.g.goto(invitation(s)); c('with a new invitation it is welcome', on(p) and len(ids()) == 2, (state(p), s.state['devices'])); c('  … and has only one entry for this PC', len(known(p)) == 1 and not known(p)[0]['gone'], known(p)); s.win.send(json.dumps({'t': 'remove', 'id': p.ev('info.me.id')})); shows(p, GONE); press(p, 'beg'); c('taken off once more: it may ask, as it was let in anew in between', s.until(lambda st: st['remote']['ask'], 10), s.state['remote']); s.win.send('{"t":"allow","v":false}')
    # taken off by a version that kept no names
    f = s.home + '/settings.json'; time.sleep(.5); s.p.kill(); s.p.wait(); j = json.load(open(f)); j['remote']['gone'] = [{x: g[x] for x in ('slot', 'key', 'until')} for g in j['remote']['gone']]; json.dump(j, open(f, 'w')); s = w.pc = w.net.pc(home=s.home); s.until(lambda y: y['remote']['up'], 20); k.g.reload(); shows(k, GONE); press(k, 'beg'); c('taken off by 3.1: it can ask all the same, only without a name', s.until(lambda st: st['remote']['ask'], 10) and s.state['remote']['ask']['name'] == 'Phone', s.state['remote']); s.win.send('{"t":"allow","v":true}'); c('  … and comes back', on(k), state(k)); fine(k); fine(p); w.end()

def code(pw):
    """The six digits, typed on the screen of the phone, wherever that is."""
    w = Place(pw); s = w.pc; w.net.go('home'); time.sleep(1); ids = lambda: [d['id'] for d in s.state['devices']]; q = w.phone(invitation(s)); assert on(q), state(q); q.until("location.hash.startsWith('#m=')", 16000); link = q.g.url
    k = w.phone(link, standalone=True); on(k); k.close(); q.close(); time.sleep(1)
    # an icon whose records are gone, and whose address holds an invitation that was used long ago
    k = w.phone(link, standalone=True); c('an icon that has lost everything, with its used invitation: it has expired', shows(k, USED), title(k)); c('  … and nobody is told to delete it', 'Remove this icon' not in k.text() and buttons(k) == ['new'], k.text())
    press(k, 'new'); c('a new connection: the field has the keyboard at once', shows(k, NEW) and k.ev("document.activeElement.id") == 'code', k.ev("document.activeElement.id")); n = len(ids()); d = digits(s); t0 = time.time(); types(k, d); c('the digits from the window: in, without a question, as it is at home', on(k) and not s.state['remote']['ask'], state(k)); print('      after', round(time.time() - t0, 2), 's'); c('  … as a new device', len(ids()) == n + 1, s.state['devices']); c('  … the code is used up', not s.state['code'], s.state['code'])
    k.g.goto('about:blank'); k.g.goto(link); c('  … opened again, with the same address: in at once', on(k) and len(known(k)) == 1, (state(k), known(k))); fine(k)
    # wrong, too old, again and again
    p = w.phone(w.door.url); c('a phone that knows no PC begins with the digits, and there is no way back from there', shows(p, NEW) and buttons(p) == ['code'], buttons(p)); d = digits(s); bad = d[:2] + ('0000' if d[2:] != '0000' else '1111'); types(p, bad); c('wrong digits: it says so', fault(p, 'The code is wrong or has expired')); c('  … and the window shows other ones', s.until(lambda st: st['code'] and st['code']['d'] != d, 4), s.state['code']); c('  … for the rest of the same time', (s.state['code'] or {}).get('left', 999) < 180); c('  … and the PC writes it down', any(e['id'] == 'wrong-key' for e in s.state['log']), s.state['log'][:2])
    types(p, d); c('the ones from before are worth nothing any more', fault(p, 'The code is wrong or has expired')); d = s.state['code']['d']; types(p, d); c('somebody guessed: now the window asks, even in this house', s.until(lambda st: st['remote']['ask'], 12) and shows(p, ASKS), (s.state['remote'], title(p))); a = s.state['remote']['ask'] or {}; c('  … with the same number on both', p.ev("document.querySelector('#lostn b').textContent") == a.get('n')); c('  … it knows already what the PC is called', 'LIVING-ROOM-PC' in p.text()); press(p, 'stop'); c('  … taken back: back to the digits', shows(p, NEW) and s.until(lambda st: not st['remote']['ask'], 30) and not known(p), (title(p), known(p)))
    d = digits(s)
    for i in range(3): d = s.state['code']['d']; types(p, d[:2] + ('0000' if d[2:] != '0000' else '1111')); fault(p, 'The code is wrong'); s.until(lambda st: st['code'] and st['code']['d'] != d, 4); p.wait(300)
    d = s.state['code']['d']; types(p, d); c('four times in a row: it has to wait, with the seconds', fault(p, 'Too many wrong attempts. Try again in ') and 20 < int(re_num(txt(p, 'codee'))) < 62, txt(p, 'codee')); c('  … and the right digits are not used up by that', s.state['code'] and s.state['code']['d'] == d, s.state['code']); x = re_num(txt(p, 'codee')); p.wait(2100); c('  … it counts down', re_num(txt(p, 'codee')) < x); fine(p); p.close()
    # somewhere else
    s = w.pc = again(w, s); w.net.go('wifi'); time.sleep(1); p = w.phone(w.door.url); shows(p, NEW); types(p, digits(s)); c('typed in another network: the window asks', s.until(lambda st: st['remote']['ask'], 15) and shows(p, ASKS), (s.state['remote'], title(p))); s.win.send('{"t":"allow","v":true}'); c('  … yes: in', on(p), state(p)); fine(p); p.close()
    # too old: the window has closed the code
    w.net.go('home'); time.sleep(1); p = w.phone(w.door.url); shows(p, NEW); d = digits(s); s.p.kill(); s.p.wait(); s = w.pc = w.net.pc(home=s.home); types(p, d); c('digits that no window shows any more: wrong or expired', fault(p, 'The code is wrong or has expired'))
    # a PC that knows nothing of rooms, as those until 3.1: its digits only work at its address
    w.hub.stop(); types(p, '123456'); c('without the introduction service: it says what is missing', fault(p, "The connection service isn't answering")); w.hub.start(); w.net.go('none'); types(p, '123456'); c('  … and without the internet too', fault(p, 'This phone has no internet')); w.net.go('home'); s.until(lambda y: y['remote']['up'], 40)
    # another device is there already
    q = w.phone(link, standalone=True); shows(q, USED) or on(q); press(q, 'new'); types(q, digits(s)); on(q); types(p, digits(s)); c('with another device connected there are digits as well', on(p) and len([x for x in s.state['phones']]) == 2, (state(p), s.state['phones'])); fine(q); p.close(); q.close(); w.end()
def re_num(s): import re; return float(re.search(r'(\d+) s', s.replace('\u00a0', ' '))[1])
def again(w, s): s.p.kill(); s.p.wait(); n = w.net.pc(home=s.home); n.until(lambda y: y['remote']['up'], 20); return n

PARTS = dict(records=records, gone=gone, code=code)
if __name__ == '__main__':
    with sync_playwright() as pw:
        for n in sys.argv[1:] or PARTS: print('----', n, flush=True); PARTS[n](pw)
    c.end()
