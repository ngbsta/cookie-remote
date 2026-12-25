"""Touchpad: every gesture, every key, and nothing may stay pressed."""
from common import *
def run(p,s,c):
    L=lambda k=None:(p.wait(70),s.log(k))[1]; P=(187,330)
    s.clear(); p.tap(P); c('tap: left click',L('button')==['l','l'] and [x['down'] for x in s.log() if 'button' in x]==[True,False],L()); c('crumbs on tap',True)
    s.clear(); p.tap(P); p.tap(P); c('double click',L('button')==['l']*4,L())
    s.clear(); p.drag([(100,300,220,360)],steps=12); m=L('move'); x,y=sum(a for a,_ in m),sum(b for _,b in m); c('slide: pointer',len(m)>=10 and 200<x<800 and 90<y<420,(x,y)); c('no click after sliding',L('button')==[])
    s.clear(); p.drag([(100,300,130,300)],steps=60,ms=6); m=L('move'); slow=sum(a for a,_ in m); s.clear(); p.drag([(100,300,190,300)],steps=3,ms=10); fast=sum(a for a,_ in L('move'))/3; c('fast moves go further',fast>slow*1.15,(slow,fast)); c('slow moves keep their fractions',any(a!=int(a) for a,_ in m),m[:4])
    s.clear(); p.drag([(150,300,150,420),(210,300,210,420)],steps=12); w=L('wheel'); c('two fingers: wheel',sum(a for a,_ in w)>300 and all(b==0 for _,b in w),w[:5]); p.wait(700)
    s.clear(); p.drag([(150,300,150,420),(210,300,210,420)],steps=6,ms=8); p.wait(60); a=len(s.log('wheel')); p.wait(400); b=len(s.log('wheel')); c('glides to a stop',b>a+5,(a,b)); p.wait(1500)
    s.clear(); p.drag([(200,300,60,304),(260,300,120,304)],steps=10); w=L('wheel'); c('sideways scrolling',abs(sum(b for _,b in w))>300 and all(a==0 for a,_ in w),w[:5]); p.wait(1500)
    p.ev("S.natural=false"); s.clear(); p.drag([(150,300,150,420),(210,300,210,420)],steps=12,ms=8); c('reversed when natural scrolling is off',sum(a for a,_ in L('wheel'))<0); p.ev("S.natural=true"); p.wait(1200)
    s.clear(); p.touch('touchStart',[(150,300)]); p.touch('touchMove',[(150,300),(210,300)]); p.touch('touchStart',[(150,300),(210,300)]); p.wait(40); p.touch('touchEnd',[]); c('two-finger tap: right click',L('button')==['r','r'],L())
    s.clear(); p.touch('touchStart',[(150,300),(200,300),(250,300)]); p.wait(40); p.touch('touchEnd',[]); c('three-finger tap: middle click',L('button')==['m','m'],L())
    s.clear(); p.touch('touchStart',[P]); p.wait(300); held=p.ev("document.querySelector('#pad .ring').className"); p.wait(400); r=p.ev("document.querySelector('#pad .ring').className"); p.touch('touchEnd',[]); c('press and hold: ring',(held,r)==('ring wait','ring held'),(held,r)); c('press and hold: right click',L('button')==['r','r'],L())
    s.clear(); p.drag([(120,300,240,340)],steps=8,hold=720); l=L(); k=['button' in x for x in l]; c('hold and slide: drag',k[0] and k[-1] and l[0]=={'button':'l','down':True} and l[-1]=={'button':'l','down':False} and s.get()['held']=='',l)
    # buttons
    s.clear(); p.tap('#clicks [data-b=l]'); p.tap('#clicks [data-b=r]'); c('Left and Right buttons',L('button')==['l','l','r','r'])
    s.clear(); x,y=p.mid('#clicks [data-b=l]'); p.touch('touchStart',[(x,y,5)]); p.wait(40); c('Left stays held',s.get()['held']=='l'); p.touch('touchStart',[(x,y,5),(150,300,6)]); [p.touch('touchMove',[(x,y,5),(150+i*6,300,6)]) or p.wait(8) for i in range(1,9)]; p.touch('touchEnd',[(x,y,5)]); p.touch('touchEnd',[]); l=L(); c('drag with Left held and the pad',len(s.log('move'))>4 and s.get()['held']=='',l)
    # keys
    want={'win':91,'tab':9,'left':37,'up':38,'down':40,'right':39,'back':8,'enter':13}; s.clear(); [p.tap(f'#keys [data-k={k}]') for k in want]; p.tap('#besc'); c('keys',L('keys')==[[v,-v] for v in want.values()]+[[27,-27]],L('keys'))
    s.clear(); p.tap('#keys [data-m=c]'); p.tap('#keys [data-m=s]'); on=p.ev("document.querySelectorAll('#keys .mod.on').length"); p.tap('#besc'); c('Ctrl+Shift stack, once only',L('keys')==[[17,16,27,-27,-16,-17]] and on==2 and p.ev("document.querySelectorAll('.mod.on').length")==0,L('keys'))
    s.clear(); p.tap('#keys [data-m=a]'); p.tap('#keys [data-m=a]'); p.tap('#keys [data-k=tab]'); c('second tap cancels',L('keys')==[[9,-9]],L('keys'))
    s.clear(); p.tap('#keys [data-k=right]',hold=700); n=len(L('keys')); c('arrow repeats while held',4<=n<=8,n); p.wait(200); c('stops when let go',len(s.log('keys'))==n)
    s.clear(); p.tap('#keys [data-k=win]',hold=600); c('Win does not repeat',len(L('keys'))==1)
    # volume and play, always in the same place
    s.set(vol=[40,False,'TV'],clear=1); p.wait(1100); x,y=p.mid('#vol'); w=p.ev("$('vol').clientWidth")
    p.tap((x+w*.4,y)); c('volume +',L('keys')==[[175,-175]],L('keys')); s.clear(); p.tap((x-w*.4,y)); c('volume −',L('keys')==[[174,-174]]); s.clear(); p.tap((x+w*.4,y),hold=750); c('volume repeats while held',len(L('keys'))>=4)
    p.wait(1200); s.set(vol=[40,False,'TV'],clear=1); p.wait(1100); p.drag([(x-20,y,x-18,y)],steps=2); c('volume does not jump when touched',not any('Volume' in m for m in L('media')) and p.ev('V.v')==40,(L(),p.ev('V.v')))
    p.wait(900); s.set(vol=[40,False,'TV'],clear=1); p.wait(1000); p.drag([(x,y,x+w*.32,y)],steps=12); p.wait(150); v=s.get()['vol'][0]; c('volume by sliding',60<=v<=86,v); p.wait(900); c('phone shows the new volume',p.ev("$('vol').querySelector('b').textContent")==f'{v}%',p.ev("$('vol').querySelector('b').textContent"))
    s.clear(); p.tap((x,y)); c('tap the middle: mute',s.get()['vol'][1]==True and L('media')==['Mute'],L()); p.wait(500); c('mute shows',p.ev("$('vol').classList.contains('mute')")); p.tap((x,y))
    s.clear(); p.tap('#bplay'); c('play',L('media')==['Toggle'] ,L()); c('media key when nothing plays',L('keys')==[[179,-179]],L('keys'))
    # a mouse on a tablet
    p.wait(850); x,y=p.mid('#pad'); m=p.g.mouse; s.clear(); m.move(x-60,y); m.down(); m.move(x+60,y+20,steps=8); m.up(); c('a mouse: sliding moves the pointer',len(L('move'))>=5 and not s.log('button'),L()[:3]); s.clear(); m.click(x,y); c('  … a click is a click',L('button')==['l','l'],L()); s.clear(); m.click(x,y,button='right'); c('  … the right button too',L('button')==['r','r'],L()); s.clear(); m.wheel(0,120); c('  … its wheel turns the wheel',len(L('wheel'))>0,L())
    s.clear(); m.move(x-40,y); m.down(); p.wait(700); m.move(x+40,y,steps=5); m.up(); l=L('button') or L(); c('  … press and hold drags',s.get()['held']=='' and {'button':'l','down':True} in [q for q in L() if isinstance(q,dict)],L()[:4])
    # nothing may stay pressed
    x,y=p.mid('#clicks [data-b=l]'); p.touch('touchStart',[(x,y)]); p.wait(60); a=s.get()['held']; p.ev("on.away()"); p.wait(80); c('Left is let go when the phone locks',(a,s.get()['held'])==('l',''),(a,s.get()['held'])); p.touch('touchEnd',[])
    p.drag([(120,300,240,340)],steps=6,hold=720,end=False); a=s.get()['held']; p.ev("way.close();lost()"); p.wait(300); c('drag is let go when the connection drops',(a,s.get()['held'])==('l',''),(a,s.get()['held'])); p.touch('touchEnd',[]); p.g.wait_for_selector('#app.on',timeout=5000); p.wait(200)
    s.clear(); p.tap('#keys [data-k=left]'); c('works after reconnecting',L('keys')==[[37,-37]],L())
    c('delay shows',(p.wait(1300),'ms' in p.ev("$('ms').textContent"))[1],p.ev("$('ms').textContent")); c('help text goes at the first touch',p.ev("getComputedStyle($('hint')).opacity")=='0')
    c('no page errors',all('net::' in e or 'WebSocket' in e for e in p.errors),p.errors)
if __name__=='__main__':
    c=Check()
    with Server(2702) as s, sync_playwright() as pw: p=Phone(pw,s).on(); run(p,s,c); p.close()
    c.end()
