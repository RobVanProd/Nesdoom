"""Encode new world-depth views using the exact frozen V23 codebook.
No change to existing view indices, CHR pattern bank, palettes or hardware."""
import argparse,hashlib,json,sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('build');p.add_argument('--workers',type=int,default=4);a=p.parse_args();B=Path(a.base);O=Path(a.build)
n0=np.array([[[0,0,0],[86,29,0],[79,79,79],[153,78,0]],[[0,0,0],[51,53,0],[79,79,79],[107,109,0]],[[0,0,0],[0,42,136],[79,79,79],[21,95,217]],[[0,0,0],[79,79,79],[102,102,102],[173,173,173]]],np.float32)
n1=np.array([[[16,16,16],[98,22,0],[88,88,88],[172,64,20]],[[16,16,16],[68,36,0],[88,88,88],[120,100,0]],[[16,16,16],[0,38,142],[88,88,88],[32,92,220]],[[16,16,16],[88,88,88],[108,108,108],[170,170,170]]],np.float32)
P=(n0+n1)*.5;L=np.array([.2126,.7152,.0722],np.float32)
C=np.fromfile(B/'tiles.chr',np.uint8).reshape(64,256,2,8)
def features(A):
 A=A.astype(np.float32);M=A.reshape(len(A),4,2,4,2,3).mean((2,4));l=M@L
 return np.concatenate([.42*A.reshape(len(A),-1),2.25*M.reshape(len(A),-1),1.4*np.diff(l,axis=1).reshape(len(A),-1),1.4*np.diff(l,axis=2).reshape(len(A),-1)],axis=1)
def init():
 global data
 data=np.load(O/'anchor-views.npy',mmap_mode='r')
def one(g):
 pos=np.arange(g,576,240);X=np.stack([data[:,(i//32)*8:(i//32+1)*8,(i%32)*8:(i%32+1)*8]for i in pos],axis=1).reshape(-1,8,8,3).astype(np.float32)
 X=255*np.power(np.clip(X/255,0,1),.78)
 cb=np.unpackbits(C[:62,g],axis=-1);z=cb[:,0]+2*cb[:,1];cand=P[:,z].reshape(-1,8,8,3)
 A=features(X);F=features(cand)
 D=np.maximum(0,np.sum(A*A,axis=1)[:,None]+np.sum(F*F,axis=1)[None]-2*A@F.T)
 choice=np.argmin(D,axis=1);pal,bank=np.divmod(choice,62);attrs=(pal*64+bank).astype(np.uint8)
 im=cand[choice];return g,pos,attrs.reshape(len(data),len(pos)),float(((X-im)**2).mean()),len(X)
if __name__=='__main__':
 N=len(np.load(O/'anchor-views.npy',mmap_mode='r'));at=np.zeros((N,576),np.uint8);r=[]
 with Pool(a.workers,initializer=init)as pool:
  for i,(g,pos,x,e,n)in enumerate(pool.imap(one,range(240)),1):
   at[:,pos]=x;r.append((e,n))
   if i%40==0:print(i,'/240 existing codebook groups',file=sys.stderr,flush=True)
 base=np.load(B/'attrs.npy');attrs=np.vstack((base,at));assert base.shape==(1440,576)and attrs.shape==(1764,576)
 np.save(O/'attrs.npy',attrs)
 for b in range(126):
  page=attrs[b*14:b*14+14].T.copy().tobytes();assert len(page)==8064
  (O/f'view{b}.bin').write_bytes(page+b'\xff'*128)
 assert np.array_equal(attrs[:1440],base)
 for n in ('layout.json','pose-map.bin','tables.inc','banks.inc','cart.cfg','tiles.chr','source-depth-stats.npy'):
  (O/n).write_bytes((B/n).read_bytes())
 print(json.dumps(dict(base_views=len(base),additional_views=N,all_views=len(attrs),all_selector_bytes=attrs.nbytes,raw_PRG_view_banks=126,CHR_sha256=hashlib.sha256((O/'tiles.chr').read_bytes()).hexdigest(),heldout_additional_view_graded_RGB_MSE=float(np.average([v[0]for v in r],weights=[v[1]for v in r])),base_selector_bytes_exact=True),indent=2))
