"""Shared native 2bpp source-plane material/gradient dictionary.
Keep the geometry, world-mapped UV/phase, palette selection, fixed
tile positions, PRG, and all wall patterns exact. Learn safe plane
pattern bytes jointly across actual palette contexts from independent
source-world poses. A is unconstrained RGB-only; B uses true source
texture medoids, world-UV-anchored dithering, joint-palette gradient
cost and hue/contrast checks. C adds separately fitted ceiling art.
Source-hue revision: relax the original oversaturated pattern constraint; select on the measured source class distribution, contrast and gradients."""
import argparse,collections,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('rom');p.add_argument('build');p.add_argument('out');p.add_argument('--min-support',type=int,default=12);a=p.parse_args()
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
  obj=rgb+.42*grad+6*lo*lo+.4*hi*hi+500*hue_loss
  reps.append((obj,name,z.copy(),rgb,grad,en))
 assert reps
 reps.sort(key=lambda z:(z[0],z[1],z[2].tobytes()))
 return rgbOnly,reps,dict(source_edge_energy=target,world_UV_dither_phase=[int(u0),int(v0)],palette_support=n.astype(int).tolist(),original_hue=old_hue.astype(int).tolist(),source_actual_hue_distribution=source_hues.tolist(),safe_candidates=len(reps))
# Learn patterns per native row/bank independently. All samples are
# exact source geometry matched at tile center and >=56/64 category.
chosenA={};optionB={};records={};oldp={};sampledata={}
for r in range(18):
 for b in range(62):
  k=(r,b);kind=safe.get(k,0)
  if not kind:continue
  valid=(Z[:,r]==kind)&((S[:,r]&63)==b)&(D[:,r]['mask']==kind)&(M[:,r,kind-1]>=56)
  train=np.flatnonzero(valid&~held);test=np.flatnonzero(valid&held);old=unpack(r,b);oldp[k]=old
  if len(train)<a.min_support:continue
  X=A[train,r*8:r*8+8].astype(np.float32);pi=S[train,r]>>6;mat=D[train,r]['tex'];uv=np.stack([D[train,r]['u'],D[train,r]['v']],1);x,opts,meta=fit_candidates(old,X,pi,mat,uv);chosenA[k]=x;optionB[k]=opts;records[k]=meta|dict(row=r,bank=b,kind='floor'if kind==1 else'ceiling',train=int(len(train)),held=int(len(test)));sampledata[k]=test
 print('plane row',r,'fitted',sum(k[0]==r for k in optionB),'safe',sum(k[0]==r for k in safe),flush=True)
# Keep dynamically world-phase-selected banks visibly meaningful. Do
# not synthesize screen flicker. Within each original 16-phase bank
# family, choose a near-optimal distinct source pattern if possible.
chosenB={}
for r in range(18):
 groups=[list(range(2,18)),list(range(18,34)),[0,1],list(range(34,62))]if r in (16,17)else[list(range(62))]
 for gg in groups:
  used=set()
  for b in sorted(gg,key=lambda b:-records.get((r,b),{}).get('train',0)):
   k=(r,b)
   if k not in optionB:continue
   opts=optionB[k];q=opts[0];best=q[0]
   if r in (16,17)and b in range(2,34):
    distinct=[v for v in opts if v[2].tobytes()not in used and v[0]<=best*1.12+12]
    if distinct:q=distinct[0]
   chosenB[k]=q[2];used.add(q[2].tobytes());records[k].update(chosen_B=q[1],B_score=q[0],B_expected_RGB=q[3],B_gradient=q[4],B_edge_energy=q[5])
def write_rom(name,floor,ceiling):
 dst=bytearray(rom);changes=[]
 for k in sorted(safe):
  r,b=k;kind=safe[k];q=(floor if kind==1 else ceiling).get(k)
  if q is None or np.array_equal(q,oldp[k]):continue
  start=16+1048576+b*4096+(160+r)*16;dst[start:start+16]=pack(q);changes.append(dict(row=r,bank=b,kind='floor'if kind==1 else'ceiling'))
 assert bytes(dst[:16+1048576])==rom[:16+1048576]
 P0=O/(name+'.nes');P0.write_bytes(dst);return dict(sha256=hashlib.sha256(dst).hexdigest(),changed_plane_patterns=len(changes),changes=changes,changed_bytes=int(np.count_nonzero(np.frombuffer(rom,np.uint8)!=np.frombuffer(dst,np.uint8))),PRG_byte_exact=True)
def evaluate():
 out={}
 for name,patterns,ceil in [('V30',{},{}),('A',chosenA,{}),('B',chosenB,{}),('C',chosenB,chosenB)]:
  rep={}
  for split in ('heldout',):
   s={k:np.zeros(6,np.float64)for k in ('floor','floor_static','floor_bottom','ceiling')}
   for (r,b),ix in sampledata.items():
    if not len(ix):continue
    kind=safe[(r,b)];q=(patterns if kind==1 else ceil).get((r,b),oldp[(r,b)]);y=A[ix,r*8:r*8+8].astype(np.float32);pi=S[ix,r]>>6;pred=PAL.mean(0)[pi[:,None,None],q[None]]
    e=np.mean((y-pred)**2,axis=(1,2,3));L0=y@L;L1=pred@L;g=((np.diff(L0,axis=1)-np.diff(L1,axis=1))**2).mean((1,2))+((np.diff(L0,axis=2)-np.diff(L1,axis=2))**2).mean((1,2));x0=L0-L0.mean((1,2),keepdims=True);x1=L1-L1.mean((1,2),keepdims=True);corr=(x0*x1).mean((1,2))/np.maximum(1,x0.std((1,2))*x1.std((1,2)))
    v=np.array([len(ix),float(e.sum()),float(g.sum()*.5),float(edge(y).sum()),float(edge(pred).sum()),float(corr.sum())]);s['floor'if kind==1 else'ceiling']+=v
    if kind==1:s['floor_bottom'if r>=16 else'floor_static']+=v
   rep[split]={k:dict(tiles=int(n),RGB_MSE=e/max(1,n),gradient_MSE=g/max(1,n),source_edge_energy=se/max(1,n),native_edge_energy=ne/max(1,n),luminance_structure_corr=c/max(1,n))for k,(n,e,g,se,ne,c)in s.items()}
  out[name]=rep
 return out
meta=dict(safe_floor_banks=sum(v==1 for v in safe.values()),safe_ceiling_banks=sum(v==2 for v in safe.values()),fitted_floor_banks=sum(safe[k]==1 for k in optionB),fitted_ceiling_banks=sum(safe[k]==2 for k in optionB),native_plane_scope='existing CHR plane-only patterns; exact original geometry, world UV lookup, plane palette selectors; no art asset copied from BX3D',heldout=evaluate(),per_pattern=list(records.values()),phase_pattern_diversity={str(r):{n:len(set(q.get((r,b),oldp.get((r,b))).tobytes()for b in range(2,34)if (r,b)in oldp))for n,q in [('original',{}),('A',chosenA),('B',chosenB)]}for r in (16,17)},ROMs={'A':write_rom('floor-rgb',chosenA,{}),'B':write_rom('floor-structured',chosenB,{}),'C':write_rom('floor-ceiling-structured',chosenB,chosenB)})
(O/'plane-fit.json').write_text(json.dumps(meta,indent=2));print({k:v for k,v in meta.items()if k not in ('per_pattern','ROMs')},flush=True)
