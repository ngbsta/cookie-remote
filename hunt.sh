cd tests; cat > six_dbg.py <<'P'
import sys; sys.argv=['x']
from test_remote import *
with sync_playwright() as pw:
    w = Place(pw, v6=True, strict=('pc', 'phone')); s = w.pc; sh2=lambda c: print('$',c,'\n',subprocess.run(c,shell=True,capture_output=True,text=True).stdout[-900:],flush=True)
    for n in ('ck-pc','ck-phone','ck-r-pc','ck-r-phone','ck-inet'): sh2(f'ip netns exec {n} ip -6 -br addr; ip netns exec {n} ip -6 route')
    sh2('ip netns exec ck-pc ping -6 -c 2 -W 1 2001:db8::10; ip netns exec ck-phone ping -6 -c 2 -W 1 2001:db8::10'); sh2('ip netns exec ck-phone python3 -c "import socket;u=socket.socket(socket.AF_INET6,socket.SOCK_DGRAM);u.connect((\'2606:4700:4700::1111\',9));print(u.getsockname())"')
    p = w.phone(invitation(s), standalone=True); print('same', letin(s, p)); ok = on(p, 25000); print('in', ok, state(p)[:200], s.state['phones']); print(open(s.home + '/cookimote.log').read()[-1500:]); sh2('ip netns exec ck-r-pc ip6tables -L -v -n | head -30; ip netns exec ck-r-phone ip6tables -L -v -n | head -30'); w.end()
P
python3 six_dbg.py; python3 test_remote.py six
