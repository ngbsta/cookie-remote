"""Languages: which one the phone and the window start in, and that a switch leaves nothing behind in the old one, not even in the list of events."""
import re
from common import *
from client import Ws
from test_layout import F, A, LANGS
c=Check()
WIN={'cs':0x405,'de':0xc07,'en':0x809,'es':0x80a,'fr':0xc0c,'pl':0x415,'sk':0x41b,'tr':0x41f}
# Everything the page says: what can be seen, what is hidden for now, and what a screen reader would read out.
SAYS="""(()=>{const o=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode())if(!n.parentElement.closest('script,style,#fps,#ms')&&n.data.trim())o.push(n.data.trim());
document.querySelectorAll('[aria-label],[placeholder],[aria-valuetext]').forEach(e=>['aria-label','placeholder','aria-valuetext'].forEach(a=>{const v=e.getAttribute(a);if(v)o.push(a+': '+v)}));return o})()"""
PLACES=[('touchpad',"0",None),('typing',"openType()",None),('typing without autocorrect',"S.corr=false;openType()",None),('player, empty',"go('play')",None),('film',"go('play')",F),('song',"go('play')",A),
 ('shortcuts',"go('more');ups=[{n:'a.jpg',s:'ok',p:1},{n:'b.pdf',s:'go',p:.62},{n:'c.mov',s:'bad',why:'upFull',p:0},{n:'d.mov',s:'wait',p:0}];drawUps()",None),('timer',"on.power({p:{do:'off',timer:true,left:3599000}})",None),
 ('screen',"store.set('hints',9);go('scr')",None),('no screen',"store.set('hints',9);go('scr');ask({t:'view',on:false});on.noscreen()",None),
 ('unreachable',"clearTimeout(again);drop();state('off')",None),('PC asleep',"clearTimeout(again);drop();state('off','sleep')",None),('pairing',"clearTimeout(again);drop();state('pair')",None),('wrong code',"clearTimeout(again);drop();state('pair');label($('codee'),'codeNo')",None),('too many tries',"clearTimeout(again);drop();blocked(3600)",None)]
with Server(2796) as s, sync_playwright() as pw:
    # ---- a switch on the phone changes everything ----
    b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
    def phone(lang,**k): return Phone(pw,s,lang=lang,browser=b,scale=1,**k)
    for name,js,now in PLACES:
        s.set(now=now); wrong=[]
        def there(p): p.ev(f"void(()=>{{{js}}})()"); p.wait(700 if now or 'creen' in name else 120)
        p=phone('tr').on(); there(p)
        for l in LANGS:
            f=phone(l).on(); there(f); p.ev(f"S.lang='{l}';language()"); p.wait(60)
            x,y=p.ev(SAYS),f.ev(SAYS); x,y=[[re.sub(r'\d{4}','#',i) for i in z] for z in (x,y)]; d=[(i,j) for i,j in zip(x,y) if i!=j and not re.search(r'fps|\d:\d\d|\d+ s\b',i)]
            if len(x)!=len(y) or d: wrong.append((l,len(x),len(y),d[:3]))
            f.c.close()
        c(f'switching on {name}: nothing stays in the old language',not wrong,wrong[:3]); c(f'  … without a page error',not [e for e in p.errors if 'net::' not in e and 'WebSocket' not in e],p.errors[:2]); p.c.close()
    s.set(now=None)
    # ---- the list of languages in the settings ----
    p=phone('en-GB').on(); p.tap('#bset'); p.wait(450); p.g.click('#tongue'); p.wait(350)
    c('the list shows every language by its own name',p.ev("[...document.querySelectorAll('.tongues .pick')].map(e=>e.textContent)")==[json.load(open(f'{ROOT}/web/lang/{l}.json'))['name'] for l in LANGS]); c('  … and marks the current one',p.ev("[...document.querySelectorAll('.tongues .pick')].filter(e=>e.querySelector('svg')).map(e=>e.dataset.n)")==['en'])
    p.g.click('.tongues [data-n=pl]'); p.wait(300); c('choosing leads back to the settings, now in Polish',p.ev("[document.querySelector('#sheetb h2').textContent,$('tongue').textContent,document.documentElement.lang,S.lang]")==['Ustawienia','Polski','pl','pl'])
    p.g.reload(); p.on(); c('it is remembered',p.ev("[LANG,document.querySelector('#tabs [data-v=scr]').textContent]")==['pl','Ekran']); p.c.close()
    # ---- the first language of a new phone ----
    for loc,want in (('cs-CZ','cs'),('sk','sk'),('de-AT','de'),('fr-CA','fr'),('es-MX','es'),('pl-PL','pl'),('tr-TR','tr'),('it-IT','en'),('ja','en')):
        p=phone(loc).on(); c(f'phone in {loc} starts in {want}',p.ev('[LANG,S.lang]')==[want,''],p.ev('[LANG,S.lang]')); p.c.close()
    p=phone('it-IT'); p.c.add_init_script("Object.defineProperty(navigator,'languages',{value:['it-IT','it','sk-SK','en']})"); p.g.reload(); p.on(); c('the second language of the phone counts too',p.ev('LANG')=='sk',p.ev('LANG')); p.c.close()
    p=phone('de-DE',url=s.base+'/#k='+s.key+'&s='+urllib.parse.quote('{"lang":"tr"}')).on(); c('a choice made before 1.1 stays',p.ev('[LANG,S.lang]')==['tr','tr']); p.c.close()
    # ---- the window: all languages, the events with it, and phones that follow ----
    g=b.new_page(viewport=dict(width=720,height=540)); er=[]; g.on('pageerror',lambda e:er.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(300); c('the window starts in the language of Windows',g.evaluate('LANG')=='en')
    follows=phone('en-GB').on(); own=phone('en-GB').on(); own.ev("S.lang='fr';save();language()")
    ID=[k[2:] for k in json.load(open(f'{ROOT}/web/lang/en.json'))['window'] if k.startswith('e:')]; args={'timer-on':['95'],'file-failed':['a.jpg','x']}
    s.set(events=[[i,args.get(i,['Zed'])] for i in ID]); g.wait_for_timeout(300); c('every kind of event is in the list',g.evaluate("document.querySelectorAll('#log div').length")>=len(ID),g.evaluate("document.querySelectorAll('#log div').length"))
    for l in LANGS:
        g.click('#lang'); g.click(f'#langs [data-l={l}]'); g.wait_for_timeout(250); w=json.load(open(f'{ROOT}/web/lang/{l}.json'))
        say=lambda k,a:re.sub(r'%(\d)',lambda m:a[int(m[1])-1],w['window'][k]).replace('Wi-Fi','Wi-\u2060Fi'); hrs=(w['both']['hours'].replace('%1','1')+' '+w['both']['mins'].replace('%1','35')).replace(' ','\u00a0').replace('\u00a0'+w['both']['mins'].replace('%1','35').replace(' ','\u00a0'),' '+w['both']['mins'].replace('%1','35').replace(' ','\u00a0'))
        want=[say('e:'+i,[hrs] if i=='timer-on' else args.get(i,['Zed'])) for i in ID]; have=g.evaluate("[...document.querySelectorAll('#log div span')].map(e=>e.textContent)"); lost=[x for x in want if x not in have]
        c(f'window in {l}: every event is in it',not lost,(lost[:2],have[:2])); c(f'  … and the rest too',g.evaluate("[document.documentElement.lang,$('langn').textContent,$('head').textContent,document.querySelector('[data-t=inbox]').textContent]")==[l,w['name'],w['window']['on'],w['window']['inbox']],g.evaluate("[document.documentElement.lang,$('langn').textContent,$('head').textContent]"))
        c(f'  … a phone without a choice of its own follows, one with a choice does not',(follows.ev('LANG'),own.ev('LANG'))==(l,'fr'),(follows.ev('LANG'),own.ev('LANG')))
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
    w=Ws('127.0.0.1',2797,path='/pcws?t='+s.info['pc'],auth=False); v=w.json(); j=json.load(open(h+'/settings.json')); c('setup chose Czech: window in Czech, everything else as new',v['lang']=='cs' and len(j['key'])==26 and len(j['favs'])==3 and not v['paired'],(v['lang'],j))
    p=Phone(pw,s,lang='de-DE').on(); c('setup chose Czech: a new phone starts in Czech too',p.ev('LANG')=='cs',p.ev('LANG')); p.close()
c.end()
