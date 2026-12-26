"""Local geometry/portal-conditioned radial material-strip codebook.
Not a second frame atlas. Each legal 8u camera cell stores a compact index
per absolute ray heading; all screen views assemble shared column profiles
at runtime. Owner's original source WAD, no music."""
import argparse, sys,math,json,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from sklearn.cluster import MiniBatchKMeans
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from radial_source import FastWad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('rom');p.add_argument('out');p.add_argument('--workers',type=int,default=7);a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
# 8-unit grid, snapped to cell centers. Two door variants only for west
# approach, where closed-gate collision can actually reach. The other
# door flags select untouched global draw instead of a false aperture.
X0,Y0=1456,-2432;NX,NY=26,16;STEP=8
W=FastWad(a.wad);A=[];B=[]
for j,k,fl,sp,tag,s1,s2 in W.lines:
 if s2==65535 or fl&1:A.append(W.vertices[j]);B.append(W.vertices[k])
A=np.asarray(A,float);D=np.asarray(B,float)-A;DD=np.maximum(1,(D*D).sum(1))
def legal(x,y,d):
 sec=W.sector(x,y)
 if sec not in (2,3,4,0,7):return False
 if not d and sec not in (2,3):return False
 if not d and x>=1536:return False
 q=np.array([x,y]);t=np.clip(((q-A)*D).sum(1)/DD,0,1)
 return np.linalg.norm(q-(A+t[:,None]*D),axis=1).min()>=6
states=[];lookup=np.full((2,NY,NX),65535,np.uint16)
for d in range(2):
 for j in range(NY):
  for i in range(NX):
   x=X0+(i+.5)*STEP;y=Y0-(j+.5)*STEP
   if legal(x,y,d):
    lookup[d,j,i]=len(states);states.append((x,y,d))
print('states',len(states),flush=True)
# Bound before expensive rendering. 512 IDs / 9bit 128 rays per state,
# 144 bytes fixed; 8k bank holds 56 rows with no crossing.
BUDGET=10*56;assert len(states)<=BUDGET,(len(states),BUDGET)
lookup.tofile(O/'grid.bin')
meta=dict(grid=[NX,NY],origin=[X0,Y0],cell=STEP,states=states,physical_rows=len(states),grid_bytes=lookup.nbytes,logical_ray_index_bytes=len(states)*144,profile_codebook_bytes=512*18,logical_rgb_bytes=len(states)*128*144*8*3,native_index_banks=math.ceil(len(states)/56),note='128 absolute headings, independent two-state original source door, 512 shared radial column profiles. True gameplay collision and other door state stay in existing main renderer.')
(O/'layout.json').write_text(json.dumps(meta,indent=2))
def init():
 global W
 W=FastWad(a.wad)
def one(s):
 im,*_=W.view_radial(*s)
 return im.reshape(144,128,8,3).transpose(1,0,2,3).copy()
cache=O/'strips.npy'
if not cache.exists():
 Z=np.lib.format.open_memmap(cache,mode='w+',dtype='uint8',shape=(len(states),128,144,8,3))
 with Pool(a.workers,initializer=init)as pool:
  for i,v in enumerate(pool.imap(one,states,chunksize=2)):
   Z[i]=v
   if (i+1)%32==0:print('radial states',i+1,'/',len(states),flush=True)
 Z.flush()
Z=np.load(cache,mmap_mode='r').reshape(-1,144,8,3)
# Source geometry columns are learned in real RGB. Compression uses
# 2x2 mean cells per 8x8 patch, preserving depth/color layout and major
# physical edges; exact per-row CHR selector selected for each cluster mean.
N=len(Z);F=np.empty((N,18*4*3),np.float32)
for i in range(0,N,1024):
 v=Z[i:i+1024].astype(np.float32).reshape(-1,18,2,4,2,4,3)
 F[i:i+1024]=v.mean((3,5)).reshape(-1,18*4*3)
K=512
C=MiniBatchKMeans(n_clusters=K,random_state=27001,n_init=1,max_iter=80,batch_size=2048,reassignment_ratio=.001).fit(F)
ids=C.predict(F);counts=np.bincount(ids,minlength=K)
# Average actual raw source strips, then choose best legal fixed-CHR
# selector per row; all global tile bytes remain unmodified.
mean=np.zeros((K,144,8,3),np.float64)
for j in range(0,N,1024):np.add.at(mean,ids[j:j+1024],Z[j:j+1024])
mean=(mean/np.maximum(1,counts)[:,None,None,None]).astype(np.float32)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.rom).read_bytes()[16+1048576:];pat=np.empty((18,62,8,8),np.uint8)
for r in range(18):
 for b in range(62):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16]
  pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,248,8,8,3)
A=mean.reshape(K,18,192).transpose(1,0,2);B=opt.reshape(18,248,192)
dist=(A*A).sum(2)[:,:,None]+(B*B).sum(2)[:,None,:]-2*A@B.transpose(0,2,1)
v=dist.argmin(2).T;selector=(v//62*64+v%62).astype(np.uint8)
np.save(O/'profile-selectors.npy',selector);np.save(O/'ray-ids.npy',ids.astype(np.uint16).reshape(len(states),128));np.save(O/'profile-rgb.npy',opt[np.arange(18)[None,:],v].reshape(K,144,8,3).astype(np.uint8))
err0=0.;n0=0
for j in range(0,N,1024):
 q=opt[np.arange(18)[None,:],v[ids[j:j+1024]]].reshape(-1,144,8,3)
 err0+=((q-Z[j:j+1024])**2).sum();n0+=q.size
meta.update(cluster_count=K,nonempty=int((counts>0).sum()),source_training_mse=float(err0/n0),bytes_per_profile=18,codebook_sha256=hashlib.sha256(selector.tobytes()).hexdigest())
(O/'layout.json').write_text(json.dumps(meta,indent=2));print(json.dumps({k:v for k,v in meta.items()if k!='states'},indent=2),flush=True)
