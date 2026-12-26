"""Files from the PC to a phone: who gets them, under which address, whole and in parts, what happens to a file in between, and what a stranger gets (nothing).
test_files.py [part …]   parts: list fetch parts wrong gone cloud choice clip zip"""
import hashlib, http.client, io, re, socket, threading, zipfile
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
    def close(s): shutil.rmtree(s.d,ignore_errors=True)
def send(srv,*l): return srv.get('/test/send?j='+urllib.parse.quote(json.dumps(list(l))))
def state(srv,id): return next((x['s'] for x in srv.state['sends'] if x['id']==id),None)
c=Check()

def list_(s,f):
    a=Phone_(s,'Phone A'); b=Phone_(s,'Phone B',at='127.0.0.7'); c('nobody has anything at first',a.l==[] and 'files' in a.info,a.l)
    p=f.make(NAMES[0],5000); b.close(); s.until(lambda x:len(x['phones'])==1); send(s,p); a.until(lambda l:l); x=a.l[0]; c('the only phone that is there gets it, without a question',len(a.l)==1 and x['s']=='wait' and s.state['ask'] is None,a.l); c('  … with its name, how large it is and what it is',x['f']==[[NAMES[0],5000,'image/jpeg']] and x['size']==5000,x); c('  … and not where it is on the PC',f.d not in json.dumps(a.heard) and os.path.basename(f.d) not in json.dumps(a.heard)); c('  … the secret part of its address is covered',a.w.uncover(x['k'],x['n'],'files') not in json.dumps(a.heard,ensure_ascii=False) and len(a.w.uncover(x['k'],x['n'],'files'))>=26)
    w=s.state['sends'][0]; c('the window tells for whom it is and how it stands',(w['to'],w['on'],w['n'],w['name'],w['s'])==('Phone A',True,1,NAMES[0],'wait'),w)
    b=Phone_(s,key=b.key,at='127.0.0.7'); time.sleep(.3); c('another phone hears nothing of it',b.l==[] and not [m for m in b.heard if m.get('t')=='files'],b.heard[-3:])
    a2=Phone_(s,key=a.key); c('the same phone in another place finds it too, with the greeting',[y['id'] for y in a2.l]==[x['id']],a2.l); c('  … covered anew',a2.l[0]['k']!=x['k'] and a2.w.uncover(a2.l[0]['k'],a2.l[0]['n'],'files')==a.w.uncover(x['k'],x['n'],'files')); a2.close()
    # Several at once are one sending. Two sendings stay apart.
    l=[f.make(n,300) for n in NAMES]; b.close(); s.until(lambda x:len(x['phones'])==1); send(s,*l); a.until(lambda l:len(l)==2); c('several files are one sending, the newest on top',[len(y['f']) for y in a.l]==[len(NAMES),1] and [g[0] for g in a.l[0]['f']]==NAMES,[y['f'] for y in a.l])
    a.tell(a.l[1],'no'); a.until(lambda l:len(l)==1); c('the phone does not want one: it is off its list, and the PC knows',len(a.l)==1 and state(s,x['id'])=='left',s.state['sends'])
    s.win.send(json.dumps(dict(t='unsend',id=a.l[0]['id']))); a.until(lambda l:not l); c('taken back on the PC: it is gone from the phone',a.l==[] and len(s.state['sends'])==1,a.l); a.close()
def fetch(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); l=[f.make(n,70000+i) for i,n in enumerate(NAMES)]; send(s,*l); a.until(lambda l:l); x=a.l[0]; bad=[]
    for i,(n,p) in enumerate(zip(NAMES,l)):
        code,h,b=a.get(a.way(x,i)); m=re.search(r"filename\*=UTF-8''(\S+)",h.get('Content-Disposition','')); got=urllib.parse.unquote(m[1]) if m else None
        if not(code==200 and b==open(p,'rb').read() and got==n and h['Content-Disposition'].startswith('attachment')): bad.append((n,code,len(b),h))
    c('every file comes as it is, under its own name',not bad,bad); c('  … and then the PC says that it has arrived',s.until(lambda x:x['sends'][0]['s']=='there'),s.state['sends'][0]); c('  … never that it was kept',not re.search(r'saved|kaydedildi',json.dumps(s.state['log'],ensure_ascii=False)),s.state['log'][:3])
    c('  … the phone is told too, and can fetch it again for a while',a.until(lambda l:l and l[0]['s']=='there') and a.get(a.way(x,0))[0]==200,a.l)
    e=f.make('empty.txt',0); send(s,e); a.until(lambda l:len(l)==2); y=a.l[0]; r=a.get(a.way(y,0)); c('an empty file',r[0]==200 and r[2]==b'' and s.until(lambda x:x['sends'][0]['s']=='there'),(r,s.state['sends'][0]))
    p=f.make('look.jpg',9000); send(s,p); a.until(lambda l:len(l)==3); z=a.l[0]; r=a.get(a.way(z,0)+'?see=1'); time.sleep(.3); c('a photo can be shown, which does not count as taken',r[0]==200 and r[1]['Content-Disposition'].startswith('inline') and state(s,z['id'])=='wait',(r[1],state(s,z['id'])))
    q=f.make('page.html',900); send(s,q); a.until(lambda l:len(l)==4); r=a.get(a.way(a.l[0],0)+'?see=1'); c('  … but nothing else is, least of all a page',r[1]['Content-Disposition'].startswith('attachment') and 'html' not in r[1]['Content-Type'] and "default-src 'none'" in r[1]['Content-Security-Policy'],r[1])
    r=a.get(a.way(z,0),'HEAD'); c('HEAD tells how large it is and sends nothing',r[0]==200 and r[1]['Content-Length']=='9000' and r[2]==b'' and state(s,z['id'])=='wait',r); a.close()
def parts(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); p=f.make('film.mp4',6_000_001); b=open(p,'rb').read(); send(s,p); a.until(lambda l:l); x=a.l[0]; u=a.way(x,0)
    r=a.get(u,Range='bytes=0-1'); tag=r[1]['ETag']; c('two bytes to try',r[0]==206 and r[2]==b[:2] and r[1]['Content-Range']=='bytes 0-1/6000001' and r[1]['Accept-Ranges']=='bytes',r[1]); c('  … that is not all of it',state(s,x['id'])!='there')
    r=a.get(u,cut=2_500_000); c('the connection breaks in the middle: it has not arrived',len(r[2])==2_500_000 and not until(lambda:state(s,x['id'])=='there',1),state(s,x['id']))
    r=a.get(u,Range='bytes=2500000-',If_Range=tag); c('  … and goes on where it was',r[0]==206 and r[2]==b[2_500_000:] and s.until(lambda y:y['sends'][0]['s']=='there'),(r[0],len(r[2]),state(s,x['id'])))
    c('a part beyond the end',a.get(u,Range='bytes=6000001-')[0]==416); r=a.get(u,Range='bytes=5-9',If_Range='"other"'); c('whoever has the beginning of something else gets all of it',r[0]==200 and len(r[2])==len(b),r[0]); r=a.get(u,Range='bytes=-10'); c('the last ten bytes',r[0]==206 and r[2]==b[-10:])
    sent=[m['p'] for m in a.heard if m.get('t')=='sent']; c('the phone hears how far it is',sent and all(0<=v<=1 for v in sent),sent); a.close()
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
    s.clear(); a.close(); b.close(); s.until(lambda x:not x['phones']); send(s,p); s.until(lambda x:x['ask']); c('nobody is there: everybody on the list can be chosen',s.state['ask'] and len(s.state['ask']['to'])==3 and not any(t['on'] for t in s.state['ask']['to']),s.state['ask']); s.win.send(json.dumps(dict(t='to',id=b.id))); s.until(lambda x:x['sends'] and x['sends'][0]['to']=='Phone B'); c('  … it waits, and the PC says for whom',any(m.get('notify')=='send-later' and 'Phone B' in m['says'] for m in s.log() if isinstance(m,dict)) and not s.state['sends'][0]['on'],s.log())
    b=Phone_(s,key=b.key,at='127.0.0.4'); c('  … until that phone comes',len(b.l)==1 and b.l[0]['s']=='wait',b.l); s.clear(); send(s,d); time.sleep(.3); c('a folder: not sent, and the PC says why',len(b.l)==1 and any(m.get('notify')=='send-folder' for m in s.log() if isinstance(m,dict)),s.log()); send(s,p,d); b.until(lambda l:len(l)==2); c('a folder among files: they go without it',len(b.l)==2 and len(b.l[0]['f'])==1); s.set(picks=[p]); s.win.send('{"t":"pick"}'); c('chosen in the window for it: the same',b.until(lambda l:len(l)==3),len(b.l))
    s.win.send('{"t":"forget"}'); s.until(lambda x:not x['devices']); send(s,p); s.until(lambda x:x['ask']); c('nobody has ever been there: the window comes up with its QR code',s.state['ask'] and s.state['ask']['to']==[] and {'window':True} in s.log()); n=Phone_(s,'First'); c('  … and the first phone gets it',n.until(lambda l:l) and s.until(lambda x:x['ask'] is None),(n.l,s.state['ask'])); n.close()
def clip(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); p,q=f.make('one.jpg'),f.make('two.jpg'); s.set(clip={'files':[p,q]}); r=a.get(f'/clip?s={a.w.token}')[2]; c('copied in the Explorer, asked for on the phone: a sending like any other',r[:1]==b'f' and a.until(lambda l:l) and a.l[0]['id']==r[1:].decode() and len(a.l[0]['f'])==2 and a.l[0]['asked'],(r,a.l)); s.set(clip={'files':[f.d]}); r=a.get(f'/clip?s={a.w.token}')[2]; c('a folder on the clipboard is nothing one could send',r==b'f' and len(a.l)==1,r); a.close()
def zip_(s,f):
    a=Phone_(s,'Phone A'); s.until(lambda x:len(x['phones'])==1); l=[f.make(n,90000+i) for i,n in enumerate(NAMES)]+[f.make('sub/no ending',55),f.make('empty',0)]; send(s,*l); a.until(lambda l:l); x=a.l[0]; code,h,b=a.get(a.way(x,'all')); z=zipfile.ZipFile(io.BytesIO(b)); c('all of them as one file',code==200 and z.testzip() is None and [z.read(i) for i in z.infolist()]==[open(p,'rb').read() for p in l],(code,h)); c('  … with their names, two that were the same apart',[i.filename for i in z.infolist()]==NAMES+['no ending (2)','empty'],[i.filename for i in z.infolist()]); c('  … it has arrived then',s.until(lambda y:y['sends'][0]['s']=='there'))
    cut=len(b)//2; r=a.get(a.way(x,'all'),Range=f'bytes={cut}-',If_Range=h['ETag']); c('  … it goes on in the middle, byte by byte the same',r[0]==206 and r[2]==b[cut:]); t=time.localtime(os.path.getmtime(l[0])); c('  … and knows when each was made',abs(time.mktime((*z.infolist()[0].date_time,0,0,-1))-time.mktime(time.gmtime(os.path.getmtime(l[0]))))<=3)
    open(tmp:=os.path.join(f.d,'z.zip'),'wb').write(b); u=subprocess.run(['unzip','-t',tmp],capture_output=True,text=True); c('  … other programs open it as well',u.returncode==0,u.stdout[-300:]+u.stderr[-300:]); a.close()
ALL=dict(list=list_,fetch=fetch,parts=parts,wrong=wrong,gone=gone,cloud=cloud,choice=choice,clip=clip,zip=zip_)
if __name__=='__main__':
    for n,g in ALL.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        print(f'-- {n}'); f=Files()
        with Server(2762) as s: s.set(seen=False); g(s,f)
        f.close()
    c.end()
