"""Remote access in the tests: the introduction service in Cloudflare's own runtime, the little page on a server of its own, and a PC that knows both.
Everything runs on this machine. `Net` puts the parts into networks of their own, each behind a router that translates addresses as those at home do."""
import atexit, functools, http.server, json, os, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, 'door'))
from build import build
from common import Server, Phone, sync_playwright, MINI, SAFE

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
    def end_headers(s): s.send_header('Cache-Control', 'no-cache'); super().end_headers()
class Hub:
    """The introduction service. `calls`: how many one home may make in a minute."""
    def __init__(s, port=8787, door='http://localhost:8090', safe='3.0.0', calls=100000, pre=()):
        s.port = port; s.args = [*pre, 'node', os.path.join(HERE, 'hub.mjs'), str(port), door, safe, str(calls)]; s.p = None; s.start(); atexit.register(s.stop)
    def start(s):
        s.p = subprocess.Popen(s.args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True); l = s.p.stdout.readline(); assert l.strip() == 'ready', l + s.p.stdout.read(2000)
    def stop(s):
        if s.p:
            try: os.killpg(s.p.pid, 9)
            except ProcessLookupError: pass
            s.p.wait(); s.p = None
class Door:
    """The little page, as it would stand on the internet."""
    def __init__(s, port=8090, signal='ws://127.0.0.1:8787', stun=(), moved=''):
        s.dir = tempfile.mkdtemp(prefix='cookimote-door-'); s.port = port; build(s.dir, signal, list(stun), moved); s.srv = http.server.ThreadingHTTPServer(('0.0.0.0', port), functools.partial(Quiet, directory=s.dir)); s.srv.daemon_threads = True
        threading.Thread(target=s.srv.serve_forever, daemon=True).start(); s.url = f'http://localhost:{port}/'
    def stop(s): s.srv.shutdown(); s.srv.server_close()
def pc(port=2760, door='http://localhost:8090/', signal='127.0.0.1:8787', stun=(), on=True, env=None, **k):
    """A PC with remote access switched on."""
    s = Server(port, env={'COOKIMOTE_PLACES': json.dumps(dict(door=door, signal=signal, stun=list(stun))), **(env or {})}, **k)
    if on: s.win.send('{"t":"remote","v":true}'); assert s.until(lambda st: st['remote']['up'], 8), s.state.get('remote')
    return s
def invitation(s, id=''):
    """What stands in the QR code that the window shows for a phone."""
    s.win.send(json.dumps({'t': 'invite', 'id': id})); assert s.until(lambda st: st['remote']['invite']), s.state.get('remote'); return s.get('/test/invite')['u']
class Far(Phone):
    """A phone that opens the little page. It keeps what it knows for as long as its browser context lives."""
    def __init__(s, pw, srv, url, **k):
        k.setdefault('standalone', False); super().__init__(pw, srv, url=url, **k)
    def text(s): return s.ev("() => document.body.innerText")
    def shows(s, t, ms=12000): s.g.wait_for_function('t => document.body && document.body.innerText.includes(t)', arg=t, timeout=ms) if False else s.until(f'() => !!document.body && document.body.innerText.includes({json.dumps(t)})', ms)
