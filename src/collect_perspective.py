"""Collect stratified source-linedef perspective strips for existing geometry
identities. Each real source direction is sampled from owner-provided WAD
only. Train/holdout cells are disjoint; no user/reference video or gameplay
route enters the fit. Arrays remain offline; none go on cartridge.
"""
import argparse,json,hashlib,os,sys,collections
from pathlib import Path
import numpy as np
from multiprocessing import Pool
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('out');p.add_argument('--train',type=int,default=12);p.add_argument('--held',type=int,default=4);p.add_argument('--workers',type=int,default=8);a=p.parse_args()
b=Path(a.build);G=json.load(open(b/'layout.json'));D=np.load(b/'appearance-training.npz');cells,apps,cols=(D[k]for k in ('cells','angle_apps','columns'));T=json.load(open(b/'exram-row-tiles.json'));H=15;C=len(cols)
cat=np.zeros(cols.shape,dtype=np.uint8)
for r in range(cols.shape[1]):
 for i,s in enumerate(cols[:,r]):
  t=T[r][s&63]&255;cat[i,r]=2 if 208<=t<216 else 1 if 216<=t<224 else 3
# Stratification is by actual selected source geometry appearance, not a
# reference image. Reserve whole cells before sampling, preventing yaw
# neighbors of a held-out cell from appearing in training.
def hashcell(c):return int.from_bytes(hashlib.sha256(f'perspective-v18:{int(c)}'.encode()).digest()[:8],'little')
held=np.array([hashcell(c)%5==0 for c in cells])
rng=np.random.default_rng(2026122609)
def choose(k,heldout,limit):
 z=np.argwhere((apps==k)&(held==heldout)[:,None])
 if len(z)<=limit:return z.tolist()
 # At least one sampled direction from each chosen distinct cell when possible.
 ids=np.unique(z[:,0]);ids=rng.choice(ids,min(limit,len(ids)),replace=False)
 q=[]
 for i in ids:
  s=z[z[:,0]==i];q.append(s[int(rng.integers(len(s)))].tolist())
 if len(q)<limit:
  q+=[v.tolist()for v in z[rng.choice(len(z),limit-len(q),replace=False)]]
 return q
# Use a single stable sort of occurrences rather than scanning 805k
# directions for each appearance.
flat=apps.reshape(-1);order=np.argsort(flat,kind='stable')
groups=np.searchsorted(flat[order],np.arange(C+1))
tasks=[]
for k in range(C):
 z=order[groups[k]:groups[k+1]];ii=z//256;yy=z&255
 dst=[]
 for h,limit in ((False,a.train),(True,a.held)):
  ids=np.flatnonzero(held[ii]==h)
  if len(ids)>limit:
   # Sample evenly across distinct cells and random directions.
   cells0=ii[ids];u,v=np.unique(cells0,return_index=True)
   chosen=rng.choice(len(u),min(limit,len(u)),replace=False)
   pick=[]
   for j in chosen:
    e=v[j];end=v[j+1]if j+1<len(v)else len(ids)
    pick.append(ids[int(rng.integers(e,end))])
   if len(pick)<limit:
    avail=np.setdiff1d(ids,np.array(pick));pick+=rng.choice(avail,min(limit-len(pick),len(avail)),replace=False).tolist()
   ids=np.array(pick)
  dst.append([(int(ii[z]),int(yy[z]))for z in ids])
 tasks.append((k,*dst))
W=None
def initialize():
 global W
 W=Wad(a.wad)
 # Material pixel arrays are cached per worker, not recreated each ray.
def sample(task):
 k,tr,te=task;out=[]
 for choices,L in ((tr,a.train),(te,a.held)):
  # retain actual patches and per-tile geometry agreement masks, enabling
  # separate true held-out pixel/gradient audits, not mean-only scores.
  pix=np.zeros((L,H,8,8,3),np.uint8);ok=np.zeros((L,H),np.uint8)
  for n,(i,yaw)in enumerate(choices):
   c=int(cells[i]);x=G['origin'][0]+(c%G['stride']+.5)*32;y=G['origin'][1]-(c//G['stride']+.5)*32
   z,m,_=W.view(x,y,yaw,15,width=8,height=144)
   patches=z[:H*8].reshape(H,8,8,3);mask=m[:H*8].reshape(H,8,8)
   # Current geometry at the tile centre must agree with actual source.
   # Keep mixed edge texels, but require >=half the patch same category.
   cc=cat[k,:H]
   ok[n]=((mask[:,4,4]==cc)&(np.sum(mask==cc[:,None,None],axis=(1,2))>=32))
   pix[n]=patches
  out.append((pix,ok))
 return k,out[0],out[1]
tr=np.zeros((C,a.train,H,8,8,3),np.uint8);te=np.zeros((C,a.held,H,8,8,3),np.uint8);tm=np.zeros((C,a.train,H),np.uint8);em=np.zeros((C,a.held,H),np.uint8)
with Pool(a.workers,initializer=initialize)as pool:
 for n,(k,(x,m),(z,e))in enumerate(pool.imap_unordered(sample,tasks,chunksize=12),1):
  tr[k]=x;te[k]=z;tm[k]=m;em[k]=e
  if n%500==0:print(n,'/',C,'source appearances',file=sys.stderr,flush=True)
np.savez_compressed(a.out,training=tr,heldout=te,train_mask=tm,held_mask=em,category=cat,occurrences=np.bincount(flat,minlength=C),train_cells=cells[~held],held_cells=cells[held])
print(json.dumps(dict(appearances=C,train_cells=int((~held).sum()),heldout_cells=int(held.sum()),train_rays=sum(len(v[1])for v in tasks),heldout_rays=sum(len(v[2])for v in tasks),train_patches=int(tm.sum()),heldout_patches=int(em.sum()),source_train_appearances=int(np.any(tm,axis=(1,2)).sum()),source_heldout_appearances=int(np.any(em,axis=(1,2)).sum()),note='Whole-cell holdout, 8px actual source direction strips, open source doors, same selected geometry category at center, no video/gameplay routes used.'),indent=2))
