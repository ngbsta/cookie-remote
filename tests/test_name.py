"""The name. Until 3.0 this was "Cookie Remote". Wherever that is still written, in the repository or in the exe, it has to be needed and to be on this list.
python3 test_name.py [an exe]"""
import re, subprocess, sys
from common import *
OLD=re.compile(r'cookie[ _.-]?remote|cookie\.local|COOKIE_',re.I)
# file: how often, and why it has to stay
STAYS={
 'README.md':(1,'tells those who come from the older version that their phones stay paired'),
 '.github/release-notes.md':(1,'the same'),
 'src/before.rs':(5,'the one place in the program that knows the old name: the folders to take the settings from, the window and the lock by which older copies are found, cookie.local for the icons on home screens'),
 'src/win/sys.rs':(1,'the firewall rule of the old exe, removed together with making the new one'),
 'setup/setup.iss':(5,'finds, closes and clears away an installation with the old name'),
 'tests/windows/moving.ps1':(4,'installs an older version and moves from it to this one'),
 'tests/test_moving.py':(6,'the same with the settings and the addresses, without Windows'),
 'tests/test_name.py':(None,'this list'),
}
IN_EXE={'Cookie Remote','CookieRemote','cookie remote'}      # as folder, window and lock, rule
c=Check(); files=subprocess.check_output(['git','-C',ROOT,'ls-files','-co','--exclude-standard'],text=True).split('\n'); files=[f for f in files if 'node_modules' not in f]; seen={}
for f in filter(None,files):
    if not os.path.exists(os.path.join(ROOT,f)): continue
    if OLD.search(f): seen.setdefault(f,[]).append('its own name')
    b=open(os.path.join(ROOT,f),'rb').read()
    for t in {b.decode('utf-8','ignore'),b.decode('utf-16-le','ignore')}:
        for l in t.split('\n'):
            for m in OLD.finditer(l): seen.setdefault(f,[]).append(m[0])
for f,l in sorted(seen.items()):
    n,why=STAYS.get(f,(0,''))
    c(f'{f}: {len(l)} times, {why or "not on the list"}',n is None or len(l)<=n,l[:6])
c('nothing on the list that is no longer needed',all(f in seen for f in STAYS),[f for f in STAYS if f not in seen])
for exe in sys.argv[1:] or [EXE]:
    b=open(exe,'rb').read(); found=set()
    for t in (b.decode('latin-1'),b[::2].decode('latin-1'),b[1::2].decode('latin-1')): found|={m[0] for m in OLD.finditer(t)}
    c(f'{os.path.basename(exe)}: {sorted(found)}',found<=IN_EXE|{'cookie.local'})
c.end()
