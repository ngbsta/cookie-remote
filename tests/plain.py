"""A phone without a browser, written from docs/protocol.md alone. `Home` comes over the home network, `Afar` through the introduction service and WebRTC (aiortc).
Both offer the same: say, hear, ask, picture. If something here has to be known that is not on that page, the page is wrong."""
import asyncio, base64, hashlib, hmac as hm, json, os, queue, struct, threading, time, urllib.request
from client import Ws, x25519
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
hmac = lambda k, m: hm.new(k.encode(), m.encode(), hashlib.sha256).hexdigest(); mac = lambda k, m: hm.new(k, m, hashlib.sha256).digest(); word = lambda: os.urandom(12).hex()
b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('='); un64 = lambda s: base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))

class Phone:
    """What both ways have in common: the conversation."""
    def __init__(s): s.heard = queue.Queue(); s.pictures = queue.Queue(); s.kept = []; s.over = False; s.n = 0
    def beat(s):
        def go():
            while not s.over: s.n += 1; s.say(f'p{s.n},{0}'); time.sleep(1)
        threading.Thread(target=go, daemon=True).start()
    def wait(s, f, sec=5):
        """The first message that fulfils f, a function or the t of a JSON message."""
        g = f if callable(f) else lambda m: isinstance(m, dict) and m.get('t') == f; end = time.time() + sec
        while time.time() < end:
            try: m = s.heard.get(timeout=max(.01, end - time.time()))
            except queue.Empty: break
            m = json.loads(m) if m[:1] == '{' else m
            if g(m): return m
        raise TimeoutError(f)
    def tell(s, **o): s.say(json.dumps(o))
    def picture(s, sec=5): return parse(s.pictures.get(timeout=sec))
    def fetch(s, x, step=1 << 20, more=''):
        """Files from the PC, piece by piece."""
        out = []
        for i, (_, size, _) in enumerate(x['f']):
            b = b''
            while len(b) < size: code, _, p = s.ask(f"/get?id={x['id']}&i={i}&from={len(b)}&n={step}{more}"); assert code == 200 and p, (code, p); b += p
            out.append(b)
        return out
    def address(s, x, what=0, more=''):
        """Where a browser finds one of them by itself."""
        k = s.uncovered(x['k'], 'files:' + x['n']) if x['n'] else x['k']; return f"{x['at'] or s.at}/get/{k}/{what}/a%20name{more}"
def parse(b):
    view, no, w, h, x, y, sw, sh, n, q = struct.unpack('>IIHHHHHHHH', b[:24]); at = 24; pieces = []
    for _ in range(n): px, py, pw, ph, l = struct.unpack('>HHHHI', b[at:at + 12]); pieces.append((px, py, pw, ph, b[at + 12:at + 12 + l])); at += 12 + l
    assert at == len(b); return dict(view=view, no=no, size=(w, h), part=(x, y, sw, sh), q=q, pieces=pieces)

class Home(Phone):
    def __init__(s, host, port, ticket=None, code=None, key=None, name='Plain', v=3, least=3):
        super().__init__(); s.at = f'http://{host}:{port}'; s.w = Ws(host, port, auth=False); hi = s.w.json(); assert hi['t'] == 'hi', hi; s.hi = hi; nonce, c = hi['n'], word(); base = dict(v=v, min=least, c=c)
        if key: d, secret = key.split('.'); s.w.send(json.dumps(dict(base, t='auth', d=d, h=hmac(secret, f'phone:{nonce}:{c}'))))
        else:
            mine = os.urandom(32); half = x25519(mine, bytes([9] + [0] * 31)).hex(); base.update(p=half, name=name, kind='phone')
            if ticket: i, mix = ticket.split('.'); s.w.send(json.dumps(dict(base, t='ticket', d=i, h=hmac(mix, f'phone:{nonce}:{c}'))))
            else: mix = ''; s.w.send(json.dumps(dict(base, t='code', d=code)))
            y = s.w.json()
            if y['t'] != 'yours': s.no = y; s.w.close(); raise PermissionError(y)
            x = x25519(mine, bytes.fromhex(y['p'])).hex(); m = hmac(mix, x) if mix else x; mask = bytes.fromhex(hmac(m, f"{half}:{y['p']}")); secret = bytes(a ^ b for a, b in zip(bytes.fromhex(y['k']), mask)).decode('ascii'); key = y['d'] + '.' + secret
        ok = s.w.json()
        if ok['t'] != 'ok': s.no = ok; s.w.close(); raise PermissionError(ok)
        assert ok['h'] == hmac(secret, f'pc:{c}:{nonce}'); s.key, s.info, s.token, s.cover = key, ok, hmac(secret, 'http:' + nonce)[:32], hmac(secret, 'cover:' + nonce); s.lock = threading.Lock(); s.w.s.settimeout(None)
        def listen():
            try:
                while True:
                    o, d = s.w.recv()
                    if o == 1: s.heard.put(d.decode())
                    elif o == 2: s.pictures.put(d)
                    elif o == 8: break
            except Exception: pass
            s.over = True
        threading.Thread(target=listen, daemon=True).start(); s.beat()
    def say(s, m):
        with s.lock:
            try: s.w.send(m)
            except OSError: s.over = True
    def ask(s, path, body=None):
        q = urllib.request.Request(f"{s.at}{path}{'&' if '?' in path else '?'}s={s.token}", data=body)
        try: r = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=20); return r.status, r.headers['Content-Type'], r.read()
        except urllib.error.HTTPError as e: return e.code, e.headers['Content-Type'], e.read()
    def uncovered(s, text, about): raw = bytes.fromhex(text); return b''.join(bytes(a ^ b for a, b in zip(raw[i * 32:i * 32 + 32], bytes.fromhex(hmac(s.cover, about + (f':{i}' if i else ''))))) for i in range((len(raw) + 31) // 32)).decode()
    def uncover(s, v): return v['u'] + '#i=' + s.uncovered(v['i'], 'invite:' + v['n'])
    def close(s): s.over = True; s.w.close()

# ---- sealed letters: RFC 9180, DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-128-GCM ----
point = lambda k: k.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
def pair(): k = ec.generate_private_key(ec.SECP256R1()); return k, point(k.public_key())
def meet(k, p): return k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), p))
KEM, HPKE = b'KEM\0\x10', b'HPKE\0\x10\0\1\0\1'
extract = lambda suite, salt, label, ikm: mac(salt or bytes(32), b'HPKE-v1' + suite + label + ikm)
expand = lambda suite, prk, label, info, n: mac(prk, struct.pack('>H', n) + b'HPKE-v1' + suite + label + info + b'\1')[:n]
def cipher(dh, context, info, psk, psk_id):
    secret = expand(KEM, extract(KEM, b'', b'eae_prk', dh), b'shared_secret', context, 32); ctx = bytes([3 if psk else 2]) + extract(HPKE, b'', b'psk_id_hash', psk_id) + extract(HPKE, b'', b'info_hash', info); s = extract(HPKE, secret, b'secret', psk); return AESGCM(expand(HPKE, s, b'key', ctx, 16)), expand(HPKE, s, b'base_nonce', ctx, 12)
def seal(me, to, aad, text, psk=b'', psk_id=b''): e, enc = pair(); a, n = cipher(meet(e, to) + meet(me[0], to), enc + to + me[1], b'cookimote remote 1', psk, psk_id); return enc + a.encrypt(n, text, aad)
def unseal(me, sender, aad, letter): enc = letter[:65]; a, n = cipher(meet(me[0], enc) + meet(me[0], sender), enc + me[1] + sender, b'cookimote remote 1', b'', b''); return a.decrypt(n, letter[65:], aad)

def lift(half):
    """The point of P-256 with this first coordinate, and of the two the one whose second coordinate is even. None if there is none."""
    try: return point(ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b'\2' + half))
    except ValueError: return None
def digits(service, d, wrong=None, begin=False):
    """What the six digits bring: the text of an invitation, and the name of the PC. `wrong`: other digits for the end of it, as somebody would try who only guesses. `begin`: he only begins, and gets the line that he keeps."""
    sha = lambda s: hashlib.sha256(s.encode()).digest(); room = 'cookimote-code-' + d[:2]; w = Ws(*service, path=f"/1/{b64(sha(room)[:16])}/{b64(sha(room + '-slot')[:16])}", auth=False); w.s.settimeout(15)
    def say(**o): w.send(json.dumps({'t': 'letter', 'm': json.dumps(o)}))
    def hear():
        v = w.json()
        if v['t'] != 'letter': raise PermissionError(v)
        a = json.loads(v['m'])
        if 'no' in a: raise PermissionError(a)
        return a
    try:
        start = next(p for i in range(99) if (p := lift(sha(f'cookimote code 1\n{wrong or d}\n{i}')))); me = pair()[0]; mine = meet(me, start); say(v=1, a=b64(mine)); theirs = un64(hear()['b'])
        if begin: return w
        key = mac(meet(me, lift(theirs)), f'cookimote code 1\n{d[:2]}\n'.encode() + mine + theirs); say(p=b64(mac(key, b'phone'))); r = json.loads(AESGCM(mac(key, b'key')[:16]).decrypt(mac(key, b'iv')[:12], un64(hear()['i']), None)); return r['i'], r['pc']
    finally: begin or w.close()
def beg(service, place, asked=None, stop=False):
    """A phone that was taken off the list asks to be let in again. Gives the last answer."""
    p = place; n = p['n'] = max(int(time.time() * 1000), p.get('n', 0) + 1); aad = lambda what: f"{what}\n{p['hub']}\n{p['slot']}".encode(); l = seal(p['me'], p['pc'], aad('offer'), json.dumps(dict(v=1, min=1, n=n, beg=True)).encode()); w = Ws(*service, path=f"/1/{p['hub']}/{p['slot']}", auth=False); w.s.settimeout(30); w.send(json.dumps({'t': 'letter', 'm': b64(l)}))
    try:
        while True:
            v = w.json(); a = json.loads(unseal(p['me'], p['pc'], aad(f'answer {n}'), un64(v['m']))) if v['t'] == 'letter' else v
            if not a.get('wait'): return a
            if stop: w.send(json.dumps({'t': 'letter', 'm': b64(seal(p['me'], p['pc'], aad('more'), json.dumps(dict(n=n, stop=True)).encode()))})); time.sleep(.3); return a
            if asked: asked(f"{int.from_bytes(hashlib.sha256(l).digest()[:4], 'big') % 10000:04}")
    finally: w.close()

class Afar(Phone):
    """`place`: what was kept of an earlier visit (hub, slot, the pair of keys, the PC's key). Otherwise an invitation. `asked` hears the four digits."""
    def __init__(s, service, address=None, place=None, name='Plain', stun=(), asked=None, v=1, least=1, speaks=None):
        super().__init__(); s.asks, s.count, s.half, s.long, s.said, s.now = {}, 0, b'', '', [], 0
        if place: s.place = place; joining = None
        else:
            b = un64(address.split('#')[1].split('=', 1)[1].split('&')[0]); assert b[0] == 1 and len(b) == 82; secret = b[17:49]; joining = mac(secret, b'psk')
            s.place = dict(hub=b64(b[1:17]), slot=b64(mac(secret, b'slot')[:16]), pc=point(ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b[49:])), me=pair())
        s.loop = asyncio.new_event_loop(); threading.Thread(target=s.loop.run_forever, daemon=True).start(); s.info = asyncio.run_coroutine_threadsafe(s.come(service, joining, name, list(stun), asked, v, least, speaks), s.loop).result(60); s.beat()
    async def come(s, service, joining, name, stun, asked, v, least, speaks):
        from aiortc import RTCConfiguration, RTCIceServer, RTCPeerConnection, RTCSessionDescription
        p = s.place; s.rtc = RTCPeerConnection(RTCConfiguration(iceServers=[RTCIceServer(urls='stun:' + x) for x in stun])); ch = {n: s.rtc.createDataChannel(n) for n in ('talk', 'screen', 'asks')}; s.ch = ch; first = s.loop.create_future()
        def talk(m):
            if m[:1] in '\1\2':
                s.long += m[1:]
                if m[0] == '\1': return
                m, s.long = s.long, ''
            if not first.done(): first.set_result(json.loads(m)); return
            s.heard.put(m)
        def screen(b):
            s.half += b[1:]
            if b[0]: s.pictures.put(s.half); s.half = b''
        ch['talk'].on('message', talk); ch['screen'].on('message', screen); ch['asks'].on('message', s.answered); ch['talk'].on('close', lambda: setattr(s, 'over', True))
        await s.rtc.setLocalDescription(await s.rtc.createOffer()); n = p['n'] = max(int(time.time() * 1000), p.get('n', 0) + 1); o = dict(v=v, min=least, n=n, sdp=s.rtc.localDescription.sdp, **(dict(name=name, tablet=False) if joining else {}), **(dict(talk=speaks) if speaks else {}))
        kind = 'join' if joining else 'offer'; aad = lambda what: f"{what}\n{p['hub']}\n{p['slot']}".encode(); l = seal(p['me'], p['pc'], aad(kind), json.dumps(o).encode(), *((joining, b'invitation') if joining else ())); l = p['me'][1] + l if joining else l; s.letter = b64(l); digits = f"{int.from_bytes(hashlib.sha256(l).digest()[:4], 'big') % 10000:04}"
        w = await asyncio.to_thread(lambda: Ws(*service, path=f"/1/{p['hub']}/{p['slot']}", auth=False)); w.s.settimeout(40); w.send(json.dumps({'t': 'letter', 'm': s.letter})); answer = None
        while not answer:
            m = await asyncio.to_thread(w.json)
            if m['t'] != 'letter': raise PermissionError(m)
            a = json.loads(unseal(p['me'], p['pc'], aad(f'answer {n}'), un64(m['m'])))
            if 'no' in a: raise PermissionError(a)
            if a.get('wait'): await asyncio.to_thread(asked, digits) if asked else None
            if a.get('sdp'): answer = a
        await s.rtc.setRemoteDescription(RTCSessionDescription(answer['sdp'], 'answer'))
        back = aad(f'answer {n}')      # the letters go on through the slot they came by
        if answer.get('slot'): p['slot'] = answer['slot']
        # Whether somebody has to be asked shows only now, from where the packets come.
        def more():
            try:
                while True:
                    a = json.loads(unseal(p['me'], p['pc'], back, un64(w.json()['m'])))
                    if a.get('wait') and asked: asked(digits)
            except Exception: pass
        threading.Thread(target=more, daemon=True).start()
        ok = await asyncio.wait_for(first, 20); w.close()
        if ok['t'] != 'ok': raise PermissionError(ok)
        return ok
    def say(s, m):
        if s.over: return
        parts = [m[i:i + 15000] for i in range(0, len(m), 15000)] or ['']; s.loop.call_soon_threadsafe(lambda: [s.ch['talk'].send(x if len(parts) == 1 else ('\2' if i == len(parts) - 1 else '\1') + x) for i, x in enumerate(parts)])
    def answered(s, b):
        i, kind, d = struct.unpack('>I', b[:4])[0], b[4], b[5:]; a = s.asks[i]
        if kind == 0: a['head'] = json.loads(d)
        elif kind == 1: a['body'] += d
        elif kind == 3: a['got'] = int(d)
        if a.get('head') and len(a['body']) >= a['head']['size']: a['done'].set()
    def ask(s, path, body=None):
        s.count += 1; i = s.count; a = s.asks[i] = dict(body=b'', got=0, done=threading.Event()); put = lambda k, d: s.loop.call_soon_threadsafe(s.ch['asks'].send, struct.pack('>IB', i, k) + d); put(0, json.dumps(dict(p=path, **({} if body is None else {'size': len(body)}))).encode())
        for at in range(0, len(body or b''), 16000):
            while at - a['got'] > 200_000 and not a['done'].is_set(): time.sleep(.002)
            put(1, body[at:at + 16000])
        assert a['done'].wait(30), path; return a['head']['code'], a['head']['kind'], a['body']
    def close(s): s.over = True; asyncio.run_coroutine_threadsafe(s.rtc.close(), s.loop).result(10); s.loop.call_soon_threadsafe(s.loop.stop)
