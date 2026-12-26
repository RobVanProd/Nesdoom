"""Direct source-to-frozen-CHR selector encoding (offline only).
Reuse exact previous selectors; compute direct native alternatives
for newly sampled source poses. No original music/assets in output source."""
import argparse,json,hashlib,sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('build');p.add_argument('--workers',type=int,default=7);a=p.parse_args();B=Path(a.base);O=Path(a.build)
n0=np.array([[[0,0,0],[86,29,0],[79,79,79],[153,78,0]],[[0,0,0],[51,53,0],[79,79,79],[107,109,0]],[[0,0,0],[0,42,136],[79,79,79],[21,95,217]],[[0,0,0],[79,79,79],[102,102,102],[173,173,173]]],np.float32)
n1=np.array([[[16,16,16],[98,22,0],[88,88,88],[172,64,20]],[[16,16,16],[68,36,0],[88,88,88],[120,100,0]],[[16,16,16],[0,38,142],[88,88,88],[32,92,220]],[[16,16,16],[88,88,88],[108,108,108],[170,170,170]]],np.float32)
P=(n0+n1)*.5;L=np.array([.2126,.7152,.0722],np.float32)
C=np.fromfile(B/'tiles.chr',np.uint8).reshape(64,256,2,8)
def features(A):
 A=A.astype(np.float32);M=A.reshape(len(A),4,2,4,2,3).mean((2,4));l=M@L
 return np.concatenate([.42*A.reshape(len(A),-1),2.25*M.reshape(len(A),-1),1.4*np.diff(l,axis=1).reshape(len(A),-1),1.4*np.diff(l,axis=2).reshape(len(A),-1)],axis=1)
def init():
 global data,ids
 data=np.load(O/'source-views.npy',mmap_mode='r');ids=np.load(O/'fresh-ids.npy')
def one(g):
 pos=np.arange(g,576,240);X=np.stack([data[ids,(i//32)*8:(i//32+1)*8,(i%32)*8:(i%32+1)*8]for i in pos],axis=1).reshape(-1,8,8,3).astype(np.float32)
 X=255*np.power(np.clip(X/255,0,1),.78)
 cb=np.unpackbits(C[:62,g],axis=-1);z=cb[:,0]+2*cb[:,1];cand=P[:,z].reshape(-1,8,8,3)
 A=features(X);F=features(cand)
 D=np.maximum(0,np.sum(A*A,axis=1)[:,None]+np.sum(F*F,axis=1)[None]-2*A@F.T)
 choice=np.argmin(D,axis=1);pal,bank=np.divmod(choice,62);attrs=(pal*64+bank).astype(np.uint8)
 return g,pos,attrs.reshape(len(ids),len(pos))
if __name__=='__main__':
 ids=np.load(O/'fresh-ids.npy');at=np.load(O/'direct-attrs.npy')
 with Pool(a.workers,initializer=init)as pool:
  for j,(g,pos,z)in enumerate(pool.imap(one,range(240),chunksize=1),1):
   at[np.ix_(ids,pos)]=z
   if j%24==0:print(j,'/240 tile groups',file=sys.stderr,flush=True)
 np.save(O/'direct-attrs.npy',at)
 (O/'tiles.chr').write_bytes((B/'tiles.chr').read_bytes())
 print(json.dumps(dict(views=len(at),new_direct_views=len(ids),old_direct_views=len(at)-len(ids),selector_bytes=int(at.nbytes),unchanged_native_CHR_sha256=hashlib.sha256((O/'tiles.chr').read_bytes()).hexdigest()),indent=2))
