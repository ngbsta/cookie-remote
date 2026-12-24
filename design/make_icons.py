"""Writes the icons from mark.py: the .ico in all its sizes, and the three pictures that the pages use."""
import io, struct, subprocess, os
from PIL import Image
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
ims={z:png(art(z),z) for z in (16,20,24,32,40,48,64,96,128,256)}; ent=[]
for z in ims:
    if z>=128: b=io.BytesIO(); ims[z].save(b,'PNG'); d=b.getvalue()
    else: d=bmp_entry(ims[z])
    ent.append((z,d))
o=struct.pack('<HHH',0,1,len(ent)); off=6+16*len(ent); body=b''
for z,d in ent: o+=struct.pack('<BBBBHHII',z%256,z%256,0,0,1,32,len(d),off+len(body)); body+=d
open(f'{OUT}/../cookie.ico','wb').write(o+body); ims[48].save(f'{OUT}/cookie-48.png')
for z in (180,512): png(tile(z*2),z,2).convert('RGB').save(f'{OUT}/phone-{z}.png')
print(os.path.getsize(f'{OUT}/../cookie.ico'))
