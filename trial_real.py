"""The new little page at a trial address, with a real Windows and the service as it is online: trial_real.py <Cookimote.exe> <pictures>. The files of the page come from this machine, but for the browser and for the service it is https://ngbsta.github.io/cookimote-trial/."""
import os, sys, subprocess, time, json, re, mimetypes
sys.path.insert(0, os.path.join(os.getcwd(), 'tests', 'windows'))
from remote import *
from playwright.sync_api import sync_playwright
subprocess.run([sys.executable, 'door/build.py', 'trial'], check=True); AT = 'https://ngbsta.github.io/cookimote-trial/'; IN = "!!document.getElementById('app') && app.classList.contains('on') && typeof live !== 'undefined' && live"
def serve(r):
    n = r.request.url.split('?')[0][len(AT):].split('#')[0] or 'index.html'; f = os.path.join('trial', n)
    if os.path.isfile(f): r.fulfill(status=200, content_type={'.js': 'text/javascript', '.html': 'text/html; charset=utf-8', '.webmanifest': 'application/manifest+json'}.get(os.path.splitext(n)[1]) or mimetypes.guess_type(n)[0], body=open(f, 'rb').read())
    else: r.fulfill(status=404, body='')
def title(q): return q.ev("document.getElementById('lostt').textContent.replace(/\\u00a0/g, ' ')")
def shows(q, t, sec=25): return until(lambda: q.g.wait_for_timeout(60) or title(q) == t, sec)
def digits(): return until(lambda: next((re.sub(r'\D', '', t[1]) for t in things() if re.fullmatch(r'\d{3}\s\d{3}', t[1].strip())), None), 15)
p, settings = start()
try:
    check('the window is there, and the line stands', until(code, 40), text()[:300])
    with sync_playwright() as pw:
        q = Phone(pw); q.c.route(AT + '**', serve); said = []; q.g.on('websocket', lambda w: (said.append(w.url), w.on('framereceived', lambda d: said.append(str(d)[:80])))); q.g.goto(AT); check('the trial address knows no PC: a place for the digits', shows(q, 'New connection') and q.g.is_visible('#code'), q.text()[:300]); q.g.screenshot(path=os.path.join(out, 'phone-1-new.png'))
        press('Use a code'); d = digits(); shot('1-code'); check('the window shows six digits', d, text()[:400]); q.g.fill('#code', ''); q.g.locator('#code').press_sequentially(d or '000000'); n = q.until("(document.querySelector('#lostn b') || {}).textContent", 25); shot('2-asks'); q.g.screenshot(path=os.path.join(out, 'phone-2-number.png'))
        check('the service lets this address in, the digits find the PC, and the window asks (no home here)', n and until(lambda: n in text(), 10), (n, q.text()[:300], said[-6:])); press('Allow'); check('in', q.until(IN, 40), q.text()[:300]); q.g.wait_for_timeout(1500); q.ev('closeSheet()'); check('  … still at the trial address', q.g.url.startswith(AT), q.g.url); check('  … with a link for an icon', q.until("location.hash.startsWith('#m=')", 20)); link = q.g.url
        k = Phone(pw); k.c.route(AT + '**', serve); k.c.add_init_script("Object.defineProperty(navigator, 'standalone', { get: () => true })"); k.g.goto(link); check('the icon is in', k.until(IN, 40), k.text()[:300]); k.g.wait_for_timeout(1500); k.ev('closeSheet()'); k.g.wait_for_timeout(500); mine = k.ev('info.me')
        # wrong digits
        press('Add a device'); press('Use a code'); d = digits(); shot('3-second'); bad_ = d[:2] + ('0000' if d[2:] != '0000' else '1111'); w = Phone(pw); w.c.route(AT + '**', serve); w.g.goto(AT); shows(w, 'New connection'); w.g.locator('#code').press_sequentially(bad_); check('with a device connected there are digits too; wrong ones: it says so', w.until("document.getElementById('codee').textContent.startsWith('The code is wrong')", 20), w.text()[:300]); e = until(lambda: (lambda x: x if x != d else None)(digits()), 10); check('  … and the window shows others', e, (d, e)); w.b.close()
        # off the list, and back
        k.ev("ask({ t: 'remove', id: info.me.id })"); check('taken off the list: both say so', shows(k, 'Pairing removed') and shows(q, 'Pairing removed'), (k.text()[:200], q.text()[:200])); k.g.screenshot(path=os.path.join(out, 'phone-3-removed.png')); k.g.click('#losto [data-do=beg]'); n = k.until("(document.querySelector('#lostn b') || {}).textContent", 25); ok = until(lambda: n and n in text(), 10); shot('4-back'); check('it asks for access: the window says who, with the same number', ok and mine['name'] in text(), (n, text()[:500])); k.g.screenshot(path=os.path.join(out, 'phone-4-asks.png')); press('Allow'); check('  … yes: it is in, under its old name', k.until(IN, 40) and k.ev('info.me.name') == mine['name'], k.text()[:300])
        q.g.click('#losto [data-do=beg]'); n = q.until("(document.querySelector('#lostn b') || {}).textContent", 25); until(lambda: n and n in text(), 10); press("Don't let in" if "Don't let in" in text() else 'Deny'); check('the other one asks: no', shows(q, 'Access request denied'), q.text()[:300]); q.g.screenshot(path=os.path.join(out, 'phone-5-denied.png'))
        check('no page errors', not q.errors and not k.errors, (q.errors[:3], k.errors[:3])); q.b.close(); k.b.close()
finally:
    p.kill(); f = os.path.join(os.path.dirname(settings), 'cookimote.log'); print('--- the log'); print(open(f, encoding='utf-8').read()[-5000:] if os.path.exists(f) else 'there is none', flush=True)
import remote; print(f'{remote.bad} failed'); sys.exit(1 if remote.bad else 0)
