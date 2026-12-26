"""Refit shared native CHR dictionary *and per-strip selectors*, not only
the previous frozen tile-bank medoids. Work on a validated baseline ROM.
Hardware: identical MMC5, 62 scene banks, fixed CIRAM rows, same 15
top appearance bytes; unchanged floor/geometry/actor/collision/timing
tables. Distinct source-derived per-appearance palette-aware selection.
This tool is an offline converter; no additional renderer at runtime.
"""
import argparse,json,hashlib,collections,re,sys
from pathlib import Path
import numpy as np
from sklearn.cluster import MiniBatchKMeans
p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('build');p.add_argument('samples');p.add_argument('output');p.add_argument('out');p.add_argument('--ceiling-cap',type=int,default=12);p.add_argument('--style',choices=['balanced','contrast','structured'],default='balanced');p.add_argument('--warm-palette',action='store_true');p.add_argument('--fixed-family',action='store_true');a=p.parse_args()
out=Path(a.out);out.mkdir(exist_ok=True,parents=True);b=Path(a.build)
orig=Path(a.baseline).read_bytes();ROM=bytearray(orig)
assert orig[:4]==b'NES\x1a' and len(orig)==16+1048576+262144
data=np.load(b/'appearance-training.npz');C=data['columns'].copy();N,H=C.shape
t=json.load(open(b/'exram-row-tiles.json'));newt=[list(z)for z in t]
q=np.load(a.samples);tr,te,tm,em=(q[k]for k in ('training','heldout','train_mask','held_mask'));cat=q['category'];frequency=q['occurrences']
assert len(C)==len(tr)==len(frequency) and H==18 and len(C)%256==0
H=15;S=16+1048576
P0=['000000','4f4f4f','666666','994e00','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff']
P1=['101010','585858','6c6c6c','ac4014','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
def rgba(s):return np.asarray([[int(x[i:i+2],16)for i in (0,2,4)]for x in s],np.float32).reshape(4,4,3)
Pbase=(rgba(P0)+rgba(P1))/2
if a.warm_palette:
 # Values directly captured by a separate native palette-only 150-tick
 # probe using exact $07,$17,$27 codes, on both stock cores.
 P0[1:4]=['561d00','994e00','ea9e22']
 P1[1:4]=['621600','ac4014','ff9638']
P=(rgba(P0)+rgba(P1))/2
def unpack(r,bank):
 o=S+bank*4096+(160+r)*16;v=orig[o:o+16]
 return np.asarray([[((v[y]>>(7-x))&1)|(((v[8+y]>>(7-x))&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def pack(z):
 return bytes(sum(((int(z[y,x])>>k)&1)<<(7-x)for x in range(8))for k in (0,1)for y in range(8))
L=np.array([.2126,.7152,.0722],np.float32)
RGBW=np.array([.85,1.2,.95],np.float32)
def tone(x):return 255*np.power(np.clip(x.astype(np.float32)/255,0,1),.88)
# Dithering occurs once when constructing real static CHR tiles; not a
# fullscreen shader or a video-derived texture. Quantized medoids and
# old tiles compete using color and local feature gradients.
BAYER=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32)+.5)/16
BAYER=np.tile(BAYER,(2,2))
def quant(z,pal,mode=0):
 d=np.sum((z[:,:,None,:]-pal[None,None,:,:])**2*RGBW[None,None,None,:],axis=3)
 order=np.argsort(d,axis=2);i=order[:,:,0]
 if mode==0:return i.astype(np.uint8)
 j=order[:,:,1];A=pal[i];B=pal[j];v=(B-A);frac=np.sum((z-A)*v*RGBW,axis=2)/np.maximum(1,np.sum(v*v*RGBW,axis=2))
 return np.where(np.clip(frac,0,1)>BAYER,j,i).astype(np.uint8)
def feature(z):
 z=z.astype(np.float32);l=z@L
 # Preserve actual gradients as well as mean color. Explicit contrast
 # variant keeps greater source feature energy rather than mean-only.
 alpha=.65 if a.style=='balanced'else 1.25
 return np.concatenate([(z*np.sqrt(RGBW)).reshape(len(z),-1),alpha*np.diff(l,axis=2).reshape(len(z),-1),alpha*np.diff(l,axis=1).reshape(len(z),-1)],axis=1)
def encode(z,pal):
 return pal[quant(z,pal)]
def quality(target,img):
 f=feature(target[None])[0];g=feature(img[None])[0];return float(np.mean((f-g)**2))
def allocate(keys,mass,total):
 K={k:1 for k in keys};left=total-len(keys)
 for _ in range(left):
  k=max(keys,key=lambda k: (mass[k]/(K[k]+1),-k))
  K[k]+=1
 return K
newC=C.copy();reports=[];newPatterns={};oldPatterns={};oldImages={};newImages={}
for r in range(H):
 oldpat=[unpack(r,i) for i in range(62)]
 oldimg=np.asarray([Pbase[int(x)>>6][oldpat[int(x)&63]]for x in C[:,r]],np.float32)
 oldImages[r]=oldimg
 # Training sums by geometry ID and row. Rare or unobserved gate
 # appearances preserve nearest original pattern rather than invent an
 # unseen source target. Whole-cell held-out pixels are untouched.
 good=tm[:,:,r].astype(bool);n=good.sum(1)
 pix=tr[:,:,r].astype(np.float32)
 means=(pix*good[:,:,None,None,None]).sum(1)/np.maximum(n,1)[:,None,None,None]
 means[n==0]=oldimg[n==0]
 target=tone(means)
 # Structured target preserves actual representative local texture;
 # mean-only training had almost no visible edges. Use actual source
 # patch nearest both mean color and its typical physical edge energy.
 src_luma=pix@L;en=np.mean(np.abs(np.diff(src_luma,axis=2)),axis=(2,3))+np.mean(np.abs(np.diff(src_luma,axis=3)),axis=(2,3))
 energy=(en*good).sum(1)/np.maximum(n,1)
 if a.style=='structured':
  d=np.mean((pix-means[:,None])**2,axis=(2,3,4))+9*(en-energy[:,None])**2
  d[~good]=np.inf;pick=np.argmin(d,axis=1);medoid=pix[np.arange(N),pick]
  target[n>0]=tone(medoid[n>0])
 # For unobserved source data preserve original colors, not tone-lift.
 target[n==0]=oldimg[n==0]
 weight=np.sqrt(np.maximum(1,frequency)).astype(np.float32)*np.where(n>0,np.sqrt(n),.20)
 # Same category throughout. The preexisting live floor slots and all
 # bottom triples/rayMeta selectors are byte-for-byte preserved.
 floorbanks={i for i,x in enumerate(t[r])if 216<=(x&255)<224 or (x&255)in range(248,255)or (x&255)in range(1,10)}
 available=[j for j in range(62)if j not in floorbanks]
 wadwall=(cat[:,r]==3);ceil=(cat[:,r]==2)
 nceil=min(a.ceiling_cap,max(4,int(round(len(available)*float(weight[ceil].sum())/max(1,float(weight[ceil|wadwall].sum()))))))if np.any(ceil)else 0
 if not np.any(wadwall):nceil=len(available)
 budgets={2:nceil,3:len(available)-nceil};slot=0
 rowEntries={};ptr=0
 for kind,allowed in ((2,ceil),(3,wadwall)):
  ids=np.flatnonzero(allowed)
  if not len(ids):continue
  # Palette-aware direct selection per geometric appearance. Blue
  # computer walls, warm stone and gray lights are no longer forced
  # through the previous single material palette heuristic.
  Z=target[ids];FZ=feature(Z)
  Pcost=np.empty((len(ids),4),np.float32)
  for pidx,pal in enumerate(P):
   D=np.sum((Z[:,:,:,None,:]-pal[None,None,None,:,:])**2*RGBW[None,None,None,None,:],axis=4)
   order=np.argsort(D,axis=3);I=order[:,:,:,0];J=order[:,:,:,1];A=pal[I];B=pal[J];V=B-A
   frac=np.sum((Z-A)*V*RGBW,axis=3)/np.maximum(1,np.sum(V*V*RGBW,axis=3))
   Q=np.where(np.clip(frac,0,1)>BAYER[None],J,I)
   Pcost[:,pidx]=np.minimum(np.mean((FZ-feature(A))**2,axis=1),np.mean((FZ-feature(pal[Q]))**2,axis=1))
  # The submitted reference has neutral ceilings. Keep ordinary
  # ceilings neutral (gray palette) while adding varying angular
  # texture patterns and the original source light panel structure.
  if a.warm_palette and kind==3:
   color=means[ids].mean((1,2));warm=(color[:,0]>color[:,2]+12)&(color[:,0]>color[:,1]+4)
   Pcost[warm,0]*=.78
  pref=np.full(len(ids),3) if kind==2 else (C[ids,r]>>6) if a.fixed_family else np.argmin(Pcost,axis=1)
  kinds=sorted(set(pref.tolist()));mass={i:float(weight[ids[pref==i]].sum()) for i in kinds}
  K=allocate(kinds,mass,budgets[kind])
  pieces=[]
  for pidx in kinds:
   index=ids[pref==pidx];pal=P[pidx];F=feature(target[index]);wt=weight[index]
   k=min(len(index),K[pidx])
   km=MiniBatchKMeans(n_clusters=k,n_init=2,max_iter=80,batch_size=min(1024,max(k*4,len(index)//3)),random_state=211+r*17+kind*3+pidx)
   lab=km.fit_predict(F,sample_weight=wt)
   for cl in range(k):
    ix=index[lab==cl]
    if not len(ix):continue
    avg=np.average(target[ix],weights=weight[ix],axis=0)
    f=feature(avg[None])[0]
    med=ix[np.argmin(np.mean((feature(target[ix])-f)**2,axis=1))]
    # Source patch medoids and the cluster mean with bounded tone
    # contrast. Actual training texture and gradients determine winner.
    cand=[]
    for im in (avg,target[med],tone(tr[med,np.flatnonzero(good[med])[0],r])if good[med].any()else target[med]):
     for gain in (1.,1.25,1.55):
      m=im.mean((0,1),keepdims=True);z=np.clip(m+(im-m)*gain,0,255)
      for typ in (0,1):cand.append(quant(z,pal,typ))
    cand.append(oldpat[C[med,r]&63])
    # Cluster medoid minimizes actual source tone/gradient error over
    # cluster's targets. An explicit structural-energy constraint is
    # only in contrast mode, followed by independent held-out audit.
    e0=float(np.mean(np.abs(np.diff(avg@L,axis=0)))+np.mean(np.abs(np.diff(avg@L,axis=1))))
    if a.style=='structured':
     ei=ix[n[ix]>0]
     if len(ei):e0=float(np.average(energy[ei],weights=weight[ei]))
     # Actual cluster source patches with representative contrast.
     for k0 in ix[np.argsort(np.mean((feature(target[ix])-f)**2,axis=1))[:min(8,len(ix))]]:
      for mode in (0,1):cand.append(quant(target[k0],pal,mode))
    scores=[]
    for tile in cand:
     im=pal[tile];e=float(np.mean(np.abs(np.diff(im@L,axis=0)))+np.mean(np.abs(np.diff(im@L,axis=1))))
     v=quality(avg,im)
     if a.style=='contrast' and e0>3:v+=8*max(0,min(20,e0)-e)**2
     if a.style=='structured':
      v+=14*(max(0,.75*e0-e)**2)+3*(max(0,e-1.5*e0-3)**2)
     scores.append(v)
    pat=cand[int(np.argmin(scores))]
    bank=available[ptr];ptr+=1
    o=S+bank*4096+(160+r)*16;ROM[o:o+16]=pack(pat);newPatterns[(r,bank)]=pat
    # Metadata keeps source geometry category; physical row bank ID
    # is uniquely selected by the real strip attribute byte.
    newt[r][bank]=208+min(7,max(0,8-r)) if kind==2 else (t[r][bank] if 64<=t[r][bank]<208 or 224<=t[r][bank]<240 else 64)
    pieces.append((bank,pidx,pat))
  # Choose closest source texture *among the entire same-category
  # dictionary*, not merely within KMeans' original group. Palette
  # and pattern are both in the single immutable native selector byte.
  targets=feature(target[ids]);im=np.asarray([P[p][z]for _,p,z in pieces]);F=feature(im)
  # Euclidean matrix without giant four-dimensional arrays.
  d=np.maximum(0,(targets*targets).sum(1)[:,None]+(F*F).sum(1)[None,:]-2*targets@F.T)
  if a.style=='structured':
   pl=im@L;ee=np.mean(np.abs(np.diff(pl,axis=1)),axis=(1,2))+np.mean(np.abs(np.diff(pl,axis=2)),axis=(1,2))
   e0=energy[ids];d+=F.shape[1]*(6*np.maximum(0,.72*e0[:,None]-ee[None,:])**2 + 2*np.maximum(0,ee[None,:]-1.6*e0[:,None]-3)**2)
  if a.fixed_family:
   same=(C[ids,r]>>6)[:,None]==np.array([p for _,p,_ in pieces])[None,:] if kind==3 else np.ones(d.shape,bool)
   d[~same]=np.inf
   assert np.all(np.isfinite(d).any(axis=1))
  best=np.argmin(d,axis=1)
  for i,j in zip(ids,best):
   bank,pidx,pat=pieces[j];newC[i,r]=pidx*64+bank
  rowEntries[str(kind)]={'used':len(pieces),'budget':budgets[kind],'palette_counts':dict(collections.Counter(p for _,p,_ in pieces)),'source_targets':int(np.sum(n[ids]>0))}
 # Any unused bank remains original and not referenced by new wall/
 # ceiling selectors. Native floor categories and palette remain exact.
 assert np.array_equal(newC[cat[:,r]==1,r],C[cat[:,r]==1,r])
 newimg=np.asarray([P[int(x)>>6][newPatterns.get((r,int(x)&63),oldpat[int(x)&63])]for x in newC[:,r]],np.float32)
 newImages[r]=newimg
 reports.append({'row':r,'floor_banks_preserved':len(floorbanks),'groups':rowEntries,'changed_selectors':int(np.count_nonzero(newC[:,r]!=C[:,r])),'trained_appearances':int(np.count_nonzero(n))})
 print('row',r,rowEntries,'changed',reports[-1]['changed_selectors'],file=sys.stderr,flush=True)
# Only the existing direct immutable 15 row attribute pages change.
# Geometry IDs, bottom triple index, live-floor texture selectors and
# native instruction bytes are untouched.
meta=(b/'region.inc').read_text();base=int(re.search(r'APPEARBASE=(\d+)',meta)[1])
for i in range(N):
 page,j=divmod(i,256)
 for r in range(H):
  off=16+base*8192+page*4096+r*256+j
  assert orig[off]==C[i,r],(i,r,orig[off],int(C[i,r]))
  ROM[off]=newC[i,r]
# Optional warm ramp is three immediate PPU palette operands only.
# Exactly same instructions, branches, bytes read/write and cycles.
palette_off=None
if a.warm_palette:
 seq=bytes.fromhex('a92d8d0720a9008d0720a9178d0720')
 palette_off=orig.find(seq);assert palette_off>=16 and orig.count(seq)==1
 for i,v in enumerate((7,23,39)):ROM[palette_off+1+i*5]=v
# Verify all changed bytes are restricted to selector pages and selected
# CHR native tiles, no hidden alterations to controller or game code.
allowed=np.zeros(len(ROM),bool)
if palette_off is not None:
 for i in range(3):allowed[palette_off+1+i*5]=True
for page in range(N//256):
 off=16+base*8192+page*4096;allowed[off:off+H*256]=True
for r,bank in newPatterns:
 off=S+bank*4096+(160+r)*16;allowed[off:off+16]=True
chg=np.frombuffer(orig,np.uint8)!=np.frombuffer(ROM,np.uint8);assert not np.any(chg&~allowed)
for r in range(H):
 for i,v in enumerate(newC[:,r]):
  tid=newt[r][v&63]&255;c=2 if 208<=tid<216 else 1 if 216<=tid<224 else 3
  assert c==cat[i,r],(i,r,tid,c,cat[i,r])
assert np.array_equal(newC[:,15:],C[:,15:])
Path(a.output).write_bytes(ROM);(out/'exram-row-tiles.json').write_text(json.dumps(newt))
np.savez_compressed(out/'appearance-training.npz',cells=data['cells'],angle_apps=data['angle_apps'],columns=newC)
# Independent held-out source patches. Measure raw RGB, gradient mismatch,
# and normalized edge correspondence on each valid tile, retaining
# occurrence-weighted as well as unweighted aggregate results.
def evaluate(kind):
 result={}
 for label,arr,mask in [('train',tr,tm),('heldout',te,em)]:
  vals=np.zeros((2,5),np.float64);n0=0.;Npatch=0;weighted=np.zeros((2,5))
  for r in range(H):
   maskr=mask[:,:,r].astype(bool)&(cat[:,r]==kind)[:,None]
   ids,ns=np.where(maskr);truth=arr[ids,ns,r].astype(np.float32);lum=truth@L
   gt0=np.diff(lum,axis=1);gt1=np.diff(lum,axis=2);gref=np.mean(np.abs(gt0),axis=(1,2))+np.mean(np.abs(gt1),axis=(1,2))
   freq=frequency[ids]/np.maximum(1,maskr.sum(1)[ids]);n0+=freq.sum();Npatch+=len(ids)
   for j,v in enumerate((oldImages[r],newImages[r])):
    img=v[ids];pl=img@L;g0=np.diff(pl,axis=1);g1=np.diff(pl,axis=2)
    rgb=np.mean((img-truth)**2,axis=(1,2,3))
    grad=(np.mean((gt0-g0)**2,axis=(1,2))+np.mean((gt1-g1)**2,axis=(1,2)))*.5
    ener=np.mean(np.abs(g0),axis=(1,2))+np.mean(np.abs(g1),axis=(1,2))
    # Correlation of normalized patch luminance: don't let all-flat
    # targets or constant colors masquerade as coherent texture.
    l0=lum-lum.mean((1,2),keepdims=True);l1=pl-pl.mean((1,2),keepdims=True)
    corr=np.mean(l0*l1,axis=(1,2))/np.maximum(1,np.std(l0,axis=(1,2))*np.std(l1,axis=(1,2)))
    z=np.array([rgb,grad,ener,gref,corr]);vals[j]+=z.sum(1);weighted[j]+=np.sum(z*freq[None,:],axis=1)
  names=['raw_rgb_mse','gradient_mse','candidate_edge_energy','source_edge_energy','luma_structure_corr']
  result[label]={'patches':Npatch,'source_occurrence_weight':float(n0),'old':dict(zip(names,vals[0]/Npatch)),'new':dict(zip(names,vals[1]/Npatch)),'weighted_old':dict(zip(names,weighted[0]/n0)),'weighted_new':dict(zip(names,weighted[1]/n0))}
 return result
report=dict(baseline_sha256=hashlib.sha256(orig).hexdigest(),candidate_sha256=hashlib.sha256(ROM).hexdigest(),same_capacity=len(orig)==len(ROM),chr_changed_bytes=int(chg[S:].sum()),prg_changed_bytes=int(chg[16:S].sum()),same_geometry=True,floor_and_bottom_exact=True,appearance_ids=N,art_rows=H,style=a.style,fixed_source_family=a.fixed_family,warm_palette=a.warm_palette,palette_operand_offset=palette_off,rows=reports,wall=evaluate(3),ceiling=evaluate(2),note='Non-art storage byte-identical; optional three palette immediate operands only, with identical instructions and timing. Whole-cell-heldout owner source perspective strips. Native RGB and input qualification separate.')
(out/'art-fit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items()if k!='rows'},indent=2))
