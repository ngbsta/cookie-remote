"""The live screen the way real Windows does it: screen duplication and the graphics card, with a stand-in for the part Wine lacks."""
import os,sys,time,json,glob,io
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from client import *
import numpy as np
from PIL import Image
for k in list(os.environ):
    if k.lower().endswith('_proxy'): os.environ.pop(k)
C='/tmp/wp/drive_c/'; bad=0
def ok(n,c,i=''):
    global bad; bad+=not c; print('ok   ' if c else 'FAIL ',n,'' if c else i,flush=True)
key=json.load(open(glob.glob(C+'users/*/AppData/Roaming/Cookie Remote/settings.json')[0]))['key']; w=Ws('127.0.0.1',2665,key,name='iPhone'); W,H=1280,720
w.send(json.dumps(dict(t='view',on=True,v=1,r=[0,0,1,1],w=W,h=H,q=1))); pic=None; first=None; n=0; dark=0; seen=[]; t0=time.time(); gap=0; last=t0; say=[]
def want(w_,h_,sw,sh):
    y,x=np.mgrid[0:h_,0:w_]; X=(x+.5)*sw/w_; Y=(y+.5)*sh/h_; return np.stack([X*200/sw+30,Y*200/sh+30,np.where(((X//40+Y//40)%2)==1,90,140)],-1)
while time.time()-t0<9:
    try: o,b=w.recv()
    except TimeoutError: break
    if o!=2: say.append(b[:90]); continue
    v,i=struct.unpack('>II',b[:8]); aw,ah,ax,ay,sw,sh,cnt,q=struct.unpack('>8H',b[8:24]); p=24
    if pic is None or pic.shape[:2]!=(ah,aw): pic=np.zeros((ah,aw,3),'uint8'); size=(aw,ah,sw,sh)
    for _ in range(cnt):
        x,y,pw,ph,l=struct.unpack('>4HI',b[p:p+12]); p+=12; im=np.asarray(Image.open(io.BytesIO(b[p:p+l])).convert('RGB')); p+=l; m=pic[y:y+ph,x:x+pw]; m[:]=im[:m.shape[0],:m.shape[1]]
    w.send('f'+str(i)); n+=1; t=time.time(); gap=max(gap,t-last) if n>3 else 0; last=t
    if first is None: first=pic.copy(); print('     first picture %.0f ms'%((t-t0)*1000))
    dark+=pic.mean()<40
    if n%40==0: seen.append(t-t0)
ok('picture arrives',n>200,(n,say[:6])); W0=want(*size); e=np.abs(first.astype(int)-W0).mean(); ok('first picture is the desktop, not an empty one',e<8,e); ok('never a black picture',dark==0,dark)
m=np.abs(pic.astype(int)-W0).max(-1)>60; ys,xs=np.where(m); k=size[0]/size[2]; ok('box in place, no trail behind it',len(xs)>50 and xs.max()-xs.min()<=160*k*2+30 and ys.max()-ys.min()<=90*k+20,(len(xs),xs.min() if len(xs) else 0,xs.max() if len(xs) else 0,ys.min() if len(ys) else 0,ys.max() if len(ys) else 0))
log=[l.strip() for l in open(C+'dxgi.log')]; ok('rebuilt after losing access, picture goes on',log.count('access lost')==1 and sum('started' in l for l in log)==2,log); ok('pictures are released properly',not any('held' in l for l in log),log); ok('does not fall to the slow way',not any(b'gdi' in x for x in say),say[:9])
print('     %d pictures, %.0f/s, longest gap %.0f ms'%(n,n/(last-t0),gap*1000)); Image.fromarray(pic).save('/tmp/dxgi-last.png'); w.send('{"t":"view","on":false}'); time.sleep(1); ok('capture closes when nobody watches',[l.strip() for l in open(C+'dxgi.log')].count('capture closed')==2,open(C+'dxgi.log').read())
