"""The pretend PC for simulated iPhones and Android phones. A test inside the phone asks this second server what the PC noticed, and
hands it its pictures: serve.py ADDRESS PICTURES [command for the simulator, "xcrun simctl", and its id]"""
import http.server, json, os, subprocess, sys, threading, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import Server
from far import Hub, Door
class Pc(Server):
    """`address` is the one under which the phone finds this computer."""
    def __init__(s, address, port=2700):
        os.environ['COOKIMOTE_IP'] = address; s.address = address; env = {}
        # With the introduction service at hand (tests/hub.mjs), the way from afar too. A simulator reaches this computer as localhost, which browsers trust like https.
        if os.environ.get('MINIFLARE'): s.hub = Hub(); s.door = Door(); env['COOKIMOTE_PLACES'] = json.dumps(dict(door=s.door.url, signal='127.0.0.1:8787', stun=[]))
        super().__init__(port, live=False, env=env); s.win.send('{"t":"remote","v":true}') if env else None
        s.set(anim=1, now={'src': 'YouTube', 'app': 'chrome', 'title': 'Aurora over the fjord', 'by': 'Slow Nature', 'play': True, 'dur': 5400000, 'pos': 754000}, vol=[40, False, 'Speakers'])
    def ticket(s): return f"http://{s.address}:{s.port}/#t=" + s.link().split('#t=')[1]
# Pages that do what the little page does when the one from the PC takes its place.
def dark(n, more=''): return f'<!doctype html><html><head><title>{n}</title><meta name="viewport" content="width=device-width"><meta name="apple-mobile-web-app-capable" content="yes"></head><body style="background:#0b1230;color:#fff"><h1>{n}</h1>{more}</body></html>'
NEW = json.dumps(dark('NAME', '<p>the new one</p>')); ODD = dict(plain=dark('Plain'), written=dark('Written', "<script>setTimeout(() => { document.open(); document.write(%s); document.close(); }, 2500)</script>" % NEW.replace('NAME', 'Written').replace('</', '<\\/')), early=dark('Early', "<script>document.open(); document.write(%s); document.close()</script>" % NEW.replace('NAME', 'Early').replace('</', '<\\/')),
    swapped=dark('Swapped', "<script>const d = new DOMParser().parseFromString(%s, 'text/html'); document.head.replaceChildren(...d.head.childNodes); document.body.replaceWith(d.body)</script>" % NEW.replace('NAME', 'Swapped').replace('</', '<\\/')))
if __name__ == '__main__':
    address, pictures, tool, phone = (sys.argv + ['true', ''])[1:5]; sim = lambda *a, **k: subprocess.run([*tool.split(), a[0], phone, *a[1:]], capture_output=True, **k); os.makedirs(pictures, exist_ok=True); pc = Pc(address); bad = []
    class Ask(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def say(s, x): b = (x if isinstance(x, str) else json.dumps(x)).encode(); s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
        def do_GET(s):
            u = urllib.parse.urlsplit(s.path); q = dict(urllib.parse.parse_qsl(u.query))
            if u.path == '/link': s.say(pc.ticket())
            elif u.path == '/get': s.say(pc.get())
            elif u.path == '/set': s.say(pc.set(**json.loads(q['j'])))
            elif u.path == '/state': s.say(pc.state)
            elif u.path == '/blank': s.send_response(200); s.send_header('Content-Type', 'text/html'); s.end_headers(); s.wfile.write(b'<title>Blank</title><p>Nothing here')
            elif u.path == '/icons': s.say('yes' if os.environ.get('ICONS') else '')
            elif u.path[1:] in ODD: b = ODD[u.path[1:]].encode(); s.send_response(200); s.send_header('Content-Type', 'text/html'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
            elif u.path == '/invite': pc.win.send('{"t":"invite","id":""}'); s.say(pc.get('/test/invite')['u'] if (pc.state.get('remote') or {}).get('on') and pc.until(lambda x: x['remote']['invite'], 8) else '')
            elif u.path == '/allow': pc.win.send('{"t":"allow","v":true}'); s.say('')
            elif u.path == '/open': r = sim('openurl', q['u']); s.say((r.stdout + r.stderr).decode())
            elif u.path == '/clip': s.say(sim('pbpaste').stdout.decode()) if 't' not in q else s.say(str(sim('pbcopy', input=q['t'].encode()).returncode))      # the clipboard of the phone
            elif u.path == '/check': bad.append(q['name']) if q['ok'] == '0' else None; print('ok   ' if q['ok'] == '1' else 'FAIL ', q['name'], q.get('info', '')[:600], flush=True); s.say('')
            elif u.path == '/end': s.say('\n'.join(bad)); print(f'{len(bad)} failed', flush=True); threading.Thread(target=lambda: (pc.stop(), os._exit(1 if bad else 0))).start()
            else: s.say('?')
        def do_POST(s):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(s.path).query)); d = s.rfile.read(int(s.headers['Content-Length'])); open(os.path.join(pictures, os.path.basename(q['n']) + '.png'), 'wb').write(d); s.say('')
    print('ready', flush=True); http.server.ThreadingHTTPServer(('127.0.0.1', 2701), Ask).serve_forever()
