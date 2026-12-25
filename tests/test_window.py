"""The window on the PC: every state in all languages (or those given: de fr), also where it does not get its full size (a TV at 200%). Reads the QR code back."""
from common import *
from client import Ws
import sys
JS=open(os.path.join(HERE,'audit.js')).read(); ALL=sorted(f[:-5] for f in os.listdir(os.path.join(ROOT,'web','lang'))); LANGS=[a for a in sys.argv[1:] if a in ALL] or ALL; OUT=next((a for a in sys.argv[1:] if a not in ALL),None)
# Remote access and the question about a network, as the PC would tell of them. test_remote.py goes through the real thing.
FAR='''([o,at])=>{ws.onmessage=null;const D=(name,far,tablet)=>({id:name,name,far,tablet,on:false,seen:Date.now()-36e5});
st.devices=[D('Living room iPad with a long name',true,true),D('居間のタブレットとキーボード',false,true),D('Büyükannemin telefonu 👵🏻',true,false),D('WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',false,false)].slice(0,o.n);st.phones=[];st.paired=o.n>0;st.net=o.net||'yes';
const code={qr:st.qr,left:590,sent:false,id:'',...o.invite};st.remote={on:true,up:true,off:null,old:false,ask:null,...o.remote,invite:o.invite?code:null};farAt=at?performance.now():-1e6;farOpen=!!o.open;render();return true}'''
FARS=[('connecting to the service',dict(n=0,open=1,remote=dict(up=False)),1),('the service is not to be had',dict(n=2,open=1,remote=dict(up=False)),0),('ready, no phone yet',dict(n=0,open=1),1),('who has the permission',dict(n=4,open=1),1),('who has the permission, closed',dict(n=4),1),
  ('code for a new phone',dict(n=0,open=1,invite={}),1),('code for a phone of the list',dict(n=4,open=1,invite=dict(id='Living room iPad with a long name')),1),('  … which shows it itself',dict(n=4,open=1,invite=dict(id='WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',sent=True)),1),('a phone asks',dict(n=2,open=1,remote=dict(ask=dict(name='Büyükannemin yeni telefonu 👵🏻',tablet=False,n='4829'))),1),
  ('switched off after 30 days',dict(n=4,open=1,remote=dict(on=False,off=['idle'])),1),('switched off by a phone',dict(n=4,open=1,remote=dict(on=False,off=['phone','Living room iPad with a long name'])),1),('  … closed',dict(n=4,remote=dict(on=False,off=['phone','iPad'])),1),('not safe any more',dict(n=4,open=1,remote=dict(on=False,old=True)),1),('is this network yours?',dict(n=2,net='ask'),1),('it is not',dict(n=2,net='no'),1)]
def main():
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
                    g.click('#lang'); look('languages',150); g.click(f'#langs [data-l={lang}]'); look('first'); g.click('#worn'); look('themes',150); g.keyboard.press('Escape')
                    if lang==LANGS[0] and size[1]>550:
                        import cv2; g.locator('#qr').screenshot(path='/tmp/qr.png'); d=cv2.QRCodeDetector().detectAndDecode(cv2.imread('/tmp/qr.png'))[0]; c('QR code reads correctly',d==s.info['link'],(d,s.info['link'])); c('QR carries a ticket behind the #, no key','/#t=' in d and s.key.split('.')[1] not in d)
                    g.click('#code'); look('code'); c('code has six digits',len(g.inner_text('#dig').replace(' ',''))==6) if size[1]>500 else 0; g.click('#code'); s.set(wall='blocked'); look('firewall',1200); s.set(wall='ok')
                    w=Ws('127.0.0.1',s.port,s.key); w.send('p1,4'); look('connected',900); g.click('#code'); look('add a phone'); g.click('#code'); w.send('{"t":"power","do":"timer","min":60}'); look('countdown'); w.send('{"t":"power","do":"cancel"}')
                    w.send(json.dumps({'t':'link','u':'https://www.imdb.com/title/tt15398776/reviews-a-very-long-address-that-does-not-fit-here-and-wraps'})); more=[s.join(n,t)[0] for n,t in (('Living room iPad with a long name',True),('居間のタブレットとキーボード',True),('Büyükannemin telefonu 👵🏻',False),('WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',False))]; [x.send('p1,12') for x in more]; look('five phones',900)
                    g.click('#devb'); look('devices'); g.evaluate("st.late=true;0"); g.click('.dev:nth-of-type(2) .dx'); look('remove one?',200); g.evaluate("document.querySelectorAll('.sure').forEach(e=>e.dispatchEvent(new Event('calm')))"); g.click('.dev:nth-of-type(1) .dr'); look('rename',200); g.keyboard.press('Escape'); g.click('#forget'); look('forget all?',200); [x.close() for x in (w,*more)]; look('devices, nobody here',900); g.keyboard.press('Escape'); look('waiting',400); g.click('#devb'); g.click('#forget'); g.click('#forget'); look('no devices',500); g.keyboard.press('Escape'); w,s.key=s.join(); w.close()
                if size[1]==585:
                    import re; at=[list(map(int,x)) for x in re.findall(r'milk = (\d+); oven = (\d+); pixel = (\d+)',open(os.path.join(HERE,'windows','themes.ps1')).read())][0]; T="([x,y])=>{const e=document.elementFromPoint(x,y).closest('button');return e&&(e.dataset.look||e.id)}"
                    g.click('#lang'); g.click('#langs [data-l=en]'); g.wait_for_timeout(300); a=g.evaluate(T,[363,451]); d=g.evaluate(T,[372,312]); g.click('#worn'); g.wait_for_timeout(300); l=[g.evaluate(T,[293,y]) for y in at]; g.keyboard.press('Escape'); c('themes.ps1 clicks the right places',(a,d,l)==('worn','devb',['milk','oven','pixel']),(a,d,l))
                for lang in LANGS:
                    g.click('#lang'); g.click(f'#langs [data-l={lang}]'); g.wait_for_timeout(200)
                    for name,o,at in FARS: g.evaluate(FAR,[o,at]); look(name,450)
                    g.reload(); g.wait_for_timeout(300)
                c(f'{size}: no page errors',not er,er); g.close()
        b.close()
    for x,w in sorted(seen.items(),key=lambda i:-len(i[1])): print(f'{len(w):3} {x}   ({"; ".join(w[:3])}{" …" if len(w)>3 else ""})')
    c.end()
if __name__=='__main__': main()
