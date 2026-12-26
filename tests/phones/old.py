"""The oldest browsers that are supported, and one that is too old for it: old.py webkit|chromium works|aged PICTURES. serve.py runs next to it."""
import json, os, sys, urllib.parse, urllib.request
from playwright.sync_api import sync_playwright
engine, expect, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True); ask = lambda p: urllib.request.urlopen('http://127.0.0.1:2701' + p, timeout=9).read().decode(); bad = []
def check(n, ok, i=''): print('ok   ' if ok else 'FAIL ', n, '' if ok else i, flush=True); bad.append(n) if not ok else None
UA = dict(webkit='Mozilla/5.0 (iPhone; CPU iPhone OS 15_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.4 Mobile/15E148 Safari/604.1', chromium='Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Mobile Safari/537.36')[engine]
with sync_playwright() as p:
    b = getattr(p, engine).launch(); print(engine, b.version)
    for n, w, h in [('phone', 375, 667), ('sideways', 667, 375), ('tablet', 810, 1080)]:
        c = b.new_context(viewport=dict(width=w, height=h), device_scale_factor=2, has_touch=True, is_mobile=True, user_agent=UA, locale='en-GB'); g = c.new_page(); errors = []; g.on('pageerror', lambda e: errors.append(str(e))); g.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        g.goto(ask('/link')); g.wait_for_timeout(2500); g.screenshot(path=f'{out}/{engine}-{expect}-{n}.png')
        if expect == 'aged': check(f'{n}: says that the browser is too old', g.evaluate("!!document.getElementById('aged') && document.getElementById('aged').textContent.length > 30"), g.evaluate('document.body.innerText.slice(0, 200)')); continue
        g.evaluate("store.set('add', 1)"); check(f'{n}: connected', g.evaluate("document.getElementById('app').classList.contains('on')"), errors); g.evaluate('closeSheet()'); g.wait_for_timeout(500); g.evaluate('closeSheet()'); g.wait_for_timeout(500)
        def fits(name):
            out_ = g.evaluate("[...document.querySelectorAll('button,h1,p,input')].filter(e => { const r = e.getBoundingClientRect(); let o = 1; for (let x = e; x && x.nodeType == 1; x = x.parentNode) { const c = getComputedStyle(x); if (c.visibility == 'hidden' || c.opacity == 0) o = 0; } return o && r.width && !e.closest('.scroll,#sheetb,#p-list,#strip') && (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1); }).map(e => e.id || e.textContent).join(', ')"); check(f'{n} {name}: nothing sticks out', not out_, out_)
        for s in ('milk', 'oven', 'pixel', 'plain'):
            g.evaluate("s => { ask({ t: 'skin', v: s }); dress(s); }", s); g.wait_for_timeout(1800)
            for v in ('pad', 'play', 'more', 'scr'):
                g.evaluate('v => go(v)', v); g.wait_for_timeout(900 if v != 'scr' else 1800); g.screenshot(path=f'{out}/{engine}-{n}-{s}-{v}.png')
                fits(f'{s} {v}')
            g.evaluate("closeSheet(); go('pad')"); g.wait_for_timeout(300)
        # the last of them brings a layout of its own: its pages, one behind the other, and four keys that never move
        keys = lambda: g.evaluate("['p-key', 'bkb', 'vol', 'bplay'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round).join(); }).join(' ')"); at = keys()
        for way in (['cuts', 'all'], ['cuts', 'send'], ['cuts', 'clip'], ['power', 'dial'], ['settings', 'hands'], ['settings', 'rest']):
            g.evaluate("document.getElementById('p-key').click()"); g.wait_for_timeout(350)
            for k in way: g.evaluate("k => document.querySelector(`#sheetb [data-go=${k}]`).click()", k); g.wait_for_timeout(450)
            g.screenshot(path=f'{out}/{engine}-{n}-plain-{way[1]}.png'); fits(f'plain, {way[1]}'); check(f'{n} plain, {way[1]}: it is there, with a way back, above the four keys, which are where they were', g.evaluate("(r => r.height > 90 && r.width > 200 && !!document.querySelector('#sheetb .bk'))(document.getElementById('sheet').getBoundingClientRect())") and keys() == at, (keys(), at)); g.evaluate("document.getElementById('p-key').click()"); g.wait_for_timeout(350)
        ask('/set?j=' + urllib.parse.quote('{"clear":1,"text":""}')); x, y = g.evaluate("(() => { const r = $('pad').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()"); g.touchscreen.tap(x, y); g.wait_for_timeout(500); check(f'{n}: a tap is a click', json.loads(ask('/get'))['log'])
        g.evaluate('openType()'); g.wait_for_timeout(300); g.keyboard.type('Gr\u00fc\u00dfe 123'); g.wait_for_timeout(500); check(f'{n}: typing', json.loads(ask('/get'))['text'] == 'Gr\u00fc\u00dfe 123', json.loads(ask('/get'))['text']); g.evaluate('closeType()')
        errors = [e for e in errors if 'load resource' not in e and 'interactive-widget' not in e]; check(f'{n}: no errors', not errors, errors[:5]); c.close()
    b.close()
print(f'{len(bad)} failed'); sys.exit(1 if bad else 0)
