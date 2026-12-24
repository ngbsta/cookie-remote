"""What phones do, for the tests on a real Windows.
phones.py key <port> <key>                     prints "ok" if that key opens the door
phones.py move <port> <shared key> <name>      a phone of an older version moves over; prints the key of its own that it got
phones.py use <port> <key> <theme> <name>      somebody has made it their own: another theme, a favourite with that name
phones.py ask <port> <key> <theme>    one phone asks for it; prints what both of them were told, and what they had before
phones.py hear <port> <key> <file>    both only listen; writes "ready" into the file, then what they were told"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from client import Ws, join
do, port, key, what = sys.argv[1], int(sys.argv[2]), sys.argv[3], (sys.argv + [''])[4]
if do == 'move':
    w, said, own = join('127.0.0.1', port, what, shared=key); print(own or said); sys.exit()
if do in ('key', 'use'):
    a = Ws('127.0.0.1', port, key, name='iPhone')
    if do == 'use':
        a.send(json.dumps({'t': 'favs', 'l': [{'name': sys.argv[5], 'icon': '', 'url': 'example.org'}]})); a.until('favs')
        if what != a.info.get('skin', 'milk'): a.send(json.dumps({'t': 'skin', 'v': what})); a.until('skin')
    print('ok'); sys.exit()
a, b = [Ws('127.0.0.1', port, key, name=n) for n in ('One', 'Two')]
if do == 'ask':
    a.send(json.dumps({'t': 'skin', 'v': what})); print(a.until('skin')['v'], b.until('skin')['v'], a.info['skin'])
else:
    open(what, 'w').write('ready'); said = f"{a.until('skin', 30)['v']} {b.until('skin', 30)['v']}"; open(what, 'w').write(said)
