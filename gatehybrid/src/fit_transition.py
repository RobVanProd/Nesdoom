"""Source-world edge-conditioned material blending, not a temporal fade.
Exact original global radial strips reserved at the first/last 8u cells.
Interior source geometry retains independent shared profiles; intermediate
cells use spatially weighted color targets and the same 512 selectors.
No runtime per-frame dual-render, path knowledge or extra mapper cost.
"""
import argparse,sys,json, numpy as np,hashlib
from pathlib import Path
from sklearn.cluster import MiniBatchKMeans
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('radial');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--feather',type=float,default=24.);p.add_argument('--chroma',type=float,default=0.0);a=p.parse_args();B=Path(a.radial);O=Path(a.out);O.mkdir(exist_ok=True)
G=GlobalStrip(a.global_rom,a.global_build);J=json.load(open(B/'layout.json'));states=np.asarray(J['states']);R=np.load(B/'strips.npy',mmap_mode='r');N=len(states)*128
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16]
  pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
# Exact old appearance IDs per heading/cell from actual V21 cartridge,
# encoded through the unchanged native CHR tile identities.
globalids=[];weights=[];exact={};edgeids={}
for i,(x,y,d)in enumerate(states):
 q=G.appearances(x,y,int(d),np.arange(128)*2)
 w=np.clip((min(x-1456,1664-x)-4)/a.feather,0,1)
 if q is None:
  q=np.zeros(128,np.uint16);w=1.
 globalids.append(q);weights.append(w)
 if w==0:
  e=G.appearances(x,y,int(d),np.arange(256));assert e is not None
  edgeids[i]=e
  for v in e:exact.setdefault(int(v),len(exact))
globalids=np.stack(globalids);weights=np.asarray(weights,np.float32);K=512-len(exact);assert K>256
print('exact boundary profiles',len(exact), 'learned interior/transition',K, 'weights',np.unique(weights,return_counts=True),flush=True)
def target(i):
 q=G.cols[globalids[i]]
 orig=opt[np.arange(18)[None,:],q].reshape(128,144,8,3)
 return (orig*(1-weights[i])+R[i]*weights[i]).astype(np.float32)
F=np.empty((N,18*4*3+(18*2 if a.chroma else 0)),np.float32)
for i in range(len(states)):
 T=target(i);f=T.reshape(128,18,2,4,2,4,3).mean((3,5)).reshape(128,-1)
 if a.chroma:
  A=T.reshape(128,18,64,3);blue=np.maximum(0,A[:,:, :,2]-np.maximum(A[:,:,:,0],A[:,:,:,1])).mean(2);warm=np.maximum(0,A[:,:,:,0]-np.maximum(A[:,:,:,1],A[:,:,:,2])).mean(2)
  f=np.concatenate([f,a.chroma*blue,a.chroma*warm],axis=1)
 F[i*128:(i+1)*128]=f
train=np.repeat(weights!=0,128)
C=MiniBatchKMeans(n_clusters=K,random_state=27001,n_init=1,max_iter=80,batch_size=2048,reassignment_ratio=.001).fit(F[train])
ids=np.empty(N,np.uint16);ids[train]=len(exact)+C.predict(F[train]);ids=ids.reshape(len(states),128)
for i in np.flatnonzero(weights==0):ids[i]=[exact[int(v)]for v in globalids[i]]
cnt=np.bincount(ids.ravel(),minlength=512);mean=np.zeros((512,144,8,3),np.float64)
for i in np.flatnonzero(weights!=0):np.add.at(mean,ids[i],target(i))
mean=(mean/np.maximum(1,cnt)[:,None,None,None]).astype(np.float32)
A=mean.reshape(512,18,192).transpose(1,0,2);T=opt.reshape(18,256,192)
dist=(A*A).sum(2)[:,:,None]+(T*T).sum(2)[:,None,:]-2*A@T.transpose(0,2,1)
# Don't choose reserved bank62/63 for learned scene profiles.
dist[:,:,np.array([k%64>=62 for k in range(256)])]=np.inf
if a.chroma:
 # Native palette chroma must survive learned mean fitting. Stronger
 # error on average chroma than ordinary raw MSE alone; do not reward
 # random colors or unconstrained contrast enhancement.
 mu=mean.reshape(512,18,64,3).mean(2).transpose(1,0,2)
 cand=opt.reshape(18,256,64,3).mean(2)
 blue=np.maximum(0,mu[:,:,2]-np.maximum(mu[:,:,0],mu[:,:,1]))
 cb=np.maximum(0,cand[:,:,2]-np.maximum(cand[:,:,0],cand[:,:,1]))
 warm=np.maximum(0,mu[:,:,0]-np.maximum(mu[:,:,1],mu[:,:,2]))
 cw=np.maximum(0,cand[:,:,0]-np.maximum(cand[:,:,1],cand[:,:,2]))
 dist+=a.chroma*64*((blue[:,:,None]-cb[:,None,:])**2+(warm[:,:,None]-cw[:,None,:])**2)
v=dist.argmin(2).T.astype(np.uint8)
for k,i in exact.items():v[i]=G.cols[k]
# Preserve exact same geometry and spatial cell identities. No new banks.
np.save(O/'profile-selectors.npy',v);np.save(O/'ray-ids.npy',ids)
E=np.full((len(states),256),65535,np.uint16);meta=np.zeros(512,np.uint8)
for j,e in edgeids.items():E[j]=[exact[int(q)]for q in e]
for k,i in exact.items():meta[i]=G.at(5,k)
np.save(O/'edge-ids.npy',E);meta.tofile(O/'edge-meta.bin')
np.save(O/'profile-rgb.npy',opt[np.arange(18)[None,:],v].reshape(512,144,8,3).astype(np.uint8))
(O/'grid.bin').write_bytes((B/'grid.bin').read_bytes())
J.pop('source_training_mse',None);J.update(exact_edge_256_headings=True,edge_state_count=len(edgeids),chroma_weight=a.chroma,transition_feather_units=a.feather,exact_boundary_profiles=len(exact),learned_intermediate_profiles=K,blend_weight_distribution={str(w):int(n)for w,n in zip(*np.unique(weights,return_counts=True))},codebook_sha256=hashlib.sha256(v.tobytes()).hexdigest())
(O/'layout.json').write_text(json.dumps(J,indent=2));print({k:v for k,v in J.items()if k!='states'},flush=True)
