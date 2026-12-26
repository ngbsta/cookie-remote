"""Remote access in the tests: the introduction service in Cloudflare's own runtime, the little page on a server of its own, and a PC that knows both.
Everything runs on this machine. `Net` puts the parts into networks of their own, each behind a router that translates addresses as those at home do."""
import atexit, functools, http.server, json, os, socket, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.environ.get('COOKIMOTE_DOOR') or os.path.join(ROOT, 'door'))      # COOKIMOTE_DOOR: the folder "door" of another version, such as the one that is online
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
            s.p.wait(); s.p = None; end = time.time() + 5
            while time.time() < end:      # what node has started ends a moment later than node
                try: socket.create_connection(('127.0.0.1', s.port), .2).close(); time.sleep(.05)
                except OSError: break
class Door:
    """The little page, as it would stand on the internet. `of`: the folder "door" of another version."""
    def __init__(s, port=8090, signal='ws://127.0.0.1:8787', stun=(), moved='', of=None):
        s.dir = tempfile.mkdtemp(prefix='cookimote-door-'); s.port = port
        if of: subprocess.run([sys.executable, os.path.join(of, 'build.py'), s.dir, '--signal', signal, '--stun', ','.join(stun)], check=True, stdout=subprocess.DEVNULL)
        else: build(s.dir, signal, list(stun), moved)
        s.srv = http.server.ThreadingHTTPServer(('0.0.0.0', port), functools.partial(Quiet, directory=s.dir)); s.srv.daemon_threads = True
        threading.Thread(target=s.srv.serve_forever, daemon=True).start(); s.url = f'http://localhost:{port}/'
    def stop(s): s.srv.shutdown(); s.srv.server_close()
def pc(port=2760, door='http://localhost:8090/', signal='127.0.0.1:8787', stun=(), on=True, env=None, **k):
    """A PC that knows where the page and the service are."""
    s = Server(port, env={'COOKIMOTE_PLACES': json.dumps(dict(door=door, signal=signal, stun=list(stun))), **(env or {})}, **k)
    if on: assert s.until(lambda st: st['remote']['up'], 8), s.state.get('remote')
    return s
def invitation(s):
    """What stands in the QR code of the window, a new one for every phone."""
    end = time.time() + 8
    while time.time() < end:
        u = s.get('/test/code')['u']
        if '#i=' in u: time.sleep(.3); return u      # the service has to hear of it too; nobody scans a code sooner
        time.sleep(.1)
    raise AssertionError(u)
class Far(Phone):
    """A phone that opens the little page. It keeps what it knows for as long as its browser context lives."""
    def __init__(s, pw, srv, url, **k):
        k.setdefault('standalone', False); super().__init__(pw, srv, url=url, **k)
    def text(s): return s.ev("() => document.body.innerText")
    def shows(s, t, ms=12000): return s.until(f'() => !!document.body && document.body.innerText.includes({json.dumps(t)})', ms)

# ---- networks of their own ----
CLONE_NEWNET = 0x40000000
def sh(c, ok=False):
    r = subprocess.run(c, shell=True, capture_output=True, text=True)
    if r.returncode and not ok: raise RuntimeError(c + '\n' + r.stderr)
    return r.stdout
def within(ns, f):
    """Runs f inside a network. Whatever sockets it opens stay there."""
    out = {}
    def go():
        fd = os.open(f'/var/run/netns/{ns}', os.O_RDONLY)
        try: os.setns(fd, CLONE_NEWNET); out['r'] = f()
        except BaseException as e: out['e'] = e
        finally: os.close(fd)
    t = threading.Thread(target=go); t.start(); t.join()
    if 'e' in out: raise out['e']
    return out['r']
class Net:
    """The internet, and two homes: "pc" with the PC in it and "phone" with the phone, each behind a router of its own. A router lets answers in and nothing else, as those at
    home do. `strict` names those that give every partner another address, as many mobile networks do. A second way out for the phone ("cell") waits until it is needed, and so does the
    cable that puts it into the PC's own home.
    The phone's own line takes `ms` for the way there and back, carries `rate` million bits a second and loses `loss` of a hundred packets."""
    HUB, STUN = '203.0.113.10', ['203.0.113.10:3478', '203.0.113.11:3478']
    def __init__(s, strict=(), v6=False, ms=0, rate=0, loss=0):
        s.close(); s.v6 = v6; s.STUN = s.STUN + ['[2001:db8::10]:3478'] * v6; s.slow = (ms, rate, loss); atexit.register(s.close); sh('ip netns add ck-inet && ip netns exec ck-inet ip link set lo up && ip netns exec ck-inet ip link add br0 type bridge && ip netns exec ck-inet ip link set br0 up')
        for a in ('203.0.113.10/24', '203.0.113.11/24', *(('2001:db8::10/64',) if v6 else ())): sh(f'ip netns exec ck-inet ip addr add {a} dev br0 {"nodad" if ":" in a else ""}')
        if v6: sh('ip netns exec ck-inet sysctl -qw net.ipv6.conf.all.forwarding=1')
        for i, (home, lan, wan) in enumerate((('pc', '192.168.1', '203.0.113.20'), ('phone', '10.0.0', '203.0.113.30'), ('cell', '10.0.1', '203.0.113.40'))): s.home(home, lan, wan, home in strict, i)
        sh('ip link add g1 type veth peer name visit netns ck-r-pc && ip link set g1 netns ck-phone name eth2 && ip netns exec ck-r-pc ip link set visit master lan up && ip netns exec ck-phone ip addr add 192.168.1.20/24 dev eth2')
        s.stuns = [within('ck-inet', lambda a=a: s.stun(a)) for a in s.STUN]
    def home(s, n, lan, wan, strict, i):
        r = 'ck-r-' + n; who = 'ck-' + ('phone' if n == 'cell' else n); dev = 'eth' + str(1 if n == 'cell' else 0)
        if n != 'cell': sh(f'ip netns add {who} && ip netns exec {who} ip link set lo up')
        sh(f'ip netns add {r} && ip netns exec {r} ip link set lo up && ip link add w{i} type veth peer name wan netns {r} && ip link set w{i} netns ck-inet && ip netns exec ck-inet ip link set w{i} master br0 up && ip netns exec {r} ip addr add {wan}/24 dev wan && ip netns exec {r} ip link set wan up')
        if n == 'phone' and any(s.slow):
            subprocess.Popen([sys.executable, __file__, 'wire', who, dev, r, 'lan', *map(str, s.slow)], start_new_session=True); end = time.time() + 5
            while 'lan' not in sh(f'ip netns exec {r} ip link') and time.time() < end: time.sleep(.05)
        else: sh(f'ip link add l{i} type veth peer name {"in" if n == "pc" else "lan"} netns {r} && ip link set l{i} netns {who} name {dev}')
        if n == 'pc': sh(f'ip netns exec {r} ip link add lan type bridge && ip netns exec {r} ip link set in master lan up')
        sh(f'ip netns exec {r} ip addr add {lan}.1/24 dev lan && ip netns exec {r} ip link set lan up && ip netns exec {who} ip addr add {lan}.10/24 dev {dev}')
        if n != 'cell': sh(f'ip netns exec {who} ip link set {dev} up && ip netns exec {who} ip route add default via {lan}.1')
        for f in ('iptables', *(('ip6tables',) if s.v6 else ())): sh(f'ip netns exec {r} {f} -P FORWARD DROP && ip netns exec {r} {f} -A FORWARD -i lan -j ACCEPT && ip netns exec {r} {f} -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT && ip netns exec {r} {f} -A INPUT -i wan -m state --state NEW -j DROP')
        sh(f'ip netns exec {r} sysctl -qw net.ipv4.ip_forward=1 && ip netns exec {r} iptables -t nat -A POSTROUTING -o wan -j MASQUERADE {"--random-fully" if strict else ""}')
        if s.v6 and n != 'cell':
            p = f'2001:db8:{i + 1}'; sh(f'ip netns exec {r} sysctl -qw net.ipv6.conf.all.forwarding=1 && ip netns exec {r} ip addr add 2001:db8::{i + 2}0/64 dev wan nodad && ip netns exec {r} ip addr add {p}::1/64 dev lan nodad && ip netns exec {r} ip route add default via 2001:db8::10 && ip netns exec {who} ip addr add {p}::10/64 dev {dev} nodad && ip netns exec {who} ip route add default via {p}::1 && ip netns exec ck-inet ip route add {p}::/64 via 2001:db8::{i + 2}0')
    def stun(s, at):
        import socket, struct
        ip, port = at.rsplit(':', 1); six = ip[0] == '['; u = socket.socket(socket.AF_INET6 if six else socket.AF_INET, socket.SOCK_DGRAM); u.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); u.bind((ip.strip('[]'), int(port)))
        def go():
            while True:
                try: b, a = u.recvfrom(2000)
                except OSError: return
                if len(b) >= 20 and b[:2] == b'\0\1':
                    # Which address one is seen from, mixed with the number that every such answer carries.
                    raw = socket.inet_pton(socket.AF_INET6 if six else socket.AF_INET, a[0].split('%')[0]); v = struct.pack('>BBH', 0, 1 + six, a[1] ^ 0x2112) + bytes(x ^ y for x, y in zip(raw, b[4:20])); u.sendto(b'\1\1' + struct.pack('>H', 4 + len(v)) + b[4:20] + struct.pack('>HH', 0x20, len(v)) + v, a)
        threading.Thread(target=go, daemon=True).start(); return u
    def go(s, to):
        """The phone changes its network: to "wifi", where it begins, "cell" for mobile data, "home" where the PC is, or "none"."""
        for i, n in enumerate(('wifi', 'cell', 'home')): sh(f'ip netns exec ck-phone ip link set eth{i} {"up" if n == to else "down"}')
        if to != 'none': sh(f'ip netns exec ck-phone ip route replace default via {dict(wifi="10.0.0.1", cell="10.0.1.1", home="192.168.1.1")[to]}')
    def still(s, sec):
        """The phone's browser stands still, as it does behind a lock or under a menu of the phone."""
        l = [int(x) for x in sh('ip netns pids ck-phone').split()]
        for n in l: os.kill(n, 19)
        time.sleep(sec)
        for n in l: os.kill(n, 18)
    def listen(s):
        """Everything that crosses the internet from now on, as whoever runs the introduction service or sits in between sees it."""
        import socket, struct
        def go():
            k = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)); k.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 24); return k
        k = within('ck-inet', go); said = []; ways = {}
        def hear():
            while True:
                b = k.recv(65535)
                if b[12:14] != b'\x08\x00': continue
                ip = b[14:]; h = (ip[0] & 15) * 4; n = struct.unpack('>H', ip[2:4])[0]; src, dst = socket.inet_ntoa(ip[12:16]), socket.inet_ntoa(ip[16:20]); a, z = struct.unpack('>HH', ip[h:h + 4])
                if ip[9] == 17: said.append(('udp', (src, a), (dst, z), ip[h + 8:n]))
                elif ip[9] == 6:
                    d = ip[h + (ip[h + 12] >> 4) * 4:n]; q = struct.unpack('>I', ip[h + 4:h + 8])[0]; w = ways.setdefault((src, a, dst, z), {})
                    if d: w.setdefault(q, d); said.append(('tcp', (src, a), (dst, z), d))
        threading.Thread(target=hear, daemon=True).start(); s.said, s.ways = said, ways
    def letters(s):
        """What was said through the introduction service, taken out of its wrapping. (Browsers pack what they say themselves. It is here all the same, on its way to the PC.)"""
        out = []
        for w in s.ways.values():
            b = b''.join(w[q] for q in sorted(w)); b = b.split(b'\r\n\r\n', 1)[-1]
            while len(b) >= 2:
                n = b[1] & 127; i = 2
                if n == 126: n = int.from_bytes(b[2:4], 'big'); i = 4
                k = b[i:i + 4] if b[1] & 128 else b'\0' * 4; i += 4 if b[1] & 128 else 0; d = b[i:i + n]; out.append(bytes(x ^ k[j & 3] for j, x in enumerate(d))); b = b[i + n:]
        return out
    def close(s):
        sh(f"pkill -9 -f '{os.path.basename(__file__)} wire'", ok=True)
        for n in ('ck-inet', 'ck-pc', 'ck-phone', 'ck-r-pc', 'ck-r-phone', 'ck-r-cell'): sh(f'ip netns pids {n} 2>/dev/null | xargs -r kill -9; ip netns del {n}', ok=True)
    # what stands in it
    def hub(s, **k): return Hub(8787, pre=('ip', 'netns', 'exec', 'ck-inet'), **k)
    def door(s, **k):
        d = Door.__new__(Door); within('ck-phone', lambda: d.__init__(8090, 'ws://203.0.113.10:8787', s.STUN, **k)); return d
    def pc(s, port=2770, **k):
        """Its web server only answers this machine itself. So a pipe leads into its network."""
        import common
        real, common.EXE = common.EXE, os.path.join(tempfile.mkdtemp(), 'cookimote'); open(common.EXE, 'w').write(f'#!/bin/sh\nexec ip netns exec ck-pc {real} "$@"\n'); os.chmod(common.EXE, 0o755); pipe(port, 'ck-pc')
        try: r = pc(port, signal='203.0.113.10:8787', stun=s.STUN, env={'COOKIMOTE_IP': '192.168.1.10', **k.pop('env', {})}, **k)
        finally: common.EXE = real
        # Its own network is trusted, as it is after the first start, and everything in it but the router has another card.
        r.set(nets=[['192.168.1.10', 'aabbccddee01']], card='aabbccddee99'); return r
    def browser(s, pw, kind='chromium'):
        t = getattr(pw, kind); w = os.path.join(tempfile.mkdtemp(), 'browser'); open(w, 'w').write(f'#!/bin/sh\nexec ip netns exec ck-phone "{t.executable_path}" "$@"\n'); os.chmod(w, 0o755)
        return t.launch(executable_path=w, args=['--no-proxy-server', '--disable-features=LocalNetworkAccessChecks,BlockInsecurePrivateNetworkRequests'] if kind == 'chromium' else [])      # the little page stands on this machine here, which a page may not ask for
def wire(a, da, b, db, ms, rate, loss):
    """A cable between two networks that takes its time, as a mobile connection does. It ends with the networks."""
    import collections, fcntl, random, select, struct
    ends = []
    for ns, dev in ((a, da), (b, db)):
        with open(f'/var/run/netns/{ns}') as f: os.setns(f.fileno(), CLONE_NEWNET)
        t = os.open('/dev/net/tun', os.O_RDWR | os.O_NONBLOCK); fcntl.ioctl(t, 0x400454CA, struct.pack('16sH22x', dev.encode(), 0x1002)); ends.append(t)
    on = [collections.deque(), collections.deque()]; free = [0.0, 0.0]; late = float(ms) / 2000; per = float(rate) * 125000
    while True:
        now = time.time(); wait = min([q[0][0] - now for q in on if q] + [1])
        for t in select.select(ends, [], [], max(wait, 0))[0]:
            i = ends.index(t)
            for _ in range(64):
                try: f = os.read(t, 2000)
                except BlockingIOError: break
                now = time.time(); start = max(now, free[i])
                # What waits longer than three tenths of a second is thrown away.
                if random.random() * 100 < float(loss) or start - now > .3: continue
                free[i] = start + (len(f) / per if per else 0); on[i].append((free[i] + late, f))
        now = time.time()
        for i, q in enumerate(on):
            while q and q[0][0] <= now:
                try: os.write(ends[1 - i], q.popleft()[1])
                except OSError: pass
PIPES = set()
def pipe(port, ns):
    import socket
    if port in PIPES: return
    PIPES.add(port)
    l = socket.socket(); l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); l.bind(('127.0.0.1', port)); l.listen(50)
    def pump(a, b):
        try:
            while (d := a.recv(65536)): b.sendall(d)
        except OSError: pass
        for x in (a, b):
            try: x.shutdown(socket.SHUT_RDWR)
            except OSError: pass
    def go():
        while True:
            a, _ = l.accept()
            try: b = within(ns, lambda: socket.create_connection(('127.0.0.1', port), 5))
            except OSError: a.close(); continue
            b.settimeout(None)
            for x, y in ((a, b), (b, a)): threading.Thread(target=pump, args=(x, y), daemon=True).start()
    threading.Thread(target=go, daemon=True).start()
if __name__ == '__main__' and sys.argv[1:2] == ['wire']: wire(*sys.argv[2:])
