"""Makes the pictures of the README from the program as it is now: python3 readme.py. Film, desktop and names in them are made up."""
from common import *
from client import Ws
from PIL import Image, ImageDraw
OUT=os.path.join(ROOT,'docs'); T=tempfile.mkdtemp()
# A film that does not exist, and a desktop with a list on it.
HILLS='''<svg viewBox="0 0 1280 720" preserveAspectRatio="xMidYMid slice" width="100%" height="100%" style="display:block"><defs><linearGradient id="s" x1="0" y1="0" x2=".25" y2="1"><stop offset="0" stop-color="#e0713c"/><stop offset=".55" stop-color="#c98a4a"/><stop offset="1" stop-color="#7a4a6e"/></linearGradient></defs>
<rect width="1280" height="720" fill="url(#s)"/><circle cx="900" cy="300" r="140" fill="#ffd796"/><path d="M0 460C180 520 300 500 460 440S760 360 960 470 1200 470 1280 430V720H0Z" fill="#3f3247"/><path d="M0 640C240 520 420 500 640 590S1040 640 1280 560V720H0Z" fill="#2a2132"/></svg>'''
DESK='''<body style="margin:0;font-family:system-ui,'DejaVu Sans',sans-serif"><svg viewBox="0 0 1920 1080" width="1920" height="1080" style="position:absolute"><defs><linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#223a4a"/><stop offset="1" stop-color="#8a8a72"/></linearGradient></defs><rect width="1920" height="1080" fill="url(#n)"/>
<circle cx="1490" cy="420" r="92" fill="#f0d6a0"/><path d="M0 640C300 560 520 700 900 620S1500 520 1920 640V1080H0Z" fill="#3f6058"/><path d="M0 800C360 700 700 860 1100 760S1640 700 1920 790V1080H0Z" fill="#2c4a48"/><rect y="1030" width="1920" height="50" fill="#16222b"/><g>%s</g></svg>
<div style="position:absolute;left:250px;top:130px;width:1130px;height:730px;background:#fbfbf8;border-radius:12px;box-shadow:0 24px 70px #0007;color:#1d2326"><div style="height:46px;background:#e9ebe8;border-radius:12px 12px 0 0;font-size:19px;line-height:46px;padding-left:24px;color:#5a6266">Weekend trip</div><div style="padding:36px 68px;font-size:26px;line-height:1.62"><div style="font-size:50px;font-weight:700;line-height:1.3">Weekend trip</div>Leave on Friday after work, back on Sunday evening.<br><br><b>Friday</b><br>Train at 17:40, dinner near the station<br><br><b>Saturday</b><br>Walk up to the lookout, picnic at the top<br>Film night at the cabin<br><br><b>To pack</b><br>Rain jacket, charger, playing cards</div></div>'''%''.join(f'<rect x="{900+i*42}" y="1042" width="28" height="28" rx="7" fill="{c}"/>' for i,c in enumerate(('#8fc08a','#e0b060','#7fb0c0','#d98a8a')))
FILM=dict(src='c',list=[['c','Chrome']],app='Chrome',title='Beyond the Far Hills',by='Short film',album='',play=True,pos=3302000,dur=5419000,rate=1.0,seek=True,next=True,prev=True,rates=True,mix=None,loop=None,subs={'off':True},full=True,art=T+'/film.png')
def round_(f,w,r=46):
    """The corners of a phone. Drawn large and made small, so that they are smooth."""
    i=Image.open(f).convert('RGB'); m=Image.new('L',i.size,0); k=i.size[0]/w; ImageDraw.Draw(m).rounded_rectangle((0,0,i.size[0]-1,i.size[1]-1),r*k,fill=255); i.putalpha(m); return i
def save(i,name,w): i=i.resize((w,round(i.height*w/i.width)),Image.LANCZOS); i.save(f'{OUT}/{name}.png'); print(name,i.size,os.path.getsize(f'{OUT}/{name}.png')//1024,'KB')
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
    g=b.new_page(viewport=dict(width=1280,height=720)); g.set_content('<body style="margin:0">'+HILLS); g.screenshot(path=T+'/film.png'); g.set_viewport_size(dict(width=1920,height=1080)); g.set_content(DESK); g.screenshot(path=T+'/desk.png'); g.close(); r,gr,bl,a=Image.open(T+'/desk.png').convert('RGBA').split(); open(T+'/desk.bgra','wb').write(Image.merge('RGBA',(bl,gr,r,a)).tobytes())
    with Server(2820,env={'COOKIMOTE_DESK':T+'/desk.bgra'}) as s:
        s.set(vol=[45,False,'Living room TV'],now=FILM,wins=[[11,'Chrome','Beyond the Far Hills - Google Chrome',''],[12,'Notepad','Weekend trip - Notepad','']])
        def phone(size=MINI,safe=SAFE,scale=4): p=Phone(pw,s,size=size,safe=safe,scale=scale,browser=b).on(); p.ev("store.set('add',1);store.set('hints',9);0"); p.wait(2500); p.ev('closeSheet()'); p.wait(500); return p
        def shot(p,name,wait=900,w=560,r=46): p.wait(wait); p.g.screenshot(path=f'{T}/{name}.png'); i=round_(f'{T}/{name}.png',p.g.viewport_size['width'],r); save(i,name,w) if w else None; return i
        p=phone(); p.ev("go('pad')"); shot(p,'touchpad'); p.ev("go('play')"); shot(p,'player',1600); p.ev("go('more')"); shot(p,'shortcuts'); p.ev('wMin=95;powerSheet()'); shot(p,'timer')
        l=[]; p.ev("closeSheet();go('play')")
        for n in ('milk','oven','pixel'): s.wear(n); l.append(shot(p,'t-'+n,2600,0))
        gap=40; o=Image.new('RGBA',(sum(i.width for i in l)+gap*2*4,l[0].height),(0,0,0,0)); x=0
        for i in l: o.paste(i,(x,0)); x+=i.width+gap*4
        save(o,'themes',1400); s.wear('milk'); p.close()
        p=phone(dict(width=812,height=375),SAFEL); p.ev("go('scr')"); shot(p,'screen',2600,1400,40); p.close()
        p=phone(dict(width=1194,height=834),dict(top=24,bottom=20,left=0,right=0),2); p.ev("go('play')"); shot(p,'tablet',1600,1400,24); p.close(); s.stop()
    with Server(2821,env={'COOKIMOTE_DESK':T+'/desk.bgra'}) as s:
        w=[Ws('127.0.0.1',s.port,s.key,name='iPhone'),s.join('iPad',True)[0]]; [x.send('p1,4') for x in w]; g=b.new_page(viewport=dict(width=720,height=585),device_scale_factor=3); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(1500); [x.send('p2,4') for x in w]; g.wait_for_timeout(2300); g.screenshot(path=T+'/window.png'); save(round_(T+'/window.png',720,10),'window',1080); g.close()
    b.close()
