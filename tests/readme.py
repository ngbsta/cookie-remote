"""Makes the pictures of the README from the program as it is now: python3 readme.py. Film, desktop and names in them are made up."""
import re
from common import *
from client import Ws
from scenes import make
from PIL import Image, ImageDraw
OUT=os.path.join(ROOT,'docs'); T=tempfile.mkdtemp()
FILM=dict(src='c',list=[['c','Chrome']],app='Chrome',title='Beyond the Far Hills',by='Short film',album='',play=True,pos=3302000,dur=5419000,rate=1.0,seek=True,next=True,prev=True,rates=True,mix=None,loop=None,subs={'off':True},full=True,art='')
def round_(f,w,r=46):
    """The corners of a phone. Drawn large and made small, so that they are smooth."""
    i=Image.open(f).convert('RGB'); m=Image.new('L',i.size,0); k=i.size[0]/w; ImageDraw.Draw(m).rounded_rectangle((0,0,i.size[0]-1,i.size[1]-1),r*k,fill=255); i.putalpha(m); return i
def save(i,name,w): i=i.resize((w,round(i.height*w/i.width)),Image.LANCZOS); i.save(f'{OUT}/{name}.png'); print(name,i.size,os.path.getsize(f'{OUT}/{name}.png')//1024,'KB')
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
    F,_,D=make(b,T); FILM['art']=F
    with Server(2820,env={'COOKIMOTE_DESK':D}) as s:
        s.set(vol=[45,False,'Living room TV'],now=FILM,wins=[[11,'Chrome','Beyond the Far Hills - Google Chrome',''],[12,'Notepad','Weekend trip - Notepad','']])
        def phone(size=MINI,safe=SAFE,scale=4): p=Phone(pw,s,size=size,safe=safe,scale=scale,browser=b).on(); p.ev("store.set('add',1);store.set('hints',9);0"); p.wait(2500); p.ev('closeSheet()'); p.wait(500); return p
        def shot(p,name,wait=900,w=560,r=46): p.wait(wait); p.g.screenshot(path=f'{T}/{name}.png'); i=round_(f'{T}/{name}.png',p.g.viewport_size['width'],r); save(i,name,w) if w else None; return i
        p=phone(); p.ev("go('pad')"); shot(p,'touchpad'); p.ev("go('play')"); shot(p,'player',1600); p.ev("go('more')"); shot(p,'shortcuts'); p.ev('wMin=95;powerSheet()'); shot(p,'timer')
        l=[]; p.ev("closeSheet();go('play')")
        for n in ('milk','oven','pixel','plain'): s.wear(n); l.append(shot(p,'t-'+n,2600,0))
        gap=40; o=Image.new('RGBA',(sum(i.width for i in l)+gap*(len(l)-1)*4,l[0].height),(0,0,0,0)); x=0
        for i in l: o.paste(i,(x,0)); x+=i.width+gap*4
        save(o,'themes',1600); s.wear('milk'); p.close()
        p=phone(dict(width=812,height=375),SAFEL); p.ev("go('scr')"); shot(p,'screen',2600,1400,40); p.close()
        p=phone(dict(width=1194,height=834),dict(top=24,bottom=20,left=0,right=0),2); p.ev("go('play')"); shot(p,'tablet',1600,1400,24); p.close()
        # a photo that knocks, for the picture about files
        p=phone(); p.g.route(re.compile(r'/thumb\?'),lambda r:r.fulfill(path=F)); photo=os.path.join(T,'IMG_2041.jpg'); open(photo,'wb').write(bytes(3_400_000)); s.get('/test/send?j='+urllib.parse.quote(json.dumps([photo]))); p.until("noteE.classList.contains('open')"); knock=shot(p,'knock',900,0); p.close(); s.stop()
    with Server(2821,env={'COOKIMOTE_DESK':D}) as s:
        w=[Ws('127.0.0.1',s.port,s.key,name='iPhone'),s.join('iPad',True)[0]]; [x.send('p1,4') for x in w]; g=b.new_page(viewport=dict(width=720,height=585),device_scale_factor=3); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(1500); [x.send('p2,4') for x in w]; g.wait_for_timeout(2300); g.screenshot(path=T+'/window.png'); save(round_(T+'/window.png',720,10),'window',1080)
        g.evaluate("(()=>{ws.onmessage=null;const f=(id,name,n,s,p,on=true)=>({id,to:id==='b'?'iPad':'iPhone',on,n,name,s,p});st.row=true;st.tip='shift';st.sends=[f('a','IMG_2041.jpg',1,'wait',0),f('b','Beyond the Far Hills.mkv',1,'go',.42),f('c','Tickets.pdf',1,'there',1)];render();showFiles(true);document.activeElement.blur()})()"); g.wait_for_timeout(700); g.screenshot(path=T+'/sent.png')
        w,k=round_(T+'/sent.png',720,10),knock; h=1500; k=k.resize((round(k.width*h/k.height),h),Image.LANCZOS); w=w.resize((1400,round(w.height*1400/w.width)),Image.LANCZOS); o=Image.new('RGBA',(k.width+90+w.width,h),(0,0,0,0)); o.paste(k,(0,0)); o.paste(w,(k.width+90,(h-w.height)//2)); save(o,'files',1400); g.close()
    b.close()
