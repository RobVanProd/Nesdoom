"""Rate/distortion study of native visible tile dictionaries.
Actual V24 selectors and CHR colors, exact source camera samples.
Independent block geometries; choose only actual legal native words.
No gameplay traces supplied to fit. Fit full atlas using sampled
spatial positions for model selection, report held-out source poses."""
import argparse,json,sys,math
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from sklearn.cluster import MiniBatchKMeans
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('depth');p.add_argument('--workers',type=int,default=7);p.add_argument('--all',action='store_true');a=p.parse_args();B=Path(a.base);D=Path(a.depth)
A=np.load(D/'attrs.npy');N,T=A.shape
n0=np.array([[[0,0,0],[86,29,0],[79,79,79],[153,78,0]],[[0,0,0],[51,53,0],[79,79,79],[107,109,0]],[[0,0,0],[0,42,136],[79,79,79],[21,95,217]],[[0,0,0],[79,79,79],[102,102,102],[173,173,173]]],np.float32)
n1=np.array([[[16,16,16],[98,22,0],[88,88,88],[172,64,20]],[[16,16,16],[68,36,0],[88,88,88],[120,100,0]],[[16,16,16],[0,38,142],[88,88,88],[32,92,220]],[[16,16,16],[88,88,88],[108,108,108],[170,170,170]]],np.float32)
P=(n0+n1)*.5;L=np.array([.2126,.7152,.0722],np.float32)
C=np.fromfile(B/'tiles.chr',np.uint8).reshape(64,256,2,8);z=np.unpackbits(C[:62,:240],axis=-1);pat=(z[:,:,0]+2*z[:,:,1]).reshape(62,240,8,8)
# Exact rendered 4x4 average, 2x2 pooled luminance and edge
# components. All selectors represent the frozen actual native art.
tile=np.zeros((240,256,8,8,3),np.float32)
for k in range(4):tile[:,k*64:k*64+62]=P[k][pat].transpose(1,0,2,3,4)
def feat(X):
 M=X.reshape(*X.shape[:-3],4,2,4,2,3).mean((-4,-2));l=M@L
 K=M.reshape(*M.shape[:-3],2,2,2,2,3).mean((-4,-2))
 return np.concatenate([K.reshape(*K.shape[:-3],12)*2.4,l.reshape(*l.shape[:-2],16)*.7,np.diff(l,axis=-1).reshape(*l.shape[:-2],12)*.7,np.diff(l,axis=-2).reshape(*l.shape[:-2],12)*.7],axis=-1)
F=feat(tile)
# The test partition holds out complete spatial base cameras and a
# fixed fraction of distinct exact-depth cameras. No route bias.
train=np.ones(N,bool);train[np.arange(36)*40+np.arange(36)]=False
for q in range(0,36,6):train[q*40:(q+1)*40]=False
train[1440+np.arange(0,324,5)]=False
Q0=np.load(B/'source-views.npy',mmap_mode='r');Q1=np.load(D/'anchor-views.npy',mmap_mode='r')
def region(w,h):
 return [np.array([(y+j)*32+x+i for j in range(h)for i in range(w)])for y in range(0,18,h)for x in range(0,32,w)]
def one(job):
 typ,w,h,K,j,ids=job;group=ids%240;N0=len(ids)
 X=F[group[None,:],A[:,ids]].reshape(N,-1);tr=X[train]
 # Deterministic medoids from true selector blocks, not decoded RGB
 # fabricated at runtime. A codeword can represent any source camera.
 if typ=='single':
  indices=np.unique(A[train,ids[0]]);tr=F[group[0],indices]
  lab=MiniBatchKMeans(n_clusters=min(K,len(tr)),random_state=972+j,n_init=1,max_iter=60,batch_size=256).fit_predict(tr)
  labels=indices
 else:
  kval=min(K,len(tr));km=MiniBatchKMeans(n_clusters=kval,random_state=972+j,n_init=1,max_iter=50,batch_size=512);lab=km.fit_predict(tr);labels=np.flatnonzero(train)
 # Actual source medoids nearest cluster center.
 center=[];index=[]
 for k in range(int(lab.max())+1):
  i=np.flatnonzero(lab==k)
  if not len(i):continue
  v=tr[i];mu=v.mean(0);s=i[np.argmin(np.sum((v-mu)**2,axis=1))]
  center.append(tr[s]);index.append(labels[s])
 C=np.asarray(center,np.float32);IX=np.array(index)
 e=np.maximum(0,(X*X).sum(1)[:,None]+(C*C).sum(1)[None]-2*X@C.T)
 choice=np.argmin(e,axis=1)
 at=IX[choice,None] if typ=='single' else A[IX[choice]][:,ids]
 actual=tile[group[None,:],at]
 old=tile[group[None,:],A[:,ids]]
 src=np.stack([np.concatenate([Q0[:,i//32*8:i//32*8+8,i%32*8:i%32*8+8],Q1[:,i//32*8:i//32*8+8,i%32*8:i%32*8+8]],axis=0)for i in ids],axis=1)
 src=255*np.power(src.astype(np.float32)/255,.78)
 def lo(x):return x.reshape(*x.shape[:-3],2,4,2,4,3).mean((-4,-2))
 v=lo(src[~train]);u=lo(old[~train]);z=lo(actual[~train])
 return dict(typ=typ,w=w,h=h,K=K,region=j,tiles=N0,codewords=len(C),old_MSE=float(((v-u)**2).mean()),new_MSE=float(((v-z)**2).mean()),reconstruction_MSE=float(((u-z)**2).mean()),raw_pixel_MSE=float(((src[~train]-actual[~train])**2).mean()),exact_selectors=float(np.mean(at[~train]==A[~train][:,ids])),codebook_bytes=len(C)*N0,view_index_bytes=(math.ceil(math.log2(K))/8),actual_codewords=len(C))
if __name__=='__main__':
 jobs=[]
 for typ,w,h,K in [('single',1,1,16),('single',1,1,32),('block',2,1,256),('block',1,2,256),('block',2,2,256),('block',4,2,256),('block',4,1,256)]:
  R=region(w,h);sel=range(len(R))if a.all else np.linspace(0,len(R)-1,24,dtype=int)
  jobs.extend((typ,w,h,K,int(j),R[j])for j in sel)
 results=[]
 with Pool(a.workers)as pool:
  for i,r in enumerate(pool.imap_unordered(one,jobs),1):
   results.append(r)
   if i%16==0:print(i,'/',len(jobs),flush=True,file=sys.stderr)
 out=[]
 for key in sorted(set((r['typ'],r['w'],r['h'],r['K'])for r in results)):
  rr=[r for r in results if (r['typ'],r['w'],r['h'],r['K'])==key];_,w,h,K=key;regions=576//(w*h)
  o=dict(typ=key[0],w=w,h=h,K=K,sampled_regions=len(rr),regions=regions,selector_bytes_per_view=regions*math.ceil(math.log2(K))/8,dict_bytes=576*K,baseline_view_count=N,heldout_views=int((~train).sum()))
  for k in ('old_MSE','new_MSE','reconstruction_MSE','raw_pixel_MSE','exact_selectors'):o[k]=float(np.mean([r[k]for r in rr]))
  o['whole_atlas_estimated_bytes']=o['dict_bytes']+N*o['selector_bytes_per_view'];o['estimated_source_MSE_increase_percent']=100*(o['new_MSE']/o['old_MSE']-1);out.append(o)
 print(json.dumps(dict(summary=out,results=results,note='Source actual CHR selector medoid approximation. Holdout entire spatial cameras and every fifth depth anchor; no paths. Estimated byte cost omits native alignment/selector addressing tables; not yet running native decoder.'),indent=2))
