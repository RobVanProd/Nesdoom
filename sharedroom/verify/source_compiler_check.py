"""Independently verify fast offline source rendering on reproducible source poses."""
import argparse,json,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src'))
from fast_source import FastWad
import numpy as np
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base');a=p.parse_args();w=FastWad(a.wad);P=json.load(open(Path(a.base)/'layout.json'))['positions'];q=[]
for i in range(12):
 x,y=P[i*3];yaw=(i*7%40)*256/40;t=time.perf_counter();r=w.view(x,y,yaw,0,width=256,height=144);slow=time.perf_counter()-t;t=time.perf_counter();z=w.view_fast(x,y,yaw);fast=time.perf_counter()-t
 q.append(dict(x=x,y=y,yaw=yaw,slow=slow,fast=fast,rgb_diff=int(np.any(r[0]!=z[0],axis=2).sum()),mask_diff=int((r[1]!=z[1]).sum()),max_depth=float(np.max(np.abs(r[2]-z[2])))))
print(json.dumps(q,indent=2));assert all(z['rgb_diff']==0 and z['mask_diff']==0 and z['max_depth']==0 for z in q)
