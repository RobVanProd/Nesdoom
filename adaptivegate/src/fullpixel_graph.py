"""V28B: actual pixel-space source-aligned residual assignment with the
same 512 native material columns. Source patches are composed from
original WAD geometry at all adaptive compass headings, not captured
controller routes. Model the known screen-relative perspective factor
by averaging the native FOV's physical projection of each radial strip.
Explicit neighboring source residuals in full 8x144 RGB, including
exact original global boundary residuals; no new art/mapper/host draw.
"""
import argparse,sys,json,math,hashlib,shutil
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from radial_source import FastWad
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('radial');p.add_argument('adaptive');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--workers',type=int,default=7);p.add_argument('--lambda-x',type=float,default=2.4);p.add_argument('--sweeps',type=int,default=4);p.add_argument('--warp',type=float,default=1.0);p.add_argument('--chain-dp',action='store_true');p.add_argument('--start-ids',default='');a=p.parse_args()
B=Path(a.radial);A=Path(a.adaptive);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
J=json.load(open(A/'layout.json'));states=np.array(J['states_world']);grid=np.fromfile(A/'grid.bin',np.uint16).reshape(2,16,26,2);oldgrid=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);I=np.load(a.start_ids)if a.start_ids else np.load(A/'ray-ids.npy');S=np.load(A/'profile-selectors.npy');Q=np.load(A/'profile-rgb.npy').astype(np.float32)
G=GlobalStrip(a.global_rom,a.global_build);old=np.load(B/'strips.npy',mmap_mode='r');N=len(states)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
# Weighted representative of the actual native column offsets: do not
# fit to yaw zero. Source perspective t_radial*cos(off), horizontal
# texel spacing cos^2(off), measured same per-screen ray offset table.
OFF=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);cos=np.cos(OFF*2*np.pi/256);g=(np.abs((OFF+128)%256-128)//8).clip(0,2);factors=[(float(cos[g==j].mean()),float((g==j).mean()))for j in range(3)]
print('actual FOV cosine representative',factors,flush=True)
def warp(v):
 if not a.warp:return v
 o=np.zeros(v.shape,np.float32)
 for c,w in factors:
  c=1-(1-c)*a.warp
  yy=(np.arange(144)+.5-72)*c+71.5;xx=(np.arange(8)+.5-4)*c*c+3.5;yl=np.floor(yy).astype(int);xl=np.floor(xx).astype(int);yh=np.minimum(143,yl+1);xh=np.minimum(7,xl+1);f=(yy-yl)[None,:,None,None].astype(np.float32);h=(xx-xl)[None,None,:,None].astype(np.float32)
  z=v[:,yl,:,:].astype(np.float32)*(1-f)+v[:,yh,:,:].astype(np.float32)*f
  o+=w*(z[:,:,xl,:]*(1-h)+z[:,:,xh,:]*h)
 return np.round(o).astype(np.uint8)
def init():
 global W
 W=FastWad(a.wad)
def one(q):
 i,x,y,d=q;v,*_=W.view_radial(x,y,int(d));return i,warp(v.reshape(144,128,8,3).transpose(1,0,2,3).copy())
# Source data for all independent actual positions. Stored solely as
# temporary compiler pixel targets (radial strips, no emitted frames).
SRC=np.empty((N,128,144,8,3),np.uint8);ORIG=np.empty_like(SRC);tasks=[];anchors={};w=np.ones(N,np.float32)
for i,(x,y,d)in enumerate(states):
 u=int((x-1456)//8);v=int((-2432-y)//8);j=int(oldgrid[int(d),v,u]);xx=1456+(u+.5)*8
 if x==xx and j!=65535:SRC[i]=warp(old[j])
 else:tasks.append((i,x,y,d))
 q=G.appearances(x,y,int(d),np.arange(128)*2)
 if q is not None:
  ORIG[i]=np.clip(opt[np.arange(18)[None,:],G.cols[q]].reshape(128,144,8,3),0,255).astype(np.uint8)
  w[i]=np.clip((min(x-1456,1664-x)-4)/J['ramp'],0,1)
 else:ORIG[i]=0
 anchors.setdefault((y,d),[]).append(i)
with Pool(a.workers,initializer=init)as pool:
 for i,v in pool.imap(one,tasks,chunksize=2):SRC[i]=v
for i,(x,y,d)in enumerate(states):
 if G.appearances(x,y,int(d),np.arange(128)*2)is None:ORIG[i]=SRC[i]
print('source samples',N,'fresh',len(tasks),flush=True)
# Actual neighboring physical positions; for source-continuity penalty,
# prioritize x because the original gate portals' normal is the x-axis.
# Include y and angle neighbors, no assumption of specific input route.
rowmap={tuple(v):i for i,v in enumerate(states)};nbr=[]
for i,(x,y,d)in enumerate(states):
 n=[]
 for dx in (-1,1):
  q=[(abs(states[j,0]-x),j)for j in anchors[(y,d)]if (states[j,0]-x)*dx>0 and abs(states[j,0]-x)<=8]
  if q:n.append((min(q)[1],1.0))
 for dy in (-8,8):
  # Nearest source-valid x at adjacent world y, same door state.
  q=[(abs(states[j,0]-x),j)for j in anchors.get((y+dy,d),[])if abs(states[j,0]-x)<=4]
  if q:n.append((min(q)[1],.25))
 nbr.append(n)
# Candidate pixel residuals, exact native palette codebook. Use chunked
# float32 matrix multiply, deterministic with fixed BLAS thread setting.
F=Q.reshape(512,-1).copy();norm=(F*F).sum(1);F=F.T.copy()
def nearest(T):
 Z=T.reshape(128,-1).astype(np.float32)
 D=(Z*Z).sum(1)[:,None]+norm[None]-2*Z@F
 return D.argmin(1).astype(np.uint16)
def residual(i):return Q[I[i]]-SRC[i].astype(np.float32)
def data(i):
 return SRC[i].astype(np.float32)*w[i]+ORIG[i].astype(np.float32)*(1-w[i])
def report():
 # Measure source target and real neighboring full-pixel residuals.
 m=[];g=[]
 for i in range(N):
  e=Q[I[i]]-data(i);m.append(float((e*e).mean()));r=residual(i)
  for j,ww in nbr[i]:
   if ww==1 and i<j:g.append(float(((r-residual(j))**2).mean()))
 return dict(pixel_blended_MSE=float(np.mean(m)),source_x_neighbor_residual_MSE=float(np.mean(g)))
rep=[report()];print('before',rep[-1],flush=True)
# All positions in gate-local renderer, but no expansion beyond the
# fixed source map region or dictionary. More source pressure in
# interior; boundary must remain tied to global source-aligned residual.
if not a.chain_dp:
 for sweep in range(a.sweeps):
  order=sorted(range(N),key=lambda i:(states[i,2],states[i,1],states[i,0]),reverse=bool(sweep&1))
  for i in order:
   x=states[i,0];T=data(i);R=SRC[i].astype(np.float32);rr=np.zeros_like(T);n=0.
   for j,b in nbr[i]:rr+=b*residual(j);n+=b
   q=residual(i);rr+=.18*(np.roll(q,1,axis=0)+np.roll(q,-1,axis=0));n+=.36
   # Actual global renderer provides residual boundary, not arbitrary
   # screen crossfade. The closest source anchor keeps that reference.
   if min(x-1456,1664-x)<=6:
    rr+=2*(ORIG[i].astype(np.float32)-R);n+=2
   lam=a.lambda_x*(.45 if w[i]>=1 else 1.)
   I[i]=nearest((T+lam*(R+rr/max(.001,n)))/(1+lam))
  rep.append(report());print('sweep',sweep,rep[-1],flush=True)
else:
 # Exact min-cost chain among a per-node candidate vocabulary. For
 # every legal source row Y and each closed/open gate state, score
 # the full native RGB residual change along adjacent source X
 # anchors, for every one of 128 world headings. No input route.
 # A profile at i has residual Q[id_i]-S_i. Pairwise cost optimized
 # by dynamic program, rather than local graph sweeps. Use nearest
 # unary candidates + prior/neighbor best, explicit global edge
 # residual and mild other-axis regularity.
 K=16
 qflat=Q.reshape(512,-1)
 DQ=np.maximum(0,norm[:,None]+norm[None,:]-2*qflat@qflat.T)/qflat.shape[1]
 pix=float(qflat.shape[1])
 for sw in range(a.sweeps):
  prev=I.copy()
  nn=[];un=[]
  for i in range(N):
   T=data(i);Z=T.reshape(128,-1)
   U=((Z*Z).sum(1)[:,None]+norm[None]-2*Z@F)/pix
   # Other-axis source residual is a soft constraint, x is solved globally.
   q=Q[prev[i]]-SRC[i].astype(np.float32)
   rr=.12*(np.roll(q,1,axis=0)+np.roll(q,-1,axis=0));n=.24
   for j,b in nbr[i]:
    if b<1:rr+=b*(Q[prev[j]]-SRC[j].astype(np.float32));n+=b
   other=(SRC[i].astype(np.float32)+rr/max(.001,n)).reshape(128,-1)
   U+=.18*((other*other).sum(1)[:,None]+norm[None]-2*other@F)/pix
   # Exact global residual boundary, nearest local anchor at physical
   # first 4u after original renderer. Independent geometry, no
   # artificial switch point or held-out path choices.
   if min(states[i,0]-1456,1664-states[i,0])<=6:
    Z=ORIG[i].reshape(128,-1).astype(np.float32);edge=((Z*Z).sum(1)[:,None]+norm[None]-2*Z@F)/pix
    U+=2.0*edge
   un.append(U.astype(np.float32))
   top=np.argpartition(U,K-1,axis=1)[:,:K]
   nn.append(top.astype(np.uint16))
  # Use source rows sorted in world X, separate whenever there is a
  # source wall/gap. Every possible heading solved over that chain.
  H=np.arange(128)[:,None]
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
     if k:z.append(nn[chain[k-1]][:,:4])
     if k+1<len(chain):z.append(nn[chain[k+1]][:,:4])
     cand.append(np.concatenate(z,axis=1))
    # Candidates may repeat but each index still represents exact
    # material codeword. Costs are real pixel means.
    cost=un[chain[0]][H,cand[0]];back=[]
    for k in range(1,len(chain)):
     i,j=chain[k],chain[k-1];A0,B0=cand[k-1],cand[k]
     ds=(SRC[i].astype(np.float32)-SRC[j].astype(np.float32)).reshape(128,-1)
     proj=ds@F/pix
     pair=DQ[A0[:,:,None],B0[:,None,:]] -2*(proj[H,B0][:,None,:]-proj[H,A0][:,:,None])
     # ||ds||^2 constant for a state pair; irrelevant to minimizer.
     lam=a.lambda_x*4/(states[i,0]-states[j,0])
     V=cost[:,:,None]+lam*pair
     b=V.argmin(1);back.append(b);cost=un[i][H,B0]+V.min(1)
    z=cost.argmin(1);I[chain[-1]]=cand[-1][np.arange(128),z]
    for k in range(len(chain)-2,-1,-1):
     z=back[k][np.arange(128),z];I[chain[k]]=cand[k][np.arange(128),z]
  rep.append(report());print('chain DP',sw,rep[-1],flush=True)
for k in ['grid.bin','profile-selectors.npy','profile-rgb.npy']:shutil.copyfile(A/k,O/k)
np.save(O/'ray-ids.npy',I)
J.update(fullpixel_assignment=True,chain_DP=a.chain_dp,lambda_x=a.lambda_x,sweeps=a.sweeps,projection_average=factors,warp=a.warp,fullpixel_reports=rep,physical_unique_rows=len(np.unique(I,axis=0)),unchanged_dictionary=True,rays_sha256=hashlib.sha256(I.tobytes()).hexdigest())
(O/'layout.json').write_text(json.dumps(J,indent=2));print({k:v for k,v in J.items()if k!='states_world'},flush=True)
