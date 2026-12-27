"""V29 live global geometric sentinel. Source geometry compiler selects
one of 511 material strips, or ID511 meaning resolve the *original live*
global source ray for the actual camera phase/door. Never bake the
baseline screen. Joint source X-chain DP chooses shared per-ray sentinel/
local vocabulary against true source pixels and source residual motion.
Every legal source anchor/head direction independently compiled; no
held-out controller route or oracle assignment enters the ROM.
"""
import argparse,sys,json,hashlib,shutil
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from radial_source import FastWad
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('radial');p.add_argument('adaptive');p.add_argument('initial');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--workers',type=int,default=7);p.add_argument('--lambda-x',type=float,default=3.2);p.add_argument('--boundary-weight',type=float,default=2.0);p.add_argument('--rounds',type=int,default=2);p.add_argument('--excess',type=float,default=20.);p.add_argument('--baseline-ramp',type=float,default=40.);a=p.parse_args()
B=Path(a.radial);A=Path(a.adaptive);I0=Path(a.initial);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
J=json.load(open(A/'layout.json'));states=np.array(J['states_world']);oldgrid=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);I=np.load(I0/'ray-ids.npy');S=np.load(A/'profile-selectors.npy');Q=np.load(A/'profile-rgb.npy')[:511].astype(np.float32);N=len(states)
G=GlobalStrip(a.global_rom,a.global_build);old=np.load(B/'strips.npy',mmap_mode='r')
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
OFF=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);cos=np.cos(OFF*2*np.pi/256);g=(np.abs((OFF+128)%256-128)//8).clip(0,2);factors=[(float(cos[g==j].mean()),float((g==j).mean()))for j in range(3)]
def warp(v):
 o=np.zeros(v.shape,np.float32)
 for c,w in factors:
  yy=(np.arange(144)+.5-72)*c+71.5;xx=(np.arange(8)+.5-4)*c*c+3.5;yl=np.floor(yy).astype(int);xl=np.floor(xx).astype(int);yh=np.minimum(143,yl+1);xh=np.minimum(7,xl+1);f=(yy-yl)[None,:,None,None].astype(np.float32);h=(xx-xl)[None,None,:,None].astype(np.float32)
  z=v[:,yl,:,:].astype(np.float32)*(1-f)+v[:,yh,:,:].astype(np.float32)*f;o+=w*(z[:,:,xl,:]*(1-h)+z[:,:,xh,:]*h)
 return np.round(o).astype(np.uint8)
def init():
 global W
 W=FastWad(a.wad)
def one(q):
 i,x,y,d=q;v,*_=W.view_radial(x,y,int(d));return i,warp(v.reshape(144,128,8,3).transpose(1,0,2,3).copy())
SRC=np.empty((N,128,144,8,3),np.uint8);ORIG=np.empty_like(SRC);w=np.ones(N,np.float32);eligible=np.zeros(N,bool);tasks=[];anchors={}
for i,(x,y,d)in enumerate(states):
 u=int((x-1456)//8);v=int((-2432-y)//8);j=int(oldgrid[int(d),v,u]);xx=1456+(u+.5)*8
 if x==xx and j!=65535:SRC[i]=warp(old[j])
 else:tasks.append((i,x,y,d))
 q=G.appearances(x,y,int(d),np.arange(128)*2)
 if q is not None:
  ORIG[i]=np.clip(opt[np.arange(18)[None,:],G.cols[q]].reshape(128,144,8,3),0,255).astype(np.uint8);w[i]=np.clip((min(x-1456,1664-x)-4)/J['ramp'],0,1);eligible[i]=min(x-1456,1664-x)<=a.baseline_ramp
 else:ORIG[i]=0
 anchors.setdefault((y,d),[]).append(i)
with Pool(a.workers,initializer=init)as pool:
 for i,v in pool.imap(one,tasks,chunksize=2):SRC[i]=v
for i,(x,y,d)in enumerate(states):
 if G.appearances(x,y,int(d),np.arange(128)*2)is None:ORIG[i]=SRC[i]
print('source samples',N,'fresh',len(tasks),'sentinel-eligible',int(eligible.sum()),flush=True)
# Reserved sentinel never mistaken for a local art ID. Initial assignment
# comes from previous native compiler, not a matched route.
# Explicit true exterior anchor where local grid is absent. Exact
# baseline source selectors at nearest 4u-spaced physical center.
# Require continuity at both sides rather than only fit local neighbors.
# Exterior poses are geometric grid neighbors, independent of routes.
ext={}
Wext=FastWad(a.wad)
def outer(i,side):
 x,y,d=states[i];x0=x+side*4
 if not (x<1466 and side==-1 or x>1654 and side==1):return None
 ids=G.appearances(x0,y,int(d),np.arange(128)*2)
 if ids is None:return None
 g=np.clip(opt[np.arange(18)[None,:],G.cols[ids]].reshape(128,144,8,3),0,255).astype(np.uint8)
 b,*_=Wext.view_radial(x0,y,int(d));s=warp(b.reshape(144,128,8,3).transpose(1,0,2,3).copy())
 return g,s
for key,row in anchors.items():
 row=sorted(row,key=lambda j:states[j,0])
 for j,side in [(row[0],-1),(row[-1],1)]:
  v=outer(j,side)
  if v is not None:ext[j]=v
print('explicit exterior anchor rows',len(ext),flush=True)
qflat=Q.reshape(511,-1);F=qflat.T.copy();norm=(qflat*qflat).sum(1);dim=float(qflat.shape[1]);DQ=np.maximum(0,norm[:,None]+norm[None,:]-2*qflat@F)/dim
# Displaced old local codeword511 -> best physical nearest existing
# material profile. A source sentinel is a distinct future choice.
oldQ=np.load(A/'profile-rgb.npy')[511].astype(np.float32).reshape(-1);replacement=int(((qflat-oldQ)**2).sum(1).argmin());I[I==511]=511
def pred(i,ids):
 z=Q[np.minimum(ids,510)].copy();m=ids==511;z[m]=ORIG[i,m];return z
def report():
 m=[];g=[]
 for i in range(N):
  p=pred(i,I[i]);s=SRC[i].astype(np.float32);m.append(float(((p-s)**2).mean()));r=p-s
  x,y,d=states[i];js=[j for j in anchors[(y,d)]if 0<states[j,0]-x<=8]
  if js:
   j=min(js,key=lambda k:states[k,0]);g.append(float(((r-(pred(j,I[j])-SRC[j].astype(np.float32)))**2).mean()))
 n=np.sum(I==511,axis=1)
 return dict(source_pixel_MSE=float(np.mean(m)),x_neighbor_residual_MSE=float(np.mean(g)),sentinel_rows=int((n>0).sum()),all_sentinel_rows=int((n==128).sum()),sentinel_rays=int(n.sum()),mean_sentinel_rays_nonzero=float(n[n>0].mean())if np.any(n)else 0)
rep=[report()];print('before',rep[-1],flush=True)
H=np.arange(128)[:,None]
for rnd in range(a.rounds):
 prev=I.copy();un=[];nn=[]
 for i in range(N):
  R=SRC[i].reshape(128,-1).astype(np.float32);B0=ORIG[i].reshape(128,-1).astype(np.float32)
  # Real physical source cost, plus stronger preservation of original
  # geometry nearest each boundary, *not* a blended screen.
  U=((R*R).sum(1)[:,None]+norm[None]-2*R@F)/dim
  beta=a.boundary_weight*(1-w[i])**2
  if beta:U+=beta*((B0*B0).sum(1)[:,None]+norm[None]-2*B0@F)/dim
  v=np.mean((B0-R)**2,axis=1) if eligible[i] else np.full(128,1e9,np.float32)
  # Mild angular coherence from previous source residual. Sentinel
  # unary uses original per-ray geometry, not a global constant ID.
  rr=pred(i,prev[i])-SRC[i].astype(np.float32);T=(SRC[i].astype(np.float32)+.5*(np.roll(rr,1,axis=0)+np.roll(rr,-1,axis=0))).reshape(128,-1)
  U+=.13*((T*T).sum(1)[:,None]+norm[None]-2*T@F)/dim
  if eligible[i]:v+=.13*np.mean((B0-T)**2,axis=1)
  if i in ext:
   g0,s0=ext[i];target=g0.reshape(128,-1).astype(np.float32)+(R-s0.reshape(128,-1).astype(np.float32))
   b=np.mean((B0-target)**2,axis=1)
   d=((target*target).sum(1)[:,None]+norm[None]-2*target@F)/dim
   U+=a.excess*np.maximum(0,d-1.05*b[:,None])
  un.append(np.concatenate([U,v[:,None]],axis=1).astype(np.float32));nn.append(np.argpartition(U,15,axis=1)[:,:16].astype(np.uint16))
 for key,row in anchors.items():
  idx=sorted(row,key=lambda j:states[j,0]);chains=[];chain=[]
  for j in idx:
   if chain and states[j,0]-states[chain[-1],0]>8:chains.append(chain);chain=[]
   chain.append(j)
  if chain:chains.append(chain)
  for chain in chains:
   cand=[]
   for k,i in enumerate(chain):
    z=[nn[i],prev[i,:,None]]
    if eligible[i]:z.append(np.full((128,1),511,np.uint16))
    if k:z.append(nn[chain[k-1]][:,:4])
    if k+1<len(chain):z.append(nn[chain[k+1]][:,:4])
    cand.append(np.concatenate(z,axis=1))
   cost=un[chain[0]][H,cand[0]];back=[]
   for k in range(1,len(chain)):
    i,j=chain[k],chain[k-1];A0,B0=cand[k-1],cand[k];Al=np.minimum(A0,510);Bl=np.minimum(B0,510)
    ds=(SRC[i].astype(np.float32)-SRC[j].astype(np.float32)).reshape(128,-1);proj=ds@F/dim
    pair=DQ[Al[:,:,None],Bl[:,None,:]]-2*(proj[H,Bl][:,None,:]-proj[H,Al][:,:,None])+np.mean(ds*ds,axis=1)[:,None,None]
    # Dynamic exact-global fallback at either endpoint. No static
    # source-image approximation in the actual native sentinel path.
    if np.any(A0==511):
     T=ORIG[j].reshape(128,-1).astype(np.float32)+ds;U=((T*T).sum(1)[:,None]+norm[None]-2*T@F)/dim
     pair=np.where((A0==511)[:,:,None],U[H,Bl][:,None,:],pair)
    if np.any(B0==511):
     T=ORIG[i].reshape(128,-1).astype(np.float32)-ds;U=((T*T).sum(1)[:,None]+norm[None]-2*T@F)/dim
     pair=np.where((B0==511)[:,None,:],U[H,Al][:,:,None],pair)
    if np.any(A0==511)and np.any(B0==511):
     z=np.mean((ORIG[i].reshape(128,-1).astype(np.float32)-ORIG[j].reshape(128,-1).astype(np.float32)-ds)**2,axis=1);pair=np.where((A0==511)[:,:,None]&(B0==511)[:,None,:],z[:,None,None],pair)
    edge=min(states[i,0]-1456,1664-states[i,0],states[j,0]-1456,1664-states[j,0])
    # Fixed-world band incorporates internal displaced pop. Baseline
    # temporal error remains the same source-space quantity.
    if edge<a.baseline_ramp:
     b=np.mean((ORIG[i].reshape(128,-1).astype(np.float32)-ORIG[j].reshape(128,-1).astype(np.float32)-ds)**2,axis=1)
     pair=pair+a.excess*np.maximum(0,pair-1.05*b[:,None,None])
    lam=a.lambda_x*4/(states[i,0]-states[j,0]);Z=cost[:,:,None]+lam*pair;b=Z.argmin(1);back.append(b);cost=un[i][H,B0]+Z.min(1)
   z=cost.argmin(1);I[chain[-1]]=cand[-1][np.arange(128),z]
   for k in range(len(chain)-2,-1,-1):
    z=back[k][np.arange(128),z];I[chain[k]]=cand[k][np.arange(128),z]
 assert np.all(I[~eligible]!=511)
 rep.append(report());print('source sentinel DP',rnd,rep[-1],flush=True)
for k in ['grid.bin','profile-selectors.npy','profile-rgb.npy']:shutil.copyfile(A/k,O/k)
np.save(O/'ray-ids.npy',I)
J.update(boundary_excess_multiplier=a.excess,baseline_ramp=a.baseline_ramp,explicit_exterior_anchors=len(ext),live_geometric_sentinel=True,reserved_profile=511,replaced_old_local_511_with=replacement,source_eligible_rows=int(eligible.sum()),lambda_x=a.lambda_x,boundary_weight=a.boundary_weight,rounds=a.rounds,sentinel_reports=rep,physical_unique_rows=len(np.unique(I,axis=0)),rays_sha256=hashlib.sha256(I.tobytes()).hexdigest(),unchanged_dictionary=True)
(O/'layout.json').write_text(json.dumps(J,indent=2));print({k:v for k,v in J.items()if k!='states_world'},flush=True)
