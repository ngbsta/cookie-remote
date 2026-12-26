"""The window on the PC: every state in all languages (or those given: de fr), also where it does not get its full size (a TV at 200%). Reads the QR code back."""
from common import *
from client import Ws
import sys
JS=open(os.path.join(HERE,'audit.js')).read(); ALL=sorted(f[:-5] for f in os.listdir(os.path.join(ROOT,'web','lang'))); LANGS=[a for a in sys.argv[1:] if a in ALL] or ALL; OUT=next((a for a in sys.argv[1:] if a not in ALL),None)
# What the window asks and says about the way over the internet and about networks, as the PC would tell of it. test_remote.py goes through the real thing.
FAR='''([o])=>{ws.onmessage=null;const D=(name,tablet)=>({id:name,name,tablet,on:false,seen:Date.now()-36e5});
st.devices=[D('Living room iPad with a long name',true),D('居間のタブレットとキーボード',true),D('Büyükannemin telefonu 👵🏻',false)].slice(0,o.n);st.phones=o.here?[{id:'x',name:'Living room iPad with a long name',ms:4,road:'home'},{id:'y',name:'iPhone',ms:12,road:'near'}]:[];st.paired=o.n>0;st.net=o.net||'ok';st.local=!!o.local;if(o.blank)st.qr=null;
st.remote={up:true,soon:false,old:false,ask:null,...o.remote};render();return true}'''
FARS=[('the first moment',dict(n=0,blank=1,remote=dict(up=False,soon=True))),('the first phone',dict(n=0)),('a new one',dict(n=2)),('no internet',dict(n=2,local=1,remote=dict(up=False))),('no internet, nobody yet',dict(n=0,local=1,remote=dict(up=False))),
  ('a phone asks',dict(n=2,remote=dict(ask=dict(name='Büyükannemin yeni telefonu 👵🏻',tablet=False,n='4829')))),('a removed phone asks for access again',dict(n=2,remote=dict(ask=dict(name='Büyükannemin yeni telefonu 👵🏻',tablet=False,n='4829',back=True)))),('one with a long name asks for access again',dict(n=2,remote=dict(ask=dict(name='WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',tablet=True,n='8888',back=True)))),('not safe any more',dict(n=2,local=1,remote=dict(up=False,old=True))),('not safe any more, and somebody is here',dict(n=2,local=1,here=1,remote=dict(up=False,old=True))),('is this network yours?',dict(n=2,net='ask')),('it is not',dict(n=2,net='no'))]
# Files for a phone: the button for them, the drawer behind their row, and the question which device gets them.
FILES='''([o,qr])=>{ws.onmessage=null;showFiles(false);st.qr=qr;const L='Living room iPad with a long name',T='居間のタブレットとキーボード',P='Projektunterlagen_final_v7_wirklich_final_(2)_überarbeitet.docx',D=(name,tablet,on)=>({id:name,name,tablet,on,seen:Date.now()-36e5});
st.net='ok';st.wall='ok';st.power=null;st.local=null;st.host='cookimote.local';st.remote={up:true,soon:false,old:false,ask:null};st.phones=o.here?[{id:'x',name:L,ms:4,road:'home'}]:[];st.paired=true;st.row=!!o.row;st.tip=o.tip||'shift';
st.sends=o.all?[['go',.463,1],['wait',0,1],['wait',0,0],['come',0,1],['there',1,1],['left',0,0],['gone',0,1],['changed',.2,1],['cloud',0,1]].slice(...o.all).map(([s,p,on],i)=>({id:'s'+i,to:i%3?L:T,tablet:true,on:!!on,n:i%2?1:12,name:P,size:4e6,s,p})):[];
st.ask=o.ask?{n:o.ask[0],name:P,to:[D(L,true,o.ask[2]),D(T,true,o.ask[2]),D('Büyükannemin telefonu 👵🏻',false,o.ask[2])].slice(0,o.ask[1])}:null;render();if(o.open)showFiles(true);$('dropz').hidden=!o.drop;return true}'''
FILE=[('a file can go',dict(here=1)),('files, none yet',dict(open=1,here=1)),('files on their way',dict(open=1,here=1,row=1,tip='click',all=[0,5])),('files that did not go',dict(open=1,row=1,all=[4,9])),('which device?',dict(here=1,ask=[1,2,True])),('which device, nobody is here',dict(ask=[12,3,False])),('nobody to send it to',dict(ask=[1,0,False])),('drop it here',dict(here=1,drop=1))]
def main():
    c=Check(); seen={}
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-proxy-server'])
        for size in ((720,585),(720,540),(720,470),(660,440)):
            with Server(2780) as s:
                g=b.new_page(viewport=dict(width=size[0],height=size[1]),device_scale_factor=2); er=[]; g.on('pageerror',lambda e:er.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(300)
                def look(name,ms=700,top=''):
                    g.wait_for_timeout(ms); g.evaluate(JS); r=[x for x in g.evaluate('audit(null)') if not top or top[:26] not in x]; c.ok+=not r; c.bad+=bool(r)
                    for x in r: seen.setdefault(x,[]).append(f'{size[0]}×{size[1]} {lang} {name}')
                    if OUT: g.screenshot(path=f'{OUT}/pc-{size[1]}-{lang}-{name}.png')
                for lang in LANGS:
                    g.click('#lang'); look('languages',150); g.click(f'#langs [data-l={lang}]'); look('first'); g.click('#worn'); look('themes',150); g.keyboard.press('Escape')
                    if lang==LANGS[0] and size[1]>550:
                        import cv2; g.locator('#qr').screenshot(path='/tmp/qr.png'); d=cv2.QRCodeDetector().detectAndDecode(cv2.imread('/tmp/qr.png'))[0]; c('QR code reads correctly',d==s.info['link'],(d,s.info['link'])); c('QR carries a ticket behind the #, no key','/#t=' in d and s.key.split('.')[1] not in d)
                    g.click('#code'); look('code'); c('code has six digits',len(g.inner_text('#dig').replace(' ',''))==6) if size[1]>500 else 0; g.click('#code'); s.set(wall='blocked'); look('firewall',1200); s.set(wall='ok')
                    w=Ws('127.0.0.1',s.port,s.key); w.send('p1,4'); look('connected',900); g.click('#code'); look('add a phone'); g.click('#typed'); look('digits, while somebody is here'); g.click('#code'); g.click('#code'); w.send('{"t":"power","do":"timer","min":60}'); look('countdown'); w.send('{"t":"power","do":"cancel"}')
                    w.send(json.dumps({'t':'link','u':'https://www.imdb.com/title/tt15398776/reviews-a-very-long-address-that-does-not-fit-here-and-wraps'})); more=[s.join(n,t)[0] for n,t in (('Living room iPad with a long name',True),('居間のタブレットとキーボード',True),('Büyükannemin telefonu 👵🏻',False),('WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',False))]; [x.send('p1,12') for x in more]; look('five phones',900)
                    g.click('#devb'); look('devices'); g.evaluate("st.late=true;0"); g.click('.dev:nth-of-type(2) .dx'); look('remove one?',200); g.evaluate("document.querySelectorAll('.sure').forEach(e=>e.dispatchEvent(new Event('calm')))"); g.click('.dev:nth-of-type(1) .dr'); look('rename',200); g.keyboard.press('Escape'); g.click('#forget'); look('forget all?',200); [x.close() for x in (w,*more)]; look('devices, nobody here',900); g.keyboard.press('Escape'); look('waiting',400); g.click('#devb'); g.click('#forget'); g.click('#forget'); look('no devices',500); g.keyboard.press('Escape'); w,s.key=s.join(); w.close()
                if size[1]==585:
                    import re; at=[list(map(int,x)) for x in re.findall(r'milk = (\d+); oven = (\d+); pixel = (\d+); plain = (\d+)',open(os.path.join(HERE,'windows','themes.ps1')).read())][0]; T="([x,y])=>{const e=document.elementFromPoint(x,y).closest('button');return e&&(e.dataset.look||e.id)}"
                    g.click('#lang'); g.click('#langs [data-l=en]'); g.wait_for_timeout(300); r=[]
                    for n in THEMES:      # it clicks in every one of them
                        s.wear(n); g.wait_for_timeout(900); a=g.evaluate(T,[363,428]); d=g.evaluate(T,[372,312]); g.click('#worn'); g.wait_for_timeout(300); r.append((a,d,[g.evaluate(T,[293,y]) for y in at])); g.keyboard.press('Escape')
                    s.wear('milk'); g.wait_for_timeout(500); c('themes.ps1 clicks the right places, in every theme',r==[('worn','devb',THEMES)]*len(THEMES),r)
                for lang in LANGS:
                    g.click('#lang'); g.click(f'#langs [data-l={lang}]'); g.wait_for_timeout(200)
                    for name,o in FARS: g.evaluate(FAR,[o]); look(name,450)
                    for name,o in FILE: g.evaluate(FILES,[o,s.state['qr']]); look(name,450,o.get('drop') and g.inner_text('#dropz b'))
                    g.reload(); g.wait_for_timeout(300)
                c(f'{size}: no page errors',not er,er); g.close()
        b.close()
    for x,w in sorted(seen.items(),key=lambda i:-len(i[1])): print(f'{len(w):3} {x}   ({"; ".join(w[:3])}{" …" if len(w)>3 else ""})')
    c.end()
if __name__=='__main__': main()
