"""V30 pre-registered representational ceiling: actual source-pixel
oracle at independent full-perspective cell poses. Geometry/plane
category held exact, floor dynamic selectors untouched. This is not
a native renderer. Quantifies whether a unified per-ray material
vocabulary can reach the required whole-world RGB gain."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('build');p.add_argument('samples');p.add_argument('out');a=p.parse_args()
G=GlobalStrip(a.rom,a.build);B=Path(a.build);D=np.load(a.samples);T=np.array(json.load(open(B/'exram-row-tiles.json')))&255;C=G.cols;cat=np.where((T>=208)&(T<216),2,np.where((T>=216)&(T<224),1,3));cat=cat[np.arange(18)[None,:],C&63]
cells=np.load(B/'appearance-training.npz')['cells'];raw=Path(a.rom).read_bytes()[16+1048576:]
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0);opt=np.empty((18,256,192),np.float32)
for r in range(18):
 pat=[]
 for b in range(64):
  v=raw[b*4096+(160+r)*16:b*4096+(161+r)*16];pat.append([[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)])
 opt[r]=P[:,np.array(pat,np.uint8)].reshape(256,192)
offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
rep={}
for mode in ('train','held'):
 ids=[]
 for i,yaw in zip(D[mode+'_cell'],D[mode+'_yaw']):
  c=int(cells[i]);x=-800+(c%160+.5)*32;y=-2016-(c//160+.5)*32
  ids.append(G.appearances(x,y,15,(yaw+offs)&255))
 ids=np.array(ids);v=D[mode+'_pix'];m=D[mode+'_valid'];sums={}
 for r in range(15):
  I=ids.reshape(-1);X=v[:,r].reshape(-1,192).astype(np.float32);ok=m[:,r].reshape(-1)
  for kind in (1,2,3):
   z=ok&(cat[I,r]==kind);q=X[z];k=I[z];n=len(q)
   if not n:continue
   b=opt[r,C[k,r]];base=np.mean((q-b)**2,axis=1)
   if kind==1:best=base
   else:
    bank=np.tile(np.flatnonzero(np.where((T[r]>=208)&(T[r]<216),2,np.where((T[r]>=216)&(T[r]<224),1,3))==kind),4)+np.repeat(np.arange(4)*64,np.count_nonzero(np.where((T[r]>=208)&(T[r]<216),2,np.where((T[r]>=216)&(T[r]<224),1,3))==kind))
    bank=bank[(bank&63)<62];Y=opt[r,bank];norm=np.sum(Y*Y,1);best=[]
    for l in range(0,n,4096):
     A=q[l:l+4096];dist=np.maximum(0,(A*A).sum(1)[:,None]+norm[None,:]-2*A@Y.T)/192;best.append(dist.min(1))
    best=np.concatenate(best)
   S=sums.setdefault(kind,[0,0.,0.]);S[0]+=n;S[1]+=float(base.sum());S[2]+=float(best.sum())
 rep[mode]={str(k):dict(tiles=n,base_MSE=b/n,oracle_MSE=o/n,max_reduction=1-o/b)for k,(n,b,o)in sums.items()};n,b,o=np.sum(list(sums.values()),axis=0);rep[mode]['all']=dict(tiles=int(n),base_MSE=b/n,oracle_MSE=o/n,max_reduction=1-o/b)
 print(mode,rep[mode],flush=True)
Path(a.out).write_text(json.dumps(rep,indent=2))
