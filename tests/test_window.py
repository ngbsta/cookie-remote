"""The window on the PC: every state in all languages (or those given: de fr), also where it does not get its full size (a TV at 200%). Reads the QR code back."""
from common import *
from client import Ws
import sys
JS=open(os.path.join(HERE,'audit.js')).read(); ALL=sorted(f[:-5] for f in os.listdir(os.path.join(ROOT,'web','lang'))); LANGS=[a for a in sys.argv[1:] if a in ALL] or ALL; OUT=next((a for a in sys.argv[1:] if a not in ALL),None)
c=Check(); seen={}
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-proxy-server'])
    for size in ((720,585),(720,540),(720,470),(660,440)):
        with Server(2780) as s:
            g=b.new_page(viewport=dict(width=size[0],height=size[1]),device_scale_factor=2); er=[]; g.on('pageerror',lambda e:er.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(300)
            def look(name,ms=700):
                g.wait_for_timeout(ms); g.evaluate(JS); r=g.evaluate('audit(null)'); c.ok+=not r; c.bad+=bool(r)
                for x in r: seen.setdefault(x,[]).append(f'{size[0]}×{size[1]} {lang} {name}')
                if OUT: g.screenshot(path=f'{OUT}/pc-{size[1]}-{lang}-{name}.png')
            for lang in LANGS:
                g.click('#lang'); look('languages',150); g.click(f'#langs [data-l={lang}]'); look('first')
                if lang==LANGS[0] and size[1]>550:
                    import cv2; g.locator('#qr').screenshot(path='/tmp/qr.png'); d=cv2.QRCodeDetector().detectAndDecode(cv2.imread('/tmp/qr.png'))[0]; c('QR code reads correctly',d==s.info['link'],(d,s.info['link'])); c('QR carries the key behind the #','/#k='+s.key in d)
                g.click('#code'); look('code'); c('code has six digits',len(g.inner_text('#dig').replace(' ',''))==6) if size[1]>500 else 0; g.click('#code'); s.set(wall='blocked'); look('firewall',1200); s.set(wall='ok')
                w=Ws('127.0.0.1',s.port,s.key,name='iPhone'); w.send('p1,4'); look('connected',900); g.click('#code'); look('add a phone'); g.click('#code'); w.send('{"t":"power","do":"timer","min":60}'); look('countdown'); w.send('{"t":"power","do":"cancel"}')
                w.send(json.dumps({'t':'link','u':'https://www.imdb.com/title/tt15398776/reviews-a-very-long-address-that-does-not-fit-here-and-wraps'})); w2=Ws('127.0.0.1',s.port,s.key,name='iPad'); w2.send('p1,12'); w3=Ws('127.0.0.1',s.port,s.key,name=''); look('three phones',900); c(f'unnamed phone {lang}',json.load(open(f'{ROOT}/web/lang/{lang}.json'))['window']['phone'] in g.inner_text('#sub'),g.inner_text('#sub')) if size[1]>500 else 0
                [x.close() for x in (w,w2,w3)]; look('waiting',1200); g.click('#forget'); look('are you sure',200); g.wait_for_timeout(3000)
            c(f'{size}: no page errors',not er,er); g.close()
    b.close()
for x,w in sorted(seen.items(),key=lambda i:-len(i[1])): print(f'{len(w):3} {x}   ({"; ".join(w[:3])}{" …" if len(w)>3 else ""})')
c.end()
