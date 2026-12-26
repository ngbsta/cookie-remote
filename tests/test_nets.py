"""Whether a network is one's own. Never asked at the first start, on an update, or for another way into the same network; asked once on a new one, and nobody gets in before."""
from common import *
from client import Ws
# The phones come to 127.0.0.2, which is the network in question. 127.0.0.1 is the machine itself: its window, and what the test asks.
c=Check(); HOME,CAFE,HOTEL='aabbccddee01','aabbccddee02','aabbccddee03'
def at(s,*cards): s.set(nets=[[ip,card] for ip,card in zip(('127.0.0.2','192.168.7.9'),cards)])
def knock(s):
    """What a phone with a good key hears first."""
    try: w=Ws('127.0.0.2',s.port,auth=False); r=w.json(); w.close(); return r['t']+' '+r.get('why','')
    except (EOFError,OSError): return 'nothing'
net=lambda s,v: s.until(lambda st: st['net']==v,4)
known=lambda s: {n['id']:n['ok'] for n in json.load(open(s.home+'/settings.json')).get('networks') or []}
with Server(2790) as s, sync_playwright() as pw:
    n=lambda: sum(e['n'] for e in s.state['log'] if e['id']=='net-new')
    at(s,HOME); c('the first start of all: no question',net(s,'ok') and knock(s)=='hi ',(s.state['net'],knock(s))); time.sleep(.4); c('  … and it is remembered as one\'s own',known(s)=={HOME:True},known(s))
    p=Phone(pw,s,url=f'http://127.0.0.2:{s.port}/#k={s.key}').on(); at(s,HOME,HOME); time.sleep(.3); c('cable and Wi-Fi at once: the same network, no question',net(s,'ok') and knock(s)=='hi ')
    at(s,''); c('right after waking up the router is still silent: nobody gets in, and nobody is asked',knock(s)=='nothing' and s.state['net']=='ok',(knock(s),s.state['net'])); at(s,HOME); c('  … as soon as it answers everything is as before',knock(s)=='hi ')
    # the café
    at(s,CAFE); c('another network: the window asks',net(s,'ask')); c('  … and nobody gets in, with a good key or without',[knock(s) for _ in range(3)]==['no ask']*3); c('  … it is told once',n()==1,n())
    p.g.reload(); c('the phone says what to do',p.until("app.className.includes('off') && $('lostt').textContent.replace(/\u00a0/g,' ')==='Approve this network on the PC'"),p.ev("[app.className,$('lostt').textContent]"))
    w=pw.chromium.launch(args=['--no-proxy-server']).new_page(viewport=dict(width=720,height=585)); w.goto(s.base+'/pc?t='+s.info['pc']); w.wait_for_timeout(500); c('the window shows the question, and no code',w.inner_text('#head')=='Do you trust this network?' and w.locator('#yes').is_visible() and w.locator('#no').is_visible() and not w.evaluate("getComputedStyle($('qr')).visibility==='visible'"),w.inner_text('#say'))
    w.click('#no'); c('no: phones are kept out',net(s,'no') and knock(s)=='nothing',(s.state['net'],knock(s))); w.wait_for_timeout(300); c('  … the window says so, and how to change it',w.inner_text('#alertt')=='New phones on this network have to be allowed here first.' and w.inner_text('#alertb')=='Trust it',w.inner_text('#alert')); time.sleep(.3); c('  … it is remembered',known(s)=={HOME:True,CAFE:False},known(s))
    at(s,HOME); c('back home: no question',net(s,'ok') and knock(s)=='hi '); at(s,CAFE); c('in the café again: no question either, it is still no',net(s,'no') and knock(s)=='nothing')
    w.wait_for_timeout(300); w.click('#alertb'); c('yes after all: phones get in',net(s,'ok') and knock(s)=='hi '); c('  … the one that was waiting by itself',p.until("live && app.className.includes('on')",12000),p.ev('app.className'))
    at(s,HOTEL); net(s,'ask'); p.g.reload(); p.until("$('lostt').textContent.replace(/\u00a0/g,' ')==='Approve this network on the PC'"); w.wait_for_timeout(300); w.click('#yes'); c('yes at once: the phone that waits is in within three seconds',p.until("live && app.className.includes('on')",3500))
    # started again
    time.sleep(.4); s.p.kill(); s.p.wait(); t=Server(2790,home=s.home); at(t,CAFE); c('all of it holds after a restart',net(t,'ok') and knock(t)=='hi ' and known(t)=={HOME:True,CAFE:True,HOTEL:True},(t.state['net'],known(t)))
    # settings of an older version know nothing of networks
    t.p.kill(); t.p.wait(); f=t.home+'/settings.json'; j=json.load(open(f)); j.pop('networks'); json.dump(j,open(f,'w')); t=Server(2790,home=t.home); at(t,HOTEL); c('an update: the network it happens on is one\'s own',net(t,'ok') and knock(t)=='hi '); at(t,CAFE); c('  … and the next one is asked about',net(t,'ask') and knock(t)=='no ask')
    c('no page errors',not p.errors or all('WebSocket' in e or 'net::ERR' in e for e in p.errors),p.errors[:3]); t.p.kill(); t.p.wait()
c.end()
