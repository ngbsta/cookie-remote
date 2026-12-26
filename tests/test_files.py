"""Files from the PC to a phone: who gets them, under which address, whole and in parts, what happens to a file in between, and what a stranger gets (nothing).
test_files.py [part …]   parts: list twins fetch parts several wrong gone cloud choice clip zip huge come page
`come` is the other way: what the PC says about files that a phone has sent."""
import glob, hashlib, http.client, io, re, socket, struct, threading, zipfile
from common import *
from client import Ws, join
NAMES=['Fotoğraf ığüşöç.jpg','写真 🍪.png','a & b %20 100%.txt','-dash.pdf','no ending','.hidden','ü'*110+'.mp4','two  spaces .txt','quote \' `$(x)`.txt']
class Phone_:
    """A phone without a browser that listens all the time."""
    def __init__(s,srv,name='Phone',at=None,key=None):
        s.srv=srv; s.at=at; s.heard=[]
        if key: s.w,s.key=Ws('127.0.0.1',srv.port,key=key,at=at),key
        else: s.w,said,s.key=join('127.0.0.1',srv.port,name,ticket=srv.link().split('#t=')[1],at=at); assert s.key,said
        s.info=s.w.info; s.id=s.info['me']['id']; s.l=s.info.get('files',[]); s.w.s.settimeout(None); s.on=True; s.n=0; s.lock=threading.Lock(); threading.Thread(target=s.listen,daemon=True).start(); threading.Thread(target=s.beat,daemon=True).start()
    def listen(s):
        try:
            while True:
                m=s.w.json(); s.heard.append(m)
                if m.get('t')=='files': s.l=m['l']
        except Exception: s.on=False
    def beat(s):
        while s.on:
            s.n+=1
            try: s.say(f'p{s.n},3')
            except OSError: break
            time.sleep(1)
    def say(s,m):
        with s.lock: s.w.send(m if isinstance(m,str) else json.dumps(m))
    def tell(s,x,do): s.say(dict(t='file',id=x['id'],do=do))
    def until(s,f,sec=4): return until(lambda:f(s.l),sec)
    def way(s,x,what=None):
        """The address under which it is fetched."""
        k=s.w.uncover(x['k'],x['n'],'files'); return f"/get/{k}/{what if what is not None else 0}/{urllib.parse.quote(x['f'][what][0] if isinstance(what,int) else 'all.zip')}"
    def get(s,path,method='GET',at=None,cut=None,**head):
        """An answer as (code, headers, body). `cut`: goes away after so many bytes."""
        c=http.client.HTTPConnection('127.0.0.1',s.srv.port,timeout=20,source_address=((at or s.at),0) if (at or s.at) else None); c.request(method,path,headers={k.replace('_','-'):v for k,v in head.items()}); r=c.getresponse()
        if cut is not None: b=r.read(cut); c.sock.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,b'\1\0\0\0\0\0\0\0') if c.sock else None; r.close(); c.close(); return r.status,dict(r.getheaders()),b
        b=r.read(); c.close(); return r.status,dict(r.getheaders()),b
    def close(s):
        s.on=False
        try: s.w.s.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        s.w.close()
def sha(b): return hashlib.sha256(b).hexdigest()
class Files:
    def __init__(s): s.d=tempfile.mkdtemp(prefix='cookimote-f-')
    def make(s,name,size=1000,seed=1):
        p=os.path.join(s.d,name); os.makedirs(os.path.dirname(p),exist_ok=True); b=(hashlib.sha256(f'{name}{seed}'.encode()).digest()*(size//32+1))[:size]; open(p,'wb').write(b); return p
    def photo(s,name): from PIL import Image; p=os.path.join(s.d,name); Image.effect_noise((160,120),60).convert('RGB').save(p,'JPEG'); return p
    def close(s): shutil.rmtree(s.d,ignore_errors=True)
def send(srv,*l): return srv.get('/test/send?j='+urllib.parse.quote(json.dumps(list(l))))
def state(srv,id): return next((x['s'] for x in srv.state['sends'] if x['id']==id),None)
c=Check()

def list_(s,f):
    a=Phone_(s,'Phone A'); b=Phone_(s,'Phone B',at='127.0.0.7'); c('nobody has anything at first',a.l==[] and 'files' in a.info,a.l)
    p=f.make(NAMES[0],5000); s.until(lambda x:len(x['phones'])==2,20); b.close(); s.until(lambda x:len(x['phones'])==1,20); send(s,p); a.until(lambda l:l,20); x=a.l[0]; c('the only phone that is there gets it, without a question',len(a.l)==1 and x['s']=='wait' and s.state['ask'] is None,a.l); c('  … with its name, how large it is and what it is',x['f']==[[NAMES[0],5000,'image/jpeg']] and x['size']==5000,x); c('  … and not where it is on the PC',f.d not in json.dumps(a.heard) and os.path.basename(f.d) not in json.dumps(a.heard)); c('  … the secret part of its address is covered',a.w.uncover(x['k'],x['n'],'files') not in json.dumps(a.heard,ensure_ascii=False) and len(a.w.uncover(x['k'],x['n'],'files'))>=26)
    w=s.state['sends'][0]; c('the window tells for whom it is and how it stands',(w['to'],w['on'],w['n'],w['name'],w['s'])==('Phone A',True,1,NAMES[0],'wait'),w)
    b=Phone_(s,key=b.key,at='127.0.0.7'); time.sleep(.3); c('another phone hears nothing of it',b.l==[] and not [m for m in b.heard if m.get('t')=='files'],b.heard[-3:])
    a2=Phone_(s,key=a.key); c('the same phone in another place finds it too, with the greeting',[y['id'] for y in a2.l]==[x['id']],a2.l); c('  … covered anew',a2.l[0]['k']!=x['k'] and a2.w.uncover(a2.l[0]['k'],a2.l[0]['n'],'files')==a.w.uncover(x['k'],x['n'],'files')); a2.close()
    # Several at once are one sending. Two sendings stay apart.
    l=[f.make(n,300) for n in NAMES]; s.until(lambda x:len(x['phones'])==2,20); b.close(); s.until(lambda x:len(x['phones'])==1,20); send(s,*l); a.until(lambda l:len(l)==2,20); c('several files are one sending, the newest on top',[len(y['f']) for y in a.l]==[len(NAMES),1] and [g[0] for g in a.l[0]['f']]==NAMES,[y['f'] for y in a.l])
    a.tell(a.l[1],'no'); a.until(lambda l:len(l)==1); c('the phone does not want one: it is off its list, and the PC knows',len(a.l)==1 and state(s,x['id'])=='left',s.state['sends'])
    s.win.send(json.dumps(dict(t='unsend',id=a.l[0]['id']))); a.until(lambda l:not l); c('taken back on the PC: it is gone from the phone',a.l==[] and s.until(lambda y:len(y['sends'])==1),(a.l,len(s.state['sends']))); a.close()
def twins(s,f):
    """Two copies of the program hand in files in the same instant, as after it was started by the first of them."""
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); one=[f.make(f'eins {i}.txt') for i in range(2)]; two=[f.make(f'zwei {i}.txt') for i in range(3)]; bad=[]; s.clear()
    for _ in range(80):
        known={x['id'] for x in a.l}; go=threading.Barrier(2); l=[threading.Thread(target=lambda w: (go.wait(),send(s,*w)),args=(w,)) for w in (one,two)]; [t.start() for t in l]; [t.join() for t in l]
        a.until(lambda l:sum(len(x['f']) for x in l if x['id'] not in known)==5); new=[x for x in a.l if x['id'] not in known]
        if sorted([y[0] for y in x['f']] for x in new)!=[[os.path.basename(y) for y in w] for w in (one,two)]: bad.append([len(x['f']) for x in new])
        for x in new: a.tell(x,'no')
        a.until(lambda l:not any(x['id'] in {y['id'] for y in new} for x in l))
    c('two at the same moment are two, eighty times over',not bad,bad); c('  … and no window comes up for it',{'window':True} not in s.log(),s.log()); a.close()
def fetch(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); l=[f.make(n,70000+i) for i,n in enumerate(NAMES)]; send(s,*l); a.until(lambda l:l); x=a.l[0]; bad=[]
    for i,(n,p) in enumerate(zip(NAMES,l)):
        code,h,b=a.get(a.way(x,i)); m=re.search(r"filename\*=UTF-8''(\S+)",h.get('Content-Disposition','')); got=urllib.parse.unquote(m[1]) if m else None
        if not(code==200 and b==open(p,'rb').read() and got==n and h['Content-Disposition'].startswith('attachment')): bad.append((n,code,len(b),h))
    c('every file comes as it is, under its own name',not bad,bad); c('  … and then the PC says that it has arrived',s.until(lambda x:x['sends'][0]['s']=='there'),s.state['sends'][0]); c('  … never that it was kept',not re.search(r'saved|kaydedildi',json.dumps(s.state['log'],ensure_ascii=False)),s.state['log'][:3])
    c('  … the phone is told too, and can fetch it again for a while',a.until(lambda l:l and l[0]['s']=='there') and a.get(a.way(x,0))[0]==200,a.l)
    e=f.make('empty.txt',0); send(s,e); a.until(lambda l:len(l)==2); y=a.l[0]; r=a.get(a.way(y,0)); c('an empty file',r[0]==200 and r[2]==b'' and s.until(lambda x:x['sends'][0]['s']=='there'),(r,s.state['sends'][0]))
    p=f.make('look.jpg',9000); send(s,p); a.until(lambda l:len(l)==3); z=a.l[0]; r=a.get(a.way(z,0)+'?see=1'); time.sleep(.3); k=a.get(a.way(z,0)+'?keep=1','HEAD')[1]; c('something to be kept is of a kind that no browser shows, but it is still called what it is',k['Content-Type']=='application/octet-stream' and 'look.jpg' in k['Content-Disposition'] and k['Content-Disposition'].startswith('attachment'),k); c('a photo can be shown, which does not count as taken',r[0]==200 and r[1]['Content-Disposition'].startswith('inline') and state(s,z['id'])=='wait',(r[1],state(s,z['id'])))
    q=f.make('page.html',900); send(s,q); a.until(lambda l:len(l)==4); r=a.get(a.way(a.l[0],0)+'?see=1'); c('  … but nothing else is, least of all a page',r[1]['Content-Disposition'].startswith('attachment') and 'html' not in r[1]['Content-Type'] and "default-src 'none'" in r[1]['Content-Security-Policy'],r[1])
    r=a.get(a.way(z,0),'HEAD'); c('HEAD tells how large it is and sends nothing',r[0]==200 and r[1]['Content-Length']=='9000' and r[2]==b'' and state(s,z['id'])=='wait',r); a.close()
def parts(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); p=f.make('film.mp4',6_000_001); b=open(p,'rb').read(); send(s,p); a.until(lambda l:l); x=a.l[0]; u=a.way(x,0)
    r=a.get(u,Range='bytes=0-1'); tag=r[1]['ETag']; c('two bytes to try',r[0]==206 and r[2]==b[:2] and r[1]['Content-Range']=='bytes 0-1/6000001' and r[1]['Accept-Ranges']=='bytes',r[1]); c('  … that is not all of it',state(s,x['id'])!='there')
    r=a.get(u,cut=2_500_000); c('the connection breaks in the middle: it has not arrived',len(r[2])==2_500_000 and not until(lambda:state(s,x['id'])=='there',1),state(s,x['id']))
    r=a.get(u,Range='bytes=2500000-',If_Range=tag); c('  … and goes on where it was',r[0]==206 and r[2]==b[2_500_000:] and s.until(lambda y:y['sends'][0]['s']=='there'),(r[0],len(r[2]),state(s,x['id'])))
    c('a part beyond the end',a.get(u,Range='bytes=6000001-')[0]==416); r=a.get(u,Range='bytes=5-9',If_Range='"other"'); c('whoever has the beginning of something else gets all of it',r[0]==200 and len(r[2])==len(b),r[0]); r=a.get(u,Range='bytes=-10'); c('the last ten bytes',r[0]==206 and r[2]==b[-10:])
    sent=[m['p'] for m in a.heard if m.get('t')=='sent']; c('the phone hears how far it is',sent and all(0<=v<=1 for v in sent),sent); a.close()
def several(s,f):
    """Chrome on Android fetches a larger file in three parts at once, and hangs up on each as soon as it has what it wants of it."""
    n=30_000_000; p=f.make('film.mkv',n); a=Phone_(s,'Phone A'); third=n//3; b=open(p,'rb').read()
    def run(cuts,name,want,order=(0,1,2)):
        send(s,p); a.until(lambda l:l and l[0]['s']=='wait'); x=a.l[0]; way=a.way(x); got=[b'']*3; go=[threading.Event() for _ in range(3)]; begun=[threading.Event() for _ in range(3)]
        def part(i):
            k=http.client.HTTPConnection('127.0.0.1',s.port,timeout=20); k.request('GET',way,headers={'Range':f'bytes={i*third}-'} if i else {}); r=k.getresponse(); l=[r.read(1000)]; begun[i].set(); go[i].wait(10); left=cuts[i]-1000
            while left>0:
                q=r.read(min(left,1<<16))
                if not q: break
                l.append(q); left-=len(q)
            got[i]=b''.join(l); r.close(); k.close()
        t=[threading.Thread(target=part,args=(i,)) for i in range(3)]
        for i in range(3): t[i].start(); begun[i].wait(5)
        for i in order: go[i].set(); t[i].join(20)
        full=all(got[i]==b[i*third:i*third+cuts[i]] for i in range(3)); time.sleep(.3); r=until(lambda:state(s,x['id'])=='there',3) is not None; c(name,full and r==want,(full,state(s,x['id']))); a.tell(x,'no'); a.until(lambda l:not l)
    run([third,third,third],'three connections, each closed where the next one has begun: it has arrived',True); run([third,third,third],'  … also if the last part is there first',True,(2,1,0)); run([third,third-3_000_000,third],'  … not if one of them broke before that',False)
def wrong(s,f):
    a=Phone_(s,'Phone A',at='127.0.0.3'); s.until(lambda x:len(x['phones'])==1); p=f.make('mine.txt',500); send(s,p); a.until(lambda l:l); x=a.l[0]; u=a.way(x,0); b=Phone_(s,'Phone B',at='127.0.0.4'); key=u.split('/')[2]
    tried={'another device with the right address':a.get(u,at='127.0.0.4'),'nobody in particular':a.get(u,at='127.0.0.9'),'a made-up address':a.get(u.replace(key,'a'*32)),'half of the key':a.get(u.replace(key,key[:16])),'no key':a.get('/get//0/mine.txt'),'no file of that number':a.get(f'/get/{key}/1/mine.txt'),'a path on the PC':a.get(f'/get/{key}/'+urllib.parse.quote('../../etc/passwd',safe='')+'/x'),'a path in the name':a.get(f'/get/{key}/..%2f..%2fetc%2fpasswd'),'a path instead of the key':a.get('/get/..%2f..%2f..%2fetc%2fpasswd/0/x')}
    for n,r in tried.items(): c(f'{n}: nothing',r[0]==404 and b'text' in r[1]['Content-Type'].encode() and open(p,'rb').read()[:32] not in r[2],r[:2])
    c('the token of the connection opens it no more than anything else does',a.get(f"/get/{x['id']}/0/mine.txt?s={a.w.token}")[0]==404); t=lambda ph,q:ph.get(f'/get?{q}&s={ph.w.token}')
    c('by the number of the sending: only the phone it is for',t(a,f"id={x['id']}&i=0&from=0&n=99&look=1")[2]==open(p,'rb').read()[:99] and t(b,f"id={x['id']}&i=0&from=0&n=99")[0]==410 and a.get(f"/get?id={x['id']}&i=0&from=0&n=99")[0]==403 and t(a,'id=../../etc/passwd&i=0&from=0&n=99')[0]==410 and t(a,f"id={x['id']}&i=7&from=0&n=99")[0]==410 and t(a,f"id={x['id']}&i=-1&from=0&n=9&look=1")[0] in(200,410))
    c('  … the same for its small picture',b.get(f"/thumb?id={x['id']}&i=0&s={b.w.token}")[0]==404 and a.get(f"/thumb?id={x['id']}&i=0")[0]==403); b.tell(x,'no'); b.tell(x,'got'); time.sleep(.3); c('another phone cannot take it off the list either',state(s,x['id'])=='wait' and len(a.l)==1)
    c('nothing of the names is in the log',not any(n in open(os.path.join(s.home,'cookimote.log'),encoding='utf-8').read() for n in ('mine','.txt',f.d))); c('  … and nothing is written down',not any('mine' in open(os.path.join(r,n),encoding='utf-8',errors='replace').read() for r,_,l in os.walk(s.home) for n in l))
    s.win.send(json.dumps(dict(t='remove',id=a.id))); s.until(lambda y:not any(d['id']==a.id for d in y['devices'])); r=a.get(u); c('the phone is taken off the list: its files are gone with it',r[0]==404 and s.until(lambda y:not y['sends']),(r[0],s.state['sends'])); b.close(); a.close()
def gone(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1)
    def one(n,do,size=400000): p=f.make(n,size); send(s,p); a.until(lambda l:l and l[0]['f'][0][0]==n); do(p); return a.l[0],p
    x,p=one('had.txt',lambda p:None); u=a.way(x,0); c('the phone fetches it in pieces',a.get(f"/get?id={x['id']}&i=0&from=0&n=1000000&s={a.w.token}")[2]==open(p,'rb').read()); a.tell(x,'got'); s.until(lambda y:y['sends'][0]['s']=='there'); r=a.get(u)[0]; c('  … and says that it has it: from then on the address is dead',r in(404,410),r)
    x,p=one('deleted.txt',os.remove); r=a.get(a.way(x,0)); c('deleted meanwhile: the phone gets the reason, in words',r[0]==410 and b'<html' in r[2] and a.until(lambda l:l[0]['s']=='gone'),(r,a.l)); c('  … and so does the PC',state(s,x['id'])=='gone')
    x,p=one('changed.txt',lambda p:open(p,'ab').write(b'!')); r=a.get(a.way(x,0)); c('changed meanwhile: not sent',r[0]==410 and a.until(lambda l:l[0]['s']=='changed'),(r[0],a.l)); a.tell(a.l[0],'no'); c('  … and taken off the list by hand',a.until(lambda l:all(y['id']!=x['id'] for y in l)),a.l)
    x,p=one('locked.txt',lambda p:s.set(locked=[p])); r=a.get(a.way(x,0)); c('another program holds on to it: not now, but it stays',r[0]==423 and state(s,x['id'])=='wait',(r[0],state(s,x['id']))); s.set(locked=[]); c('  … and once it is free it comes',a.get(a.way(x,0))[2]==open(p,'rb').read())
    x,p=one('grows.bin',lambda p:0,40_000_000); h=http.client.HTTPConnection('127.0.0.1',s.port,timeout=20); h.sock=socket.socket(); h.sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,65536); h.sock.connect(('127.0.0.1',s.port)); h.request('GET',a.way(x,0)); r=h.getresponse(); n=len(r.read(1_000_000)); os.utime(p,(1,1))
    try:
        while (b:=r.read(1<<20)): n+=len(b)
    except http.client.IncompleteRead as e: n+=len(e.partial)
    except OSError: pass
    c('changed while it is on its way: the phone gets no broken file, but a broken connection',n<40_000_000 and state(s,x['id'])!='there',n)
    x,p=one('back.txt',lambda p:0); s.win.send(json.dumps(dict(t='unsend',id=x['id']))); a.until(lambda l:all(y['id']!=x['id'] for y in l)); c('taken back: its address is dead',a.get(a.way(x,0))[0]==404); a.close()
def cloud(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); p=f.make('far.pdf',2000); s.set(cloud=[p]); send(s,p); c('only its name is on the PC: it is fetched first, and the phone hears nothing yet',s.until(lambda x:x['sends'] and x['sends'][0]['s']=='come') and a.l==[],(s.state['sends'],a.l)); c('  … then it is there',a.until(lambda l:l and l[0]['s']=='wait') and a.get(a.way(a.l[0],0))[0]==200)
    p=f.make('never.pdf',2000); s.set(cloud=[p]); send(s,p); c('it does not come: the PC says so',s.until(lambda x:x['sends'][0]['s']=='cloud',4),s.state['sends'][0]); a.close()
def choice(s,f):
    p=f.make('x.txt'); d=os.path.join(f.d,'folder'); os.makedirs(d,exist_ok=True); s.clear(); a=Phone_(s,'Phone A',at='127.0.0.3'); b=Phone_(s,'Phone B',at='127.0.0.4'); s.until(lambda x:len(x['phones'])==2); a.say('m1,1'); time.sleep(.05); b.say('m1,1'); time.sleep(.2)
    send(s,p); q=s.state['ask'] or (s.until(lambda x:x['ask']) and s.state['ask']); c('two phones are there: the PC asks, the one that was used last on top',q and [t['name'] for t in q['to']]==['Phone B','Phone A'] and q['name']=='x.txt' and a.l==b.l==[],q); c('  … and the window comes up for it',{'window':True} in s.log(),s.log()); s.win.send(json.dumps(dict(t='to',id=a.id))); a.until(lambda l:l); c('  … the answer counts',len(a.l)==1 and b.l==[] and s.state['ask'] is None,(a.l,b.l)); c('  … and it goes away again',s.log()[-1]=={'window':False},s.log()[-1])
    a.say('m1,1'); time.sleep(.1); send(s,p); s.until(lambda x:x['ask']); c('now the other one was used last',[t['name'] for t in s.state['ask']['to']]==['Phone A','Phone B'],s.state['ask']); s.win.send(json.dumps(dict(t='to',id=None))); c('no answer: it goes nowhere',s.until(lambda x:not x['ask']) and len(a.l)==1 and b.l==[])
    send(s,p); s.until(lambda x:x['ask']); b.close(); s.until(lambda x:len(x['phones'])==1); send(s,f.make('y.txt')); s.until(lambda x:x['ask'] and x['ask']['n']==2); c('nobody has answered, one of the two goes, and more is chosen: it is still a question',s.state['ask'] and s.state['ask']['n']==2 and len(a.l)==1 and len(s.state['sends'])==1,(s.state['ask'],len(a.l))); s.win.send(json.dumps(dict(t='to',id=None))); s.until(lambda x:not x['ask'])
    s.clear(); a.close(); b.close(); s.until(lambda x:not x['phones']); send(s,p); s.until(lambda x:x['ask']); c('nobody is there: everybody on the list can be chosen',s.state['ask'] and len(s.state['ask']['to'])==3 and not any(t['on'] for t in s.state['ask']['to']),s.state['ask']); s.win.send(json.dumps(dict(t='to',id=b.id))); s.until(lambda x:x['sends'] and x['sends'][0]['to']=='Phone B'); c('  … it waits, and the PC says for whom',any(m.get('notify')=='send-later' and 'Phone B' in m['says'] for m in s.log() if isinstance(m,dict)) and not s.state['sends'][0]['on'],s.log())
    b=Phone_(s,key=b.key,at='127.0.0.4'); c('  … until that phone comes',len(b.l)==1 and b.l[0]['s']=='wait',b.l); s.clear(); send(s,d); time.sleep(.3); c('a folder: not sent, and the PC says why',len(b.l)==1 and any(m.get('notify')=='send-folder' for m in s.log() if isinstance(m,dict)),s.log()); send(s,p,d); b.until(lambda l:len(l)==2); c('a folder among files: they go without it',len(b.l)==2 and len(b.l[0]['f'])==1); s.set(picks=[p]); s.win.send('{"t":"pick"}'); c('chosen in the window for it: the same',b.until(lambda l:len(l)==3),len(b.l))
    s.win.send('{"t":"forget"}'); s.until(lambda x:not x['devices']); send(s,p); s.until(lambda x:x['ask']); c('nobody has ever been there: the window comes up with its QR code',s.state['ask'] and s.state['ask']['to']==[] and {'window':True} in s.log()); n=Phone_(s,'First'); c('  … and the first phone gets it',n.until(lambda l:l) and s.until(lambda x:x['ask'] is None),(n.l,s.state['ask'])); n.close()
def clip(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); p,q=f.make('one.jpg'),f.make('two.jpg'); s.set(clip={'files':[p,q]}); r=a.get(f'/clip?s={a.w.token}')[2]; c('copied in the Explorer, asked for on the phone: a sending like any other',r[:1]==b'f' and a.until(lambda l:l) and a.l[0]['id']==r[1:].decode() and len(a.l[0]['f'])==2 and a.l[0]['asked'],(r,a.l)); s.set(clip={'files':[f.d]}); r=a.get(f'/clip?s={a.w.token}')[2]; c('a folder on the clipboard is nothing one could send',r==b'f' and len(a.l)==1,r); a.close()
def zip_(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); l=[f.make(n,90000+i) for i,n in enumerate(NAMES)]+[f.make('sub/no ending',55),f.make('empty',0)]; send(s,*l); a.until(lambda l:l); x=a.l[0]; code,h,b=a.get(a.way(x,'all')); z=zipfile.ZipFile(io.BytesIO(b)); c('all of them as one file',code==200 and z.testzip() is None and [z.read(i) for i in z.infolist()]==[open(p,'rb').read() for p in l],(code,h)); c('  … with their names, two that were the same apart',[i.filename for i in z.infolist()]==NAMES+['no ending (2)','empty'],[i.filename for i in z.infolist()]); c('  … it has arrived then',s.until(lambda y:y['sends'][0]['s']=='there'))
    cut=len(b)//2; r=a.get(a.way(x,'all'),Range=f'bytes={cut}-',If_Range=h['ETag']); c('  … it goes on in the middle, byte by byte the same',r[0]==206 and r[2]==b[cut:]); t=time.localtime(os.path.getmtime(l[0])); c('  … and knows when each was made',abs(time.mktime((*z.infolist()[0].date_time,0,0,-1))-time.mktime(time.gmtime(os.path.getmtime(l[0]))))<=3)
    open(tmp:=os.path.join(f.d,'z.zip'),'wb').write(b); u=subprocess.run(['unzip','-t',tmp],capture_output=True,text=True); c('  … other programs open it as well',u.returncode==0,u.stdout[-300:]+u.stderr[-300:]); a.close()
def huge(s,f):
    """More than 32 bits can count. Most of it is nothing, so it takes no room on the disk."""
    n=(5<<30)+77; p=os.path.join(f.d,'Gartenfest 5 GB.mkv'); marks={0:b'begin',(4<<30)-3:b'across',n-4:b'end!'}; none=bytes(1<<20)
    with open(p,'wb') as o:
        o.truncate(n)
        for at,m in marks.items(): o.seek(at); o.write(m)
    def right(at,b):
        e=none[:len(b)]
        for k,m in marks.items():
            if k<at+len(b) and k+len(m)>at: e=bytearray(e); lo,hi=max(k,at),min(k+len(m),at+len(b)); e[lo-at:hi-at]=m[lo-k:hi-k]
        return b==e
    def stream(path,take,stop=None,**head):
        q=http.client.HTTPConnection('127.0.0.1',s.port,timeout=60); q.request('GET',path,headers={k.replace('_','-'):v for k,v in head.items()}); r=q.getresponse(); got=0
        while (stop is None or got<stop) and (b:=r.read(1<<20)): take(got,b); got+=len(b)
        h=dict(r.getheaders()); q.close(); return r.status,h,got
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); send(s,p); a.until(lambda l:l); x=a.l[0]; c('5 GB: the phone is told how large it is',x['f'][0][1]==n,x); bad=[]; t=time.time()
    code,h,got=stream(a.way(x,0),lambda at,b:right(at,b) or bad.append(at),stop=(4<<30)+(1<<29)); c('  … it comes, and breaks off after 4.5 GB',code==200 and int(h['Content-Length'])==n and not bad and state(s,x['id'])!='there',(code,h,bad[:3]))
    code,h,rest=stream(a.way(x,0),lambda at,b:right(got+at,b) or bad.append(got+at),Range=f'bytes={got}-',If_Range=h['ETag']); c('  … it goes on from there to its last byte',code==206 and got+rest==n and not bad and s.until(lambda y:y['sends'][0]['s']=='there',9),(code,h,got+rest-n,bad[:3])); print(f'      {time.time()-t:.1f} s')
    q=f.make('Brief.txt',700); send(s,p,q); a.until(lambda l:len(l)==2 and len(l[0]['f'])==2); x=a.l[0]; tmp=os.path.join(f.d,'all.zip'); t=time.time()
    with open(tmp,'wb') as o:
        def put(at,b): o.seek(at); o.write(b) if b!=none[:len(b)] else 0
        code,h,got=stream(a.way(x,'all'),put); o.truncate(got)
    print(f'      {time.time()-t:.1f} s'); u=subprocess.run(['unzip','-t',tmp],capture_output=True,text=True); z=zipfile.ZipFile(tmp); c('  … and as one file with another one',code==200 and got==int(h['Content-Length']) and u.returncode==0 and [(i.filename,i.file_size) for i in z.infolist()]==[('Gartenfest 5 GB.mkv',n),('Brief.txt',700)],(code,h,u.stdout[-300:],u.stderr[-300:])); a.close()
# ---- on the page ----
IPHONE,DROID=None,'Mozilla/5.0 (Linux; Android 16; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36'
# The phone's own menu, as far as a page sees it. SAY: what it answers next, and nothing means that somebody has saved them.
MENU="""window.SAY=[];window.GIVEN=[];navigator.canShare=d=>!d.files.some(f=>/\\.never$/.test(f.name));navigator.share=async d=>{const no=SAY.shift();if(no==='hang')await new Promise(()=>{});if(no)throw new DOMException('what it says',no);const l=[];for(const f of d.files)l.push([f.name,f.size,f.type,[...new Uint8Array(await crypto.subtle.digest('SHA-256',await f.arrayBuffer()))].map(b=>b.toString(16).padStart(2,'0')).join('')]);GIVEN.push(l)};"""
PLAIN="Object.defineProperty(window,'isSecureContext',{value:false});"      # as at an address without https
def come(s,f):
    """However many a phone sends one after the other, the PC tells about them once."""
    a=Phone_(s,'Phone A',at='127.0.0.3'); b=Phone_(s,'Phone B',at='127.0.0.4')
    def put(p,name,size=2000,cut=None):
        k=socket.create_connection(('127.0.0.1',s.port),timeout=20,source_address=(p.at,0)); k.sendall(f'POST /up?n={urllib.parse.quote(name)}&s={p.w.token} HTTP/1.1\r\nHost: cookimote.local\r\nContent-Length: {size}\r\n\r\n'.encode()+bytes(cut or size))
        if cut: k.close(); return
        k.settimeout(20); d=k.recv(4000); k.close(); return json.loads(d.split(b'\r\n\r\n')[1])['name']
    def notes(): return [m for m in s.log() if isinstance(m,dict) and m.get('notify')=='files']
    s.clear(); one=put(a,'one & only.txt'); until(notes,4); c('one file: one notification, with its name',[(m['says'],m['files']) for m in notes()]==[(f'From Phone A: {one}',[one])],notes())
    s.clear(); l=[]
    for i in range(5): l.append(put(a,'photo.jpg')); time.sleep(.5 if i==2 else .05)
    c('  … and none while more are coming',not notes(),notes()); until(notes,4); time.sleep(1.6); c('five files: one notification for all of them, each under its own name',[(m['says'],m['files']) for m in notes()]==[('From Phone A: 5 files',l)] and len(set(l))==5,(notes(),l))
    s.clear(); x,y=put(a,'a.txt'),put(b,'b.txt'); z=put(b,'c.txt'); until(lambda:len(notes())==2,4); c('two phones at once: each has its own',sorted((m['says'],m['files']) for m in notes())==[(f'From Phone A: {x}',[x]),('From Phone B: 2 files',[y,z])],notes())
    s.clear(); put(a,'half.bin',900_000,cut=1000); time.sleep(.2); w=put(a,'whole.bin'); until(notes,4); c('one that did not arrive is not counted',[m['files'] for m in notes()]==[[w]],notes())
    s.clear(); put(a,'half.bin',900_000,cut=1000); time.sleep(2.2); c('  … and nothing is said if none did',not notes(),notes()); a.close(); b.close(); s.until(lambda x:not x['phones'])
def page(s,f):
    """What somebody sees and presses: the notice, the list among the shortcuts, and the ways into the phone's own places."""
    shown="noteE.classList.contains('on')"; says="($('notet').textContent+' | '+$('notes').textContent+' | '+[$('notel'),$('noteg')].filter(e=>!e.hidden).map(e=>e.textContent)).replace(/\u00a0/g,' ')"
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
        def phone(ua=IPHONE,more='',at=None,bars=186,**k):
            """bars: what a view over the page of an icon takes for itself."""
            p=Phone(pw,s,browser=b,ua=ua,scale=1,url='about:blank',standalone=ua is None and k.pop('icon',True),screen=dict(MINI,height=MINI['height']+bars*(ua is None)),**k); p.c.add_init_script(MENU*(ua is None)+more+"window.TICKS=0;"); p.g.goto((at or s.base)+'/#k='+s.key); p.on(); p.ev("store.set('add',1);store.set('hints',9);host.tick=()=>TICKS++;0"); p.wait(1800); p.ev(f"store.set('addr',['http://localhost:{s.port}']);closeSheet()");      # the name in the network is not known here
            p.wait(500); s.until(lambda x:len(x['phones'])==1); return p
        def later(p): p.ev("for(const x of [...inbox])over(x.id,'no')"); p.wait(400)
        what=lambda l:[[os.path.basename(x),os.path.getsize(x),hashlib.sha256(open(x,'rb').read()).hexdigest()] for x in l]; got=lambda p:[[[g[0],g[1],g[3]] for g in l] for l in p.ev('GIVEN')]
        # ---- an iPhone, with its own menu ----
        p=phone(); one=f.make('Fotoğraf ığüşöç.jpg',50_000); s.set(thumb=1); send(s,one); p.until(shown,3000); c('a notice at the top, with the name and how large it is',p.ev(says).startswith('Fotoğraf ığüşöç.jpg | 49 KB, from the PC | Later,Get'),p.ev(says)); p.wait(700)
        c('  … above the keys, below the tabs',p.ev("(()=>{const n=noteE.getBoundingClientRect(),t=$('tabs').getBoundingClientRect(),d=$('deck').getBoundingClientRect();return n.top>=t.bottom-6&&n.bottom<d.top})()")); p.wait(900); p.tap('#noteg'); p.until('GIVEN.length===1',4000); c('one tap, and the menu of the phone has it, whole and under its own name',got(p)==[what([one])],(got(p),what([one]))); c('  … the PC knows that it is there, and it is off the list here',s.until(lambda x:x['sends'][0]['s']=='there') and p.ev('inbox.length')==0 and not p.ev(shown),s.state['sends'][0]); c('  … one tick when it came, one for the tap',p.ev('TICKS')==2,p.ev('TICKS'))
        l=[f.make(n,4000+i) for i,n in enumerate(NAMES)]; send(s,*l); p.until(shown); c('several are one notice',p.ev(says).startswith('9 files | '),p.ev(says)); p.wait(1200); p.tap('#noteg'); p.until('GIVEN.length===2'); c('  … and one menu with all of them',got(p)[1]==what(l),got(p)[1])
        # the tap was too long ago
        big=f.make('Urlaub.mp4',42_000_000); p.ev("SAY=['NotAllowedError']"); send(s,big); p.until(shown); p.wait(700); p.tap('#noteg'); p.until("$('notes').textContent.endsWith('%')"); c('how far it is stands there, and a way out',re.search(r'\| \d+% \| Cancel$',p.ev(says)),p.ev(says)); p.until("$('noteg').textContent==='Save'",30000); c('it took too long for the tap: one more is needed, and it says so',until(lambda:s.last.get('t')=='sends' and s.last['l'][0]['s']=='go' and s.last['l'][0]['p']==1),s.last); p.tap('#noteg'); p.until('GIVEN.length===3'); c('  … and then it is there at once',got(p)[2]==what([big]),got(p)[2][0][:2])
        # closed again, without saving
        p.ev("SAY=['AbortError']"); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until('SAY.length===0&&!'+shown); c('the menu closed again: it waits among the shortcuts, on the PC too',s.until(lambda x:x['sends'][0]['s']=='wait') and p.ev("notes[inbox[0].id].at")=='later' and p.ev("document.querySelector('#tabs [data-v=more]').dataset.c")=='1',s.state['sends'][0]); p.ev("go('more')"); p.wait(900); p.g.locator('#inbox .got1 .btn').click(); p.until('GIVEN.length===4'); c('  … from there it goes as well',p.ev('inbox.length')==0); p.ev("go('pad')"); p.wait(600)
        # later, and after the page was loaded again
        send(s,one); p.until(shown); p.wait(700); p.tap('#notel'); p.wait(500); c('"Later": away with it, and it waits',not p.ev(shown) and s.state['sends'][0]['s']=='wait'); p.g.reload(); p.on(); p.wait(1800); c('  … it does not knock again when the app is opened anew, but the number is there',not p.ev(shown) and p.ev("document.querySelector('#tabs [data-v=more]').dataset.c")=='1',p.ev(says)); p.ev(f"host.tick=()=>TICKS++;store.set('addr',['http://localhost:{s.port}'])"); later(p)
        # nobody is disturbed
        p.ev("go('pad')"); p.wait(500); s.clear(); p.touch('touchStart',[(80,320)]); p.wait(30); send(s,one)
        for i in range(1,45): p.touch('touchMove',[(80+i*4,320+i)]); p.wait(16)
        there=p.ev(shown); n=len(s.log('move')); p.touch('touchEnd',[]); c('a finger is on its way: the pointer moves on, and nothing comes under it',n>25 and not there,(n,there)); p.until(shown,3000); c('  … it comes once the finger is gone',True); s.clear(); p.drag([(80,480,200,500)],steps=9); c('  … and the touchpad below it works meanwhile',len(s.log('move'))>5 and p.ev(shown),s.log()); later(p)
        p.ev('openType()'); p.wait(500); send(s,one); p.until(shown); c('somebody writes: the field keeps the keyboard',p.ev("typing()&&document.activeElement.closest('#typef')!==null")); p.wait(700); s.clear(); p.g.keyboard.type('abc'); p.wait(300); c('  … and the letters arrive',s.get()['text'].endswith('abc'),s.get()['text']); p.tap('#notel'); p.wait(300); c('  … also after "Later"',p.ev("typing()")); p.ev('closeType()'); later(p)
        p.ev("go('scr')"); p.wait(1500); send(s,one); p.until(shown); p.wait(700); c('over the live screen too',p.ev("document.elementFromPoint(noteE.getBoundingClientRect().left+100,noteE.getBoundingClientRect().top+20).closest('#note')!==null")); later(p); p.ev("go('pad')"); p.wait(500)
        # taken back, gone, changed, held
        slow=lambda r:(time.sleep(.05),r.continue_()); p.g.route('**/get?*',slow); send(s,big); p.until(shown); p.wait(700); p.tap('#noteg'); p.wait(300); s.win.send(json.dumps(dict(t='unsend',id=s.state['sends'][0]['id']))); p.until('!inbox.length&&!'+shown); c('taken back on the PC while it was on its way: gone here as well',True)
        w=f.make('wird geaendert.mp4',42_000_000); send(s,w); p.until(shown); p.wait(700); p.tap('#noteg'); p.until("notes[inbox[0].id].p>.05",9000); open(w,'ab').write(b'!'); p.until("$('notes').textContent.includes('Changed')",9000); c('changed while it was on its way: it says so, and nothing broken is kept',p.ev(says).endswith('| Done') and p.ev('GIVEN.length')==0,p.ev(says)); p.tap('#noteg'); p.wait(400); c('  … and "Done" is the end of it',p.ev('inbox.length')==0); p.g.unroute('**/get?*')
        h=f.make('offen.docx',5000); s.set(locked=[h]); send(s,h); p.until(shown); p.wait(700); p.tap('#noteg'); p.until("$('toast').textContent.includes('Another program')",9000); c('another program holds it: it says so and keeps it',p.ev("notes[inbox[0].id].at")=='later',p.ev("$('toast').textContent")); s.set(locked=[]); later(p)
        # more than a page may hold at once: one part after the other
        p.ev("host.keep.most=100000;SAY=[null,'NotAllowedError',null,'NotAllowedError',null];GIVEN=[];0"); l=[f.make(f'teil {i}.jpg',40_000+i) for i in range(5)]; send(s,*l); p.until(shown); p.wait(1500); p.tap('#noteg')
        for k in (2,3): p.until(f"$('noteg').textContent==='Save {k}/3'",9000); p.wait(200); p.tap('#noteg')
        p.until('GIVEN.length===3'); c('too much for one time: in parts, and none is missing',got(p)==[what(l[:2]),what(l[2:4]),what(l[4:])],[len(x) for x in got(p)]); c('  … and only then the PC says that it has arrived',s.until(lambda x:x['sends'][0]['s']=='there')); p.wait(500)
        # what the menu does not take, and what is larger than a page may hold: a window of its own
        x=f.make('sehr gross.mp4',150_000); send(s,x); p.until(shown); p.wait(700)
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; w.wait_for_load_state(); c('larger than a page can hold: a small page in a window of its own, and this one stays',w.evaluate("document.body.className")=='in' and 'sehr gross.mp4' in w.inner_text('h1') and p.ev('live'),w.evaluate('document.body.className')); c('  … it says how it goes on, and nothing on it loads anything from elsewhere',w.locator('li').count()==2 and w.locator('li').first.is_visible() and not w.locator('.saf1').is_visible(),w.inner_text('body')); w.close(); later(p); p.ev("host.keep.most=2e8;0")
        x=f.make('was ist das.never',700); send(s,x); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until("$('noteg').textContent==='Get'&&notes[inbox[0].id].only==='open'"); c('the menu does not take such a file: the next tap goes the other way',True)
        with p.c.expect_page() as w: p.tap('#noteg')
        w.value.close(); later(p)
        # ---- a phone that never says that its menu is closed, and opens no other one for that window after that ----
        all_="[window,...[...document.querySelectorAll('iframe')].map(f=>f.contentWindow)]"; n=len(got(p)); asides=lambda: p.ev(all_+".slice(1).flatMap(w=>w.GIVEN).map(l=>l.map(g=>[g[0],g[1],g[3]]))"); hang=lambda: p.ev(all_+".forEach(w=>{w.SAY=['hang']});0"); talk=lambda: p.ev(all_+".forEach(w=>{w.SAY=[]});0"); log=lambda: open(glob.glob(s.home+'/**/*.log',recursive=True)[0],encoding='utf-8').read(); mine="notes[inbox[0].id]"
        p.ev("SAY=['InvalidStateError'];0"); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until(all_+".slice(1).some(w=>w.GIVEN.length)",4000); c('this window gets no menu any more: the one beside it does, with the same tap',asides()==[what([one])] and len(got(p))==n and s.until(lambda x:x['sends'][0]['s']=='there'),(asides(),len(got(p))-n)); p.wait(500)
        hang(); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.wait(300); p.tap('#noteg'); p.wait(200); early=p.ev(says),p.ev(all_+".filter(w=>w.SAY.length===0).length"); p.until(mine+".at==='here'",3000); c('nothing is heard of the menu: nobody is left waiting, it is asked how it was',early[0].endswith('Get') and early[1]==1 and re.search(r'KB, from the PC \| Done,Save$',p.ev(says)),(early,p.ev(says))); p.tap('#notel'); c('  … "Done": it is there, for the PC too',s.until(lambda x:x['sends'][0]['s']=='there') and p.ev('inbox.length')==0 and not p.ev(shown),s.state['sends'][0]); c('  … and the log on the PC knows of it',until(lambda:'nothing was heard of the menu' in log(),5)); p.wait(500)
        k=len(asides()); hang(); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until(mine+".at==='here'",3000); talk(); p.tap('#noteg'); c('  … "Save": the menu once more, from the next window',s.until(lambda x:x['sends'][0]['s']=='there',5) and len(asides())==k+1 and p.ev('inbox.length')==0,(len(asides()),k,s.state['sends'][0])); p.wait(500)
        hang(); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until(mine+".at==='here'",3000); hang(); p.tap('#noteg'); p.wait(1800)
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; w.wait_for_load_state(); c('  … twice no help: the browser fetches it by itself',w.inner_text('h1')==os.path.basename(one),w.inner_text('body')); w.close(); later(p); p.wait(300)
        two=f.make('und noch eins.jpg',52_000); hang(); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until(mine+".at==='here'",3000); talk(); send(s,two); p.wait(600); c('the next file comes meanwhile: it waits behind the one that is not finished',p.ev(says).startswith(os.path.basename(one)),p.ev(says)); p.tap('#notel'); p.until("$('notet').textContent==='und noch eins.jpg'&&"+shown,4000); p.wait(900); p.tap('#noteg'); c('  … and gets its own menu',s.until(lambda x:all(y['s']=='there' for y in x['sends'][:2]),5) and p.ev('inbox.length')==0,[y['s'] for y in s.state['sends'][:2]]); p.wait(500)
        p.ev("go('more')"); p.wait(700); hang(); send(s,one); p.until("inbox.length"); p.wait(500); p.ev("putOff(inbox[0].id)"); p.wait(500); p.g.locator('#inbox .got1 .btn').click(); p.until(mine+".at==='here'",3000); quiet=not p.ev(shown); s.clear(); p.touch('touchStart',[(187,700)]); p.touch('touchEnd',[]); p.until(shown,3000); c('from the list: as long as the menu may be open nothing moves behind it, and with the first touch it is asked at the top',quiet and p.ev(says).endswith('Done,Save'),(quiet,p.ev(says))); p.wait(800); p.tap('#notel'); c('  … "Done", and it is off the list',s.until(lambda x:x['sends'][0]['s']=='there') and p.ev('inbox.length')==0); p.ev("go('pad')"); p.wait(500)
        p.ev(all_+".forEach(w=>{w.SAY=['DataError']});0"); send(s,one); p.until(shown); p.wait(1200); p.tap('#noteg'); p.until("$('toast').textContent.includes('Try again')"); c('it does not want to: it says so, and the log on the PC knows what the phone has said',p.ev(mine+".only")=='open' and until(lambda:'saving: DataError' in log(),5),[l for l in log().split('\n') if 'saving' in l])
        with p.c.expect_page() as w: p.ev("go('more')"); p.wait(900); p.g.locator('#inbox .got1 .btn').click()
        w=w.value; w.wait_for_load_state(); c('  … and the next tap goes the other way',w.inner_text('h1')==os.path.basename(one),w.inner_text('body')); w.close(); p.ev("go('pad')"); p.wait(500); later(p); talk()
        # ---- a film that the photos of an iPhone refuse, although the menu offers to put it there ----
        box=lambda k,b: struct.pack('>I4s',8+len(b),k)+b; film=lambda k,end=False,far=False: (lambda m,d: box(b'ftyp',b'isom\0\0\2\0isommp41')+(d+m if end else m+d))(box(b'moov',box(b'mvhd',bytes(100))+box(b'trak',box(b'tkhd',bytes(84))+box(b'mdia',box(b'minf',box(b'stbl',box(b'stsd',struct.pack('>II',0,1)+box(k,bytes(78)))))))),struct.pack('>I4sQ',1,b'mdat',16+60_000)+bytes(60_000) if far else box(b'mdat',b'vp09'*15_000))
        for n,bits,odd in (('YouTube.mp4',film(b'vp09'),1),('am Ende.mp4',film(b'av01',end=True),1),('gross.mov',film(b'vp09',end=True,far=True),1),('ffmpeg.mp4',film(b'hev1'),1),('Handy.mov',film(b'hvc1',end=True),0),('normal.mp4',film(b'avc1'),0),('kaputt.mp4',b'\0\0\0\0moov'+bytes(3000),0)):
            x=f.make(n,0); open(x,'wb').write(bits); send(s,x); p.until(shown); p.until(mine+".files",4000); p.wait(300); t=p.ev(says); c(f'{n}: '+('Photos does not take it, and it says so' if odd else 'nothing to say about it'),('Photos refuses' in t)==bool(odd),t); later(p)
        c('no page errors',not [e for e in p.errors if 'Failed to load resource' not in e],p.errors); p.c.close(); s.until(lambda x:not x['phones'])
        # ---- an iPhone by the address at home, as with icons from before 3.2 ----
        p=phone(more=PLAIN); l=[f.photo(f'foto {i}.jpg') for i in range(3)]; send(s,*l); p.until(shown); p.wait(700); p.tap('#noteg'); p.until("$('sheetb').querySelectorAll('img.got').length===3"); p.wait(600); c('without https: photos are shown, to be kept with a long press',p.ev("[...document.querySelectorAll('img.got')].every(i=>i.src.includes('?see=1')&&i.src.startsWith(location.origin+'/get/')&&i.complete&&i.naturalWidth>0)")); p.g.locator('#ok').click(); p.wait(500); c('  … and "Done" is the end of it',p.ev('inbox.length')==0 and s.until(lambda x:x['sends'][0]['s']=='there'))
        x=f.make('ein Foto.jpg',30_000); send(s,x); p.until(shown); p.wait(700); p.tap('#noteg'); p.until("!!$('fall')"); p.wait(500)
        with p.c.expect_page() as w: p.g.locator('#fall').click()
        w=w.value; w.wait_for_load_state(); c('  … or as a file, by the way of everything else',w.inner_text('h1')=='ein Foto.jpg' and p.ev("!app.classList.contains('sheet')"),w.inner_text('body')); w.close(); later(p)
        x=f.make('Vertrag & Anlage %20.pdf',9000); send(s,x); p.until(shown); p.wait(700)
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; w.wait_for_load_state()
        c('  … anything else by a window of its own',w.evaluate('document.body.className')=='in' and w.inner_text('h1')=='Vertrag & Anlage %20.pdf',w.inner_text('body')); c('  … where the PC has no other name, under its own',w.url.startswith('http://127.0.0.1:2762/get/'),w.url[:40]); w.close(); later(p); p.c.close(); s.until(lambda x:not x['phones'])
        p=phone(more=PLAIN,at='http://localhost:2762'); send(s,x); p.until(shown); p.wait(700)
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; w.wait_for_load_state(); c('  … and where it has one that answers, under that: an icon keeps everything under its own name in its own window',w.url.startswith('http://127.0.0.1:2762/get/') and w.inner_text('h1')=='Vertrag & Anlage %20.pdf',w.url[:40]); w.close(); later(p); p.c.close(); s.until(lambda x:not x['phones'])
        # iOS 26, an old icon, and no other name: the small page takes the place of the touchpad
        p=phone(more=PLAIN,bars=50); send(s,x); p.until(shown); p.wait(700)
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; w.wait_for_load_state(); u=w.url; w.close(); p.g.goto(u); c('without bars around it the small page says nothing of a compass, and has a way back',p.ev('document.body.className')=='in bare' and not p.g.locator('ol').is_visible() and p.g.locator('#home').is_visible(),p.g.inner_text('body')); p.g.locator('#home').click(); p.on(); c('  … which leads to the touchpad',p.g.url.startswith(s.base+'/') and '/get/' not in p.g.url,p.g.url[:60]); later(p); p.c.close(); s.until(lambda x:not x['phones'])
        p=phone(more=PLAIN,icon=False); x=f.make('Tabelle.xlsx',7000); send(s,x); p.until(shown); p.wait(700)
        with p.g.expect_download() as d: p.tap('#noteg')
        c('in a tab the browser takes it, and the page stays',d.value.suggested_filename=='Tabelle.xlsx' and p.ev('live') and s.until(lambda y:y['sends'][0]['s']=='there'),d.value.suggested_filename); c('  … under a kind that Safari has to ask about: a PDF would take the place of the page',d.value.url.endswith('?keep=1'),d.value.url); p.c.close(); s.until(lambda x:not x['phones'])
        # ---- Android ----
        p=phone(DROID); l=[f.make(n,3000+i) for i,n in enumerate(['Fotoğraf ığüşöç.jpg','写真 🍪.png','a & b %20 100%.txt'])]; send(s,*l); p.until(shown); p.wait(1500); d=[]; p.g.on('download',lambda x:d.append(x)); p.tap('#noteg'); until(lambda:p.wait(50) or len(d)==3,8); c('Android: one tap, and all of them are among the downloads',[[x.suggested_filename,open(x.path(),'rb').read()] for x in d]==[[os.path.basename(x),open(x,'rb').read()] for x in l],[x.suggested_filename for x in d]); c('  … nothing is said about a warning that does not come',not p.ev("host.keep.warns('put')"))
        p.ev("host.keep.most=1000;0"); x=f.make('film.mkv',90_000); send(s,x); p.until("noteE.classList.contains('open')&&find(noteOf).f[0][0]==='film.mkv'"); p.wait(100); c('  … one that is too large goes another way, and then the browser may warn',p.ev(says).count('Keep')==1,p.ev(says)); d.clear()
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; k=[]; w.on('download',lambda x:k.append(x)); until(lambda:w.wait_for_timeout(50) or k,6); c('  … which is a page that begins to load it by itself',w.evaluate('document.body.className')=='oth' and k and k[0].suggested_filename=='film.mkv',w.evaluate('document.body.className')); w.close(); p.c.close(); s.until(lambda x:not x['phones'])
        # Brave asks about every file, and forgets it when the next one begins meanwhile
        p=phone(DROID,more="Object.defineProperty(navigator,'brave',{value:{}});"); l=[f.make(n,3000+i) for i,n in enumerate(['eins.txt','zwei.txt','drei.txt'])]; send(s,*l); p.until("noteE.classList.contains('open')"); d=[]; p.g.on('download',lambda x:d.append(x.suggested_filename)); seen=[]
        for i in range(3): seen.append(p.ev("$('noteg').textContent.replace(/\u00a0/g,' ')")); p.tap('#noteg'); until(lambda:p.wait(50) or len(d)==i+1,4); p.wait(900); seen[-1]+=f' {len(d)}'
        c('Brave: one file with each tap, and it says how many are left',seen==['Get 1','Save 2/3 2','Save 3/3 3'] and d==['eins.txt','zwei.txt','drei.txt'] and s.until(lambda y:y['sends'][0]['s']=='there'),(seen,d)); send(s,*[f.make(f'{i}.txt',3000) for i in range(5)]); p.until("noteE.classList.contains('open')&&find(noteOf).f.length===5")
        with p.c.expect_page() as w: p.tap('#noteg')
        w=w.value; k=[]; w.on('download',lambda x:k.append(x)); until(lambda:w.wait_for_timeout(50) or k,6); c('  … more than three come as one',k and k[0].suggested_filename=='Cookimote.zip',[x.suggested_filename for x in k]); w.close(); p.c.close(); s.until(lambda x:not x['phones'])
        # without https the browser asks about every file but pictures, films and sound
        p=phone(DROID,more=PLAIN); d=[]; p.g.on('download',lambda x:d.append(x.suggested_filename)); send(s,*[f.make(n,3000) for n in ('eins.docx','zwei.zip')]); p.until(shown); p.wait(700); p.tap('#noteg'); p.wait(1500); one=list(d); p.tap('#noteg'); until(lambda:p.wait(50) or len(d)==2,4)
        c('Android without https: one document with each tap',one==['eins.docx'] and d==['eins.docx','zwei.zip'],(one,d)); d.clear(); send(s,*[f.make(n,3000) for n in ('a.jpg','b.png','c.mp4','d.jpg')]); p.until(shown); p.wait(700); p.tap('#noteg'); until(lambda:p.wait(50) or len(d)==4,8); c('  … and pictures all at once',d==['a.jpg','b.png','c.mp4','d.jpg'],d)
        # The whole screen ends when the browser asks something, which nobody wanted: the next touch brings it back. Whoever leaves it by hand keeps it like that.
        p.ev("""(()=>{window.FS=0;let e=null;Object.defineProperty(document,'fullscreenElement',{get:()=>e,configurable:true});window.leave=()=>{e=null;document.dispatchEvent(new Event('fullscreenchange'))};document.documentElement.requestFullscreen=async()=>{FS++;e=document.documentElement;document.dispatchEvent(new Event('fullscreenchange'))}})()"""); touch=lambda:(p.tap('#pad'),p.wait(500)); p.wait(2300); touch(); first=p.ev('FS')
        send(s,f.make('drei.docx',3000)); p.until(shown); p.wait(700); p.ev('document.hasFocus=()=>false;0'); p.tap('#noteg'); p.wait(300); p.ev('leave()'); p.wait(2200); p.ev('document.hasFocus=()=>true;0'); touch(); c('a question of the browser does not cost the whole screen',(first,p.ev('FS'))==(1,2),(first,p.ev('FS')))
        p.wait(4200); p.ev('document.hasFocus=()=>false;leave()'); p.wait(1400); p.ev('document.hasFocus=()=>true;0'); touch(); c('  … nor one that comes later',p.ev('FS')==3,p.ev('FS'))
        p.ev('leave()'); p.wait(1600); p.ev("dispatchEvent(new Event('blur'));0"); touch(); c('  … also if the page notices it late, or another app opens the file',p.ev('FS')==4,p.ev('FS'))
        # A browser that has to do both at once never gives the whole screen again.
        p.ev("(()=>{window.ORDER=[];const d=document.documentElement,q=d.requestFullscreen,k=HTMLAnchorElement.prototype.click;window.SLOW=1;d.requestFullscreen=()=>{if(!SLOW)return q();ORDER.push('ask');return new Promise(r=>setTimeout(()=>{ORDER.push('whole');FS--;q().then(r)},900))};HTMLAnchorElement.prototype.click=function(){ORDER.push('file');k.call(this)}})()")
        send(s,f.make('vier.docx',3000)); p.until(shown); p.wait(1200); p.ev('document.hasFocus=()=>false;leave()'); p.wait(300); p.ev('document.hasFocus=()=>true;0'); p.tap('#pad'); p.wait(350); p.tap('#noteg'); p.wait(1800); c('a file waits for the whole screen that is on its way',p.ev('ORDER')==['ask','whole','file'],p.ev('ORDER'))
        send(s,f.make('fuenf.docx',3000)); p.until(shown); p.ev('document.hasFocus=()=>false;leave()'); p.wait(2300); p.ev('document.hasFocus=()=>true;ORDER.length=0;0'); p.tap('#noteg'); p.wait(1500); c('  … and the touch that hands one over does not ask for it',p.ev('ORDER')==['file'],p.ev('ORDER')); p.wait(1000); touch(); p.wait(900); c('  … the next one does',p.ev('ORDER')==['file','ask','whole'] and p.ev('!!document.fullscreenElement'),p.ev('ORDER')); p.ev('SLOW=0;0')
        p.ev('(n=>{Date.now=()=>n()+60000})(Date.now.bind(Date));0'); hide="Object.defineProperty(document,'hidden',{get:()=>%s,configurable:true});document.dispatchEvent(new Event('visibilitychange'));"; p.ev(f"(()=>{{{hide%'true'}{hide%'false'}leave()}})()"); p.wait(300); touch(); c('  … nor another app over the page',p.ev('FS')==5,p.ev('FS'))
        p.ev("(()=>{leave();Object.defineProperty(screen,'width',{value:700,configurable:true});dispatchEvent(new Event('resize'))})()"); p.wait(300); touch(); c('  … nor unfolding the phone, whatever is said first',p.ev('FS')==6,p.ev('FS'))
        p.ev('leave()'); p.wait(300); touch(); c('  … and who leaves it by hand has left it',p.ev('FS')==6,p.ev('FS')); p.c.close(); s.until(lambda x:not x['phones'])
        # ---- the clipboard ----
        p=phone(); x=f.make('kopiert.pdf',4000); s.set(clip={'files':[x]}); p.ev("go('more')"); p.wait(700); p.g.locator('#more [data-clip=out]').scroll_into_view_if_needed(); p.g.locator('#more [data-clip=out]').click(); p.until('GIVEN.length===1',5000); c('copied in the Explorer, "To this phone": no further question',got(p)==[what([x])],got(p)); p.c.close(); b.close()
ALL=dict(list=list_,twins=twins,fetch=fetch,parts=parts,several=several,wrong=wrong,gone=gone,cloud=cloud,choice=choice,clip=clip,zip=zip_,huge=huge,come=come,page=page)
if __name__=='__main__':
    for n,g in ALL.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        print(f'-- {n}'); f=Files()
        with Server(2762,env={'COOKIMOTE_PORTS':'2762,2763'}) as s: s.set(seen=False); g(s,f)      # two of them, as on a real PC
        f.close()
    c.end()
