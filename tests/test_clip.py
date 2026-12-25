"""The clipboard, both ways: with https, where the page may use the phone's clipboard, and without, where it may not."""
from common import *
from client import Ws
from PIL import Image
import io
RED='/tmp/ck-red.png'; Image.new('RGB',(320,200),(200,60,40)).save(RED); WORDS='Grüße aus Brno 🍪👨‍👩‍👧\nこんにちは、世界\n\n  third line\twith a tab, "quotes" & <b>'
LINK='https://youtu.be/dQw4w9WgXcQ?t=42'; IN='[data-clip=in]'; OUT='[data-clip=out]'
def main():
    c=Check()
    with Server(2784) as s, sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-proxy-server','--host-resolver-rules=MAP cookimote.local 127.0.0.1','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
        clip=lambda: s.get()['clip']; safe=None
        for home in (False,True):
            n='http' if home else 'https'; p=Phone(pw,s,browser=b,url=f"http://{'cookimote.local' if home else '127.0.0.1'}:{s.port}/#k={s.key}").on(); T=lambda q:p.g.locator(q).first.text_content(); toast=lambda:(p.wait(250),T('#toast'))[1]; see=lambda q:p.g.locator('#more '+q).scroll_into_view_if_needed()
            c(f'{n}: the page is {"not " if home else ""}trusted by the browser',p.ev('isSecureContext')==(not home) and p.ev('!!host.clip.read')==(not home))
            if not home: p.c.grant_permissions(['clipboard-read','clipboard-write'],origin=s.base); safe=p
            look=lambda: safe.ev('navigator.clipboard.readText()')      # what is on the clipboard of this phone
            def give(v): safe.g.bring_to_front(); safe.ev('v=>navigator.clipboard.writeText(v)',v); p.g.bring_to_front()
            p.ev("go('more')"); p.wait(300); see('.two.clip'); p.wait(200); s.set(clear=1)

            # to the PC
            def to_pc():
                p.tap('#more '+IN); p.wait(250)
                if home: p.g.keyboard.press('Control+V'); p.wait(350)
            give(WORDS); to_pc(); c(f'{n}: text gets to the PC as it is',clip()==['text',WORDS],clip()); c(f'{n}:   … and it says so',T('#more .clipr span')=="On the PC's clipboard" and p.ev("document.querySelectorAll('#more .clipr .btn').length")==1 and not p.ev("!!document.querySelector('.drop')")); s.set(clear=1); p.tap('#more .clipr .main'); p.wait(150); c(f'{n}:   … one more tap pastes it there',s.log('keys')==[[17,86,-86,-17]] and p.ev("document.querySelector('#more .clipr').hidden"),s.log())
            give(LINK); to_pc(); c(f'{n}: a link can be opened there too',clip()==['text',LINK] and T('#more .clipr .btn')=='Open on the PC'); p.tap('#more .clipr .btn'); p.wait(150); c(f'{n}:   … and opens',s.log('open')==[LINK],s.log())
            safe.g.bring_to_front(); safe.ev("async()=>{const c=document.createElement('canvas');c.width=300;c.height=200;const x=c.getContext('2d');x.fillStyle='#0a7';x.fillRect(0,0,300,200);const f=await new Promise(r=>c.toBlob(r));await navigator.clipboard.write([new ClipboardItem({'image/png':f})])}"); p.g.bring_to_front(); to_pc(); p.wait(400); c(f'{n}: a picture too',clip()[0]=='png' and clip()[1]>200,clip())
            give('x'*1_100_000); s.set(clip=None); to_pc(); p.wait(300); c(f'{n}: too much is refused, with the limit','1 MB' in toast() and '20 MB' in T('#toast') and clip()[0]=='',(T('#toast'),clip()[0]))
            if home:
                p.wait(1700); p.tap('#more '+IN); p.wait(250); c('http: the box asks for it, with the caret in it',p.ev("document.activeElement.className")=='drop' and 'Paste' in p.ev("document.activeElement.dataset.say")); p.g.keyboard.type('a b'); p.ev("document.activeElement.blur()"); p.wait(400); c('http: what is typed there instead stays in the box',p.ev("document.querySelector('#more .words').value")=='a b' and not p.ev("!!document.querySelector('.drop')")); p.ev("(()=>{const n=document.querySelector('#more .words');n.value='';n.oninput()})()")
                p.tap('#more '+IN); p.wait(200); p.cdp.send('Input.insertText',{'text':'from a keyboard with a clipboard'}); p.wait(300); c('http: chosen from the clipboard of the keyboard',clip()==['text','from a keyboard with a clipboard'],clip())

            # to the phone
            def from_pc(): p.tap('#more '+OUT,hold=90); p.wait(350)
            for i,(what,v) in enumerate((('text',WORDS),('a link',LINK))): s.set(clip={'text':v}); give('old'); p.wait(100); from_pc(); c(f'{n}: one tap and {what} of the PC is on the phone',look()==v and T('#toast')=='Copied to this phone' and not p.ev("app.classList.contains('sheet')"),(look()[:60],T('#toast'))); p.g.bring_to_front()
            s.set(clip={'png':RED}); from_pc()
            if home: c('http: a picture is shown, to be copied with a long press',p.ev("app.classList.contains('sheet')") and p.ev("document.querySelector('img.got').naturalWidth")==320 and 'Press and hold' in T('#sheetb p'),T('#sheetb')); p.ev('closeSheet()'); p.wait(600); c('http:   … and is gone afterwards',p.ev("$('sheetb').childNodes.length")==0)
            else: c('https: one tap and a picture is there',p.ev("navigator.clipboard.read().then(l=>l[0].getType('image/png')).then(b=>createImageBitmap(b)).then(b=>b.width)")==320)
            for v,says in (({'text':'x','times':1_100_000},'1 MB'),(None,"clipboard is empty"),({'files':['/tmp']},'folder')): p.wait(1300); s.set(clip=v); from_pc(); c(f'{n}: says what it is instead: {says}',says in toast() and p.ev("$('toast').classList.contains('bad')"),T('#toast'))
            # a password
            s.set(clip={'text':'hunter2','secret':True}); give('old'); from_pc(); c(f'{n}: a password is not sent without a question','password' in T('#sheetb h2') and look()=='old' and 'hunter2' not in p.g.content()); p.g.bring_to_front(); p.wait(350); p.tap('#sheetb #ok',hold=90); p.wait(400); c(f'{n}:   … and is after a yes',look()=='hunter2' and not p.ev("app.classList.contains('sheet')"),look()); p.g.bring_to_front(); p.wait(400); s.set(clip={'text':'hunter2','secret':True}); give('old'); from_pc(); p.wait(300); p.tap('#sheetb #no'); p.wait(300); c(f'{n}:   … no means no',look()=='old'); p.g.bring_to_front()
            # the answer takes longer than the finger
            if home:
                p.g.route('**/clip?*',lambda r:(time.sleep(.5),r.continue_())); p.ev("void(window.was=Document.prototype.execCommand,Document.prototype.execCommand=()=>false)"); s.set(clip={'text':WORDS}); p.tap('#more '+OUT); p.wait(1200); c('http: if the browser does not take it any more, it is shown, with a button',p.ev("(document.querySelector('.got')||{}).value")==WORDS and T('#sheetb #ok')=='Copy',T('#sheetb')); p.ev("void(Document.prototype.execCommand=was)"); p.ev('closeSheet()'); p.wait(600); c('http:   … and is gone afterwards',WORDS[:9] not in p.g.content()); p.g.unroute('**/clip?*')

            # from the typing bar
            p.ev("go('pad')"); p.tap('#bkb'); p.wait(300); p.tap('#bclip'); p.wait(500); c(f'{n}: the button on the typing bar opens the same box',T('#sheetb h2')=='Clipboard' and p.ev("!!document.querySelector('#sheetb .words')")); s.set(clip={'text':'from the sheet'}); p.tap('#sheetb '+OUT,hold=90); p.wait(350); c(f'{n}:   … and works there',look()=='from the sheet',look()); p.g.bring_to_front(); p.ev("(()=>{const n=document.querySelector('#sheetb .words');n.value='half a thought';n.oninput()})()"); p.ev('closeSheet()'); p.wait(500); c(f'{n}:   … and shares what was typed',p.ev("document.querySelector('#more .words').value")=='half a thought'); p.ev("(()=>{const n=document.querySelector('#more .words');n.value='';n.oninput()})()")
            c(f'{n}: no page errors',not [e for e in p.errors if 'load resource' not in e],p.errors)
            if home: p.c.close()
        # only whoever asks, and nothing is kept
        kept=open(s.home+'/settings.json').read()+json.dumps(s.state); c('nothing of it is in the settings or among the events',not any(w in kept for w in ('Grüße','dQw4w9','hunter2','from the sheet')) and 'clip-in' in kept and 'clip-out' in kept)
        w,k=s.join('Second'); s.set(clip={'text':'not for you'}); s.clear(); safe.ev("go('more')"); safe.g.locator('#more '+OUT).scroll_into_view_if_needed(); safe.wait(200); safe.tap('#more '+OUT,hold=90); safe.wait(300); w.s.settimeout(.4); got=[]
        try:
            while True: got.append(w.recv())
        except Exception: pass
        c('the other phone gets nothing of it',got and not any(b'not for you' in d for o,d in got),got[:3]); w.close()
        def code(path,data=None):
            try: return OPEN.open(urllib.request.Request(s.base+path,data=data),timeout=5).status
            except urllib.error.HTTPError as e: return e.code
        c('without a connection of its own nobody gets in',[code('/clip'),code('/clip?s=wrong'),code('/clip?s=wrong&k=t',b'x')]==[403]*3)
        t=safe.ev("way.src('/x').then(u=>u.split('s=')[1])"); c('the PC keeps to its limits by itself',[code(f'/clip?s={t}&k=t',b'x'*1_100_000),code(f'/clip?s={t}&k=i',b'x'*(21<<20)),code(f'/clip?s={t}&k=i',b'no picture'),code(f'/clip?s={t}&k=t',b'\xff\xfe')]==[413,413,500,500] and clip()==['text','not for you']); b.close()
    # Without https somebody has to press and hold in the box. The keyboard comes up under it, late on a slow phone, and leaves little room.
    from test_layout import KBD
    with Server(2766) as s, sync_playwright() as pw:
        for w,h,kb in ((375,629,302),(375,812,336),(320,454,253),(360,560,240)):
            p=Phone(pw,s,size=dict(width=w,height=h),safe=dict(top=0,bottom=0,left=0,right=0),standalone=False).on(); p.wait(2300); p.ev("closeSheet();go('more');0"); p.wait(400); p.ev("pasteHere($('more'))"); p.wait(1100); p.ev(f"({KBD})({kb});0"); p.wait(400)
            at=p.ev("(()=>{const r=document.querySelector('.drop').getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return [Math.round(r.top),Math.round(r.bottom),!!e&&!!e.closest('.drop')]})()"); c(f'{w} by {h}, a keyboard of {kb}: the box to paste into is in sight',at[2] and at[0]>=60 and at[1]<=h-kb,at); p.close()
    c.end()
if __name__=='__main__': main()
