"""What can go wrong while everything runs: monitors that come and go, a network that falls silent, a full disk, a PC that sleeps, weeks without a restart."""
import io, re, socket, threading
import numpy as np
from common import *
from client import Ws, join
from PIL import Image
BASE="way.src('/x').then(u=>u.split('/x')[0])"      # where the page finds the PC right now, if not where it came from
from test_player import C as COVER
VER=re.search(r'^version = "(.*)"',open(ROOT+'/Cargo.toml').read(),re.M)[1]
c=Check()
class Wire:
    """Stands between phone and PC like the Wi-Fi. While it is cut nothing gets through, and neither end is told."""
    def __init__(s,port,to):
        s.to=to; s.cut=False; s.l=socket.socket(); s.l.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.l.bind(('127.0.0.1',port)); s.l.listen(50); threading.Thread(target=s.run,daemon=True).start()
    def run(s):
        while True:
            a,_=s.l.accept()
            if s.cut: threading.Thread(target=s.lost,args=(a,),daemon=True).start(); continue
            b=socket.create_connection(('127.0.0.1',s.to)); st={'broken':False}
            for x,y in ((a,b),(b,a)): threading.Thread(target=s.pipe,args=(x,y,st),daemon=True).start()
    def lost(s,a): time.sleep(60); a.close()
    def pipe(s,x,y,st):
        while True:
            try: d=x.recv(65536)
            except OSError: d=b''
            if s.cut: st['broken']=True              # a connection that lost something never works again, in neither direction
            if st['broken']: return
            try:
                if not d: y.shutdown(socket.SHUT_WR); return
                y.sendall(d)
            except OSError: return
def pic(p): return np.asarray(Image.open(io.BytesIO(p.g.locator('#vbox').screenshot())).convert('RGB'),np.int16)
def monitors(pw):
    A,B,D=[0,0,1920,1080,'Desk'],[1920,0,1280,1024,'TV'],[3200,0,800,1280,'Third']
    with Server(2730) as s:
        p=Phone(pw,s,size=dict(width=812,height=375),safe=SAFEL,scale=2).on(); p.ev("store.set('hints',9);go('scr')"); p.wait(1500); row="(settings(),[...document.querySelectorAll('[data-g=mon] button')].map(b=>b.textContent).join())"
        s.set(mons=[A,B]); p.wait(500); c('a TV that is plugged in shows up on a phone that is already connected',p.ev('info.mons.length')==2 and p.ev(row)=='1,2',(p.ev('info.mons.length'),p.ev(row))); p.ev('closeSheet()')
        p.ev("info.mons.length>1||(info.mons=[{w:1920,h:1080,name:'Desk',main:true},{w:1280,h:1024,name:'TV'}])"); p.ev("S.mon=1;on.setting('mon')"); p.wait(1200); n=p.ev('picture.drawn'); s.set(anim=1); p.wait(700); a=p.ev('picture.drawn')-n
        s.set(mons=[A]); p.wait(1500); n=p.ev('picture.drawn'); p.wait(900); b=p.ev('picture.drawn')-n; s.set(anim=0); c('the monitor being watched is unplugged: the picture goes on with the other one',a>10 and b>10,(a,b)); c('in its shape',abs(p.ev('pw/ph')-16/9)<.02,p.ev('pw/ph'))
        s.set(mons=[A,B]); p.wait(1500); s.set(clear=1); x,y=p.ev('[Z.x+pw*.5,Z.y+ph*.5]'); p.tap((x,y)); p.wait(100); l=s.log('touch'); c('it is plugged in again: back to it, and picture and fingers mean the same monitor',abs(p.ev('pw/ph')-1.25)<.02 and l and abs(l[0][0][1]-2560)<4 and abs(l[0][0][2]-512)<4,(p.ev('pw/ph'),l[:1])); p.ev("S.mon=0;on.setting('mon')"); p.wait(300)
        s.set(mons=[[0,0,1280,1024,'Desk']]); p.wait(1500); s.set(clear=1); x,y=p.ev('[Z.x+pw*.5,Z.y+ph*.5]'); p.tap((x,y)); p.wait(100); l=s.log('touch'); c('a new resolution: picture and fingers follow',abs(p.ev('pw/ph')-1.25)<.02 and l and abs(l[0][0][1]-640)<4 and abs(l[0][0][2]-512)<4,(p.ev('pw/ph'),l[:1]))
        s.set(mons=[A,B,D]); p.wait(500); w=Ws('127.0.0.1',s.port,s.key,name='Second'); w.send('{"t":"mon","i":2}'); w.send('{"t":"view","on":true,"v":1,"r":[0,0,1,1],"w":400,"h":300,"q":0}'); w.s.settimeout(.2)
        def last(sec=1.2):
            """Size of the monitor in the newest picture, which every picture carries."""
            r=None; e=time.time()+sec
            while time.time()<e:
                try: o,d=w.recv()
                except (TimeoutError,socket.timeout): continue
                if o==2: r=tuple(int.from_bytes(d[k:k+2],'big') for k in (16,18)); w.send('f%d'%int.from_bytes(d[4:8],'big'))
            return r
        a=last(); s.set(mons=[A,B]); b=last(2); s.set(clear=1); w.send('a0.5,0.5'); time.sleep(.2); at=s.log('at'); size={(1920,1080):(960,540),(1280,1024):(2560,512)}.get(b); c('one of three is unplugged: picture and pointer mean the same monitor',a==(800,1280) and size and at and abs(at[0][0]-size[0])<3 and abs(at[0][1]-size[1])<3,(a,b,at)); w.close()
        p.close()
def two(pw):
    """Two phones at once, on two monitors and in two sizes."""
    with Server(2731) as s:
        s.set(mons=[[0,0,1920,1080,'Desk'],[1920,0,1280,1024,'TV']]); p=Phone(pw,s,size=dict(width=812,height=375),safe=SAFEL,scale=2).on(); q=Phone(pw,s,scale=2).on(); [x.ev("store.set('hints',9);go('scr')") for x in (p,q)]; q.ev("S.mon=1;on.setting('mon')"); s.set(anim=1); p.wait(1500); n=[x.ev('picture.drawn') for x in (p,q)]; p.wait(1500); n=[x.ev('picture.drawn')-k for x,k in zip((p,q),n)]; c('two phones watch two monitors',min(n)>20 and abs(p.ev('pw/ph')-16/9)<.02 and abs(q.ev('pw/ph')-1.25)<.02,n)
        p.ev("(()=>{const f=$('xmode');if(app.classList.contains('touch'))f.click()})()"); s.set(clear=1); x,y=300,150; p.touch('touchStart',[(x,y)]); p.wait(750); p.touch('touchMove',[(x+30,y)]); p.wait(60); h=s.get()['held']; q.close(); p.wait(400); c('one phone leaves, the other one goes on dragging',h=='l' and s.get()['held']=='l',(h,s.get()['held'])); p.touch('touchEnd',[]); p.wait(80); c('and lets go itself',s.get()['held']==''); s.set(anim=0); p.close()
def turning(pw):
    with Server(2732,env={'COOKIMOTE_DESK':'/tmp/ck-desk.bgra'}) as s:
        from test_screen import want
        p=Phone(pw,s,scale=2).on(); p.ev("store.set('hints',9);go('scr')"); p.wait(1500); bad=[]
        for w,h,safe in ((812,375,SAFEL),(375,812,SAFE),(812,375,SAFEL),(375,812,SAFE)):
            p.g.set_viewport_size(dict(width=w,height=h)); p.cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':safe}); p.ev("(dispatchEvent(new Event('orientationchange')),0)"); p.wait(1300); x,y,a,b=p.ev('[Z.x,Z.y,pw,ph]'); p.ev("$('shint').style.display='none'"); q=pic(p); q=q[round(y*2)+6:round((y+b)*2)-6,round(x*2)+6:round((x+a)*2)-6]; t=want(0,0,1920,1080,round(a*2),round(b*2))[6:-6,6:-6]; k=min(q.shape[0],t.shape[0]),min(q.shape[1],t.shape[1]); d=float(np.abs(q[:k[0],:k[1]]-t[:k[0],:k[1]]).mean()); bad+=[(w,h,d)] if d>5 else []
        c('the picture is right after every turn of the phone',not bad,bad); p.close()
def silence(pw):
    """The Wi-Fi is gone for a while, without either end being told."""
    with Server(2733,env={'COOKIMOTE_IP':'10.255.255.1'}) as s:
        w=Wire(2734,2733); p=Phone(pw,s,url=f'http://127.0.0.1:2734/#k={s.key}',size=dict(width=812,height=375),safe=SAFEL,scale=2).on(); p.ev("store.set('hints',9);S.touch=false;go('scr')"); s.set(anim=1); p.wait(1200); x,y=300,150; p.touch('touchStart',[(x,y)]); p.wait(750); p.touch('touchMove',[(x+40,y)]); p.wait(80); h=s.get()['held']; w.cut=True; t=time.time()
        while s.get()['held'] and time.time()-t<8: time.sleep(.1)
        c('the network falls silent while dragging: the PC lets go',h=='l' and time.time()-t<4.5,(h,time.time()-t)); p.touch('touchEnd',[]); ok=p.until("!live",9000); c('the phone notices',ok); p.wait(3000); c('and says so','on' not in p.ev("app.className").split(),p.ev("app.className")); w.cut=False; p.g.wait_for_selector('#app.on',timeout=9000); n=p.ev('picture.drawn'); p.wait(1500); c('once it is back, the picture goes on by itself',p.ev('picture.drawn')-n>20,p.ev('picture.drawn')-n); e=time.time()+30
        while s.get()['phones']>1 and time.time()<e: time.sleep(.5)
        c('the connection that died is forgotten',s.get()['phones']==1 and time.time()<e,s.get()['phones']); s.set(clear=1); p.ev("$('xout').click()"); p.wait(200); p.tap((300,150)); p.wait(80); c('and the touchpad works',s.log('button')==['l','l'],s.log()); p.close()
def detours(pw):
    """A PC with a VPN or a virtual machine has addresses that no phone can reach. They must not keep it from coming back."""
    with Server(2739,env={'COOKIMOTE_IP':'10.255.255.1,10.255.255.2,10.255.255.3'}) as s:
        p=Phone(pw,s).on(); worst=0
        for nap in (9,14,21):
            s.p.send_signal(19); p.until('!live',9000); time.sleep(nap-5); s.p.send_signal(18); t=time.time(); p.g.wait_for_selector('#app.on',timeout=60000); worst=max(worst,time.time()-t); p.wait(300)
        c('back soon, in spite of addresses that lead nowhere',worst<9,f'{worst:.1f} s'); p.close()
def another(pw):
    """The address the page came from is gone, but the PC still has another one."""
    with Server(2740) as s:
        w=Wire(2744,2740); p=Phone(pw,s,url=f'http://127.0.0.1:2744/#k={s.key}').on(); s.set(now=dict(src='a',list=[['a','A']],app='A',title='Song',by='',album='',play=True,pos=0,dur=9000000,rate=1.0,seek=True,next=True,prev=True,rates=False,mix=None,loop=None,art=COVER)); w.cut=True; p.until('!live',9000); p.g.wait_for_selector('#app.on',timeout=20000); s.set(clear=1); p.ev("go('pad')"); p.tap((187,300)); p.wait(80); c('the PC is found at its other address',p.ev(BASE)=='http://127.0.0.1:2740' and s.log('button')==['l','l'],(p.ev(BASE),s.log())); p.ev("go('play')"); c('covers come from there too',p.until("app.classList.contains('art')",5000)); p.close()
def updated(pw):
    """A page on the home screen stays open for weeks. When the PC has a newer version, it has to fetch the new page."""
    with Server(2745) as s:
        p=Phone(pw,s,url='about:blank'); n=[0]
        def old(r):
            f=r.fetch(); n[0]+=1; b=f.text(); r.fulfill(response=f,body=b.replace(VER,'0.9.9') if n[0]==1 else b)
        p.g.route('**/*',lambda r: old(r) if r.request.resource_type=='document' else r.continue_()); p.g.goto(s.base+'/#k='+s.key); p.wait(2500); c('after an update the phone fetches the new page by itself, once',n[0]==2 and p.ev("app.classList.contains('on')") and p.ev('location.hash')=='#k='+s.key,(n[0],p.ev('app.className'))); p.close()
        p=Phone(pw,s,url='about:blank'); n[0]=0
        def made(r):
            f=r.fetch(); n[0]+=1; b=f.text(); r.fulfill(response=f,body=b.replace(VER+'-',VER+'-1') if n[0]==1 else b)
        p.g.route('**/*',lambda r: made(r) if r.request.resource_type=='document' else r.continue_()); p.g.goto(s.base+'/#k='+s.key); p.wait(2500); c('the same version, made again, counts as an update too',n[0]==2 and p.ev("app.classList.contains('on')"),(n[0],p.ev('app.className'))); p.close()
        p=Phone(pw,s,url='about:blank'); n[0]=0
        def always(r): f=r.fetch(); n[0]+=1; r.fulfill(response=f,body=f.text().replace(VER,'0.9.9'))
        p.g.route('**/*',lambda r: always(r) if r.request.resource_type=='document' else r.continue_()); p.g.goto(s.base+'/#k='+s.key); p.wait(3000); c('and does not go round in circles if that changes nothing',n[0]==2 and p.ev("app.classList.contains('on')"),(n[0],p.ev('app.className'))); p.close()
        p=Phone(pw,s,url='about:blank'); n[0]=0; p.g.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('off')}})"); p.g.route('**/*',lambda r: always(r) if r.request.resource_type=='document' else r.continue_()); p.g.goto(s.base+'/#k='+s.key); p.wait(3000); c('nor on a phone that keeps nothing',n[0]<3 and p.ev("app.classList.contains('on')"),(n[0],p.ev('app.className'))); p.close()
        # the address the page came from is gone by the time of the update: there is no new page to be had there, so the old one has to do
        w=Wire(2746,2745); p=Phone(pw,s,url='about:blank'); n[0]=0; p.g.route('**/*',lambda r: always(r) if r.request.resource_type=='document' and not w.cut else r.continue_()); p.g.goto(f'http://127.0.0.1:2746/#k={s.key}'); p.wait(2500); p.ev("store.set('ver','1.0.0')"); w.cut=True; p.wait(6000); ok=False
        try: p.g.wait_for_selector('#app.on',timeout=14000); ok=p.ev("live&&"+BASE)
        except Exception as e: ok=str(e)[:80]
        c('an update while the old address is gone does not lose the page',ok=='http://127.0.0.1:2745',(ok,p.g.url)); p.close()
def asleep(pw):
    """The PC stops for longer than a connection lives, and goes on."""
    with Server(2735) as s:
        p=Phone(pw,s,size=dict(width=812,height=375),safe=SAFEL,scale=2).on(); p.ev("store.set('hints',9);go('scr')"); s.set(anim=1); p.wait(1000); s.p.send_signal(19); p.until('!live',9000); time.sleep(12); s.p.send_signal(18); p.g.wait_for_selector('#app.on',timeout=9000); n=p.ev('picture.drawn'); p.wait(1500); c('the PC wakes up: the live screen goes on',p.ev('picture.drawn')-n>20,p.ev('picture.drawn')-n); s.set(anim=0); p.close()
def awake(pw):
    """The PC was asked to sleep and cannot, as some desktops do."""
    with Server(2738) as s:
        s.set(tired=True); p=Phone(pw,s).on(); p.ev("window.first=visits;ask({t:'power',do:'sleep'})"); p.until("$('toast').classList.contains('bad')",12000); t=p.ev("$('toast').textContent"); p.wait(2500); c('a PC that cannot sleep: the phone says so and stays connected',t=='Windows refused that' and p.ev('live&&visits===first'),(t,p.ev('live'),p.ev('visits===first'))); p.close()
def crowd(pw):
    """Phones that come and go in the same moment. The window has to end up with the newest state, not with one that was overtaken on its way."""
    with Server(2741) as s:
        pc=Ws('127.0.0.1',2741,auth=False,path='/pcws?t='+s.info['pc']); wrong=[]
        def last():
            r=None; pc.s.settimeout(.15)
            while True:
                try: v=pc.json()
                except (TimeoutError,socket.timeout): return r
                if v.get('t')=='state': r=v
        def all_(f):
            b=threading.Barrier(6); t=[threading.Thread(target=lambda i=i:(b.wait(),f(i))) for i in range(6)]; [x.start() for x in t]; [x.join() for x in t]
        for i in range(80):
            w=[None]*6; all_(lambda k:w.__setitem__(k,Ws('127.0.0.1',2741,s.key))); n=len(last()['phones']); wrong+=[(i,n)] if n!=6 else []; all_(lambda k:w[k].close()); n=len(last()['phones']); wrong+=[(i,'left',n)] if n else []
        c('many phones at once: the window ends up with the newest state',not wrong,(len(wrong),wrong[:6])); pc.close()
        def knows(w,k,v,ms=.3):
            """What a phone believes in the end: what it was told on arrival, and every change since."""
            w.s.settimeout(ms)
            while True:
                try: m=w.json()
                except (TimeoutError,socket.timeout): return v
                if m.get('t')==k: v=m[{'power':'p','favs':'l'}[k]]
        def each(l,f):
            r=[None]*len(l); t=[threading.Thread(target=lambda i=i:r.__setitem__(i,f(l[i]))) for i in range(len(l))]; [x.start() for x in t]; [x.join() for x in t]; return r
        w=[Ws('127.0.0.1',2741,s.key) for _ in range(6)]; bad=[0,0,0]
        for i in range(60):      # all of them set a timer or take it back, and all of them change the favourites
            all_(lambda k:w[k].send('{"t":"power","do":"%s","min":90}'%('timer' if (k+i)%2 else 'cancel'))); l=each(w,lambda x:knows(x,'power',0) is None); x=Ws('127.0.0.1',2741,s.key); t=x.info['power'] is None; bad[0]+=any(y!=t for y in l); x.close()
            all_(lambda k:w[k].send(json.dumps({'t':'favs','l':[{'name':f'{i} {k}','url':'a.b'}]}))); l=each(w,lambda x:(knows(x,'favs',[{}])[0]).get('name')); x=Ws('127.0.0.1',2741,s.key); t=x.info['favs'][0]['name']; bad[1]+=any(y!=t for y in l); x.close()
            n=[None]*6; all_(lambda k:n.__setitem__(k,Ws('127.0.0.1',2741,s.key)) if k<4 else w[k].send('{"t":"power","do":"%s","min":90}'%('timer' if i%2 else 'cancel'))); l=each(n[:4],lambda x:knows(x,'power',x.info['power']) is None); bad[2]+=any(y!=(not i%2) for y in l); [x.close() for x in n[:4]]
        c('two who change the same thing at once: every phone ends up with what counts',bad[:2]==[0,0],bad[:2]); c('so does a phone that arrives in that moment',bad[2]==0,bad[2]); [x.close() for x in w]; inside=0; pc=Ws('127.0.0.1',2741,auth=False,path='/pcws?t='+s.info['pc'])
        for i in range(60):      # everybody is told to go while some are just coming in
            def come(k):
                if k==5: return pc.send('{"t":"forget"}')
                try: Ws('127.0.0.1',2741,s.key)
                except (AssertionError,EOFError,OSError,KeyError): pass
            all_(come); last(); inside+=s.get()['phones']; x,s.key=s.join(); x.close(); s.set(guard=1)
        c('"Forget all" also catches those who are just coming in',inside==0,inside); pc.close()
def raw(port,m,sec=2):
    x=socket.create_connection(('127.0.0.1',port),timeout=sec); x.sendall(m); d=b''
    try:
        while True:
            r=x.recv(65536)
            if not r: break
            d+=r
    except (TimeoutError,socket.timeout): pass
    x.close(); return d
def answers(pw):
    with Server(2736,env={'COOKIMOTE_FREE':'1000000'}) as s:
        d=raw(2736,b'HEAD / HTTP/1.1\r\nHost: cookimote.local\r\n\r\n',1); h,_,b=d.partition(b'\r\n\r\n'); c('HEAD gets the head and nothing else',h.startswith(b'HTTP/1.1 200') and int(h.lower().split(b'content-length: ')[1].split(b'\r\n')[0])>1000 and b==b'',(h[:20],len(b)))
        p=Phone(pw,s).on(); p.ev("go('more')"); p.wait(200); p.ev("addFiles([new File([new Uint8Array(60e6)],'film.mov')])"); p.until("ups.length===1&&ups[0].s==='bad'",20000); c('a full disk is called a full disk, also for a large file',p.ev("ups[0].why")=='upFull',p.ev("ups[0].why")); p.close()
        w=Ws('127.0.0.1',2736,s.key); x=socket.create_connection(('127.0.0.1',2736),timeout=8); ok=False
        try: x.sendall(f'POST /up?s={w.token}&n=a.bin HTTP/1.1\r\nHost: cookimote.local\r\nContent-Length: 60000000\r\n\r\n'.encode()+bytes(60000000)); ok=b' 507 ' in x.recv(100)
        except OSError as e: ok=e
        c('and the answer waits until a phone that sends first and listens later is ready for it',ok is True,ok); x.close(); w.close()
        # the code on the window opens nothing any more once every phone was told to go
        pc=Ws('127.0.0.1',2736,auth=False,path='/pcws?t='+s.info['pc']); pc.json(); pc.send('{"t":"code"}'); d=None
        while not d: d=(pc.json().get('code') or {}).get('d')
        link=s.link(); pc.send('{"t":"forget"}'); time.sleep(.3); _,r,k=join('127.0.0.1',2736,code=d); s.set(guard=1); _,q,o=join('127.0.0.1',2736,ticket=link.split('#t=')[1]); c('"Forget all" takes back the six digits and the QR code as well',k is None and o is None,(r,q))
def years(pw):
    """Comes and goes a few hundred times. Nothing may pile up. Large pieces of memory are given back at once here, so that what is left is really in use."""
    with Server(2737,env={'MALLOC_ARENA_MAX':'1','MALLOC_MMAP_THRESHOLD_':'65536'}) as s:
        pid=s.p.pid; fds=lambda:len(os.listdir(f'/proc/{pid}/fd')); threads=lambda:len(os.listdir(f'/proc/{pid}/task')); rss=lambda:int(open(f'/proc/{pid}/statm').read().split()[1])*4//1024
        def visit(n):
            for i in range(n):
                w=Ws('127.0.0.1',2737,s.key); w.send('{"t":"view","on":true,"v":1,"r":[0,0,1,1],"w":400,"h":225,"q":0}'); w.send('m1,1'); w.send('Td0,0.5,0.5'); w.send('Pouts')
                if i%3==0:
                    o=0
                    while o!=2: o,_=w.recv()
                if i%2: w.send(b'',8)
                w.close()
            time.sleep(3); s.set(clear=1); return fds(),threads(),rss()
        s.set(anim=1); visit(200); a=visit(200); b=visit(200); print('     files, threads, MB:',a,b); c('hundreds of visits leave nothing behind',b[0]<=a[0]+2 and b[1]<=a[1]+2 and b[2]<=a[2]+3,(a,b)); g=s.get(); c('no phone, no finger, no button is left',(g['phones'],g['fingers'],g['held'])==(0,[],''),(g['phones'],g['fingers'],g['held']))
if __name__=='__main__':
    want_=sys.argv[1:]; import test_screen
    with sync_playwright() as pw:
        for f in (monitors,two,turning,silence,detours,another,updated,asleep,awake,crowd,answers,years):
            if not want_ or f.__name__ in want_: f(pw)
    c.end()
