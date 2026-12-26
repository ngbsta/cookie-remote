"""The code itself, without running it: borders that are easily crossed without anybody noticing. See docs/layers.md."""
import re, shutil, subprocess, tempfile
from common import *
def read(p): return open(os.path.join(ROOT,p),encoding='utf-8').read()
def files(*ends): return [f for f in subprocess.check_output(['git','-C',ROOT,'ls-files','-co','--exclude-standard'],text=True).split('\n') if f.endswith(ends) and os.path.exists(os.path.join(ROOT,f))]
def bare(s):
    """JavaScript without its comments. Good enough for this code: no // inside of quotes except in addresses."""
    s=re.sub(r'/\*.*?\*/',' ',s,flags=re.S); return re.sub(r"(?<![:\"'\\\w])//.*",'',s)
BROWSER=set("""AbortController Array ArrayBuffer BigInt Blob Boolean CSS ClipboardItem DOMParser DataView Date DecompressionStream Error Event File Float32Array Float64Array HTMLCanvasElement Image Infinity Int16Array Int32Array Intl JSON Map Math
MutationObserver Number Object OffscreenCanvas Promise RTCPeerConnection RangeError Response Set String TextDecoder TextEncoder TypeError URL URLSearchParams Uint32Array Uint8Array Uint8ClampedArray WebSocket Worker XMLHttpRequest
addEventListener atob btoa caches cancelAnimationFrame chrome clearInterval clearTimeout createImageBitmap crypto devicePixelRatio document encodeURIComponent fetch getComputedStyle globalThis history indexedDB innerHeight
innerWidth isSecureContext localStorage location matchMedia navigator parseFloat parseInt performance queueMicrotask removeEventListener requestAnimationFrame screen self setInterval setTimeout undefined visualViewport window""".split())
def main():
    c=Check()
    # Lines are long here and often end in a remark. A statement that slips behind one is lost without a sign.
    lost=[f'{f}:{n}: {m[1].strip()[-70:]}' for f in files('.js','.mjs','.rs','.html') for n,l in enumerate(read(f).split('\n'),1) if (m:=re.search(r'(?<![:"\'\w/\\])//(?![/!])(.*(?:;|\)\s*\}|\w+\.\w+ (?:=|\+=|-=) .*))\s*$',l))]; c('no statement has slipped into a remark',not lost,lost)
    way=read('web/way.js'); head=way[:way.index('*/')]; js={f:bare(read(f)) for f in files('.js') if f.startswith('web/')}; screens={f:s for f,s in js.items() if f not in('web/way.js','web/pc.js') and not f.startswith('web/core/')}
    # All files of the page share one scope. A function that is there twice would quietly take the place of the first.
    page=re.findall(r'web!\("([\w/-]+\.js)"\)',read('src/pages.rs').split('fn phone_in')[1].split('\n}')[0]); names={}
    for f in page:
        for n in re.findall(r'(?m)^(?:async )?(?:function\*?|const|let) (\w+)',read('web/'+f)): names.setdefault(n,[]).append(f)
    c('no name is used twice on the page',len(names)>150 and not (l:={n:f for n,f in names.items() if len(f)>1}),l)
    c('  … and none that a theme has for something else, see web/themes/README.md',not (l:={n:names[n] for n in ('picture','say') if n in names}),l)
    # That sees the first name of a line. Node sees all of them once a page is one piece, as it is for a browser. One name too many, and nothing on the page works.
    for what in ('phone_in','pc') if shutil.which('node') else ():
        f=os.path.join(tempfile.mkdtemp(),'page.js'); open(f,'w',encoding='utf-8').write('\n'.join(read('web/'+n) for n in re.findall(r'web!\("([\w/-]+\.js)"\)',re.split(rf'fn {what}\(',read('src/pages.rs'))[1].split('\n}')[0]))); r=subprocess.run(['node','--check',f],capture_output=True,text=True); c(f'  … the page of {"the phone" if what=="phone_in" else "the window"} as one piece can be read',r.returncode==0,r.stderr[:400])
    # And a name that nobody brings would only be missed by whoever gets there first.
    if shutil.which('node'):
        parts=lambda what:['web/'+n for n in re.findall(r'web!\("([\w/-]+\.js)"\)',re.split(rf'fn {what}\(',read('src/pages.rs'))[1].split('\n}')[0])]; pages={'phone':parts('phone_in'),'window':parts('pc')}
        build=read('door/build.py'); of=lambda n:re.findall(r"'([\w-]+\.js)'",re.search(rf'(?m)^{n} = \((.*?)\)',build)[1]); pages['little page']=['web/qr.js','door/browser.js',*('web/core/'+f for f in of('CORE')),*('web/'+f for f in of('SHARED')),'door/door.js']
        # A theme brings code of its own, which stands inside the page and gets its words and pictures handed as "say" and "picture". What it does not use on the phone it may use in the window.
        for t in THEMES:
            if l:=[f for f in js if f.startswith(f'web/themes/{t}/')]: pages[f'theme "{t}"']=[*dict.fromkeys(pages['phone']+pages['window']),*l]
        r=json.loads(subprocess.run(['node','--expose-internals','tests/names.js',*sorted({f for l in pages.values() for f in l})],capture_output=True,text=True,cwd=ROOT).stdout)
        for n,l in pages.items():
            has=set().union(*(r[f]['has'] for f in l)); bad=sorted({(x,f) for f in l for x in r[f]['needs'] if x not in has and x not in BROWSER and not (x in ('picture','say') and '/themes/' in f)}); c(f'  … the {n} uses no name that nobody brings',len(l)>4 and not bad,bad)
    # what a way to the PC has to offer
    listed={x for l in re.findall(r'(?m)^   (?:  |Only at home:\s+|Only from afar: |\s{16})([a-z]\S.*?)(?:  .*)?$',head) for x in re.findall(r'(?:^|, )([a-z]+)(?=\(|$)',re.sub(r'\([^)]*\)','()',l))}; used={x for s in [*screens.values(),js['web/core/link.js']] for x in re.findall(r'\bway\.([a-z]+)\b',s)}; c('everything the page wants from a way stands on its list',used and used<=listed,used-listed); c('  … and nothing else does',listed<=used,listed-used)
    tell={x for x in re.findall(r'\btell\.([a-z]+)\(',bare(way))}|{'hint'}; got=re.search(r'way\.open\(\{([^}]*)\}\)',js['web/core/link.js'])[1]; c('  … the same for what a way tells',all(re.search(rf'\b{t}\b',got) and f'tell.{t}(' in head for t in tell),tell)
    # The core is for everybody who controls a PC: the page on the phone, the window on another PC, and the apps to come. So it may not know where it runs. What is different there
    # comes in through host, store, line (who carries the letters) and the camera, and what somebody sees through "view".
    core={f:s for f,s in js.items() if f.startswith('web/core/')}; c('the core is there',len(core)>7,list(core))
    for what,no in (('no core file touches the page',r"\bdocument\b|\$\$?\(|\binnerHTML\b|\btextContent\b|\bclassList\b|\bgetComputedStyle\b|\binner(?:Width|Height)\b"),
                    ('  … knows a browser or a kind of device',r"\bnavigator\b|\bwindow\.(?!Worker|OffscreenCanvas)|\blocation\b|\bhistory\b|\blocalStorage\b|\bindexedDB\b|\bcaches\b|\bhost\.(?!hidden|seen|moved|leaves|agent|home)\w+|(?<!more === )(?<!raw\()'(?:iPhone|iPad|Android|phone|tablet|pc|Windows)'"),
                    ('  … opens a line or a socket by itself',r'\bnew WebSocket\b|\bfetch\((?!:)|\bXMLHttpRequest\b'),
                    ('  … uses anything of the screens',r'\b(?:off|LAY|app|S)\.\w+|\bt\(')):
        bad={f:sorted({m[0] for m in re.finditer(no,x)}) for f,x in core.items() if re.search(no,x)}; c(what,not bad,bad)
    # and it is easy to read: one thing in each line
    long=[f'{f}:{n}' for f in core for n,l in enumerate(read(f).split('\n'),1) if len(l)>190 or len(re.findall(r';(?=\s*\S)',re.sub(r"//.*|/\*.*?\*/|'[^']*'|for \([^)]*\)",'',l)))>4]; c('  … and is easy to read',not long,long)
    # one file for the browser
    asks=r'\b(navigator|location|history|localStorage|sessionStorage|indexedDB|caches|screen\.orientation|window\.orientation)\b[.\[]'; found={f:sorted({m[0] for m in re.finditer(asks,s)}) for f,s in js.items() if f not in('web/host.js','web/store.js','web/pc.js','web/scan.js') and re.search(asks,s)}; c('only host.js and store.js ask the browser for anything special, and scan.js for the camera',not found,found)
    c('no screen knows an address or a key',not (l:=[f for f,s in screens.items() if re.search(r'http://(?!www\.w3\.org)|ws://|\bhmac\(|\bunmask\(',s) and f not in('web/crypto.js','web/clip.js')]),l)
    # themes keep to themselves
    ids=[t for t in THEMES]; first=[f for f,s in js.items() if '/themes/' not in f and re.search(r"['\"](%s)['\"]"%'|'.join(ids),s)]+[f for f in files('.rs') if '/mock/' not in f and re.search(r'"(%s)"'%'|'.join(ids),read(f).split('#[cfg(test)]')[0].replace('contains_key("plain")',''))]; c('no theme is known by name outside its folder',not first,first)
    for t in ids:
        if t==THEMES[0]: continue
        own=set(re.findall(r"[\"'` .#]((?:ov|px|p)(?:-[\w-]+)?)\b",' '.join(read(f) for f in files('.js') if f.startswith(f'web/themes/{t}/')))); css=re.sub(r'/\*.*?\*/','',' '.join(read(f) for f in files('.css') if f.startswith(f'web/themes/{t}/')),flags=re.S); css=re.sub(r'@keyframes [\w-]+\{(?:[^{}]*\{[^{}]*\})*\s*\}','',css); css=re.sub(r'@media[^{]*\{','',css)
        rules=[r.strip().lstrip('}').strip() for r in re.findall(r'([^{}]+)\{',css.replace('}','}\n'))]; bad=[r for r in rules if r and not r.startswith('@') and not re.match(rf'(html\.{t}|html\.least?|html\.less|::view-transition|:root)\b',r) and not any(re.match(rf'[.#]{re.escape(o)}\b',r) for o in own)]; c(f'{t}: every rule is its own',not bad,bad[:6])
    # Windows only where it belongs
    # (before.rs holds the old names of the program, two of them in the form Windows wants.)
    w=[f for f in files('.rs') if not f.startswith(('src/win/','src/mock/','src/before.rs','build.rs')) and re.search(r'(?<!os::)\bwindows::|\bwindows_core\b',read(f))]; c('nobody but win/ calls Windows',not w,w); s=[f for f in ('src/session.rs','src/asks.rs','src/link.rs') if re.search(r'TcpStream|std::net(?!::IpAddr\b)',read(f))]; c('a session knows no sockets',not s,s)
    # The compiler is named in four places, because the setup and GitHub's machines each fetch their own.
    v=[(f,x) for f in files('.yml','.iss') for x in re.findall(r'(?:RUST: |toolchain install |#define Rust \w*?"?|RustVer\w* ?=? ?[\'"])(\d+\.\d+\.\d+)',read(f))]; c('one version of the compiler everywhere',len({x for _,x in v})==1 and len({f for f,_ in v})>=3,v)
    c.end()
if __name__=='__main__': main()
