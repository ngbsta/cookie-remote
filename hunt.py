import sys,os; sys.path.insert(0,'tests')
from common import *
PIXEL='Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36'
with Server(2760) as s, sync_playwright() as pw:
    p=Phone(pw,s,ua=PIXEL,standalone=False).on(); print(p.b.version); ev=p.ev; ev("store.set('add',1);settled='x';closeSheet()"); p.wait(2600); ev('closeSheet()'); p.wait(500)
    put=lambda t: p.cdp.send('Input.imeSetComposition',{'text':t,'selectionStart':len(t),'selectionEnd':len(t)}); commit=lambda t: p.cdp.send('Input.insertText',{'text':t})
    ev("""()=>{window.EV=[];const t0=performance.now();for(const k of ['touchstart','touchend','touchcancel','pointerdown','pointercancel','mousedown','click','compositionstart','compositionupdate','compositionend','input','blur','focus','beforeinput'])addEventListener(k,e=>EV.push([Math.round(performance.now()-t0),k,(e.target.id||e.target.tagName||'')+'',e.data??'',e.isComposing??'']),true)}""")
    for round in range(4):
        ev("closeType()"); p.wait(60); ev("openType()"); p.wait(60); s.set(text='',bar=[],clear=1); ev("EV.length=0"); [put('hel'[:i]) for i in (1,2,3)]; p.wait(60); t=time.time(); p.tap((187,300)); took=round and (time.time()-t)*1000
        seen=[]
        for w in (60,100,200,400,800): p.wait(w); seen.append((s.get()['text'],[k for k in s.log() if isinstance(k,dict) and 'button' in k][:3]))
        put('x'); commit('x '); p.wait(300); print(round,'tap took',(time.time()-t)*1000//1,seen,'then',repr(s.get()['text']),'live',ev('live'),'sheet',ev("app.className")); print('   ',ev('EV'))
