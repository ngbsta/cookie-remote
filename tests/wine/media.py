"""What is playing, read the way real Windows tells it, with a stand-in for the media sessions that Wine lacks."""
import os,sys,time,json,glob,urllib.request
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from client import *
from PIL import Image
for k in list(os.environ):
    if k.lower().endswith('_proxy'): os.environ.pop(k)
C='/tmp/wp/drive_c/'
def ok(n,c,i=''): print('ok   ' if c else 'FAIL ',n,'' if c else i,flush=True)
log=lambda:[l.strip() for l in open(C+'media.log')] if os.path.exists(C+'media.log') else []
def world(*l): open(C+'media.new','w').write(''.join(x+'\n' for x in l)); os.replace(C+'media.new',C+'media.txt'); time.sleep(.05)
def now(f,s=9):
    e=time.time()+s; m=None
    while time.time()<e:
        try: m=w.until('now',1)
        except TimeoutError: continue
        if f(m): return m
    return m or {}
def did(t,s=4):
    e=time.time()+s
    while time.time()<e:
        if any(l.startswith(t) for l in log()): return True
        time.sleep(.05)
    return False
if sys.argv[1:]==['once']:
    for n,c in (('cover1.png','#c8553d'),('cover2.png','#3d55c8')): Image.new('RGB',(300,300),c).save(C+n)
    open(C+'media.log','w').close(); world('SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify|Night Train|Shoreline Cinema|Long Road|1|60|215|1|2|0|C:\\cover1.png|0'); sys.exit()
key=json.load(open(glob.glob(C+'users/*/AppData/Roaming/Cookie Remote/settings.json')[0]))['key']; w=Ws('127.0.0.1',2665,key,name='iPhone')
m=now(lambda m:m.get('on') and m.get('art')); ok('playing: title, artist, album, program',(m.get('title'),m.get('by'),m.get('album'),m.get('app'))==('Night Train','Shoreline Cinema','Long Road','Spotify'),m); ok('length and place (a place told 5 s ago is moved on)',m.get('dur')==215000 and 64000<m.get('pos',0)<76000,m); ok('what is allowed',(m.get('seek'),m.get('next'),m.get('prev'),m.get('rates'),m.get('mix'),m.get('loop'))==(True,True,True,False,True,2),m)
art=lambda v:urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:2665/art?s={w.token}&v={v}',headers={'Host':'cookie.local'}),timeout=5).read(); ok('cover',art(m['art'])==open(C+'cover1.png','rb').read())
w.send('Pplay'); a=now(lambda m:m.get('play') is False,4); ok('play button',did('play/pause 0') and a.get('play') is False,(a,log())); w.send('Pplay'); now(lambda m:m.get('play'),4)
w.send('Pnext'); ok('next',did('next 0'),log()); w.send('Pprev'); ok('previous',did('previous 0'),log()); w.send('Pseek,100000'); ok('seeking',did('seek 100'),log()); w.send('Pskip,10000'); ok('10 seconds forward',did('seek 11'),log()); w.send('Pmix,0'); ok('shuffle',did('shuffle 0'),log()); w.send('Ploop,1'); ok('repeat',did('repeat 1'),log())
world('SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify|Second Song|Island|Long Road|1|0|180|0|0|1|C:\\cover2.png|0'); a=now(lambda m:m.get('title')=='Second Song' and m.get('art') not in('',m0) if (m0:=m['art']) else False); ok('cover of a new song is renewed too',art(a['art'])==open(C+'cover2.png','rb').read(),a); w.send('Prate,1.25'); ok('speed',did('speed 1.25'),log())
world('Chrome|Coverless Video||YouTube|1|5|600|-1|-1|0||0'); a=now(lambda m:m.get('title')=='Coverless Video' and m.get('art')=='',12); ok('no old cover on a video without one',a.get('art')=='' and a.get('mix') is None and a.get('loop') is None and a.get('app')=='Chrome',a)
world('Chrome|Paused Video|Channel||0|5|600|-1|-1|0||0','MSEdge|Playing Series|Netflix||1|50|3600|-1|-1|0||0'); a=now(lambda m:m.get('title')=='Playing Series'); ok('shows what plays, not what is paused',a.get('app')=='Edge' and [x[1] for x in a.get('list',[])]==['Chrome','Edge'],a); w.send('Psrc,Chrome'); a=now(lambda m:m.get('title')=='Paused Video'); ok('source is chosen',a.get('app')=='Chrome' and a.get('play') is False,a)
world('Hung.exe|Hung Program|||1|5|600|-1|-1|0||60000'); time.sleep(1.5); t=time.time(); w.send('Pnext'); ok('a hung program does not lock the remote',did('next 0',5) and time.time()-t<3,time.time()-t); time.sleep(1.5); ok('a slow answer: the media key is not pressed on top of it','key next' not in log(),log()[-3:])
world('Slow.exe|Slow Program|||1|5|600|-1|-1|0||1300'); now(lambda m:m.get('title')=='Slow Program',6); n=len(log()); w.send('Pplay'); time.sleep(3); ok('play and pause are asked for once, also when the program is slow',log()[n:]==['play/pause 0'],log()[n:]); world(); a=now(lambda m:m.get('on') is False); ok('nothing is playing',a.get('on') is False,a); w.send('Pplay'); ok('then the media key does it',did('key play/pause'),log()[-3:]); ok('reference counts are right',not any('TOO OFTEN' in l or 'unexpected' in l for l in log()),log())
