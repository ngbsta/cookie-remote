"""docs/protocol.md against the program: a client that was written from that page alone (plain.py) comes in from home and from afar, says everything there is to say, sends a file and
takes the live screen. Every message in the code has to be on the page. And the screens work without having come from the PC: opened from a file, as an app would show them.
Needs aiortc and MINIFLARE (tests/hub.mjs)."""
import io, re, sys, urllib.parse, urllib.request
from far import *
from common import Check, OPEN, Server
from PIL import Image
import plain
c = Check(); PAGE = open(os.path.join(ROOT, 'docs', 'protocol.md'), encoding='utf-8').read()
def written():
    """What the code says and understands, against what is written down."""
    src = {n: open(os.path.join(ROOT, 'src', n), encoding='utf-8').read() for n in ('session.rs', 'local/greet.rs', 'media.rs', 'power.rs', 'app.rs', 'devices.rs', 'stream.rs', 'remote/mod.rs', 'remote/peer.rs', 'clip.rs', 'asks.rs', 'send.rs')}; code = '\n'.join(src.values())
    said = set(re.findall(r'"t": "([a-z]+)"', code)) - {'letter', 'hello', 'sends'}; c('every message of the PC is on the page', not (m := [t for t in said if f'"t":"{t}"' not in PAGE]), m)
    b = src['session.rs']; b = b[b.index('fn command'):]; heard = set(re.findall(r'^            "([a-z]+)"', b, re.M)) | {x for l in re.findall(r'^            ("[a-z"| ]+)', b, re.M) for x in re.findall(r'"([a-z]+)"', l)}; c('every JSON message of the phone too', len(heard) > 12 and not (m := [t for t in heard if f'"t":"{t}"' not in PAGE]), m)
    short = re.findall(r"^            '(\w)' =>", src['session.rs'], re.M); c('every short one', len(short) > 12 and not (m := [k for k in short if not re.search(rf'^\| (.*, )?`{k}[A-Z0-9a-z]', PAGE, re.M)]), m); player = re.findall(r'^                    "([a-z]+)" => Cmd', src['session.rs'], re.M) + ['sub', 'lang', 'app']; c('every command for the player', len(player) > 10 and not (m := [k for k in player if f'`P{k}' not in PAGE]), m)
    now = re.findall(r'"(\w+)": ', src['media.rs'][src['media.rs'].index('"t": "now", "on": true'):][:700]); c('every field of what is playing', not (m := [k for k in now if f'`{k}`' not in PAGE and f'"{k}"' not in PAGE]), m)
def everything(p, s, road):
    """The whole conversation. `road`: what the PC should say about the way."""
    n = lambda t: f'{road}: {t}'; got = lambda k=None: (time.sleep(.15), s.log(k))[1]; i = p.info; c(n('the first message has everything'), all(k in i for k in ('pc', 'ver', 'build', 'id', 'addr', 'mons', 'favs', 'lang', 'skin', 'power', 'boot', 'touch', 'me')) and ('new' in i if road == 'home' else i['road'] == road), i)
    s.set(clear=1, text=''); p.say('m30,-12'); p.say('a0.5,0.25'); c(n('the pointer'), got('move')[-1:] == [[30, -12]] and [round(s.get()[k]) for k in 'xy'] == [960, 270], (s.log(), s.get()['x'])); s.clear(); p.say('w120,0'); p.say('cr'); p.say('bl1'); p.say('bl0'); l = got(); c(n('wheel and buttons'), s.log('wheel') == [[120, 0]] and [(x['button'], x['down']) for x in l if 'button' in x] == [('r', True), ('r', False), ('l', True), ('l', False)], l)
    s.clear(); p.say('kcs,esc'); p.say('tGrüße 🍪'); p.say('r5,ab'); c(n('keys and text'), got('keys')[0] == [17, 16, 27, -27, -16, -17] and s.get()['text'].endswith('ab'), (s.log('keys'), s.get()['text'])); s.clear(); p.say('Td0,0.1,0.1;d1,0.2,0.2'); p.say('Tm0,0.15,0.1'); p.say('Tu0,0.15,0.1;u1,0.2,0.2'); c(n('touches'), 'touch' in json.dumps(got()) or s.get()['fingers'] is not None)
    s.set(now=dict(src='film', app='Player', title='Film ' + road, by='Somebody', play=True, pos=1000, dur=600000, seek=True, skip=True, next=True, prev=True, rates=True, mix=False, loop=0, subs=dict(l=['English', 'Türkçe'], i=0, off=True), langs=dict(l=['English', 'Deutsch'], i=0, off=False), full=True), vol=[40, False, 'TV']); m = p.wait(lambda m: isinstance(m, dict) and m.get('t') == 'now' and m['on'] and m['title'] == 'Film ' + road); c(n('what is playing'), m['subs'] == dict(l=['English', 'Türkçe'], i=0, off=True) and [m['seek'], m['next'], m['full'], m['rates']] == [True] * 4, m); s.clear()
    for x in ('Pplay', 'Pseek,60000', 'Pskip,-10000', 'Pnext', 'Pprev', 'Prate,1.5', 'Pmix,1', 'Ploop,2', 'Psub,1', 'Plang,n', 'Pfull', 'k,play', 'V55', 'Vm', 'Pouts'): p.say(x)
    time.sleep(.9); l = ' '.join(map(str, s.log('media'))); c(n('every command for the player arrives'), all(k in l for k in ('Toggle', 'Seek(60000)', 'Skip(-10000)', 'Next', 'Prev', 'Rate(1.5)', 'Shuffle(true)', 'Repeat(2)', 'Subs(At(1))', 'Lang(Next)', 'Full')), l); c(n('volume, and the outputs'), p.wait('outs')['l'] is not None)
    p.tell(t='mon', i=0); p.tell(t='link', u='https://example.org/a'); c(n('an address is opened'), p.wait('opened')['ok'] and got('open') == ['https://example.org/a']); p.tell(t='open', i=0); c(n('a favourite'), p.wait('opened')['name']); p.tell(t='favs', l=[dict(name='One', url='one.org', icon='')]); c(n('the favourites'), p.wait('favs')['l'][0]['name'] == 'One'); p.tell(t='name', v='Renamed ' + road); c(n('its name'), p.wait('me')['name'] == 'Renamed ' + road); p.tell(t='lang', v='de'); c(n('the language'), p.wait('lang')['v'] == 'de'); p.tell(t='lang', v='en'); p.tell(t='skin', v='oven'); c(n('the theme'), p.wait('skin')['v'] == 'oven'); p.tell(t='skin', v='milk')
    s.set(wins=[[7, 'notepad', 'Notes', '']]); p.tell(t='wins'); w = p.wait('wins')['l']; c(n('the open windows'), w and w[0]['app'] == 'notepad', w); p.tell(t='win', i=w[0]['i'], do='min'); c(n('  … and one of them'), p.wait('win')['do'] == 'min'); p.tell(t='power', do='timer', min=30); c(n('the timer'), p.wait(lambda m: isinstance(m, dict) and m.get('t') == 'power' and m['p'])['p']['timer']); p.tell(t='power', do='cancel'); c(n('  … taken back'), p.wait('power')['p'] is None); p.tell(t='agent', v='plain', home=False); p.tell(t='oops', l=[[1, 'a test']])
    # the live screen
    s.set(anim=0); p.tell(t='view', on=True, v=9, r=[0, 0, 1, 1], w=960, h=540, q=1); f = p.picture(); t = Image.new('RGB', f['size'])
    for _ in range(12):
        for x, y, w, h, j in f['pieces']: m = Image.open(io.BytesIO(j)); assert m.size == (w, h), (m.size, w, h); t.paste(m, (x, y))
        p.say(f"f{f['no']}")
        try: f = p.picture(1.2)
        except Exception: break
    c(n('the live screen'), f['view'] == 9 and t.size == (960, 540) and f['part'] == (0, 0, 1920, 1080) and len(t.resize((40, 22)).getcolors()) > 20, (f['view'], t.size, f['part'])); s.set(anim=2); [p.say(f"f{p.picture()['no']}") for _ in range(10)]; c(n('  … and a film on it'), True); p.tell(t='view', on=False); s.set(anim=0)
    # requests
    data = os.urandom(2_500_000); code, kind, b = p.ask('/up?n=plain%20' + road + '.bin', data); name = json.loads(b)['name']; c(n('a file arrives, whole'), code == 200 and open(f'{s.home}/Downloads/Cookimote/{name}', 'rb').read() == data, (code, b)); c(n('the clipboard, in and out'), p.ask('/clip?k=t', 'für dich'.encode())[0] == 200 and p.ask('/clip')[2] == b't' + 'für dich'.encode(), p.ask('/clip')[2][:40]); s.set(clip={'text': 'hunter2', 'secret': True}); c(n('  … a secret has to be asked for twice'), p.ask('/clip')[2] == b's' and p.ask('/clip?sure=1')[2] == b'thunter2'); z = p.ask('/'); import gzip; c(n('the page itself'), z[0] == 200 and b'<title>Cookimote' in (gzip.decompress(z[2]) if z[2][:2] == b'\x1f\x8b' else z[2]), z[:2]); c(n('what is not there'), p.ask('/nothing')[0] == 404)
    r = p.ask('/?plain=1') if road != 'home' else None; c(n('  … also unpacked'), r is None or b'<title>Cookimote' in r[2])
    # files for this phone
    made = [os.path.join(s.home, n) for n in ('Fotoğraf 写真 🍪.jpg', 'large.bin')]; body = [os.urandom(300_000), os.urandom(2_300_001)]; [open(f, 'wb').write(b) for f, b in zip(made, body)]; OPEN.open(s.base + '/test/send?j=' + urllib.parse.quote(json.dumps(made))).read()
    x = p.wait(lambda m: isinstance(m, dict) and m.get('t') == 'files' and m['l'])['l'][0]; c(n('files from the PC: their names, and nothing of where they are'), [f[:2] for f in x['f']] == [[os.path.basename(f), len(b)] for f, b in zip(made, body)] and s.home not in json.dumps(x) and x['s'] == 'wait', x)
    c(n('  … in advance, which takes nothing'), p.fetch(x, more='&look=1') == body and s.state['sends'][0]['s'] == 'wait'); c(n('  … piece by piece'), p.fetch(x) == body and p.wait('sent')['p'] > 0)
    if road != 'far':
        s.set(card='0a0b0c0d0e0f')      # a phone that came past the web server is known by its network card there
        u = p.address(x, 1); r = OPEN.open(u); c(n('  … by the browser, from the address at home'), r.read() == body[1] and 'attachment' in r.headers['Content-Disposition'], u); r = OPEN.open(urllib.request.Request(u, headers={'Range': 'bytes=2300000-'})); c(n('  … in parts'), r.status == 206 and r.read() == body[1][-1:]); r = OPEN.open(p.address(x, 'all')).read(); c(n('  … all in one'), r[:2] == b'PK' and len(r) > sum(map(len, body)))
        t = OPEN.open(p.address(x, 0, '?page=1')).read().decode(); c(n('  … and the small page before it'), 'Fotoğraf 写真 🍪.jpg' in t and p.address(x, 0).split('/get/')[1].split('/')[0] in t, t[:200])
    p.tell(t='file', id=x['id'], do='got'); c(n('  … and the PC knows that they are there'), s.until(lambda y: y['sends'][0]['s'] == 'there'), s.state['sends'][0])
    if road != 'far':
        for _ in range(20):
            try: r = OPEN.open(p.address(x, 1)).status
            except urllib.error.HTTPError as e: r = e.code
            if r != 200: break
            time.sleep(.1)
        c(n('  … and its address leads nowhere any more'), r in (404, 410), r)
    s.set(card=None); p.tell(t='file', id=x['id'], do='no'); s.until(lambda y: not y['sends'])
def turned(f,*a,**k):
    """What it was turned away with."""
    try: r=f(*a,**k); getattr(r,'close',lambda:0)(); return 'it was let in'
    except PermissionError as e: return e.args[0]
def main():
    written(); hub = Hub(door='http://localhost:8090 null'); door = Door()      # what is opened from a file calls itself "null"
    with pc(2768) as s:
        ticket = s.get('/test/code?home=1')['u'].split('#t=')[1]; p = plain.Home('127.0.0.1', s.port, ticket=ticket); c('home: in with a ticket, and a key of its own', '.' in p.key and p.info['new']); everything(p, s, 'home'); key = p.key; p.close(); p = plain.Home('127.0.0.1', s.port, key=key); c('home: in again with that key', p.info['me']['id'] and not p.info['new'], p.info); s.win.send('{"t":"code"}'); s.until(lambda st: st['code']); q = plain.Home('127.0.0.1', s.port, code=s.state['code']['d']); c('home: in with the six digits', q.info['new']); q.close()
        # an older and a newer one
        for v, least, who in ((1, 1, 'phone'), (9, 9, 'pc')):
            try: plain.Home('127.0.0.1', s.port, key=key, v=v, least=least); r = None
            except PermissionError as e: r = e.args[0]
            c(f'version {v}: is told that the {who} has to be updated', r == dict(t='no', why='old', who=who), r)
        r = plain.Home('127.0.0.1', s.port, key=key, v=9, least=2); c('version 9 that still understands this one: is in', r.info['t'] == 'ok'); r.close()
        # from home to afar, with an invitation over this connection
        p.tell(t='wider'); u = p.uncover(p.wait('invite')); f = plain.Afar(('127.0.0.1', 8787), u); c('from afar: in with the invitation that came over the home network', f.info['road'] == 'near' and f.info['me']['id'] == p.info['me']['id'], f.info); f.close(); p.close()
        shown = []; ask = lambda d: (s.until(lambda st: st['remote']['ask'], 8), shown.append((d, s.state['remote']['ask']['n'])), s.win.send('{"t":"allow","v":true}')); f = plain.Afar(('127.0.0.1', 8787), invitation(s), asked=ask, name='From afar'); c('from afar: in with a code, after a question with the same four digits', shown and shown[0][0] == shown[0][1], shown); everything(f, s, 'near'); f.tell(t='move'); c('from afar: an invitation for the page somewhere else', len(f.wait('move')['i']) > 80); f.tell(t='icon'); c('from afar: one for an icon', len(f.wait('icon')['i']) > 80); f.tell(t='home'); k = f.wait('home')['k']; h = plain.Home('127.0.0.1', s.port, key=k); c('from afar: a key for home, for the same phone', h.info['me']['id'] == f.info['me']['id']); h.close(); f.tell(t='devs'); c('from afar: who is paired', len(f.wait('devs')['l']) > 2); place = f.place; f.close(); f = plain.Afar(('127.0.0.1', 8787), place=place); c('from afar: again, with nothing but its own key', f.info['t'] == 'ok' and not f.info.get('new')); f.close()
        for v, least, who in ((0, 0, 'phone'), (9, 9, 'pc')):
            try: plain.Afar(('127.0.0.1', 8787), place=place, v=v, least=least); r = None
            except PermissionError as e: r = e.args[0]
            c(f'from afar, version {v}: is told that the {who} has to be updated', r and r.get('no') == 'old' and r.get('who') == who, r)
        # The letters and the conversation are two languages. Whoever brings screens of its own along says which conversation it speaks.
        for v, least, who in ((1, 1, 'phone'), (9, 9, 'pc')):
            try: plain.Afar(('127.0.0.1', 8787), place=place, speaks=dict(v=v, min=least)); r = None
            except PermissionError as e: r = e.args[0]
            c(f'from afar, a conversation of version {v}: the same', r and r.get('no') == 'old' and r.get('who') == who, r)
        f = plain.Afar(('127.0.0.1', 8787), place=place, speaks=dict(v=9, min=2)); c('  … a newer one that still understands this one is in, and hears what the PC speaks', f.info['t'] == 'ok' and (f.info['v'], f.info['min']) == (3, 2), {k: f.info.get(k) for k in ('v', 'min')}); f.close()
        # the six digits, from anywhere
        def shown_():
            was = (s.state['code'] or {}).get('d'); s.win.send('{"t":"code"}'); assert s.until(lambda st: st['code'] and st['code']['d'] != was, 5); time.sleep(.5); return s.state['code']['d']
        d = shown_(); text, name = plain.digits(('127.0.0.1', 8787), d); c('the six digits: an invitation, and what the PC is called', len(text) == 110 and name == f.info['pc'], (text[:20], name)); c('  … the window shows none any more', s.until(lambda st: not st['code'], 3)); q = plain.Afar(('127.0.0.1', 8787), '#i=' + text, asked=ask, name='By digits'); c('  … and the phone is in with it', q.info['t'] == 'ok' and q.info['new'] and q.info['me']['name'] == 'By digits', q.info.get('me')); place = q.place; mine = q.info['me']['id']; q.tell(t='icon'); k = plain.Afar(('127.0.0.1', 8787), '#' + q.wait('icon')['i']); k.tell(t='agent', v='Plain', home=True); k.tell(t='devs'); other = k.place; c('  … and its icon', len(k.wait('devs')['l']) > 2 and k.info['me']['id'] == mine, k.info.get('me')); k.close(); q.close()
        c('  … the same digits once more: nobody is there', turned(plain.digits, ('127.0.0.1', 8787), d) == {'t': 'away'})
        d = shown_(); r = turned(plain.digits, ('127.0.0.1', 8787), d, wrong=d[:2] + ('0000' if d[2:] != '0000' else '1111')); c('wrong ones: no', r == {'no': 'code'}, r); c('  … and the window shows others', s.until(lambda st: st['code'] and st['code']['d'] != d, 3), s.state['code'])
        d = shown_(); l = [plain.digits(('127.0.0.1', 8787), d, begin=True) for _ in range(18)]; time.sleep(13); c('strangers who only begin: the code stays as it is', s.state['code'] and s.state['code']['d'] == d, s.state['code']); l += [plain.digits(('127.0.0.1', 8787), d, begin=True) for _ in range(3)]; r = turned(plain.digits, ('127.0.0.1', 8787), d); c('  … and whoever has the right digits gets in between them', r == 'it was let in', r); [w.close() for w in l]
        # off the list, and a request to come back
        s.win.send(json.dumps({'t': 'remove', 'id': mine})); s.until(lambda st: mine not in [x['id'] for x in st['devices']]); r = turned(plain.Afar, ('127.0.0.1', 8787), place=place); c('taken off the list: it hears so', r.get('no') == 'gone', r)
        shown.clear(); two = []; r = plain.beg(('127.0.0.1', 8787), place, asked=lambda d: (two.append(plain.beg(('127.0.0.1', 8787), other)), ask(d))); c('two places on it ask at once: one question is enough', two and two[0].get('no') == 'late', two); c('it asks to come back: a question with the same four digits, and yes', r.get('yes') is True and shown and shown[0][0] == shown[0][1], (r, shown)); q = plain.Afar(('127.0.0.1', 8787), place=place); c('  … it is in with the key it had, under its old name', q.info['t'] == 'ok' and q.info['me']['name'] == 'By digits', q.info.get('me')); mine = q.info['me']['id']; q.close()
        s.win.send(json.dumps({'t': 'remove', 'id': mine})); s.until(lambda st: mine not in [x['id'] for x in st['devices']]); plain.beg(('127.0.0.1', 8787), place, stop=True); r = plain.beg(('127.0.0.1', 8787), place); c('it takes the question back, and may not ask again at once', r.get('no') == 'late' and 0 < r['ms'] <= 30000 and not s.state['remote']['ask'], r)
        # The screens without a PC they came from, as an app would show them
        with sync_playwright() as pw:
            html = OPEN.open(s.base + '/').read(); import gzip; html = (gzip.decompress(html) if html[:2] == b'\x1f\x8b' else html).decode(); d = tempfile.mkdtemp(); ways = ''.join(open(os.path.join(ROOT, 'web', 'core', n + '.js'), encoding='utf-8').read() for n in ('seal', 'call', 'far'))
            ways = "const line = { stun: [], open: (hub, slot) => new WebSocket(`ws://127.0.0.1:8787/1/${hub}/${slot}`), missing: async () => 'hub', asking: async () => false };\n" + ways      # what an app brings besides
            u = invitation(s); js = "(() => { 'use strict';\n" + ways + "\nwindow.come = async (hub, pc, slot, psk) => { const p = { hub, pc: unb64(pc), me: await letters.pair(), n: 0, says: { name: 'App', tablet: false }, ticket: { slot, psk: unb64(psk) } }; window.WAY = wayTo(p, { keep: async () => {}, lose() {}, wait() {}, page: async () => true }); }; })();"
            b = plain.un64(u.split('#i=')[1]); sec = b[17:49]; args = [plain.b64(b[1:17]), plain.b64(plain.point(plain.ec.EllipticCurvePublicKey.from_encoded_point(plain.ec.SECP256R1(), b[49:]))), plain.b64(plain.mac(sec, b'slot')[:16]), plain.b64(plain.mac(sec, b'psk'))]
            code = re.findall(r'<script>(.*?)</script>', html, re.S); page = re.sub(r'<script>.*?</script>|<meta http-equiv="Content-Security-Policy"[^>]*>', '', html, flags=re.S); go = 'come(...' + json.dumps(args) + ').then(() => { for (const c of ' + json.dumps(code).replace('</', '<\\/') + ") { const e = document.createElement('script'); e.textContent = c; document.body.append(e); } });"
            f = os.path.join(d, 'app.html'); open(f, 'w', encoding='utf-8').write(page.replace('</body>', '<script>' + js + '</script><script>' + go + '</script></body>'))
            g = Phone(pw, s, url='file://' + f); ok = s.until(lambda st: st['remote']['ask'], 15); s.win.send('{"t":"allow","v":true}'); c('the screens, opened from a file, find the PC', ok and g.until("document.getElementById('app').classList.contains('on')", 15000), g.errors); g.wait(500); g.ev('closeSheet()'); g.wait(500); s.clear(); g.tap((187, 330)); g.wait(250); c('  … and work', s.log('button') == ['l', 'l'] and not g.errors, (s.log(), g.errors)); g.close()
            c('  … which only a test can do: the page does not say so itself', 'come(' not in html and 'WAY' in html)
    hub.stop(); at_home(); c.end()
def at_home():
    """The same with the way over the home network: all that is changed is what host.js says about the page."""
    import gzip; at = '/* ---- the way to the PC over the home network ----'; d = tempfile.mkdtemp()
    def screens(s, name, link):
        h = OPEN.open(s.base + '/').read(); h = (gzip.decompress(h) if h[:2] == b'\x1f\x8b' else h).decode(); assert h.count(at) == 1; h = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', h)
        f = os.path.join(d, name); open(f, 'w', encoding='utf-8').write(h.replace(at, f"Object.assign(host.page, {{ at: '127.0.0.1:{s.port}', own: false, link: {json.dumps(link)}, anew() {{ throw 'anew'; }}, go() {{ throw 'go'; }}, hold() {{}} }});\n" + at)); return 'file://' + f
    with Server(2769, env={'COOKIMOTE_ORIGIN': 'null'}) as s, sync_playwright() as pw:
        g = Phone(pw, s, url=screens(s, 'home.html', 't=' + s.link().split('#t=')[1])); c('at home: the screens, opened from a file, pair and come in', g.until("document.getElementById('app').classList.contains('on')", 9000), g.errors); g.wait(900); g.ev('closeSheet()'); g.wait(500); s.clear(); g.tap((187, 330)); g.wait(250); c('  … and work', s.log('button') == ['l', 'l'], s.log())
        r = g.ev("async()=>{await way.post('/clip?k=t','from an app');const a=new TextDecoder().decode(await way.get('/clip'));return[a,await way.put(new File(['x'],'app.txt',{type:'text/plain'}),'app.txt',()=>{})]}"); c('  … requests too', r == ['tfrom an app', 'app.txt'], r); g.ev("ask({t:'skin',v:'oven'})"); c('  … and themes', g.until("SKIN==='oven'", 8000) and g.until("[...document.images].filter(i=>i.src.includes('/theme/')).every(i=>i.naturalWidth)", 8000)); c('  … nothing went wrong', not [e for e in g.errors if 'net::' not in e], g.errors[:3])
        n = g.ev('info.me.id'); g.g.reload(); c('  … and the next time it is the same phone', g.until("typeof live!=='undefined'&&live", 9000) and g.ev('info.me.id') == n, g.errors[:3])
    with Server(2769) as s, sync_playwright() as pw:
        g = Phone(pw, s, url=screens(s, 'shut.html', 't=' + s.link().split('#t=')[1])); g.wait(3500); c('  … which only the tests allow: else a page from a file is not let in', not g.ev('live') and not any(d['on'] for d in s.state['devices']) and not s.state['phones'], s.state['phones'])
if __name__ == '__main__': main()
