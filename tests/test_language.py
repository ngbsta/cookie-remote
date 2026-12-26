"""Languages: which one the phone and the window start in, that a choice on either side changes both and every other phone, and that a switch leaves nothing behind in the old one, not even in the list of events."""
import re
from common import *
from client import Ws
from test_layout import F, A, LANGS, PCS
c=Check()
WIN={'cs':0x405,'de':0xc07,'en':0x809,'es':0x80a,'fr':0xc0c,'pl':0x415,'sk':0x41b,'tr':0x41f}
# Everything the page says: what can be seen, what is hidden for now, and what a screen reader would read out.
SAYS="""(()=>{const o=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode())if(!n.parentElement.closest('script,style,#fps,#ms')&&n.data.trim())o.push(n.data.trim());
document.querySelectorAll('[aria-label],[placeholder],[aria-valuetext]').forEach(e=>['aria-label','placeholder','aria-valuetext'].forEach(a=>{const v=e.getAttribute(a);if(v)o.push(a+': '+v)}));return o})()"""
PLACES=[('touchpad',"0",None),('typing',"openType()",None),('typing without autocorrect',"S.corr=false;openType()",None),('player, empty',"go('play')",None),('film',"go('play')",F),('song',"go('play')",A),
 ('shortcuts',"go('more');ups=[{n:'a.jpg',s:'ok',p:1},{n:'b.pdf',s:'go',p:.62},{n:'c.mov',s:'bad',why:'upFull',p:0},{n:'d.mov',s:'wait',p:0}];drawUps()",None),('timer',"on.power({p:{do:'off',timer:true,left:3599000}})",None),('settings',"settings()",None),('themes',"looks()",None),('power',"powerSheet()",None),('new favourite',"editFav(-1)",None),('favourite',"editFav(1)",None),('shortcuts next to the screen',"on.moreSheet()",None),
 ('screen',"store.set('hints',9);go('scr')",None),('no screen',"store.set('hints',9);go('scr');ask({t:'view',on:false});on.noscreen()",None),
 ('unreachable',"clearTimeout(again);drop();state('off')",None),('PC asleep',"clearTimeout(again);drop();state('off','sleep')",None),('pairing',"clearTimeout(again);drop();state('pair')",None),('wrong code',"clearTimeout(again);drop();state('pair','',{fault:'codeNo'})",None),('too many tries',"clearTimeout(again);drop();blocked(3600)",None),
 ('the menu under Connected',PCS+"way.pcs=off.at.pcs;connMenu(true)",None)]
# The screen without a connection, whatever the reason, with a list of other PCs on it.
PLACES+=[(f'no connection: {w}',f"clearTimeout(again);drop();{PCS}state('off','{w}')",None) for w in 'late ended used gone refused net hub busy faroff direct oldPc oldPhone fake key ask box'.split()]+[('no connection: waiting for approval',f"clearTimeout(again);drop();{PCS}state('off','asks',{{n:'8888',stop(){{}}}})",None),('no connection: another code',f"clearTimeout(again);drop();{PCS}state('pair','',{{back:true}})",None)]
with Server(2796) as s, sync_playwright() as pw:
    # ---- a switch on the phone changes everything ----
    b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
    def phone(lang,**k): return Phone(pw,s,lang=lang,browser=b,scale=1,**k)
    for name,js,now in PLACES:
        s.set(now=now); wrong=[]
        def there(p): p.ev(f"void(()=>{{{js}}})()"); p.wait(700 if now or 'creen' in name else 120)
        p=phone('tr').on(); there(p)
        for l in LANGS:
            f=phone(l).on(); there(f); p.ev(f"on.lang({{v:'{l}'}})"); p.wait(60)
            x,y=p.ev(SAYS),f.ev(SAYS); x,y=[[re.sub(r'\d{4}','#',i) for i in z] for z in (x,y)]; d=[(i,j) for i,j in zip(x,y) if i!=j and not re.search(r'fps|\d:\d\d|\d+ s\b',i)]
            if len(x)!=len(y) or d: wrong.append((l,len(x),len(y),d[:3]))
            f.c.close()
        c(f'switching on {name}: nothing stays in the old language',not wrong,wrong[:3]); c(f'  … without a page error',not [e for e in p.errors if 'net::' not in e and 'WebSocket' not in e],p.errors[:2]); p.c.close()
    s.set(now=None)
    # ---- the first language of a new phone ----
    for loc,want in (('cs-CZ','cs'),('sk','sk'),('de-AT','de'),('fr-CA','fr'),('es-MX','es'),('pl-PL','pl'),('tr-TR','tr'),('it-IT','en'),('ja','en')):
        p=phone(loc).on(); c(f'phone in {loc} starts in {want}',p.ev('LANG')==want and s.state.get('lang')=='en',p.ev('LANG')); p.c.close()
    p=phone('it-IT'); p.c.add_init_script("Object.defineProperty(navigator,'languages',{value:['it-IT','it','sk-SK','en']})"); p.g.reload(); p.on(); c('the second language of the phone counts too',p.ev('LANG')=='sk',p.ev('LANG')); p.c.close()
    # ---- the list of languages in the settings ----
    p=phone('en-GB').on(); p.tap('#bset'); p.wait(450); p.g.click('#tongue'); p.wait(350)
    c('the list shows every language by its own name',p.ev("[...document.querySelectorAll('.tongues .pick')].map(e=>e.textContent)")==[json.load(open(f'{ROOT}/web/lang/{l}.json'))['name'] for l in LANGS]); c('  … and marks the current one',p.ev("[...document.querySelectorAll('.tongues .pick')].filter(e=>e.querySelector('svg')).map(e=>e.dataset.n)")==['en'])
    p.g.click('.tongues [data-n=pl]'); p.wait(300); c('choosing leads back to the settings, now in Polish',p.ev("[document.querySelector('#sheetb h2').textContent,$('tongue').textContent,document.documentElement.lang]")==['Ustawienia','Polski','pl'])
    p.g.reload(); p.on(); c('it is remembered',p.ev("[LANG,document.querySelector('#tabs [data-v=scr]').textContent]")==['pl','Ekran']); p.c.close()
    # ---- one language for everybody: chosen on a phone it changes the window and the other phones, and the other way round ----
    def until(f,sec=3):
        t=time.time()
        while time.time()-t<sec:
            if f(): return time.time()-t
            time.sleep(.01)
    W={l:json.load(open(f'{ROOT}/web/lang/{l}.json')) for l in LANGS}
    g=b.new_page(viewport=dict(width=720,height=540)); er=[]; g.on('pageerror',lambda e:er.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(300); A_=phone('en-GB').on(); B=phone('ja-JP').on(); MARK="window.__same=visits"; [q.ev(MARK) for q in (A_,B)]
    speak=lambda: (g.evaluate('LANG'),A_.ev('LANG'),B.ev('LANG'),json.load(open(f'{s.home}/settings.json'))['lang'])
    for l in ('de','tr','cs','sk','pl','es','fr','en'):
        B.ev('settings()'); A_.ev('settings()'); A_.wait(350); A_.tap('#tongue'); A_.wait(200); A_.tap(f'.tongues [data-n={l}]'); t=until(lambda:speak()==(l,)*4); g.wait_for_timeout(150); w=W[l]
        c(f'chosen on a phone, {w["name"]}: window, the other phone and the PC\'s memory',t is not None and t<.7,(t,speak())); c('  … every text of the window',g.evaluate("[document.documentElement.lang,$('langn').textContent,$('head').textContent,document.querySelector('[data-t=inbox]').textContent,$('forget').textContent]")==[l,w['name'],w['window']['on'],w['window']['inbox'],w['window']['forgetB']],g.evaluate("[$('langn').textContent,$('head').textContent]"))
        x=B.ev(SAYS); f=phone(l).on(); f.ev('settings()'); f.wait(120); y=f.ev(SAYS); d=[(i,j) for i,j in zip(x,y) if i!=j]; c('  … and the settings that are open on the other phone',len(x)==len(y) and not d,d[:3]); f.c.close()
    for l in ('fr','es','pl','sk','cs','tr','de','en'):
        g.click('#lang'); g.click(f'#langs [data-l={l}]'); t=until(lambda:speak()==(l,)*4); c(f'chosen in the window, {W[l]["name"]}: both phones',t is not None and t<.7,(t,speak()))
    c('no page was loaded again, no connection was lost',[q.ev('window.__same===visits') for q in (A_,B)]==[True,True])
    A_.ev("closeSheet();editFav(-1)"); A_.wait(200); A_.ev("$('f1').value='Okul';$('f2').value='example.org';0"); g.click('#lang'); g.click('#langs [data-l=tr]'); until(lambda:speak()==('tr',)*4); c('what was being typed is still there, under the new words',A_.ev("[$('f1').value,$('f2').value,$('fs').textContent]")==['Okul','example.org',W['tr']['phone']['saveF']],A_.ev("[$('f1').value,$('f2').value,$('fs').textContent]")); A_.ev('closeSheet()')
    import random; R=random.Random(3); bad=[]
    for i in range(12):
        x,y=R.sample(LANGS,2); s.win.send(json.dumps({'t':'lang','v':x})); time.sleep(R.random()*.02); A_.ev(f"ask({{t:'lang',v:'{y}'}});on.lang({{v:'{y}'}})"); time.sleep(.15); until(lambda:len(set(speak()))==1); bad+=[] if len(set(speak()))==1 else [(x,y,speak())]
    c('chosen on both sides at the same moment, 12 times: all agree in the end',not bad,bad); s.win.send('{"t":"lang","v":"cs"}'); until(lambda:speak()==('cs',)*4); A_.ev("ask({t:'lang',v:'xx'});ask({t:'lang',v:'../cs'});ask({t:'lang'})"); time.sleep(.3); c('an unknown one is ignored',speak()==('cs',)*4,speak())
    B.ev("clearTimeout(again);drop();state('off')"); A_.ev("ask({t:'lang',v:'sk'});on.lang({v:'sk'})"); time.sleep(.3); c('a phone that is away keeps what it had',B.ev('LANG')=='cs'); B.ev('connect()'); c('  … and changes when it is back',until(lambda:B.ev('LANG')=='sk') is not None,B.ev('LANG'))
    D=phone('ja-JP',url=s.base+'/'); c('a phone that is not paired speaks its own',D.ev('LANG')=='en'); D.c.close(); D=phone('de-DE').on(); c('one that is new here speaks what everybody speaks',D.ev('LANG')=='sk',D.ev('LANG')); D.c.close(); c('no page errors',not er+[e for q in (A_,B) for e in q.errors if 'net::' not in e and 'WebSocket' not in e],(er,A_.errors,B.errors)); A_.c.close(); B.c.close(); g.close()
    # ---- the window: all languages, the events with it, and phones that follow ----
    g=b.new_page(viewport=dict(width=720,height=540)); er=[]; g.on('pageerror',lambda e:er.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(300); c('the window starts in the language that was chosen last',g.evaluate('LANG')=='sk')
    follows=phone('en-GB').on()
    ID=[k[2:] for k in json.load(open(f'{ROOT}/web/lang/en.json'))['window'] if k.startswith('e:')]; args={'timer-on':['95'],'file-failed':['a.jpg','x'],'send-later':['Zed','a.jpg'],'send-there':['a.jpg','Zed'],'send-bad':['a.jpg','gone'],'file':['a.jpg','Zed'],'link':['a.b','Zed']}
    s.set(events=[[i,args.get(i,['Zed'])] for i in ID]); g.wait_for_timeout(300); c('every kind of event is in the list',g.evaluate("document.querySelectorAll('#log div').length")>=len(ID),g.evaluate("document.querySelectorAll('#log div').length"))
    for l in LANGS:
        g.click('#lang'); g.click(f'#langs [data-l={l}]'); g.wait_for_timeout(250); w=json.load(open(f'{ROOT}/web/lang/{l}.json'))
        say=lambda k,a:re.sub(r'%(\d)',lambda m:a[int(m[1])-1],w['window'][k]).replace('Wi-Fi','Wi-\u2060Fi'); hrs=(w['both']['hours'].replace('%1','1')+' '+w['both']['mins'].replace('%1','35')).replace(' ','\u00a0').replace('\u00a0'+w['both']['mins'].replace('%1','35').replace(' ','\u00a0'),' '+w['both']['mins'].replace('%1','35').replace(' ','\u00a0'))
        want=[say('e:'+i,[hrs] if i=='timer-on' else args.get(i,['Zed'])) for i in ID]; have=g.evaluate("[...document.querySelectorAll('#log div span')].map(e=>e.textContent)"); lost=[x for x in want if x not in have]
        c(f'window in {l}: every event is in it',not lost,(lost[:2],have[:2])); c(f'  … and the rest too',g.evaluate("[document.documentElement.lang,$('langn').textContent,$('head').textContent,document.querySelector('[data-t=inbox]').textContent]")==[l,w['name'],w['window']['on'],w['window']['inbox']],g.evaluate("[document.documentElement.lang,$('langn').textContent,$('head').textContent]"))
    follows.g.reload(); c('it is known at once the next time, before there is a connection',follows.ev('LANG')==LANGS[-1],follows.ev('LANG'))
    # ---- the list in the window by keyboard and mouse ----
    st=lambda:g.evaluate("[$('langs').hidden,$('lang').getAttribute('aria-expanded'),(document.activeElement.dataset||{}).l||document.activeElement.id]")
    g.focus('#lang'); g.keyboard.press('Enter'); c('Enter opens the list on the current language',st()==[False,'true',LANGS[-1]],st()); g.keyboard.press('ArrowUp'); g.keyboard.press('ArrowLeft'); c('arrows move in it',st()[2]==LANGS[-4],st()); g.keyboard.press('Escape'); c('Esc closes it',st()==[True,'false','lang'],st())
    g.click('#lang'); g.mouse.click(600,500); c('a click elsewhere closes it',st()[0],st()); g.click('#lang'); g.keyboard.press('Home'); g.keyboard.press('Enter'); g.wait_for_timeout(200); c('Enter takes the focused one',st()[0] and g.evaluate('LANG')==LANGS[-1],st())
    c('no page errors in the window',not er,er); cfg=json.load(open(f'{s.home}/settings.json')); c('the choice is saved',cfg['lang']==LANGS[-1],cfg['lang']); b.close()
# ---- the window without a choice follows Windows; a file from the setup that holds nothing but the language is enough ----
for l,i in WIN.items():
    with Server(2797,env={'COOKIMOTE_LANGID':str(i)}) as s: w=Ws('127.0.0.1',2797,path='/pcws?t='+s.info['pc'],auth=False); v=w.json(); c(f'Windows number {i:#x}: the window is in {l}',v['lang']==l,v['lang']); c('  … and no choice is made up',json.load(open(f'{s.home}/settings.json'))['lang']=='') if l=='de' else 0
import tempfile
h=tempfile.mkdtemp(); open(h+'/settings.json','w').write('{"lang":"cs"}')
with Server(2797,home=h) as s, sync_playwright() as pw:
    w=Ws('127.0.0.1',2797,path='/pcws?t='+s.info['pc'],auth=False); v=w.json(); j=json.load(open(h+'/settings.json')); c('setup chose Czech: window in Czech, everything else as new',v['lang']=='cs' and 'devices' in j and len(j['favs'])==3 and not v['paired'],(v['lang'],j))
    p=Phone(pw,s,lang='de-DE').on(); c('setup chose Czech: a new phone starts in Czech too',p.ev('LANG')=='cs',p.ev('LANG')); p.close()
# ---- before 3.0 every phone could have a language of its own ----
for pc,phone_,want in (('','fr','fr'),('cs','fr','cs'),('','','de')):
    h=tempfile.mkdtemp(); open(h+'/settings.json','w').write(json.dumps({'key':'abcdefghijkmnpqrstuvwxyz23','lang':pc}))
    with Server(2797,home=h) as s, sync_playwright() as pw:
        p=Phone(pw,s,lang='de-DE',url=s.base+'/#k=abcdefghijkmnpqrstuvwxyz23&s='+urllib.parse.quote(json.dumps({'lang':phone_}))).on(); p.wait(300); k=json.load(open(h+'/settings.json'))['lang']; c(f'updated: "{pc}" chosen on the PC, "{phone_}" on the phone: both speak {want}',p.ev('LANG')==want and k==(pc or phone_) and s.state['lang']==(k or 'en') and not p.ev("store.get('s',{}).lang"),(p.ev('LANG'),k,s.state['lang'])); p.close()
c.end()
