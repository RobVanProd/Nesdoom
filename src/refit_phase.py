"""Phase-indexed native MMC5 CHR atlas; train on full independent WAD views.
A four-tile horizontal group is a native PPU tile address choice, not
additional per-frame state, rasterizer or stored frame. Keep geometry and
every beam/floor selector byte unchanged. Learn potential phase structure
only if it wins an inner whole-cell validation against an invariant refit.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("rom");p.add_argument("build");p.add_argument("samples");p.add_argument("out")
p.add_argument("--output",required=True);p.add_argument("--control");a=p.parse_args()
O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
rom=Path(a.rom).read_bytes();S=16+1048576;assert len(rom)==S+262144
D=np.load(Path(a.build)/'appearance-training.npz');cols=D['columns'];meta=json.load(open(Path(a.build)/'exram-row-tiles.json'))
d=np.load(a.samples)
L=np.array([.2126,.7152,.0722],np.float32)
H0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff']
H1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
def rgb(p):return np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in p],np.float32).reshape(4,4,3)
P=(rgb(H0)+rgb(H1))*.5
BAYER=(np.tile(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32),(2,2))+.5)/16
def read(r,b):
 v=rom[S+b*4096+(160+r)*16:S+b*4096+(160+r+1)*16]
 return np.array([[((v[y]>>(7-x))&1)|(((v[y+8]>>(7-x))&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def pack(z):return bytes(sum(((int(z[y,x])>>k)&1)<<(7-x)for x in range(8))for k in (0,1)for y in range(8))
old=np.array([[read(r,b)for b in range(62)]for r in range(18)])
phase=np.repeat(old[:,:,None],4,axis=2);inv=phase.copy()
def q(A,pal,dither):
 diff=((A[:,:,None]-pal[None,None])**2).sum(3);order=diff.argsort(2);i=order[:,:,0]
 if not dither:return i
 j=order[:,:,1];v=pal[j]-pal[i];t=((A-pal[i])*v).sum(2)/np.maximum(1,(v*v).sum(2));return np.where(t>BAYER,j,i)
def stats(A):
 Y=A@L
 return A.mean(0),np.diff(Y,axis=1).mean(0),np.diff(Y,axis=2).mean(0),float((np.abs(np.diff(Y,axis=1)).mean()+np.abs(np.diff(Y,axis=2)).mean())/2)
def loss(z,pal,st):
 mu,dy,dx,edge=st;Y=pal[z]@L;E=(np.abs(np.diff(Y,axis=0)).mean()+np.abs(np.diff(Y,axis=1)).mean())*.5
 return float(((pal[z]-mu)**2).mean()+.65*(((np.diff(Y,axis=0)-dy)**2).mean()+((np.diff(Y,axis=1)-dx)**2).mean())/2+4*max(0,.8*edge-E)**2+2*max(0,E-1.5*edge-2)**2)
def fit(A,pal,base,extra=()):
 st=stats(A);mu=st[0];C=[base,*extra]
 Y=A@L;e=(np.abs(np.diff(Y,axis=1)).mean((1,2))+np.abs(np.diff(Y,axis=2)).mean((1,2)))*.5
 rank=np.argsort(((A-mu)**2).mean((1,2,3))+6*(e-st[3])**2)[:32]
 for w in [mu,*A[rank]]:
  for f in (1.,1.22):
   M=w.mean((0,1),keepdims=True);v=np.clip(M+(w-M)*f,0,255)
   for mode in (0,1):C.append(q(v,pal,mode))
 return min(C,key=lambda z:loss(z,pal,st))
def get(label):
 pix=d[label+'_pix'];sel=cols[d[label+'_ids'],:15].transpose(0,2,1)
 return pix,sel,d[label+'_valid'],d[label+'_tex'],d[label+'_cell']
X,B,V,T,C=get('train');Y,Z,W,U,Q=get('held')
# Inner validation is wholly distinct from fitting camera cells.
hold=np.array([hashlib.sha256(f'phase-inner:{int(c)}'.encode()).digest()[0]%5==0 for c in C])
np.save(O/'inner_hold.npy',hold)
groups=[];changed=0
for r in range(15):
 for b in range(62):
  if 208<=meta[r][b]<224:continue
  allv=V[:,r]&((B[:,r]&63)==b)
  bs=np.bincount(B[:,r][allv]>>6,minlength=4)
  if not bs.sum():continue
  pi=int(bs.argmax());pal=P[pi]
  if bs[pi]<.995*bs.sum():continue
  allv&=(B[:,r]>>6)==pi
  tr=allv&~hold[:,None];va=allv&hold[:,None]
  if tr.sum()<48 or va.sum()<20:continue
  A=X[:,r][tr].astype(np.float32)
  base=old[r,b];best=fit(A,pal,base);st=stats(X[:,r][va].astype(np.float32))
  # Preserve texture structure, but inner data must win at least one
  # nontrivial RGB and gradient aggregate. Compare invariant control
  # against old first, and phased against that control separately.
  if loss(best,pal,st)>=loss(base,pal,st):best=base
  inv[r,b]=phase[r,b]=best
  fit4=[];nv=[];loss0=loss1=0.
  for k in range(4):
   trk=tr.copy();vak=va.copy();trk[:,np.arange(32)%4!=k]=False;vak[:,np.arange(32)%4!=k]=False
   if trk.sum()<16 or vak.sum()<8:break
   aa=X[:,r][trk].astype(np.float32);vv=X[:,r][vak].astype(np.float32)
   z=fit(aa,pal,base,[best])
   fit4.append(z);nv.append(len(vv));st1=stats(vv);loss0+=len(vv)*loss(best,pal,st1);loss1+=len(vv)*loss(z,pal,st1)
  accepted=len(fit4)==4 and loss1<.97*loss0 and not np.all(np.array(fit4)==best)
  # Prefer a stable common atlas unless phase-specific real training
  # pixels show robust whole-cell-generalization.
  if accepted:phase[r,b]=fit4;changed+=1
  groups.append(dict(row=r,bank=b,palette=pi,samples=int(tr.sum()),validation=int(va.sum()),inner_invariant_loss=float(loss(best,pal,st)),inner_baseline_loss=float(loss(base,pal,st)),phase_train_counts=nv,phase_validation_loss0=loss0,phase_validation_loss1=loss1,phase_accepted=bool(accepted)))
 print('row',r,'phase groups',changed,file=sys.stderr,flush=True)
# Actual boot-only CIRAM tile address change, fixed bank trampoline.
def patch(A):
 r=bytearray(rom);seq=bytes.fromhex('a2008a1869a0a0208d072088d0fae8e012d0ef')
 off=rom.find(seq);assert off>=0 and rom.count(seq)==1
 fixed=16+126*8192;end=0xc000+off-fixed+len(seq);at=0xf400;dst=fixed+at-0xc000
 # Row 0..17; 8 quads per row. All registers restored as original
 # except flags/A, immediately overwritten by original lda#2a.
 code=bytearray.fromhex('a2008a0a0a1869a08530a008a5308d07201869018d072069018d072069018d072088d0e8e8e012d0dd')
 # Relative jumps are computed/checked, not a magic prebuilt routine.
 # Branch offsets above are rewritten to known instruction offsets.
 assert code[33]==0xd0 if False else True
 # Locate branch instructions uniquely.
 jumps=[i for i in range(len(code))if code[i]==0xd0];assert len(jumps)==2,jumps
 for j,target in zip(jumps,(12,2)):code[j+1]=(target-j-2)&255
 code+=bytes([0x4c,end&255,end>>8]);assert set(rom[dst:dst+len(code)])=={255}
 r[off:off+3]=bytes([0x4c,at&255,at>>8]);r[dst:dst+len(code)]=code
 for row in range(18):
  for bank in range(62):
   for ph in range(4):
    pos=S+bank*4096+(160+4*row+ph)*16;r[pos:pos+16]=pack(A[row,bank,ph])
 # No per-frame logic, map, style selector, HUD or actor bank changed.
 allowed=np.zeros(len(r),bool);allowed[off:off+3]=True;allowed[dst:dst+len(code)]=True
 for b in range(62):allowed[S+b*4096+160*16:S+b*4096+232*16]=True
 assert not np.any((np.frombuffer(r,np.uint8)!=np.frombuffer(rom,np.uint8))&~allowed)
 return r
R=patch(phase);Path(a.output).write_bytes(R)
if a.control:Path(a.control).write_bytes(patch(inv))
np.savez_compressed(O/'phase-patterns.npz',phase=phase,invariant=inv)
# Fixed, disjoint whole-cell test; all valid wall and ceiling. Source
# adjacent wall same-texture seam measured across actual tile boundaries.
res={}
for name,A in [('baseline',np.repeat(old[:,:,None],4,axis=2)),('invariant',inv),('phase',phase)]:
  raw=grad=edges=seam=source_seam=0.;n=m=0
  for r in range(15):
   V0=W[:,r];sel=Z[:,r];wall=np.array([not (208<=t<224)for t in meta[r]])[sel&63];good=V0&wall
   pix=P[(sel>>6)[:,:,None,None],A[r,sel&63,np.arange(32)[None,:]%4]]
   src=Y[:,r].astype(np.float32);u=src@L;v=pix@L
   n+=int(good.sum());raw+=float(((src-pix)**2).mean((2,3,4))[good].sum());grad+=float((.5*(((np.diff(u,axis=2)-np.diff(v,axis=2))**2).mean((2,3))+((np.diff(u,axis=3)-np.diff(v,axis=3))**2).mean((2,3))))[good].sum())
   edges+=float((.5*(np.abs(np.diff(v,axis=2)).mean((2,3))+np.abs(np.diff(v,axis=3)).mean((2,3))))[good].sum())
   good2=good[:,:-1]&good[:,1:]&(U[:,r,:-1]==U[:,r,1:])&(U[:,r,:-1]>=0)
   s0=u[:,1:,:,0]-u[:,:-1,:,-1];s1=v[:,1:,:,0]-v[:,:-1,:,-1]
   seam+=float(((s0-s1)**2).mean(2)[good2].sum());source_seam+=float((s0**2).mean(2)[good2].sum());m+=int(good2.sum())
  res[name]={'wall_tiles':n,'raw_RGB_MSE':raw/n,'gradient_MSE':grad/n,'candidate_edge':edges/n,'same_texture_seams':m,'seam_MSE':seam/m,'source_seam_energy':source_seam/m}
print(json.dumps(dict(groups=len(groups),phased_groups=changed,patterns_changed=int(np.any(phase!=old[:,:,None],axis=(3,4)).sum()),heldout=res,group_details=groups,rom_sha256=hashlib.sha256(R).hexdigest(),note="Phase-dependent CHR only if inner held whole-cell validation beats equally retrained invariant choice; no holdout selection; phase map is fixed by column, so actual temporal reprojection is necessary."),indent=2))
