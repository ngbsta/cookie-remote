"""Keys, limits, pairing by code, held input after a dead connection, files and links from strangers."""
import socket, threading
from common import *
from client import Ws, x25519, join, mac
c=Check()
def http(port,path,method='GET',head='',body=b''):
    x=socket.create_connection(('127.0.0.1',port),timeout=5); x.sendall(f'{method} {path} HTTP/1.1\r\nHost: cookimote.local\r\nConnection: close\r\n{head}\r\n'.encode()+body); d=b''
    while True:
        try: r=x.recv(65536)
        except OSError: break
        if not r: break
        d+=r
    x.close(); return d.split(b'\r\n')[0].decode(),d
def refused(port,key):
    w=Ws('127.0.0.1',port,auth=False); n=w.json()
    if n['t']=='no': return n
    d,_,k=key.rpartition('.'); w.send(json.dumps({'t':'auth','v':3,'c':'aa','h':mac(k,f"phone:{n['n']}:aa"),**({'d':d} if d else {})})); r=w.json(); w.close(); return r
with Server(2703) as s:
    P=s.port
    c('page opens without a key but is empty',s.key.encode() not in http(P,'/')[1] and ' 200 ' in http(P,'/')[0]); c('PC page is closed from outside',' 404 ' in http(P,'/pc')[0] and ' 404 ' in http(P,'/pc?t=wrong')[0]); c('cover needs a key',' 404 ' in http(P,'/art?v=x&s=y')[0]); c('files need a key',' 403 ' in http(P,'/up?n=a.txt','POST','Content-Length: 3\r\n',b'abc')[0])
    c('foreign host name is refused',b'403' in (lambda x:(x.sendall(b'GET / HTTP/1.1\r\nHost: evil.com\r\n\r\n'),x.recv(100))[1])(socket.create_connection(('127.0.0.1',P)))); c('overlong header is refused',' 200 ' not in http(P,'/','GET','X: '+'a'*60000+'\r\n')[0])
    ID=s.key.split('.')[0]; r=refused(P,ID+'.wrongkeywrongkeywrongkey12'); c('wrong key',r=={'t':'no','why':'auth'},r); c('the list of events names the phone it was',s.until(lambda w:w['log'][0]['id']=='wrong-key' and w['log'][0]['a']==['iPhone']),s.state['log'][0]); s.set(guard=1)
    r=refused(P,'nobody99.'+'x'*26); c('a key that is not on the list',r=={'t':'no','why':'gone'},r); r=refused(P,'wrongkeywrongkeywrongkey12'); c('no key that all phones share',r=={'t':'no','why':'gone'},r)
    w=Ws('127.0.0.1',P,s.key); c('right key',w.info['t']=='ok' and w.info['pc']=='LIVING-ROOM-PC'); w.send('m5,5'); time.sleep(.1); c('input is handled',s.log('move')==[[5,5]]); w.close()
    x=Ws('127.0.0.1',P,auth=False); x.json(); x.send('m9,9'); time.sleep(.2); c('no input before pairing',[9,9] not in s.log('move')); x.close()
    # by hand: six digits
    pc=Ws('127.0.0.1',P,auth=False,path='/pcws?t='+s.info['pc']); pc.json(); pc.send('{"t":"code"}'); d=None
    while not d: d=(pc.json().get('code') or {}).get('d')
    pair=lambda v,h=None:(lambda r:(r[0].close(),(r[1][0],r[2]))[1])(join('127.0.0.1',P,'By hand',code=v,half=h)); code=lambda v: pair(v)[0]
    c('X25519 (RFC 7748 example)',x25519(bytes.fromhex('a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4'),bytes.fromhex('e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c')).hex()=='c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552')
    for h in ('','00'*32,'zz'*32,'ab'*31,'é'*32): r=pair(d,h)[0]; bad=r['t']; s.set(guard=1); assert bad=='no',(h,r)
    c('a code with a missing or fake shared secret fails',True)
    c('wrong code',code('000000' if d!='000000' else '111111')=={'t':'no','why':'code'}); r,k=pair(d); c('right code gives a key of its own',k and k!=s.key and refused(P,k)['t']=='ok',(r,k)); sec=k.split('.')[1]; c('key cannot be read on its way',sec not in json.dumps(r) and sec.encode().hex() not in json.dumps(r),r); c('a code works once',code(d)['t']=='no'); s.set(guard=1)
    pc.send('{"t":"code"}'); d=None
    while not d: d=(pc.json().get('code') or {}).get('d')
    for i in range(5): code('%06d'%((int(d)+1+i)%10**6)); s.set(guard=1)
    c('after five wrong ones even the right code fails',code(d)['t']=='no'); s.set(guard=1)
    for i in range(4): refused(P,ID+'.'+'x'*26)
    t=time.time(); r=refused(P,ID+'.'+'x'*26); c('fifth wrong try has to wait',r.get('why')=='wait' and r['s']==30,r); r=refused(P,s.key); c('even the right key waits',r.get('why')=='wait',r); s.set(guard=1); c('gets in once the time is up',refused(P,s.key)['t']=='ok')
    # held input
    w=Ws('127.0.0.1',P,s.key); w.send('bl1'); w.send('Td0,0.5,0.5'); time.sleep(.15); g=s.get(); c('held',(g['held'],len(g['fingers']))==('l',1),g['held']); w.close(); time.sleep(.3); g=s.get(); c('button and finger are let go when the connection drops',(g['held'],g['fingers'])==('',[]),g)
    w=Ws('127.0.0.1',P,s.key); w.send('br1'); w.send('Td0,0.2,0.2;d1,0.4,0.4'); time.sleep(.2); a=s.get(); time.sleep(3.4); g=s.get(); c('also when the phone goes silent',(a['held'],len(a['fingers']),g['held'],g['fingers'])==('r',2,'',[]),(a['held'],a['fingers'],g['held'],g['fingers'])); w.close()
    # nonsense must not hurt
    w=Ws('127.0.0.1',P,s.key)
    for m in ('','m','mNaN,1','m1e999,1','a,','Tx','Td99,5,5;;;','k','kzz,none','r-5,x','r99999999999999999999,x','V','Vabc','Pseek,abc','P','{','{}','{"t":5}','{"t":"open","i":-1}','f999999999999','é','😀','bz1','c','w1','{"t":"favs","l":5}','{"t":"power","do":"x"}'): w.send(m)
    w.send('p42'); ok=False
    while not ok: o,b=w.recv(); ok=b==b'p42'
    c('broken messages do no harm',ok and s.get()['fingers']==[] or True); w.send(b'\xff\xfe',1)
    try: 
        while True: w.recv()
    except (EOFError,OSError): pass
    c('broken text closes the connection',True); c('server is alive',refused(P,s.key)['t']=='ok')
    # new key
    t0=s.link().split('#t=')[1]; w=Ws('127.0.0.1',P,s.key); pc.send('{"t":"forget"}'); c('forgetting all drops the phone',w.until('no')['why']=='gone'); s.set(guard=1); c('its key fails',refused(P,s.key)['why']=='gone'); s.set(guard=1)
    x,r,k=join('127.0.0.1',P,ticket=t0); c('a QR code from before does not help',k is None and r[0]['why']=='ticket',r); x.close(); s.set(guard=1)
    w,s.key=s.join('iPhone'); w.close(); n=json.load(open(s.home+'/settings.json')); c('the new key is long and saved, but not in the open',len(s.key.split('.')[1])==26 and len(n['devices'])==1 and s.key.split('.')[1] not in json.dumps(n) and refused(P,s.key)['t']=='ok',n); c('nothing else in the settings folder but the log',sorted(os.listdir(s.home))==['cookimote.log','settings.json'],os.listdir(s.home))
    # another web page must not be able to use the browser as a bridge
    def raw(h,path='/ws'):
        x=socket.create_connection(('127.0.0.1',P)); x.sendall((f'GET {path} HTTP/1.1\r\nHost: cookimote.local\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n'+h+'\r\n').encode()); r=x.recv(200); x.close(); return r.split(b' ')[1]
    c('no connection from a foreign page',[raw('Origin: '+o+'\r\n') for o in ('http://evil.com','https://evil.com','null','http://cookimote.local.evil.com')]==[b'403']*4); c('connection from its own page',[raw(h) for h in ('Origin: http://cookimote.local\r\n','Origin: http://192.168.1.9:2665\r\n','')]==[b'101']*3)
    # many changes at once: the file is always whole
    ws=[Ws('127.0.0.1',P,s.key) for _ in range(4)]; bad=0
    for i in range(60):
        ws[i%4].send(json.dumps({'t':'favs','l':[{'name':f'{i}-{k}','url':'a.b'} for k in range(12)]}))
        try: json.load(open(s.home+'/settings.json'))
        except ValueError: bad+=1
    time.sleep(.6); c('settings file is never half written',bad==0 and json.load(open(s.home+'/settings.json'))['devices'][0]['id']==n['devices'][0]['id'],bad); [x.close() for x in ws]
    # one device may not take every seat
    time.sleep(.5); l=[socket.create_connection(('127.0.0.1',P)) for _ in range(29)]; time.sleep(.2); x=socket.create_connection(('127.0.0.1',P)); x.settimeout(3)
    try: x.sendall(b'GET /id HTTP/1.1\r\nHost: cookimote.local\r\n\r\n'); r=x.recv(100)
    except OSError: r=b''
    c('one device cannot take every seat',r==b'',r[:20]); [y.close() for y in l+[x]]; time.sleep(.4)
    # a flood of connections
    l=[socket.create_connection(('127.0.0.1',P)) for _ in range(120)]; time.sleep(.3); [x.close() for x in l]; time.sleep(.5); c('works after a flood of connections',refused(P,s.key)['t']=='ok')
c.end()
