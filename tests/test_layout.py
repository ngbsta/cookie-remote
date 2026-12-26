"""Layout: phones, tablets, windows on tablets and unfolded phones, upright and sideways, all languages, every tab, sheet and state.
python3 test_layout.py [webkit] [oven] [mini] [iphone|android|tablet] [de fr] [2760]: another theme, only some sizes, some languages, another port (several can run side by side)"""
import re, sys
from common import *
JS=open(os.path.join(HERE,'audit.js')).read(); C='/tmp/ck-cover.jpg'; Q='/tmp/ck-square.png'
from PIL import Image
Image.new('RGB',(640,360),'#c8553d').save(C); Image.new('RGB',(300,300),'#3d55c8').save(Q)
#        name            w   h  st sb  sl  notch (width, depth, distance from the edge)
SIZES=[('SE 1',        320,568, 0, 0, 0,None),('SE 3',375,667,0,0,0,None),('13 mini',375,812,50,34,50,(176,36,0)),('13 mini Safari',375,629,0,0,50,None,812,331),('14',390,844,47,34,47,(162,34,0)),('16 Pro',402,874,62,34,62,(126,37,14)),('15 Plus',430,932,59,34,59,(126,37,11)),('17 Pro Max',440,956,62,34,62,(126,37,14))]
# Android with the bars of the browser around the page, as it opens from the camera; the two halves of a phone that folds; larger letters, which make the page narrower; a tablet, its windows
ANDROID=[('Android small',360,560,0,0,0,None,640,280),('Android large',412,915,30,24,0,None,863,332),('Fold closed',344,748,0,0,0,None,834,264),('Fold, the first one',280,653,0,0,0,None,653,280),('large letters',277,569,0,0,0,None,569,277),('larger letters',240,533,0,0,0,None,560,240)]
TABLET=[('Fold open',673,711,0,0,0,None,841,673),('Android tablet',800,1132,0,0,0,None,1280,652),('iPad mini',744,1133,24,20,0,None,1133,744),('iPad 11',834,1194,24,20,0,None,1194,834),('iPad 13',1032,1376,24,20,0,None,1376,1032),('iPad 13 Safari',1032,1290,0,20,0,None,1376,940),('iPad window',590,834,24,20,0,None,678,1024),('iPad narrow window',375,1194,24,20,0,None,320,834)]
GROUPS=dict(iphone=SIZES,android=ANDROID,tablet=TABLET)
LANGS=sorted(f[:-5] for f in os.listdir(os.path.join(ROOT,'web','lang')))
LONG='A Long and Narrow Road to the Harbour (Acoustic Recording, 2024 Arrangement, with Strings)'
F=dict(src='c',list=[['c','Chrome']],app='Chrome',title='Midnight on the Orient',by='Netflix',album='',play=True,pos=2472000,dur=7421000,rate=1.25,seek=True,next=True,prev=True,rates=True,mix=None,loop=None,art=C)
A=dict(F,src='s',list=[['s','Spotify'],['c','Microsoft Edge']],app='Spotify',title=LONG,by='The Shoreline Cinema and Friends Orchestra',album='Night Train, Extended Edition',mix=True,loop=1,art=Q,rates=True)
KBD="(h=>{const v=visualViewport;window.__h=h;if(!v.__m){v.__m=1;Object.defineProperty(v,'height',{get:()=>innerHeight-window.__h,configurable:true});Object.defineProperty(v,'offsetTop',{get:()=>0,configurable:true})}v.dispatchEvent(new Event('resize'))})"
STILL="(()=>{const s=document.createElement('style');s.textContent='*,*::before,*::after{transition:none!important;animation:none!important}';document.head.appendChild(s);if(document.getElementById('p-key'))Element.prototype.animate=()=>({set onfinish(f){f()}})})()"
# Files that the PC has for this phone. X is a sending, and at says what has become of it here: "later", "take", "here"; p: how far it is.
FILE="const N='Projektunterlagen_final_v7_wirklich_final_(2)_überarbeitet.docx',X=(id,s,f,at,p)=>{const x={id,s,f,size:f.reduce((n,i)=>n+i[1],0),k:'00',n:'1',asked:false,at:null};setTimeout(()=>{const n=notes[id];if(n&&at){n.at=at;n.p=p||0;lifted=0;knock();drawInbox()}},0);return x},D='application/pdf',P='image/jpeg';lifted=0;"
WAITS="X('w1','wait',[[N,4400000,D]],'later'),X('w2','go',[['IMG_4127.jpg',5200000,P],['IMG_4128.jpg',4100000,P],['IMG_4129.jpg',4800000,P]],'take',.46),X('w3','changed',[['Büyükannem 👵🏻 ve ben.mov',88000000,'video/quicktime']],'later'),X('w4','wait',[['a',0,D]],'later')"
# Four more PCs that this phone knows: one is there, one is not, one took the phone off its list, and of one nobody knows.
PCS="Object.assign(off.at,{pcs:()=>[{id:'a',name:'LIVING-ROOM-PC',used:Date.now(),me:true},{id:'b',name:'Büyükannemin bilgisayarı 👵🏻',used:Date.now()-6e5},{id:'c',name:'WWWWWWWWWWWWWWW',used:Date.now()-864e5},{id:'d',name:'居間のデスクトップ',used:Date.now()-9e8,gone:1},{id:'e',name:'',used:0}],look:async id=>({b:true,c:false})[id]??null,to(){},beg:()=>()=>{},home:()=>way.local&&way.local(),steady:false,aside:false});"
CONN="connMenu(true)"
# A theme with a layout of its own has some of this in other places, and a few screens more: what is done instead of a step, and what comes after one.
ROW=lambda k: f"document.querySelector('[data-go={k}]').click()"
CUTS="go('more');"
INSTEAD={'plain':{'the menu under Connected':"closeSheet();go('pad');"+PCS+"way.pcs=off.at.pcs;$('p-key').click();"+ROW('conn'),'programs':"$('p-list').scrollTop=9999",'shortcuts, middle':ROW('all'),'shortcuts, bottom':"$('sheetb').scrollTop=9999",'editing':CUTS+"document.querySelector('.fe').click()",'favourite over':"KBD(0);closeSheet();editing=false",'sending':"ups=[{n:'IMG 2041.jpg',s:'ok',p:1},{n:'Lease agreement 2026 signed final version, scanned copy.pdf',s:'go',p:.62},{n:'x.mov',s:'bad',why:'upBad',p:0}];"+CUTS+ROW('send')+";drawUps()",
  'note, keyboard':"ups=[];drawUps();document.querySelector('#sheetb .words').focus();KBD(KB)",'note over':"document.querySelector('#sheetb .words').blur();KBD(0)",'clipboard':CUTS+ROW('clip')+";toPc($('sheetb'),{text:'https://youtu.be/dQw4w9WgXcQ'})",'paste here':"pasteHere($('sheetb'))",
  'files wait':"on.files({l:[]});"+FILE+"on.files({l:["+WAITS+"]});setTimeout(()=>{"+CUTS+ROW('got')+"},20)",
  'power, longest time':"info.boot='';wMin=1438;powerSheet();"+ROW('dial')+";$('pwring').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp'}))"}}
AFTER={'plain':{'touchpad':[('the menu',"$('p-key').click()",None,0),('the menu over',"$('p-key').click()",None,0)],'film':[('more about the film',"$('p-more').click()",None,60),('the cover again',"$('p-more').click()",None,60)],'song, every button':[('more about the song',"$('p-more').click()",None,60),('the whole list',"$('p-list').scrollTop=9999",None,0),('the cover once more',"$('p-more').click()",None,60)],
  'live stream':[('the line of a live stream',"go('pad')",None,60),('what opens it',"$('p-line').click()",None,60)],'shortcuts':[('what waits, among the shortcuts',FILE+"on.files({l:["+WAITS.replace("'take'","'later'")+"]})",None,120),('nothing waits',"on.files({l:[]})",None,60)],'settings':[('gestures',ROW('hands'),None,0),('more settings',"settings();"+ROW('rest'),None,60),('settings again',"settings()",None,0)],
  'power':[('how long',"powerSheet();"+ROW('dial'),None,60),('power again',"powerSheet()",None,0)],'power, by hand':[('the menu, and a countdown',"closeSheet();$('p-key').click()",None,60),('power once more',"powerSheet()",None,0)],'screen':[('the menu of the screen',"info.mons=[{w:1920,h:1080},{w:2560,h:1440},{w:800,h:600}];$('p-float').click()",None,300),('the screen again',"closeSheet()",None,300)],
  'player, empty':[('player, a browser in front',"on.now({web:true})",None,150)],'unreachable':[('unreachable, menu',"$('p-key').click()",None,60),('unreachable, menu over',"$('p-key').click()",None,60)]}}
def states(kb,skin=None):
    l=[]; out=INSTEAD.get(skin,{}); more=AFTER.get(skin,{})
    for name,js,now,ms in _states(kb): l.append((name,out.get(name,js).replace('KBD(KB)',f'{KBD}({kb})').replace('KBD(0)',f'{KBD}(0)'),now,max(ms,60 if name in out else 0))); l+=more.get(name,[])
    return l
def _states(kb):
    """(name, page script, what the PC plays, extra wait)"""
    return [('touchpad',"go('pad')",None,0),('touchpad, timer',"on.power({p:{do:'off',timer:true,left:3599000}})",None,0),('touchpad, long timer',"on.power({p:{do:'off',timer:true,left:85740000}})",None,0),('timer over',"on.power({p:null})",None,0),
     ('typing',f"openType();{KBD}({kb})",None,60),('typing, long',"(()=>{const e=document.activeElement;e.value+='We are watching a film tonight, it starts at nine';e.dispatchEvent(new InputEvent('input',{bubbles:true}))})()",None,0),('typing over',f"closeType();{KBD}(0)",None,40),
     ('player, empty',"go('play')",'empty',150),('film',"0",F,700),('song, every button',"0",A,700),('seeking',"$('seek').classList.add('on');scrub=60000;drawTime()",A,0),('no cover',"scrub=null;$('seek').classList.remove('on')",dict(A,art=''),700),('live stream',"0",dict(F,dur=0,seek=False,art=''),700),('sources',"on.now({...P,on:true,list:[['a','Spotify'],['b','Microsoft Edge']]});$('srcb').click()",None,0),('sound outputs',"outsAt=now();on.outs({cur:'a',l:[['a','SAMSUNG (NVIDIA High Definition Audio)'],['b','Speakers (Logi Z407)'],['c','Digital Output with a very long name (Realtek(R) High Definition Audio)']],apps:[['a','Google Chrome',100,false],['b','Microsoft Edge WebView2 Runtime',0,true],['','',45,false]]})",None,0),('programs',"$('sheetb').scrollTop=9999",None,0),
     ('subtitles by name',"closeSheet();on.now({...P,on:true,subs:{l:['English','English (SDH) [S_TEXT/UTF8, forced, the whole film]',''],i:1,off:true},langs:{l:['English 5.1','Deutsch'],i:0}});trackSheet()",None,0),('subtitles, one after the other',"on.now({...P,on:true,subs:{step:true,off:true},langs:{step:true}});trackSheet()",None,0),('no options',"closeSheet()",dict(F,rates=False,subs=None,full=False),700),
     ('open windows',"on.mons({l:[{w:1920,h:1080,name:'TV',main:true},{w:2560,h:1440,name:'Desk'}]});winsAt=now();on.wins({l:[{i:'1',app:'Google Chrome',title:'A video with a very long name that says a lot about itself - YouTube - Google Chrome',front:true},{i:'2',app:'Task Manager',title:'Task Manager',admin:true},{i:'3',app:'Notepad',title:'list.txt - Notepad',min:true}]})",None,0),('close',"closeSheet();on.mons({l:[{w:1920,h:1080,name:'TV',main:true}]})",None,0),
     ('shortcuts',"go('more')",None,0),('shortcuts, middle',"$('more').scrollTop=330",None,0),('shortcuts, bottom',"$('more').scrollTop=9999",None,0),('editing',"$('more').scrollTop=0;editing=true;showFavs()",None,0),('favourite',"editFav(1)",None,0),('favourite, keyboard',f"$('f2').focus();{KBD}({kb})",None,60),('favourite over',f"{KBD}(0);closeSheet();editing=false;showFavs()",None,40),
     ('sending',"ups=[{n:'IMG 2041.jpg',s:'ok',p:1},{n:'Lease agreement 2026 signed final version, scanned copy.pdf',s:'go',p:.62},{n:'x.mov',s:'bad',why:'upBad',p:0}];drawUps();$('more').scrollTop=160",None,0),('note, keyboard',f"ups=[];drawUps();$('more').scrollTop=0;document.querySelector('#more .words').focus();{KBD}({kb})",None,60),('note over',f"document.querySelector('#more .words').blur();{KBD}(0)",None,40),('clipboard',"toPc($('more'),{text:'https://youtu.be/dQw4w9WgXcQ'});setTimeout(()=>{$('more').scrollTop+=$('more').querySelector('.clipr').getBoundingClientRect().top-innerHeight/2},220)",None,320),('paste here',"pasteHere($('more'))",None,60),('paste here over',"document.activeElement.blur()",None,320),
     ('a file knocks',"closeSheet();go('pad');"+FILE+"on.files({l:[X('k1','wait',[[N,4400000,D]])]})",None,520),('a file on its way',FILE+"notes.k1.at='take';notes.k1.p=.46;knock()",None,60),('a part of it is here',"notes.k1.at='here';inbox[0].f=Array(5).fill(['Bild.jpg',9e7,'image/jpeg']);knock()",None,60),('a file knocks, typing',f"openType();{KBD}({kb})",'empty',120),('a file has changed',f"closeType();{KBD}(0);"+FILE+"on.files({l:[X('k2','changed',[[N,4400000,D]])]})",None,520),('a file, and a film',"go('play')",A,900),
     ('files wait',"on.files({l:[]});go('more');"+FILE+"on.files({l:["+WAITS+"]});$('more').scrollTop=Math.max(0,$('inbox').offsetTop-30)",None,800),('all about some of them',"fileSheet('w2')",None,60),('all about one that has changed',"fileSheet('w3')",None,60),('photos to keep',"pictures(find('w2'))",None,80),('a file over a sheet',"settings();"+FILE+"on.files({l:[X('k3','wait',[[N,4400000,D]])]})",None,520),('a file over',"closeSheet();on.files({l:[]});go('pad')",None,300),
     ('clipboard sheet',"clipSheet()",None,40),('from the PC',"shown({text:'Zweite Zeile\\nGrüße'})",None,40),('password',"isSecret()",None,40),('clipboard over',"closeSheet();go('pad')",None,40),
     ('settings',"settings()",None,0),('settings, bottom',"$('sheetb').scrollTop=9999",None,0),('languages',"tongues()",None,0),('power',"closeSheet();powerSheet()",None,0),('power, countdown',"on.power({p:{do:'off',timer:true,left:3599000}})",None,0),('power, long countdown',"on.power({p:{do:'off',timer:true,left:85740000}})",None,0),('power, restarting',"on.boot({v:'ask'});on.power({p:{do:'restart',timer:false,left:7000}})",None,0),('power, by hand',"on.boot({v:'hand'});on.power({p:{do:'off',timer:true,left:85740000}})",None,0),('power, longest time',"info.boot='';$('sheetb').scrollTop=9999;wMin=1438;$('pwring').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp'}))",None,100),('power, shutting down',"on.power({p:{do:'sleep',timer:false,left:7000}})",None,0),('add to home screen',"on.power({p:null});closeSheet();settled='ip';addSheet('')",None,0),('add to home screen, Chrome',"addSheet('a')",None,0),('add to home screen, Samsung',"addSheet('s')",None,0),('name',"nameSheet(true)",None,0),('name, keyboard',f"$('f1').focus();{KBD}({kb})",None,60),('name over',f"{KBD}(0)",None,40),('themes',"looks()",None,0),('toast',"closeSheet();toast(t('openNo','A favourite with a long name in Microsoft Edge'),true)",None,0),
     ('a window of an administrator',"on.barred()",None,0),('screen',"toast('');$('toast').className='';store.set('hints',9);go('scr')",None,500),('screen hint',"hint('hTouch')",None,0),('screen zoomed',"$('shint').classList.remove('on');Z.z=3;place();sendView()",None,300),('shortcuts on screen',"on.moreSheet()",None,0),('typing on screen',f"closeSheet();unzoom();openType();{KBD}({kb})",None,200),('no screen',f"closeType();{KBD}(0);ask({{t:'view',on:false}});on.noscreen()",None,150),
     ('home screen of iOS 26',"document.documentElement.classList.add('i26');go('pad')",None,0),('iOS 26, player',"go('play')",A,700),('iOS 26, shortcuts',"go('more')",None,0),('iOS 26, power',"powerSheet()",None,0),('iOS 26 over',"closeSheet();document.documentElement.classList.remove('i26')",None,0),
     ('connecting',"go('pad');clearTimeout(again);drop();state('slow')",None,0),('connecting, for long',"state('slow','',{},'late')",None,0),('unreachable',"state('off')",None,0),('unreachable, player',"go('play')",None,0),('unreachable, shortcuts',"go('more')",None,0),('unreachable, screen',"go('scr')",None,0),('too many tries',"go('pad');blocked(3600);clearInterval(blockedT)",None,0),
     ('the six digits',"why='';state('pair')",None,0),('wrong digits',"$('code').value='888 888';$('codee').textContent=t('codeNo')",None,0),('digits, and it has to wait',"$('codee').textContent=t('codeWait',3600)",None,0),('key changed',"state('off','key')",None,0),('taken off the list',"state('off','gone')",None,0),('used code',"state('off','used')",None,0),('disconnected',"state('off','ended')",None,0),('other version',"state('off','oldPhone')",None,0),
     # what the page says by the address at home, then as it is by the page that works everywhere
     ('a network to approve',"state('off','ask')",None,0),('an old icon: the way to one that works everywhere',"live=true;state('on');going='icon';on.invite({u:'https://example.github.io/cookimote/',n:'1',i:''})",None,40),('the PC is locked',"closeSheet();on.shut({v:'lock'})",None,60),('an administrator is asked',"on.shut({v:'ask'})",None,60),
     ('from afar',"on.shut({v:''});closeSheet();$('toast').className='';way.home=false;way.local=()=>'http://192.168.178.123:2665/#k=x';view.road('far');$('ms').textContent='143 ms';go('pad')",None,60),('from afar, player',"view.road('far');go('play')",A,700),('from afar, settings',"view.road('far');info.me={id:'a',name:'Living room iPad with a long n'};settings()",None,60),
     ('the paired devices',"on.devs({me:'a',l:[{id:'a',name:'Living room iPad with a long n',tablet:true,on:true,seen:Date.now()},{id:'b',name:'Büyükannemin telefonu 👵🏻',on:true,seen:Date.now()},{id:'c',name:'WWWWWWWWWWWWWWWWWWWWWWWWWWWWWW',seen:Date.now()-5e8}]})",None,60),('the paired devices, really?',"document.querySelectorAll('.fars .btn')[1].click()",None,40),('power from afar',"view.road('far');closeSheet();powerSheet()",None,60),
     # several PCs, with names of every kind, and everything that can be said about them
     ('the menu under Connected',"closeSheet();go('pad');"+PCS+"way.pcs=off.at.pcs;"+CONN,None,60),
     ('offline',"connMenu(false);closeSheet();live=false;"+PCS+"state('off','away');off.note(t('nextTry',t('secs',58)))",None,60),('asleep',"state('off','sleep')",None,60),('offline, a long name',"info.pc='WWWWWWWWWWWWWWW';state('off','away')",None,60),('ended',"info.pc='LIVING-ROOM-PC';state('off','ended')",None,60),('removed',"state('off','gone')",None,60),('removed, and nobody answered',"state('off','gone',{note:()=>t('begLate',t('hours',24))})",None,60),
     ('waiting for approval',"state('off','asks',{n:'8888',stop(){}})",None,60),('denied',"state('off','refused')",None,60),('expired',"state('off','used')",None,60),('a new connection',"state('pair','',{back:true})",None,60),('a new connection, computer not found',"$('code').value='888 888';$('codee').textContent=t('codeFar')",None,0),
     ('no internet',"state('off','net')",None,60),('no service',"state('off','hub')",None,60),('too many calls',"state('off','busy')",None,60),('no direct way',"state('off','direct')",None,60),('not safe any more',"state('off','faroff')",None,60),('older PC',"state('off','oldPc')",None,60),('trying',"state('slow')",None,60),('trying, for long',"state('slow','',{},'late')",None,60)]
# The four keys of a layout stand still: the same place and size with whatever is open. Only while somebody types, and beside a picture that has the screen to itself, are they away.
KEYS={'plain':"['p-key','bkb','vol','bplay'].map(i=>{const e=document.getElementById(i),r=e.getBoundingClientRect();let o=1;for(let x=e;x&&x.nodeType==1;x=x.parentNode){const c=getComputedStyle(x);if(c.visibility=='hidden'||c.display=='none'||(+c.opacity<.05))o=0}return o&&r.width&&r.top<innerHeight?[r.x,r.y,r.width,r.height].map(Math.round).join():''}).join(' ')"}
HIDES=re.compile(r'typing|keyboard|^screen|the screen again|on screen|no screen|menu of the screen|unreachable, screen')
side=lambda z,wide:(tuple(z[7:]) or (z[2],z[1])) if wide else (z[1],z[2])
ONLY=[]      # "=no internet" on the command line: only these states
def check(p,s,size,wide,lang,c,seen,skin=None):
    n,w,h,st,sb,sl,nt=size[:7]; W,H=side(size,wide); kb=H*.52 if wide and H<300 else (209 if w<400 else 219 if w<600 else 420 if w>1000 else 360) if wide and w!=590 else (H*.42 if H<560 else 253 if h<700 else 336)
    if nt: d,dep,off=nt; notch=[off,H/2-d/2,off+dep,H/2+d/2] if wide else [W/2-d/2,off,W/2+d/2,off+dep]
    else: notch=None
    p.ev(STILL); p.ev(JS); bad=0; stand=None
    for name,js,now,ms in states(kb,skin):
        if now is not None: s.set(now=None if now=='empty' else now)
        p.ev(f"void(()=>{{{js}}})()"); p.wait(30+ms)
        if ONLY and not any(o in name for o in ONLY): continue
        r=p.ev(f"audit({json.dumps(notch)})")
        if name in('a file over','paste here over','clipboard over','timer over','typing over','close','favourite over','note over','name over','iOS 26 over'): continue
        if skin in KEYS:
            at=p.ev(KEYS[skin]); stand=stand or at; there=[x for x in at.split(' ') if x]
            if at!=stand and not(HIDES.search(name) and not there): r=[*r,f'the four keys are not where they were: {at} instead of {stand}'.replace(',',' ')]
        c.ok+=not r; c.bad+=bool(r)
        for x in r:
            seen.setdefault(x,[]).append(f"{n}{' sideways' if wide else ''} {lang}, {name}"); bad+=1
    return bad
class Frame:
    """The phone page in a frame of the wanted size, inside a WebKit window."""
    def __init__(s,kit): s.k=kit; s.d=kit.d
    def open(s,srv,W,H,safe,lang):
        d=s.d; d.switch_to.default_content(); d.execute_script("document.body.innerHTML='';document.body.style.margin=0;const f=document.createElement('iframe');f.style.cssText=`border:0;display:block;width:${arguments[1]}px;height:${arguments[2]}px`;f.src=arguments[0];document.body.appendChild(f)",f"{srv.base}/?{time.time()}#k={srv.key}&s="+urllib.parse.quote(json.dumps({'lang':lang,'view':'pad'})),W,H)
        d.switch_to.frame(0)
        for _ in range(120):
            if s.ev("!!(document.getElementById('app')&&document.getElementById('app').classList.contains('on'))"): break
            s.wait(50)
        s.ev(f"document.getElementById('app').style.cssText+=';--st:{safe[0]}px;--sb:{safe[1]}px;--sl:{safe[2]}px;--sr:{safe[2]}px'"); s.wait(80)
    def ev(s,js): return s.d.execute_script('return ('+js+')') if not js.rstrip().endswith(';0') else s.d.execute_script(js)
    def wait(s,ms): time.sleep(ms/1000)
def main():
    ONLY.extend(x[1:] for x in sys.argv[1:] if x[0]=='='); a=[x for x in sys.argv[1:] if x[0]!='=']; kit='webkit' in a; skin=([x for x in a if x in THEMES] or THEMES)[0]; langs=[x for x in a if x in LANGS] or LANGS; port=[int(x) for x in a if len(x)==4 and x.isdigit()] or [2750+kit]; only=[x for x in a if x not in('webkit',skin) and x not in LANGS and str(port[0])!=x]; every=SIZES+ANDROID+TABLET; sizes=[x for g in only for x in GROUPS.get(g,[z for z in every if g in z[0]])] or every; c=Check(); seen={}
    env={'COOKIMOTE_FRAME':'1'}; 
    if os.path.exists('/tmp/desk.bgra'): env['COOKIMOTE_DESK']='/tmp/desk.bgra'
    with Server(port[0],env=env) as s:
        s.wear(skin); s.set(vol=[100,False,'Speakers (Realtek High Definition Audio)'])
        def go(run):
            for z in sizes:
                for wide in (False,True):
                    for lang in langs: s.set(now=None); b=run(z,wide,lang); print(f"{z[0]:15}{'sideways' if wide else 'upright':9}{lang} {'fine' if not b else str(b)+' flaws'}",flush=True)
        if kit:
            from webkit import Kit
            k=Kit(s,1400,1000,url='about:blank'); f=Frame(k)
            def run(z,wide,lang): W,H=side(z,wide); f.open(s,W,H,(0,21 if z[4] else 0,z[5]) if wide else (z[3],z[4],0),lang); return check(f,s,z,wide,lang,c,seen,skin)
            go(run); k.close()
        else:
            with sync_playwright() as pw:
                b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
                def run(z,wide,lang):
                    W,H=side(z,wide); p=Phone(pw,s,size=dict(width=W,height=H),safe=dict(top=0,left=z[5],bottom=21 if z[4] else 0,right=z[5]) if wide else dict(top=z[3],left=0,bottom=z[4],right=0),lang=lang,scale=2,browser=b).on(); p.g.route(re.compile(r'/(thumb\?|get/)'),lambda r:r.fulfill(path=Q)); r=check(p,s,z,wide,lang,c,seen,skin); e=[x for x in p.errors if 'net::' not in x and 'WebSocket' not in x]
                    if e: seen.setdefault('page error: '+e[0],[]).append(z[0]); c.bad+=1
                    p.c.close(); return r
                go(run); b.close()
    for x,w in sorted(seen.items(),key=lambda i:-len(i[1])): print(f'{len(w):3} {x}   ({"; ".join(w[:3])}{" …" if len(w)>3 else ""})')
    c.end()
if __name__=='__main__': main()
