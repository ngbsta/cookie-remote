"""Live screen: is the picture right, does it stay right when only pieces are sent, and do fingers land where they should?"""
import io
import numpy as np
from common import *
from PIL import Image
DESK='/tmp/ck-desk.bgra'
def desk():
    a=np.zeros((1080,1920,4),np.uint8); y,x=np.mgrid[0:1080,0:1920]; a[...,0]=x*255//1920; a[...,1]=y*255//1080; a[...,2]=((x//160+y//120)%2)*170+40; a[...,3]=255
    a[500:580,700:1200]=(np.random.RandomState(1).randint(0,2,(80,500,1))*255).astype(np.uint8); a[...,3]=255; open(DESK,'wb').write(a.tobytes()); return a[...,:3][...,::-1]
D=desk()
def want(x0,y0,x1,y1,w,h): return np.asarray(Image.fromarray(D[y0:y1,x0:x1]).resize((w,h),Image.BILINEAR),np.int16)
def run(pw,c,name,env,own=False):
    with Server(2710,env={'COOKIMOTE_DESK':DESK,**env}) as s:
        p=Phone(pw,s,size=dict(width=812,height=375),safe=SAFEL,scale=2)
        if own: p.c.add_init_script("window.OffscreenCanvas=undefined"); p.g.reload(); p.on()
        p.on(); p.ev("store.set('hints',9)")
        def pic(): p.ev("(()=>{$('shint').classList.remove('on');$('shint').style.transition='none'})()"); b=p.g.locator('#vbox').screenshot(); return np.asarray(Image.open(io.BytesIO(b)).convert('RGB'),np.int16)
        def cmp(): x0,w=p.ev('[Z.x,pw]'); a=pic(); a=a[4:-4,round((x0+3)*2):round((x0+w-3)*2)]; return a
        def diff(a,b): b=b[:a.shape[0],:a.shape[1]]; return float(np.abs(a-b).mean())
        full=lambda: want(0,0,1920,1080,1334,750)[4:-4,6:]
        c(f'{name}: loading first',True); p.ev("go('scr')"); p.wait(2200); a=cmp(); d=diff(a,full()); c(f'{name}: picture is right',d<3.5,d); c(f'{name}: worker',p.ev('picture.threads')==(not own) and p.ev('picture.drawn')>0,p.ev('[picture.threads,picture.drawn]')); c(f'{name}: loading text goes away',p.ev("$('smsg').hidden")==True)
        n0=p.ev('picture.drawn'); p.wait(1200); n1=p.ev('picture.drawn'); c(f'{name}: a still screen sends nothing',n1-n0<=1,(n0,n1))
        s.set(anim=1); p.wait(1500); p.wait(1000); s.set(anim=0); p.wait(900); d=diff(cmp(),full()); c(f'{name}: a picture updated in pieces stays intact',d<3.5,d); c(f'{name}: smooth',p.ev('picture.drawn')-n1>(65 if name=='GDI way' else 90),p.ev('picture.drawn')-n1)      # without a graphics card the processor sets the pace
        s.set(anim=2); p.wait(1800); m=p.ev('picture.drawn'); p.wait(1500); m=p.ev('picture.drawn')-m; s.set(anim=0); p.wait(1300); d=diff(cmp(),full()); c(f'{name}: right after film-like motion',d<3.5,d); c(f'{name}: pictures in full-screen motion',m>30,f'{m/1.5:.0f} fps')
        s.set(clear=1); t=lambda x,y:(p.ev('Z.x')+667*x,375*y); p.tap(t(.25,.5)); p.wait(80); l=s.log('touch'); c(f'{name}: a touch lands where it should',len(l)>=3 and abs(l[0][0][1]-480)<4 and abs(l[0][0][2]-540)<4 and [q[0][3] for q in l][0]=='Down' and l[-1][0][3]=='Up',l)
        s.set(clear=1); a,b=t(.3,.3),t(.7,.7); p.drag([(*a,*b)],steps=12); p.wait(80); l=s.log('touch'); c(f'{name}: sliding scrolls the PC by touch',len(l)>=12 and l[-1][0][3]=='Up' and abs(l[-1][0][1]-1344)<4 and s.get()['fingers']==[],l[-1])
        s.set(clear=1); q=t(.6,.4); p.touch('touchStart',[q]); p.touch('touchStart',[q,(q[0]+40,q[1])]); p.wait(60); p.touch('touchEnd',[]); p.wait(100); l=s.log(); c(f'{name}: two-finger tap: right click',[x for x in l if 'button' in x]==[{'button':'r','down':True},{'button':'r','down':False}] and s.get()['fingers']==[] and any('at' in x and abs(x['at'][0]-1152)<4 for x in l),l)
        s.set(clear=1); p.touch('touchStart',[t(.5,.5)]); p.wait(1900); k=s.get()['fingers']; p.touch('touchEnd',[]); p.wait(60); c(f'{name}: no finger is left held',k==[0] and s.get()['fingers']==[],k)
        # zoom
        m=t(.5,.5); p.touch('touchStart',[(m[0]-30,m[1]),(m[0]+30,m[1])]); [p.touch('touchMove',[(m[0]-30-i*5,m[1]),(m[0]+30+i*5,m[1])]) or p.wait(8) for i in range(1,13)]; p.touch('touchEnd',[]); p.wait(900); z=p.ev('Z.z'); c(f'{name}: zooms in',2.4<z<3.2,z); c(f'{name}: zoomed, that part comes on its own',p.ev('front') in 'ab',p.ev('front'))
        r=p.ev("[-Z.x/(pw*Z.z),-Z.y/(ph*Z.z),(bw-Z.x)/(pw*Z.z),(bh-Z.y)/(ph*Z.z)]"); x0,y0,x1,y1=[round(v*k) for v,k in zip(r,(1920,1080,1920,1080))]; a=pic(); w=want(x0,y0,x1,y1,1624,750); e=np.abs(a-w)[120:-20,170:-170].mean(); c(f'{name}: zoomed picture is sharp and in place',e<9.5,e)
        s.set(clear=1); p.tap((406,187)); p.wait(80); l=s.log('touch'); c(f'{name}: zoomed, a touch lands where it should',l and abs(l[0][0][1]-(x0+x1)/2)<5 and abs(l[0][0][2]-(y0+y1)/2)<5,(l[:1],(x0+x1)/2,(y0+y1)/2)); p.ev("$('zoomx').click()"); p.wait(700); c(f'{name}: one tap resets',p.ev('Z.z')==1 and p.ev('front')=='all'); d=diff(cmp(),full()); c(f'{name}: picture is right after the reset',d<3.5,d)
        # pointer mode
        p.ev("$('xmode').click()"); p.wait(100); s.set(clear=1); p.drag([(300,150,420,200)],steps=10); p.tap((300,150)); p.wait(80); l=s.log(); c(f'{name}: pointer mode works like a touchpad',len([x for x in l if 'move' in x])>5 and [x['button'] for x in l if 'button' in x]==['l','l'] and not any('touch' in x for x in l),l[:3])
        cur=s.get(); g=p.ev("(()=>{const r=curE.firstChild.getBoundingClientRect();return [r.left,r.top,+curE.style.opacity]})()"); ex=p.ev('Z.x')+cur['x']/1920*667; ey=cur['y']/1080*375; c(f'{name}: PC pointer in the right place',abs(g[0]-ex)<2.5 and abs(g[1]-ey)<2.5 and g[2]==1,(g,ex,ey)); s.set(shape=0); p.wait(300); c(f'{name}: a hidden pointer is hidden',p.ev("+curE.style.opacity")==0); s.set(shape=2); p.wait(300); c(f'{name}: pointer shape changes',p.ev("Object.keys(shapes).length")==2 and p.ev("+curE.style.opacity")==1)
        s.set(clear=1); p.drag([(300,150,300,220),(360,150,360,220)],steps=10); p.wait(60); c(f'{name}: two fingers in pointer mode: wheel',len(s.log('wheel'))>4); p.ev("$('xmode').click()")
        # no touch on this PC: clicks instead
        s.set(touch_error=1); p.ev("lost()"); p.g.wait_for_selector('#app.on'); p.wait(900); s.set(clear=1); p.tap(t(.25,.5)); p.wait(80); l=s.log(); c(f'{name}: clicks where touch is missing',any('at' in x and abs(x['at'][0]-480)<4 for x in l) and s.log('button')==['l','l'],l); s.set(touch_error=0); p.ev("lost()"); p.g.wait_for_selector('#app.on'); p.wait(900); d=diff(cmp(),full()); c(f'{name}: picture returns after reconnecting',d<3.5,d)
        # trouble
        s.set(anim=3); p.wait(1500); c(f'{name}: says so when capture fails',p.ev("$('smsgt').textContent")=='Can\'t capture the screen' and not p.ev("$('smsg').hidden")); c(f'{name}: no text on top of an old picture',p.ev("getComputedStyle(plane).visibility")=='hidden'); s.set(anim=0); p.wait(1800); c(f'{name}: recovers on its own',p.ev("$('smsg').hidden")==True and diff(cmp(),full())<3.5)
        s.set(mons=[[0,0,1920,1080,'TV'],[1920,0,1920,1080,'Desk']]); p.ev("lost()"); p.g.wait_for_selector('#app.on'); p.ev("S.mon=1;save();on.setting('mon')"); p.wait(900); s.set(clear=1); p.tap(t(.5,.5)); p.wait(80); l=s.log('touch'); c(f'{name}: second monitor',l and abs(l[0][0][1]-2880)<4,l[:1]); p.ev("S.mon=0;save();on.setting('mon')"); p.wait(500)
        c(f'{name}: PC window knows it is watched',Pc(s)['phones'][0]['live']==True); st=p.ev("(()=>{const f=$('film');return [!f.paused,f.muted,f.loop,f.hasAttribute('playsinline'),getComputedStyle(f).display,f.duration>30,f.webkitAudioDecodedByteCount]})()"); c(f'{name}: the film that keeps it awake plays',st[:4]==[True,False,False,True] and st[4]!='none' and st[5],st)
        still=lambda t: p.ev("t=>($('fps').textContent=t,['xout','xkb','xmode','xmore','xset'].map(i=>Math.round($(i).getBoundingClientRect().y*10)))",t); c('sideways the buttons stay where they are when the picture stands still',still('')==still('24 fps'),(still(''),still('24 fps')))
        # beside the notch: big buttons and the volume, and a readable strip while typing sideways
        g=p.ev("[Z.x,pw,...['xesc','xvol','xplay','xout'].map(k=>{const r=$(k).getBoundingClientRect();return [r.left,r.top,r.right,r.bottom].map(Math.round)})]"); c(f'{name}: room is made next to the notch',g[0]>90 and g[3][0]>=38 and g[3][2]<=g[0] and g[3][2]-g[3][0]>=44 and g[5][0]>=g[0]+g[1]-1,g)
        s.set(vol=[40,False,'TV'],clear=1); p.wait(1100); x,y=p.mid('#xvol'); h=p.ev("$('xvol').clientHeight"); p.drag([(x,y,x,y-h*.32)],steps=12); p.wait(150); v=s.get()['vol'][0]; p.wait(500); s.set(clear=1); p.tap((x,y-h*.4)); p.wait(80); up=s.log('keys'); s.set(clear=1); p.tap((x,y+h*.4)); p.wait(80); dn=s.log('keys'); s.set(clear=1); p.tap((x,y)); p.wait(250); c(f'{name}: vertical volume bar',60<=v<=86 and up==[[175,-175]] and dn==[[174,-174]] and s.get()['vol'][1]==True,(v,up,dn,s.get()['vol'])); s.set(vol=[40,False,'TV'])
        from pictures import keyboard
        p.tap(t(.7,.8)); p.wait(200); p.ev("openType()"); keyboard(p,209); p.wait(700); q=p.ev("[bw/(pw*Z.z),(bw/2-Z.x)/(pw*Z.z),(bh/2-Z.y)/(ph*Z.z),front]"); a=pic(); p.ev("closeType()"); keyboard(p,0); p.wait(700); c(f'{name}: line stays readable when typing sideways',q[0]>.97 and abs(q[2]-.8)<.1 and q[3] in 'ab' and a.mean()>30,q); c(f'{name}: old view after typing',p.ev('Z.z')==1 and p.ev('front')=='all' and diff(cmp(),full())<3.5,p.ev('[Z.z,front]'))
        p.ev("$('xout').click()"); p.wait(500); c(f'{name}: stops when left',p.ev("$('film').paused") and p.ev('S.view')=='pad' and Pc(s)['phones'][0]['live']==False); s.set(clear=1); p.tap((200,200)); c(f'{name}: touchpad works after leaving',s.log('button')==['l','l']); c(f'{name}: no page errors',all('net::' in e or 'WebSocket' in e for e in p.errors),p.errors); p.close()
def Pc(s):
    from client import Ws
    w=Ws('127.0.0.1',s.port,auth=False,path='/pcws?t='+s.info['pc']); j=w.json(); w.close(); return j
if __name__=='__main__':
    c=Check()
    with sync_playwright() as pw: run(pw,c,'GPU way',{}); run(pw,c,'GDI way',{'COOKIMOTE_CAP':'look'}); run(pw,c,'no worker',{},own=True)
    c.end()
