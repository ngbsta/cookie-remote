"""A bare phone: speaks the protocol without a browser. Used for Wine, for the real PC and for speed tests."""
import socket, os, base64, hashlib, hmac, json, struct, time
class Ws:
    def __init__(s,host,port,key=None,path='/ws',name='Test',auth=True):
        s.s=socket.create_connection((host,port),timeout=8); s.s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); s.b=b''
        k=base64.b64encode(os.urandom(16)).decode(); s.s.sendall(f'GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode())
        while b'\r\n\r\n' not in s.b:
            d=s.s.recv(4096)
            if not d: raise EOFError
            s.b+=d
        s.head,s.b=s.b.split(b'\r\n\r\n',1); s.info=None
        if auth and key:
            n=s.json()['n']; c=os.urandom(8).hex(); h=lambda m:hmac.new(key.encode(),m.encode(),hashlib.sha256).hexdigest()
            s.send(json.dumps({'t':'auth','c':c,'h':h(f'phone:{n}:{c}'),'name':name})); s.info=s.json(); assert s.info.get('h')==h(f'pc:{c}:{n}'),s.info; s.token=h('http:'+n)[:32]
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
def x25519(k,u):
    P=2**255-19; k=bytearray(k); k[0]&=248; k[31]=k[31]&127|64; u=bytearray(u); u[31]&=127; s=int.from_bytes(k,'little'); x=int.from_bytes(u,'little')%P; a,b,c,d=1,0,x,1
    for t in range(254,-1,-1):
        on=s>>t&1
        if on: a,b,c,d=c,d,a,b
        e=(a+b)**2%P; f=(a-b)**2%P; g=e-f; h=(c-d)*(a+b); j=(c+d)*(a-b); c=(h+j)**2%P; d=x*(h-j)**2%P; a=e*f%P; b=g*(e+121665*g)%P
        if on: a,b,c,d=c,d,a,b
    return (a*pow(b,P-2,P)%P).to_bytes(32,'little')
def pair(host,port,code,half=None):
    """What a phone does with the six digits. Gives the answer and the key in it."""
    w=Ws(host,port,auth=False); w.json(); k=os.urandom(32); p=x25519(k,bytes([9]+[0]*31)).hex() if half is None else half; w.send(json.dumps({'t':'code','d':code,'p':p})); r=w.json(); w.close()
    if r.get('t')!='key': return r,None
    m=hmac.new(x25519(k,bytes.fromhex(r['p'])).hex().encode(),f"{p}:{r['p']}".encode(),hashlib.sha256).digest(); return r,bytes(a^b for a,b in zip(bytes.fromhex(r['k']),m)).decode('latin-1')
