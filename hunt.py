import sys,os; sys.path.insert(0,'tests'); sys.argv=['x']
from test_typing import *
with Server(2760) as s, sync_playwright() as pw:
    p=Phone(pw,s,ua=PIXEL,standalone=False).on(); print(p.b.version)
    p.ev("""()=>{window.EV=[];const t0=performance.now();for(const k of ['touchstart','touchend','touchcancel','pointerdown','pointercancel','click','compositionstart','compositionend','input','blur','focus'])addEventListener(k,e=>{EV.push([Math.round(performance.now()-t0),k,(e.target.id||e.target.tagName||'')+'',e.data??'']);if(EV.length>40)EV.shift()},true);const o=WebSocket.prototype.send;WebSocket.prototype.send=function(m){EV.push([Math.round(performance.now()-t0),'SEND',String(m).slice(0,40)]);return o.call(this,m)}}""")
    def c(n,ok,i=''):
        print('ok   ' if ok else 'FAIL ',n,'' if ok else i)
        if not ok: print('  live',p.ev('live'),p.ev('app.className'),'sheet',p.ev("$('sheetb').innerText.slice(0,80)"),'at',p.ev("(e=>e&&(e.id||e.outerHTML.slice(0,120)))(document.elementFromPoint(187,300))")); print('  ',p.ev('EV')); p.wait(1500); print('  later',repr(s.get()['text']),[k for k in s.log() if isinstance(k,dict) and 'button' in k]); p.g.screenshot(path='pictures/hunt.png')
    os.makedirs('pictures',exist_ok=True); p.wait(int(os.environ.get('W','0'))); gboard(p,s,c)
