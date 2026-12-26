"""A pretend PC with the real little page and the real introduction service. Writes the link for a phone, says yes to whoever asks, and keeps the log."""
import json, os, sys, time
sys.path.insert(0, 'tests'); from common import Server
s = Server(2700, live=False, env={'COOKIMOTE_PLACES': open('remote.json').read()})
print('line to the service', s.until(lambda st: st['remote']['up'], 60), json.dumps(s.state.get('remote'))[:300], flush=True)
n = 0
def link():
    global n; n += 1; u = s.get('/test/code')['u']; open(f'link{n}.txt', 'w').write(u); print('link', n, u.split('#')[0], len(u), flush=True)
for _ in range(int(sys.argv[1])): link(); time.sleep(1); s.win.send('{"t":"code","new":true}')
open('ready', 'w').write('1'); end = time.time() + 60 * int(sys.argv[2]); was = ''
while time.time() < end and not os.path.exists('stop'):
    if s.state.get('remote', {}).get('ask'): print('asked', s.state['remote']['ask'], flush=True); s.win.send('{"t":"allow","v":true}'); time.sleep(1)
    now = json.dumps([[p.get('name'), p.get('road'), p.get('ms')] for p in s.state.get('phones', [])])
    if now != was: was = now; print(time.strftime('%H:%M:%S'), 'phones', now, 'moves', len(s.log('move')), flush=True)
    time.sleep(.2)
import glob
for f in glob.glob(s.home + '/**/*.log', recursive=True): print('LOG', f); print(open(f, encoding='utf-8').read())
s.stop()
