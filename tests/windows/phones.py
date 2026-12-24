"""Two phones and one theme, on a real Windows.
phones.py ask <port> <key> <theme>    one phone asks for it; prints what both of them were told, and what they had before
phones.py hear <port> <key> <file>    both only listen; writes "ready" into the file, then what they were told"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from client import Ws
do, port, key, what = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
a, b = [Ws('127.0.0.1', port, key, name=n) for n in ('One', 'Two')]
if do == 'ask':
    a.send(json.dumps({'t': 'skin', 'v': what})); print(a.until('skin')['v'], b.until('skin')['v'], a.info['skin'])
else:
    open(what, 'w').write('ready'); said = f"{a.until('skin', 30)['v']} {b.until('skin', 30)['v']}"; open(what, 'w').write(said)
