"""Every way a file can be reached from a page without https, for Safari: tabs.py PORT"""
import http.server, io, sys, zipfile, os, urllib.parse
ROOT = os.getcwd(); z = io.BytesIO(); a = zipfile.ZipFile(z, 'w'); a.writestr('a.txt', 'hello'); a.close()
def pdf():
    o = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Kids[3 0 R]/Count 1>>', b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]/Contents 4 0 R/Resources<</Font<</F 5 0 R>>>>>>', b'<</Length 44>>stream\nBT /F 24 Tf 40 100 Td (Hello from a PDF) Tj ET \nendstream', b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']
    b = b'%PDF-1.4\n'; at = []
    for i, x in enumerate(o): at.append(len(b)); b += b'%d 0 obj' % (i + 1) + x + b'endobj\n'
    s = len(b); b += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(b'%010d 00000 n \n' % i for i in at) + b'trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % s; return b
BAD = b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]>>endobj\ntrailer<</Root 1 0 R>>'
rd = lambda *p: open(os.path.join(ROOT, *p), 'rb').read()
FILES = {'pdf': ('application/pdf', pdf()), 'bad.pdf': ('application/pdf', BAD), 'zip': ('application/zip', z.getvalue()), 'docx': ('application/vnd.openxmlformats-officedocument.wordprocessingml.document', z.getvalue()), 'png': ('image/png', rd('assets', 'icons', 'phone-512.png')), 'mp4': ('video/mp4', rd('web', 'wake.mp4')), 'txt': ('text/plain', b'hello ' * 300)}
WAYS = ['direct', 'nocsp', 'octet', 'dl', 'blank']
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): print(s.command, s.path, s.headers.get('Range', ''), flush=True)
    def out(s, kind, b, extra=()):
        s.send_response(200); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(b))); [s.send_header(*h) for h in extra]; s.end_headers()
        if s.command != 'HEAD': s.wfile.write(b)
    def do_HEAD(s): s.do_GET()
    def do_GET(s):
        p = urllib.parse.unquote(s.path).strip('/').split('/')
        if p[0] == 'one':
            way, f = p[1:]; u = f'/x/{way}/{f}/File.{f}'
            link = {'dl': f'<a download href="{u}">go</a>', 'blank': f'<a target=_blank rel=noopener href="/mid/{f}">go</a>'}.get(way, f'<a href="{u}">go</a>')
            return s.out('text/html', f'<!doctype html><meta name=viewport content="width=device-width"><title>one</title><body style="font:30px sans-serif;padding:120px 40px"><p>still here {way} {f}</p>{link}'.replace('<a ', '<a style="display:block;padding:40px;background:#dde" ').encode())
        if p[0] == 'mid': return s.out('text/html', f'<!doctype html><meta name=viewport content="width=device-width"><title>mid</title><p style="font:30px sans-serif;padding:120px 40px">in between</p><script>setTimeout(()=>location.href="/x/direct/{p[1]}/File.{p[1]}",350)</script>'.encode())
        if p[0] == 'x':
            way, f = p[1:3]; kind, b = FILES[f]; e = [('Content-Disposition', f'attachment; filename="File.{f}"'), ('Cache-Control', 'private, no-store')]
            if way != 'nocsp': e += [('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'), ('Content-Security-Policy', "default-src 'none'; sandbox")]
            return s.out('application/octet-stream' if way == 'octet' else kind, b, e)
        s.send_error(404)
if __name__ == '__main__': http.server.ThreadingHTTPServer(('0.0.0.0', int(sys.argv[1])), H).serve_forever()
