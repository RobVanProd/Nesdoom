"""Source-only palette-specific plane dictionary within existing MMC5.
Preserve original geometry, palette, phase arithmetic and all code.
Reuse proven row-local unselectable CHR slots; retarget only static
plane lookup data and existing palette/phase apply LUTs. Refit joint
source gradients/medoids; seed D for floor-only, E for optional ceiling.
No third-party art or prerecorded views."""
import argparse,collections,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('rom');p.add_argument('build');p.add_argument('out');p.add_argument('--min-support',type=int,default=12);p.add_argument('--seed-rom',required=True);a=p.parse_args()
P=Path(a.source);B=Path(a.build);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);rom=Path(a.rom).read_bytes();Q=Planetables(B);C=Q.C;N=len(C)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);T=np.fromfile(P/'tasks.bin',dt);nt=len(T);A=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(nt,144,8,3));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(nt,18,3));dd=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);D=np.memmap(P/'source-meta.bin',dd,mode='r',shape=(nt,18));S=np.load(P/'native-selectors.npy');Z=np.load(P/'native-categories.npy');held=np.load(P/'held.npy')
tile=np.array(json.load(open(B/'exram-row-tiles.json')))&255;K=tile[np.arange(18)[None,:],C&63];CAT=np.where((K>=208)&(K<216),2,np.where((K>=216)&(K<224),1,3))
domain=collections.defaultdict(set)
for r in range(18):
 for b,k in zip(C[:,r]&63,CAT[:,r]):domain[(r,int(b))].add(int(k))
# Dynamic floor apply tables can select nonstatic phase-pattern banks.
for k in range(2):
 row=16+k
 for pi in range(4):
  for v in np.unique(Q.T[k]):domain[(row,int(Q.AP[k][64*pi+v])&63)].add(1)
safe={k:next(iter(v))for k,v in domain.items()if len(v)==1 and next(iter(v))in (1,2)}
assert all(not (3 in domain[k])for k in safe)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
PAL=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.float32).reshape(2,4,4,3);L=np.array([.2126,.7152,.0722],np.float32);BAYER=(np.tile(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32),(2,2))+.5)/16.
def unpack(r,b):
 q=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16]
 return np.array([[(q[y]>>(7-x)&1)|((q[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def pack(q):return bytes(sum(((int(q[y,x])>>k)&1)<<(7-x)for x in range(8))for k in (0,1)for y in range(8))
def hue(v):
 r,g,b=np.moveaxis(np.asarray(v),-1,0);return np.where(b>np.maximum(r,g)+12,2,np.where((g>r+10)&(g>b+10),1,np.where((r>b+16)&(r>g+5),0,3)))
def edge(x):
 y=x@L;return np.mean(np.abs(np.diff(y,axis=-2)),axis=(-2,-1))+np.mean(np.abs(np.diff(y,axis=-1)),axis=(-2,-1))
def quant(img,pal,dither=None):
 d=np.sum((img[:,:,None]-pal[None,None])**2,3);o=d.argsort(2);i=o[:,:,0]
 if dither is None:return i.astype(np.uint8)
 j=o[:,:,1];a,b=pal[i],pal[j];v=b-a;w=np.clip(np.sum((img-a)*v,axis=2)/np.maximum(1,np.sum(v*v,axis=2)),0,1);return np.where(w>dither,j,i).astype(np.uint8)
def fit_candidates(old,X,pi,mat,uv):
 # X actual source projected patches at true world camera and actual
 # viewport col; fit shared 2bpp pattern jointly across its palettes.
 n=np.bincount(pi,minlength=4).astype(np.float32);w=n/n.sum();mean=np.zeros((4,8,8,3),np.float32);source_e=np.zeros(4,np.float32)
 for p in range(4):
  if n[p]:mean[p]=X[pi==p].mean(0);source_e[p]=np.mean(edge(X[pi==p]))
 PA=PAL.mean(0);target=np.sum(w[:,None,None]*source_e[:,None,None],axis=0).item()
 # RGB pixel cost in all observed real native palette contexts.
 costs=np.sum(w[:,None,None,None,None]*(mean[:,:,:,None,:]-PA[:,None,None,:,:])**2,axis=(0,4))/3
 rgbOnly=costs.argmin(2).astype(np.uint8)
 # Continuous joint light/color value: optimize between every adjacent
 # pair, then dither with threshold translated by actual source UV phase.
 # This is a source-world texture phase, not screen position.
 phases=collections.Counter(map(tuple,(uv%4).tolist()));u0,v0=phases.most_common(1)[0][0];dith=np.roll(BAYER,(v0,u0),axis=(0,1))
 allcost=[];levels=[]
 for k in range(3):
  A0=PA[:,k];B0=PA[:,k+1];q=B0-A0
  frac=np.sum(w[:,None,None,None]*(mean-A0[:,None,None,:])*q[:,None,None,:],axis=(0,3))/max(1e-7,float(np.sum(w[:,None]*q*q)))
  frac=np.clip(frac,0,1);val=A0[:,None,None,:]+frac[None,:,:,None]*q[:,None,None,:]
  e=np.sum(w[:,None,None,None]*(mean-val)**2,axis=(0,3));allcost.append(e);levels.append(frac+k)
 z=np.argmin(allcost,axis=0);f=np.take_along_axis(np.stack(levels),z[None],axis=0)[0];floor=np.floor(f);frac=f-floor
 dithered=np.clip(floor+(frac>dith),0,3).astype(np.uint8)
 options=[('original',old),('joint_rgb_optimum',rgbOnly),('source_world_continuous_dither',dithered)]
 # All six native palette-pair gradients, not just adjacent indexes.
 # Separate green/blue contexts can dither bright hue against black
 # without forcing the warm/gray floor to use those bright texels.
 for k in range(4):
  for j in range(k+1,4):
   lo=PA[:,k];hi=PA[:,j];q=hi-lo;v=np.sum(w[:,None,None,None]*(mean-lo[:,None,None,:])*q[:,None,None,:],axis=(0,3))/max(1e-7,float(np.sum(w[:,None]*q*q)))
   for bias in (-.10,0,.10,.20):
    for dphase in (dith,np.roll(dith,(1,2),axis=(0,1))):options.append(('source_pair_gradient',np.where(np.clip(v+bias,0,1)>dphase,j,k).astype(np.uint8)))
 # Independent real source texture medoids (per palette/material). A
 # medoid keeps actual source structure instead of inventing or averaging
 # away projected texture detail. Only training source cells allowed.
 for p in range(4):
  j=np.flatnonzero(pi==p)
  if len(j)<4:continue
  # Source material stratification, then deterministically sample actual
  # projected patches within a material. Preserve typical edge energy.
  values,cnt=np.unique(mat[j],return_counts=True)
  for tex in values[np.argsort(-cnt,kind='stable')[:3]]:
   k=j[mat[j]==tex];k=k[np.linspace(0,len(k)-1,min(len(k),96)).astype(int)]
   I=X[k];avg=I.mean(0);en=edge(I);tar=np.median(en)
   d=np.mean((I-avg)**2,axis=(1,2,3))+4*(en-tar)**2
   for ix in np.argsort(d,kind='stable')[:3]:
    img=I[ix];u,v=uv[k[ix]]%4;phase=np.roll(BAYER,(v,u),axis=(0,1))
    options.append(('source_material_medoid',quant(img,PA[p])))
    options.append(('source_material_world_dither',quant(img,PA[p],phase)))
 # A bounded original texture ordering control, not sole architecture.
 # Monotonic indices can reduce brightness while retaining source-like
 # phase and edge structure; candidate competes with actual source medoids.
 for t in [(0,1,1,2),(0,0,1,2),(0,1,2,2),(0,1,1,1),(0,0,1,1),(0,1,2,3),(0,0,2,2),(0,1,1,3)]:
  options.append(('texture_order_control',np.array(t,np.uint8)[old]))
 # Generalized shared gradient tiles (procedurally generated, not third
 # party art): approximate actual source joint continuous light gradient
 # with low-amplitude source residual and world-anchored dither.
 yy,xx=np.mgrid[:8,:8];basis=np.stack([np.ones(64),xx.ravel()-3.5,yy.ravel()-3.5],1);g=(basis@np.linalg.lstsq(basis,f.ravel(),rcond=None)[0]).reshape(8,8)
 for blend in (.0,.35,.7,1.):
  v=np.clip((1-blend)*g+blend*f,0,3)
  for bias in (-.18,0,.18,.36):
   t0=np.clip(v+bias,0,3);b0=np.floor(t0);options.append(('source_gradient_world_dither',np.clip(b0+((t0-b0)>dith),0,3).astype(np.uint8)))
 # Safeguard old chromatic floor identity under actually used palettes.
 # Joint same-palette pixel cost never changes the selector, but too
 # many index-0 pixels can remove visible material hue.
 old_hue=np.array([hue(PAL[c,p,old].mean((0,1)))for c in range(2)for p in range(4)]).reshape(2,4)
 support=n>0;chromatic=(old_hue!=3)&support[None,:]
 source_hues=np.zeros((4,4),np.float32)
 for p in range(4):
  if n[p]:source_hues[p]=np.bincount(hue(X[pi==p].mean((1,2))),minlength=4)/n[p]
 def hue_ok(z):
  zz=np.array([hue(PAL[c,p,z].mean((0,1)))for c in range(2)for p in range(4)]).reshape(2,4)
  return bool(np.all(zz[chromatic]==old_hue[chromatic]))
 # Hue-preserving source-optimized lift: smallest source RGB cost
 # adjustment of the true source-brighter pixels until prior visible
 # palette identity survives. This remains source-derived and local.
 def lift(z):
  z=z.copy()
  if hue_ok(z):return z
  # Uniform increase of continuous tone disfavours pure black; use
  # selected source pixel gradients to place different levels.
  for bias in (.12,.24,.36,.5,.75,1.,1.25,1.5):
   q=np.clip(f+bias,0,3);i=np.floor(q);v=np.clip(i+((q-i)>dith),0,3).astype(np.uint8)
   if hue_ok(v):return v
  return old.copy()
 options.append(('source_hue_preserved_dither',lift(rgbOnly)))
 options.append(('source_hue_preserved_dither',lift(dithered)))
 # Expected source gradient residual (variance cancels for ordering).
 U=mean@L;gx=np.diff(U,axis=2);gy=np.diff(U,axis=1)
 best=None;reps=[];seen=set()
 for name,z in options:
  if z.tobytes()in seen:continue
  seen.add(z.tobytes())
  
  image=PA[:,z];y=image@L;g0=np.diff(y,axis=2);g1=np.diff(y,axis=1)
  rgb=float(np.sum(w[:,None,None,None]*(image-mean)**2)/192)
  grad=float(np.sum(w*(np.mean((g0-gx)**2,axis=(1,2))+np.mean((g1-gy)**2,axis=(1,2))))*.5)
  en=float(np.sum(w*edge(image)))
  # Means alone reward black/flat images. Joint texture energy target
  # from actual source patches preserves visible phase details.
  lo=max(0,.65*target-en);hi=max(0,en-1.85*target)
  hues=np.array([hue(PAL[c,p,z].mean((0,1)))for c in range(2)for p in range(4)]).reshape(2,4)
  hue_loss=float(np.sum(w*(1-source_hues[np.arange(4)[None,:],hues]).mean(0)))
  obj=rgb+.42*grad+6*lo*lo+.4*hi*hi+2200*hue_loss
  reps.append((obj,name,z.copy(),rgb,grad,en))
 assert reps
 reps.sort(key=lambda z:(z[0],z[1],z[2].tobytes()))
 return rgbOnly,reps,dict(source_edge_energy=target,world_UV_dither_phase=[int(u0),int(v0)],palette_support=n.astype(int).tolist(),original_hue=old_hue.astype(int).tolist(),source_actual_hue_distribution=source_hues.tolist(),safe_candidates=len(reps))

# Reuse only banks provably unused by actual selectable geometry in each
# row. This is the same MMC5 256KiB CHR, not a new atlas or memory device.
# Source palette assignment and live 16-phase world index are unchanged;
# map redundant source phase states to a small per-palette tile codebook.
seed=Path(a.seed_rom).read_bytes();dst=bytearray(seed);newC=C.copy();newAP=[q.copy()for q in Q.AP];newcats=np.zeros((18,64),np.uint8)
for k,v in domain.items():
 if len(v)==1:newcats[k]=next(iter(v))
records=[];newpatterns={};splitmaps={};P0=hashlib.sha256(rom).hexdigest()
assert bytes(dst[:16+1048576])==rom[:16+1048576]

def trainbank(r,b,ix,kind,old):
 tr=ix[~held[ix]];te=ix[held[ix]]
 if len(tr)<a.min_support:return old,dict(train=len(tr),test=len(te),fallback=True)
 X=A[tr,r*8:r*8+8].astype(np.float32);pi=S[tr,r]>>6;mat=D[tr,r]['tex'];uv=np.stack([D[tr,r]['u'],D[tr,r]['v']],1)
 z,reps,meta=fit_candidates(old,X,pi,mat,uv);q=reps[0];return q[2],meta|dict(train=len(tr),test=len(te),method=q[1],score=q[0],edge=q[5],RGB=q[3])

def install(r,b,z,meta):
 i=16+1048576+b*4096+(160+r)*16;dst[i:i+16]=pack(z);newpatterns[(r,b)]=z.copy();newcats[r,b]=1;records.append(dict(row=r,bank=b)|meta)

# Static plane bank b1 shares exactly one floor pattern across all
# colored palettes. Split only if a bank is physically unused; high
# source support takes priority. Otherwise keep the earlier safe D.
for r in range(9,16):
  free=sorted(set(range(62))-{b for (rr,b)in domain if rr==r});idx=np.flatnonzero((Z[:,r]==1)&(D[:,r]['mask']==1)&(M[:,r,0]>=56)&((S[:,r]&63)==1));pi=S[idx,r]>>6
  contexts=sorted((p for p in (1,2) if int(np.sum(pi==p))>=a.min_support),key=lambda p:-int(np.sum(pi==p)))
  selected=[]
  for p,b in zip(contexts,free):
   ix=idx[pi==p];q,m=trainbank(r,b,ix,1,unpack(r,1));install(r,b,q,m|dict(kind='static',palette=p,prior_bank=1));newC[:,r]=np.where((C[:,r]&63==1)&(C[:,r]>>6==p),(p*64+b),newC[:,r]);selected.append(p)
  ix=idx[~np.isin(pi,selected)];q,m=trainbank(r,1,ix,1,unpack(r,1));install(r,1,q,m|dict(kind='static_remaining',palette_contexts=sorted(set((S[ix,r]>>6).tolist())),prior_bank=1))

for k in range(2):
 r=16+k;free=sorted(set(range(62))-{b for (rr,b)in domain if rr==r});assert len(free)>=14
 # All 16 phases remain for gray/warm. Additional independent green
 # and blue use 9/5 or 10/6 groups. These use spare patterns from this
 # row only, and never overwrite any actual wall pattern.
 nG=(len(free)*2)//3;nB=len(free)-nG;splitmaps[str(r)]={}
 for p,bankids in [(0,list(range(18,34))),(3,list(range(2,18))),(1,free[:nG]),(2,free[nG:])]:
  oldbase=2 if p==3 else 18
  valid=(Z[:,r]==1)&(D[:,r]['mask']==1)&(M[:,r,0]>=56)&(S[:,r]>>6==p)&((S[:,r]&63)>=oldbase)&((S[:,r]&63)<oldbase+16)
  idx=np.flatnonzero(valid);phase=(S[idx,r]&63)-oldbase;K0=len(bankids)
  # Weighted training-only nearest matching in actual source projected
  # RGB and mean central texture coordinates. Stable cluster anchors are
  # selected by farthest coverage of weighted phase mean source color.
  if K0==16:groups=np.arange(16)
  else:
   means=[];weights=[]
   for t in range(16):
    ix=idx[(phase==t)&~held[idx]];weights.append(len(ix))
    if len(ix):
     X=A[ix,r*8:r*8+8].astype(np.float32);m=X.mean(0);uv=np.stack([D[ix,r]['u'],D[ix,r]['v']],1)%(64);ang=uv*2*np.pi/64;feat=np.r_[m.reshape(-1)/np.sqrt(192),8*np.sin(ang).mean(0),8*np.cos(ang).mean(0)]
    else:feat=np.zeros(196)
    means.append(feat)
   F=np.array(means);w=np.array(weights);dist=((F[:,None]-F[None])**2).sum(2);cent=[int(w.argmax())]
   while len(cent)<K0:
    merit=(dist[:,cent].min(1)+1)*np.sqrt(w+1);merit[cent]=-1;cent.append(int(merit.argmax()))
   for _ in range(5):
    groups=dist[:,cent].argmin(1)
    for j in range(len(cent)):
     ix=np.flatnonzero(groups==j)
     if len(ix):cent[j]=int(ix[np.argmin(dist[ix[:,None],ix]@np.sqrt(w[ix]+1))])
   groups=dist[:,cent].argmin(1)
   # All active original phase IDs still map through the same live index.
  for j,b in enumerate(bankids):
   ids=np.flatnonzero(groups==j);ix=idx[np.isin(phase,ids)];old=unpack(r,oldbase+int(ids[0]) if len(ids) else oldbase);q,m=trainbank(r,b,ix,1,old);install(r,b,q,m|dict(kind='dynamic',palette=p,prior_phases=ids.tolist()))
  for t in range(16):newAP[k][p*64+t]=p*64+bankids[int(groups[t])]
  splitmaps[str(r)][str(p)]=[int(x)for x in newAP[k][p*64:p*64+16]]

# Patch exactly the physical per-profile art selector bytes, bottom
# triple lookup shared row15, and two original AP lookup table pages.
# All branch/control code, geometry IDs, actual palette high bits,
# plane category, source world UV computation and hardware unchanged.
pk=json.load(open(B/'world-material-packing.json'));banks=pk['actual_art_physical_banks'];bottom=pk['bottom_base'];patches={}
for i,r in np.argwhere(newC!=C):
 i,r=int(i),int(r);v=int(newC[i,r]);old=int(C[i,r]);assert v>>6==old>>6 and newcats[r,v&63]==newcats[r,old&63]==1
 if r<15:off=16+banks[i//512]*8192+((i//256)&1)*4096+(i&255)+r*256
 else:off=16+4*8192+bottom+(r-15)*256+rom[16+4*8192+i]
 assert rom[off]==old,(i,r,off,rom[off],old)
 assert off not in patches or patches[off]==v;patches[off]=v
for off,v in patches.items():dst[off]=v
ap_offsets=[]
for k in range(2):
 b=Q.AP[k].astype(np.uint8).tobytes();starts=[];start=0
 while True:
  i=rom.find(b,start)
  if i<0:break
  starts.append(i);start=i+1
 assert len(starts)==2;off=starts[k];ap_offsets.append(off)
 dst[off:off+256]=newAP[k].astype(np.uint8).tobytes()
# Native output for independent training/heldout samples, no actual
# controller route has been used for learning or mapping.
newS=S.copy()
for r in range(9,16):
 for m in records:
  if m['row']==r and m['kind']=='static':
   p=m['palette'];q=(S[:,r]&63==1)&(S[:,r]>>6==p);newS[q,r]=p*64+m['bank']
for k in range(2):
 r=16+k;old=S[:,r]&63;pi=S[:,r]>>6
 for p in range(4):
  base=2 if p==3 else 18;sel=(pi==p)&(old>=base)&(old<base+16);newS[sel,r]=newAP[k][p*64+old[sel]-base]
assert np.array_equal(newS>>6,S>>6)
for r in range(18):
 changed=(newS[:,r]!=S[:,r]);assert np.all(Z[changed,r]==1)and np.all(newcats[r,newS[changed,r]&63]==1)
# Quantify the held-out palette-context gains against original and D/E.
Pats=lambda raw,r,b:np.array([[(raw[16+1048576+b*4096+(160+r)*16+y]>>(7-x)&1)|((raw[16+1048576+b*4096+(160+r)*16+8+y]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
report={}
for name,raw,sel in [('V30',rom,S),('D/E',seed,S),('F',dst,newS)]:
 sums=collections.defaultdict(lambda:np.zeros(5,np.float64))
 for r in range(18):
  ids=np.flatnonzero(held&(Z[:,r]==1)&(D[:,r]['mask']==1)&(M[:,r,0]>=56));y=A[ids,r*8:r*8+8].astype(np.float32)
  if not len(ids):continue
  bs=sel[ids,r]&63;pi=sel[ids,r]>>6;patterns=np.stack([Pats(raw,r,b)for b in range(64)]);q=patterns[bs];pred=PAL.mean(0)[pi[:,None,None],q]
  e=((y-pred)**2).mean((1,2,3));h=(hue(y.mean((1,2)))==hue(pred.mean((1,2))));se=edge(y);ne=edge(pred)
  groups={'all':np.ones(len(ids),bool),'bottom':np.ones(len(ids),bool)if r>=16 else np.zeros(len(ids),bool)}|{f'palette{p}':pi==p for p in range(4)}
  for k,z in groups.items():sums[k]+=np.array([z.sum(),e[z].sum(),h[z].sum(),se[z].sum(),ne[z].sum()])
 report[name]={k:dict(tiles=int(n),RGB_MSE=e/max(1,n),hue_correct=int(h),source_edge=se/max(1,n),native_edge=ne/max(1,n))for k,(n,e,h,se,ne)in sums.items()}
(O/'split.nes').write_bytes(dst);np.save(O/'columns.npy',newC);np.save(O/'newAP.npy',newAP);np.save(O/'categories.npy',newcats);np.save(O/'sample-selectors.npy',newS)
meta=dict(parent_ROM_sha256=P0,seed_ROM_sha256=hashlib.sha256(seed).hexdigest(),candidate_ROM_sha256=hashlib.sha256(dst).hexdigest(),mapper='standard MMC5; 1MiB PRG+256KiB CHR; same 6502 instructions, phase LUT and ExRAM',patched_physical_static_lookup_bytes=len(patches),changed_profile_selectors=int((newC!=C).sum()),actual_AP_offsets=ap_offsets,split_AP=splitmaps,records=records,heldout=report,source_selector_changed_samples=int((newS!=S).sum()))
(O/'split-fit.json').write_text(json.dumps(meta,indent=2));print(json.dumps({k:v for k,v in meta.items()if k not in ('records','split_AP')},indent=2),flush=True)
