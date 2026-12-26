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
def fault(p, t, ms=20000):
    try: return p.until(f"() => document.getElementById('codee').textContent.replace(/\\u2060/g, '').startsWith({json.dumps(t)})", ms)
    except TimeoutError: print('      it says', repr(txt(p, 'codee')), p.errors[-2:]); return False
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
    press(k, 'new'); c('a new connection: the QR code or the digits, and no keyboard in front of them', shows(k, NEW) and buttons(k) == ['code', 'scan', 'back'] and k.ev("document.activeElement.id") != 'code', buttons(k)); n = len(ids()); d = digits(s); t0 = time.time(); types(k, d); c('the digits from the window: in, without a question, as it is at home', on(k) and not s.state['remote']['ask'], state(k)); print('      after', round(time.time() - t0, 2), 's'); c('  … and the PC knows it again', len(ids()) == n, s.state['devices']); c('  … the code is used up', not s.state['code'], s.state['code'])
    k.g.goto('about:blank'); k.g.goto(link); c('  … opened again, with the same address: in at once', on(k) and len(known(k)) == 1, (state(k), known(k))); fine(k)
    # wrong, too old, again and again
    p = w.phone(w.door.url); c('a phone that knows no PC begins with the digits, and there is no way back from there', shows(p, NEW) and buttons(p) == ['code', 'scan'], buttons(p)); d = digits(s); bad = d[:2] + ('0000' if d[2:] != '0000' else '1111'); types(p, bad); c('wrong digits: it says so', fault(p, 'The code is incorrect or has expired')); c('  … and the window shows other ones', s.until(lambda st: st['code'] and st['code']['d'] != d, 4), s.state['code']); c('  … for the rest of the same time', (s.state['code'] or {}).get('left', 999) < 180); c('  … and the PC writes it down', any(e['id'] == 'wrong-key' for e in s.state['log']), s.state['log'][:2])
    types(p, d); c('the ones from before are worth nothing any more', fault(p, 'The code is incorrect or has expired')); d = s.state['code']['d']; types(p, d); c('somebody guessed: now the window asks, even in this house', s.until(lambda st: st['remote']['ask'], 12) and shows(p, ASKS), (s.state['remote'], title(p))); a = s.state['remote']['ask'] or {}; c('  … with the same number on both', p.ev("document.querySelector('#lostn b').textContent") == a.get('n')); c('  … it knows already what the PC is called', 'LIVING-ROOM-PC' in p.text()); press(p, 'stop'); c('  … taken back: back to the digits', shows(p, NEW) and s.until(lambda st: not st['remote']['ask'], 30) and not known(p), (title(p), known(p)))
    digits(s)
    for i in range(2): d = s.state['code']['d']; types(p, d[:2] + ('0000' if d[2:] != '0000' else '1111')); fault(p, 'The code is incorrect'); s.until(lambda st: st['code'] and st['code']['d'] != d, 4); p.wait(300)
    d = s.state['code']['d']; types(p, d); c('three times in a row: it has to wait, with the seconds', fault(p, 'Too many incorrect attempts. Try again in ') and 20 < re_num(txt(p, 'codee')) < 32, txt(p, 'codee')); c('  … and the right digits are not used up by that', s.state['code'] and s.state['code']['d'] == d, s.state['code']); x = re_num(txt(p, 'codee')); p.wait(2100); c('  … it counts down', re_num(txt(p, 'codee')) < x); fine(p); p.close()
    # somewhere else
    s = w.pc = again(w, s); w.net.go('wifi'); time.sleep(1); p = w.phone(w.door.url); shows(p, NEW); types(p, digits(s)); c('typed in another network: the window asks', s.until(lambda st: st['remote']['ask'], 15) and shows(p, ASKS), (s.state['remote'], title(p))); s.win.send('{"t":"allow","v":true}'); c('  … yes: in', on(p), state(p)); fine(p); p.close()
    # too old: the window has closed the code
    w.net.go('home'); time.sleep(1); p = w.phone(w.door.url); shows(p, NEW); d = digits(s); s.p.kill(); s.p.wait(); s = w.pc = w.net.pc(home=s.home); types(p, d); c('digits that no window shows any more: wrong or expired', fault(p, 'The code is incorrect or has expired'))
    # a PC that knows nothing of rooms, as those until 3.1: its digits only work at its address
    w.hub.stop(); types(p, '123456'); c('without the introduction service: it says what is missing', fault(p, "The connection service is not responding")); w.hub.start(); w.net.go('none'); types(p, '123456'); c('  … and without the internet too', fault(p, 'This phone has no internet')); w.net.go('home'); s.until(lambda y: y['remote']['up'], 40)
    # another device is there already
    q = w.phone(link, standalone=True); shows(q, USED) or on(q); press(q, 'new'); types(q, digits(s)); on(q); types(p, digits(s)); c('with another device connected there are digits as well', on(p) and s.until(lambda st: len(st['phones']) > 1, 30), (state(p), s.state['phones'])); fine(q); p.close(); q.close(); w.end()
def calls(w, hub):
    """How often somebody has knocked for this PC at the introduction service."""
    return len({x[1] for x in w.net.said if x[0] == 'tcp' and x[3].startswith(b'GET /1/' + hub.encode() + b'/')})      # every packet passes here more than once
def two(pw, w):
    """A phone that knows two PCs."""
    a = w.pc; b = w.net.pc(2771); b.set(name='OFFICE-PC'); w.net.go('home'); time.sleep(1); p = w.phone(invitation(a)); assert on(p), state(p); p.wait(500); p.g.goto('about:blank'); p.g.goto(invitation(b)); assert on(p) and p.ev('info.pc') == 'OFFICE-PC', state(p); p.wait(500); return a, b, p
def cut(pw):
    """Two PCs: from one to the other, none for now, and which one comes up when."""
    w = Place(pw); w.net.listen(); a, b, p = two(pw, w); hub = {x['name']: x['hub'] for x in known(p)}; c('a phone that knows two PCs', sorted(hub) == ['LIVING-ROOM-PC', 'OFFICE-PC'], known(p)); menu = lambda: p.ev("[...document.querySelectorAll('#conn button')].map(e => e.textContent)"); is_ = lambda n: p.until(f"typeof live === 'boolean' && live && info.pc === '{n}'", 20000)
    p.g.reload(); c('opened again: the one that was used last comes up by itself', is_('OFFICE-PC'), state(p))
    p.wait(700); p.tap('#st'); p.wait(200); c('a tap on "Connected": a small menu', menu() == ['Switch to LIVING-ROOM-PC', 'Disconnect'] and p.ev("$('st').getAttribute('aria-expanded')") == 'true', menu()); b.clear(); p.tap((190, 600)); p.wait(300); c('  … a tap beside it only closes it', menu() == [] and not b.log(), (menu(), b.log()))
    p.tap('#st'); p.wait(200); p.tap('#conn button'); c('  … to the other PC', is_('LIVING-ROOM-PC') and b.until(lambda st: not st['phones'], 8), (state(p), b.state['phones'])); p.g.reload(); c('  … which comes up from now on', is_('LIVING-ROOM-PC'), state(p))
    # none for now
    p.wait(700); p.tap('#st'); p.wait(200); p.tap('#conn button:last-child'); c('disconnected: it says so', shows(p, 'Session ended') and buttons(p) == ['again', 'to', 'new'], (title(p), buttons(p))); c('  … the PC sees that it is gone', a.until(lambda st: not st['phones'], 8), a.state['phones']); c('  … and it stays on the list', len(a.state['devices']) == 2, a.state['devices']); c('  … the other one is there, and it says so', p.until("document.querySelector('#losto .dev .dn span').textContent === 'Online'", 6000) and rows(p) == [['OFFICE-PC', 'Online']], rows(p))
    n = calls(w, hub['OFFICE-PC']); p.ev("wake(); lost(); dispatchEvent(new Event('online')); 0"); p.wait(6000); c('nothing connects by itself', not p.ev('live') and title(p) == 'Session ended' and not a.state['phones'], state(p)); c('  … nor is anybody asked again whether he is there', calls(w, hub['OFFICE-PC']) == n, (n, calls(w, hub['OFFICE-PC'])))
    press(p, 'again'); c('connect again: back at once', is_('LIVING-ROOM-PC'), state(p)); p.wait(500); p.ev('hangUp()'); shows(p, 'Session ended'); p.g.reload(); c('the page opened anew connects by itself', is_('LIVING-ROOM-PC'), state(p)); p.wait(500); p.ev('hangUp()'); shows(p, 'Session ended'); press(p, 'to'); c('from there to the other one', is_('OFFICE-PC'), state(p))
    # one of them is off
    p.wait(700); n = calls(w, hub['LIVING-ROOM-PC']); b.p.kill(); b.p.wait(); p.ev('lost(); 0'); c('its PC is gone: offline, by its name', shows(p, 'OFFICE-PC is offline', 20000), title(p)); c('  … the other one is there', p.until("document.querySelector('#losto .dev .dn span').textContent === 'Online'", 6000), rows(p)); p.wait(9000); c('  … which was asked exactly once, however often it tries', calls(w, hub['LIVING-ROOM-PC']) == n + 1, (n, calls(w, hub['LIVING-ROOM-PC'])))
    a.p.kill(); a.p.wait(); p.g.reload(); c('both are off, and the page is opened anew', shows(p, 'OFFICE-PC is offline', 20000), title(p)); c('  … the other one is not there either: with the last time it was', p.until("/^Offline, last connected: .*(ago|now)$/.test(document.querySelector('#losto .dev .dn span').textContent)", 8000) and p.ev("document.querySelector('#losto .dev').classList.contains('no')"), rows(p))
    w.pc = a = w.net.pc(home=a.home); a.until(lambda y: y['remote']['up'], 20); press(p, 'to'); c('  … it was switched on meanwhile: the line can be tapped all the same', is_('LIVING-ROOM-PC'), state(p)); fine(p)
    # at home, at the address of the PC
    q = Phone(pw, a, url=a.base + '/#t=' + a.get('/test/code?home=1')['u'].split('#t=')[1]); q.until("app.classList.contains('on')"); q.wait(600); q.ev('closeSheet()'); q.wait(400); q.tap('#st'); q.wait(200); c('at the local address the menu has only one line', q.ev("[...document.querySelectorAll('#conn button')].map(e => e.textContent)") == ['Disconnect']); q.tap('#conn button'); c('  … and the same words', shows(q, 'Session ended') and buttons(q) == ['again', 'new'], (title(q), buttons(q))); q.wait(5000); c('  … it stays like that', title(q) == 'Session ended'); press(q, 'again'); c('  … until somebody wants it back', q.until("live", 9000)); q.close(); w.end()
def re_num(s): import re; return float(re.search(r'(\d+) s', s.replace('\u00a0', ' '))[1])
def again(w, s): s.p.kill(); s.p.wait(); n = w.net.pc(home=s.home); n.until(lambda y: y['remote']['up'], 20); return n

def doors(pw):
    """The little page on the internet changes at a time of its own, and so does every PC. Phones that were paired with an older version of the one or the other stay paired, whichever is renewed first, and nobody
    is left without a button. COOKIMOTE_OLDER is a folder with cookimote-3.1.0 and others in it, and in src-3.1.0 what that one was made of; without it this is left out."""
    import common, glob; base = os.environ.get('COOKIMOTE_OLDER', '-'); real = common.EXE; was = base + '/src-3.1.0/door'; FRESH = "() => typeof WAY !== 'undefined' && !!WAY.meet"
    if not os.path.isdir(was): print('      (no older version here, so that is not tried)'); return
    for exe in (real, *sorted(glob.glob(base + '/cookimote-3*'))):
        mine = exe == real; v = 'this PC' if mine else 'a PC of ' + exe.rsplit('-', 1)[1]; common.EXE = exe; w = Place(pw, on=False, live=False, page=was); s = w.pc
        def link():
            if mine: return invitation(s)
            s.win.send('{"t":"invite","id":""}'); s.until(lambda st: st['remote'].get('invite')); time.sleep(.3); return s.get('/test/invite')['u']
        if not mine: s.win.send('{"t":"remote","v":true}')
        s.until(lambda st: st['remote']['up'], 10); f = w.phone(link()); letin(s, f); c(f'{v} and the little page of 3.1: a phone pairs', on(f) and not f.ev(FRESH), state(f)); f.wait(700); f.ev('closeSheet()'); f.wait(600); f.ev('closeSheet()')
        f.ev("store.set('add', 1); addSheet(''); 0"); f.until("location.hash.startsWith('#m=')", 16000); i = w.phone(f.g.url, standalone=True); c('  … and its icon', on(i), state(i)); f.ev('closeSheet()'); f.wait(500); ids = lambda: sorted(d['id'] for d in s.state['devices']); n = ids(); slot = [known(p)[0]['slot'] for p in (f, i)]
        if mine:      # what is new on the page works there too, as far as the little page can do it
            f.tap('#st'); f.wait(200); c('  … the menu under "Connected" can disconnect', f.ev("[...document.querySelectorAll('#conn button')].map(e => e.textContent)") == ['Disconnect']); f.tap('#conn button'); c('  … then there is a way back, and none that this page does not know', shows(f, 'Session ended') and buttons(f) == ['again'], buttons(f)); press(f, 'again'); on(f)
            s.p.send_signal(19); c('  … the PC sleeps: a button', shows(f, AWAY, 40000) and buttons(f)[0] == 'again', (title(f), buttons(f))); s.p.send_signal(18); press(f, 'again'); c('  … and back', on(f, 30000), state(f))
        # the little page is renewed. What a phone has kept of it is shown once more, the new one counts from then on
        w.door.stop(); w.door = w.net.door()
        def fresh(p):
            for _ in range(5):
                p.g.reload(); on(p); p.wait(1500)
                if p.ev(FRESH): return True
            return False
        c(f'{v} and the new little page: the phone is in by itself', fresh(f) and on(f), state(f)); c('  … and the icon', fresh(i) and on(i), state(i)); c('  … nobody was asked, and they are the same', ids() == n and not s.state['remote']['ask'] and [known(p)[0]['slot'] for p in (f, i)] == slot, (s.state['devices'], known(f)))
        for p in (f, i): p.g.goto('about:blank'); p.g.goto(w.door.url)
        c('  … also from its bare address', on(f) and on(i), (state(f), state(i))); me = f.ev('info.me')
        # off the list, and what can be done then
        s.win.send(json.dumps({'t': 'remove', 'id': me['id']})); c('taken off the list: both say so', shows(f, GONE) and shows(i, GONE), (title(f), title(i), state(f))); c('  … and know their PC all the same', [known(p)[0]['slot'] for p in (f, i)] == slot and buttons(f) == buttons(i) == ['beg', 'new'], (known(f), buttons(f), buttons(i)))
        press(i, 'beg')
        if mine: s.until(lambda st: st['remote']['ask'], 10); s.win.send('{"t":"allow","v":true}'); c('  … it asks for access, and is in again', on(i) and me['name'] in [d['name'] for d in s.state['devices']], (state(i), s.state['devices']))
        else:
            c('  … such a PC knows nothing of a request: so it leads to a new connection', shows(i, NEW) and buttons(i) in (['code', 'back'], ['code', 'scan', 'back']), (title(i), buttons(i))); types(i, digits(s)); c('  … nor of digits from anywhere', fault(i, 'The code is incorrect or has expired'), txt(i, 'codee')); types(i, digits(s)); c('  … and at the second try it says that it cannot be found', fault(i, 'Computer not found'), txt(i, 'codee')); press(i, 'back'); c('  … and back', shows(i, GONE))
        f.g.goto('about:blank'); f.g.goto(link()); letin(s, f); c('  … a new code, and it is in', on(f) and len(known(f)) == 1 and not known(f)[0]['gone'], (state(f), known(f)))
        # and the PC is renewed as well
        if not mine:
            s.p.kill(); s.p.wait(); common.EXE = real; s = w.pc = w.net.pc(on=False, home=s.home, live=False, env={'COOKIMOTE_BUILD': 'this'}); c(f'then the PC is renewed too: {v[2:]} → this one', f.until("typeof live !== 'undefined' && live && info.build === 'this'", 60000) and not s.state['remote']['ask'], state(f))
            c('  … whoever was taken off by the old one is told so', shows(i, GONE), title(i)); press(i, 'beg'); ok = s.until(lambda st: st['remote']['ask'], 10); q = s.state['remote']['ask'] or {}; c('  … it asks', ok and q.get('back') is True, q); s.win.send('{"t":"allow","v":true}'); c('  … and is in', on(i), state(i))
        c('no page errors', not errors(f) and not errors(i), (errors(f)[:2], errors(i)[:2])); w.end(); common.EXE = real

# Where the screen is seen, and what can be done there: on the little page by a phone that knows no PC, and by one that knows two; on the page of a PC that has come through it, and through one of 3.1; at the address at home.
WHERE = {'the little page, no PC known': "{alone:true,name:()=>'',pcs:()=>[],look:async()=>null,home:()=>'',to:id=>did('to '+id),meet:d=>new Promise(()=>did('meet '+d)),beg:()=>(did('beg'),()=>did('beg over'))}",
         'the little page, two PCs known': "{alone:true,name:()=>'SALON',pcs:()=>KNOWS,look:async id=>id==='b',home:()=>'http://192.168.1.10/#k=x',to:id=>did('to '+id),meet:d=>new Promise(()=>did('meet '+d)),beg:()=>(did('beg'),()=>did('beg over'))}",
         'the page of a PC': "{name:()=>'SALON',pcs:()=>KNOWS,look:async()=>false,home:()=>'http://192.168.1.10/#k=x',to:id=>did('to '+id),meet:d=>new Promise(()=>did('meet '+d)),beg:()=>(did('beg'),()=>did('beg over'))}",
         'the page of a PC, by the little page of 3.1': "{name:()=>'SALON',pcs:undefined,look:undefined,home:()=>'',to:undefined,meet:undefined,beg:undefined}",
         'at the address at home': "{name:()=>'SALON',pcs:undefined,look:undefined,home:()=>false,to:undefined,meet:d=>new Promise(()=>did('meet '+d)),beg:undefined,steady:true,aside:'offIcon'}"}
REASONS = 'late asks pair away sleep shut again ended used gone refused net hub busy faroff direct oldPc oldPhone fake key ask blocked box'.split()
def every(pw):
    """Whatever the matter is, and wherever it is said: there is a button, it can be reached, and it does what it says. On the smallest phone, upright and sideways, in every theme."""
    from common import Server, THEMES; import re
    there = re.findall(r"(\w+): \['", re.search(r'const WHY = \{(.*?)\n  \}, SLEEPS = (\{.*?\})', open(os.path.join(ROOT, 'web', 'off.js'), encoding='utf-8').read(), re.S)[1]); c('every reason is tried', set(there) - {'wait'} == set(REASONS) - {'sleep', 'shut', 'again'}, (there, REASONS))
    HIT = """(why, more) => { off.show(why, more); const o = [], l = [...document.querySelectorAll('#lost button, #lost a, #code')].filter(e => e.checkVisibility()); for (const e of l) { e.scrollIntoView({ block: 'center' }); const b = e.getBoundingClientRect(), h = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); o.push([e.dataset.do || e.id || 'home', !e.disabled && b.left >= -.5 && b.right <= innerWidth + .5 && b.height >= 44 && !!h && (h === e || e.contains(h)) && !!e.textContent.trim() === (e.id !== 'code')]); } return o; }"""
    with Server(2799) as s:
        b = pw.chromium.launch(args=['--no-proxy-server'])
        for skin in THEMES:
            s.wear(skin)
            for size in (dict(width=320, height=568), dict(width=568, height=320)):
                p = Phone(pw, s, size=size, safe=dict(top=0, left=0, bottom=0, right=0), browser=b, scale=1).on(); p.ev("closeSheet()"); p.wait(300); p.ev("window.DONE = []; window.did = x => { DONE.push(x); }; window.KNOWS = [{ id: 'a', name: 'SALON', used: 5, me: true }, { id: 'b', name: 'OFFICE', used: 4 }, { id: 'c', name: 'Old one', used: 1, gone: true }]; window.WAS = { ...off.at }; way.close(); live = false; connect = () => {}; clearTimeout(again); state('off', 'away'); 0"); bad = []; n = 0
                for where, at in WHERE.items():
                    p.ev(f"off.at = {{ ...WAS, turn: (w, m) => did('turn ' + w), rest: () => did('rest'), again: () => did('again'), ...{at} }}; 0")
                    for why in REASONS:
                        for more in ("{ n: '4821', stop: () => did('stop') }",) if why == 'asks' else ('{}', '{ back: true }') if why == 'pair' else ('{}',):
                            l = p.ev(f"({HIT})('{why}', {more})"); n += len(l)
                            if not l or not all(x[1] for x in l): bad.append((where, why, l)); continue
                            for i, (k, _) in enumerate(l):      # and each of them is pressed
                                if k in ('home', 'code'): continue
                                said = p.ev(f"(() => {{ off.hide(true); off.show('{why}', {more}); DONE.length = 0; const e = [...document.querySelectorAll('#lost button, #lost a, #code')].filter(e => e.checkVisibility())[{i}]; e.click(); return [...DONE]; }})()"); want = {'again': ['again'], 'new': ['rest', 'turn pair'], 'beg': ['rest', 'turn wait', 'beg'], 'stop': ['stop'], 'to': None, 'back': None}[k]
                                if want and said != want or k == 'to' and not re.match('to [abc]$' if why == 'used' else 'to [bc]$', ''.join(said)) or k == 'back' and not (said and said[0].startswith('turn ')): bad.append((where, why, k, said))
                c(f'{skin}, {size["width"]}×{size["height"]}: a button for everything, and each does what it says ({n} of them)', n > 150 and not bad, bad[:6]); c('  … no page errors', not errors(p), errors(p)[:3]); p.close()
        b.close()

PARTS = dict(every=every, records=records, gone=gone, code=code, cut=cut, doors=doors)
if __name__ == '__main__':
    with sync_playwright() as pw:
        for n in sys.argv[1:] or PARTS: print('----', n, flush=True); PARTS[n](pw)
    c.end()
