"""Two shared radial material vocabularies made possible by exact sharing
of repeated boundary ray rows. One 512-profile interior dictionary, one
512-profile source/global transition dictionary. Same 9-bit index rows.
No frame atlas, new CHR, route lookup, or runtime blend.
"""
import argparse,sys,json, numpy as np,hashlib,shutil
from pathlib import Path
from sklearn.cluster import MiniBatchKMeans
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--feather',type=float,default=40.);p.add_argument('--chroma',type=float,default=3.);p.add_argument('--smooth',type=float,default=1.5);a=p.parse_args();B=Path(a.source);O=Path(a.out);O.mkdir(exist_ok=True)
G=GlobalStrip(a.global_rom,a.global_build);J=json.load(open(B/'layout.json'));states=np.asarray(J['states']);R=np.load(B/'strips.npy',mmap_mode='r');N=len(states);grid=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
def feat(X):
 X=X.astype(np.float32);f=X.reshape(-1,18,2,4,2,4,3).mean((3,5)).reshape(len(X),-1)
 V=X.reshape(-1,18,64,3);blue=np.maximum(0,V[:,:,:,2]-np.maximum(V[:,:,:,0],V[:,:,:,1])).mean(2);warm=np.maximum(0,V[:,:,:,0]-np.maximum(V[:,:,:,1],V[:,:,:,2])).mean(2)
 return np.concatenate([f,a.chroma*blue,a.chroma*warm],axis=1)
glob=[];weights=[];exact={};edgeids={};nbr=np.full((N,4),-1,np.int32)
for i,(x,y,d)in enumerate(states):
 q=G.appearances(x,y,int(d),np.arange(128)*2)
 w=np.clip((min(x-1456,1664-x)-4)/a.feather,0,1)
 if q is None:q=np.zeros(128,np.uint16);w=1.
 glob.append(q);weights.append(w)
 if w==0:
  e=G.appearances(x,y,int(d),np.arange(256));edgeids[i]=e
  for v in e:exact.setdefault(int(v),len(exact))
 xx=int((x-1456)//8);yy=int((-2432-y)//8)
 for j,(dx,dy)in enumerate(((1,0),(-1,0),(0,1),(0,-1))):
  u,v=xx+dx,yy+dy
  if 0<=u<26 and 0<=v<16 and grid[int(d),v,u]!=65535:nbr[i,j]=int(grid[int(d),v,u])
glob=np.stack(glob);weights=np.asarray(weights,np.float32);groups=(weights<1).astype(np.uint8);E=np.full((N,256),65535,np.uint16)
def target(i):
 orig=opt[np.arange(18)[None,:],G.cols[glob[i]]].reshape(128,144,8,3)
 return (orig*(1-weights[i])+R[i]*weights[i]).astype(np.float32)
F=np.stack([feat(target(i))for i in range(N)]);SRC=np.stack([feat(z)for z in R]);ids=np.zeros((N,128),np.uint16);S=np.empty((2,512,18),np.uint8);RGB=np.empty((2,512,144,8,3),np.uint8);meta=np.zeros(512,np.uint8)
for group in (0,1):
 reserve=len(exact) if group else 0;K=512-reserve;fit=np.flatnonzero((groups==group)&(weights>0));FF=F[fit].reshape(-1,F.shape[-1])
 lab=MiniBatchKMeans(n_clusters=K,random_state=27001+group,n_init=1,max_iter=80,batch_size=2048,reassignment_ratio=.001).fit_predict(FF)
 ids[fit]=lab.reshape(-1,128)+reserve;cnt=np.bincount(ids[fit].ravel(),minlength=512);mean=np.zeros((512,144,8,3),np.float64)
 for i in fit:np.add.at(mean,ids[i],target(i))
 mean=(mean/np.maximum(1,cnt)[:,None,None,None]).astype(np.float32)
 A=mean.reshape(512,18,192).transpose(1,0,2);T=opt.reshape(18,256,192);dist=(A*A).sum(2)[:,:,None]+(T*T).sum(2)[:,None,:]-2*A@T.transpose(0,2,1)
 dist[:,:,np.array([k%64>=62 for k in range(256)])]=np.inf
 if a.chroma:
  mu=mean.reshape(512,18,64,3).mean(2).transpose(1,0,2);cand=opt.reshape(18,256,64,3).mean(2)
  blue=np.maximum(0,mu[:,:,2]-np.maximum(mu[:,:,0],mu[:,:,1]));cb=np.maximum(0,cand[:,:,2]-np.maximum(cand[:,:,0],cand[:,:,1]));warm=np.maximum(0,mu[:,:,0]-np.maximum(mu[:,:,1],mu[:,:,2]));cw=np.maximum(0,cand[:,:,0]-np.maximum(cand[:,:,1],cand[:,:,2]))
  dist+=a.chroma*64*((blue[:,:,None]-cb[:,None,:])**2+(warm[:,:,None]-cw[:,None,:])**2)
 v=dist.argmin(2).T.astype(np.uint8)
 if group:
  for k,j in exact.items():v[j]=G.cols[k];meta[j]=G.at(5,k)
  for i,e in edgeids.items():
   E[i]=[exact[int(q)]for q in e];ids[i]=E[i,::2]
 S[group]=v;RGB[group]=opt[np.arange(18)[None,:],v].reshape(512,144,8,3).astype(np.uint8)
 print('group',group,'learned',K,'fit states',len(fit),'nonempty',len(np.unique(ids[fit])),flush=True)
# A separate transition codebook may optimize actual neighboring residual
# continuity while retaining source-aligned base targets. Interior and
# exact edge IDs fixed; source-space 4-neighbor + adjacent angle graph.
CF=np.stack([feat(z)for z in RGB]);norm=(CF*CF).sum(2);eligible=np.where((weights>0)&(groups==1))[0]
def report(ids):
 pred=CF[groups[:,None],ids];res=pred-SRC;d=[]
 for i in eligible:
  for j in nbr[i]:
   if j>=0:d.append(float(((res[i]-res[j])**2).mean()))
  d.append(float(((res[i]-np.roll(res[i],1,axis=0))**2).mean()))
 return dict(blend_mse=float(((pred[eligible]-F[eligible])**2).mean()),neighbor_residual_mse=float(np.mean(d)))
rep=[report(ids)]
for k in range(4):
 pred=CF[groups[:,None],ids];res=pred-SRC;new=ids.copy()
 for i in eligible:
  v=np.zeros_like(res[i]);n=0.
  for j in nbr[i]:
   if j>=0:v+=res[j];n+=1
  v+=.5*(np.roll(res[i],1,axis=0)+np.roll(res[i],-1,axis=0));n+=1
  T=(F[i]+a.smooth*(SRC[i]+v/n))/(1+a.smooth);dd=(T*T).sum(1)[:,None]+norm[1][None]-2*T@CF[1].T
  new[i]=dd.argmin(1)
 ids=new;rep.append(report(ids));print('graph',k,rep[-1],flush=True)
np.save(O/'profile-selectors.npy',S);np.save(O/'profile-rgb.npy',RGB);np.save(O/'ray-ids.npy',ids);np.save(O/'edge-ids.npy',E);groups.tofile(O/'groups.bin');meta.tofile(O/'edge-meta.bin');shutil.copyfile(B/'grid.bin',O/'grid.bin')
J.pop('source_training_mse',None);J.update(dual_codebooks=True,profile_codebook_bytes=int(S.nbytes),native_index_banks=9,logical_rgb_bytes=len(states)*128*144*8*3,exact_boundary_profiles=len(exact),interior_states=int((groups==0).sum()),transition_states=int((groups==1).sum()),edge_state_count=len(edgeids),transition_feather_units=a.feather,chroma_weight=a.chroma,smoothing=a.smooth,smooth_reports=rep,source_dictionary_bytes=int(S.nbytes),codebook_sha256=hashlib.sha256(S.tobytes()).hexdigest())
(O/'layout.json').write_text(json.dumps(J,indent=2));print({k:v for k,v in J.items()if k!='states'},flush=True)
