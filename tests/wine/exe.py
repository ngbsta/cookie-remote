import sys,json,glob,time,os,subprocess,urllib.request,urllib.error,urllib.parse; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from client import *
for k in list(os.environ):
    if k.lower().endswith('_proxy'): os.environ.pop(k)
f=glob.glob('/tmp/wp/drive_c/users/*/AppData/Roaming/Cookie Remote/settings.json'); key=json.load(open(f[0]))['key']; ok=lambda n,c,i='':print('ok   ' if c else 'FAIL ',n,i if not c else '')
P=2665
for _ in range(60):
    try: w=Ws('127.0.0.1',P,key,name='iPhone'); break
    except OSError: time.sleep(.5)
i=w.info; ok('connected',i['t']=='ok',i); print('   ',{k:i[k] for k in i if k in('pc','ver','addr','mons','touch')})
def up(u):
    try: return json.loads(urllib.request.urlopen(u,timeout=20).read())
    except urllib.error.HTTPError as e: return {'name':'','error':e.code,'b':e.read()}
R=lambda c:subprocess.run(['env','-i','LC_ALL=C.UTF-8','HOME=/root','PATH=/usr/bin:/bin','DISPLAY='+os.environ['DISPLAY'],'XAUTHORITY='+os.environ.get('XAUTHORITY',''),'WINEPREFIX=/tmp/wp','WINEDEBUG=-all','XDG_RUNTIME_DIR=/tmp/xr','/usr/lib/wine/wine64']+c,capture_output=True,text=True).stdout
# typing
w.send('a0.5,0.5'); w.send('cl'); time.sleep(.4); w.send('tHello \u00e7\u011f\u0131\u015f \u00d6\u00dc'); w.send('k,enter'); w.send('tteh cat'); w.send('r7,the cat'); time.sleep(.5)
# a file from the phone
data=os.urandom(3_000_000); u=urllib.request.Request(f'http://127.0.0.1:{P}/up?s={w.token}&n='+urllib.parse.quote('homework éü 1.pdf'),data=data,method='POST',headers={'Host':'cookie.local'}); r=up(u); d=glob.glob('/tmp/wp/drive_c/users/*/Downloads/Cookie Remote/*'); ok('file arrived in Downloads\\Cookie Remote',r['name'].startswith('homework éü 1') and any(open(x,'rb').read()==data for x in d),(r,d))
# timer with and without a window on the page
log=open('/tmp/wp/pctoken','r').read() if os.path.exists('/tmp/wp/pctoken') else ''
w.send('{"t":"power","do":"timer","min":60}'); a=w.until('power'); ok('timer',a['p']['timer'] and a['p']['left']>3590000,a); w.send('{"t":"power","do":"cancel"}'); a=w.until('power'); ok('cancel',a['p'] is None,a)
# favourites are kept
w.send('{"t":"favs","l":[{"name":"Notepad","url":"C:\\\\\\\\windows\\\\\\\\notepad.exe"},{"name":"Missing","url":"C:\\\\\\\\missing\\\\\\\\missing.exe"}]}'); w.until('favs'); w.send('{"t":"open","i":0}'); a=w.until('opened'); ok('opens a program',a['ok'] and a['name']=='Notepad',a); w.send('{"t":"open","i":1}'); a=w.until('opened'); ok('missing program is reported',not a['ok'],a)
j=json.load(open(f[0])); ok('settings saved',[x['name'] for x in j['favs']]==['Notepad','Missing'] and j['key']==key)
# live screen over GDI (Wine has no screen duplication)
w.send('{"t":"view","on":true,"v":1,"r":[0,0,1,1],"w":1280,"h":720,"q":1}'); n=0; t=time.time()
w.s.settimeout(3)
while time.time()-t<2:
    try: o,b=w.recv()
    except TimeoutError: break      # nothing moves on the screen, so nothing is sent
    if o==2: n+=1; w.send('f'+str(struct.unpack('>I',b[4:8])[0])); last=b
ok('live screen arrives',n>0,n); open('/tmp/picture.jpg','wb').write(last[36:]); w.send('{"t":"view","on":false}'); w.s.settimeout(8)
# second start of the same exe must not make a second copy
c=lambda:R(['tasklist']).count('Cookie Remote.exe'); x=c(); subprocess.Popen(['env','-i','LC_ALL=C.UTF-8','HOME=/root','PATH=/usr/bin:/bin','DISPLAY='+os.environ['DISPLAY'],'XAUTHORITY='+os.environ.get('XAUTHORITY',''),'WINEPREFIX=/tmp/wp','WINEDEBUG=-all','XDG_RUNTIME_DIR=/tmp/xr','/usr/lib/wine/wine64','C:\\Cookie Remote.exe','--tray']); time.sleep(3); y=c(); ok('no second copy',(x,y)==(1,1),(x,y)); w.send('p5'); ok('first one keeps running',w.recv()[1][:1] in b'pc{',''); 
pid=subprocess.run("pgrep -f 'Cookie Remote.exe' | head -1",shell=True,capture_output=True,text=True).stdout.strip(); m=[l for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS')]; print('    memory in Wine:',m)
# a different build takes over
os.system('cp "/tmp/older.exe" "/tmp/wp/drive_c/Cookie Remote older.exe"'); subprocess.Popen(['env','-i','LC_ALL=C.UTF-8','HOME=/root','PATH=/usr/bin:/bin','DISPLAY='+os.environ['DISPLAY'],'XAUTHORITY='+os.environ.get('XAUTHORITY',''),'WINEPREFIX=/tmp/wp','WINEDEBUG=-all','XDG_RUNTIME_DIR=/tmp/xr','/usr/lib/wine/wine64','C:\\Cookie Remote older.exe','--tray']); time.sleep(6); z=R(['tasklist']); ok('other build takes over',z.count('Cookie Remote.exe')==0 and z.count('Cookie Remote older.exe')==1,z[-400:]); w2=Ws('127.0.0.1',P,key); ok('phone reconnects with the same key',w2.info['t']=='ok' and [q['name'] for q in w2.info['favs']]==['Notepad','Missing']); R(['taskkill','/im','Cookie Remote older.exe','/f'])
