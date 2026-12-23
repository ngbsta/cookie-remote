"""Cookie Remote mark. The cookie is the moon: craters in the dough, a bite for its phase, crumbs for stars, one chunk is a pointer."""
import math, os, random, re
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity
PAL=dict(lite='#f7dfae',top='#ecc88d',mid='#dba868',edge='#c08850',side='#94603a',dent='#dcae71',chip='#4a2b3d',chipd='#2c1725',chiphi='#8d6070',dough='#fbeecb')
TAU=2*math.pi
def path(g,tol=.1,nd=1):
    if g.is_empty: return ''
    f=lambda v: ('%.*f'%(nd,v)).rstrip('0').rstrip('.').replace('-0.','-.').replace(' 0.',' .')
    o=''
    for q in getattr(g.simplify(tol),'geoms',[g.simplify(tol)]):
        if q.geom_type!='Polygon': continue
        for r in [q.exterior,*q.interiors]: o+='M'+'L'.join(f(x)+' '+f(y) for x,y in list(r.coords)[:-1])+'Z'
    return o
def blob(r,harm,n=240,cx=0,cy=0,sx=1,sy=1,rot=0):
    pts=[]
    for i in range(n):
        t=TAU*i/n; k=r*(1+sum(a*math.cos(m*t+p) for m,a,p in harm)); x,y=k*math.cos(t)*sx,k*math.sin(t)*sy
        pts.append((cx+x*math.cos(rot)-y*math.sin(rot),cy+x*math.sin(rot)+y*math.cos(rot)))
    return Polygon(pts)
def soften(g,r,q=16): return g.buffer(-r,quad_segs=q).buffer(2*r,quad_segs=q).buffer(-r,quad_segs=q)
def big(g): return max(g.geoms,key=lambda q:q.area) if hasattr(g,'geoms') and len(g.geoms) else g
BODY=blob(100,((2,.005,.9),(3,.005,2.6),(5,.0062,.4),(7,.0050,1.9),(11,.0026,.5)),360)
def mouth(ang,depth=44,tooth=24,n=3,R=100):
    """Bite of `depth` units measured from the rim, made of n tooth marks on a jaw arc."""
    a=math.radians(ang); jaw=tooth*n*.82; d=R-depth+jaw; ox,oy=d*math.cos(a),d*math.sin(a); parts=[Point(ox,oy).buffer(jaw*.97,96)]
    step=1.62*tooth/jaw
    for i in range(n+2):
        k=(i-(n+1)/2)*step; parts.append(Point(ox+(jaw-tooth*.62)*math.cos(a+math.pi+k),oy+(jaw-tooth*.62)*math.sin(a+math.pi+k)).buffer(tooth,64))
    return unary_union(parts)
def pointer(x,y,s,rot=0,fat=1.0):
    k=s/20; q=[((px-5.4)*k,(py-9.6)*k) for px,py in ((0,0),(0,17.0),(4.3,13.4),(7.4,20.4),(11.4,18.6),(8.5,11.9),(13.9,11.6))]
    g=soften(Polygon(q).buffer(s*.052*fat,quad_segs=16),s*.026); return affinity.translate(affinity.rotate(g,rot,origin=(0,0)),x,y)
def chunk(x,y,s,seed):
    r=random.Random(seed); return blob(s,((2,.09,r.uniform(0,6)),(3,.07,r.uniform(0,6)),(4,.045,r.uniform(0,6))),90,x,y,1.06,.9,r.uniform(-.5,.5))
def chocolate(g,s,detail,pal,on=None):
    o=''; sh=affinity.translate(g,0,s*.16).buffer(s*.07); sh=sh if on is None else sh.intersection(on)
    if detail>=1: o+=f'<path d="{path(sh)}" fill="{pal["edge"]}" opacity=".8"/>'
    if detail>=2:
        o+=f'<path d="{path(g)}" fill="{pal["chipd"]}"/><path d="{path(soften(big(g.intersection(affinity.translate(g,-s*.10,-s*.16))),s*.05))}" fill="{pal["chip"]}"/>'
        inn=g.buffer(-s*.24); hl=big(inn.difference(affinity.translate(inn,s*.2,s*.22)).buffer(-s*.035)).buffer(s*.05,quad_segs=8)
        if not hl.is_empty: o+=f'<path d="{path(hl)}" fill="{pal["chiphi"]}" opacity=".85"/>'
    else: o+=f'<path d="{path(g)}" fill="{pal["chipd"]}"/>'
    return o
def cookie(idp='a',size=256,view=(-112,-110,224,224),bite=(-47,40,23,3),chunks=(),ptr=(-10,4,70,-6),dents=(),thick=9,detail=2,rim=6,spin=0,cuts=(),pal=PAL,attr=''):
    cut=unary_union([mouth(*b) for b in ((bite,) if bite else ())+tuple(cuts)]) if (bite or cuts) else None
    shape=big(soften(big(BODY.difference(cut)),4.2 if cuts else 1.6)) if cut is not None else BODY
    side=unary_union([affinity.translate(shape,0,thick*i/8) for i in range(9)])
    if cut is not None: side=side.difference(cut.buffer(.2)).union(shape)
    top=shape.intersection(BODY.buffer(-rim))
    o=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join("%g"%v for v in view)}" width="{size}" height="{round(size*view[3]/view[2])}"{attr}><defs><radialGradient id="{idp}g" gradientUnits="userSpaceOnUse" cx="-38" cy="-50" r="176"><stop offset="0" stop-color="{pal["lite"]}"/><stop offset=".42" stop-color="{pal["top"]}"/><stop offset="1" stop-color="{pal["mid"]}"/></radialGradient></defs>'
    if thick: o+=f'<path d="{path(side)}" fill="{pal["side"]}"/>'
    o+=f'<path d="{path(shape)}" fill="{pal["edge"]}"/><path d="{path(top)}" fill="url(#{idp}g)"/>'
    for x,y,r,sq in dents:      # moon craters pressed into the dough: a shade darker, lit on the far rim
        c=affinity.scale(Point(x,y).buffer(r,32),1,sq).intersection(top); o+=f'<path d="{path(affinity.translate(c,r*.07,r*.16).intersection(top))}" fill="{pal["lite"]}"/><path d="{path(c)}" fill="{pal["dent"]}"/>'
    if cut is not None and detail>=1: o+=f'<path d="{path(shape.intersection(cut.buffer(5.6 if detail>1 else 8)))}" fill="{pal["dough"]}"/>'
    for x,y,s,sd in chunks:
        g=chunk(x,y,s,sd)
        if cut is not None: g=big(g.intersection(shape.buffer(-.5)))
        if g.area>s*s*.8: o+=chocolate(big(g),s*1.15,detail,pal,shape)
    if ptr: o+=chocolate(pointer(*ptr),ptr[2]*.27,detail,pal,shape)
    return o+'</svg>'
FULL=dict(chunks=((-64,28,12.5,3),(48,14,12,5),(6,66,13,8),(-34,-58,12,12),(52,52,7.5,22),(-70,-18,6.5,15)),dents=((-44,58,10,.82),(-62,-46,6,.85),(30,40,6.5,.8),(74,30,6,.95),(-20,-82,5,.7),(-34,28,4.5,.85)))
MID=dict(chunks=((-62,28,15,3),(52,22,14.5,5),(4,66,15,8),(-34,-58,14,12)),detail=1,ptr=(-10,0,78,-6),rim=7)
MINI=dict(chunks=((56,30,17,5),(-2,68,16,8),(-68,26,13,3)),detail=0,ptr=(-14,-10,92,-6,1.1),rim=10,thick=13,bite=(-47,46,28,2),view=(-104,-102,208,218))
TINY=dict(chunks=((52,34,20,5),(-20,62,19,8)),detail=0,ptr=(-20,-18,96,-4,1.9),rim=0,thick=18,bite=(-45,54,37,1),view=(-102,-101,204,220),pal=dict(PAL,side='#a06a3d',edge='#d6a062',mid='#d6a062',top='#ebc78c'))
CRUMBS=((150,-120,7,1,1),(176,-92,4,2,.85),(118,-150,4.5,3,.8),(196,-140,3,4,.6),(-150,-128,3.2,5,.5),(-176,60,2.6,6,.45),(170,70,3,7,.5),(-120,170,2.8,8,.45),(96,176,3.4,9,.5),(-186,-60,2.2,10,.4))
def tile(size=512,idp='t',round_=0,**kw):
    a={**FULL,**kw}; inner=cookie(idp+'c',**a); body=re.sub(r'^<svg[^>]*>|</svg>$','',inner)
    o=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-220 -220 440 440" width="{size}" height="{size}"><defs><radialGradient id="{idp}b" cx="34%" cy="26%" r="98%"><stop offset="0" stop-color="#2b3f74"/><stop offset=".55" stop-color="#182650"/><stop offset="1" stop-color="#0f1834"/></radialGradient></defs><rect x="-220" y="-220" width="440" height="440" rx="{round_}" fill="url(#{idp}b)"/>'
    for x,y,s_,sd,al in CRUMBS: o+=f'<path d="{path(chunk(x,y,s_,sd))}" fill="#f3d7a0" opacity="{al}"/>'
    return o+f'<g transform="translate(-6 10) scale(1.48)">{body}</g></svg>'
def uniq(s,tag,z): return re.sub(r'url\(#',f'url(#{tag}',re.sub(r'id="',f'id="{tag}',re.sub(r'width="\d+" height="\d+"',f'width="{z}" height="{z}"',s,count=1)))
if __name__=='__main__':
    v={'full':cookie('a',**FULL),'mid':cookie('b',**MID),'mini':cookie('c',**MINI),'tiny':cookie('d',**TINY)}
    h='<meta charset=utf-8><style>body{margin:0;background:#0f1830;width:760px}.r{display:flex;align-items:center;gap:20px;padding:8px 20px}.l{background:#e8ebf0}</style>'
    for n,s in v.items():
        for c in ('','l'): h+=f'<div class="r {c}">'+''.join(uniq(s,f'{n}{c}{z}',z) for z in ((300 if n=='full' else 120) if not c else 96,64,48,32,24,20,16))+'</div>'
    h+='<div class=r>'+''.join(uniq(tile(round_=98),'T%d'%z,z) for z in (300,120,60))+'</div>'
    open('mark.html','w').write(h)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport={'width':640,'height':700},device_scale_factor=2); g.goto('file://'+os.path.abspath('mark.html')); g.screenshot(path='mark.png',full_page=True); b.close()
