"""Writes every icon file from mark.py: PNGs, the multi-size .ico, SVGs and a contact sheet."""
import io, struct, subprocess, sys, os
from PIL import Image, ImageDraw
from mark import cookie, tile, FULL, MID, MINI
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','icons'); os.makedirs(OUT,exist_ok=True)
def png(svg,z,ss=4):
    big=min(4096,z*ss); r=subprocess.run(['rsvg-convert','-w',str(big),'-h',str(big)],input=svg.encode(),stdout=subprocess.PIPE,check=True).stdout
    im=Image.open(io.BytesIO(r)).convert('RGBA')
    if big!=z:
        a=im.convert('RGBa').resize((z,z),Image.BOX if big%z==0 else Image.LANCZOS); im=a.convert('RGBA')
    return im
def art(z): return cookie('i',size=z*4,**(MINI if z<=24 else dict(MID,line=(2.6,.5)) if z<=48 else FULL))
def bmp_entry(im):
    w,h=im.size; px=im.transpose(Image.FLIP_TOP_BOTTOM).tobytes('raw','BGRA'); row=((w+31)//32)*4; mask=bytearray(row*h); a=im.transpose(Image.FLIP_TOP_BOTTOM).getchannel('A').load()
    for y in range(h):
        for x in range(w):
            if a[x,y]==0: mask[y*row+x//8]|=0x80>>(x%8)
    return struct.pack('<IiiHHIIiiII',40,w,h*2,1,32,0,len(px)+len(mask),0,0,0,0)+px+bytes(mask)
sizes=(16,20,24,32,40,48,64,96,128,256); ims={z:png(art(z),z) for z in sizes}
ent=[]; 
for z in sizes:
    if z>=128: b=io.BytesIO(); ims[z].save(b,'PNG'); d=b.getvalue()
    else: d=bmp_entry(ims[z])
    ent.append((z,d)); ims[z].save(f'{OUT}/cookie-{z}.png')
o=struct.pack('<HHH',0,1,len(ent)); off=6+16*len(ent); body=b''
for z,d in ent: o+=struct.pack('<BBBBHHII',z%256,z%256,0,0,1,32,len(d),off+len(body)); body+=d
open(f'{OUT}/../cookie.ico','wb').write(o+body)
png(cookie('i',size=1024,**FULL),512).save(f'{OUT}/cookie-512.png'); png(cookie('i',size=1024,**FULL),1024,2).save(f'{OUT}/cookie-1024.png')
for z in (180,192,512,1024): png(tile(z*2),z,2).convert('RGB').save(f'{OUT}/phone-{z}.png')
open(f'{OUT}/cookie.svg','w').write(cookie('i',size=512,**FULL)); open(f'{OUT}/cookie-small.svg','w').write(cookie('i',size=64,**MINI)); open(f'{OUT}/phone.svg','w').write(tile(512))
# contact sheet
W,H=1500,760; s=Image.new('RGB',(W,H),'#0b1230'); d=ImageDraw.Draw(s); d.rectangle((0,560,W,H),fill='#e9ecf2')
t=png(tile(960,round_=98),440,2); s.paste(t,(50,60),t); c=ims[256]; c=png(cookie('i',size=1720,**FULL),430); s.paste(c,(540,66),c)
x=1010
for z in (128,96,64,48): s.paste(ims[z],(x,66+(128-z)//2),ims[z]); x+=z+30
for r,y in ((0,300),(1,620)):
    x=1010 if r==0 else 60
    for z in ((40,32,24,20,16) if r==0 else (128,96,64,48,40,32,24,20,16)): s.paste(ims[z],(x,y+(0 if r==0 else (128-z)//2)-(20 if r else 0)),ims[z]); x+=z+30
for i,z in enumerate((16,24)):
    k=ims[z].resize((z*6,z*6),Image.NEAREST); s.paste(k,(1010+i*140,380),k)
s.save(f'{OUT}/../../design/icon-sheet.png'); print(os.path.getsize(f'{OUT}/../cookie.ico'))
