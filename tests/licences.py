"""The licences of everything that is built into Cookimote, in licences.txt: it lies in the repository and goes along with Setup and Portable.
    python3 licences.py --write     makes the file anew, after a library came, went or changed
Without an argument it checks that nothing is missing, and that no licence has crept in that would stand in the way of selling a theme or of an app store."""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = os.path.join(ROOT, 'licences.txt'); FINE = {'MIT', 'MIT-0', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', '0BSD', 'ISC', 'Zlib', 'Unicode-3.0', 'IJG', 'CC0-1.0', 'Unlicense', 'BSL-1.0'}
FONTS = [('Gabarito', 'web/GABARITO-OFL.txt'), ('Jersey 10, 15 and 20', 'web/themes/pixel/fonts/JERSEY-OFL.txt'), *((n, f'web/themes/oven/fonts/{n.upper()}-OFL.txt') for n in ('Caveat', 'Corben', 'Jost'))]
SCRIPTS = [('qr 0.7.2', 'web/QR-MIT.txt')]      # what others have written of the pages
def parts():
    """What Portable (MSVC) and Setup (GNU) compile, and nothing that only the tests need."""
    names = set()
    for t in ('x86_64-pc-windows-msvc', 'x86_64-pc-windows-gnu'):
        out = subprocess.run(['cargo', 'tree', '--locked', '--target', t, '-e', 'normal,build', '--prefix', 'none', '--no-dedupe'], cwd=ROOT, capture_output=True, text=True, check=True).stdout; names |= {tuple(l.split()[:2]) for l in out.split('\n') if l.strip()}
    m = json.loads(subprocess.run(['cargo', 'metadata', '--locked', '--format-version', '1'], cwd=ROOT, capture_output=True, text=True, check=True).stdout); return sorted((p for p in m['packages'] if (p['name'], 'v' + p['version']) in names and p['name'] != 'cookimote'), key=lambda p: (p['name'], p['version']))
def allowed(l):
    """Whether one of the ways to read "A OR (B AND C)" uses nothing but licences from the list."""
    e = re.sub(r'\s*/\s*', ' OR ', l); names = set(re.findall(r'[\w.+-]+', e)) - {'OR', 'AND', 'WITH'}; e = re.sub(r'[\w.+-]+', lambda x: {'OR': 'or', 'AND': 'and'}.get(x[0], str(x[0] in FINE)), e); return eval(e, {'__builtins__': {}}) if names else False
def text(p):
    d = os.path.dirname(p['manifest_path']); f = sorted(x for x in os.listdir(d) if x.upper().startswith(('LICEN', 'COPYING', 'NOTICE')) and os.path.isfile(os.path.join(d, x)))
    # Of several to choose from, the shortest way to say it: MIT if that is one of them.
    if 'MIT' in p['license'] and ' AND ' not in p['license']: f = [x for x in f if 'MIT' in x.upper()] or f
    t = '\n\n'.join(open(os.path.join(d, x), encoding='utf-8', errors='replace').read().replace('\r', '').strip() for x in f); return t or f"(Its archive brings no text along. {p['license']}, see {p.get('repository') or 'https://crates.io/crates/' + p['name']})\n\n" + MIT.format(', '.join(re.sub(r'\s*<.*?>', '', a) for a in p['authors']) or 'its authors')
MIT = '''Copyright (c) {}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.'''
def make():
    l = parts(); same = {}
    for p in l: same.setdefault(re.sub(r'[ \t]+', ' ', text(p)), []).append(p)
    o = ['Cookimote is made with the work of others. These are their licences.', '', 'Libraries: ' + ', '.join(f"{p['name']} {p['version']}" for p in l), 'In the pages: ' + ', '.join(n for n, _ in SCRIPTS), 'Typefaces: ' + ', '.join(n for n, _ in FONTS), '']
    for t, ps in sorted(same.items(), key=lambda x: x[1][0]['name']): o += ['=' * 100, ', '.join(f"{p['name']} {p['version']}" for p in ps) + f"  ({', '.join(sorted({p['license'] for p in ps}))})", '=' * 100, '', t, '']
    for n, f in SCRIPTS + FONTS: o += ['=' * 100, n, '=' * 100, '', open(os.path.join(ROOT, f), encoding='utf-8').read().strip(), '']
    return '\n'.join(o) + '\n'
if __name__ == '__main__':
    l = parts(); bad = [(p['name'], p['license']) for p in l if not allowed(p['license'] or '')]; print(f'{len(l)} libraries', 'all under licences that ask for no more than being named' if not bad else f'NOT FINE: {bad}')
    if '--write' in sys.argv: open(FILE, 'w', encoding='utf-8', newline='\n').write(make()); print(os.path.getsize(FILE), 'bytes')
    now = open(FILE, encoding='utf-8').read() if os.path.exists(FILE) else ''; line = next((x for x in now.split('\n') if x.startswith('Libraries: ')), ''); right = line == 'Libraries: ' + ', '.join(f"{p['name']} {p['version']}" for p in l); fonts = all(open(os.path.join(ROOT, f), encoding='utf-8').read().strip() in now for _, f in SCRIPTS + FONTS)
    print('licences.txt is as it should be' if right and fonts else 'licences.txt is out of date: python3 tests/licences.py --write'); sys.exit(0 if right and fonts and not bad else 1)
