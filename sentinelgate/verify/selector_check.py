"""Audit each genuine native column: local source IDs or live global
V21 source geometry at that actual fixed-point pose and true angle."""
import argparse,json,csv
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('build');p.add_argument('generated');p.add_argument('baseline');p.add_argument('captures');p.add_argument('out');a=p.parse_args()
B=Path(a.build);K=Path(a.generated);C=Path(a.captures);P=Path(a.baseline)
R=np.load(B/'ray-ids.npy');S=np.load(B/'profile-selectors.npy');G=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26,2);J=json.load(open(K/'adaptive-layout.json'));DS=set(J['packing']['delta_state_indices'])
offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
out={};fail=[]
for f in sorted(C.glob('*-ram.bin')):
 r=np.fromfile(f,np.uint8).reshape(-1,2048);old=np.fromfile(P/f.name,np.uint8).reshape(-1,2048);t=list(csv.DictReader(open(f.with_name(f.name.replace('-ram.bin','.csv')))));assert len(r)==len(t)==len(old)
 counts=dict(local_callbacks=0,mixed_callbacks=0,adaptive_callbacks=0,delta_callbacks=0,delta_native_decodes=0,delta_cached_reuses=0,selected_rays=0,live_global_rays=0,local_source_rays=0,global_profile_misses=0,global_bottom_misses=0,global_meta_misses=0,outer_global_callbacks=0)
 for i,m in enumerate(r):
  q=t[i]
  if q['mode']!='1':continue
  x=int(q['x'])/8-800;y=-2016-int(q['y'])/8;d=int(q['doors']);u=int((x-1456)//8);v=int((-2432-y)//8);h=int(((x-1456)%8)//4);j=int(G[d,v,u,h])if d in (0,1)and 0<=u<26 and 0<=v<16 else 65535
  assert bool(m[0x6ef])==(j!=65535),(f.name,i,x,y,d,j,m[0x6ef])
  if j==65535:
   if d in (0,1)and 1456<=x<1664 and -2560<y<=-2432:counts['outer_global_callbacks']+=1
   continue
  ids=R[j,((int(q['yaw'])+offs+1)&255)//2];sent=ids==511;source=~sent
  assert m[0x6fd]==int(np.any(sent))and m[0x6fe]==int(np.sum(sent)),(f.name,i,j,m[0x6fd:0x6ff],np.sum(sent))
  got=m[0x540:0x560].astype(np.uint16)+256*(m[0x580:0x5a0].astype(np.uint16)-32);assert np.array_equal(ids[source],got[source]),(f.name,i,j,ids,got)
  assert np.all(m[0x580:0x5a0][sent]<32)
  assert bool(m[0x6f6])==(j in DS),(f.name,i,j,m[0x6f6])
  fine=1+h if min(u,25-u)<J['bands']else 0;assert m[0x6f5]==fine,(f.name,i,fine,m[0x6f5])
  if j in DS:
   assert not np.any(sent)
   z=m[0x300:0x390];rr=z[:128].astype(np.uint16)+256*np.unpackbits(z[128:],bitorder='little').astype(np.uint16);assert np.array_equal(rr,R[j]),(f.name,i,'delta physical decode')
   counts['delta_callbacks']+=1;counts['delta_native_decodes']+=int(m[0x6fb]!=0);counts['delta_cached_reuses']+=int(m[0x6fb]==0)
  assert all(np.array_equal(m[0x300+416+32*k:0x300+448+32*k][source],S[ids[source],15+k])for k in range(3)),(f.name,i,'local bottom bytes')
  b=old[i]
  for label,A in [('global_profile_misses',((m[0x540:0x560]!=b[0x540:0x560])|(m[0x580:0x5a0]!=b[0x580:0x5a0]))&sent),('global_meta_misses',(m[0x560:0x580]!=b[0x560:0x580])&sent),('global_bottom_misses',np.any(np.array([m[0x4a0+k*32:0x4c0+k*32]!=b[0x4a0+k*32:0x4c0+k*32]for k in range(3)]),axis=0)&sent)]:
   counts[label]+=int(A.sum())
   if A.any()and len(fail)<20:fail.append(dict(file=f.name,callback=i,state=j,error=label,columns=np.flatnonzero(A).tolist(),x=x,y=y,door=d))
  counts['local_callbacks']+=1;counts['adaptive_callbacks']+=bool(fine);counts['mixed_callbacks']+=bool(sent.any());counts['selected_rays']+=32;counts['live_global_rays']+=int(sent.sum());counts['local_source_rays']+=int(source.sum())
 out[f.stem]=counts
report=dict(per_route=out,first_mismatches=fail,totals={k:sum(t[k]for t in out.values())for k in next(iter(out.values()))})
print(json.dumps(report,indent=2));Path(a.out).write_text(json.dumps(report,indent=2));assert not fail
