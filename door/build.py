"""Puts the little page together: python3 door/build.py <folder> [--signal ws://...] [--stun host:port,...] [--moved https://...]
The addresses come from remote.json at the top of the repository. The screen itself, its texts and its cookies are those of the page that comes from the PC, in web/."""
import hashlib, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = os.path.dirname(HERE)
SHARED = ('shared.js', 'words.js', 'scan.js', 'off.js')      # what this page has in common with the one that comes from the PC
CORE = ('seal.js', 'code.js', 'call.js', 'known.js', 'far.js', 'retry.js')      # what everybody uses who controls a PC, see docs/layers.md

def text(*p):
    with open(os.path.join(TOP, *p), encoding='utf-8') as f: return f.read()
def build(out, signal='', stun=None, moved=''):
    where = json.loads(text('remote.json')); signal = signal or 'wss://' + where['signal']; stun = where['stun'] if stun is None else stun
    js = text('door', 'browser.js') + ''.join(text('web', 'core', f) for f in CORE) + ''.join(text('web', f) for f in SHARED) + text('door', 'door.js')
    # Of the texts only those that are named somewhere in there, in all the forms they have.
    named = {w for q in re.findall(r"'([^'\n]*)'|`([^`]*)`", re.sub(r'/\*.*?\*/', '', js, flags=re.S)) for w in re.findall(r'\w+', q[0] or q[1])}; says = {}
    for n in sorted(os.listdir(os.path.join(TOP, 'web', 'lang'))):
        l = json.loads(text('web', 'lang', n)); w = {**l['both'], **l['phone']}; says[n[:2]] = {'name': l['name'], 'w': {k: v for k, v in w.items() if re.sub('(_t|0)$', '', k) in named or (k[-1] in 'TB' and k[:-1] in named)}}
    # All of it inside one function: the page that comes from the PC has names of its own. What reads a QR code comes in only here, as it has no texts.
    js = "(() => {\n'use strict';\n" + text('web', 'qr.js') + js + '})();\n'
    js = js.replace('/*LANGS*/{}', json.dumps(says, ensure_ascii=False)).replace('/*STUN*/[]', json.dumps(['stun:' + s for s in stun])).replace('%SIGNAL%', signal).replace('%MOVED%', moved)
    # The cookies and icons that are drawn here. They borrow some of their colours from the others.
    icons = text('web', 'icons.svg'); mine = [re.search(rf'<symbol id="{i}".*?</symbol>', icons, re.S)[0] for i in ('ck', 'ckm', 'ckl', 'i-pc', 'i-right')]; look = ''.join(mine); have = set(re.findall(r' id="([^"]+)"', look))
    paints = {m[2]: m[0] for m in re.finditer(r'<(\w+) id="([^"]+)"[^>]*>.*?</\1>', ''.join(re.findall(r'<defs>(.*?)</defs>', icons, re.S)), re.S)}; need = []
    while look:
        new = [i for i in dict.fromkeys(re.findall(r'(?:url\(|href=")#([\w-]+)', look)) if i in paints and i not in need and i not in have]; need += new; look = ''.join(paints[i] for i in new)
    html = text('door', 'index.html').replace('%SIGNAL%', signal).replace('/*CSS*/', text('web', 'base.css') + text('web', 'off.css')).replace('<!--OFF-->', text('web', 'off.html').rstrip())
    html = html.replace('<!--ICONS-->', '<svg style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true"><defs>' + ''.join(paints[i] for i in need) + '</defs>' + ''.join(mine) + '</svg>')
    files = {'index.html': html, 'door.js': js, 'manifest.webmanifest': json.dumps(dict(name='Cookimote', short_name='Cookimote', id='./', start_url='./', scope='./', display='standalone', background_color='#0b1230', theme_color='#152151', icons=[dict(src='icon-512.png', sizes='512x512', type='image/png'), dict(src='icon-180.png', sizes='180x180', type='image/png')]))}
    files['sw.js'] = text('door', 'sw.js').replace('%BUILD%', hashlib.sha256(''.join(files.values()).encode()).hexdigest()[:12])
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        with open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n') as f: f.write(t)
    for a, b in (('cookie-48', 'icon-48'), ('phone-180', 'icon-180'), ('phone-512', 'icon-512')): shutil.copy(os.path.join(TOP, 'assets', 'icons', a + '.png'), os.path.join(out, b + '.png'))
    return files

if __name__ == '__main__':
    a = sys.argv[1:]; o = {a[i][2:]: a[i + 1] for i in range(1, len(a), 2)}; f = build(a[0], o.get('signal', ''), [s for s in o['stun'].split(',') if s] if 'stun' in o else None, o.get('moved', '')); print({n: len(t.encode()) for n, t in f.items()})
