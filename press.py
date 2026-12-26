"""A picture on a page without https, and what may keep a long press from it: press.py PORT"""
import http.server, os, sys
PNG = open(os.path.join(os.getcwd(), 'assets', 'icons', 'phone-512.png'), 'rb').read()
SOFT = 'body{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}img{-webkit-touch-callout:default;-webkit-user-select:text;user-select:text;pointer-events:auto}'
PREV = "document.addEventListener('contextmenu',e=>{seen.textContent+=' contextmenu';e.preventDefault()});"
HEAR = "document.addEventListener('contextmenu',e=>{seen.textContent+=' contextmenu'});"
PAGES = {'plain': ('', HEAR), 'css': (SOFT, HEAR), 'prevented': ('', PREV), 'both': (SOFT, PREV), 'touch': (SOFT, HEAR + "document.addEventListener('touchstart',e=>{},{passive:true});document.addEventListener('gesturestart',e=>e.preventDefault());")}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        p = s.path.strip('/').split('/')
        if p[0] == 'p': css, js = PAGES[p[1]]; b = f'<!doctype html><meta name=viewport content="width=device-width"><title>{p[1]}</title><style>{css}</style><body style="font:22px sans-serif"><p>page {p[1]}</p><img alt="Bild.png" src="/i/Bild.png" style="width:300px;display:block"><p id=seen>seen:</p><script>{js}</script>'.encode(); kind = 'text/html'
        elif p[0] == 'i': b, kind = PNG, 'image/png'
        else: return s.send_error(404)
        s.send_response(200); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
http.server.ThreadingHTTPServer(('0.0.0.0', int(sys.argv[1])), H).serve_forever()
