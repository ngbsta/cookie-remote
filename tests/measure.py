"""Latency, smoothness, start-up, memory, processor. COOKIMOTE_EXE measures another build, ROUNDS how often.
measure.py files: how long a touch takes to the PC and back while a file goes the other way, as fast as it can; by the address at home and by the way over the internet. A build without files is measured without them.
measure.py themes: what each theme costs a phone, every one in a browser of its own."""
import statistics as S
from common import *
DESK='/tmp/desk.bgra'; WIDE=dict(width=812,height=375)
HOOK="""window.BY=0;window.T0=0;window.D=[];const o=WebSocket.prototype.send;WebSocket.prototype.send=function(m){if(window.T0&&!/^[pf{]/.test(m)){D.push(performance.now()-T0);T0=0}return o.call(this,m)};
const d=Object.getOwnPropertyDescriptor(WebSocket.prototype,'onmessage');Object.defineProperty(WebSocket.prototype,'onmessage',{set(f){d.set.call(this,f&&(e=>{if(typeof e.data!=='string'){BY+=e.data.byteLength||e.data.size;if(e.data.byteLength){const v=new DataView(e.data);window.HD=e.data.slice(0,24)}}f(e)}))},get(){return d.get.call(this)}});"""
WATCH="""(sel,ms)=>new Promise(done=>{const c=document.createElement('canvas');c.width=96;c.height=4;const x=c.getContext('2d',{willReadFrequently:true}),e=document.querySelector(sel);let last=-1,L=[],gaps=[],t=performance.now(),b=BY,n=0;const t0=t;
const step=async()=>{const i=await createImageBitmap(e).catch(()=>null);if(i){const pw=Math.min(i.width,i.height*16/9),px=(i.width-pw)/2,ph=pw*9/16,py=(i.height-ph)/2;x.drawImage(i,px,py,pw*768/1920,ph*32/1080,0,0,96,4);i.close();const p=x.getImageData(0,1,96,1).data;let v=0;for(let k=0;k<24;k++)if(p[(k*4+2)*4]>127)v|=1<<k;const now=Date.now()%16777216;
if(v!==last){last=v;n++;const l=now-v;if(l>=0&&l<3000)L.push(l);const q=performance.now();gaps.push(q-t);t=q}}
if(performance.now()-t0<ms)requestAnimationFrame(step);else{L.sort((a,b)=>a-b);gaps.sort((a,b)=>a-b);done({fps:+(n/(ms/1000)).toFixed(1),delay:L[L.length>>1],delay95:L[Math.floor(L.length*.95)],gap95:+gaps[Math.floor(gaps.length*.95)].toFixed(1),mbit:+((BY-b)*8/1e6/(ms/1000)).toFixed(1)})}};requestAnimationFrame(step)})"""
def cpu(pid): f=open(f'/proc/{pid}/stat').read().rsplit(')',1)[1].split(); return (int(f[11])+int(f[12]))/os.sysconf('SC_CLK_TCK')
def mem(pid): return next(int(l.split()[1]) for l in open(f'/proc/{pid}/smaps_rollup') if l.startswith('Pss:'))/1024
class Pc:
    def __init__(s): t=time.time(); s.s=Server(2790,live=False,env={'COOKIMOTE_DESK':DESK,'COOKIMOTE_STAMP':'1'}); s.p=s.s.p; s.start=up(s.s.base+'/',t); s.url=s.s.base+'/#k='+s.s.key
    def anim(s,m): s.s.set(anim=m)
    def ready(s,g): g.wait_for_selector('#app.on'); g.wait_for_timeout(1500)
    def screen(s,g): g.evaluate("store.set('hints',9);go('scr')")
    def stop(s): s.s.stop()
def up(u,t):
    while True:
        try: OPEN.open(u,timeout=2).read(); return (time.time()-t)*1000
        except OSError:
            if time.time()-t>20: raise
            time.sleep(.002)
def run(pw,r):
    a=Pc(); add=lambda k,v: r.setdefault(k,[]).append(v); add('start-up ms',a.start); time.sleep(1.5); add('memory idle MB',mem(a.p.pid)); c0=cpu(a.p.pid); time.sleep(5); add('processor idle %',(cpu(a.p.pid)-c0)/5*100)
    b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); x=b.new_context(viewport=MINI,device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1'); x.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});"+HOOK); g=x.new_page(); g.goto(a.url); a.ready(g)
    q=g.evaluate("""async([P,Q])=>{const sl=t=>new Promise(r=>setTimeout(r,t)),te=(el,ty,x,y)=>{const t=new Touch({identifier:1,target:el,clientX:x,clientY:y}),l=ty==='touchend'?[]:[t];el.dispatchEvent(new TouchEvent(ty,{cancelable:true,bubbles:true,touches:l,targetTouches:l,changedTouches:[t]}))},med=a=>{a.sort((x,y)=>x-y);return a[a.length>>1]};
      const pad=document.querySelector(P),k=document.querySelector(Q);D=[];for(let i=0;i<150;i++){T0=performance.now();te(k,'touchstart',5,5);te(k,'touchend',5,5);await sl(8)}const a=med(D);D=[];te(pad,'touchstart',150,300);const c=[];for(let i=0;i<300;i++){T0=performance.now();const s=T0;te(pad,'touchmove',150+(i%60)*2+(i>>6),300);c.push(performance.now()-s);await new Promise(requestAnimationFrame)}te(pad,'touchend',150,300);return [a,med(D),med(c)]}""",['#pad','#keys [data-k=left]']); add('key ms',q[0]); add('pointer ms',q[1]); add('work per frame ms',q[2])
    add('round trip ms',S.median(g.evaluate("""async()=>{const r=[];const w=window.__ws=null;return new Promise(async d=>{const o=[];const P=WebSocket.prototype,s=P.send;let sock=null;const h=function(m){sock=this;return s.call(this,m)};P.send=h;await new Promise(r=>setTimeout(r,2300));P.send=s;for(let i=0;i<40;i++){const t=performance.now();await new Promise(k=>{const f=e=>{if(typeof e.data==='string'&&e.data[0]==='p'){sock.removeEventListener('message',f);o.push(performance.now()-t);k()}};sock.addEventListener('message',f);s.call(sock,'p9999'+i+',1')});await new Promise(r=>setTimeout(r,25))}d(o)})}""")))
    g.set_viewport_size(WIDE); a.screen(g); g.wait_for_timeout(1500)
    for m,n in ((4,'scrolling screen'),(1,'small movement')):
        a.anim(m); g.wait_for_timeout(2500); c0=cpu(a.p.pid); w=g.evaluate(f"({WATCH})('#c-all',7000)"); w['processor']=round((cpu(a.p.pid)-c0)/7*100); [add(f'{n}: {k}',v) for k,v in w.items()]
    add('memory with screen MB',mem(a.p.pid)); a.anim(0); b.close(); a.stop()
PINGS="""async n=>{const o=[];for(let i=0;i<n;i++){const a=rtt;ping();const k=seq,t=performance.now();while(sent[k]&&performance.now()-t<3000)await new Promise(r=>setTimeout(r,1));o.push(sent[k]?3000:(rtt-a*.7)/.3);await new Promise(r=>setTimeout(r,12))}o.sort((x,y)=>x-y);return [o[n>>1],o[Math.floor(n*.95)],o[n-1]]}"""
def files():
    """[median, 95 of 100, the longest], in ms."""
    import http.client, threading
    from test_remote import Place
    say=lambda k,v: print(f'{k:58}'+'   '.join(f'{x:7.1f}' for x in v),flush=True); d=tempfile.mkdtemp(); big=os.path.join(d,'big.bin'); open(big,'wb').truncate(40<<30); some=os.path.join(d,'some.bin'); open(some,'wb').write(os.urandom(90_000_000))
    give=lambda s,f: s.get('/test/send?j='+urllib.parse.quote(json.dumps([f])))
    with sync_playwright() as pw:
        s=Server(2790,live=False); p=Phone(pw,s,scale=2).on(); p.wait(1800); p.ev(f'({PINGS})(20)'); say('at home, nothing else',p.ev(f'({PINGS})(300)'))
        if p.ev("typeof way.given==='function'||typeof take==='function'"):
            give(s,big); p.until('inbox.length'); path=urllib.parse.urlparse(p.ev("way.given?way.given(inbox[0].k,inbox[0].n,false):inbox[0].at+'/get/'+inbox[0].k")).path+'/0/big.bin'; n=[0]; on_=[1]
            def pull():
                q=http.client.HTTPConnection('127.0.0.1',s.port); q.request('GET',path); r=q.getresponse()
                while on_[0] and (b:=r.read(1<<20)): n[0]+=len(b)
                q.close()
            t=threading.Thread(target=pull); t.start(); p.wait(500); a,t0=n[0],time.time(); say('at home, beside a file the browser fetches',p.ev(f'({PINGS})(300)')); print(f'{"":58}{(n[0]-a)/(time.time()-t0)/1e6:7.0f} MB a second'); on_[0]=0; t.join()
        p.c.close(); s.stop()
        w=Place(pw); q,_=w.let(standalone=True); q.wait(1500); q.ev('closeSheet()'); w.net.go('home'); q.until("live&&info.road==='near'",40000); q.wait(2500); q.ev(f'({PINGS})(20)'); say('at home, by the page on the internet, nothing else',q.ev(f'({PINGS})(200)'))
        if q.ev("typeof take==='function'"):
            q.c.add_init_script("navigator.canShare=()=>true;navigator.share=async()=>{}"); q.ev("Object.defineProperty(host.keep,'hand',{value:async()=>'',configurable:true});0"); give(w.pc,some); q.until('inbox.length'); t0=time.time(); q.ev("take(inbox[0].id);0"); q.wait(200); r=q.ev(f'({PINGS})(100)'); f=q.ev("inbox.length?notes[inbox[0].id].p:1"); say('  … beside a file in pieces',r); print(f'{"":58}{90*f/(time.time()-t0):7.0f} MB a second')
        w.end()
def themes():
    """How large the page is, how long until it is connected, what it keeps in memory, and how busy it is: nobody touches it, a finger on the touchpad, a film runs, the settings come and go."""
    film=dict(src='c',list=[['c','Chrome']],app='Chrome',title='Midnight on the Orient',by='Netflix',album='',play=True,pos=2472000,dur=7421000,rate=1.0,seek=True,next=True,prev=True,rates=True,full=True,art='/tmp/ck-cover.jpg'); R={}
    from PIL import Image
    Image.effect_mandelbrot((640,360),(-2,-1.2,1,1.2),60).convert('RGB').save(film['art'])
    with sync_playwright() as pw:
        for i in range(int(os.environ.get('ROUNDS','3'))):
            for n in THEMES if i%2==0 else THEMES[::-1]:
                s=Server(2790,live=False); s.wear(n); s.set(now=film); r=R.setdefault(n,{}); add=lambda k,v: r.setdefault(k,[]).append(v); add('page, KB over the line',len(OPEN.open(urllib.request.Request(s.base+'/',headers={'Accept-Encoding':'gzip'})).read())/1024)
                b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); p=Phone(pw,s,scale=3,browser=b,url='about:blank'); t=time.time(); p.g.goto(s.base+'/#k='+s.key); p.g.wait_for_selector('#app.on'); add('until it is connected, ms',(time.time()-t)*1000); p.ev("store.set('hints',9);closeSheet();0"); p.wait(2500)
                q=b.new_browser_cdp_session(); pid=[x['id'] for x in q.send('SystemInfo.getProcessInfo')['processInfo'] if x['type']=='renderer'][-1]; gpu=[x['id'] for x in q.send('SystemInfo.getProcessInfo')['processInfo'] if x['type']=='GPU']; p.cdp.send('HeapProfiler.collectGarbage'); m=lambda: {x['name']:x['value'] for x in p.cdp.send('Performance.getMetrics')['metrics']}; p.cdp.send('Performance.enable')
                def busy(k,f,sec=4): a=cpu(pid)+sum(map(cpu,gpu)); t=time.time(); f(); p.wait(max(0,sec*1000-(time.time()-t)*1000)); add(k,(cpu(pid)+sum(map(cpu,gpu))-a)/(time.time()-t)*100)
                add('memory, MB',mem(pid)); add('elements on the page',m()['Nodes']); busy('processor, nobody touches it, %',lambda:None); busy('  … a finger on the touchpad',lambda:[p.drag([(80,250,300,420)],steps=30,ms=12) for _ in range(6)]); p.ev("go('play');0"); p.wait(1200); busy('  … a film in the player',lambda:None); p.ev("go('pad');0"); p.wait(600); busy('  … the settings, ten times',lambda:[(p.ev('settings();0'),p.wait(330),p.ev('closeSheet();0'),p.wait(330)) for _ in range(5)]); p.ev("store.set('hints',9);go('scr');0"); p.wait(900); add('memory with the live screen, MB',mem(pid)); b.close(); s.stop()
    print(f'{"":36}'+''.join(f'{n:>10}' for n in THEMES))
    for k in R[THEMES[0]]: print(f'{k:36}'+''.join(f'{S.median(R[n][k]):10.1f}' for n in THEMES))
if __name__=='__main__' and 'files' in sys.argv: files(); sys.exit()
if __name__=='__main__' and 'themes' in sys.argv: themes(); sys.exit()
if __name__=='__main__':
    R={}
    with sync_playwright() as pw:
        for i in range(int(os.environ.get('ROUNDS','2'))): run(pw,R)
    for k,v in R.items(): v=[x for x in v if x is not None]; print(f'{k:32} {S.median(v) if v else float("nan"):8.2f}')
