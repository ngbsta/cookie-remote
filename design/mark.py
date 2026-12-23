"""Cookie Remote mark: a chocolate chip cookie with a bite taken out of it.
On the phone's home screen it is the moon of the app's night sky, and the crumbs fly off to become its stars.
Everything is plain shapes and gradients, no filters, so the same drawing works as an icon file and inside the pages."""
import math, os, random, re
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import linemerge, unary_union
from shapely import affinity
TAU=2*math.pi
PAL=dict(side0='#b56f33',side1='#7f461c',rim='#cf8a45',rim0='#dc9b53',rim1='#a5602a',t0='#fcdfa3',t1='#f3c57e',t2='#dfa259',lift='#ffecbf',shade='#8a4a1b',dent='#dba05b',
         dough='#fff1cf',dough2='#f4d295',pore='#dfae6b',wall0='#e7bd7c',wall1='#bd8344',
         chip0='#80492b',chip1='#482212',chipd='#2d1409',glint='#cf946a',spark='#fff7ea',cut0='#9a6240',cut1='#6d3c22')

# ---- geometry ----
def fit(p,t0,t1,err,depth=0):
    """Cubic curves through the points `p` that start towards t0 and arrive from t1 (Schneider's method)."""
    a,b=p[0],p[-1]; d=math.dist(a,b)
    if len(p)==2 or d<1e-6: return [(a,(a[0]+t0[0]*d/3,a[1]+t0[1]*d/3),(b[0]+t1[0]*d/3,b[1]+t1[1]*d/3),b)]
    u=[0]
    for q,r in zip(p,p[1:]): u.append(u[-1]+math.dist(q,r))
    u=[x/u[-1] for x in u]
    for turn in range(4):
        c00=c01=c11=x0=x1=0
        for (x,y),t in zip(p,u):
            b0,b1,b2,b3=(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3; A=(t0[0]*b1,t0[1]*b1); B=(t1[0]*b2,t1[1]*b2)
            q=(x-a[0]*(b0+b1)-b[0]*(b2+b3),y-a[1]*(b0+b1)-b[1]*(b2+b3))
            c00+=A[0]*A[0]+A[1]*A[1]; c01+=A[0]*B[0]+A[1]*B[1]; c11+=B[0]*B[0]+B[1]*B[1]; x0+=A[0]*q[0]+A[1]*q[1]; x1+=B[0]*q[0]+B[1]*q[1]
        det=c00*c11-c01*c01; l=(x0*c11-x1*c01)/det if abs(det)>1e-9 else 0; r=(c00*x1-c01*x0)/det if abs(det)>1e-9 else 0
        if l<d*.02 or r<d*.02 or l>d*3 or r>d*3: l=r=d/3
        c=(a,(a[0]+t0[0]*l,a[1]+t0[1]*l),(b[0]+t1[0]*r,b[1]+t1[1]*r),b); worst,at=0,len(p)//2
        at_=lambda t:tuple((1-t)**3*c[0][k]+3*t*(1-t)**2*c[1][k]+3*t*t*(1-t)*c[2][k]+t**3*c[3][k] for k in (0,1))
        for n in range(1,len(p)-1):
            e=math.dist(at_(u[n]),p[n])
            if e>worst: worst,at=e,n
        if worst<err: return [c]
        if worst>err*6: break
        for n in range(1,len(p)-1):      # move every point to the nearest place on the curve and try again
            t=u[n]; q=at_(t); d1=[3*((1-t)**2*(c[1][k]-c[0][k])+2*t*(1-t)*(c[2][k]-c[1][k])+t*t*(c[3][k]-c[2][k])) for k in (0,1)]; d2=[6*((1-t)*(c[2][k]-2*c[1][k]+c[0][k])+t*(c[3][k]-2*c[2][k]+c[1][k])) for k in (0,1)]
            v=(q[0]-p[n][0],q[1]-p[n][1]); z=d1[0]**2+d1[1]**2+v[0]*d2[0]+v[1]*d2[1]
            if abs(z)>1e-9: u[n]=min(1,max(0,t-(v[0]*d1[0]+v[1]*d1[1])/z))
    m=p[max(0,at-2)],p[min(len(p)-1,at+2)]; l=math.dist(*m) or 1; t=((m[0][0]-m[1][0])/l,(m[0][1]-m[1][1])/l)
    return fit(p[:at+1],t0,t,err,depth+1)+fit(p[at:],(-t[0],-t[1]),t1,err,depth+1)
def path(g,tol=.12):
    """Shapes as curves: real corners stay corners, everything else is smooth at any size."""
    def f(v):
        t='%d'%v if v==int(v) else ('%.1f'%v).replace('-0.','-.'); return t[1:] if t.startswith('0.') else t
    pack=lambda v: re.sub(r' (?=-)','',' '.join(map(f,v))); r1=lambda v:round(v*10)/10
    n=lambda a,b:((b[0]-a[0])/(math.dist(a,b) or 1),(b[1]-a[1])/(math.dist(a,b) or 1)); o=''
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='Polygon' or q.area<.05: continue
        for r in [q.exterior,*q.interiors]:
            p=list(r.simplify(.004).segmentize(1.4).coords)[:-1]; N=len(p)
            if N<4: continue
            def look(i,way,far=1.1):      # direction from point i, looking `far` along the line
                j=i; l=0
                while l<far: k=(j+way)%N; l+=math.dist(p[j],p[k]); j=k
                return n(p[i],p[j])
            turn=[math.acos(max(-1,min(1,-(a[0]*b[0]+a[1]*b[1])))) for a,b in ((look(i,-1),look(i,1)) for i in range(N))]
            hard=[i for i in range(N) if turn[i]>.62 and turn[i]==max(turn[(i+k)%N] for k in range(-3,4))]
            cuts=sorted({*hard} | ({(k*N//3+(hard[0] if hard else 0))%N for k in range(3)} if len(hard)<2 else set())); x,y=map(r1,p[cuts[0]]); o+='M'+pack((x,y))
            along=lambda i,way:n(p[i%N],p[(i+way)%N]) if i%N in hard else n(p[(i-way)%N],p[(i+way)%N])      # a smooth joint has one direction on both sides
            for a,b in zip(cuts,cuts[1:]+[cuts[0]+N]):
                for c in fit([p[k%N] for k in range(a,b+1)],along(a,1),along(b,-1),tol):
                    o+='c'+pack([r1(r1(v)-(x,y)[i%2]) for i,v in enumerate(v for q_ in c[1:] for v in q_)]); x,y=map(r1,c[3])      # steps from the last point are shorter to write
            o+='z'
    return o
def blob(r,harm,n=480):
    p=[]
    for i in range(n):
        t=TAU*i/n; k=r*(1+sum(a*math.cos(m*t+q) for m,a,q in harm)); p.append((k*math.cos(t),k*math.sin(t)))
    return Polygon(p)
def soften(g,r,q=16): return g.buffer(-r,quad_segs=q).buffer(2*r,quad_segs=q).buffer(-r,quad_segs=q)
def big(g): return max(g.geoms,key=lambda q:q.area) if hasattr(g,'geoms') and len(g.geoms) else g
move=affinity.translate
BODY=blob(100,((2,.008,0),(3,.0036,2.0),(4,.0020,.4),(6,.0021,1.1),(9,.0017,2.4),(13,.0010,.6)))      # round, but baked at home
def mouth(a=-43,depth=52,jaw=46,teeth=((-68,19),(-24,23),(22,24),(66,20)),R=100):
    """A bite from direction `a` (degrees), `depth` units deep: tooth marks of (angle on the jaw, radius)."""
    a=math.radians(a); D=R-depth+jaw; x,y=D*math.cos(a),D*math.sin(a); c=lambda r,t:(x+r*math.cos(t),y+r*math.sin(t))
    g=[Point(x,y).buffer(jaw*.93,96)]+[Point(*c(jaw-r*.62,a+math.pi+math.radians(t))).buffer(r*jaw/46,64) for t,r in teeth]
    far=lambda t:(x+70*math.cos(a)+jaw*math.cos(t),y+70*math.sin(a)+jaw*math.sin(t))
    return unary_union(g+[Polygon([c(jaw*.8,a+1.57),c(jaw*.8,a-1.57),far(a-1.57),far(a+1.57)])])      # nothing stays behind the jaw
def crumbly(line,w,rng,rough,step):
    n=max(2,int(line.length/step)); return unary_union([Point(line.interpolate((i+rng.random()*.6)*line.length/n)).buffer(w*rng.uniform(1-rough,1+rough),16) for i in range(n+1)])
# Chocolate, drawn by hand: no two alike, all corners worn off.
PIECE=dict(A=((-1.15,.35),(-.62,-.82),(.52,-.98),(1.2,.08),(.28,.9)), B=((-1.02,-.42),(.42,-1.0),(1.12,.12),(.62,.82),(-.42,.94)),
           C=((-1.22,-.02),(-.48,-.9),(.78,-.76),(1.12,.32),(-.08,.92)), D=((-1.02,.72),(-.42,-.98),(.32,-.92),(1.14,.5)),
           E=((-1.3,.18),(-.62,-.66),(.72,-.72),(1.26,.02),(.5,.66),(-.7,.72)), F=((-.62,-.96),(.5,-.9),(.9,.16),(.28,1.08),(-.78,.6)),
           G=((-.95,-.2),(.1,-.92),(.98,.34),(-.2,.86)))
def piece(k,x,y,s,rot=0,soft=.5,round_=.3):
    g=affinity.scale(Polygon(PIECE[k]),s,s,origin=(0,0)); r=s*soft
    g=g.buffer(-r,quad_segs=24).buffer(r*1.9,quad_segs=24).buffer(-r*.62,quad_segs=24); c=g.centroid; far=4*s; n=120; ray=[]
    for i in range(n):
        t=TAU*i/n; q=LineString([(c.x,c.y),(c.x+far*math.cos(t),c.y+far*math.sin(t))]).intersection(g); ray.append(q.length)
    calm=[sum(ray[(i+d)%n]*math.exp(-(d/11)**2) for d in range(-24,25))/sum(math.exp(-(d/11)**2) for d in range(-24,25)) for i in range(n)]
    ray=[a*(1-round_)+b*round_ for a,b in zip(ray,calm)]
    g=Polygon([(ray[i]*math.cos(TAU*i/n),ray[i]*math.sin(TAU*i/n)) for i in range(n)]); q=math.sqrt(math.pi*s*s/g.area)
    return move(affinity.rotate(affinity.scale(g,q,q,origin=(0,0)),rot,origin=(0,0)),x,y)

# ---- drawing ----
class Ink:
    """Collects the shapes of one drawing. `tol` is how far a line may be off: small pictures need fewer points."""
    def __init__(s,uid,pal,tol): s.uid,s.c,s.tol,s.o=uid,pal,tol,''
    def __call__(s,g,fill,op=None):
        d=path(g,s.tol)
        if d: s.o+=f'<path d="{d}" fill="{s.c.get(fill,fill)}"'+(f' opacity="{op:g}"' if op is not None else '')+'/>'
def chocolate(k,g,s,detail,on,flat=False):
    if detail==1: return k(g,'chipd')
    if flat:      # looks the same from every side
        k(g.buffer(s*.10).intersection(on),'shade',.35); k(g,'chipd'); return k(g.buffer(-s*.17),'chip1')
    if detail>2: k(move(g,s*.10,s*.23).buffer(s*.09).intersection(on),'shade',.20)
    k(move(g,s*.06,s*.17).buffer(s*.05).intersection(on),'shade',.42)
    top=soften(big(g.intersection(move(g,-s*.03,-s*.18))),s*.14); k(g,'chipd'); k(top,f'url(#{k.uid}c)')
    inn=top.buffer(-s*.18,quad_segs=20); h=inn.difference(move(inn,s*.19,s*.24))
    if not h.is_empty: k(big(big(h).buffer(-s*.04)).buffer(s*.065,quad_segs=8),'glint',.62)
    if detail>2:
        a,b,c,d=top.bounds; k(affinity.rotate(affinity.scale(Point(a+(c-a)*.34,b+(d-b)*.26).buffer(s*.115,16),1.6,.8),-34),'spark',.95)
def crumb(k,name,x,y,s,rot=0):
    g=piece(name,x,y,s,rot,.42,.45); top=soften(big(g.intersection(move(g,-s*.05,-s*.2))),s*.1); k(move(g,0,s*.26).union(g),'side1'); k(g,'rim'); k(top,'t1')
    h=big(top.buffer(-s*.14).difference(move(top.buffer(-s*.14),s*.3,s*.34))); k(h,'lift',.85)
def cookie(uid='a',size=256,view=(-108,-102,216,216),bites=((),),chips=(),dents=(),crumbs=(),thick=12.5,detail=3,edge=4.5,band=(10.5,6.2),rough=.2,flat=False,line=None,tol=.12,seed=4,pal=PAL):
    """detail 3: every nuance, 2: for about 30 to 60 pixels, 1: flat, for the tray. `bites`: arguments for mouth()."""
    rng=random.Random(seed); k=Ink(uid,pal,tol); cuts=[mouth(*b) for b in bites]; void=unary_union(cuts) if cuts else Polygon()
    shape=big(soften(big(BODY.difference(void)),2.4)) if cuts else BODY; inner=BODY.buffer(-edge); top=shape.intersection(inner)
    if thick:
        side=unary_union([move(shape,0,thick*i/16) for i in range(17)])
        k(side.difference(void).union(shape) if cuts else side,f'url(#{uid}s)' if detail>1 else 'side0')
        for c in cuts[1:] if detail>1 else ():      # the inside of a bite that looks towards us
            w=side.intersection(c).difference(shape)
            if not w.is_empty: k(w.buffer(.4).difference(void.difference(side)),f'url(#{uid}w)')
    k(shape,f'url(#{uid}r)' if detail>1 and not flat else 'rim'); k(top,f'url(#{uid}t)' if detail>1 else 't1')
    if detail>1 and not flat:
        k(top,f'url(#{uid}h)'); k(top,f'url(#{uid}l)')      # the far side in shade, a line of light on the near one
    for x,y,r in dents:
        q=affinity.scale(Point(x,y).buffer(r,24),1.18,.78).intersection(top); k(move(q,.5,1.3).intersection(top),'lift',.8); k(q,'dent',.7)
    crust=soft=Polygon()
    for c in cuts:
        e=shape.exterior.intersection(c.buffer(2.6)); e=linemerge(e) if e.geom_type=='MultiLineString' else e; e=max(e.geoms,key=lambda q:q.length) if hasattr(e,'geoms') else e
        if e.is_empty or e.length<6: continue
        crust=crust.union(crumbly(e,band[0],rng,rough,6)); soft=soft.union(crumbly(e,band[1],rng,rough,5))
        crust=crust.intersection(shape); soft=soft.intersection(shape)
    if not crust.is_empty:
        if detail==1: k(crust,'dough')
        else:
            crust,soft=soften(crust,1.4),soften(soft,.9); k(crust.buffer(2).intersection(shape),'shade',.30); k(crust,'dough2'); k(soft,'dough')
            if detail>2:
                for c in cuts:
                    e=shape.exterior.intersection(c.buffer(2.6)); e=e if e.geom_type=='LineString' else max(e.geoms,key=lambda q:q.length)
                    for i in range(13):
                        q=e.interpolate((i+rng.random())/13*e.length); a,r=rng.uniform(0,TAU),rng.uniform(2,6.5); q=Point(q.x+r*math.cos(a),q.y+r*math.sin(a)).buffer(rng.uniform(.8,1.6),8)
                        if crust.buffer(-.8).contains(q): k(q,'pore',.8)
    if line: k(shape.intersection(void.buffer(line[0])),'side0',line[1])      # drawn around the bite, or it vanishes on a light taskbar
    for n,x,y,s,rot in chips:
        g=piece(n,x,y,s,rot); left=big(g.intersection(shape.buffer(.25)))
        if left.is_empty or left.area<g.area*.42: continue
        chocolate(k,left,s,detail,shape,flat)
        if detail>1 and not flat and left.area<g.area*.985:      # the teeth went through it: show the cut
            face=left.intersection(crust.buffer(.6))
            if not face.is_empty and big(face).area>s*s*.12:
                face=soften(big(face),s*.07); k(face.buffer(.5).intersection(left),'chipd',.5); k(big(face.buffer(-.5)),'cut1'); f=face.intersection(soft.buffer(-.6)); k(big(f),'cut0')
    for c in crumbs: crumb(k,*c)
    fade=lambda i,x,y,r,at,col,op: f'<radialGradient id="{uid}{i}" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{r}"><stop offset="{at}" stop-color="{pal[col]}" stop-opacity="0"/><stop offset="1" stop-color="{pal[col]}" stop-opacity="{op}"/></radialGradient>'
    grad=lambda i,a,*st: f'<{"radial" if a.startswith("r") else "linear"}Gradient id="{uid}{i}" {a[1:]}>'+''.join(f'<stop offset="{o}" stop-color="{pal[c]}"/>' for o,c in st)+f'</{"radial" if a.startswith("r") else "linear"}Gradient>'
    U='gradientUnits="userSpaceOnUse" '; d=''
    if detail>1:
        d=grad('t','r'+U+('cx="0" cy="0" r="104"' if flat else 'cx="-34" cy="-46" r="156"'),*(((0,'t0'),(.62,'t1'),(1,'t2')) if flat else ((0,'t0'),(.5,'t1'),(1,'t2'))))
        if thick: d+=grad('s','l'+U+'x1="0" y1="50" x2="0" y2="114"',(0,'side0'),(1,'side1'))
        if thick and len(cuts)>1: d+=grad('w','l'+U+'x1="0" y1="-60" x2="0" y2="110"',(0,'wall0'),(1,'wall1'))
        if not flat: d+=grad('r','l'+U+'x1="-66" y1="-70" x2="66" y2="74"',(0,'rim0'),(.45,'rim'),(1,'rim1'))+fade('h',-10,-15,112,.74,'shade',.44)+fade('l',5,7,104 if detail>2 else 103,.90,'lift',.95)+grad('c','lx1=".1" y1="0" x2=".6" y2="1"',(0,'chip0'),(1,'chip1'))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join("%g"%v for v in view)}" width="{size}" height="{round(size*view[3]/view[2])}">'+(f'<defs>{d}</defs>' if d else '')+k.o+'</svg>'

def crumbs_only(uid,crumbs,size=256,view=(-108,-102,216,216),pal=PAL,tol=.2):
    k=Ink(uid,pal,tol)
    for c in crumbs: crumb(k,*c)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join("%g"%v for v in view)}" width="{size}" height="{size}">{k.o}</svg>'

# ---- the cookie in its sizes ----
BIG=(('A',-37,-52,18.5,-4),('F',-69,3,14,-14),('C',-13,-4,20.5,4),('B',40,25,17.5,-4),('E',-33,50,16.5,-24),('D',23,68,14.5,14),('B',33,-27,15,64))
BITS=(('G',-1,33,5.6,20),('D',-1,-71,7.6,-30),('G',73,40,6.6,-50),('B',-76,37,5,30),('G',-70,-33,5,60))
CRUMBS=(('F',61,-61,7,50),('D',84,-85,4.4,40),('G',43,-91,3.6,0))
FULL=dict(chips=BIG+BITS,dents=((-47,26,4.6),(56,58,4.4),(-8,82,4.2),(66,7,3.2)),crumbs=CRUMBS)
MID=dict(chips=(('A',-38,-50,20,-4),('F',-66,8,16,-14),('C',-10,0,22,4),('B',44,30,19,-4),('E',-30,55,18,-24),('D',24,72,12,14)),detail=2,band=(13,7.5),edge=6,thick=14,tol=.25)
MINI=dict(chips=(('A',-36,-44,23,-4),('F',-52,24,19,-14),('C',12,20,24,4),('D',0,68,17,14)),detail=1,band=(15,0),edge=8,thick=17,view=(-104,-102,208,220),tol=.4,line=(5,.6),pal=dict(PAL,dough='#ffe3ab'),bites=((-43,54,46,((-50,26),(8,30),(62,24))),))
ROLL=dict(chips=(('A',-40,-46,20,-4),('F',-62,14,17,-14),('C',-2,2,21,4),('B',46,38,19,-4),('E',-24,62,18,-24)),detail=2,flat=True,thick=0,band=(14,8),edge=7,view=(-104,-104,208,208),tol=.25)
B1,B2,B3=(),(30,58),(101,58)      # one bite after the other
STARS=((150,-160,3.2),(-168,-150,2.6),(188,-52,2.2),(-190,-40,2),(-156,156,2.4),(180,128,2.6),(118,190,2),(-60,-192,2.2),(-198,64,1.8),(34,-198,1.8))
def tile(size=512,uid='t',round_=0):
    c=cookie(uid+'c',**{**FULL,'crumbs':(('F',64,-64,8.2,50),('D',92,-92,5.6,40),('G',45,-98,4.4,0),('B',113,-61,3.6,20),('G',84,-124,3,10))}); body=re.sub(r'^<svg[^>]*>|</svg>$','',c)
    o=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-220 -220 440 440" width="{size}" height="{size}"><defs><radialGradient id="{uid}b" gradientUnits="userSpaceOnUse" cx="80" cy="-150" r="430"><stop offset="0" stop-color="#36539a"/><stop offset=".45" stop-color="#1d2f67"/><stop offset="1" stop-color="#0c1433"/></radialGradient><radialGradient id="{uid}d"><stop offset=".62" stop-color="#060b22" stop-opacity=".5"/><stop offset="1" stop-color="#060b22" stop-opacity="0"/></radialGradient></defs><rect x="-220" y="-220" width="440" height="440" rx="{round_}" fill="url(#{uid}b)"/>'
    for x,y,r in STARS: o+=f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffe7b5" opacity="{.42+r*.13:.2f}"/>'
    return o+f'<ellipse cx="-8" cy="40" rx="186" ry="176" fill="url(#{uid}d)"/><g transform="translate(-10 4) scale(1.55)">{body}</g></svg>'
def uniq(s,tag,z): return re.sub(r'url\(#',f'url(#{tag}',re.sub(r'id="',f'id="{tag}',re.sub(r'width="\d+" height="\d+"',f'width="{z}" height="{z}"',s,count=1)))
if __name__=='__main__':      # a page with every size, to judge them next to each other
    v={'full':cookie('a',**FULL),'mid':cookie('b',**MID),'mini':cookie('c',**MINI),'roll':cookie('d',**ROLL)}
    h='<meta charset=utf-8><style>body{margin:0;background:#0f1830;width:760px}.r{display:flex;align-items:center;gap:20px;padding:8px 20px}.l{background:#e8ebf0}</style>'
    for n,s in v.items():
        for c in ('','l'): h+=f'<div class="r {c}">'+''.join(uniq(s,f'{n}{c}{z}',z) for z in ((300 if n=='full' else 120) if not c else 96,64,48,32,24,20,16))+'</div>'
    h+='<div class=r>'+''.join(uniq(tile(round_=98),'T%d'%z,z) for z in (300,120,60))+'</div>'
    open('mark.html','w').write(h)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport={'width':760,'height':700},device_scale_factor=2); g.goto('file://'+os.path.abspath('mark.html')); g.screenshot(path='mark.png',full_page=True); b.close()
