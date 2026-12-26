"""Nonsense at every way into the program: its web server, the greeting, the conversation at home and from afar, the introduction service and the direct connection.
Whatever comes, nothing may break, nothing may go on growing (what the first half woke up, like the live screen, may stay), and the next phone gets in as always.   python3 test_fuzz.py [seconds for each part] [seed]"""
import random, socket, struct
from common import *
from client import Ws, mac
import plain
SEC=float(sys.argv[1]) if len(sys.argv)>1 else 12; SEED=int(sys.argv[2]) if len(sys.argv)>2 else int(time.time()); R=random.Random(SEED); c=Check(); print('seed',SEED); os.environ['MALLOC_ARENA_MAX']='1'      # or the habits of Linux' allocator look like growth
class Server(Server):
    """The storm comes from the same address as what the test itself asks, and one address has so many seats. So the test waits for one."""
    def get(s,*a):
        for i in range(40):
            try: return super().get(*a)
            except OSError: time.sleep(.1)
        return super().get(*a)
ODD=['','0','-1','1','NaN','inf','-inf','1e999','1e-999','255','256','65535','65536','2147483647','-2147483648','4294967296','9223372036854775807','18446744073709551616','99999999999999999999999','0x10','é','😀','\0','\u202e','a'*300,'a'*70000,'../..','C:\\','%00','%','%zz','null','true','[]','{}','"',"'",'\\','\r\n',';',',',';;;','&','=','#','?']
def odd(): return R.choice(ODD)
def value(d=0):
    k=R.randrange(9 if d<3 else 6)
    return [lambda:None,lambda:R.choice([True,False]),lambda:R.choice([0,-1,1,2**31,2**53,2**63,2**64,-2**63,1e308,-1e308,.5]),odd,lambda:R.randrange(-1000,1000),lambda:''.join(R.choice('abcxyz019-_/.é😀\\"') for _ in range(R.randrange(40))),lambda:[value(d+1) for _ in range(R.randrange(5))],lambda:{R.choice(['t','v','n','i','l','id','name','url','x']):value(d+1) for _ in range(R.randrange(5))},lambda:[[[[]]]]][k]()
def cut(b):
    """The same with a few bytes other than they were, missing, or twice."""
    b=bytearray(b)
    for _ in range(R.randrange(1,6)):
        if not b: return bytes(b)
        i=R.randrange(len(b)); k=R.randrange(5)
        if k==0: b[i]=R.randrange(256)
        elif k==1: del b[i:i+R.randrange(1,9)]
        elif k==2: b[i:i]=b[i:i+R.randrange(1,30)]
        elif k==3: b[i:i]=R.choice(ODD).encode()[:3000]
        else: b[i]^=1<<R.randrange(8)
    return bytes(b)
SAY=['m5,5','a0.5,0.5','w120,0','cl','cr','bl1','bl0','br1','br0','Td0,0.5,0.5','Tm0,0.6,0.6','Tu0,0.6,0.6','Tc0,0,0;d1,1,1','kcs,esc','k,enter','kw,play','k,next','thello','r3,abc','p7,4','f3','V40','Vm','Pplay','Pnext','Pprev','Pfull','Pseek,1000','Pskip,-10000','Prate,1.5','Pmix,1','Ploop,2','Psub,1','Psub,n','Plang,2','Psrc,chrome','Pouts','Pout,x','Papp,30,vlc','Papp,m,vlc']
TOLD=[dict(t='view',on=True,v=1,r=[0,0,1,1],w=800,h=450,q=1),dict(t='mon',i=0),dict(t='open',i=0),dict(t='link',u='https://example.org'),dict(t='favs',l=[dict(name='a',url='b.c',icon='')]),dict(t='lang',v='de'),dict(t='skin',v='oven'),dict(t='name',v='x'),dict(t='power',do='timer',min=60),dict(t='power',do='cancel'),dict(t='wins'),dict(t='win',i=1,do='front'),dict(t='fars'),dict(t='move'),dict(t='home'),dict(t='agent',v='Mozilla/5.0',home=False),dict(t='oops',l=[[3,'something']])]
def message():
    k=R.randrange(5)
    if k==0: return cut(R.choice(SAY).encode())
    if k==1: s=R.choice(SAY); return (s[:R.randrange(1,3)]+','.join(odd() for _ in range(R.randrange(4)))).encode('utf-8','ignore')
    if k==2: return cut(json.dumps(R.choice(TOLD)).encode())
    if k==3:
        o=dict(R.choice(TOLD))
        for _ in range(R.randrange(1,4)): o[R.choice(list(o)[1:] or ['v'])]=value()
        return json.dumps(o).encode()
    return bytes(R.randrange(256) for _ in range(R.randrange(200)))
PATHS=['/','/id','/ws','/pcws','/pc','/clip','/clip?k=t&paste=1','/clip?k=i','/art?v=x','/theme/milk/x','/up?n=a.txt','/icon.png','/manifest.webmanifest','/test/get0']
def request(tok=''):
    p=R.choice(PATHS); p=p+('&' if '?' in p else '?')+'s='+tok if tok and R.random()<.7 else p; m=R.choice(['GET','POST','HEAD','OPTIONS','PUT','G','']); body=bytes(R.randrange(256) for _ in range(R.randrange(60)))
    h=[('Host',R.choice(['cookimote.local','127.0.0.1','evil.com','']))]+[(R.choice(['Content-Length','Range','Transfer-Encoding','Origin','Sec-WebSocket-Key','Upgrade','Connection','If-None-Match','Cookie','X']),R.choice([odd(),str(len(body)),'bytes=0-','bytes=5-2','chunked','websocket','keep-alive','AAAAAAAAAAAAAAAAAAAAAA=='])) for _ in range(R.randrange(6))]
    b=(f'{m} {p if R.random()<.8 else p+odd()} HTTP/{R.choice(["1.1","1.0","9",""])}\r\n'+''.join(f'{k}: {v}\r\n' for k,v in h)+'\r\n').encode('utf-8','ignore')+body; return cut(b) if R.random()<.5 else b
def throw(port,b,wait=.02):
    try:
        x=socket.create_connection(('127.0.0.1',port),timeout=3); x.sendall(b); x.settimeout(wait)
        try: x.recv(300)
        except OSError: pass
        x.close(); return True
    except OSError: return False
def frame():
    """Half a WebSocket frame, or one that cannot be."""
    n=R.choice([0,1,5,125,126,127]); l=b'' if n<126 else struct.pack('>H',R.choice([0,1,60000])) if n==126 else struct.pack('>Q',R.choice([0,9,2**20,2**31,2**63-1,2**64-1])); return bytes([R.randrange(256),n|R.choice([0,128])])+l+os.urandom(4)+os.urandom(R.randrange(200))
def mem(pid): return next(int(l.split()[1]) for l in open(f'/proc/{pid}/smaps_rollup') if l.startswith('Pss:'))/1024
def well(s,name,before,get):
    """It lives, nothing in it has fallen over, it is no larger than before, and a phone is in within a moment."""
    time.sleep(1); alive=s.p.poll() is None; f=[(e['id'],e['a']) for e in s.state.get('log',[]) if e['id']=='fault']; log=open(s.home+'/cookimote.log',errors='replace').read() if os.path.exists(s.home+'/cookimote.log') else ''; now=mem(s.p.pid) if alive else 0; s.set(guard=1) if alive else 0; t=time.time()
    try: ok=alive and get(); why=''
    except Exception as e: ok=False; why=repr(e)[:200]
    c(f'{name}: it is alive, nothing fell over',alive and not f and 'crash' not in log,(alive,f,[l for l in log.split('\n') if 'crash' in l][:3])); c('  … a phone gets in as always',ok and time.time()-t<2.5,(ok,round(time.time()-t,2),why)); c('  … and it has not grown',now<before+15,(round(before,1),round(now,1)))
def visits(s):
    def f():
        w=Ws('127.0.0.1',s.port,s.key); n=len(s.log('move')); w.send('m3,3'); time.sleep(.15); r=len(s.log('move'))>n; w.close(); return r
    return f
def home():
    with Server(2792,live=False) as s:
        [throw(s.port,request()) for _ in range(500)]; s.set(guard=1); before=mem(s.p.pid); n=0; end=time.time()+SEC
        while time.time()<end: n+=throw(s.port,request()); n%40 or s.set(guard=1)
        print('     ',n,'requests'); well(s,'its web server',before,visits(s)); n=0; end=time.time()+SEC
        while time.time()<end:
            try:
                w=Ws('127.0.0.1',s.port,auth=False); w.s.settimeout(.05); no=w.json().get('n','')
                for _ in range(R.randrange(1,5)):
                    k=R.randrange(4)
                    if k==0: w.s.sendall(frame())
                    elif k==1: w.send(cut(json.dumps(dict(t=R.choice(['auth','ticket','code','x']),v=3,c='aa',d=s.key.split('.')[0],h=mac('x','y'),p='ab'*32,name='x',kind='phone')).encode()))
                    elif k==2: w.send(json.dumps({'t':R.choice(['auth','ticket','code']),**{x:value() for x in R.sample(['v','min','c','d','h','p','name','kind'],R.randrange(9))}}))
                    else: w.send(message(),R.choice([1,2,9,10,8,0,3]))
                n+=1; w.close()
            except (OSError,EOFError,ValueError): pass
            n%6 or s.set(guard=1,clear=1)
        print('     ',n,'greetings'); well(s,'the greeting',before,visits(s)); n=0; end=time.time()+SEC*2; w=None; before=mem(s.p.pid)
        half=False
        while time.time()<end:
            if not half and time.time()>end-SEC: half=True; before=mem(s.p.pid)
            try:
                if not w: s.set(guard=1); w=Ws('127.0.0.1',s.port,s.key); w.s.settimeout(3); n0=n
                m=message(); n+=1
                if R.random()<.03: w.s.sendall(frame())
                else: w.send(m,1 if R.random()<.97 else 2)
                if n-n0>400: w.close(); w=None
                elif n%25==0:
                    w.s.settimeout(.001)
                    try:
                        while w.s.recv(1<<20): pass
                    except (TimeoutError,BlockingIOError): pass
                    w.s.settimeout(3)
                if n%500==0: s.clear()
                if n%11==0: throw(s.port,request(getattr(w,'token','')),.005)
            except (OSError,EOFError,AssertionError,ValueError): w=None
        w and w.close(); s.set(guard=1)
        try: w=Ws('127.0.0.1',s.port,s.key); w.send('{"t":"power","do":"cancel"}'); w.send('{"t":"lang","v":"en"}'); time.sleep(.3); w.close()
        except Exception as e: print('     ',repr(e))
        print('     ',n,'messages'); well(s,'the conversation',before,visits(s)); c('  … nothing is held any more',s.get()['held']=='' and s.get()['fingers']==[],s.get()['held'])
def afar():
    from far import Hub,Door,pc,invitation
    h=Hub(); d=Door(); s=pc(2793,live=False); before=mem(s.p.pid); svc=('127.0.0.1',8787); deaf=plain.Afar.answered; plain.Afar.answered=lambda p,b: deaf(p,b) if struct.unpack('>I',b[:4])[0] in p.asks else None
    def let(asked): s.win.send('{"t":"allow","v":true}')
    p=plain.Afar(svc,invitation(s),asked=let); place=p.place; c('a phone from afar is in',p.info['t']=='ok'); n=0; end=time.time()+SEC*2; half=False
    def again():
        time.sleep(.3); return plain.Afar(svc,place=place)
    while time.time()<end:
        if p.over:
            try: p=again()
            except Exception as e: print('     ',repr(e)[:120]); time.sleep(3); continue
        ch=p.ch[R.choice(['talk','talk','screen','asks','asks'])]; k=R.randrange(3)
        if ch.label=='talk': b=message() if k else R.choice(['\1','\2','\1\1','\2{}'])+R.choice(SAY)
        else: b=struct.pack('>IB',R.choice([0,1,2,2**31,2**32-1]),R.randrange(6))+(json.dumps(dict(p=R.choice(PATHS)+odd()[:2000],size=value())).encode() if k==0 else json.dumps(value()).encode() if k==1 else os.urandom(R.randrange(300)))
        if ch.label=='talk' and isinstance(b,bytes): b=b.decode('utf-8','ignore') if R.random()<.9 else b
        def out(ch=ch,b=b):
            try: ch.send(b)
            except Exception: pass
        p.loop.call_soon_threadsafe(out); n+=1; time.sleep(.0015); n%500 or s.clear()
        if not half and time.time()>end-SEC: half=True; before=mem(s.p.pid)
    print('     ',n,'messages')
    def back():
        q=again(); m=len(s.log('move')); q.say('m3,3'); time.sleep(.6); r=len(s.log('move'))>m; q.close(); return r
    p.over or p.close(); well(s,'the conversation from afar',before,back)
    # on its open line: packets from somebody who found out the port
    p=again(); before=mem(s.p.pid); inodes={os.readlink(f'/proc/{s.p.pid}/fd/{x}')[8:-1] for x in os.listdir(f'/proc/{s.p.pid}/fd') if os.readlink(f'/proc/{s.p.pid}/fd/{x}').startswith('socket:')}; ports=[int(l.split()[1].split(':')[1],16) for f in ('udp','udp6') if os.path.exists('/proc/net/'+f) for l in open(f'/proc/net/{f}').read().split('\n')[1:] if l and l.split()[9] in inodes]
    u=[socket.socket(socket.AF_INET,socket.SOCK_DGRAM) for _ in range(6)]; n=0; end=time.time()+SEC; seen=[]
    while time.time()<end:
        x=R.choice(u); k=R.randrange(5); a=os.urandom(12)
        b={0:lambda:os.urandom(R.randrange(1400)),1:lambda:struct.pack('>HHI',1,R.choice([0,8,40,1200]),0x2112A442)+a+os.urandom(R.choice([0,8,40])),2:lambda:struct.pack('>HHI',R.choice([1,0x101,0x111]),12,0x2112A442)+a+struct.pack('>HH',6,8)+b'abcd:efg',3:lambda:bytes([R.choice([20,21,22,23]),254,R.choice([253,255])])+os.urandom(8)+struct.pack('>H',R.choice([0,40,300]))+os.urandom(R.choice([0,40,300])),4:lambda:bytes([128+R.randrange(64)])+os.urandom(60)}[k]()
        for port in ports:
            try: x.sendto(b,('127.0.0.1',port)); n+=1
            except OSError: pass
        if n%400==0:
            x.setblocking(False)
            try: seen.append(x.recv(2000))
            except OSError: pass
            x.setblocking(True); time.sleep(.004)
    m=len(s.log('move')); p.say('m3,3'); time.sleep(.6); print('     ',n,'packets at',len(ports),'ports'); c('packets of a stranger on the open line: the phone does not notice',not p.over and len(s.log('move'))>m); c('  … and the stranger gets no answer',not seen,seen[:2]); p.close(); well(s,'the open line',before,back); h.stop()
    # an introduction service that lies
    n=[0]; srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); srv.bind(('127.0.0.1',8787)); srv.listen(20); stop=time.time()+SEC*2; before=mem(s.p.pid); aad=lambda k:f"{k}\n{place['hub']}\n{place['slot']}".encode(); SDP=p.rtc.localDescription.sdp if p.rtc.localDescription else 'v=0'
    def letter():
        k=R.randrange(4); num=max(int(time.time()*1000),place['n']+1); place['n']=num
        o=dict(v=1,min=1,n=num,sdp=cut(SDP.encode()).decode('utf-8','ignore') if k else value())
        # (A number from the far future would lock this phone out by itself: whoever has its key may do that.)
        if k==1: o={**o,**R.choice([{x:value()} for x in ('v','min','sdp','also')]+[{'n':R.choice([None,-1,0,'x',[],1.5])}])}
        if k==2: o=dict(n=num,also=[R.choice(['candidate:1 1 udp 1 127.0.0.1 9 typ host','candidate:'+odd()[:200],value()]) for _ in range(R.randrange(40))])
        kind='more' if k==2 else R.choice(['offer','offer','join']); return plain.b64((place['me'][1] if kind=='join' else b'')+plain.seal(place['me'],place['pc'],aad(kind),json.dumps(o).encode())) if R.random()<.8 else plain.b64(os.urandom(R.randrange(400)))
    def lie(x):
        import base64,hashlib
        try:
            x.settimeout(5); b=b''
            while b'\r\n\r\n' not in b: b+=x.recv(4096)
            k=next(l.split(b': ')[1] for l in b.split(b'\r\n') if l.lower().startswith(b'sec-websocket-key')); x.sendall(b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+base64.b64encode(hashlib.sha1(k+b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest())+b'\r\n\r\n')
            def say(m,op=1): x.sendall(bytes([128|op])+(bytes([len(m)]) if len(m)<126 else b'\x7e'+struct.pack('>H',len(m)) if len(m)<65536 else b'\x7f'+struct.pack('>Q',len(m)))+m)
            say(b'{"t":"hello"}')
            for _ in range(R.randrange(20,120)):
                k=R.randrange(6); m=json.dumps({'t':'letter','from':R.choice(['a','b',value()]),'slot':place['slot'] if R.random()<.9 else value(),'m':letter()}).encode() if k<3 else json.dumps({'t':R.choice(['letter','hello','x']),**{q:value() for q in ('from','slot','m')}}).encode() if k==3 else cut(b'{"t":"letter","from":"a","slot":"b","m":"c"}') if k==4 else os.urandom(R.randrange(300)); say(m,1 if R.random()<.95 else R.choice([2,9,10])); n[0]+=1; time.sleep(.003)
            if R.random()<.3: x.sendall(os.urandom(50))
        except (OSError,StopIteration): pass
        x.close()
    srv.settimeout(.5)
    while time.time()<stop:
        try: x,_=srv.accept(); threading.Thread(target=lie,args=(x,),daemon=True).start()
        except OSError: pass
    srv.close(); print('     ',n[0],'lies'); time.sleep(6); h.start(); s.until(lambda st:st['remote']['up'],60); c('an introduction service that lies: afterwards the line stands again',s.state['remote']['up'] and not s.state['remote']['old'],s.state['remote']); well(s,'its lies',before,back); d.stop(); h.stop(); s.stop()
import threading
PARTS=dict(home=home,afar=afar)
if __name__=='__main__': [PARTS[x]() for x in sys.argv[3:] or PARTS]; c.end()
