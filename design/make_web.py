"""Writes web/icons.svg: every icon and every state of the cookie as <symbol>s that both pages share."""
import re, os
from mark import *
from icons import I
HERE=os.path.dirname(os.path.abspath(__file__))
def sym(id_,svg):
    vb=re.search(r'viewBox="([^"]+)"',svg)[1]; body=re.sub(r'^<svg[^>]*>|</svg>$','',svg)
    return f'<symbol id="{id_}" viewBox="{vb}">{body}</symbol>'
# Held until it is gone: whole, bitten, bitten again, once more, and only crumbs are left.
PLATE=dict(MID,chips=(('A',-38,-50,19,-4),('F',-66,6,15,-14),('C',-12,-2,21,4),('B',42,28,18,-4),('E',-32,52,17,-24),('D',22,72,13,14),('G',44,-42,14,30)),band=(11.5,6.8),edge=5,thick=13,tol=.2)
LEFT=(('F',-34,-30,13,50),('G',26,-12,8,0),('D',-6,24,10,40),('B',44,34,6,20),('F',-52,30,6.5,10),('G',10,58,5,60),('D',58,-40,4.5,0),('B',-14,-62,4.5,30))
out=[sym('ck',cookie('k',**MID)),                                        # about 30 pixels
     sym('ckb',cookie('b',**ROLL)),                                      # rolls along a bar: looks right from every side
     sym('ckl',cookie('l',**dict(FULL,tol=.16))),                        # large
     sym('ckx',cookie('x',**dict(FULL,tol=.16,bites=(B1,B2,B3),crumbs=(('F',62,-50,7,50),('D',84,-20,4.4,40),('G',50,88,5,0),('B',88,58,3.6,20),('G',22,100,3.4,0))))),      # no connection: there is not much left of it
     sym('ckm',cookie('m',**dict(MID,bites=(B1,B2,B3))))]
for i,b in enumerate(((),(B1,),(B1,B2),(B1,B2,B3))): out.append(sym(f'ch{i}',cookie(f'h{i}',**dict(PLATE,bites=b))))
out.append(sym('ch4',crumbs_only('h4',LEFT)))
for n,b in I.items(): out.append(f'<symbol id="i-{n}" viewBox="0 0 24 24">{b}</symbol>')
s='<svg style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true">'+''.join(out)+'</svg>'
s=re.sub(r'(\d)\.(\d)00\b',r'\1.\2',s)
open(os.path.join(HERE,'..','web','icons.svg'),'w').write(s); print(len(s))
if __name__=='__main__':
    import zlib; print('gz',len(zlib.compress(s.encode(),9)))
    h=f'<body style="margin:0;background:#0b1230;color:#e9eef9;font:14px sans-serif">{s}<div style="display:flex;gap:18px;padding:16px;flex-wrap:wrap;width:1000px;align-items:center">'+''.join(f'<svg width="{z}" height="{z}"><use href="#{k}"/></svg>' for k,z in [('ckl',226),('ckx',226),('ckl',116),('ckm',32),('ck',32),('ckb',28),('ckb',90)]+[(f'ch{i}',130) for i in range(5)]+[(f'ch{i}',54) for i in range(5)]+[(f'ch{i}',26) for i in range(4)])+'</div><div style="display:flex;gap:16px;padding:16px;flex-wrap:wrap;width:1000px">'+''.join(f'<svg width="26" height="26"><use href="#i-{k}"/></svg>' for k in I)+'</div>'
    open('/tmp/spr.html','w').write(h)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport={'width':1040,'height':640},device_scale_factor=1.5); g.goto('file:///tmp/spr.html'); g.screenshot(path='/tmp/spr.png'); b.close()
