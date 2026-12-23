"""Starts PC Remote 2.0 on Linux with the same pretend desktop as the new one. Only for measuring; works on a copy, changes nothing of the old app."""
import importlib.util, sys, time
import numpy as np
path,desk=sys.argv[1:3]; sys.argv=['pc_remote.py','--console']
m=importlib.util.module_from_spec(importlib.util.spec_from_file_location('pcr',path)); m.__spec__.loader.exec_module(m)
base=np.fromfile(desk,np.uint8).reshape(1080,1920,4)[:,:,:3].copy(); bits=(np.arange(768)//32).astype(np.uint64)
class Grab:
    name='TEST'; period=1/60
    def __init__(s,mon): s.n=0
    def grab(s):
        s.n+=1; mode=open('/tmp/old/mode').read().strip()
        if mode=='4': k=s.n*6%1080; f=np.empty_like(base); f[:1080-k]=base[k:]; f[1080-k:]=base[:k]
        else:
            f=base.copy()
            if mode=='1': x=200+s.n*8%1200; f[300:460,x:x+240]=(200,120,40)
        t=int(time.time()*1000); f[:32,:768]=(((np.uint64(t)>>bits)&np.uint64(1))*255).astype(np.uint8)[None,:,None]
        return f
m.make_grabber=lambda mon: Grab(mon); m.get_monitors=lambda: [{'l':0,'t':0,'w':1920,'h':1080,'primary':True,'name':'TV'}]
m.main()
