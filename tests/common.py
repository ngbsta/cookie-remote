"""Shared by the tests: starts the Linux build with its pretend PC, opens the phone page and plays fingers on it."""
import json, os, subprocess, sys, time, urllib.parse, urllib.request, shutil, tempfile
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
THEMES=sorted((d for d in os.listdir(os.path.join(ROOT,'web','themes')) if os.path.isdir(os.path.join(ROOT,'web','themes',d))),key=lambda d:(json.load(open(os.path.join(ROOT,'web','themes',d,'theme.json'),encoding='utf-8')).get('place',1000),d))
OWN=[t for t in THEMES if json.load(open(os.path.join(ROOT,'web','themes',t,'theme.json'),encoding='utf-8')).get('layout')]      # those with a layout of their own: in all the others every key is where it is in the first one
EXE=os.environ.get('COOKIMOTE_EXE','/tmp/cookimote-target/release/cookimote')
for k in ('http_proxy','https_proxy','HTTP_PROXY','HTTPS_PROXY','all_proxy','ALL_PROXY'): os.environ.pop(k,None)
OPEN=urllib.request.build_opener(urllib.request.ProxyHandler({}))
MINI=dict(width=375,height=812); SAFE=dict(top=50,left=0,bottom=34,right=0); SAFEL=dict(top=0,left=50,bottom=21,right=50)
def until(f,sec=3):
    """Waits until f gives something, for so many seconds at most. Says how long it took, or None."""
    t=time.time()
    while time.time()-t<sec:
        try:
            if f(): return time.time()-t or 1e-6
        except Exception: pass
        time.sleep(.02)
class Server:
    def __init__(s,port=2700,live=True,env=None,home=None):
        s.port=port; s.home=home or tempfile.mkdtemp(prefix='cookimote-t-'); e={**os.environ,'COOKIMOTE_HOME':s.home,'COOKIMOTE_PORTS':str(port),'COOKIMOTE_MDNS':'0','COOKIMOTE_PLACES':'{"door":"","signal":"","stun":[]}',**(env or {})}
        if live: e['COOKIMOTE_WEB']=os.path.join(ROOT,'web')
        s.p=subprocess.Popen([EXE],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL); s.info=json.loads(s.p.stdout.readline()); s.key=s.info['key']; s.base=f'http://127.0.0.1:{port}'
        # The window on the PC is always open during tests: half of the program only runs then.
        from client import Ws
        import threading
        s.win=Ws('127.0.0.1',port,path='/pcws?t='+s.info['pc'],auth=False); s.win.s.settimeout(None); s.state={}; s.last={}      # what it shows, and the last message of any kind
        def drain():
            try:
                while True:
                    s.last=s.win.json()
                    if s.last.get('t')=='state': s.state=s.last
            except Exception: pass
        threading.Thread(target=drain,daemon=True).start()
        if os.environ.get('COOKIMOTE_SKIN'): s.wear(os.environ['COOKIMOTE_SKIN'])      # the same test in another theme
    def wear(s,n):
        s.win.send(json.dumps({'t':'skin','v':n})); e=time.time()+3
        while s.state.get('skin')!=n and time.time()<e: time.sleep(.02)
    def until(s,f,sec=3):
        """Waits until what the window was told fulfils f."""
        e=time.time()+sec
        while time.time()<e:
            try:
                if f(s.state): return True
            except (KeyError,IndexError): pass
            time.sleep(.01)
        return False
    def link(s):
        """The link to copy, with a fresh ticket in it."""
        n=len(s.log('copy')); s.win.send('{"t":"copy"}'); e=time.time()+3
        while len(s.log('copy'))==n and time.time()<e: time.sleep(.01)
        return s.log('copy')[-1]
    def join(s,name='iPhone',tablet=False,**k):
        """Another phone on the list; gives its connection and its key."""
        from client import join
        w,said,key=join('127.0.0.1',s.port,name,tablet,ticket=s.get('/test/code?home=1')['u'].split('#t=')[1],**k); assert key,said; return w,key
    def get(s,path='/test/get'): return json.loads(OPEN.open(s.base+path,timeout=5).read())
    def set(s,**k): return s.get('/test/set?j='+urllib.parse.quote(json.dumps(k)))
    def clear(s): return s.set(clear=1)
    def log(s,kind=None):
        l=[x[1] for x in s.get()['log']]; return l if kind is None else [x[kind] if isinstance(x,dict) else x for x in l if (kind in x if isinstance(x,dict) else x==kind)]
    def stop(s): s.p.kill(); s.p.wait(); shutil.rmtree(s.home,ignore_errors=True)
    def __enter__(s): return s
    def __exit__(s,*a): s.stop()
class Phone:
    """A page with iPhone size, touch and safe areas."""
    def __init__(s,pw,srv,size=MINI,safe=SAFE,lang='en-GB',url=None,scale=3,standalone=True,browser=None,ua=None,screen=None):
        s.srv=srv; s.own=browser is None; s.b=browser or pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
        s.c=s.b.new_context(viewport=size,screen=screen or size,device_scale_factor=scale,is_mobile=True,has_touch=True,locale=lang,user_agent=ua or 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1')
        if standalone: s.c.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
        s.g=s.c.new_page(); s.errors=[]; s.g.on('pageerror',lambda e:s.errors.append(str(e))); s.g.on('console',lambda m:s.errors.append(m.text) if m.type=='error' else None)
        s.cdp=s.c.new_cdp_session(s.g)
        s.cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':safe})
        s.g.goto(url or srv.base+'/#k='+srv.key)
    def on(s): s.g.wait_for_selector('#app.on',timeout=6000); s.g.wait_for_timeout(120); return s
    def ev(s,js,*a): return s.g.evaluate(js,*a)
    def wait(s,ms): s.g.wait_for_timeout(ms)
    def until(s,js,ms=9000):
        """Playwright's own waiting needs eval, which the page rightly forbids."""
        e=time.time()+ms/1000
        while time.time()<e:
            try:
                if s.ev(js): return True
            except Exception as x:
                if 'context was destroyed' not in str(x): raise      # the page loads anew right now
            s.wait(40)
        raise TimeoutError(js)
    def touch(s,kind,pts): s.cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':p[0],'y':p[1],'id':i if len(p)<3 else p[2]} for i,p in enumerate(pts)]})
    def mid(s,sel):
        b=s.g.locator(sel).first.bounding_box(); return b['x']+b['width']/2,b['y']+b['height']/2
    def tap(s,sel,hold=30):
        x,y=s.mid(sel) if isinstance(sel,str) else sel; s.touch('touchStart',[(x,y)]); s.wait(hold); s.touch('touchEnd',[]); s.wait(20)
    def drag(s,pts,steps=10,ms=8,hold=0,end=True):
        """pts: list of finger paths [(x0,y0,x1,y1), …]"""
        s.touch('touchStart',[(p[0],p[1]) for p in pts]); s.wait(hold) if hold else None
        for i in range(1,steps+1): s.touch('touchMove',[(p[0]+(p[2]-p[0])*i/steps,p[1]+(p[3]-p[1])*i/steps) for p in pts]); s.wait(ms)
        if end: s.touch('touchEnd',[])
    def shot(s,path,**k): s.g.screenshot(path=path,**k)
    def close(s): s.c.close(); s.b.close() if s.own else None
class Check:
    def __init__(s): s.ok=s.bad=0
    def __call__(s,name,cond,info=''):
        if cond: s.ok+=1; print('ok   ',name)
        else: s.bad+=1; print('FAIL ',name,info)
    def end(s): print(f'\n{s.ok} passed, {s.bad} failed'); sys.exit(1 if s.bad else 0)
