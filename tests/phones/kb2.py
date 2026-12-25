"""What covers the page in full screen when the keyboard is up, and what the page could know about it. kb2.py PICTURES PACKAGE"""
import json, os, re, subprocess, sys, threading, time, urllib.request, http.server
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from client import Ws
OUT, PKG = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
HTML = b"""<!doctype html><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-visual"><title>kb</title>
<style>body{margin:0;background:#134;color:#fff;font:15px sans-serif;height:100vh;overflow:hidden}#a{position:fixed;left:0;right:0;top:60px;display:grid;gap:8px;padding:10px}input,textarea,#c{height:38px;box-sizing:border-box;font-size:17px;background:#fff;color:#000;border:0;padding:8px;resize:none}#l{position:fixed;left:0;right:0;height:22px;background:#e33;top:0;text-align:center}
#m{position:fixed;visibility:hidden;width:1px;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px);border-bottom:0;margin-bottom:env(safe-area-max-inset-bottom,0px)}#h1{position:fixed;visibility:hidden;height:100lvh}#h2{position:fixed;visibility:hidden;height:100svh}</style>
<div id=m></div><div id=h1></div><div id=h2></div>
<div id=a><textarea id=x rows=1 placeholder=textarea autocorrect=on autocapitalize=off spellcheck=true enterkeyhint=enter></textarea><input id=p type=password placeholder=password autocomplete=off enterkeyhint=enter></div><div id=l>end</div>
<script>const l=document.getElementById('l'),p2=()=>{l.style.top=visualViewport.height-22+'px'};visualViewport.onresize=p2;p2();
const tell=()=>{const s=getComputedStyle(m);return JSON.stringify({vv:+visualViewport.height.toFixed(1),inner:innerHeight,outer:outerHeight,scr:screen.height,avail:screen.availHeight,lvh:+h1.getBoundingClientRect().height.toFixed(1),svh:+h2.getBoundingClientRect().height.toFixed(1),sat:s.paddingTop,sab:s.paddingBottom,maxb:s.marginBottom})}</script>"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s): s.send_response(200); s.send_header('Content-Type', 'text/html'); s.send_header('Content-Length', str(len(HTML))); s.end_headers(); s.wfile.write(HTML)
    def log_message(s, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', 2800), H).serve_forever, daemon=True).start()
def adb(*a, raw=False, t=90):
    try: r = subprocess.run(['adb', *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: return b'' if raw else ''
    return r.stdout if raw else (r.stdout + r.stderr).decode(errors='replace').strip()
sh = lambda *a, **k: adb('shell', *a, **k)
def shot(n): open(f'{OUT}/{n}.png', 'wb').write(adb('exec-out', 'screencap', '-p', raw=True))
print(sh('getprop', 'ro.build.version.release'), sh('getprop ro.product.cpu.abilist'), sh(f'dumpsys package {PKG} | grep versionName'), flush=True)
sh("echo 'chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=*' > /data/local/tmp/chrome-command-line"); sh('am', 'set-debug-app', '--persistent', PKG)
sh('settings', 'put', 'secure', 'immersive_mode_confirmations', 'confirmed'); sh('pm', 'grant', PKG, 'android.permission.POST_NOTIFICATIONS'); sh('settings', 'put', 'secure', 'show_ime_with_hard_keyboard', '1')
ws = None; n = 0
def attach():
    global ws
    for _ in range(12):
        for name in [x for x in sh('cat /proc/net/unix | grep devtools_remote').split() if 'devtools_remote' in x and 'stetho' not in x and 'webview' not in x]:
            adb('forward', 'tcp:9222', 'localabstract:' + name.lstrip('@'))
            try:
                l = json.loads(urllib.request.urlopen('http://127.0.0.1:9222/json', timeout=5).read()); p = [p for p in l if p.get('type') == 'page' and '10.0.2.2' in p.get('url', '')]
                if p: ws = Ws('127.0.0.1', 9222, path='/devtools/page/' + p[0]['id'], auth=False); ws.s.settimeout(60); return True
            except Exception as e: print('  ', e, flush=True)
        time.sleep(5)
def ev(js, g=False):
    global n
    for _ in range(3):
        try:
            n += 1; ws.send(json.dumps({'id': n, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True, 'awaitPromise': True, 'userGesture': g}}))
            while True:
                j = ws.json()
                if j.get('id') == n: return j.get('result', {}).get('result', {}).get('value')
        except Exception as e: print('broke', e, flush=True); time.sleep(3); attach()
def webview():
    sh('uiautomator', 'dump', '--windows', '/sdcard/w.xml'); x = sh('cat', '/sdcard/w.xml'); m = re.search(r'<node [^>]*class="android.webkit.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    return tuple(map(int, m.groups())) if m else None
def insets():
    d = sh('dumpsys window'); r = {}
    for t in ('ime', 'navigationBars', 'statusBars'):
        m = re.findall(r'type=%s[^\n]*?frame=\[(\d+),(\d+)\]\[(\d+),(\d+)\][^\n]*?visible=(\w+)' % t, d); r[t] = [m[0][1], m[0][3], m[0][4]] if m else None
    return r
for nav in ('gestural', 'threebutton'):
    sh('cmd', 'overlay', 'enable-exclusive', '--category', 'com.android.internal.systemui.navbar.' + nav); time.sleep(4); sh('am', 'force-stop', PKG); time.sleep(1)
    print(sh(f"am start -a android.intent.action.VIEW -d 'http://10.0.2.2:2800/' {PKG}"), flush=True); time.sleep(12); shot(nav + '-0-open')
    if not attach(): print('no line'); continue
    print(nav, ev('navigator.userAgent'), flush=True); print('  page          ', ev('tell()'), insets(), flush=True)
    for full in (False, True):
        if full: ev('document.activeElement.blur()'); time.sleep(2); ev("document.documentElement.requestFullscreen({navigationUI:'hide'})", True); time.sleep(4); print('  full          ', ev('!!document.fullscreenElement'), ev('tell()'), insets(), flush=True)
        for f in 'xp':
            w = webview() or (0, 0, 0, 0); r = ev(f"(()=>{{const r=document.getElementById('{f}').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,devicePixelRatio]}})()")
            sh('input', 'tap', str(round(w[0] + r[0] * r[2])), str(round(w[1] + r[1] * r[2]))); time.sleep(5); i = insets(); t = json.loads(ev('tell()')); top = int(i['ime'][0]) if i['ime'] else 0
            print('  %-5s keyboard %s' % ('full' if full else 'page', f), 'focus', ev('document.activeElement.id'), t, i, 'seen', round((top - w[1]) / r[2], 1), 'too tall by', round(t['vv'] - (top - w[1]) / r[2], 1), re.findall(r'inputType=0x\w+', sh('dumpsys input_method'))[:1], flush=True); shot(f"{nav}-{'full' if full else 'page'}-{f}")
            ev('document.activeElement.blur()'); time.sleep(2)
