"""Full matched completed-tick native plane selector audit.
Reconstruct physical upper ROM strip independently, then use actual
G-profile RAM and original profile bank to predict sparse common
plane output. The separate actual RGB gate recaptures native PPU
raster (not just predicted bytes). Bottom selectors read actual RAM.
"""
import argparse,csv,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('proof');p.add_argument('rom');p.add_argument('layout');p.add_argument('vocab');p.add_argument('parentbuild');p.add_argument('out');a=p.parse_args();Q=Path(a.proof);ROM=Path(a.rom).read_bytes();L=json.load(open(a.layout));C=np.load(Path(a.vocab)/'columns.npy');G=np.load(Path(a.parentbuild)/'columns.npy');cat=np.load(Path(a.parentbuild)/'categories.npy');rr=np.arange(18)[:,None];pb=16+L['g_profile_bank']*8192;P=np.frombuffer(ROM[pb:pb+8192],np.uint8).reshape(32,256)
def completed(z):
 out={};last=-1
 for i,v in enumerate(z):
  if v['mode']=='1'and v['sim']==v['pub']and v['pub']!=last:out[int(v['sim'])]=i
  last=v['pub']
 return out
report={}
for core in ('pilot','fce'):
 z=list(csv.DictReader(open(Q/f'long-{core}.csv')));b=list(csv.DictReader(open(Q/f'matched-{core}-control.csv')));zi=completed(z);bi=completed(b);R=np.fromfile(Q/f'long-{core}-ram.bin',np.uint8).reshape(-1,2048);B=np.fromfile(Q/f'matched-{core}-control-ram.bin',np.uint8).reshape(-1,2048);count=collections.Counter();errors=[]
 for tick in sorted(zi.keys()&bi.keys()):
  i,j=zi[tick],bi[tick];r=R[i];g=B[j]
  assert all(z[i][k]==b[j][k]for k in ('x','y','yaw','doors','hp','ammo','shots','frags','mode'))
  cid=r[0x540:0x560].astype(np.uint16)+256*r[0x580:0x5a0].astype(np.uint16);base=C[cid,:18].T.copy();sourceCat=cat[rr,base&63];gcid=g[0x540:0x560].astype(np.uint16)+256*g[0x580:0x5a0].astype(np.uint16);gs=G[gcid].T.copy();gs[15:]=g[0x4a0:0x500].reshape(3,32);gc=cat[rr,gs&63];x=base.copy();gp=r[0x5a0:0x5c0];expectedMask=C[cid,18].copy();allPhysical=0
  for c,k in enumerate(cid):
   m=int(gp[c]);fl=int(P[22,m])+256*int(P[23,m]);ce=int(P[24,m])+256*int(P[25,m])
   for y in range(15):
    ck=sourceCat[y,c]
    if (ck==1 and fl>>y&1)or(ck==2 and ce>>y&1):x[y,c]=P[y,m]
    # Actual old G physical plane id parity independently.
    if gc[y,c] in (1,2):count['G_profile_plane_values']+=1;count['G_profile_plane_values_exact']+=int(P[y,m]==gs[y,c] and ((fl if gc[y,c]==1 else ce)>>y&1))
   for y,zbit in [(16,16),(17,32)]:
    if sourceCat[y,c]==1 and ((int(P[27,m])>>(2*(y-15)))&3)==1:expectedMask[c]=(int(expectedMask[c])&~zbit)|(int(P[28,m])&zbit)
  x[15:]=r[0x4a0:0x500].reshape(3,32);xc=cat[rr,x&63]
  count['actual_matched_completed_views']+=1;count['physical_columns']+=32;count['native_unsupported_views']+=int(r[0x493]!=0);count['expected_phase_masks_exact']+=int((expectedMask==r[0x560:0x580]).sum())
  count['physical_wall_tiles']+=int((sourceCat==3).sum());count['physical_wall_changes']+=int(((sourceCat==3)&(x!=base)).sum());count['category_changes']+=int((sourceCat!=xc).sum())
  for k,tag in [(1,'floor'),(2,'ceiling')]:
   mask=(sourceCat==k)&(gc==k);count['common_'+tag+'_tiles']+=int(mask.sum());diff=(x!=gs)&mask;count['common_'+tag+'_differences']+=int(diff.sum());count['upper_'+tag+'_delta_writes']+=int(((x[:15]!=base[:15])&mask[:15]).sum())
   if diff.any()and len(errors)<5:errors.append(dict(tick=tick,category=tag,positions=np.argwhere(diff).tolist()[:8]))
 report[core]=dict(count,examples=errors)
Path(a.out).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
