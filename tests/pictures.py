"""A picture of every screen, in both orientations and languages: python3 pictures.py <folder> [tr|en|de…] [upright|sideways|pc] [milk|oven|pixel]"""
import sys
from common import *
from client import Ws
from PIL import Image, ImageDraw
C='/tmp/cover.jpg'; Q='/tmp/ck-sq.png'; D='/tmp/desk.bgra'
WIDE=dict(width=812,height=375)
def song(en): 
    N=dict(src='chrome',list=[['chrome','Chrome']],app='Chrome',title='Midnight on the Orient',by='Netflix',album='',play=True,pos=2472000,dur=7421000,rate=1.0,seek=True,next=True,prev=True,rates=True,mix=None,loop=None,art=C)
    M=dict(N,src='sp',list=[['sp','Spotify'],['chrome','Chrome']],app='Spotify',title='Slow Boat to the Harbour (Acoustic, 2024 Mix)' if en else 'Slow Boat to the Harbour (Acoustic, 2024 Mix)',by='Shoreline Cinema',album='Night Train',pos=63000,dur=214000,mix=True,loop=1,art=Q,rates=False)
    return N,M
KBD="""(h,o)=>{const v=window.visualViewport;window.__kb=h;if(!v.__m){v.__m=1;for(const[k,f]of[['height',()=>innerHeight-window.__kb],['offsetTop',()=>0]])Object.defineProperty(v,k,{get:f,configurable:true})}v.dispatchEvent(new Event('resize'));
let e=document.getElementById('__k');if(!e){e=document.createElement('div');e.id='__k';document.body.appendChild(e)}e.style.cssText='position:fixed;left:0;right:0;bottom:0;height:'+h+'px;background:#1d1f25;z-index:99;display:'+(h?'grid':'none')+';place-items:center;color:#8a8d96;font:15px system-ui';e.textContent='keyboard'}"""
def keyboard(p,h): p.ev(f"({KBD})({h})"); p.wait(260)
def phone(pw,s,out,lang,wide):
    en=lang=='en'; N,M=song(en); size,safe=(WIDE,SAFEL) if wide else (MINI,SAFE); kb=209 if wide else 336; p=Phone(pw,s,size=size,safe=safe,scale=2,lang=lang,url=s.base+'/'); n=[0]
    pre=f"{lang}-{'sideways' if wide else 'upright'}-"
    def shot(name,ms=300): p.wait(ms); n[0]+=1; p.shot(f'{out}/{pre}{n[0]:02d} {name}.png')
    shot('pairing',500); p.close(); p=Phone(pw,s,size=size,safe=safe,scale=2,lang=lang).on(); s.set(now=None,vol=[40,False,'Samsung TV (NVIDIA High Definition Audio)'])
    shot('touchpad'); x,y=(size['width']*.33,size['height']*.4); p.touch('touchStart',[(x,y)]); p.wait(700); shot('press and hold',10); p.touch('touchMove',[(x+40,y+30)]); p.touch('touchEnd',[]); p.wait(200)
    p.tap((x,y)); shot('tap',60); p.wait(500); p.tap('.mod'); shot('ctrl held',60); p.tap('.mod')
    p.ev("openType()"); keyboard(p,kb); shot('typing'); p.ev("(()=>{const e=document.activeElement;e.value+='"+("The film starts at nine" if en else "The film starts at nine")+"';e.dispatchEvent(new InputEvent('input',{bubbles:true}))})()"); shot('typing filled'); p.ev("closeType()"); keyboard(p,0)
    p.ev("go('play')"); shot('player empty'); s.set(now=N); shot('player film',1300); a=p.mid('#seek'); p.touch('touchStart',[a]); p.touch('touchMove',[(a[0]+50,a[1])]); shot('seeking',200); p.touch('touchCancel',[]); s.set(now=M); shot('player song',1300); p.ev("$('srcb').click()"); shot('choosing a source',450); p.ev('closeSheet()'); p.wait(350); s.set(now=dict(M,art='',play=False)); shot('player no cover',1200); s.set(vol=[40,True,'Speakers (Realtek Audio)']); shot('muted',900); s.set(vol=[40,False,'Samsung TV (NVIDIA High Definition Audio)'],now=N)
    p.ev("go('more')"); shot('shortcuts'); p.ev("$('more').scrollTop=9999"); shot('shortcuts bottom'); p.ev("$('more').scrollTop=0"); p.ev("editing=true;showFavs()"); shot('editing favourites'); p.ev("editFav(1)"); shot('favourite',450); p.ev('closeSheet();editing=false;showFavs()'); p.wait(300)
    p.ev("ups=[{n:'IMG 2041.jpg',s:'ok',p:1},{n:'"+("Lease agreement 2026 signed copy final.pdf" if en else "Lease agreement 2026 signed copy final.pdf")+"',s:'go',p:.62},{n:'IMG 2042.jpg',s:'wait',p:0},{n:'video.mov',s:'bad',why:'upBad',p:0}];drawUps();$('more').scrollTop="+('60' if wide else '180')); shot('sending'); p.ev("ups=[];drawUps();$('more').scrollTop=0"); p.ev("go('pad')")
    p.ev('settings()'); shot('settings',450); p.ev("$('sheetb').scrollTop=9999"); shot('settings bottom'); p.ev('closeSheet()'); p.wait(350); p.ev('powerSheet()'); shot('power',450); a=p.mid('.eat[data-do=off]'); p.touch('touchStart',[a]); shot('hold to shut down',680); p.touch('touchEnd',[]); w=Ws('127.0.0.1',s.port,s.key); w.send('{"t":"power","do":"timer","min":60}'); shot('timer',700); p.ev('closeSheet()'); shot('timer on top',400); w.send('{"t":"power","do":"cancel"}'); w.close(); p.wait(200)
    p.ev(f"toast({json.dumps('YouTube: Opened on the PC' if en else 'YouTube: Opened on the PC')})"); shot('toast',250); p.ev("toast(t('openNo'),true)"); shot('error toast',250); p.wait(3800)
    p.ev("store.set('hints',9);go('scr')"); shot('screen loading',60); shot('screen',1500); p.ev("hint('hTouch')"); shot('screen hint',400); p.ev("$('xmore').click()"); shot('shortcuts on screen',500); p.ev('closeSheet()'); p.wait(400)
    q=p.ev("(()=>{const r=plane.getBoundingClientRect();return [r.left+r.width*.36,r.top+r.height*.4]})()"); p.touch('touchStart',[(q[0]-20,q[1]),(q[0]+20,q[1])])
    for k in range(1,14): p.touch('touchMove',[(q[0]-20-k*4,q[1]),(q[0]+20+k*4,q[1])]); p.wait(12)
    p.touch('touchEnd',[]); shot('screen zoomed',1300); p.ev("unzoom()"); p.ev("openType()"); keyboard(p,kb); shot('typing on screen',500); p.ev("closeType()"); keyboard(p,0); p.ev("ask({t:'view',on:false})"); p.wait(200); p.ev("on.noscreen()"); shot('no screen',300); p.ev("go('pad')")
    s.p.send_signal(19); shot('reconnecting',6900); shot('no connection',9000); p.ev("why='sleep';state('off',why)"); shot('pc asleep',200); p.ev("why='shut';state('off',why)"); shot('pc shut down',200); p.ev("clearTimeout(again);drop();blocked(30)"); shot('too many tries',200); p.ev("clearInterval(bl);why='';state('pair','key')"); shot('key changed',200); s.p.send_signal(18); e=[x for x in p.errors if 'net::' not in x and 'WebSocket' not in x]; print(pre,n[0],'screens',e); p.close()
    p=Phone(pw,s,size=size,safe=dict(top=0,left=50 if wide else 0,bottom=0,right=50 if wide else 0),scale=2,lang=lang,standalone=False).on(); p.ev("settled='ip';addHint()"); shot('add to home screen',2300); p.close()
def pc(pw,s,out,lang):
    en=lang=='en'; b=pw.chromium.launch(args=['--no-proxy-server']); g=b.new_page(viewport={'width':720,'height':585},device_scale_factor=2); er=[]; g.on('pageerror',lambda e:er.append(str(e))); n=[0]
    def shot(name,ms=400): g.wait_for_timeout(ms); n[0]+=1; g.screenshot(path=f'{out}/{lang}-pc-{n[0]:02d} {name}.png')
    g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(400); g.click('#lang'); g.click(f'#langs [data-l={lang}]'); shot('first start',700); g.click('#code'); shot('code'); g.click('#code'); s.set(wall='blocked'); shot('firewall',1500); s.set(wall='ok')
    w=Ws('127.0.0.1',s.port,s.key,name='iPhone'); w.send('p1,4'); g.click('#auto'); shot('connected',1200); g.click('#code'); shot('add a phone',900); g.click('#code'); w.send('{"t":"power","do":"timer","min":60}'); shot('timer',900); w.send('{"t":"power","do":"cancel"}'); w2=Ws('127.0.0.1',s.port,s.key,name='iPad'); w2.send('p1,12'); shot('two phones',1200); w.close(); w2.close(); shot('waiting',1500); g.click('#forget'); shot('are you sure',300); print(lang,'pc',n[0],er); b.close()
def sheet(out,pre,cols,w,to):
    fs=sorted(f for f in os.listdir(out) if f.startswith(pre)); ims=[Image.open(os.path.join(out,f)).convert('RGB') for f in fs]; h=ims[0].height*w//ims[0].width; r=-(-len(ims)//cols); o=Image.new('RGB',(cols*(w+14)+14,r*(h+34)+14),'#6d7076'); d=ImageDraw.Draw(o)
    for i,(f,im) in enumerate(zip(fs,ims)): x,y=14+(i%cols)*(w+14),14+(i//cols)*(h+34); o.paste(im.resize((w,h),Image.LANCZOS),(x,y+18)); d.text((x,y+3),f[len(pre):-4],fill='#fff')
    o.save(to); return o.size
if __name__=='__main__':
    out=sys.argv[1]; ALL=[f[:-5] for f in os.listdir(os.path.join(ROOT,'web','lang'))]; langs=[a for a in sys.argv[2:] if a in ALL] or ['tr','en']; kinds=[a for a in sys.argv[2:] if a in('upright','sideways','pc')] or ['upright','sideways','pc']; skin=([a for a in sys.argv[2:] if a in('milk','oven','pixel')] or ['milk'])[0]; os.makedirs(out,exist_ok=True); Image.open(C).crop((180,0,540,360)).save(Q)
    with sync_playwright() as pw:
        for l in langs:
            for k in kinds:
                with Server(2740,env={'COOKIMOTE_DESK':D} if os.path.exists(D) else {}) as s: s.wear(skin); pc(pw,s,out,l) if k=='pc' else phone(pw,s,out,l,k=='sideways')
