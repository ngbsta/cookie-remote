import os,sys,time,json,glob,subprocess
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from client import *
for k in list(os.environ):
    if k.lower().endswith('_proxy'): os.environ.pop(k)
C='/tmp/wp/drive_c/'; E=['env','-i','LC_ALL=C.UTF-8','HOME=/root','PATH=/usr/bin:/bin','DISPLAY='+os.environ['DISPLAY'],'XAUTHORITY='+os.environ.get('XAUTHORITY',''),'WINEPREFIX=/tmp/wp','WINEDEBUG=-all','XDG_RUNTIME_DIR=/tmp/xr','/usr/lib/wine/wine64']
R=lambda *a:subprocess.run(E+list(a),capture_output=True,text=True).stdout; ok=lambda n,c,i='':print('ok   ' if c else 'FAIL ',n,'' if c else i,flush=True)
log=lambda:[l.split(' ',1)[1].strip() for l in open(C+'fake.log')] if os.path.exists(C+'fake.log') else []
def new(mod=''):
    open(C+'fake.log','w').close(); open(C+'fake.mod','w').write(mod)
def wait(t,s=8):
    e=time.time()+s
    while time.time()<e:
        if any(t in l for l in log()): return True
        time.sleep(.1)
    return False
def till(f,s=9):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.15)
    return False
exe='C:\\Cookie Remote.exe'; start=lambda *a:subprocess.Popen(E+[exe,*a],stdout=open('/tmp/wout.txt','a'),stderr=subprocess.STDOUT); msg=lambda c,*a:R('C:\\post.exe',c,*map(str,a)).strip().split('\n')[-1].strip(); HOST,MAIN='CookieRemoteHost','CookieRemoteWindow'
# 1. an ordinary start
new(); start(); ok('opens and loads the page',wait('page loaded',20),log()); time.sleep(.4); l=log(); ok('order: size, background, hidden, go, visible',[x.split(' ')[0] for x in l if x.split(' ')[0] in('size','background','visible','Navigate')][:5]==['size','background','visible','Navigate','visible'] and 'visible 0' in l and l.index('visible 0')<l.index('visible 1'),l); ok('night background','background 255 21 33 81' in l,l); ok('address belongs to this program',any(x.startswith('Navigate http://127.0.0.1:') and '/pc?t=' in x for x in l),l); ok('size fills the window',any(x.startswith('size 0,0,720,540') for x in l),l)
# what the window can do outside of itself: its own way in, start with Windows, copying the link
tok=[x for x in l if x.startswith('Navigate')][0].split('?t=')[1]; pc=Ws('127.0.0.1',2665,auth=False,path='/pcws?t='+tok); st=pc.json(); ok('own connection of the window',st.get('t')=='state' and 'link' not in st,st)
RUN='HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run'; reg=lambda:[x for x in R('reg','query',RUN).splitlines() if 'Cookie Remote' in x]
def told(f,s=4):
    e=time.time()+s; j=None
    while time.time()<e:
        try: j=pc.json()
        except TimeoutError: break
        if f(j): return j
    return j
pc.s.settimeout(4); pc.send('{"t":"auto","v":true}'); a=told(lambda j:j.get('auto') is True); ok('start with Windows',a.get('auto') is True and any('"C:\\Cookie Remote.exe" --tray' in x for x in reg()),(a,reg())); pc.send('{"t":"auto","v":false}'); a=told(lambda j:j.get('auto') is False); ok('turning it off removes the entry',a.get('auto') is False and not reg(),reg())
k=subprocess.Popen(E+['C:\\post.exe','hold','90'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.6); link='http://%s:%s/#k='+json.load(open(glob.glob(C+'users/*/AppData/Roaming/Cookie Remote/settings.json')[0]))['key']
pc.send('{"t":"copy"}'); a=told(lambda j:j.get('t')=='copied'); p=msg('clipboard'); ok('link is copied to the clipboard',a.get('ok') is True and p.startswith('http://') and p.endswith(link.split('/')[-1]),(a,p)); k.wait(); pc.close()
# 2. minimise and back
new(); msg(MAIN,'min'); time.sleep(.6); l=log(); ok('minimised: drawing stops, size is not zeroed','visible 0' in l and not any(x.startswith('size 0,0,0,0') for x in l),l); new(); msg(MAIN,'restore'); time.sleep(.6); ok('visible when restored','visible 1' in log(),log())
# 3. the cross hides it, a second start shows it again, the timer frees it
new(); msg(MAIN,0x10,0,0); ok('close button hides, does not quit',till(lambda:'visible 0' in log()) and 'Close' not in log() and msg(MAIN,'there')=='there 0',(log(),msg(MAIN,'there'))); new(); start(); ok('starting the exe again brings the same window',till(lambda:'visible 1' in log() and msg(MAIN,'there')=='there 1') and not any(x.startswith('open ') for x in log()) and msg(MAIN,'there')=='there 1',(log(),msg(MAIN,'there')))
hide=lambda:(msg(MAIN,0x10,0,0),till(lambda:msg(MAIN,'there')=='there 0'),time.sleep(.3),msg(HOST,0x113,1,0),till(lambda:msg(MAIN,'there')=='none 0'))
new(); hide(); l=log(); ok('after waiting in the tray the page closes and memory is freed','Close' in l and 'freed controller' in l and msg(MAIN,'there')=='none 0' and not any('TOO OFTEN' in x for x in l),(l,msg(MAIN,'there')))
# 4. what draws the page crashes
new('crash=500'); msg(HOST,0x8003,0,0); ok('opens again',wait('page loaded'),log()); ok('process crashes',wait('process crashed'),log()); time.sleep(2.2); l=log(); ok('recovers from a crash',sum(x=='page loaded' for x in l)==2 and 'Close' in l and not any('TOO OFTEN' in x for x in l),l)
hide()
# 5. the first try fails because the last one is still closing
new('failctl=1'); msg(HOST,0x8003,0,0); ok('second try works when the first fails',wait('page loaded',10) and 'controller error' in log(),log()); hide()
# 6. it never works: the page goes to the browser, the empty window goes away, the next click tries again
new('failenv=99'); msg(HOST,0x8003,0,0); till(lambda:sum(x=='environment error' for x in log())>3,12); till(lambda:msg(MAIN,'there')=='none 0'); time.sleep(1); l=log(); ok('gives up after four tries, no empty window is left',sum(x=='environment error' for x in l)==4 and msg(MAIN,'there')=='none 0',(l,msg(MAIN,'there'))); new(); msg(HOST,0x8003,0,0); ok('the next click tries again',wait('page loaded',10),log())
key=json.load(open(glob.glob(C+'users/*/AppData/Roaming/Cookie Remote/settings.json')[0]))['key']; w=Ws('127.0.0.1',2665,key,name='iPhone'); ok('program is alive',w.info['t']=='ok',w.info); w.close()
