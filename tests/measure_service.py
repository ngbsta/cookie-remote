"""What one PC costs on the introduction service, counted: python3 measure_service.py [connections]. The free plan has 100,000 calls a day; a message on a line that stands
counts as a twentieth of one. Needs MINIFLARE, see hub.mjs."""
import socket, struct, sys
from far import *
from common import Check, THEMES
class Count:
    """Stands in front of the service and counts what comes in: calls, and messages on the lines."""
    def __init__(s, port, to):
        s.l = socket.create_server(('127.0.0.1', port)); s.to = to; s.calls = {'pc': 0, 'phone': 0}; s.said = {'pc': 0, 'phone': 0}; s.pings = 0; threading.Thread(target=s.run, daemon=True).start()
    def run(s):
        while True: a, _ = s.l.accept(); threading.Thread(target=s.one, args=(a,), daemon=True).start()
    def one(s, a):
        b = socket.create_connection(('127.0.0.1', s.to)); head = b''
        while b'\r\n\r\n' not in head: head += a.recv(4096)
        who = 'phone' if head.split(b' ')[1].count(b'/') == 3 else 'pc'; s.calls[who] += b'upgrade: websocket' in head.lower(); b.sendall(head); threading.Thread(target=s.back, args=(b, a), daemon=True).start(); buf = b''
        try:
            while d := a.recv(65536):
                b.sendall(d); buf += d
                while len(buf) > 1:      # one frame after the other; what comes from a client is masked
                    n = buf[1] & 127; i = 2 + (2 if n == 126 else 8 if n == 127 else 0)
                    if len(buf) < i + 4: break
                    n = struct.unpack('>H', buf[2:4])[0] if n == 126 else struct.unpack('>Q', buf[2:10])[0] if n == 127 else n; key = buf[i:i + 4]; i += 4
                    if len(buf) < i + n: break
                    if buf[0] & 15 == 1:
                        text = bytes(x ^ key[k % 4] for k, x in enumerate(buf[i:i + min(n, 8)]))
                        if text.startswith(b'ping'): s.pings += 1
                        else: s.said[who] += 1
                    buf = buf[i + n:]
        except OSError: pass
        for x in (a, b): x.close()
    def back(s, b, a):
        try:
            while d := b.recv(65536): a.sendall(d)
        except OSError: pass
def main():
    times = int((sys.argv + ['10'])[1]); hub = Hub(); n = Count(8786, 8787); door = Door(signal='ws://127.0.0.1:8786')
    with pc(2766, signal='127.0.0.1:8786') as s, sync_playwright() as pw:
        print('a PC starts:', n.calls['pc'], 'call,', n.said['pc'], 'messages'); p = Far(pw, s, invitation(s)); s.until(lambda st: st['remote']['ask'], 10); s.win.send('{"t":"allow","v":true}'); assert p.until("!!document.getElementById('app') && app.classList.contains('on')", 20000); p.wait(500); print('a phone is paired:', n.calls['phone'], 'call,', n.said['phone'] + n.said['pc'], 'messages in all')
        c0, m0 = dict(n.calls), dict(n.said)
        for _ in range(times): p.g.reload(); assert p.until("typeof live !== 'undefined' && live", 20000); p.wait(300)
        calls = (n.calls['phone'] - c0['phone']) / times; said = sum(n.said[k] - m0[k] for k in n.said) / times; print(f'one connection: {calls:.1f} calls, {said:.1f} messages (measured {times} times)')
        # A line is asked every four minutes whether it still stands; the service answers that without waking up, and it is not counted. A line breaks a few times a day.
        # As long as the code is on the screen of the PC there is a new one every three minutes, and the service hears of each: one message.
        for visits, hours in ((10, .5), (50, 1), (150, 2), (150, 24)): day = 4 + visits * calls + (4 + visits * said + hours * 20) / 20; print(f'a PC that is on all day, with {visits:3} connections from its phones and the code on its screen for {hours:4} hours: {day:6.1f} calls a day, so the free plan is enough for {100000 / day:7,.0f} of them')
        p.close()
    hub.stop(); door.stop()
if __name__ == '__main__': main()
