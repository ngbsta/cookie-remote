"""A browser on another machine, somewhere else on the internet, opens the link."""
import sys, time
from playwright.sync_api import sync_playwright
u = open(sys.argv[1]).read().strip()
with sync_playwright() as pw:
    b = getattr(pw, sys.argv[2]).launch(); c = b.new_context(viewport=dict(width=390, height=844), has_touch=True, is_mobile=sys.argv[2] == 'chromium', user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.2 Mobile/15E148 Safari/604.1'); p = c.new_page()
    p.on('console', lambda m: print('   console', m.type, m.text[:300], flush=True)); p.on('pageerror', lambda e: print('   error', str(e)[:300], flush=True))
    t = time.time(); p.goto(u); ok = False
    while time.time() - t < 90 and not ok:
        p.wait_for_timeout(500)
        try: ok = p.evaluate("!!document.querySelector('#app.on')")
        except Exception as e: print('   ', str(e)[:100])
    print(sys.argv[2], 'CONNECTED' if ok else 'NOT CONNECTED', round(time.time() - t, 1), 's', repr(p.inner_text('body')[:400]), flush=True); p.screenshot(path=f'real-{sys.argv[2]}.png')
    if ok:
        p.wait_for_timeout(3000); print('road', p.evaluate('info.road'), 'ms', p.evaluate("$('ms').textContent"), flush=True)
        for k in range(4):      # cut off and back
            c.set_offline(True); p.wait_for_timeout(8000); print('   offline:', p.evaluate("[app.className, $('stt').textContent].join(' | ')"), flush=True); c.set_offline(False); t = time.time(); ok = False
            while time.time() - t < 60 and not ok: p.wait_for_timeout(200); ok = p.evaluate("live && !!document.querySelector('#app.on')")
            print('   back again', ok, round(time.time() - t, 1), 's', flush=True); p.wait_for_timeout(2000)
    b.close()
