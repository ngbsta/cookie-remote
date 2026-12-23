"""Pictures for the setup wizard: the tall one on its first and last page, the small one at the top right of the others."""
import io, os, re, subprocess
from PIL import Image
from mark import cookie, FULL, STARS
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','setup'); W,H=164,314
def tall():
    body=re.sub(r'^<svg[^>]*>|</svg>$','',cookie('w',**{**FULL,'crumbs':(('F',64,-64,8.2,50),('D',92,-92,5.6,40),('G',45,-98,4.4,0),('B',113,-61,3.6,20),('G',84,-124,3,10),('D',58,-146,3.4,70),('G',104,-172,2.4,0))}))
    dots=((22,30,1),(63,18,.7),(131,52,.9),(40,74,.7),(96,96,.6),(146,120,.7),(14,132,.8),(70,132,.6),(28,262,.8),(112,284,.9),(58,296,.6),(148,248,.7),(10,222,.6),(150,20,.6))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22356c"/><stop offset=".5" stop-color="#172252"/><stop offset="1" stop-color="#0b1230"/></linearGradient>
      <linearGradient id="b" x1="0" y1="0" x2="1" y2="0"><stop offset=".72" stop-color="#131d45" stop-opacity="0"/><stop offset="1" stop-color="#131d45"/></linearGradient>
      <linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset=".8" stop-color="#131d45" stop-opacity="0"/><stop offset="1" stop-color="#131d45"/></linearGradient></defs><rect width="{W}" height="{H}" fill="url(#a)"/>
      {''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffe7b5" opacity=".7"/>' for x,y,r in dots)}<rect width="{W}" height="{H}" fill="url(#b)"/><rect width="{W}" height="{H}" fill="url(#c)"/><g transform="translate(74 192) scale(.6)">{body}</g></svg>'''
def png(svg,w,h):
    big=subprocess.run(['rsvg-convert','-w',str(w*4),'-h',str(h*4)],input=svg.encode(),stdout=subprocess.PIPE,check=True).stdout
    return Image.open(io.BytesIO(big)).convert('RGBa').resize((w,h),Image.BOX).convert('RGBA')
for w,h in ((202,386),(336,643),(534,1022)): png(tall(),w,h).convert('RGB').save(f'{OUT}/wizard-{w}.png')
for z in (58,92,147): png(cookie('i',size=z*4,view=(-138,-128,268,268),**FULL),z,z).save(f'{OUT}/small-{z}.png')
