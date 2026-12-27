"""Unified global geometry-conditioned material factorization.
The original geometry profile is retained as the parent of every
new source-UV/material variant, including exact plane and floor
metadata. Fit shared native CHR strip selectors to source rays
world-wide, not to controller paths or a local region. Actual
world material/UV group keys derive from independent source geometry
and projection metadata; no whole-frame atlas is generated."""
import argparse,json,hashlib,math,sys,collections,time,re
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('rom');p.add_argument('build');p.add_argument('out');p.add_argument('--min-count',type=int,default=20);p.add_argument('--gradient',type=float,default=.18);p.add_argument('--reuse-sums',action='store_true');a=p.parse_args()
P=Path(a.source);B=Path(a.build);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);T=np.fromfile(P/'tasks.bin',dt);N=len(T);Y=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(N,120,8,3));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(N,15,3));dd=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);D=np.memmap(P/'source-meta.bin',dd,mode='r',shape=(N,15));C=np.load(B/'appearance-training.npz')['columns'];K=len(C);meta=np.array(json.load(open(B/'exram-row-tiles.json')))&255;KAT=np.where((meta>=208)&(meta<216),2,np.where((meta>=216)&(meta<224),1,3));CAT=KAT[np.arange(18)[None,:],C&63];held=np.load(P/'held-cells.npy')[T['cell']];train=~held
raw=Path(a.rom).read_bytes()[16+1048576:];P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
PA=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0);OPT=np.empty((15,256,192),np.float32)
for r in range(15):
 pat=[]
 for b in range(64):
  v=raw[b*4096+(160+r)*16:b*4096+(161+r)*16];pat.append([[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)])
 OPT[r]=PA[:,np.array(pat,np.uint8)].reshape(256,192)
# Dominant actual middle wall material at the source ray goes with
# its true source texture U, not a single family per old ray ID.
c0=np.abs(np.arange(15)-8.5);sel=np.argmin(np.where(D['mask']==3,c0[None,:],100),axis=1);idx=np.arange(N);tex=D['tex'][idx,sel].astype(np.int32);u=D['u'][idx,sel].astype(np.int32);depth=D['depth'][idx,sel].astype(np.int32);dims=np.array(json.load(open(P/'materials.json'))['texture_dims']);valid=(tex<len(dims))&(D['mask'][idx,sel]==3)&(T['kind']==0)
tex=tex.clip(0,len(dims)-1);phase=np.where(depth<=320,u*4//dims[tex,0],4).clip(0,4)
parent=T['app'].astype(np.int32);key0=parent*1024+tex*5+4;key1=parent*1024+tex*5+phase
# Texture or world-U quarter variant. Far artwork shares the texture
# family; near artwork retains actual surface coordinate phase.
keys,counts=np.unique(np.concatenate([key0[valid&train],key1[valid&train&(phase!=4)]]),return_counts=True);keys=keys[counts>=a.min_count];J=len(keys)
def lookup(key,ok):
 j=np.searchsorted(keys,key);return np.where(ok&(j<J)&(keys[np.minimum(J-1,j)]==key),j,-1).astype(np.int32)
g0=lookup(key0,valid);g1=lookup(key1,valid&(phase!=4))
np.savez_compressed(O/'groups.npz',keys=keys,g0=g0,g1=g1,valid=valid,phase=phase.astype(np.uint8),texture=tex.astype(np.uint8),depth=depth.astype(np.uint16),parent=parent,train=train)
print('eligible source variants',J,'static tasks',int(valid.sum()),'all source tasks',N,'training',train.sum(),'near',int((valid&(phase!=4)).sum()),flush=True)
# Three physical screen-relative FOV zones. Average source projection
# over actual ray offsets, not a fixed screen-space phase.
off=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);cos=np.cos(off*2*np.pi/256);zones=(np.abs((off+128)%256-128)//8).clip(0,2)
factors=[(float(cos[zones==k].mean()),float((zones==k).mean()))for k in range(3)]
maps=[]
for c,w in factors:
 yy=(np.arange(120)+.5-72)*c+71.5;xx=(np.arange(8)+.5-4)*c*c+3.5;yl=np.floor(yy).astype(int).clip(0,119);xl=np.floor(xx).astype(int).clip(0,7);yh=np.minimum(119,yl+1);xh=np.minimum(7,xl+1);v=(yy-yl).astype(np.float32)[None,:,None,None];h=(xx-xl).astype(np.float32)[None,None,:,None]
 maps.append((yl,yh,xl,xh,v,h,w))
def project(q):
 v=np.zeros(q.shape,np.float32)
 for yl,yh,xl,xh,V,H,w in maps:
  z=q[:,yl,:,:].astype(np.float32)*(1-V)+q[:,yh,:,:].astype(np.float32)*V;v+=w*(z[:,:,xl,:]*(1-H)+z[:,:,xh,:]*H)
 return v.reshape(len(q),15,192)
# Source category gate at the actual tile center, exact source count >=48.
# This only determines training support; no geometry category is changed.
def metrics(l,r,X):
 app=parent[l:r];ct=CAT[app,:15];s=D[l:r]['mask'];n=M[l:r]
 good=(s==ct)&(np.take_along_axis(n,(ct-1)[...,None],axis=2)[...,0]>=48)
 return good
def save(name,arr):np.save(O/name,arr)
if not a.reuse_sums:
 # Sufficient statistics for both entirely independent whole-cell splits.
 # GPU/streaming not needed offline. No full view data in runtime.
 BS=np.zeros((2,K,15,192),np.float32);BC=np.zeros((2,K,15),np.int32);BQ=np.zeros((2,K,15),np.float64)
 VS=np.zeros((2,J,15,192),np.float32);VC=np.zeros((2,J,15),np.int32);VQ=np.zeros((2,J,15),np.float64)
 def accumulate(sum_,count,sq,ids,Z,good):
  if not len(ids):return
  order=np.argsort(ids,kind='stable');ids=ids[order];ix=np.r_[0,np.flatnonzero(ids[1:]!=ids[:-1])+1];U=ids[ix];v=good[order]
  sum_[U]+=np.add.reduceat(Z[order]*v[:,:,None],ix,axis=0);count[U]+=np.add.reduceat(v,ix,axis=0);sq[U]+=np.add.reduceat(np.sum(Z[order]*Z[order],axis=2,dtype=np.float64)*v,ix,axis=0)
 for l in range(0,N,4096):
  r=min(N,l+4096);Z=project(Y[l:r]);good=metrics(l,r,Z)
  for d in (0,1):
   h=held[l:r]==bool(d)
   accumulate(BS[d],BC[d],BQ[d],parent[l:r][h],Z[h],good[h])
   for g in (g0,g1):
    h1=h&(g[l:r]>=0);accumulate(VS[d],VC[d],VQ[d],g[l:r][h1],Z[h1],good[h1])
  if l%65536==0:print('source aggregate',l,'/',N,flush=True)
 for n,z in [('base-sum.npy',BS),('base-count.npy',BC),('base-q.npy',BQ),('variant-sum.npy',VS),('variant-count.npy',VC),('variant-q.npy',VQ)]:save(n,z)
else:
 BS,BC,BQ,VS,VC,VQ=[np.load(O/n)for n in ['base-sum.npy','base-count.npy','base-q.npy','variant-sum.npy','variant-count.npy','variant-q.npy']]
def feature(X):
 Z=X.reshape(-1,8,8,3);Y=Z@np.array([.2126,.7152,.0722],np.float32)
 return np.concatenate([X,np.sqrt(a.gradient)*np.diff(Y,axis=1).reshape(len(X),-1),np.sqrt(a.gradient)*np.diff(Y,axis=2).reshape(len(X),-1)],axis=1)
def fit(S,N,parents,initial=None):
 Q=C[parents].copy()if initial is None else initial.copy();gain=np.zeros(len(Q),np.float64)
 for r in range(15):
  A=S[:,r]/np.maximum(1,N[:,r,None]);I=parents;Z=feature(A)
  old=Q[:,r].copy()
  for k in (2,3):
   g=np.flatnonzero((CAT[I,r]==k)&(N[:,r]>=4))
   if not len(g):continue
   opt=(np.arange(4)[:,None]*64+np.flatnonzero(KAT[r]==k)[None,:]).ravel();X=feature(OPT[r,opt]);norm=(X*X).sum(1)
   for l in range(0,len(g),4096):
    j=g[l:l+4096];s=Z[j];d=(s*s).sum(1)[:,None]+norm[None,:]-2*s@X.T;i=d.argmin(1)
    base=np.sum((feature(OPT[r,old[j]])-s)**2,1);best=d[np.arange(len(j)),i];take=(base-best)>5.
    Q[j[take],r]=opt[i[take]]
  gain+=N[:,r]*(np.mean((A-OPT[r,old])**2,axis=1)-np.mean((A-OPT[r,Q[:,r]])**2,axis=1))
 return Q,gain
baseFit,_=fit(BS[0],BC[0],np.arange(K));varparents=keys//1024;varFit,gain=fit(VS[0],VC[0],varparents,baseFit[varparents])
np.save(O/'base-fit.npy',baseFit);np.save(O/'var-fit.npy',varFit);np.save(O/'gain.npy',gain)
def evaluate(S,N,Q,A0,A1):
 rep={}
 for split in range(2):
  sums={k:[0,0.,0.]for k in ('floor','ceiling','wall','all')}
  for r in range(15):
   for m,label in [(1,'floor'),(2,'ceiling'),(3,'wall')]:
    z=CAT[:len(A0),r]==m;U=S[split,z,r].astype(np.float64);n=N[split,z,r].astype(np.float64);q=Q[split,z,r]
    if not len(n):continue
    def E(A):
     f=OPT[r,A[z,r]].astype(np.float64);return np.sum(q+(f*f).sum(1)*n-2*(f*U).sum(1))/192.
    v=np.array([n.sum(),E(A0),E(A1)]);sums[label]+=v;sums['all']+=v
  rep['held'if split else'train']={k:dict(tiles=int(n),original_MSE=b/max(1,n),candidate_MSE=c/max(1,n),reduction=1-c/max(1,b))for k,(n,b,c)in sums.items()}
 return rep
result=dict(groups=J,assets=K,source_projection_factors=factors,changes=int(np.count_nonzero(baseFit!=C)),base_refit=evaluate(BS,BC,BQ,C,baseFit),eligible_positive_gain=int((gain>0).sum()),train_tiles=int(BC[0].sum()),held_tiles=int(BC[1].sum()))
(O/'fit-summary.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
