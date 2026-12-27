"""V28 source-world adaptive gate transition: reuse the frozen V27
single material vocabulary. Source geometry at 4u X anchors only where
renderer transition occurs; 8u cells elsewhere. No captured controller
path or full frames. Exact global path is retained at the outer 4u bands.
Fit source-world transition strips against the live-compatible global
ray vocabulary, then measure real storage and neighboring residuals.
"""
import argparse,sys,json,hashlib,math
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from radial_source import FastWad
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base_radial');p.add_argument('feather');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--workers',type=int,default=7);p.add_argument('--bands',type=int,default=3);p.add_argument('--smooth',type=float,default=.45);p.add_argument('--ramp',type=float,default=24.);a=p.parse_args();B=Path(a.base_radial);F=Path(a.feather);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
J=json.load(open(B/'layout.json'));oldstates=J['states'];grid0=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);oldids=np.load(F/'ray-ids.npy')
V=np.load(F/'profile-selectors.npy');Q=np.load(F/'profile-rgb.npy').astype(np.float32);G=GlobalStrip(a.global_rom,a.global_build)
# Original actual palette average of two independent stock cores.
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
def feat(X):
 X=X.astype(np.float32)
 return X.reshape(-1,18,2,4,2,4,3).mean((3,5)).reshape(len(X),-1)
CF=feat(Q);norm=(CF*CF).sum(1)
# Source legal test as V27, independent WAD walls. Some original coarse
# cells near a slanted wall have an invalid half; leave that half global.
W=FastWad(a.wad);WA=[];WB=[]
for j,k,fl,sp,tag,s1,s2 in W.lines:
 if s2==65535 or fl&1:WA.append(W.vertices[j]);WB.append(W.vertices[k])
WA=np.asarray(WA,float);WD=np.asarray(WB,float)-WA;den=np.maximum(1,(WD*WD).sum(1))
def legal(x,y,d):
 sec=W.sector(x,y)
 if sec not in (2,3,4,0,7):return False
 if not d and (sec not in (2,3)or x>=1536):return False
 q=np.array([x,y]);t=np.clip(((q-WA)*WD).sum(1)/den,0,1)
 return np.linalg.norm(q-(WA+t[:,None]*WD),axis=1).min()>=6
# Map each coarse cell + live FX half to a state. Original interior
# states use the exact frozen codeword row. Outer half stays global.
states=[];lookup=np.full((2,16,26,2),65535,np.uint16);tasks=[];old_row=[];sampled=[]
for d,y,x in np.argwhere(grid0!=65535):
 j=int(grid0[d,y,x]);xx,yy,dd=oldstates[j];assert dd==d
 edge=min(x,25-x)
 if edge>=a.bands:
  k=len(states);states.append((xx,yy,int(d)));lookup[d,y,x,:]=k;old_row.append(oldids[j]);sampled.append(False)
 else:
  for h in (0,1):
   # Exactly the original renderer where entering/leaving the overlap.
   if (x==0 and h==0)or(x==25 and h==1):continue
   sx=xx-2+4*h
   if not legal(sx,yy,int(d)):continue
   k=len(states);states.append((sx,yy,int(d)));lookup[d,y,x,h]=k;old_row.append(oldids[j]);sampled.append(True);tasks.append((k,sx,yy,int(d)))
old_row=np.asarray(old_row,np.uint16);sampled=np.asarray(sampled,bool);states=np.asarray(states);assert len(states)<65535
print('states',len(states),'new geometry samples',len(tasks),'unchanged interior',int((~sampled).sum()),flush=True)
# Render all new physical anchors from original source. Store *features*
# only; no full-view atlas and no additional generated pixels retained.
def init():
 global W
 W=FastWad(a.wad)
def one(t):
 k,x,y,d=t;im,*_=W.view_radial(x,y,d)
 v=im.reshape(144,128,8,3).transpose(1,0,2,3).copy()
 return k,feat(v)
src=np.empty((len(states),128,CF.shape[1]),np.float32);orig=src.copy();targets=src.copy();weights=np.ones(len(states),np.float32)
# Interior source features already calculated from original WAD samples.
raw=np.load(B/'strips.npy',mmap_mode='r')
for i,(x,y,d)in enumerate(states):
 if not sampled[i]:
  ix=int((x-1456)//8);iy=int((-2432-y)//8);j=int(grid0[int(d),iy,ix]);src[i]=feat(raw[j])
with Pool(a.workers,initializer=init)as pool:
 for k,v in pool.imap(one,tasks,chunksize=2):src[k]=v
for i,(x,y,d)in enumerate(states):
 g=G.appearances(x,y,int(d),np.arange(128)*2)
 if g is not None:
  orig[i]=feat(opt[np.arange(18)[None,:],G.cols[g]].reshape(128,144,8,3))
  weights[i]=float(np.clip((min(x-1456,1664-x)-4)/a.ramp,0,1))
 else:orig[i]=src[i];weights[i]=1.
 targets[i]=orig[i]*(1-weights[i])+src[i]*weights[i]
# Keep the old output where the geometry sampling was not changed.
I=old_row.copy()
def fit(i,T):
 dd=(T*T).sum(1)[:,None]+norm[None]-2*T@CF.T
 return dd.argmin(1).astype(np.uint16)
for i in np.flatnonzero(sampled): I[i]=fit(i,targets[i])
# Source aligned residual continuity: neighbors are actual 4u/8u world
# samples, not screen column or controller route order. The outer edge
# adjacent exact global path is an explicit residual boundary condition.
rows={tuple(v):i for i,v in enumerate(states)}
nbr=[]
for i,(x,y,d)in enumerate(states):
 nn=set()
 for dx,dy in [(4,0),(-4,0),(6,0),(-6,0),(8,0),(-8,0),(0,8),(0,-8)]:
  j=rows.get((x+dx,y+dy,d))
  if j is not None:nn.add(j)
 # Retain nearest neighbors per physical direction, rather than wiring
 # through intervening anchors. Both axes and both gate states separate.
 nn=sorted(nn,key=lambda j:np.linalg.norm(states[j,:2]-states[i,:2]))
 xx=[];ss=set()
 for j in nn:
  e=states[j,:2]-states[i,:2];k=(int(np.sign(e[0])),int(np.sign(e[1])))
  if k not in ss:ss.add(k);xx.append(j)
 nbr.append(xx)
def report(I):
 pred=CF[I];res=pred-src;eligible=np.flatnonzero(sampled);errs=[]
 for i in eligible:
  for j in nbr[i]:errs.append(float(((res[i]-res[j])**2).mean()))
  errs.append(float(((res[i]-np.roll(res[i],1,axis=0))**2).mean()))
 return dict(transition_blend_MSE=float(((pred[eligible]-targets[eligible])**2).mean()),neighbor_residual_MSE=float(np.mean(errs)),distinct_rows=len(np.unique(I,axis=0)))
reports=[report(I)]
for sweep in range(3):
 R=CF[I]-src;Z=I.copy()
 for i in np.flatnonzero(sampled):
  rr=.25*(np.roll(R[i],1,axis=0)+np.roll(R[i],-1,axis=0));n=.5
  for j in nbr[i]:rr+=R[j];n+=1
  if min(states[i,0]-1456,1664-states[i,0])<=6:
   # Preserve exact-global residual near the outer 4u boundary.
   rr+=2*(orig[i]-src[i]);n+=2
  T=(targets[i]+a.smooth*(src[i]+rr/n))/(1+a.smooth)
  Z[i]=fit(i,T)
 I=Z;reports.append(report(I));print('sweep',sweep,reports[-1],flush=True)
# Exact same stationary state may alias; deduplicate native rows. No
# change to the shared material codebook or global artwork at all.
np.save(O/'ray-ids.npy',I);np.save(O/'profile-selectors.npy',V);np.save(O/'profile-rgb.npy',Q.astype(np.uint8));lookup.tofile(O/'grid.bin')
rec=np.unique(I,axis=0);stats=dict(states=len(states),adaptive_samples=int(sampled.sum()),unchanged_interior_rows=int((~sampled).sum()),physical_unique_rows=len(rec),required_slots=len(rec),capacity_slots=560,packed_index_bytes=len(rec)*144,geometry_x_step=4,interior_step=8,heading_count=128,shared_profile_count=512,profiles_SHA256=hashlib.sha256(V.tobytes()).hexdigest(),source_dynamic_states=2,ramp=a.ramp,smooth=a.smooth,bands=a.bands,source_graph_reports=reports,source_outer_exact_global_width_units=4,states_world=states.tolist(),note='Adaptive geometry/material radial profiles. Independent source wall/portal rays, no stored complete views or controller path. Constant old codebook, only local position rows.' )
(O/'layout.json').write_text(json.dumps(stats,indent=2));print({k:v for k,v in stats.items()if k!='states_world'},flush=True)
