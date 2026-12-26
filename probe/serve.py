"""Pages that try every way in which a page can give a file to an iPhone. One server, seen under several addresses."""
import http.server, json, mimetypes, os, subprocess, sys, threading, time, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); PIC = sys.argv[2]; SIM = sys.argv[3]; os.makedirs(PIC, exist_ok=True); LOG = []
def note(*a): LOG.append(' '.join(map(str, a))); print('LOG', *a, flush=True)
APP = '''<!doctype html><html><head><meta charset="utf-8"><title>%(name)s</title><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="%(name)s">
<style>body{background:#0b1230;color:#fff;font:15px system-ui;padding:60px 8px}a,button{display:inline-block;background:#26376f;color:#fff;border:0;border-radius:8px;padding:9px 10px;margin:3px;font:14px system-ui;text-decoration:none}img{width:120px;-webkit-touch-callout:default}</style></head><body>
<h1>%(name)s</h1><div id="x"></div><div id="out"></div>
<script>
const say = (...a) => { fetch('/log?x=' + encodeURIComponent('%(name)s ' + a.join(' '))); out.textContent = a.join(' ').slice(0, 200); }, born = Date.now();
const H = location.host, other = '%(other)s', port2 = location.hostname + ':%(second)s';
const add = (n, f) => { const b = document.createElement('button'); b.textContent = n; b.onclick = f; x.append(b); }, link = (n, href, o = {}) => { const a = document.createElement('a'); a.textContent = n; a.href = href; Object.assign(a, o); a.addEventListener('click', () => say('click', n)); x.append(a); };
const E = { P: 'doc.pdf', Z: 'pack.zip', J: 'hills.jpg', M: 'clip.mp4' };
for (const [k, f] of Object.entries(E)) link('A' + k, `http://${other}/get/${f}`, { target: '_blank' });        // another address, new window
for (const [k, f] of Object.entries(E)) link('B' + k, `http://${other}/show/${f}`, { target: '_blank' });       // the same, shown and not handed over
link('CP', `http://${other}/get/doc.pdf`); link('CZ', `http://${other}/get/pack.zip`);                            // another address, the same window
link('DP', `http://${port2}/get/doc.pdf`, { target: '_blank' }); link('DZ', `http://${port2}/get/pack.zip`, { target: '_blank' });   // the same name, another port
link('EL', `http://${other}/land/doc.pdf`, { target: '_blank' }); link('EM', `http://${other}/land/clip.mp4`, { target: '_blank' });   // a page of its own in between
const G = { Z: 'pack.zip', X: 'data.bin', D: 'words.docx', T: 'notes.txt', S: 'song.mp3', P: 'doc.pdf', M: 'clip.mp4', J: 'hills.jpg' };
for (const [k, f] of Object.entries(G)) { link('V' + k, `http://${other}/pass/show/${f}`, { target: '_blank' }); link('W' + k, `http://${other}/pass/get/${f}`, { target: '_blank' }); link('Y' + k, `http://${other}/show/${f}`); link('U' + k, `http://${other}/get/${f}`); }
let held = null; for (const n of [100, 200, 400, 800]) add('H' + n, async () => { say('click H' + n); held = null; const parts = [], t = Date.now(); try { for (let i = 0; i < n; i++) parts.push(new Blob([await (await fetch('/zero?n=1048576&i=' + i)).arrayBuffer()])); held = new File(parts, 'big' + n + '.bin', { type: 'application/octet-stream' }); say('held', n, held.size, 'after', Date.now() - t, 'ms'); } catch (e) { say('held', n, 'failed', e.name, e.message); } });
add('HS', async () => { say('click HS'); const t = Date.now(); try { await navigator.share({ files: [held] }); say('big shared', Date.now() - t); } catch (e) { say('big share', e.name, e.message, Date.now() - t); } });
link('FP', '/get/doc.pdf', { target: '_blank' }); link('GP', '/get/doc.pdf', { download: 'doc.pdf' }); link('GZ', '/get/pack.zip');
add('IF', () => { say('click IF'); const i = document.createElement('iframe'); i.style.cssText = 'width:1px;height:1px'; i.src = '/get/doc.pdf'; document.body.append(i); });
link('PT', `http://${port2}/land/pack.zip`, { target: '_blank' }); link('HT', `/land/pack.zip`, { target: '_blank' }); link('NM', `http://%(mac)s:2702/land/pack.zip`, { target: '_blank' }); link('V6', `http://[::ffff:${location.hostname}]:2702/land/pack.zip`, { target: '_blank' });
const go = (n, href, ms) => add(n, async () => { say('click', n); if (ms) await new Promise(r => setTimeout(r, ms)); const a = Object.assign(document.createElement('a'), { href, target: '_blank', rel: 'noopener' }); document.body.append(a); a.click(); a.remove(); });
go('HJ', '/land/pack.zip'); go('HD', '/land/pack.zip', 400); link('HN', '/land/pack.zip', { target: '_blank', rel: 'noopener' }); go('PJ', `http://${port2}/land/pack.zip`); go('NJ', `http://%(mac)s:2702/land/pack.zip`); go('ND', `http://%(mac)s:2702/land/pack.zip`, 400);
link('XL', `x-safari-http://${H}/get/pack.zip`); link('XB', `x-safari-http://${H}/get/pack.zip`, { target: '_blank' }); add('XG', () => { say('click XG'); location.href = `x-safari-http://${H}/get/doc.pdf`; }); link('XP', `x-safari-http://${H}/land/pack.zip`); add('WO', () => { say('click WO', !!window.open(`http://${port2}/land/pack.zip`, '_blank', 'popup,width=300,height=300')); });
add('XS', () => { say('click XS'); location.href = 'x-safari-https://example.com/'; }); add('XH', () => { say('click XH'); location.href = `x-safari-http://${other}/get/doc.pdf`; });
add('BL', async () => { const b = await (await fetch('/show/doc.pdf')).blob(), a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'doc.pdf'; document.body.append(a); a.click(); say('click BL'); });
link('NN', '/get/' + encodeURIComponent('Fotoğraf ığüşöç 写真 🍪 & %%20 .jpg'), { download: '' });
add('T3', async () => { say('click T3'); for (const n of ['hills.jpg', 'clip.mp4', 'doc.pdf']) { const a = document.createElement('a'); a.href = '/get/' + n + '?x=3'; a.download = ''; document.body.append(a); a.click(); a.remove(); await new Promise(r => setTimeout(r, 400)); } });
add('K3', async () => { say('click K3'); for (const n of ['hills.jpg', 'clip.mp4', 'doc.pdf']) { const a = document.createElement('a'), b = await (await fetch('/show/' + n)).blob(); a.href = URL.createObjectURL(b); a.download = 'blob ' + n; document.body.append(a); a.click(); a.remove(); await new Promise(r => setTimeout(r, 400)); } });
const F = {}; const get = async (n, name) => F[name || n] || (F[name || n] = new File([await (await fetch('/show/' + n)).blob()], name || n, { type: { jpg: 'image/jpeg', mp4: 'video/mp4', pdf: 'application/pdf', zip: 'application/zip' }[n.split('.')[1]] }));
const share = async l => { const files = l.map(n => F[n]); say('can', !!navigator.canShare && navigator.canShare({ files })); try { await navigator.share({ files }); say('shared'); } catch (e) { say('share', e.name, e.message); } };
if (navigator.share) (async () => { for (const n of ['hills.jpg', 'clip.mp4', 'doc.pdf', 'pack.zip']) await get(n); await get('hills.jpg', 'Fotoğraf ığüşöç 写真 🍪.jpg'); await get('hills.jpg', 'two.jpg'); say('files ready'); })();
if (navigator.share) { add('S1', () => share(['hills.jpg'])); add('S3', () => share(['hills.jpg', 'two.jpg', 'Fotoğraf ığüşöç 写真 🍪.jpg'])); add('SM', () => share(['clip.mp4'])); add('SP', () => share(['doc.pdf'])); add('SZ', () => share(['pack.zip'])); add('SX', () => share(['hills.jpg', 'clip.mp4', 'doc.pdf'])); add('SA', async () => { await new Promise(r => setTimeout(r, 1500)); share(['doc.pdf']); }); }
x.insertAdjacentHTML('afterend', '<p><img src="/show/hills.jpg" alt="picture"> <video src="/show/clip.mp4" width="120" playsinline controls aria-label="film"></video></p>');
say('here', 'standalone', navigator.standalone, 'display', matchMedia('(display-mode: standalone)').matches, matchMedia('(display-mode: fullscreen)').matches, 'secure', isSecureContext, 'share', !!navigator.share, 'size', innerWidth + 'x' + innerHeight, 'screen', screen.width + 'x' + screen.height, 'history', history.length, navigator.userAgent);
addEventListener('pageshow', e => say('pageshow', e.persisted)); document.addEventListener('visibilitychange', () => say('hidden', document.hidden));
</script></body></html>'''
LAND = '''<!doctype html><html><head><meta charset="utf-8"><title>Landing</title><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="background:#26376f;color:#fff;font:20px system-ui;padding:120px 20px"><h1>Landing</h1>
<p><a style="color:#fff" href="/get/%(f)s">GETIT</a></p><p><button onclick="history.back()">BACKIT</button> <button onclick="window.close()">CLOSEIT</button></p>
<script>fetch('/log?x=' + encodeURIComponent('landing standalone ' + navigator.standalone + ' size ' + innerWidth + 'x' + innerHeight + ' screen ' + screen.width + 'x' + screen.height + ' history ' + history.length + ' opener ' + !!window.opener + ' display ' + matchMedia('(display-mode: standalone)').matches))</script></body></html>'''
PASS = '''<!doctype html><html><head><meta charset="utf-8"><title>Pass</title><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="background:#26376f;color:#fff;font:20px system-ui;padding:120px 20px"><h1>Pass</h1>
<script>const own = matchMedia('(display-mode: standalone)').matches || matchMedia('(display-mode: fullscreen)').matches; fetch('/log?x=' + encodeURIComponent('pass own ' + own + ' standalone ' + navigator.standalone + ' size ' + innerWidth + 'x' + innerHeight + ' screen ' + screen.height + ' share ' + !!navigator.share)).then(() => { if (!own) location.replace('/%(f)s'); });</script></body></html>'''
class S(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def out(s, b, kind='text/html; charset=utf-8', code=200, **h):
        s.send_response(code); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(b))); [s.send_header(k.replace('_', '-'), v) for k, v in h.items()]; s.end_headers()
        if s.command != 'HEAD': s.wfile.write(b)
    def do_HEAD(s): s.do_GET()
    def do_GET(s):
        u = urllib.parse.urlsplit(s.path); q = dict(urllib.parse.parse_qsl(u.query)); p = urllib.parse.unquote(u.path)
        if p == '/log': note(q['x']); return s.out(b'')
        if p == '/zero': return s.out(int(q.get('i', 0)).to_bytes(4, 'big') * (int(q['n']) // 4), 'application/octet-stream')
        if p == '/logs': b = '\n'.join(LOG); return s.out(b.encode(), 'text/plain')
        if p == '/app':
            host = s.headers['Host']; name = host.split(':')[0]; others = json.loads(os.environ['HOSTS']); other = next(o for o in others if o != name) + ':2702'
            return s.out((APP % dict(name=q.get('n', 'Probe'), other=other, second='2703', mac=os.environ.get('MAC', 'localhost'))).encode(), Cache_Control='no-store')
        if p.startswith('/pass/'): return s.out((PASS % dict(f=p[6:])).encode(), Cache_Control='no-store')
        if p.startswith('/land/'): return s.out((LAND % dict(f=p[6:])).encode(), Cache_Control='no-store')
        if p.startswith(('/get/', '/show/')):
            f = os.path.join(HERE, 'files', 'hills.jpg' if '写真' in p else os.path.basename(p))
            if not os.path.exists(f): return s.out(b'', code=404)
            b = open(f, 'rb').read(); kind = mimetypes.guess_type(f)[0] or 'application/octet-stream'; r = s.headers.get('Range'); note('ask', s.command, s.headers['Host'], p, 'range', r, 'agent', s.headers.get('User-Agent', '')[:90]); h = dict(Accept_Ranges='bytes', ETag='"x%d"' % len(b))
            if p.startswith('/get/'): h['Content_Disposition'] = "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(p))
            if r and r.startswith('bytes='):
                a, z = r[6:].split('-'); a = int(a or 0); z = min(int(z or len(b) - 1), len(b) - 1); return s.out(b[a:z + 1], kind, 206, Content_Range=f'bytes {a}-{z}/{len(b)}', **h)
            return s.out(b, kind, **h)
        if p == '/mem':
            l = subprocess.run(['ps', '-axo', 'rss,comm'], capture_output=True, text=True).stdout.split('\n'); t = {}
            for x in l:
                m = x.strip().split(None, 1)
                if len(m) == 2 and any(w in m[1] for w in ('WebKit', 'MobileSafari', 'SharingViewService', 'ShareSheet')): t[os.path.basename(m[1])] = max(t.get(os.path.basename(m[1]), 0), int(m[0]) // 1024)
            note('memory', q['n'], t); return s.out(b'')
        if p == '/open': r = subprocess.run(['xcrun', 'simctl', 'openurl', SIM, q['u']], capture_output=True); return s.out(r.stdout + r.stderr, 'text/plain')
        s.out(b'?', code=404)
    def do_POST(s):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(s.path).query)); d = s.rfile.read(int(s.headers['Content-Length'])); open(os.path.join(PIC, os.path.basename(q['n']) + '.png'), 'wb').write(d); s.out(b'')
for port in (2702, 2703): srv = http.server.ThreadingHTTPServer(('0.0.0.0', port), S); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start()
print('ready', flush=True)
while True: time.sleep(60)
