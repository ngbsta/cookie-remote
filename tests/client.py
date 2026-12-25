"""A bare phone: speaks the protocol without a browser. Used beside the browser, on real Windows and for speed tests."""
import socket, os, base64, hashlib, hmac, json, struct, time
mac=lambda k,m:hmac.new(k.encode(),m.encode(),hashlib.sha256).hexdigest()
class Ws:
    def __init__(s,host,port,key=None,path='/ws',name='Test',auth=True,at=None):
        s.s=socket.create_connection((host,port),timeout=8,source_address=at and (at,0)); s.s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); s.b=b''
        k=base64.b64encode(os.urandom(16)).decode(); s.s.sendall(f'GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode())
        while b'\r\n\r\n' not in s.b:
            d=s.s.recv(4096)
            if not d: raise EOFError
            s.b+=d
        s.head,s.b=s.b.split(b'\r\n\r\n',1); s.info=None
        if auth and key:
            # "id.secret" is a key of its own. Without the dot it is the one all phones shared before 3.0, and this behaves like a page of that time.
            n=s.json()['n']; c=os.urandom(8).hex(); d,_,k=key.rpartition('.'); h=lambda m:mac(k,m)
            s.send(json.dumps({'t':'auth','c':c,'h':h(f'phone:{n}:{c}'),**({'v':3,'d':d} if d else {'name':name})})); s.info=s.json(); assert s.info.get('h')==h(f'pc:{c}:{n}'),s.info; s.token=h('http:'+n)[:32]; s.cover=h('cover:'+n)
    def send(s,m,op=1):
        p=m.encode() if isinstance(m,str) else m; l=len(p); k=os.urandom(4)
        s.s.sendall(bytes([0x80|op])+(bytes([0x80|l]) if l<126 else bytes([0xfe])+struct.pack('>H',l) if l<65536 else bytes([0xff])+struct.pack('>Q',l))+k+bytes(x^k[i&3] for i,x in enumerate(p)))
    def _n(s,n):
        while len(s.b)<n:
            d=s.s.recv(262144)
            if not d: raise EOFError
            s.b+=d
        r,s.b=s.b[:n],s.b[n:]; return r
    def recv(s):
        a,b=s._n(2); l=b&127
        if l==126: l=struct.unpack('>H',s._n(2))[0]
        elif l==127: l=struct.unpack('>Q',s._n(8))[0]
        return a&15,s._n(l)
    def json(s):
        while True:
            o,d=s.recv()
            if o==8: raise EOFError
            if o==1 and d[:1]==b'{': return json.loads(d)
    def until(s,t,sec=5):
        e=time.time()+sec
        while time.time()<e:
            j=s.json()
            if j.get('t')==t: return j
        raise TimeoutError(t)
    def close(s): s.s.close()
    def uncover(s,text,n,about):
        """What only this phone may read, see "files" and "invite" in docs/protocol.md."""
        raw=bytes.fromhex(text); return b''.join(bytes(a^b for a,b in zip(raw[i*32:i*32+32],bytes.fromhex(mac(s.cover,f'{about}:{n}'+(f':{i}' if i else ''))))) for i in range((len(raw)+31)//32)).decode()
def x25519(k,u):
    P=2**255-19; k=bytearray(k); k[0]&=248; k[31]=k[31]&127|64; u=bytearray(u); u[31]&=127; s=int.from_bytes(k,'little'); x=int.from_bytes(u,'little')%P; a,b,c,d=1,0,x,1
    for t in range(254,-1,-1):
        on=s>>t&1
        if on: a,b,c,d=c,d,a,b
        e=(a+b)**2%P; f=(a-b)**2%P; g=e-f; h=(c-d)*(a+b); j=(c+d)*(a-b); c=(h+j)**2%P; d=x*(h-j)**2%P; a=e*f%P; b=g*(e+121665*g)%P
        if on: a,b,c,d=c,d,a,b
    return (a*pow(b,P-2,P)%P).to_bytes(32,'little')
def join(host,port,name='Test',tablet=False,ticket=None,code=None,shared=None,half=None,at=None,**more):
    """A phone that is not on the list yet: it comes with the ticket out of the QR code ("id.secret"), the six digits or the old shared key.
    Gives the connection, everything it was told, and its own key as "id.secret". `at` is an address of its own, like 127.0.0.9."""
    w=Ws(host,port,auth=False,at=at); n=w.json()
    if n['t']!='hi': return w,[n],None
    n=n['n']; c=os.urandom(8).hex(); k=os.urandom(32); p=x25519(k,bytes([9]+[0]*31)).hex() if half is None else half; m={'v':3,'c':c,'p':p,'name':name,'kind':'tablet' if tablet else 'phone'}; mix=''
    if ticket: d,_,mix=ticket.partition('.'); m.update(t='ticket',d=d,h=mac(mix,f'phone:{n}:{c}'))
    elif code: m.update(t='code',d=code)
    else: mix=shared; m.update(t='auth',h=mac(mix,f'phone:{n}:{c}'))
    w.send(json.dumps({**m,**more})); r=w.json()
    if r.get('t')!='yours': return w,[r],None
    x=x25519(k,bytes.fromhex(r['p'])).hex(); x=mac(mix,x) if mix else x; b=hmac.new(x.encode(),f"{p}:{r['p']}".encode(),hashlib.sha256).digest(); s=bytes(a^b for a,b in zip(bytes.fromhex(r['k']),b)).decode('latin-1')
    w.info=w.json(); assert w.info.get('h')==mac(s,f'pc:{c}:{n}'),w.info; w.token=mac(s,'http:'+n)[:32]; w.cover=mac(s,'cover:'+n); return w,[r,w.info],r['d']+'.'+s
