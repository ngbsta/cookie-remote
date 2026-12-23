"""Writes web/icons.svg: every icon and every state of the cookie as <symbol>s that both pages share."""
import re, os
from mark import *
from icons import I
HERE=os.path.dirname(os.path.abspath(__file__))
import mark
def lean(svg):   # one decimal is plenty at these sizes
    return svg
def sym(id_,svg):
    vb=re.search(r'viewBox="([^"]+)"',svg)[1]; body=re.sub(r'^<svg[^>]*>|</svg>$','',svg)
    return f'<symbol id="{id_}" viewBox="{vb}">{body}</symbol>'
B0=(-47,40,23,3)
LOST=dict(bite=B0,cuts=((22,58,25,3),(92,50,24,3)))
MIDC=((-62,28,15,3),(52,22,14.5,5),(4,66,15,8),(-34,-58,14,12))
whole=dict(detail=1,rim=7,ptr=(-10,0,78,-6),chunks=MIDC+((58,-36,11,9),))
steps=[dict(whole,bite=None),dict(whole,bite=B0),dict(whole,bite=B0,cuts=((28,56,25,3),)),dict(whole,bite=B0,cuts=((28,56,25,3),(96,56,25,3))),dict(whole,bite=B0,cuts=((20,96,30,4),(100,86,28,4)))]
out=[]
out.append(sym('ck',cookie('ck',**MID)))
out.append(sym('ckl',cookie('cl',**FULL)))
out.append(sym('ckx',cookie('cx',**{**FULL,**LOST})))
out.append(sym('ckm',cookie('cm',**{**MID,**LOST})))
for i,s in enumerate(steps): out.append(sym(f'ch{i}',cookie(f'h{i}',**s)))
for n,b in I.items(): out.append(f'<symbol id="i-{n}" viewBox="0 0 24 24">{b}</symbol>')
s='<svg style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true">'+''.join(out)+'</svg>'
s=re.sub(r'(\d)\.(\d)00\b',r'\1.\2',s)
open(os.path.join(HERE,'..','web','icons.svg'),'w').write(s); print(len(s))
if __name__=='__main__':
    import zlib; print('gz',len(zlib.compress(s.encode(),9)))
    h=f'<body style="margin:0;background:#0b1230;color:#e9eef9;font:14px sans-serif">{s}<div style="display:flex;gap:18px;padding:16px;flex-wrap:wrap;width:1000px">'+''.join(f'<svg width="{z}" height="{z}"><use href="#{k}"/></svg>' for k,z in [('ckl',150),('ckx',150),('ckm',34),('ck',34)]+[(f'ch{i}',84) for i in range(5)])+'</div><div style="display:flex;gap:16px;padding:16px;flex-wrap:wrap;width:1000px">'+''.join(f'<svg width="26" height="26"><use href="#i-{k}"/></svg>' for k in I)+'</div>'
    open('/tmp/spr.html','w').write(h)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport={'width':1040,'height':330},device_scale_factor=1.6); g.goto('file:///tmp/spr.html'); g.screenshot(path='/tmp/spr.png'); b.close()
