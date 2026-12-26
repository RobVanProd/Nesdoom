"""Fit a reusable 8x8 per-row CHR material dictionary from owner-supplied
WAD source-linedef views at deterministic whole-level geometric poses.
No controller route is used. No complete rendered frame or reference image
is linked into the ROM. Every candidate pattern is shared by all live
cells/headings selecting the same CHR row-bank.
"""
import argparse,collections,json,math,sys,hashlib,itertools
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('--train-cells',type=int,default=48);p.add_argument('--held-cells',type=int,default=20);p.add_argument('--angles',type=int,default=4);p.add_argument('--rich',action='store_true');a=p.parse_args()
d=Path(a.build);w=Wad(a.wad);g=json.load(open(d/'layout.json'));D=np.load(d/'appearance-training.npz');cells,rows,cols=[D[k] for k in ('cells','angle_apps','columns')]
bankTiles=json.load(open(d/'exram-row-tiles.json'));rom=bytearray((d/'tiles-exram.chr').read_bytes());H=len(bankTiles);S=g['stride']
A=np.asarray([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
# RGB values measured at the two verified emulator outputs for the existing
# PPU palette codes (no camera/reference training colors). Use average to
# avoid optimizing only one core's default NTSC color decoder.
P0=['000000','4f4f4f','666666','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff']
P1=['101010','585858','6c6c6c','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
def rgb(hexes):return np.array([[int(z[i:i+2],16) for i in (0,2,4)] for z in hexes],dtype=np.float32).reshape(4,4,3)
palette=(rgb(P0)+rgb(P1))/2
def unpack(r,b):
 off=b*4096+(160+r)*16;a=rom[off:off+16]
 return np.array([[((a[y]>>(7-x))&1)|(((a[y+8]>>(7-x))&1)<<1) for x in range(8)] for y in range(8)],np.uint8)
def pack(q):return bytes(sum(((int(q[y,x])>>b)&1)<<(7-x) for x in range(8)) for b in (0,1) for y in range(8))
def hashcell(c):return int.from_bytes(hashlib.sha256(f'nesdoom-texture-fit-1:{int(c)}'.encode()).digest()[:8],'little')
rank=sorted(range(len(cells)),key=lambda i:hashcell(cells[i]))
# Strict disjoint train and held-out source cells; no recorded gameplay route.
train=rank[:a.train_cells];held=rank[a.train_cells:a.train_cells+a.held_cells]
# Reservoir per row/bank/palette keeps sampled appearances balanced and
# bounded. Each example is a genuine source texture patch, not projected
# full-screen output retained on cartridge.
rng=np.random.default_rng(20261226);CAP=192
def collect(indices,label):
 samples={};counts=collections.Counter();views=0
 for n,i in enumerate(indices):
  c=int(cells[i]);x=g['origin'][0]+(c%S+.5)*32;y=g['origin'][1]-(c//S+.5)*32
  start=hashcell(c)%256
  for h in range(a.angles):
   yaw=(start+h*256//a.angles)%256
   ref,mask,_=w.view(x,y,yaw,15,width=256,height=H*8)
   z=cols[rows[i,(yaw+A)&255]].T
   for r in range(H):
    for c2 in range(32):
     bank=int(z[r,c2]&63);pal=int(z[r,c2]>>6);tid=bankTiles[r][bank]
     if not 64<=tid<208:continue
     mk=mask[r*8:r*8+8,c2*8:c2*8+8]
     if np.count_nonzero(mk==3)<60:continue
     q=(r,bank,pal);px=ref[r*8:r*8+8,c2*8:c2*8+8].copy()
     counts[q]+=1
     pool=samples.setdefault(q,[])
     if len(pool)<CAP:pool.append(px)
     else:
      j=int(rng.integers(counts[q]))
      if j<CAP:pool[j]=px
   views+=1
  if n%8==0:print(label,n+1,'/',len(indices),'views',views,'groups',len(samples),file=sys.stderr,flush=True)
 return samples,counts,views
tr,tc,ntr=collect(train,'train');te,ec,nte=collect(held,'holdout')
luma=np.array([.2126,.7152,.0722],dtype=np.float32)
# Tone target identical for all candidates; gamma is mild display lift.
def tone(x):return 255*np.power(np.clip(x.astype(np.float32)/255,0,1),.88)
def qnearest(target,pal):
 return np.argmin(np.sum((target[:,:,None,:]-pal[None,None,:,:])**2*np.array([.8,1.3,.9]),axis=3),axis=2).astype(np.uint8)
def losses(samples,pattern,pal):
 # Raw source RGB error and tonal/edge mismatch. The edge term prevents
 # all-flat/black optimizer shortcuts at the expense of source structure.
 raw=samples.astype(np.float32);target=tone(raw);img=pal[pattern]
 e=np.mean((target-img[None])**2*np.array([.8,1.3,.9]),axis=(1,2,3))
 lum=target@luma;z=img@luma;dx=lum[:,:,1:]-lum[:,:,:-1];dy=lum[:,1:,:]-lum[:,:-1,:]
 gx=z[:,1:]-z[:,:-1];gy=z[1:,:]-z[:-1,:]
 grad=(np.mean((dx-gx[None])**2,axis=(1,2))+np.mean((dy-gy[None])**2,axis=(1,2)))*.5
 rawerr=np.mean((raw-img[None])**2,axis=(1,2,3))
 ge=np.mean(np.abs(gx))+np.mean(np.abs(gy));detail=np.mean(np.abs(dx))+np.mean(np.abs(dy))
 norm=lum-lum.mean(axis=(1,2),keepdims=True);norm/=np.maximum(4,np.std(norm,axis=(1,2),keepdims=True))
 zz=z-z.mean();zz/=max(4,float(z.std()))
 structural=float(np.mean((norm-zz[None])**2))
 return float(e.mean()),float(grad.mean()),float(rawerr.mean()),float(ge),float(detail),structural
new={};decisions=collections.Counter();changed=0;affected=0;oldpatterns={};newpatterns={}
# The palette belongs to the ExRAM selector; normal wall substitutes are
# constrained to same material. Safeguard any ambiguous multi-palette row.
bybank=collections.defaultdict(list)
for q in tr:bybank[q[:2]].append(q)
for rb,qs in sorted(bybank.items()):
 r,b=rb;original=unpack(r,b);oldpatterns[rb]=original
 if len(qs)!=1:
  newpatterns[rb]=original;decisions['ambiguous_palette']+=1;continue
 q=qs[0];n=tc[q];pal=palette[q[2]]
 raw=np.asarray(tr[q]);target=tone(raw)
 if n<16 or len(raw)<16:
  newpatterns[rb]=original;decisions['insufficient']+=1;continue
 mean=target.mean(axis=0);dist=np.mean((target-mean[None])**2,axis=(1,2,3));inds=np.argsort(dist)[:min(12,len(raw))]
 # Original, quantized source patches nearest to group mean, and means
 # with plausible local contrast. No external synthesized texture assets.
 candidates=[('old',original),('mean',qnearest(mean,pal))]
 for k in inds:
  im=target[k];candidates.append(('source_medoid',qnearest(im,pal)))
  m=im.mean(axis=(0,1),keepdims=True);candidates.append(('source_contrast',qnearest(np.clip(m+1.5*(im-m),0,255),pal)))
 for gain in (1.25,1.6,2.0):
  m=mean.mean(axis=(0,1),keepdims=True);candidates.append(('mean_contrast',qnearest(np.clip(m+gain*(mean-m),0,255),pal)))
 if a.rich:
  # Select real source patch samples by normalised structure as well as
  # colour. Add a robust local palette rank and all ordered darkening/
  # contrast remaps of the old source-derived tile, preserving features.
  lum=target@luma;nl=lum-lum.mean(axis=(1,2),keepdims=True)
  nl/=np.maximum(4,np.std(nl,axis=(1,2),keepdims=True))
  nd=np.mean((nl-nl.mean(axis=0)[None])**2,axis=(1,2))
  for k in np.unique(np.r_[inds,np.argsort(nd)[:12]]):
   im=target[k];L=im@luma;order=np.argsort(pal@luma)
   cut=np.quantile(L,[.1,.5,.9]);idx=np.sum(L[:,:,None]>cut[None,None,:],axis=2)
   candidates.append(('source_rank',order[idx].astype(np.uint8)))
   cut=np.quantile(L,[.15,.65]);idx=np.sum(L[:,:,None]>cut[None,None,:],axis=2)
   candidates.append(('source_three_level',order[[0,1,2]][idx].astype(np.uint8)))
  order=np.argsort(pal@luma);inv=np.argsort(order)
  for levels in itertools.combinations_with_replacement(range(4),4):
   if len(set(levels))<2:continue
   remap=order[np.asarray(levels)[inv]]
   candidates.append(('old_recolor',remap[original].astype(np.uint8)))
 old=losses(raw,original,pal)
 scored=[]
 for label,pat in candidates:
  col,grad,rawerr,energy,detail,structure=losses(raw,pat,pal)
  # Reject artificial flattening where source detail is substantial. A
  # candidate cannot reduce RGB error simply by discarding every feature.
  if label!='old' and detail>5 and energy<.35*detail:continue
  if a.rich and label!='old':
   hist=np.bincount(pat.ravel(),minlength=4)
   if np.count_nonzero(hist>=8)<2:continue
   if energy<min(old[3],max(12,.7*detail)):continue
  scored.append((col+(.38 if a.rich else .65)*grad+(300*structure if a.rich else 0),label,pat))
 score,label,pat=min(scored,key=lambda v:v[0]);bestold=old[0]+(.38 if a.rich else .65)*old[1]+(300*old[5] if a.rich else 0)
 if score>bestold*.98:label='old';pat=original
 newpatterns[rb]=pat;decisions[label]+=1
 if not np.array_equal(original,pat):
  off=b*4096+(160+r)*16;rom[off:off+16]=pack(pat);changed+=1;affected+=tc[q]
def evaluate(samples,counts):
 totals=np.zeros((2,6));n=0;groups=0
 for q,raw in samples.items():
  rb=q[:2];pal=palette[q[2]];raw=np.asarray(raw);old=oldpatterns.get(rb,unpack(*rb));newp=newpatterns.get(rb,old)
  # Counts use whole group frequency; held-out patch reservoir is uniform.
  weight=counts[q];n+=weight;groups+=1
  for i,pat in enumerate((old,newp)):totals[i]+=weight*np.asarray(losses(raw,pat,pal))
 return {'wall_patch_uses':n,'groups':groups,'old':dict(zip(('tone_rgb_mse','gradient_mse','raw_rgb_mse','candidate_edge_energy','reference_edge_energy','normalized_structure_mse'),(totals[0]/n).tolist())),'new':dict(zip(('tone_rgb_mse','gradient_mse','raw_rgb_mse','candidate_edge_energy','reference_edge_energy','normalized_structure_mse'),(totals[1]/n).tolist()))}
result={'train_cells':[int(cells[i]) for i in train],'heldout_cells':[int(cells[i]) for i in held],'train_views':ntr,'heldout_views':nte,'train':evaluate(tr,tc),'heldout':evaluate(te,ec),'changed_row_bank_patterns':changed,'affected_train_wall_patch_uses':affected,'decisions':dict(decisions),'method':'Deterministic disjoint full-level cell-centre poses, all gates open, source-linedef software reference, source wall patches with at least 60/64 pixels wall, shared row-bank art only. RGB tone-map identical for both, edge fidelity term and contrast floor. No gameplay movie, no runtime PRG or state changes.'}
result['rich']=a.rich
(d/('texture-fit-rich.json' if a.rich else 'texture-fit.json')).write_text(json.dumps(result,indent=2));(d/('tiles-exram-rich.chr' if a.rich else 'tiles-exram-tuned.chr')).write_bytes(rom)
print(json.dumps(result,indent=2))
