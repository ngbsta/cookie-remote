import os,sys,time,json,glob,subprocess
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from client import *
for k in list(os.environ):
    if k.lower().endswith('_proxy'): os.environ.pop(k)
C='/tmp/wp/drive_c/'; ok=lambda n,c,i='':print('ok   ' if c else 'FAIL ',n,'' if c else i,flush=True)
pa=lambda *a:subprocess.run(['pactl',*a],capture_output=True,text=True,env={'PATH':'/usr/bin:/bin','XDG_RUNTIME_DIR':'/tmp/xr','HOME':'/root'}).stdout
key=json.load(open(glob.glob(C+'users/*/AppData/Roaming/Cookie Remote/settings.json')[0]))['key']; w=Ws('127.0.0.1',2665,key,name='iPhone')
a=w.until('vol',6); print('   ',a); ok('volume and device name are read',isinstance(a['v'],int) and a.get('d'),a)
w.send('Vm'); d=w.until('vol',4); print('   ',d); ok('mutes',d['m'] is True,d); w.send('V52'); d=w.until('vol',4); print('   ',d); ok('changing the volume unmutes',not d['m'],d)
w.send('Pouts'); o=w.until('outs',4); print('   ',o); ok('outputs are listed, the one in use is among them',len(o['l'])>=2 and o['cur'] in [i for i,_ in o['l']] and all(n for _,n in o['l']),o)
w.send('Pout,nope'); ok('an unknown output is refused',w.until('outbad',4)['t']=='outbad')
n=next(i for i,_ in o['l'] if i!=o['cur']); w.send('Pout,'+n); time.sleep(1); w.send('Pouts'); q=w.until('outs',4); print('    after choosing (Wine may not carry it out):',q['cur']==n)
