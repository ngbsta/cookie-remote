"""The pretend PC for simulated iPhones and Android phones. A test inside the phone asks this second server what the PC noticed, and
hands it its pictures: serve.py ADDRESS PICTURES [command for the simulator, "xcrun simctl", and its id]"""
import http.server, json, os, subprocess, sys, threading, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import Server
class Pc(Server):
    """`address` is the one under which the phone finds this computer."""
    def __init__(s, address, port=2700):
        os.environ['COOKIMOTE_IP'] = address; s.address = address; super().__init__(port, live=False)
        s.set(anim=1, now={'src': 'YouTube', 'app': 'chrome', 'title': 'Aurora over the fjord', 'by': 'Slow Nature', 'play': True, 'dur': 5400000, 'pos': 754000}, vol=[40, False, 'Speakers'])
    def ticket(s): return f"http://{s.address}:{s.port}/#t=" + s.link().split('#t=')[1]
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
            elif u.path == '/open': r = sim('openurl', q['u']); s.say((r.stdout + r.stderr).decode())
            elif u.path == '/clip': s.say(sim('pbpaste').stdout.decode()) if 't' not in q else s.say(str(sim('pbcopy', input=q['t'].encode()).returncode))      # the clipboard of the phone
            elif u.path == '/check': bad.append(q['name']) if q['ok'] == '0' else None; print('ok   ' if q['ok'] == '1' else 'FAIL ', q['name'], q.get('info', '')[:600], flush=True); s.say('')
            elif u.path == '/end': s.say('\n'.join(bad)); print(f'{len(bad)} failed', flush=True); threading.Thread(target=lambda: (pc.stop(), os._exit(1 if bad else 0))).start()
            else: s.say('?')
        def do_POST(s):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(s.path).query)); d = s.rfile.read(int(s.headers['Content-Length'])); open(os.path.join(pictures, os.path.basename(q['n']) + '.png'), 'wb').write(d); s.say('')
    print('ready', flush=True); http.server.ThreadingHTTPServer(('127.0.0.1', 2701), Ask).serve_forever()
