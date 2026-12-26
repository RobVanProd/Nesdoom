"""Source-aligned spatial residual graph, not route-specific fitting.
Lock exact 256-heading boundary profiles; choose from the same 512
already compiled material columns in the transition band. Minimize
pixel-feature distortion to the spatial blend target plus residual
variation across *every legal neighboring camera cell and heading*.
No CPU work, memory or new pixels at runtime."""
import argparse,json,shutil,hashlib
from pathlib import Path
import numpy as np
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('current');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--smooth',type=float,default=1.5);p.add_argument('--sweeps',type=int,default=4);a=p.parse_args()
S=Path(a.source);B=Path(a.current);O=Path(a.out);O.mkdir(exist_ok=True)
G=GlobalStrip(a.global_rom,a.global_build);J=json.load(open(B/'layout.json'));states=np.asarray(J['states']);R=np.load(S/'strips.npy',mmap_mode='r');D=np.load(B/'profile-rgb.npy');I=np.load(B/'ray-ids.npy').astype(np.int32);E=np.load(B/'edge-ids.npy');grid=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26)
# Feature exactly same for source, every native codeword and old appearance.
def feat(X):
 X=X.astype(np.float32);f=X.reshape(-1,18,2,4,2,4,3).mean((3,5)).reshape(len(X),-1)
 V=X.reshape(-1,18,64,3);blue=np.maximum(0,V[:,:,:,2]-np.maximum(V[:,:,:,0],V[:,:,:,1])).mean(2);warm=np.maximum(0,V[:,:,:,0]-np.maximum(V[:,:,:,1],V[:,:,:,2])).mean(2)
 return np.concatenate([f,2*blue,2*warm],axis=1)
CF=feat(D);CS=(CF*CF).sum(1);F=np.stack([feat(z)for z in R]);weights=[];globalids=[]
# Match actual native palette from previous core-conformance audit.
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
Bf=F.copy();idx=np.zeros((len(states),4),np.int32)-1
for i,(x,y,d)in enumerate(states):
 w=np.clip((min(x-1456,1664-x)-4)/float(J['transition_feather_units']),0,1);q=G.appearances(x,y,int(d),np.arange(128)*2)
 if q is None:w=1.
 weights.append(w)
 if w<1:Bf[i]=F[i]*w+feat(opt[np.arange(18)[None,:],G.cols[q]].reshape(128,144,8,3))*(1-w)
 xx=int((x-1456)//8);yy=int((-2432-y)//8)
 for j,(dx,dy)in enumerate(((1,0),(-1,0),(0,1),(0,-1))):
  u,v=xx+dx,yy+dy
  if 0<=u<26 and 0<=v<16 and grid[int(d),v,u]!=65535:idx[i,j]=int(grid[int(d),v,u])
weights=np.array(weights)
eligible=np.where((weights>0)&(weights<1))[0]
# Preserve all interior exact source assignments and boundary even/odd.
def energy(ids):
 pred=CF[ids];res=pred-F;rgb=float(((pred[eligible]-Bf[eligible])**2).mean());e=[]
 for i in eligible:
  for j in idx[i]:
   if j>=0:e.append(float(((res[i]-res[j])**2).mean()))
  e.append(float(((res[i]-np.roll(res[i],1,axis=0))**2).mean()))
 return dict(blend_feature_mse=rgb,neighbor_source_residual_mse=float(np.mean(e)))
before=energy(I);reports=[before]
for k in range(a.sweeps):
 pred=CF[I];res=pred-F;Q=I.copy()
 for i in eligible:
  rr=np.zeros_like(res[i]);n=0.
  for j in idx[i]:
   if j>=0:rr+=res[j];n+=1
  rr+=.5*(np.roll(res[i],1,axis=0)+np.roll(res[i],-1,axis=0));n+=1
  T=(Bf[i]+a.smooth*(F[i]+rr/n))/(1+a.smooth)
  dd=(T*T).sum(1)[:,None]+CS[None]-2*T@CF.T
  Q[i]=dd.argmin(1)
 I=Q;reports.append(energy(I));print(k,reports[-1],flush=True)
for k in ['edge-ids.npy','edge-meta.bin','grid.bin','profile-rgb.npy','profile-selectors.npy']:shutil.copyfile(B/k,O/k)
np.save(O/'ray-ids.npy',I.astype(np.uint16))
J.update(transition_graph=dict(smooth=a.smooth,sweeps=a.sweeps,eligible_states=len(eligible),fixed_boundary_states=int((weights==0).sum()),all_reports=reports,original_codebook_unchanged=True,new_ray_table_sha256=hashlib.sha256(I.astype(np.uint16).tobytes()).hexdigest()))
(O/'layout.json').write_text(json.dumps(J,indent=2));print(J['transition_graph'])
