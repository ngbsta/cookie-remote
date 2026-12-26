"""The log on the PC: every reason why something does not work has to be in it, and nothing that belongs to a person."""
from common import *
from client import Ws, join
import io, re
from PIL import Image
def main():
    c=Check(); home=tempfile.mkdtemp(prefix='cookimote-t-')
    with Server(2798,home=home) as s, sync_playwright() as pw:
        log=lambda n='cookimote.log': open(os.path.join(home,n),encoding='utf-8').read() if os.path.exists(os.path.join(home,n)) else ''
        def said(t,sec=4):
            e=time.time()+sec
            while time.time()<e:
                if re.search(t,log()): return True
                time.sleep(.03)
            return False
        c('it begins with the version and the system',said(r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3}  start    \d+\.\d+\.\d+-\d+ on a pretend PC, \d+ processors'),log()[:300]); c('  … and with the ports',said(r'network  ports \[2798\]'))
        # why somebody does not get in
        p=Phone(pw,s).on(); p.wait(600); c('a phone: which kind, which browser, from where',said(r'phone    device \w{4} is in, home') and said(r'is iPhone, iOS 26\.1, Safari 26\.1, from its home screen'),log())
        t=s.link().split('#t=')[1]; w,a,_=join('127.0.0.1',s.port,'Second',ticket=t[:-3]+'xyz'); w.close(); c('a QR code that was used',said('was not let in: the QR code was used or too old'),log()[-600:])
        w,a,_=join('127.0.0.1',s.port,'Third',code='000000' if s.state.get('code')!='000000' else '111111'); w.close(); c('wrong digits',said('was not let in: wrong digits'),log()[-600:]); s.set(guard=1)
        w=Ws('127.0.0.1',s.port,auth=False); w.json(); w.send('{"t":"auth","v":2,"min":1,"c":"x","h":"y"}') ; w.send('{"t":"auth","v":99,"min":99,"c":"x","h":"y"}'); w.close(); c('a phone that is newer',said('it is newer than this version understands'),log()[-600:]); s.set(guard=1)
        w=Ws('127.0.0.1',s.port,auth=False); w.json(); w.send('{"t":"auth","v":3,"min":3,"d":"nobody00","c":"x","h":"y"}'); time.sleep(.2); w.close(); c('a phone that was taken off the list',said('its key is not on the list any more'),log()[-600:])
        # what does not work on the PC
        s.set(anim=3); p.ev("store.set('hints',9);go('scr')"); c('the screen cannot be seen: with the reason',said('event    screen-failed'),log()[-600:]); s.set(anim=0); p.ev("go('pad')")
        s.set(shows=[]); s.set(shows=[dict(src='x',app='X',title='A Film Nobody Should Know',play=True,dur=9e6,seek=True)]); p.wait(1300); p.ev("ask({t:'win',i:'424242',do:'front'})"); c('a window that is gone',said('window   front did not work'),log()[-600:]); p.ev("ask({t:'win',i:'1',do:'my secret word'})"); c('  … and only words that are known',said('window   something else did not work') and 'my secret' not in log(),log()[-300:])
        # how the live screen went, once nobody looks any more
        s.set(anim=1); p.ev("go('scr')"); p.wait(11_500); p.ev("go('pad')"); s.set(anim=0); c('how the live screen went, in one line',said(r'screen   device \w{4} looked for 1[1-3] s, home, \d+x\d+: \d+ pictures a second in \d+ s of motion, \d+ in the worst; seen after \d+ ms, \d+ in the worst; \d+ KB a second, \d+ at most; quality 1 allows 74, it was \d+ to \d+, \d+ on average'),log()[-600:])
        p.ev("go('scr')"); p.wait(1500); p.ev("go('pad')"); p.wait(500); c('  … and nothing about a short look',log().count(' looked for ')==1,log()[-600:])
        # faults on the phone, also while there is no connection
        p.ev("setTimeout(()=>{null.x},0);0"); c('a fault on the phone, and where it was',said(r'device \w{4}, \d s ago: TypeError: .*\(.*\d+:\d+'),log()[-600:]); s.p.send_signal(19); p.until('!live',12000); p.ev("setTimeout(()=>{undefinedThing()},0);0"); p.wait(200); s.p.send_signal(18); p.until('live',15000); c('one from a time without a connection comes later',said('ReferenceError: undefinedThing is not defined',8),log()[-900:]); c('  … and why there was none',said(r'the connection broke after \d+ s, \d+ ms after the last word'),log()[-900:])
        # nothing of anybody
        secret=dict(typed='hunter2 Passwort',clip='ein geheimer Text',file='Mein Tagebuch 1984.pdf',film='A Film Nobody Should Know',by='Unknown Singer',link='https://secret.example.org/my/account?id=77',window='Letter to my lawyer - Word',name='Annas Telefon')
        p.ev(f"way.send('t'+{json.dumps(secret['typed'])});0"); s.set(clip={'text':secret['clip']}); p.ev("way.get('/clip').then(()=>0)"); p.ev(f"way.post('/clip?k=t',{json.dumps(secret['clip'])}).then(()=>0)"); p.ev(f"way.put(new File(['x'],{json.dumps(secret['file'])}),{json.dumps(secret['file'])},()=>{{}}).then(()=>0,()=>0)"); s.set(shows=[dict(src='vlc',app='VLC',title=secret['film'],by=secret['by'],play=True,dur=9e6,seek=True)],wins=[[7,'winword',secret['window'],'']]); p.ev("ask({t:'wins'})"); p.ev(f"ask({{t:'link',u:{json.dumps(secret['link'])}}});ask({{t:'name',v:{json.dumps(secret['name'])}}});ask({{t:'favs',l:[{{name:'My bank',url:'https://my.bank.example'}}]}})"); p.wait(300); p.ev("ask({t:'open',i:0})"); p.ev(f"setTimeout(()=>{{throw new Error('cannot read \"'+{json.dumps(secret['typed'])}+'\" from '+{json.dumps(secret['link'])})}},0);0"); p.wait(1500); pc=p.ev('info.pc'); own=p.ev("store.get('own')"); p.close(); time.sleep(.6); all_=log(); c('the lines about it are there',all(k in all_ for k in ('event    file','event    clip-in','event    link','Error: cannot read')),all_[-900:])
        for k,v in secret.items(): c(f'nothing of it: {k}',not any(x.lower() in all_.lower() for x in ([v]+[x for x in re.split(r'[^\w.]+',v) if len(x)>5])),[l for l in all_.split('\n') if any(x.lower() in l.lower() for x in re.split(r'[^\w.]+',v) if len(x)>5)][:3])
        c('nor the name of the PC, a key, a code or a whole address',not any(x and x in all_ for x in (pc,own.split('.')[1],s.key,s.state.get('code'),'127.0.0.1','my.bank','My bank')),[x for x in (pc,own,s.state.get('code'),'127.0.0.1','my.bank') if x and x in all_])
        # its size
        w,k=s.join('Loud'); n=0
        while not log('cookimote.old.log') and n<9000: w.send(json.dumps({'t':'oops','l':[[i,'x'*150+str(n+i)] for i in range(12)]})); n+=12; time.sleep(.001)
        time.sleep(.4); sizes=[os.path.getsize(os.path.join(home,f)) for f in ('cookimote.log','cookimote.old.log')]; c('it does not grow for ever: the older part gives way',max(sizes)<330_000,sizes); lines=log().count('\n'); [w.send('{"t":"oops","l":[[1,"the same thing"]]}') for _ in range(300)]; time.sleep(.4); w.send('{"t":"oops","l":[[1,"another"]]}'); time.sleep(.2); c('the same line again and again is only counted',log().count('\n')-lines<6 and re.search(r'… 299 more of these',log()),log()[-400:]); w.close()
    c.end()
if __name__=='__main__': main()
