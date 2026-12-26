"""Themes: one for everybody, changed from either side while everything goes on, kept by the PC, and every key stays where it always was."""
import hashlib, io, random
from common import *
from client import Ws
from test_layout import SIZES, side
from PIL import Image
import numpy as np
C='/tmp/ck-cover.jpg'; Image.new('RGB',(640,360),'#c8553d').save(C)
SKINS=THEMES
ONLY=[a for a in sys.argv[1:] if a in [z[0] for z in SIZES]]      # some phones instead of all
FILM=dict(src='c',list=[['c','Chrome']],app='Chrome',title='Midnight on the Orient',by='Netflix',album='',play=True,pos=2472000,dur=7421000,rate=1.0,seek=True,next=True,prev=True,rates=True,mix=None,loop=None,art=C)
SONG=dict(FILM,src='s',list=[['s','Spotify'],['c','Chrome']],app='Spotify',title='Slow Boat to the Harbour (Acoustic, 2024 Mix)',by='Shoreline Cinema',album='Night Train',pos=63000,dur=214000,mix=True,loop=1,rates=False)
def window(b,s,h=585,scale=1):
    g=b.new_page(viewport=dict(width=720,height=h),device_scale_factor=scale); g.errors=[]; g.on('pageerror',lambda e:g.errors.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(500); return g
# a page that was not loaded again, with the connection it had: the phone counts them, the window has just the one
MARK="typeof visits==='undefined'?ws.__same=1:window.__same=visits"; STAYED="typeof visits==='undefined'?ws.__same===1:window.__same===visits"
def kept(s): return json.load(open(s.home+'/settings.json')).get('skin')

def both_ways(pw,c):
    """Two phones and the window. Nobody is reloaded, nobody loses the connection."""
    with Server(2770) as s:
        b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); g=window(b,s); A=Phone(pw,s,browser=b).on(); B=Phone(pw,s,size=dict(width=430,height=932),browser=b,lang='tr').on(); every=(lambda js:g.evaluate(js),A.ev,B.ev)
        for f in every: f(MARK)
        look=lambda: [f("[SKIN,THEMES.map(k=>k.id).filter(k=>document.documentElement.classList.contains(k))].join()") for f in every]; all_=lambda n: look()==[f'{n},{n}']*3
        c('starts in Milk',all_('milk') and kept(s) in (None,'milk'),look())
        for n in ('oven','pixel','milk','pixel'): g.click('#worn'); g.click(f'#skins [data-look={n}]'); t=until(lambda:all_(n)); c(f'window chooses {n}: both phones wear it at once',t is not None and t<.7,(t,look()))
        c('kept by the PC',kept(s)=='pixel',kept(s))
        A.ev('settings()'); A.wait(450); A.tap('#worn'); A.wait(300)
        for n in ('milk','oven','pixel','oven'): A.tap(f'#sheetb [data-look={n}]'); t=until(lambda:all_(n)); c(f'phone chooses {n}: window and the other phone wear it at once',t is not None and t<.7,(t,look()))
        c('the list stays open and shows the choice',A.ev("app.classList.contains('sheet')") and A.ev("$('sheetb').querySelector('[aria-checked=true]').dataset.look")=='oven' and g.evaluate("document.querySelector('#skins [aria-checked=true]').dataset.look")=='oven'); A.ev('settings()'); B.ev('settings()'); B.wait(300); names=lambda: [g.inner_text('#worn')]+[f("document.querySelector('#sheetb #worn').textContent") for f in (A.ev,B.ev)]; c('and its name, in the language of each',names()==['Oven','Oven','Fırın'],names()); s.wear('milk'); until(lambda:all_('milk')); c('the name changes along',names()==['Milk','Milk','Süt'],names()); s.wear('oven'); until(lambda:all_('oven')); A.ev('closeSheet()'); B.ev('closeSheet()')
        R=random.Random(5); bad=[]
        for i in range(14):      # both sides at the same moment
            x,y=R.sample(SKINS,2); js=f"ask({{t:'skin',v:'{y}'}});dress('{y}')"
            if i&1: s.win.send(json.dumps({'t':'skin','v':x})); time.sleep(R.random()*.02); A.ev(js)
            else: A.ev(js); time.sleep(R.random()*.02); s.win.send(json.dumps({'t':'skin','v':x}))
            if i%3==0: B.ev(f"ask({{t:'skin',v:'{R.choice(SKINS)}'}})")
            time.sleep(.15); until(lambda:all_(kept(s))); k=kept(s)
            if not all_(k): bad.append((x,y,k,look()))
        c('changed on both sides at the same moment, 14 times: all agree in the end',not bad,bad)
        for i in range(24): s.win.send(json.dumps({'t':'skin','v':SKINS[i%3]})); time.sleep(.02)
        s.win.send(json.dumps({'t':'skin','v':'oven'})); c('many changes in a row',until(lambda:all_('oven')) is not None,look())
        s.win.send(json.dumps({'t':'skin','v':'velvet'})); A.ev("ask({t:'skin',v:'../milk'})"); time.sleep(.3); c('an unknown theme is ignored',all_('oven') and kept(s)=='oven',look())
        c('no page was loaded again, no connection was lost',[f(STAYED) for f in every]==[True]*3)
        # a phone that comes later, and one that was away
        D=Phone(pw,s,browser=b); D.on(); c('a phone that comes later wears it',D.ev('SKIN')=='oven'); D.ev("window.__same=1;clearTimeout(again);drop();state('off');0"); s.wear('pixel'); D.wait(200); c('without a connection it keeps what it had',D.ev('SKIN')=='oven'); D.ev('connect()'); D.g.wait_for_selector('#app.on'); D.wait(60); c('back again it changes at once, without a new page',D.ev("SKIN+window.__same")=='pixel1',D.ev('SKIN'))
        c('no page errors',not [e for p in (A,B,D) for e in p.errors if 'net::' not in e and 'WebSocket' not in e]+g.errors,(A.errors,B.errors,D.errors,g.errors)); b.close()

def goes_on(pw,c):
    """What runs, runs on: the film, the keyboard, the live screen, a file on its way, a finger on the glass."""
    with Server(2771,env={'COOKIMOTE_DESK':'/tmp/desk.bgra'} if os.path.exists('/tmp/desk.bgra') else {}) as s:
        p=Phone(pw,s).on(); p.ev(MARK); turn=['oven','pixel','milk']
        def others(ms=700):
            for n in turn: s.wear(n); p.wait(ms)
        s.set(now=FILM); p.ev("go('play')"); p.wait(1200); p.ev("window.__src=$('cov').src;0"); s.clear(); a=p.ev('playPos()'); t=time.time(); others(); d=p.ev('playPos()')-a-(time.time()-t)*1000; c('the film goes on, nothing is sent to it',abs(d)<400 and s.log()==[] and p.ev("P.play&&$('cov').src===window.__src"),(d,s.log()))
        p.ev("go('pad');openType()"); p.wait(200); s.set(text='',clear=1); ed="(x=>{const e=document.activeElement;e.setRangeText(x,e.value.length,e.value.length,'end');e.dispatchEvent(new InputEvent('input',{inputType:'insertText',data:x,bubbles:true}))})"
        p.ev(f"window.__blur=0;$('tc').addEventListener('blur',()=>window.__blur++);{ed}('one ')")
        for i,n in enumerate(turn): s.wear(n); p.wait(120); p.ev(f"{ed}('{i} ')"); p.wait(500)
        p.wait(200); c('the keyboard stays open and every letter arrives',p.ev("[document.activeElement.id,window.__blur,$('tc').value.replace(/\u200b/g,'').trim()]")==['tc',0,'one 0 1 2'] and s.get()['text']=='one 0 1 2 ',(p.ev("[document.activeElement.id,window.__blur,$('tc').value]"),s.get()['text'])); p.ev('closeType()')
        p.ev("store.set('hints',9);go('scr')"); s.set(anim=1); p.wait(1500); s.clear(); gaps=[]; last=p.ev('picture.drawn'); t=time.time()
        for n in turn:
            s.wear(n); e=time.time()+.9
            while time.time()<e:
                p.wait(25); k=p.ev('picture.drawn')
                if k!=last: last=k; t=time.time()
                gaps.append(time.time()-t)
        s.set(anim=0); c('the live screen keeps running',max(gaps)<.5 and p.ev("S.view==='scr'&&$('smsg').hidden") and not [x for x in s.log() if x=='view'],max(gaps)); p.ev("go('more')"); p.wait(200)
        f=os.urandom(24_000_000)
        with p.g.expect_file_chooser() as fc: p.g.locator('[data-f=f]').click()
        fc.value.set_files([{'name':'film.bin','mimeType':'application/octet-stream','buffer':f}])
        for i in range(9): s.wear(turn[i%3]); p.wait(60)
        p.until("ups.length===1&&ups[0].s==='ok'",20000); c('a file on its way arrives unchanged',hashlib.md5(open(s.home+'/Downloads/Cookimote/film.bin','rb').read()).digest()==hashlib.md5(f).digest())
        p.ev("go('pad')"); p.wait(900); s.clear(); p.touch('touchStart',[(80,300)]); p.wait(20); n=[]
        for i in range(1,56):
            p.touch("touchMove",[(80+i*4,300+i)]); p.wait(16)
            if i%15==0: s.wear(turn[i//15-1]); n.append(len(s.log('move')))
        p.touch('touchEnd',[]); l=s.log('move'); n.append(len(l)); c('a finger on its way keeps moving the pointer',len(l)>25 and all(b>a for a,b in zip(n,n[1:])),n)
        p.touch('touchStart',[(120,300)]); p.wait(700); s.wear('oven'); p.wait(300); down=s.get()['held'] if 'held' in s.get() else None; p.touch('touchEnd',[]); p.wait(200); q=s.log('button'); c('nothing is left pressed',len(q)%2==0,(q,down))
        got=[]
        for n in turn:      # the old picture is still on its way out
            p.wait(700); s.clear(); s.wear(n); p.wait(90); p.drag([(80,300,200,330)],steps=9); got.append(len(s.log('move'))>5); p.wait(700); s.clear(); s.wear(turn[turn.index(n)-1]); p.wait(90); p.tap('#keys [data-k=enter]'); p.wait(80); got.append(s.log('keys')==[[13,-13]])
        c('a finger that comes in the middle of the change is not lost',all(got),got); p.ev('looks()'); p.wait(500); l=[]
        for n in ('milk','oven','pixel','milk','pixel','oven'): p.tap(f'#sheetb [data-look={n}]'); p.wait(50); l.append(p.ev('NEXT')==n)
        c('one theme after the other, quickly',all(l) and until(lambda:p.ev('SKIN')=='oven' and s.state.get('skin')=='oven') is not None,(l,p.ev('SKIN'))); p.ev('closeSheet()')
        c('films come to their end',until(lambda:p.ev('films()')==0) is not None,p.ev('films()')); c('same page, same connection',p.ev(STAYED)); c('no page errors',not [e for e in p.errors if 'net::' not in e and 'WebSocket' not in e],p.errors); p.close()

def remembers(pw,c):
    """After a restart, after an update from a version without themes, and from the very first picture on."""
    home=tempfile.mkdtemp(prefix='cookimote-t-'); old=dict(key='abcdefghijklmnopqrstuvwxyz',lang='de',favs=[dict(name='School',icon='',url='https://example.org')],tray_note=True,paired=True); json.dump(old,open(home+'/settings.json','w'))
    s=Server(2772,home=home); c('settings of a version without themes: everything is kept, the theme is Milk',OPEN.open(s.base+'/').read().find(b'class="milk"')>0 and s.state.get('lang')=='de' and s.state.get('paired'),s.state.get('lang')); s.wear('pixel'); time.sleep(.2); j=json.load(open(home+'/settings.json')); w=Ws('127.0.0.1',s.port,old['key']); c('and still after a theme was chosen',j['skin']=='pixel' and j['lang']=='de' and j['tray_note'] and j['favs'][0]['name']=='School' and w.info['skin']=='pixel',j); w.close(); s.p.kill(); s.p.wait()
    for n in ('pixel','oven'):
        s=Server(2772,home=home); c(f'{n} after a restart',s.state.get('skin')==n or until(lambda:s.state.get('skin')==n) is not None,s.state.get('skin'))
        for what,url in (('phone',s.base+'/#k='+s.key),('window',s.base+'/pc?t='+s.info['pc'])):
            b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); x=b.new_context(viewport=MINI if what=='phone' else dict(width=720,height=585)); x.add_init_script("window.__seen=[];const f=()=>{const e=document.documentElement;if(e)window.__seen.push([e.className,document.body?getComputedStyle(document.body).backgroundColor:'']);if(window.__seen.length<90)requestAnimationFrame(f)};requestAnimationFrame(f)")
            g=x.new_page(); g.goto(url); g.wait_for_timeout(1700); l=g.evaluate('window.__seen'); milk=[i for i,v in enumerate(l) if n not in v[0].split() or v[1]=='rgb(18, 28, 70)']; c(f'{what} opens in {n}, not one picture in another theme',len(l)>20 and not milk,(len(l),milk[:5],l[:2])); b.close()
        s.wear('oven'); time.sleep(.2); s.p.kill(); s.p.wait()
    shutil.rmtree(home,ignore_errors=True)

BOX="""()=>{const o={};let n={};for(const e of document.querySelectorAll('button,#seek,.vol,#pad,input,textarea,.sl,.sw,#pwring')){const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(!r.width||c.visibility==='hidden'||r.bottom<0||r.top>innerHeight)continue;const k=(e.closest('#more,#sheetb')?'list ':'')+(e.id||e.dataset.k||e.dataset.x||e.dataset.v||e.dataset.do||e.className||e.tagName);n[k]=(n[k]||0)+1;o[k+(n[k]>1?'#'+n[k]:'')]=[r.left,r.top,r.width,r.height].map(v=>Math.round(v*10)/10)}return o}"""
def places(pw,c):
    """Every key of the panel, the tabs, the bars and the fields in the same place and of the same size, but for a theme that brings a layout of its own. Words are wider or narrower in other letters, so the little buttons that are as wide as their word may differ in width."""
    worded=lambda k: k in ('st','tleft','srcb','outb') or k.startswith(('list ','btn'))
    # The smallest phone has too little room for its words. Sideways they decide how wide a tab is, a long title without a cover pushes the bar down, and the favourites stand in two lines in Milk, half below the panel, but in one in narrower letters.
    tight={'SE 1':dict(seek=11,tleft=11,srcb=11,outb=11,**{'btn#3':60}),'SE 1 sideways':dict(pad=11,play=11,scr=11,more=11,**{'btn#3':60})}
    with Server(2773) as s:
        for name,size,safe in [(z[0]+(' sideways' if w else ''),dict(zip(('width','height'),side(z,w))),dict(top=0,left=z[5],bottom=21 if z[4] else 0,right=z[5]) if w else dict(top=z[3],left=0,bottom=z[4],right=0)) for z in SIZES for w in (False,True) if not ONLY or any(o==z[0] for o in ONLY)]:
            s.set(now=None,vol=[45,False,'Samsung TV']); p=Phone(pw,s,size=size,safe=safe,scale=1,lang='de').on(); p.ev("document.startViewTransition=undefined;store.set('hints',9)"); p.ev('Promise.all(THEMES.map(k=>bring(k.id)))'); out={}; bad={}; n=0
            for where,now,js in (('touchpad',None,"go('pad')"),('nothing playing',0,"go('play')"),('film',FILM,"0"),('song',SONG,"0"),('film without a cover',dict(FILM,art=''),"0"),('song without a cover',dict(SONG,art=''),"0"),('live stream',dict(FILM,dur=0,art=''),"0"),('shortcuts',None,"go('more')"),('screen',None,"go('scr')"),('typing',None,"go('pad');openType()"),('settings',None,"closeType();settings()"),('power',None,"closeSheet();powerSheet()")):
                if now is not None: s.set(now=now or None)
                p.ev(f"void(()=>{{{js}}})()"); p.wait(1300 if where=='screen' else 800); m=None
                for k in [t for t in SKINS if t not in OWN]:
                    p.ev(f"dress('{k}')"); p.wait(260); a=p.ev(f"($('fps').textContent='24 fps',{BOX})")
                    if k=='milk': m=a; n+=len(a); continue
                    if where in('settings','power'): continue      # these are lists of lines, and lines may be higher
                    for e in set(m)|set(a):
                        if e not in m or e not in a:
                            if not e.startswith('list '): bad[where,k,e]='missing'      # lines of a list may be just out of sight
                            continue
                        d=[round(y-x,1) for x,y in zip(m[e],a[e])]
                        if worded(e): d=[0,d[1],0,d[3]] if not e.startswith('list ') else [0]*4
                        if max(map(abs,d))>tight.get(name,{}).get(e,.6): bad[where,k,e]=d
                p.ev("dress('milk')")
            c(f'{name}: {n} keys, each in the same place and of the same size in all themes without a layout of their own',not bad,list(bad.items())[:8]); p.close()

# what changes by itself: the delay, the pictures a second, the caret
QUIET="(()=>{if(document.getElementById('quiet'))return;const e=document.createElement('style');e.id='quiet';e.textContent='#ms,#fps{visibility:hidden!important}*{caret-color:transparent!important}';document.head.appendChild(e)})()"
def alike(pw,c):
    """A page that changes its theme ends up as one that was opened in it, but for the edge of a slanted card: letters that were not ready yet, sizes that belong to the old theme, anything left behind."""
    rest=lambda now,**k: dict(now,play=False,**k); flags=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']
    PLACES=(('touchpad',None,"go('pad')"),('nothing playing',0,"go('play')"),('film',rest(FILM),"go('play')"),('song',rest(SONG),"go('play')"),('film without a cover',dict(rest(FILM),art=''),"go('play')"),('live stream',dict(rest(FILM),dur=0,art=''),"go('play')"),('shortcuts',None,"go('more')"),('settings',None,"go('pad');settings()"),('power',None,"go('pad');powerSheet()"),('typing',None,"go('pad');openType()"))
    def shot(p):
        p.ev(QUIET); im=np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int).copy(); r=p.ev("(()=>{const r=$('vol').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom].map(Math.round)})()"); im[max(0,r[1]):r[3],max(0,r[0]):r[2]]=0; return im      # flames never burn twice in the same way
    with Server(2774) as s:
        s.set(vol=[45,False,'Samsung TV']); b=pw.chromium.launch(args=flags)
        for size,safe,how in ((MINI,SAFE,'upright'),(dict(width=812,height=375),SAFEL,'sideways')):
            bad=[]
            for name,now,js in PLACES:
                s.set(now=now or None); want={}
                def three():
                    r={}
                    for n in SKINS: s.wear(n); p=r[n]=Phone(pw,s,size=size,safe=safe,scale=1,lang='de',browser=b); p.g.emulate_media(reduced_motion='reduce'); p.ev("Date.now=()=>1767225620000"); p.on(); p.ev("on.skin=()=>{};store.set('hints',9)"); p.ev(f"void(()=>{{{js}}})()")
                    return r
                def ready(l):
                    for p in l.values(): p.wait(60); p.until("SKIN===NEXT&&document.fonts.status==='loaded'&&[...document.images].every(i=>i.complete)&&!$('cov').classList.contains('old')")
                    l['pixel'].wait(1500)
                l=three(); ready(l); want={n:shot(l[n]) for n in SKINS}; [p.c.close() for p in l.values()]; l=three(); l['milk'].wait(400)
                for i in range(1,len(SKINS)):
                    for n in SKINS: l[n].ev(f"dress('{SKINS[(SKINS.index(n)+i)%len(SKINS)]}')")
                    ready(l)
                    for n in SKINS:
                        k=SKINS[(SKINS.index(n)+i)%len(SKINS)]; d=int((np.abs(shot(l[n])-want[k]).max(axis=2)>30).sum())
                        if d>40: bad.append((name,f'{n} to {k}',d))
                [p.c.close() for p in l.values()]
            c(f'{how}: a page that changed its theme looks as if it had been opened in it, {len(PLACES)} times {len(SKINS)*(len(SKINS)-1)}',not bad,bad)
        def pic(g):
            g.evaluate("$('log').textContent='';document.querySelector('#qr path').style.opacity=0")      # the code is another one every three minutes
            return np.asarray(Image.open(io.BytesIO(g.screenshot())).convert('RGB'),int)
        s.set(now=None); bad=[]; want={}; still=lambda: (lambda g:(g.emulate_media(reduced_motion='reduce'),g)[1])(window(b,s))
        for state in ('waiting','connected'):
            for n in SKINS:
                w=Ws('127.0.0.1',s.port,s.key,name='iPhone') if state=='connected' else None; s.wear(n); g=still(); g.wait_for_timeout(1500); want[n]=pic(g); g.close(); w and w.close()
            for n in SKINS:
                s.wear(n); w=Ws('127.0.0.1',s.port,s.key,name='iPhone') if state=='connected' else None; g=still()
                for k in [x for x in SKINS if x!=n]:
                    s.wear(k); g.wait_for_timeout(1500); d=int((np.abs(pic(g)-want[k]).max(axis=2)>30).sum())
                    if d>40: bad.append((state,f'{n} to {k}',d))
                g.close(); w and w.close()
        c('and so does the window',not bad,bad); b.close()

def turns(pw,c):
    """A phone that is turned shows what one that was held like that from the start shows."""
    side_=(dict(width=812,height=375),SAFEL); up=(MINI,SAFE)
    def shot(p): p.ev(QUIET); im=np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int).copy(); r=p.ev("(()=>{const r=$('vol').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom].map(Math.round)})()"); im[max(0,r[1]):r[3],max(0,r[0]):r[2]]=0; return im
    with Server(2779) as s:
        s.set(vol=[45,False,'Samsung TV']); b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
        def opened(z,js): p=Phone(pw,s,size=z[0],safe=z[1],scale=1,lang='de',browser=b); p.g.emulate_media(reduced_motion='reduce'); p.ev("Date.now=()=>1767225620000"); p.on(); p.ev("store.set('hints',9)"); p.ev(f"void(()=>{{{js}}})()"); return p
        for n in ('oven','pixel'):
            s.wear(n); bad=[]
            for name,now,js in (('touchpad',None,"go('pad')"),('film',dict(FILM,play=False),"go('play')"),('song',dict(SONG,play=False),"go('play')"),('nothing playing',0,"go('play')"),('shortcuts',None,"go('more')"),('power',None,"go('pad');powerSheet()")):
                s.set(now=now or None)
                for a,z in ((up,side_),(side_,up)):
                    p=opened(a,js); q=opened(z,js); p.wait(900); p.cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':z[1]}); p.g.set_viewport_size(z[0]); p.ev("dispatchEvent(new Event('resize'));0"); p.wait(1500); d=int((np.abs(shot(p)-shot(q)).max(axis=2)>30).sum()); p.c.close(); q.c.close()
                    if d>500: bad.append((name,'to sideways' if z is side_ else 'to upright',d))      # a few stars may stand elsewhere
            c(f'{n}: a phone that is turned looks as if it had been held like that all the time',not bad,bad)
        b.close()

def dies(pw,c):
    """A page that dies while its change is filmed comes back in the new theme, and after the second time there are no films any more."""
    with Server(2778) as s:
        p=Phone(pw,s,scale=1).on(); seen=[]
        for n in ('oven','pixel','oven'):
            p.ev("window.__f=0;document.startViewTransition=f=>{window.__f++;f();const never=new Promise(()=>{});return {ready:never,finished:never,skipTransition(){}}};0"); s.wear(n); until(lambda:p.ev('SKIN')==n); seen.append((p.ev('SKIN'),p.ev('window.__f'))); p.g.reload(); p.on()
        c('a page that dies while it is filmed changes without a film from the third time on',seen==[('oven',1),('pixel',1),('oven',0)] and p.ev('SKIN')=='oven',seen); p.close()

def camera(im,k):
    """The window as a phone's camera sees it from the sofa: from the side, a little out of focus, in a dim room, with noise."""
    import cv2
    a=np.asarray(im.convert('RGB'))[...,::-1].copy(); a=cv2.copyMakeBorder(a,*[a.shape[0]//7]*4,cv2.BORDER_CONSTANT,value=(38,30,26)); h,w=a.shape[:2]; r=np.random.RandomState(k); q=np.float32([[0,0],[w,0],[w,h],[0,h]]); m=cv2.getPerspectiveTransform(q,q+np.float32(r.uniform(-.09,.09,(4,2))*[w,h])); a=cv2.warpPerspective(a,m,(w,h),borderValue=(20,20,20)); a=cv2.GaussianBlur(a,(0,0),1.1); return np.clip(a*r.uniform(.45,.8)+r.normal(6,7,a.shape),0,255).astype(np.uint8)
def code(pw,c):
    import cv2
    b=pw.chromium.launch(args=['--no-proxy-server'])
    with Server(2774) as s:
        for n in SKINS:
            s.wear(n)
            for h,z in ((585,1),(585,1.5),(585,2),(460,2)):
                g=window(b,s,h,z); g.wait_for_timeout(500); im=Image.open(io.BytesIO(g.screenshot())); read=lambda v:s.info['link'] in [d().detectAndDecode(v)[0] for d in (cv2.QRCodeDetector,cv2.QRCodeDetectorAruco)]; plain=read(np.asarray(im.convert('RGB'))[...,::-1].copy()); big=im if z>=2 else im.resize((1440,round(1440*im.height/im.width)),Image.LANCZOS); seen=[read(camera(big,k)) for k in range(6)]; c(f'{n}, {h} high at {z:g}x: the code is read, also by a camera',plain and all(seen),(plain,seen)); g.close()
    b.close()

COUNT="window.__n=0;for(const k of ['clearRect','putImageData','drawImage','fillRect']){const f=CanvasRenderingContext2D.prototype[k];CanvasRenderingContext2D.prototype[k]=function(...a){window.__n++;return f.apply(this,a)}};0"
HID="Object.defineProperty(document,'hidden',{get:()=>%s,configurable:true});document.dispatchEvent(new Event('visibilitychange'))"
# how much of the page still looks like the old theme after each picture that is painted
RIPPLE="""(js)=>new Promise(done=>{const e=[...document.querySelectorAll('body *')].filter(x=>x.checkVisibility()&&!x.closest('svg,canvas')),snap=()=>e.map(x=>{const c=getComputedStyle(x);return c.color+c.fontSize+c.backgroundColor+c.fontFamily}),was=SKIN,l=[],t=performance.now();const f=()=>{if(SKIN!==was)l.push(snap());if(performance.now()-t<900)requestAnimationFrame(f);else done(l.slice(0,-1).map(s=>s.filter((v,i)=>v!==l[l.length-1][i]).length))};
if(js)dress(js);else document.querySelector('#skins [aria-checked=false]').click();f()})"""
def rests(pw,c):
    """Nobody looks: nothing is drawn. And with "Reduce Motion" the picture stands still."""
    with Server(2775) as s:
        for n in ('oven','pixel'):
            s.wear(n); s.set(now=FILM,vol=[45,False,'TV']); p=Phone(pw,s); p.ev(COUNT); p.on(); p.ev("store.set('hints',9);go('play')"); p.wait(1500); drawn=lambda ms:(p.ev('window.__n=0'),p.wait(ms),p.ev('window.__n'))[2]
            a=drawn(1000); c(f'{n}: draws while it is looked at',a>20,a); p.ev(HID%'true'); p.wait(300); a=drawn(1500); c(f'{n}: draws nothing while the phone sleeps',a==0,a); p.ev(HID%'false'); p.g.wait_for_selector('#app.on'); p.wait(600); a=drawn(1000); c(f'{n}: goes on afterwards',a>20,a)
            p.ev("go('scr')"); p.wait(1500); a=p.ev("(()=>{const o=document.getAnimations().filter(a=>a.playState==='running'&&/^ov/.test(a.animationName)&&a.effect.getComputedTiming().iterations===Infinity&&a.effect.target.checkVisibility()).length;return o})()"); q=drawn(1500); c(f'{n}: the scene rests behind the live screen',q<80 and a==0,(q,a))      # pictures of the screen itself are drawn too
            p.close(); s.set(now=dict(FILM,play=False)); p=Phone(pw,s); p.g.emulate_media(reduced_motion='reduce'); p.on(); same=[]
            for v in ('play','pad','more'):
                p.ev(f"go('{v}')"); p.wait(1800); shot=lambda: np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int); moved=[]
                for _ in range(3):      # what moves, moves every time; a slow machine may still have been busy with the page before
                    x=shot(); p.wait(2600); d=np.abs(x-shot()).max(axis=2); d[150:330,300:]=0; moved.append(int((d>24).sum()))      # the time of the connection may change
                    if not moved[-1]: break
                same.append(min(moved))
            c(f'{n}: stands still with "Reduce Motion"',max(same)==0,same); p.ev("go('play')"); p.wait(1500); see=lambda: np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int)[330:690]; x=see(); p.ev(f"scrub={FILM['dur']}*.95;drawTime()"); p.wait(400); y=see(); p.ev("scrub=null;drawTime()"); p.wait(500); z=see(); far=lambda a,b:int((np.abs(a-b).max(axis=2)>40).sum()); c(f'{n}: and shows at once where the finger on the bar is',far(x,y)>9000 and far(x,z)<900,(far(x,y),far(x,z))); p.ev("go('more')"); t=time.time(); s.wear('milk'); c(f'{n}: and the theme changes without a film',until(lambda:p.ev("SKIN==='milk'&&!document.documentElement.getAnimations({subtree:true}).some(a=>/skin/.test(a.animationName))")) is not None); r=[max(p.ev(RIPPLE,k)) for k in (n,'milk')]; c(f'{n}: and all of the page in one go',max(r)==0,r); p.close()
        s.wear('milk'); b=pw.chromium.launch(args=['--no-proxy-server']); g=window(b,s); g.emulate_media(reduced_motion='reduce'); r=[max(g.evaluate(RIPPLE,None)) for _ in range(3)]; c('the window too',max(r)==0,r); b.close()
def room(pw,c):
    """When the page moves, the picture moves with it: typing with a keyboard that is not on the screen, a cover that goes and comes back."""
    with Server(2777) as s:
        for n in ('oven','pixel'):
            s.wear(n); p=Phone(pw,s,scale=1).on(); p.wait(500); full=lambda: p.ev("Math.abs(document.querySelector('#ov-hob .print svg').getBoundingClientRect().height-$('ov-hob').getBoundingClientRect().height)<1") if n=='oven' else (lambda i,y:bool(i[y-14:y-10,10:360,0].mean()>i[y-14:y-10,10:360,2].mean()+8))(np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int),round(p.ev("$(app.classList.contains('typing')?'type':'deck').getBoundingClientRect().top")))
            a=full(); p.ev('openType()'); p.wait(700); b=full(); p.ev('closeType()'); p.wait(150); d=full(); c(f'{n}: the picture has the size of its room while typing without a keyboard on the screen',a and b and d,(a,b,d))
            p.g.emulate_media(reduced_motion='reduce'); rest=dict(FILM,play=False); see=lambda: np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int)[115:]; p.ev("go('play')")
            for i in (rest,dict(rest,art=''),rest): s.set(now=i); p.wait(1300)
            x=see(); p.ev("skinSay('size')"); p.wait(300); d=int((np.abs(x-see()).max(axis=2)>30).sum()); c(f'{n}: and when a cover comes back',d==0,d); p.close()
        gone=set(); p=Phone(pw,s,scale=1); p.g.route('**/theme/*/pics/*',lambda r: (gone.add(r.request.url.split('?')[0]),r.abort()) if r.request.url.split('?')[0] not in gone else r.continue_()); p.on(); s.set(now=FILM); s.wear('oven'); p.ev("go('play')"); p.wait(300); a=p.ev("[...document.querySelectorAll('.ov-door img')].filter(i=>i.complete&&!i.naturalWidth&&i.style.visibility!=='hidden').length"); t=until(lambda:p.ev("[...document.querySelectorAll('.ov-door img')].every(i=>i.complete&&i.naturalWidth&&i.style.visibility==='')"),6); c('a picture that did not come is asked for again, and no broken one is seen',a==0 and t is not None and len(gone)>8,(a,t,len(gone))); p.close()

def weak(pw,c):
    """A device that cannot keep up gets less of the scene, and every move of the finger still arrives. A good one gets all of it."""
    with Server(2792) as s:
        s.set(now=dict(FILM,art=''),vol=[45,False,'TV'])
        for n in ('oven','pixel'):
            s.wear(n); r=[]
            for rate in (1,20) if n=='pixel' else (1,30):
                p=Phone(pw,s).on(); p.wait(600)
                for more in (1,1.6,2.5):      # on a fast machine it takes more to be weak
                    p.cdp.send('Emulation.setCPUThrottlingRate',{'rate':rate*(more if rate>1 else 1)}); p.ev("go('play')"); p.wait(2500); p.ev("go('pad')"); s.clear(); p.wait(1500)
                    for _ in range(8): p.drag([(80,250,300,420)],steps=30,ms=12)
                    until(lambda:len(s.log('move'))>=232,8)
                    if rate==1 or p.ev('less')>0: break
                r.append((p.ev('less'),len(s.log('move')),p.ev("document.documentElement.className"))); p.close()
            c(f'{n}: a weak device gets less of the scene, a good one all of it',r[0][0]==0 and r[1][0]>0 and 'less' in r[1][2],r); c(f'{n}: and every move of the finger gets through',min(q[1] for q in r)>=232,r)

def grid(pw,c):
    """Pixel on displays with odd densities, as most Android phones have: every line is as many whole dots thick as the next one, and nothing is blended."""
    UA='Mozilla/5.0 (Linux; Android 15; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36'
    WHERE="(()=>{const l=[];for(const e of document.querySelectorAll('#clicks button,#keys .k,#opts .k,#thumb .t,#vol,#chips button,.fav,#sheet .btn')){const r=e.getBoundingClientRect();if(r.width&&r.height&&r.top>0&&r.bottom<=innerHeight+1&&!e.disabled&&(e.id==='seek'||e.contains(document.elementFromPoint(r.left+9,r.top+9))))l.push([e.id||e.textContent||e.className,r.left,r.top,r.right,r.bottom])}return l})()"
    MARKS="[...document.querySelectorAll('#deck .i')].filter(e=>e.checkVisibility()&&!e.closest(':disabled')&&!e.closest('button,.vol').querySelector('small')).map(e=>{const r=e.getBoundingClientRect();return [e.innerHTML.slice(9,20),r.left,r.top,r.right,r.bottom]}).filter(r=>r[3]>r[1]&&r[1]>0&&r[2]>0)"
    with Server(2791) as s:
        s.wear('pixel'); s.set(now=dict(FILM,art=''),vol=[45,False,'TV'])
        for d,w,h in ((1.5,800,1280),(2.25,480,1067),(2.625,412,915),(2.75,393,873),(2.8125,384,832),(3.5,412,892)):      # emulated ones will not do: there the browser rounds to points
            b=pw.chromium.launch(args=['--no-proxy-server',f'--force-device-scale-factor={d}',f'--window-size={w},{h}','--hide-scrollbars','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); g=b.new_context(no_viewport=True,user_agent=UA,locale='en-GB',has_touch=True).new_page(); g.add_init_script("localStorage.add=1"); g.goto(s.base+'/#k='+s.key); g.wait_for_selector('#app.on'); g.wait_for_timeout(900); bad=[]; n=0
            for v in ("go('pad')","go('play')","go('more')","powerSheet()"):
                g.evaluate(v); g.wait_for_timeout(700); m=np.asarray(Image.open(io.BytesIO(g.screenshot())).convert('RGB'),int); u=round(g.evaluate("parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u'))")*d)
                def runs(l): i=[0]+[k for k in range(1,len(l)) if (np.abs(l[k]-l[k-1])>3).any()]+[len(l)]; return [y-x for x,y in zip(i,i[1:])][1:-1]      # the first and the last one are cut off
                for name,x0,y0,x1,y1 in g.evaluate(WHERE):
                    x0,y0,x1,y1=(round(q*d) for q in (x0,y0,x1,y1)); X=x0+3*u+1; Y=y0+3*u+1; t=4*u
                    for l in (m[Y,x0-1:x0+t],m[Y,x1-t:x1+1],m[y0-1:y0+t,X],m[y1-t:y1+1,X]): n+=1; r=runs(l); bad+=[(v,name[:12],r)] if any(q%u for q in r) else []
                for name,x0,y0,x1,y1 in g.evaluate(MARKS) if v!='powerSheet()' else []:
                    q=m[round(y0*d):round(y1*d),round(x0*d):round(x1*d)]; n+=1
                    for l in (*q,*q.swapaxes(0,1)):
                        r=runs(l)
                        if any(k%u for k in r): bad.append((v,'mark '+name,r)); break
            g.evaluate("closeSheet();go('play')"); g.wait_for_timeout(500); l=g.evaluate("[...document.querySelectorAll('#px-sky,.px-vol,#pad canvas')].filter(e=>e.checkVisibility()&&e.getBoundingClientRect().width).map(e=>{const r=e.getBoundingClientRect();return [e.id||e.className,r.left,r.top,r.width,r.height,e.width,e.height]})"); n+=len(l)
            for name,x,y,ww,hh,a,e in l: bad+=[(name,x*d,y*d,ww*d/a,hh*d/e)] if abs(ww*d/a-u)>.02 or abs(hh*d/e-u)>.02 or (name=='px-sky' and x+y) else []
            c(f'{d} dots to a point: {n} edges, all on the grid of {u}',not bad,(len(bad),bad[:8])); b.close()

def folders(pw,c):
    """A theme is a folder and nothing else. Whatever it lacks is taken from the first one. And the list copes with a dozen."""
    web=tempfile.mkdtemp(prefix='cookimote-web-')+'/web'; shutil.copytree(ROOT+'/web',web); T=web+'/themes/'; os.mkdir(T+'mint'); os.mkdir(T+'mint/pics')
    put=lambda n,x: open(T+'mint/'+n,'w').write(x); put('theme.json',json.dumps({'name':{'en':'Mint','tr':'Nane'},'place':4,'bar':'#0b3b2e','frame':['#0b3b2e']}))
    put('both.css','html.mint body{background:#0b3b2e}html.mint #sheet,html.mint #deck::before,html.mint #land{background:#0f4a3a}html.mint .t,html.mint .k{background:#176a53 url(pics/leaf.webp) 50% 50%/12px no-repeat}'); put('phone.js',"let e=null;\nreturn{on(){e=document.createElement('img');e.id='leaf';e.src=picture('leaf');$('sky').append(e)},off(){if(e)e.remove();e=null}}")
    Image.new('RGB',(24,24),'#9fe8c9').save(T+'mint/pics/leaf.webp'); quiet="document.startViewTransition=undefined;store.set('hints',9);0"
    PLACES=("go('pad')","go('play')","go('more')","settings()","looks()","closeSheet();powerSheet()","closeSheet();go('pad');openType()","closeType();go('scr')"); FILMS=[None,FILM]
    def see(p,mask=True): p.ev(QUIET); im=np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'),int).copy(); return im
    with Server(2776,live=False,env={'COOKIMOTE_WEB':web}) as s:
        b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']); p=Phone(pw,s,browser=b,scale=1).on(); g=window(b,s); p.ev(quiet); names=lambda f:f("[...document.querySelectorAll('.look')].map(e=>e.textContent).join()")
        p.ev('looks()'); p.wait(300); c('a folder more, and it can be chosen on both sides',names(p.ev)==names(g.evaluate)=='Milk,Oven,Pixel,Mint,Plain',(names(p.ev),names(g.evaluate))); p.tap('#sheetb [data-look=mint]'); t=until(lambda:p.ev('SKIN')=='mint' and g.evaluate('SKIN')=='mint'); g.wait_for_timeout(300)
        c('it is worn on both sides, with its colours, its code and its picture',t is not None and p.ev("getComputedStyle(document.body).backgroundColor+$('leaf').naturalWidth+document.querySelector('meta[name=theme-color]').content")=='rgb(11, 59, 46)24#0b3b2e' and g.evaluate("getComputedStyle($('land')).backgroundColor")=='rgb(15, 74, 58)',(t,p.ev("getComputedStyle(document.body).backgroundColor")))
        c('its key picture is found from its styles too','/theme/mint/pics/leaf.webp' in p.ev("getComputedStyle(document.querySelector('.k')).backgroundImage")); bad=[]
        for now in FILMS:
            s.set(now=now)
            for js in PLACES: p.ev(f"void(()=>{{{js}}})()"); p.wait(350); bad+=[] if p.ev("SKIN==='mint'&&!!$('leaf')") else [js]
        c('it goes through all pages',not bad and not [e for e in p.errors if 'net::' not in e]+g.errors,(bad,p.errors,g.errors)); s.wear('milk'); until(lambda:p.ev('SKIN')=='milk'); c('and leaves nothing behind',not p.ev("!!$('leaf')")); p.c.close()
        # less and less of it
        for f in ('phone.js','both.css','pics/leaf.webp'): os.remove(T+'mint/'+f)
        s.set(now=dict(FILM,play=False),vol=[45,False,'TV']); bad=[]; x=Phone(pw,s,browser=b,scale=1).on(); s.wear('mint'); y=Phone(pw,s,browser=b,scale=1).on(); y.ev('SKIN'); [q.ev("on.skin=()=>{};document.startViewTransition=undefined;store.set('hints',9);dress('milk')" if q is x else quiet) for q in (x,y)]; x.wait(300)
        for js in PLACES[:5]:
            for q in (x,y): q.ev(f"void(()=>{{{js}}})()")
            y.wait(1300)
            if js=='looks()': [q.ev("document.querySelectorAll('.look .i').forEach(e=>e.remove())") for q in (x,y)]
            if js=='settings()': [q.ev("$('worn').textContent=''") for q in (x,y)]
            d=int((np.abs(see(x)-see(y)).max(axis=2)>30).sum()); bad+=[(js,d)] if d else []
        c('a folder with nothing but a name looks like Milk, point by point',y.ev('SKIN')=='mint' and x.ev('SKIN')=='milk' and not bad,(bad,x.ev('SKIN'),y.ev('SKIN'))); x.c.close(); y.c.close(); g.close()
        # more than a dozen
        for i in range(8): os.mkdir(T+f'more-{i}'); open(T+f'more-{i}/theme.json','w').write(json.dumps({'name':{'en':f'Theme with a longer name {i}'},'place':10+i}))
        for size,safe,how in ((MINI,SAFE,'upright'),(dict(width=812,height=375),SAFEL,'sideways')):
            p=Phone(pw,s,browser=b,scale=1,size=size,safe=safe).on(); p.ev(quiet); p.ev('looks()'); p.wait(500); r=p.ev("(()=>{const l=[...document.querySelectorAll('.look')],b=$('sheetb');b.scrollTop=9999;const e=l[l.length-1].getBoundingClientRect();return [l.length,b.scrollHeight>b.clientHeight,e.top>0&&e.bottom<=innerHeight,l.every(x=>x.scrollWidth<=x.clientWidth&&x.offsetHeight===l[0].offsetHeight)]})()"); p.tap('#sheetb [data-look=more-7]'); t=until(lambda:p.ev('SKIN')=='more-7'); c(f'{len(THEMES)+9} themes, {how}: the list slides and the last one can be chosen',r==[len(THEMES)+9,True,True,True] and t is not None,(r,p.ev('SKIN'))); s.wear('milk'); p.c.close()
        for h in (585,460):
            g=window(b,s,h); g.click('#worn'); g.wait_for_timeout(200); r=g.evaluate("(()=>{const l=[...document.querySelectorAll('#skins .look')],b=$('skins'),q=b.getBoundingClientRect();b.scrollTop=9999;const e=l[l.length-1].getBoundingClientRect();return [l.length,b.scrollHeight>b.clientHeight,q.top>=0&&q.right<=innerWidth&&e.bottom<=q.bottom&&e.top>=q.top,l.every(x=>x.scrollWidth<=x.clientWidth)]})()"); g.keyboard.press('ArrowUp'); [g.keyboard.press('ArrowDown') for _ in range(len(THEMES)+9)]; g.keyboard.press('Enter'); t=until(lambda:g.evaluate('SKIN')=='more-7'); c(f'{len(THEMES)+9} themes in a window {h} high: the list slides, also with the arrow keys',r==[len(THEMES)+9,True,True,True] and t is not None and g.evaluate("$('skins').hidden&&document.activeElement.id")=='worn',(r,g.evaluate('SKIN'))); s.wear('milk'); g.close()
        b.close()
    shutil.rmtree(web[:-4],ignore_errors=True); c('and none of these are in what is published',sorted(os.listdir(ROOT+'/web/themes'))==sorted(['README.md',*THEMES]),os.listdir(ROOT+'/web/themes'))
if __name__=='__main__':
    c=Check(); only=[a for a in sys.argv[1:] if a not in ONLY]
    with sync_playwright() as pw:
        for f in (both_ways,goes_on,remembers,places,alike,turns,dies,code,rests,room,weak,grid,folders):
            if not only or f.__name__ in only: print(f'-- {f.__name__}'); f(pw,c)
    c.end()
