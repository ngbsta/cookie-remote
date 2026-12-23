"""WebKitGTK, the closest thing to Safari that runs here, with the same helpers as the Chromium phone. Run under xvfb-run."""
import base64, io, os, time
from common import *
from selenium import webdriver
from selenium.webdriver.webkitgtk.options import Options
from selenium.webdriver.webkitgtk.service import Service
from PIL import Image
BIN=[p for p in ('/usr/lib/x86_64-linux-gnu/webkitgtk-6.0/MiniBrowser','/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser') if os.path.exists(p)][0]
# There are no real touches in the desktop build, so events with the same fields are made by hand.
TOUCH="""window.__t=window.__t||{};window.touch=(kind,pts)=>{const now=pts.map((p,i)=>({identifier:p[2]??i,clientX:p[0],clientY:p[1]})),old=window.__t.l||[],ids=l=>l.map(x=>x.identifier),
gone=old.filter(o=>!ids(now).includes(o.identifier)),fresh=now.filter(n=>!ids(old).includes(n.identifier)),ch=kind==='touchstart'?fresh:kind==='touchmove'?now:gone;
if(kind==='touchstart'&&!old.length)window.__t.el=document.elementFromPoint(pts[0][0],pts[0][1]);const el=window.__t.el;window.__t.l=now;if(!el)return;
const e=new Event(kind,{bubbles:true,cancelable:true});Object.assign(e,{touches:now,targetTouches:now,changedTouches:ch.length?ch:now});el.dispatchEvent(e);
if(kind==='touchend'&&!now.length&&!e.defaultPrevented)el.click();};"""
class Kit:
    def __init__(s,srv,w=375,h=812,url=None):
        o=Options(); o.binary_location=BIN; o.add_argument('--automation'); s.d=webdriver.WebKitGTK(options=o,service=Service('/usr/bin/WebKitWebDriver')); s.srv=srv; s.w,s.h=w,h; s.d.set_window_rect(0,0,w,h)
        s.d.get(url or srv.base+'/#k='+srv.key); s.wait(400); iw,ih=s.ev('[innerWidth,innerHeight]'); s.d.set_window_rect(0,0,w+(w-iw),h+(h-ih)); s.wait(200); s.ev(TOUCH+';0')
    def ev(s,js,*a): return s.d.execute_script('return ('+js+')',*a) if not js.strip().endswith(';0') else s.d.execute_script(js)
    def wait(s,ms): time.sleep(ms/1000)
    def on(s):
        for _ in range(80):
            if s.ev("document.getElementById('app').classList.contains('on')"): return s
            s.wait(50)
        raise TimeoutError
    def touch(s,k,p): s.d.execute_script('touch(arguments[0],arguments[1])',k,[list(x) for x in p])
    def mid(s,q): return s.d.execute_script("const r=document.querySelector(arguments[0]).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]",q)
    def rest(s,q,most=8):
        """Where an element is once it is on the page and no longer moves. Without a graphics card a sheet takes its time."""
        old=None; end=time.time()+most; h=s.ev('innerHeight')
        while time.time()<end:
            p=s.mid(q)
            if p==old and 0<p[1]<h: return p
            old=p; s.wait(250)
        raise TimeoutError(q)
    def tap(s,q,hold=30): p=s.mid(q) if isinstance(q,str) else q; s.touch('touchstart',[p]); s.wait(hold); s.touch('touchend',[]); s.wait(30)
    def drag(s,pts,steps=10,ms=8,hold=0):
        s.touch('touchstart',[(p[0],p[1]) for p in pts]); s.wait(hold)
        for i in range(1,steps+1): s.touch('touchmove',[(p[0]+(p[2]-p[0])*i/steps,p[1]+(p[3]-p[1])*i/steps) for p in pts]); s.wait(ms)
        s.touch('touchend',[])
    def shot(s,path): Image.open(io.BytesIO(base64.b64decode(s.d.get_screenshot_as_base64()))).convert('RGB').save(path)
    def close(s): s.d.quit()
