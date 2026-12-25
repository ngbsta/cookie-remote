"""Contrast: every word on every screen against what is really painted behind it, in the themes with pictures.
python3 test_contrast.py [oven] [pixel] [mini] [de]: a word needs 4.5 to 1, a large one 3 to 1"""
import io, sys
from common import *
from test_layout import states, side, SIZES, LANGS, KBD, STILL
from PIL import Image
import numpy as np
WORDS="""(()=>{const out=[],W=innerWidth,H=Math.min(innerHeight,visualViewport.height),app=document.getElementById('app')||document.getElementById('pc'),open=app.classList.contains('sheet');
const w=document.createTreeWalker(app,NodeFilter.SHOW_TEXT);
while(w.nextNode()){const n=w.currentNode,e=n.parentElement;if(!n.data.trim()||e.closest('#hapt,#plane,style,script,#langs'))continue;if(open&&!e.closest('#sheet,#toast'))continue;
let o=1,off=false;for(let x=e;x&&x.nodeType===1;x=x.parentElement){const c=getComputedStyle(x);if(c.display==='none'){o=0;break}o*=+c.opacity;if(x.disabled||x.getAttribute('aria-disabled')==='true')off=true}
const c=getComputedStyle(e);if(o<.06||c.visibility==='hidden'||c.fontSize==='0px')continue;const m=(e.ownerSVGElement?c.fill:c.color).match(/[\\d.]+/g).map(Number);
const g=document.createRange();g.selectNodeContents(n);for(const q of g.getClientRects()){const b=[Math.max(0,q.left),Math.max(0,q.top),Math.min(W,q.right),Math.min(H,q.bottom)];if(b[2]-b[0]<3||b[3]-b[1]<3)continue;
const t=document.elementFromPoint((b[0]+b[2])/2,(b[1]+b[3])/2);if(t&&t!==e&&!e.contains(t)&&!t.contains(e)&&!(t.closest('button')&&t.closest('button')===e.closest('button')))continue;
const deck=e.closest('#deck'),dim=!!(deck&&!app.classList.contains('on'));out.push({s:n.data.trim().slice(0,30),i:(e.id||(e.ownerSVGElement?e.tagName:e.className)||e.tagName)+'',b,c:m.slice(0,3),a:(m[3]===undefined?1:m[3])*o,z:parseFloat(c.fontSize),w:+c.fontWeight,off:off||dim})}}
return out})()"""
HIDE="(()=>{let e=document.getElementById('nowords');if(!e){e=document.createElement('style');e.id='nowords';e.textContent='*,*::before,*::after{-webkit-text-fill-color:transparent!important;text-shadow:none!important;caret-color:transparent!important}svg text{fill:transparent!important}input::placeholder{color:transparent!important;-webkit-text-fill-color:transparent!important}';document.head.appendChild(e)}e.disabled=%s})()"
def light(c): c=np.asarray(c,float)/255; c=np.where(c<=.03928,c/12.92,((c+.055)/1.055)**2.4); return c@np.array([.2126,.7152,.0722])
def measure(p,scale):
    """[(ratio, word)] with the usual background and with the worst tenth of it. What counts is painted where the letters are, not beside them: a note that hangs askew ends inside of its box."""
    shot=lambda: np.asarray(Image.open(io.BytesIO(p.g.screenshot())).convert('RGB'))
    l=p.ev(WORDS); seen=shot(); p.ev(HIDE%'false'); im=shot(); p.ev(HIDE%'true'); ink=np.abs(seen.astype(np.int16)-im).sum(2)>48; r=[]
    for x in l:
        if x['off']: continue
        a,b,c,d=[int(round(v*scale)) for v in x['b']]; q=im[b:d,a:c].reshape(-1,3); at=ink[b:d,a:c].reshape(-1)
        if not len(q): continue
        if at.mean()>.02: q=q[at]      # a word nobody can see leaves no letters; then the whole box says so
        def ratio(bg): f=np.array(x['c'])*x['a']+bg*(1-x['a']); A,B=light(f),light(bg); return (max(A,B)+.05)/(min(A,B)+.05)
        L=light(q); o=np.argsort(L); mid=q[o[len(o)//2]]; ends=[q[o[int(len(o)*.08)]],q[o[int(len(o)*.92)]]]
        r.append((ratio(mid),min(ratio(e) for e in ends),x))
    return r
def need(x): return 3 if x['z']>=24 or (x['z']>=18.6 and x['w']>=700) else 4.5
def main():
    a=sys.argv[1:]; skins=[x for x in a if x in THEMES] or THEMES[1:]; langs=[x for x in a if x in LANGS] or ['de']; only=[x for x in a if x not in skins and x not in LANGS]; sizes=[z for z in SIZES if not only and z[0]=='13 mini' or any(o in z[0] for o in only)]; c=Check(); seen={}
    env={'COOKIMOTE_DESK':'/tmp/desk.bgra'} if os.path.exists('/tmp/desk.bgra') else {}
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-proxy-server','--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessChecks'])
        for skin in skins:
            with Server(2757,env=env) as s:
                s.wear(skin); s.set(vol=[45,False,'Speakers (Realtek High Definition Audio)'])
                for z in sizes:
                    for wide in (False,True):
                        for lang in langs:
                            W,H=side(z,wide); s.set(now=None); p=Phone(pw,s,size=dict(width=W,height=H),safe=dict(top=0,left=z[5],bottom=21 if z[4] else 0,right=z[5]) if wide else dict(top=z[3],left=0,bottom=z[4],right=0),lang=lang,scale=2,browser=b).on(); p.ev(STILL)
                            for name,js,now,ms in states((209 if W<700 else 219) if wide else (253 if H<700 else 336)):
                                if now is not None: s.set(now=None if now=='empty' else now)
                                p.ev(f"void(()=>{{{js}}})()"); p.wait(120+ms)
                                if name.startswith('screen') or name=='typing on screen': continue      # words on the picture of the PC have a sign of their own
                                for r,worst,x in measure(p,2):
                                    c.ok+=1
                                    if r<need(x) or worst<need(x)*.72:
                                        k=(skin,x['i'],x['s']); o=seen.get(k)
                                        if not o or r<o[0]: seen[k]=(r,worst,x,f"{z[0]}{' sideways' if wide else ''}, {name}")
                            p.c.close()
        b.close()
    for k,(r,w,x,at) in sorted(seen.items(),key=lambda i:i[1][0]): c.bad+=1; print(f"FAIL {k[0]:6}{r:5.2f} (worst {w:4.2f})  {x['z']:.1f}px/{x['w']}  {k[1][:26]:26} \"{k[2]}\"   {at}")
    c.end()
if __name__=='__main__': main()
