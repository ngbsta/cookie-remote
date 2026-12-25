"""Puts the little page together: python3 door/build.py <folder> [--signal ws://...] [--stun host:port,...] [--moved https://...]
The addresses come from remote.json at the top of the repository, the texts from web/lang, the cookie from web/icons.svg."""
import hashlib, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = os.path.dirname(HERE)
TEXTS = '''wait retry homeGo askT askB usedT usedB refusedT refusedB awayT awayB netT netB hubT hubB busyT busyB farGoneT farGoneB farOffT farOffB directT besideT besideB elseT elseB
    oldT oldPc oldPhone noneT noneB whichT boxT boxB nPhone nTablet nAndroid'''.split()

def text(*p):
    with open(os.path.join(TOP, *p), encoding='utf-8') as f: return f.read()
def build(out, signal='', stun=None, moved=''):
    where = json.loads(text('remote.json')); signal = signal or 'wss://' + where['signal']; stun = where['stun'] if stun is None else stun
    says = {}
    for n in sorted(os.listdir(os.path.join(TOP, 'web', 'lang'))):
        w = json.loads(text('web', 'lang', n))['phone']; says[n[:2]] = {k: w[k] for t in TEXTS for k in (t, t + '_t') if k in w}
        assert all(t in w for t in TEXTS), (n, [t for t in TEXTS if t not in w])
    js = ''.join(text('door', f) for f in ('seal.js', 'way.js', 'door.js')).replace('/*SAYS*/{}', json.dumps(says, ensure_ascii=False)).replace('/*STUN*/[]', json.dumps(['stun:' + s for s in stun])).replace('%SIGNAL%', signal).replace('%MOVED%', moved)
    icons = text('web', 'icons.svg'); cookie = re.search(r'<symbol id="ckl"[^>]*>(.*?)</symbol>', icons, re.S)[1]
    # The big cookie borrows its colours from the first one.
    html = text('door', 'index.html').replace('%SIGNAL%', signal).replace('<!--COOKIE-->', ''.join(re.findall(r'<defs>.*?</defs>', icons, re.S)) + cookie)
    files = {'index.html': html, 'door.js': js, 'manifest.webmanifest': json.dumps(dict(name='Cookimote', short_name='Cookimote', id='./', start_url='./', scope='./', display='standalone', background_color='#0b1230', theme_color='#152151', icons=[dict(src='icon-512.png', sizes='512x512', type='image/png'), dict(src='icon-180.png', sizes='180x180', type='image/png')]))}
    files['sw.js'] = text('door', 'sw.js').replace('%BUILD%', hashlib.sha256(''.join(files.values()).encode()).hexdigest()[:12])
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        with open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n') as f: f.write(t)
    for a, b in (('cookie-48', 'icon-48'), ('phone-180', 'icon-180'), ('phone-512', 'icon-512')): shutil.copy(os.path.join(TOP, 'assets', 'icons', a + '.png'), os.path.join(out, b + '.png'))
    return files

if __name__ == '__main__':
    a = sys.argv[1:]; o = {a[i][2:]: a[i + 1] for i in range(1, len(a), 2)}; f = build(a[0], o.get('signal', ''), [s for s in o['stun'].split(',') if s] if 'stun' in o else None, o.get('moved', '')); print({n: len(t.encode()) for n, t in f.items()})
