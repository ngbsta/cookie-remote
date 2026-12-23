"""Side by side with PC Remote 2.0: latency, smoothness, start-up, memory, processor. python3 measure.py <copy of pc_remote.py>"""
import statistics as S, sys, urllib.error
from common import *
OLD=sys.argv[1] if len(sys.argv)>1 else '/tmp/old/pc_remote.py'; DESK='/tmp/desk.bgra'; WIDE=dict(width=812,height=375)
HOOK="""window.BY=0;window.T0=0;window.D=[];const o=WebSocket.prototype.send;WebSocket.prototype.send=function(m){if(window.T0&&!/^[pf{]/.test(m)){D.push(performance.now()-T0);T0=0}return o.call(this,m)};
const d=Object.getOwnPropertyDescriptor(WebSocket.prototype,'onmessage');Object.defineProperty(WebSocket.prototype,'onmessage',{set(f){d.set.call(this,f&&(e=>{if(typeof e.data!=='string'){BY+=e.data.byteLength||e.data.size;if(e.data.byteLength){const v=new DataView(e.data);window.HD=e.data.slice(0,24)}}f(e)}))},get(){return d.get.call(this)}});"""
WATCH="""(sel,ms)=>new Promise(done=>{const c=document.createElement('canvas');c.width=96;c.height=4;const x=c.getContext('2d',{willReadFrequently:true}),e=document.querySelector(sel);let last=-1,L=[],gaps=[],t=performance.now(),b=BY,n=0;const t0=t;
const step=async()=>{const i=await createImageBitmap(e).catch(()=>null);if(i){const pw=Math.min(i.width,i.height*16/9),px=(i.width-pw)/2,ph=pw*9/16,py=(i.height-ph)/2;x.drawImage(i,px,py,pw*768/1920,ph*32/1080,0,0,96,4);i.close();const p=x.getImageData(0,1,96,1).data;let v=0;for(let k=0;k<24;k++)if(p[(k*4+2)*4]>127)v|=1<<k;const now=Date.now()%16777216;
if(v!==last){last=v;n++;const l=now-v;if(l>=0&&l<3000)L.push(l);const q=performance.now();gaps.push(q-t);t=q}}
if(performance.now()-t0<ms)requestAnimationFrame(step);else{L.sort((a,b)=>a-b);gaps.sort((a,b)=>a-b);done({fps:+(n/(ms/1000)).toFixed(1),delay:L[L.length>>1],delay95:L[Math.floor(L.length*.95)],gap95:+gaps[Math.floor(gaps.length*.95)].toFixed(1),mbit:+((BY-b)*8/1e6/(ms/1000)).toFixed(1)})}};requestAnimationFrame(step)})"""
def cpu(pid): f=open(f'/proc/{pid}/stat').read().rsplit(')',1)[1].split(); return (int(f[11])+int(f[12]))/os.sysconf('SC_CLK_TCK')
def mem(pid): return next(int(l.split()[1]) for l in open(f'/proc/{pid}/smaps_rollup') if l.startswith('Pss:'))/1024
class Old:
    name='2.0'
    def __init__(s):
        s.home='/tmp/old/home'; os.makedirs(s.home,exist_ok=True); open('/tmp/old/mode','w').write('0'); t=time.time()
        s.p=subprocess.Popen([sys.executable,'-u',HERE+'/measure_old.py',OLD,DESK],stdout=open('/tmp/old/out','w'),stderr=subprocess.STDOUT,env={**os.environ,'HOME':s.home,'XDG_CONFIG_HOME':s.home+'/c'},cwd='/tmp/old'); s.start=up('http://127.0.0.1:8765/',t); s.key=open(s.home+'/c/pc-remote/pc_remote_key.txt').read().strip(); s.url=f'http://127.0.0.1:8765/?k={s.key}'
    def anim(s,m): open('/tmp/old/mode','w').write(str(m))
    def ready(s,g): g.wait_for_selector('#pad'); g.wait_for_timeout(1500); g.evaluate("(()=>{const e=document.getElementById('inst');if(e)e.hidden=true})()")
    def screen(s,g): g.evaluate("document.querySelector('#modeseg button[data-m=screen]').click()")
    pad,btn,cv='#pad','[data-k=left]','#cv'
    def stop(s): s.p.kill(); s.p.wait()
class New:
    name='Cookie'
    def __init__(s): t=time.time(); s.s=Server(2790,live=False,env={'COOKIE_DESK':DESK,'COOKIE_STAMP':'1'}); s.p=s.s.p; s.start=up(s.s.base+'/',t); s.url=s.s.base+'/#k='+s.s.key
    def anim(s,m): s.s.set(anim=m)
    def ready(s,g): g.wait_for_selector('#app.on'); g.wait_for_timeout(1500)
    def screen(s,g): g.evaluate("store.set('hints',9);go('scr')")
    pad,btn,cv='#pad','#keys [data-k=left]','#c-all'
    def stop(s): s.s.stop()
def up(u,t):
    while True:
        try: OPEN.open(u,timeout=2).read(); return (time.time()-t)*1000
        except urllib.error.HTTPError: return (time.time()-t)*1000      # 2.0 says no without its key, but it is up
        except OSError:
            if time.time()-t>20: raise
            time.sleep(.002)
def run(pw,K,R):
    a=K(); r=R.setdefault(a.name,{}); add=lambda k,v: r.setdefault(k,[]).append(v); add('start-up ms',a.start); time.sleep(1.5); add('memory idle MB',mem(a.p.pid)); c0=cpu(a.p.pid); time.sleep(5); add('processor idle %',(cpu(a.p.pid)-c0)/5*100)
    b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); x=b.new_context(viewport=MINI,device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1'); x.add_init_script("Object.defineProperty(navigator,'standalone',{value:true});"+HOOK); g=x.new_page(); g.goto(a.url); a.ready(g)
    q=g.evaluate("""async([P,Q])=>{const sl=t=>new Promise(r=>setTimeout(r,t)),te=(el,ty,x,y)=>{const t=new Touch({identifier:1,target:el,clientX:x,clientY:y}),l=ty==='touchend'?[]:[t];el.dispatchEvent(new TouchEvent(ty,{cancelable:true,bubbles:true,touches:l,targetTouches:l,changedTouches:[t]}))},med=a=>{a.sort((x,y)=>x-y);return a[a.length>>1]};
      const pad=document.querySelector(P),k=document.querySelector(Q);D=[];for(let i=0;i<150;i++){T0=performance.now();te(k,'touchstart',5,5);te(k,'touchend',5,5);await sl(8)}const a=med(D);D=[];te(pad,'touchstart',150,300);const c=[];for(let i=0;i<300;i++){T0=performance.now();const s=T0;te(pad,'touchmove',150+(i%60)*2+(i>>6),300);c.push(performance.now()-s);await new Promise(requestAnimationFrame)}te(pad,'touchend',150,300);return [a,med(D),med(c)]}""",[a.pad,a.btn]); add('key ms',q[0]); add('pointer ms',q[1]); add('work per frame ms',q[2])
    add('round trip ms',S.median(g.evaluate("""async()=>{const r=[];const w=window.__ws=null;return new Promise(async d=>{const o=[];const P=WebSocket.prototype,s=P.send;let sock=null;const h=function(m){sock=this;return s.call(this,m)};P.send=h;await new Promise(r=>setTimeout(r,2300));P.send=s;for(let i=0;i<40;i++){const t=performance.now();await new Promise(k=>{const f=e=>{if(typeof e.data==='string'&&e.data[0]==='p'){sock.removeEventListener('message',f);o.push(performance.now()-t);k()}};sock.addEventListener('message',f);s.call(sock,'p9999'+i+',1')});await new Promise(r=>setTimeout(r,25))}d(o)})}""")))
    g.set_viewport_size(WIDE); a.screen(g); g.wait_for_timeout(1500)
    for m,n in ((4,'scrolling screen'),(1,'small movement')):
        a.anim(m); g.wait_for_timeout(2500); c0=cpu(a.p.pid); w=g.evaluate(f"({WATCH})('{a.cv}',7000)"); w['processor']=round((cpu(a.p.pid)-c0)/7*100); [add(f'{n}: {k}',v) for k,v in w.items()]
    add('memory with screen MB',mem(a.p.pid)); a.anim(0); b.close(); a.stop()
if __name__=='__main__':
    R={}
    with sync_playwright() as pw:
        for i in range(int(os.environ.get('ROUNDS','2'))):
            for K in (Old,New): run(pw,K,R)
    for k in R['Cookie']: o,n=(S.median([v for v in R[x].get(k,[]) if v is not None] or [float('nan')]) for x in ('2.0','Cookie')); print(f'{k:32} 2.0: {o if o is not None else float("nan"):8.2f}   Cookie: {n if n is not None else float("nan"):8.2f}')
    json.dump(R,open('/tmp/measure.json','w'),ensure_ascii=False)
