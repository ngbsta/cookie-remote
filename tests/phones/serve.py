"""The pretend PC for simulated iPhones and Android phones. A test inside the phone asks this second server what the PC noticed, and
hands it its pictures: serve.py ADDRESS PICTURES [command for the simulator, "xcrun simctl", and its id]"""
import glob, http.server, json, os, re, subprocess, sys, tempfile, threading, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import Server
from far import Hub, Door
class Pc(Server):
    """`address` is the one under which the phone finds this computer."""
    def __init__(s, address, port=2700):
        os.environ['COOKIMOTE_IP'] = address; s.address = address; env = {'COOKIMOTE_PORTS': f'{port},{port + 10}'}      # two of them, as on a real PC
        # With the introduction service at hand (tests/hub.mjs), the way from afar too. A simulator reaches this computer as localhost, which browsers trust like https.
        if os.environ.get('MINIFLARE'): s.hub = Hub(); s.door = Door(); env['COOKIMOTE_PLACES'] = json.dumps(dict(door=s.door.url, signal='127.0.0.1:8787', stun=[]))
        super().__init__(port, live=False, env=env); s.set(nets=[[address, 'aabbccddee01']]) if hasattr(s, 'hub') else None
        s.set(anim=1, now={'src': 'YouTube', 'app': 'chrome', 'title': 'Aurora over the fjord', 'by': 'Slow Nature', 'play': True, 'dur': 5400000, 'pos': 754000}, vol=[40, False, 'Speakers'])
    def wide(s, on):
        """Whether the introduction service is there. Without it the PC has only its address at home, and phones stay there."""
        if not hasattr(s, 'hub') or bool(s.hub.p) == on: return
        (s.hub.start if on else s.hub.stop)(); s.until(lambda st: st['remote']['up'] == on, 40)
    def ticket(s): return f"http://{s.address}:{s.port}/#t=" + s.get('/test/code?home=1')['u'].split('#t=')[1]
# Pages that do what the little page does when the one from the PC takes its place.
def dark(n, more=''): return f'<!doctype html><html><head><title>{n}</title><meta name="viewport" content="width=device-width"><meta name="apple-mobile-web-app-capable" content="yes"></head><body style="background:#0b1230;color:#fff"><h1>{n}</h1>{more}</body></html>'
NEW = json.dumps(dark('NAME', '<p>the new one</p>')); ODD = dict(plain=dark('Plain'), written=dark('Written', "<script>setTimeout(() => { document.open(); document.write(%s); document.close(); }, 2500)</script>" % NEW.replace('NAME', 'Written').replace('</', '<\\/')), early=dark('Early', "<script>document.open(); document.write(%s); document.close()</script>" % NEW.replace('NAME', 'Early').replace('</', '<\\/')),
    swapped=dark('Swapped', "<script>const d = new DOMParser().parseFromString(%s, 'text/html'); document.head.replaceChildren(...d.head.childNodes); document.body.replaceWith(d.body)</script>" % NEW.replace('NAME', 'Swapped').replace('</', '<\\/')))
# ---- files from the PC, and what the simulated phone keeps of them ----
FILES = tempfile.mkdtemp(); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PDF = b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF'
def make(name):
    """A file of that name. What is in it depends on the ending, "210M film.mp4" is as large as it says, and "YouTube.mp4" is a film in VP9, which the photos of an iPhone refuse."""
    p = os.path.join(FILES, name); big = re.match(r'(\d+)M ', name)
    with open(p, 'wb') as f:
        if big: f.write(os.urandom(1 << 20)); f.truncate(int(big[1]) << 20)
        elif name.startswith('YouTube'): f.write(open(os.path.join(ROOT, 'tests', 'phones', 'vp9.mp4'), 'rb').read())
        else: f.write(PDF if name.endswith('.pdf') else open(os.path.join(ROOT, *(('web', 'wake.mp4') if name.endswith('.mp4') else ('assets', 'icons', 'phone-512.png'))), 'rb').read() if name.endswith(('.png', '.mp4')) else name.encode() * 500)
    return p
def kept(phone):
    """What is in the photos and in the folders of the phone, as its Mac sees it. The last place is where iOS 18 puts what Safari has fetched."""
    d = os.path.expanduser(f'~/Library/Developer/CoreSimulator/Devices/{phone}/data'); l = []
    for pat in ('Media/DCIM/*/*', 'Containers/Shared/AppGroup/*/File Provider Storage/**/*', 'Containers/Data/Application/*/Library/Safari/Downloads/*/*'): l += [(os.path.getmtime(f), os.path.basename(f), os.path.getsize(f)) for f in glob.glob(os.path.join(d, pat), recursive=True) if os.path.isfile(f)]
    return [list(x[1:]) for x in sorted(l)]
def memory():
    """The largest process of each kind that shows a page, in MB."""
    t = {}
    for x in subprocess.run(['ps', '-axo', 'rss,comm'], capture_output=True, text=True).stdout.split('\n'):
        m = x.strip().split(None, 1)
        if len(m) == 2 and re.search('WebKit|MobileSafari|/Web$', m[1]): n = os.path.basename(m[1]); t[n] = max(t.get(n, 0), int(m[0]) // 1024)
    return t
if __name__ == '__main__':
    address, pictures, tool, phone = (sys.argv + ['true', ''])[1:5]; sim = lambda *a, **k: subprocess.run([*tool.split(), a[0], phone, *a[1:]], capture_output=True, **k); os.makedirs(pictures, exist_ok=True); pc = Pc(address); bad = []; END = 'the test went to its end'; ways = [0]
    class Ask(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def say(s, x): b = (x if isinstance(x, str) else json.dumps(x)).encode(); s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
        def do_GET(s):
            u = urllib.parse.urlsplit(s.path); q = dict(urllib.parse.parse_qsl(u.query))
            if u.path in ('/link', '/homelink'): pc.wide(u.path == '/homelink'); s.say(pc.ticket())
            elif u.path == '/get': s.say(pc.get())
            elif u.path == '/set': s.say(pc.set(**json.loads(q['j'])))
            elif u.path == '/state': s.say(pc.state)
            elif u.path == '/blank': s.send_response(200); s.send_header('Content-Type', 'text/html'); s.end_headers(); s.wfile.write(b'<title>Blank</title><p>Nothing here')
            elif u.path == '/icons': s.say('yes' if os.environ.get('ICONS') else '')
            elif u.path[1:] in ODD: b = ODD[u.path[1:]].encode(); s.send_response(200); s.send_header('Content-Type', 'text/html'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
            elif u.path == '/invite': pc.wide(True); s.say(next((x for x in (pc.get('/test/code')['u'] for _ in range(40)) if '#i=' in x or time.sleep(.2)), '') if os.environ.get('MINIFLARE') else '')
            elif u.path == '/wide': pc.wide(True); s.say('')
            elif u.path == '/name': pc.set(name=subprocess.run(['scutil', '--get', 'LocalHostName'], capture_output=True, text=True).stdout.strip()); s.say('')      # one that this network knows, as it knows that of a PC
            elif u.path == '/send': pc.get('/test/send?j=' + urllib.parse.quote(json.dumps([make(n) for n in q['l'].split('|')]))); s.say('')
            elif u.path == '/note': print('     ', q['s'], flush=True); s.say('')
            elif u.path == '/kept': s.say(dict(l=kept(phone), mem=memory()))
            elif u.path == '/find': d = os.path.expanduser(f'~/Library/Developer/CoreSimulator/Devices/{phone}/data'); s.say('; '.join(f'{os.path.relpath(os.path.join(w, x), d)[-150:]} {os.lstat(os.path.join(w, x)).st_size}' for w, a, b in os.walk(d) for x in a + b if q['n'] in x)[:1500])      # where something is that is not where it should be
            elif u.path == '/iconlink': pc.wide(True); s.say(pc.get('/test/icon?h=' + q.get('h', '0'))['u'])
            elif u.path == '/door': s.say(pc.door.url)
            elif u.path == '/trust': pc.set(nets=[[address, 'aabbccddee01']] if q['v'] == '1' else [[address, 'aabbccddee02']]); s.say('')
            elif u.path == '/digits': was = (pc.state.get('code') or {}).get('d'); pc.wide(True); pc.win.send('{"t":"code"}'); pc.until(lambda st: st['code'] and st['code']['d'] != was, 8); time.sleep(1); s.say((pc.state['code'] or {}).get('d', ''))      # what the window shows once somebody has asked for a code
            elif u.path == '/remove': [pc.win.send(json.dumps({'t': 'remove', 'id': d['id']})) for d in pc.state['devices'] if d['on']]; s.say('')
            elif u.path == '/allow': pc.win.send('{"t":"allow","v":true}'); s.say('')
            elif u.path == '/deny': pc.win.send('{"t":"allow","v":false}'); s.say('')
            elif u.path == '/open': r = sim('openurl', q['u']); s.say((r.stdout + r.stderr).decode())
            elif u.path == '/clip': s.say(sim('pbpaste').stdout.decode()) if 't' not in q else s.say(str(sim('pbcopy', input=q['t'].encode()).returncode))      # the clipboard of the phone
            elif u.path == '/check': bad.append(q['name']) if q['ok'] == '0' else None; print('ok   ' if q['ok'] == '1' else 'FAIL ', q['name'], ' '.join(q.get('info', '').split())[:200 if q['ok'] == '1' else 3000], flush=True); s.say('')
            elif u.path == '/through': ways[0] = 1; s.say('')
            elif u.path == '/end':
                if not ways[0]: bad.append(END); print('FAIL ', END, flush=True)
                s.say('\n'.join(bad)); print(f'{len(bad)} failed', flush=True); threading.Thread(target=lambda: (pc.stop(), hasattr(pc, 'hub') and pc.hub.stop(), os._exit(1 if bad else 0))).start()      # or the next test finds its place taken
            else: s.say('?')
        def do_POST(s):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(s.path).query)); d = s.rfile.read(int(s.headers['Content-Length'])); open(os.path.join(pictures, os.path.basename(q['n']) + '.png'), 'wb').write(d); s.say('')
    print('ready', flush=True); http.server.ThreadingHTTPServer(('127.0.0.1', 2701), Ask).serve_forever()
