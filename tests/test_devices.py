"""The list of devices: every phone and tablet with a name and a key of its own, changed from either side, taken off one by one; and phones of an older version that move over without a QR code."""
import random, socket, threading, urllib.error, urllib.parse
from common import *
from client import Ws, join, mac
c=Check(); OLD='abcdefghijkmnpqrstuvwxyz23'
ARGS=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks']
IPAD="Object.defineProperty(navigator,'platform',{value:'MacIntel'});Object.defineProperty(navigator,'maxTouchPoints',{value:5})"; MAC='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Safari/605.1.15'
ANDROID='Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36'; ANDTAB=ANDROID.replace('Mobile ','')
def until(f,sec=3):
    t=time.time()
    while time.time()-t<sec:
        try:
            if f(): return time.time()-t
        except Exception: pass
        time.sleep(.01)
def page(pw,b,s,url,ua=None,init=None,**k):
    p=Phone(pw,s,browser=b,scale=1,ua=ua,url='about:blank',**k)
    if init: p.c.add_init_script(init)
    p.g.goto(url); return p
def window(b,s,**k): g=b.new_page(viewport=dict(width=720,height=585),**k); g.errors=[]; g.on('pageerror',lambda e:g.errors.append(str(e))); g.goto(s.base+'/pc?t='+s.info['pc']); g.wait_for_timeout(300); return g
SEEN="[...document.querySelectorAll('.dev')].map(e=>[(e.querySelector('b')||{}).textContent,e.querySelector('.dk').dataset.k,e.classList.contains('on')])"
kept=lambda s: json.load(open(s.home+'/settings.json'))
names=lambda s: s.until(lambda w:'devices' in w) and [d['name'] for d in s.state['devices']]
says=lambda s: [(e['id'],e['a']) for e in s.state['log']]
def fresh(s):
    """A PC on which nobody is paired yet."""
    s.win.send('{"t":"forget"}'); s.until(lambda w:w['devices']==[])

def four(pw):
    """Two iPhones, an iPad and an Android phone, all at once."""
    with Server(2850) as s:
        fresh(s); b=pw.chromium.launch(args=ARGS); g=window(b,s); g.click('#devb'); g.wait_for_timeout(250); c('nobody there yet: the list says how to begin','appears here' in g.inner_text('#devl') and not g.is_visible('#forget'),g.inner_text('#devl'))
        P={}; first=s.state['qr']
        for who,ua,init in (('a',None,None),('b',None,None),('c',MAC,IPAD),('d',ANDROID,None)):
            q=s.state['qr']; p=P[who]=page(pw,b,s,s.link(),ua,init).on(); c(f'  … {who} is in, and the window shows another code at once',s.until(lambda w:w['qr']!=q and len(w['phones'])==len(P)),len(s.state['phones']))
        g.wait_for_timeout(200); l=g.evaluate(SEEN); c('four names, none of them twice, each with the right picture, all of them connected',sorted(map(tuple,l))==[('Android phone','phone',True),('iPad','tablet',True),('iPhone','phone',True),('iPhone 2','phone',True)],l); a,b2,ipad,droid=(P[k] for k in 'abcd')
        c('each is asked for its name, with one that is free',[P[k].ev("[$('sheetb').querySelector('h2').textContent,$('f1').value].join()") for k in 'abcd']==['What should this device be called?,'+n for n in ('iPhone','iPhone 2','iPad','Android phone')],[P[k].ev("$('f1')&&$('f1').value") for k in 'abcd'])
        a.tap('#ok'); a.wait(350); c('one tap takes it',not a.ev("app.classList.contains('sheet')") and names(s).count('iPhone')==1); ipad.ev("$('f1').value='Salon iPad’i'"); ipad.tap('#ok'); t=until(lambda:['Salon iPad’i','tablet',True] in g.evaluate(SEEN)); c('another name shows in the window at once',t is not None and t<.5,(t,g.evaluate(SEEN)))
        droid.ev("$('f1').value='  salon IPAD’I '"); droid.tap('#ok'); until(lambda:len(set(map(str.lower,names(s))))==4 and 'Android phone' not in names(s)); c('a name that is taken gets a number, and the phone says so',sorted(names(s))==['Salon iPad’i','iPhone','iPhone 2','salon IPAD’I 2'] and until(lambda:'salon IPAD’I 2' in droid.ev("$('toast').textContent")) is not None,(names(s),droid.ev("$('toast').textContent"))); b2.ev('closeSheet()'); c('whoever closes the question keeps the name','iPhone 2' in names(s))
        c('the names stand under "Connected"',g.evaluate("[...document.querySelectorAll('#sub .who i')].map(e=>e.textContent)")==[p['name'] for p in s.state['phones']] and len(s.state['phones'])==4,g.inner_text('#sub'))
        # from the window
        def rename(old,new,key='Enter'):
            e=g.locator('.dev').filter(has=g.locator(f'b:text-is("{old}")')); d=e.get_attribute('data-d'); e.locator('.dr').click(); f=g.locator(f'.dev[data-d="{d}"] input'); f.fill(new); f.press(key) if key else g.click('#devs .dh h2')
        a.ev('settings()'); rename('iPhone','Kutunun telefonu 🍪 日本語'); t=until(lambda:a.ev("$('called').textContent")=='Kutunun telefonu 🍪 日本語'); c('renamed in the window: the phone knows at once, also in settings that are open',t is not None and t<.5 and a.ev('info.me.name')=='Kutunun telefonu 🍪 日本語',(t,a.ev("$('called').textContent"))); a.ev('closeSheet()')
        rename('iPhone 2','Nobody','Escape'); c('Esc leaves the name','iPhone 2' in names(s) and ['iPhone 2','phone',True] in g.evaluate(SEEN)); rename('iPhone 2','   '); time.sleep(.2); c('an empty name changes nothing','iPhone 2' in names(s)); rename('iPhone 2','Mutfak',None); c('a click elsewhere keeps it',until(lambda:'Mutfak' in names(s)) is not None,names(s)); rename('Mutfak','KUTUNUN TELEFONU 🍪 日本語'); c('two get never the same name from this side either',until(lambda:'KUTUNUN TELEFONU 🍪 日本語 2' in names(s)) is not None,names(s))
        rename('Salon iPad’i','x'*80); until(lambda:'x'*30 in names(s)); c('a name has thirty letters at most','x'*30 in names(s),names(s)); ipad.ev('settings()'); ipad.wait(300); ipad.ev("$('called').click()"); ipad.wait(300); ipad.ev("$('f1').value='Salon iPad’i'"); ipad.tap('#ok'); ipad.wait(300); c('from the settings of the phone too, and back to them','Salon iPad’i' in names(s) and ipad.ev("$('called').textContent")=='Salon iPad’i',names(s)); ipad.ev('closeSheet()')
        # a name that is being typed while others come and go
        e=g.locator('.dev').filter(has=g.locator('b:text-is("Salon iPad’i")')); e.locator('.dr').click(); g.keyboard.type('Sal'); w,k=s.join('Late one'); w.send('p1,3'); s.until(lambda w_:len(w_['phones'])==5); w.close(); s.until(lambda w_:len(w_['phones'])==4); g.keyboard.type('on'); g.wait_for_timeout(200); g.keyboard.press('Enter'); c('typing a name is not disturbed by a phone that comes and goes',until(lambda:'Salon' in names(s)) is not None,names(s))
        # the list as it changes
        c('who is gone moves below those who are there',g.evaluate(SEEN)[-1][:1]==['Late one'] and not g.evaluate(SEEN)[-1][2],g.evaluate(SEEN)); c('  … with the time it was here last','Last connected: now' in g.inner_text('#devl'),g.inner_text('#devl')[-80:]); w=Ws('127.0.0.1',s.port,k); t=until(lambda:['Late one','phone',True] in g.evaluate(SEEN)); c('back again: the line changes at once',t is not None and t<.5,t); w.close()
        for days,want in ((0,'now'),(1/24,'1 hour ago'),(1.01,'yesterday'),(3,'3 days ago'),(16,'2 weeks ago'),(100,'3 months ago'),(800,'2 years ago')): v=g.evaluate(f'ago(Date.now()-{days}*864e5)'); c(f'{days:.2g} days are "{want}"',v==want or (days==1/24 and v=='yesterday'),v)
        # taking one off
        s.set(clear=1); d=ipad; own=ipad.ev("store.get('own')"); e=g.locator('.dev').filter(has=g.locator('b:text-is("Salon")')); e.locator('.dx').click(); g.wait_for_timeout(150); c('the bin asks first',g.inner_text('.dx.sure')=='Are you sure?' and 'Salon' in names(s)); c('  … and says nothing of old phones where there are none',g.inner_text('#devn')=='' and s.state['late'] is False,g.inner_text('#devn')); g.wait_for_timeout(3300); c('  … and forgets the question after a while',g.locator('.dx.sure').count()==0); e.locator('.dx').click(); e.locator('.dx').click(); t=until(lambda:ipad.ev("app.classList.contains('pair')")); c('it is cut off at once and says why',t is not None and t<.6 and ipad.ev("$('lostt').textContent")=='This device is no longer paired',(t,ipad.ev("$('lostt').textContent"))); c('  … and is no longer on the list',until(lambda:'Salon' not in names(s) and len(g.evaluate(SEEN))==4) is not None,(names(s),g.evaluate(SEEN))); ids=[e[0] for e in says(s)]; c('  … and in the events',('gone',['Salon']) in says(s),says(s)[:3])
        s.clear(); [p.ev("closeSheet();go('pad')") for p in (a,b2,droid)]; a.tap((187,300)); a.wait(100); c('the others go on',s.log('button')==['l','l'] and all(p.ev('live') for p in (a,b2,droid)),s.log())
        ipad.g.reload(); ipad.wait(700); c('its key opens nothing any more',ipad.ev("app.classList.contains('pair')") and ipad.ev("$('lostt').textContent")=='This device is no longer paired' and 'Salon' not in names(s)); ipad.g.goto(s.link()); ipad.g.reload(); ipad.on(); c('with a new code it is back',len(s.state['devices'])==5 and ipad.ev("store.get('own')")!=own,names(s))
        c('no page errors',not [e for p in P.values() for e in p.errors if 'net::' not in e and 'WebSocket' not in e]+g.errors,g.errors); b.close()

def tickets(pw):
    with Server(2851) as s:
        l=s.link(); t=l.split('#t=')[1]; w,r,k=join('127.0.0.1',2851,'One',ticket=t); c('the copied link pairs one phone',k is not None); _,r,k2=join('127.0.0.1',2851,'Two',ticket=t,at='127.0.0.9'); c('  … and no second one',k2 is None and r==[{'t':'no','why':'ticket'}] and 'Two' not in names(s),r); x,r,k2=join('127.0.0.1',2851,'One',ticket=t); c('  … but the same one again, if the answer got lost in the air',k2 is not None and k2!=k,r); x.close(); time.sleep(20.5); _,r,k2=join('127.0.0.1',2851,'One',ticket=t); c('  … which is over after twenty seconds',k2 is None,r); s.set(guard=1); c('a new link is there at once',s.link()!=l); d,sec=s.link().split('#t=')[1].split('.'); _,r,k3=join('127.0.0.1',2851,'Three',ticket=d+'.'+'a'*26); c('knowing its number is not enough',k3 is None,r); c('  … and does not use it up',join('127.0.0.1',2851,'Four',ticket=d+'.'+sec)[2] is not None); s.set(guard=1)
        x=Ws('127.0.0.1',2851,auth=False); n=x.json(); c('neither link nor key cross the network',sec not in json.dumps(n) and k.split('.')[1] not in json.dumps(r)); x.close()
        b=pw.chromium.launch(args=ARGS); old=s.link(); p=page(pw,b,s,old).on(); own=p.ev("store.get('own')"); p.ev('closeSheet()'); c('the address keeps the key of this phone, not the link',p.ev('location.hash')=='#k='+own); p.g.goto('about:blank'); p.g.goto(old); p.on(); c('the used link once more, on the same phone: it simply connects',p.ev("store.get('own')")==own and len([1 for d in s.state['devices'] if d['on']])==2,names(s)); n=len(s.state['devices'])
        time.sleep(20.5); q=page(pw,b,s,old); q.g.wait_for_selector('#app.pair'); c('on another phone it says that the code is used',q.ev("$('lostt').textContent")=='This QR code is no longer valid' and len(s.state['devices'])==n,q.ev("$('lostt').textContent")); s.set(guard=1); s.win.send('{"t":"code"}'); s.until(lambda w:w['code']); q.g.type('#code',s.state['code']['d']); q.on(); c('  … and the six digits still work',len(s.state['devices'])==n+1); w.close(); b.close()

def moves(pw):
    """Two phones that were paired with the key all of them shared, and the update."""
    home=tempfile.mkdtemp(prefix='cookimote-t-'); json.dump(dict(key=OLD,lang='en',skin='milk',paired=True),open(home+'/settings.json','w')); s=Server(2852,home=home)
    b=pw.chromium.launch(args=ARGS); icon=s.base+'/#k='+OLD; g=window(b,s); s.set(card='aa:01'); A=page(pw,b,s,icon).on(); s.set(card='aa:02'); B=page(pw,b,s,icon).on(); l=[x for x in names(s)]; c('both come in without a QR code, each with a name of its own',len(l)==len(set(l))==3 and s.state['late'] is True,l); c('nobody is asked for a name after an update',not A.ev("app.classList.contains('sheet')"))
    a1=A.ev("store.get('own')"); c('each has a key of its own now',a1 and a1!=B.ev("store.get('own')") and OLD not in a1); c('the old key stays where the old version would look for it',A.ev("store.get('key')")==OLD)
    for i in range(3): s.set(card='aa:01'); A.g.goto('about:blank'); A.g.goto(icon); A.on()
    c('the old icon, opened again and again: the own key stays, nobody doubles',A.ev("store.get('own')")==a1 and len(names(s))==3,names(s))
    # an old icon on the home screen of an iPhone: its storage is apart from Safari's, and the address in it is the old one
    s.set(card='aa:01'); I=page(pw,b,s,icon).on(); c('the icon on the same phone, with a memory of its own: still one line',len(names(s))==3 and I.ev("store.get('own')")!=a1,names(s)); s.p.kill(); s.p.wait(); s=Server(2852,home=home); s.set(card='aa:01'); [p.g.wait_for_selector('#app.on',timeout=15000) for p in (A,B,I)]; c('after a restart of the PC all three are back, two phones on the list',len(names(s))==3 and len(s.state['phones'])==3,(names(s),len(s.state['phones'])))
    s.set(card='aa:09'); A.ev('lost()'); A.on(); c('another network card and another address: the key tells who it is',len(names(s))==3)
    # one of them is taken off: the shared key goes with it
    g=window(b,s); g.click('#devb'); g.wait_for_timeout(250); n=B.ev('info.me.name'); e=g.locator('.dev').filter(has=g.locator(f'b:text-is("{n}")')); e.locator('.dx').click(); g.wait_for_timeout(150); c('before that the window says that others may have to pair again','has not connected since the update' in g.inner_text('#devn'),g.inner_text('#devn')); e.locator('.dx').click(); B.g.wait_for_selector('#app.pair',timeout=3000); c('the other phone stays',until(lambda:A.ev('live') and I.ev('live')) is not None and n not in names(s),names(s)); s.set(guard=1)
    bo=B.ev("store.get('own')"); r=[]
    for what,k in (('its own key',bo),('the shared key',OLD)):
        try: w=Ws('127.0.0.1',2852,k); r.append((what,w.info)); w.close()
        except (AssertionError,EOFError) as x: pass
    c('neither its own key nor the shared one opens anything',not r,r); _,q,k=join('127.0.0.1',2852,'Back again',shared=OLD); c('nor does the shared one give a new key',k is None and q==[{'t':'no','why':'gone'}],q); s.set(guard=1); B.g.goto('about:blank'); B.g.goto(icon); B.wait(900); c('nor does the old icon',B.ev("app.classList.contains('pair')") and B.ev("$('lostt').textContent")=='This device is no longer paired' and n not in names(s),names(s)); X=page(pw,b,s,icon); X.wait(900); c('a phone that never came since the update has to pair again',X.ev("app.classList.contains('pair')")); c('nothing of it is left in the settings',kept(s).get('shared') is None and 'key' not in kept(s),kept(s).keys()); g.wait_for_timeout(100); e=g.locator('.dev').first; e.locator('.dx').click(); g.wait_for_timeout(150); c('and nothing is said about old phones any more',g.inner_text('#devn')=='',g.inner_text('#devn')); b.close(); s.stop()
    # after sixty days
    home=tempfile.mkdtemp(prefix='cookimote-t-'); json.dump(dict(key=OLD,paired=True),open(home+'/settings.json','w')); s=Server(2852,home=home); w,r,k=join('127.0.0.1',2852,'In time',shared=OLD); c('the shared key works right after the update',k is not None); w.close(); u=kept(s)['shared']['until']; c('and for sixty days',abs(u/1000-time.time()-60*86400)<60); s.p.kill(); s.p.wait(); j=kept(s); j['shared']['until']=int(time.time()*1000)-1000; json.dump(j,open(home+'/settings.json','w')); s=Server(2852,home=home); _,r,k2=join('127.0.0.1',2852,'Too late',shared=OLD); c('then no longer',k2 is None and r==[{'t':'no','why':'gone'}] and s.state['late'] is False,r); w=Ws('127.0.0.1',2852,k); c('those who came in time stay',w.info['me']['name']=='In time'); w.close(); s.stop()

def once(pw):
    """One phone, whatever way it comes: it has one line."""
    with Server(2853) as s:
        fresh(s); b=pw.chromium.launch(args=ARGS); s.set(card='cc:01'); A=page(pw,b,s,s.link(),standalone=False).on(); A.ev('closeSheet()'); own=A.ev("store.get('own')"); I=page(pw,b,s,s.base+'/#k='+own).on(); c('Safari, and the icon that was made from it: one line',len(names(s))==1 and I.ev("store.get('own')")==own,names(s))
        L=page(pw,b,s,s.link().replace('127.0.0.1','localhost'),standalone=False).on(); c('paired again under another address, which has a memory of its own: one line',len(names(s))==1 and L.ev("store.get('own')")!=own,names(s)); c('  … and it is not asked for a name again',not L.ev("app.classList.contains('sheet')"))
        s.set(card='cc:02'); w,k=s.join('iPhone'); c('another phone has another line',len(names(s))==2); w.close(); s.set(card=''); w,k3=s.join('iPhone'); c('and so has one whose network card nobody knows',len(names(s))==3); w.close()
        # the page finds that it holds keys of two lines: an own one, and one that came in the address of an icon
        P=page(pw,b,s,s.base+'/#k='+k).on(); P.g.goto('about:blank'); P.g.goto(s.base+'/#k='+k3); P.on(); P.wait(200); c('a phone that turns out to have two lines ends up with one',s.until(lambda w:len(w['devices'])==2),names(s)); c('  … under the key it had',P.ev("store.get('own')")==k); w=Ws('127.0.0.1',s.port,k3); c('  … and the other key leads to the same line',w.info['me']['id']==P.ev('info.me.id')); w.close()
        c('a wrong key is written down with the name it belongs to',True)
        try: Ws('127.0.0.1',s.port,k.split('.')[0]+'.wrongwrongwrongwrongwrong1')
        except (AssertionError,EOFError): pass
        c('  … if it is known',s.until(lambda w:w['log'][0]['id']=='wrong-key' and w['log'][0]['a']==[P.ev('info.me.name')]),says(s)[0]); _,r,_k=join('127.0.0.1',s.port,'x',code='000000'); c('  … else with its address',s.until(lambda w:w['log'][0]['a']==['127.0.0.1']),says(s)[0]); s.set(guard=1)
        # everything that comes from it carries its name
        P.ev("ask({t:'name',v:'Mutfak'})"); s.until(lambda w:'Mutfak' in [d['name'] for d in w['devices']]); P.ev("ask({t:'link',u:'https://example.org/x'});go('more')"); P.wait(200); P.ev("addFiles([new File(['x'],'a.txt')])"); P.until("ups.length===1&&ups[0].s==='ok'"); c('events and notes name the device',('link',['example.org','Mutfak']) in says(s) and ('file',['a.txt','Mutfak']) in says(s) and {'notify':'file','says':'From Mutfak: a.txt'} in s.log(),(says(s)[:3],s.log()[-3:])); c('so does the icon beside the clock','Mutfak' in s.get()['tip'],s.get()['tip'])
        g=window(b,s); g.click('#devb'); g.wait_for_timeout(200); g.click('#forget'); c('"Forget all" asks once more',g.inner_text('#forget')=='Are you sure?' and len(names(s))==2); g.click('#forget'); c('and then everybody is gone',until(lambda:all(p.ev("app.classList.contains('pair')") for p in (A,I,L,P)) and names(s)==[] and 'appears here' in g.inner_text('#devl'),6) is not None,(names(s),g.inner_text('#devl')[:80])); c('the keys are gone from the settings too',kept(s)['devices']==[]); b.close()

class Pipe:
    """Another address of the same PC, which can stop working."""
    def __init__(s,port,to):
        s.l=socket.create_server(('127.0.0.1',port)); s.open=[]; s.to=to; threading.Thread(target=s.run,daemon=True).start()
    def run(s):
        while True:
            try: a,_=s.l.accept()
            except OSError: return
            b=socket.create_connection(('127.0.0.1',s.to)); s.open+=[a,b]; [threading.Thread(target=s.carry,args=x,daemon=True).start() for x in ((a,b),(b,a))]
    def carry(s,a,b):
        try:
            while d:=a.recv(65536): b.sendall(d)
        except OSError: pass
        for x in (a,b):
            try: x.shutdown(2)
            except OSError: pass
    def stop(s):
        for x in (s.l,*s.open):
            try: x.shutdown(2)
            except OSError: pass
def other(pw):
    """The address a page came from stops working, and the PC still answers under another one: everything goes on there, not only the conversation."""
    with Server(2855) as s:
        b=pw.chromium.launch(args=ARGS); w,k=s.join('iPhone'); w.close(); way=Pipe(2856,2855); s.set(vol=[45,False,'TV']); p=page(pw,b,s,f'http://127.0.0.1:2856/#k={k}').on(); p.ev('closeSheet()'); c('a page from one address of the PC',p.ev("way.where().at")=='127.0.0.1:2856'); p.ev("window.same=1;0"); way.stop()
        c('that one is gone: it finds the other',p.until("live&&way.where&&window.same===1",20000) and until(lambda:len(s.state['phones'])==1,8) is not None,p.ev("$('stt').textContent"))
        r=p.ev("""async()=>{const o={};for(const[k,f]of Object.entries({clipboard:async()=>{await way.post('/clip?k=t','from the phone');return new TextDecoder().decode(await way.get('/clip'))},file:()=>way.put(new File(['x'.repeat(300000)],'other.txt',{type:'text/plain'}),'other.txt',()=>{}),picture:()=>way.put(new File([new Uint8Array(9)],'p.jpg',{type:'image/jpeg'}),'p.jpg',()=>{}),theme:async()=>(await(await fetch(await way.keep('/theme/oven/phone'))).json()).pics.length}))try{o[k]=await f()}catch(e){o[k]='failed: '+(e.why||e.message||e)}return o}""")
        c('  … the clipboard goes both ways',r['clipboard']=='tfrom the phone',r); c('  … files arrive',r['file']=='other.txt' and r['picture']=='p.jpg',r); c('  … and themes come',isinstance(r['theme'],int) and r['theme']>20,r); p.ev("ask({t:'skin',v:'oven'})"); c('  … and are worn, with their pictures',p.until("SKIN==='oven'",8000) and p.until("[...document.images].filter(i=>i.src.includes('/theme/')).every(i=>i.naturalWidth)",8000),p.ev("SKIN")); c('no page errors',not [e for e in p.errors if 'net::' not in e and 'WebSocket' not in e],p.errors[:3])
        # who may read an answer
        head=lambda path,**h:urllib.request.Request(s.base+path,headers=h); get=lambda path,**h:OPEN.open(head(path,**h),timeout=5).headers.get('Access-Control-Allow-Origin')
        c('only pages of this network can read what the PC answers',get('/id',Origin='http://192.168.1.5:2665')=='http://192.168.1.5:2665' and not any(get('/id',**h) for h in ({},{'Origin':'https://example.org'},{'Origin':'http://example.org'},{'Origin':'null'},{'Origin':'http://evil'})),None)
        def opt(o):
            try: return OPEN.open(urllib.request.Request(s.base+'/up',method='OPTIONS',headers={'Origin':o}),timeout=5).status
            except urllib.error.HTTPError as e: return e.code
        c('  … nor does any other page hear that it may ask',opt('http://cookimote.local')==204 and opt('https://example.org')==405,(opt('http://cookimote.local'),opt('https://example.org'))); b.close()

def sealed(pw):
    """The keys stand in the settings only as Windows covers them, and what cannot be opened is thrown out."""
    with Server(2854) as s:
        w,k=s.join('Phone'); w.close(); t=open(s.home+'/settings.json').read(); c('no key can be read in the settings',k.split('.')[1] not in t and s.key.split('.')[1] not in t and s.link().split('.')[-1] not in t); j=json.loads(t); s.p.kill(); s.p.wait(); j['devices'][0]['keys'][0]['key']='from another PC'; json.dump(j,open(s.home+'/settings.json','w')); s2=Server(2854,home=s.home); c('a key of another PC is no key',len(names(s2))==1,names(s2)); s2.p.kill(); s2.p.wait()
def storm(pw):
    """Names, removals and arrivals from all sides at the same moment."""
    import threading
    with Server(2855) as s:
        R=random.Random(7); s.set(card=''); L=[s.join(f'P{i}') for i in range(8)]; bad=[]
        def go(i):
            for n in range(15): L[i][0].send(json.dumps({'t':'name','v':R.choice(['Same','same','Salon','x'])})); time.sleep(R.random()*.01)
        t=[threading.Thread(target=go,args=(i,)) for i in range(8)]; [x.start() for x in t]; [x.join() for x in t]; time.sleep(.3); l=[n.lower() for n in names(s)]; c('eight phones that all want the same name: nobody gets the name of another',len(l)==len(set(l))==9,l); ids=[d['id'] for d in s.state['devices']]
        for i in ids[:4]: s.win.send(json.dumps({'t':'remove','id':i}))
        c('four are taken off at once, five stay',s.until(lambda w:len(w['devices'])==5),names(s)); s.win.send('{"t":"remove","id":"nobody"}'); s.win.send('{"t":"rename","id":"nobody","v":"x"}'); s.win.send('{"t":"rename"}'); s.win.send('{"t":"remove"}'); time.sleep(.2); c('somebody who is not there cannot be taken off',len(names(s))==5); [w.close() for w,_ in L]
if __name__=='__main__':
    only=sys.argv[1:]
    with sync_playwright() as pw:
        for f in (four,tickets,moves,once,other,sealed,storm):
            if not only or f.__name__ in only: print(f'-- {f.__name__}'); f(pw)
    c.end()
