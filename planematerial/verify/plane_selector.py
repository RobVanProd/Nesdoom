"""Recompute every native selected bottom plane byte from actual
geometry ID, fixed-point camera x/y, true yaw and actual display col.
No source video/host rendering is needed, no emulator writes."""
import argparse,csv,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,'planematerial/src')
from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('build');p.add_argument('captures');p.add_argument('out');a=p.parse_args();T=Planetables(a.build);C=Path(a.captures);out={}
for f in sorted(C.glob('*.csv')):
 r=list(csv.DictReader(open(f)));m=np.fromfile(C/(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(m)==len(r)
 ii=np.array([i for i,q in enumerate(r)if q['mode']=='1']);v=m[ii];ids=v[:,0x540:0x560].astype(np.uint16)+256*v[:,0x580:0x5a0].astype(np.uint16)
 x=np.array([int(r[i]['x'])&255 for i in ii])[:,None];y=np.array([int(r[i]['y'])&255 for i in ii])[:,None];yaw=np.array([int(r[i]['yaw'])for i in ii])[:,None];col=np.arange(32)[None,:]
 q=T.select(ids,x,y,yaw,col)[:,:,15:].transpose(0,2,1).reshape(-1,96)
 bad=int(np.count_nonzero(q!=v[:,0x4a0:0x500]));out[f.stem]=dict(active=len(ii),actual_plane_bytes=int(q.size),mismatches=bad,dynamic_floor_rays=int(np.count_nonzero(T.M[ids]&0x30)))
 assert not bad,(f.name,bad)
rep=dict(per_route=out,totals={k:sum(x[k]for x in out.values())for k in next(iter(out.values()))});Path(a.out).write_text(json.dumps(rep,indent=2));print(rep['totals'])
