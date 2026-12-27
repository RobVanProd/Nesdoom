"""Diagnostic relaxation ONLY — not a ROM/render candidate. Determine
whether the frozen 512-column material vocabulary can satisfy spatial
and temporal fidelity if arbitrary *exact* camera-pose/screen-column
selection were granted, beyond the actual cartridge's radial constraints.
Use actual core palette inferred from native pixels and source-line
reference. No assignment from this held-out oracle used in native ROM.
"""
import argparse,csv,sys,json,hashlib,math,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from fast_source import FastWad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base');p.add_argument('candidate');p.add_argument('dictionary');p.add_argument('captures');p.add_argument('inputs');p.add_argument('cache');p.add_argument('out');a=p.parse_args();C=Path(a.captures);P=Path(a.inputs);cache=Path(a.cache);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);W=FastWad(a.wad);spec=json.load(open(P/'slow-route-spec.json'));V=np.load(Path(a.dictionary)/'profile-selectors.npy')
# Native class for every codeword pixel, independently decode real CHR.
chr=Path(a.base).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
classes=((V>>6)*4)[:,:,None,None]+pat[np.arange(18)[None,:],V&63];classes=classes.reshape(512,144,8)
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  low=max(0,yy+1-24);hi=min(144,yy+9-24)
  if low<hi:q[low:hi,xx:min(256,xx+8)]=False
 return q
def phys(r):return (int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']))
def near(r):
 x,y,*_=phys(r);return 1420<x<1700 and -2570<y<-2420
def band(r):
 x,y,*_=phys(r);return -2570<y<-2420 and (1448<=x<=1490 or 1630<=x<=1672)
def rgb_cache(rom,pad,core,ti):
 k=hashlib.sha256(Path(rom).read_bytes()+pad.read_bytes()+core.encode()+np.asarray(ti,np.uint32).tobytes()).hexdigest()
 z=np.load(cache/(k+'.npz'));assert np.array_equal(z['callbacks'],ti);return {int(i):u for i,u in zip(z['callbacks'],z['pixels'])}
def row_pixels(m):
 ids=m[0x540:0x560].astype(np.uint16)+256*(m[0x580:0x5a0].astype(np.uint16)-32)
 return classes[ids].transpose(1,0,2).reshape(144,256)
allrep={};palrep={}
for core,suffix in [('nestopia',''),('fceumm','-fce')]:
 count=[collections.Counter()for _ in range(16)]
 # Recover actual core RGB palette from independently rendered local
 # pixels, with every OAM bounding box excluded. No source art fitted.
 for e in spec:
  route=e['route'];pad=P/(route+'.pad');N=pad.stat().st_size;ti=list(range(max(1,e['approach'][0]-20),min(N-1,e['retreat'][1]+3)));m=np.fromfile(C/'candidate'/(route+suffix+'-ram.bin'),np.uint8).reshape(-1,2048);F=rgb_cache(a.candidate,pad,core,ti)
  for i in ti[::3]:
   if not m[i,0x6ef]:continue
   z=row_pixels(m[i]);ok=mask(m[i]);im=F[i];rgb=im[:,:,0].astype(np.uint32)*65536+im[:,:,1].astype(np.uint32)*256+im[:,:,2]
   for h in range(16):
    v,n=np.unique(rgb[(z==h)&ok],return_counts=True)
    for k,j in zip(v,n):count[h][int(k)]+=int(j)
 pal=[];correct=total=0
 for c in count:
  if not c:pal.append([0,0,0]);continue
  v,n=c.most_common(1)[0];pal.append([v>>16&255,v>>8&255,v&255]);correct+=n;total+=sum(c.values())
 pal=np.asarray(pal,np.float32);palrep[core]=dict(palette=pal.astype(int).tolist(),uncovered_inferred_pixel_agreement=correct/total,observed=total);print(core,palrep[core],flush=True)
 Q=pal[classes].reshape(512,-1).astype(np.float32);FQ=Q.T.copy();norm=(Q*Q).sum(1);dim=Q.shape[1];DQ=np.maximum(0,norm[:,None]+norm[None,:]-2*Q@Q.T)/dim
 for e in spec:
  route=e['route'];pad=P/(route+'.pad');N=pad.stat().st_size;ti=list(range(max(1,e['approach'][0]-20),min(N-1,e['retreat'][1]+3)))
  t=list(csv.DictReader(open(C/'baseline'/(route+suffix+'.csv'))));ram=np.fromfile(C/'candidate'/(route+suffix+'-ram.bin'),np.uint8).reshape(-1,2048);base=rgb_cache(a.base,pad,core,ti);src={};mask0={}
  for i in ti:
   k=phys(t[i]);src[i]=W.view_fast(*k,256,144)[0].astype(np.float32) if k not in src else src[k];src[k]=src[i];mask0[i]=mask(ram[i])
  # Optimization on exact approach poses including pre-entry global
  # boundary & any source held gate. Retreated identical poses select
  # identical oracle codewords; never a new time-dependent assignment.
  lo,hi=e['approach'];inds=[lo-1]+[i for i in range(lo,hi)if phys(t[i])[:3]!=phys(t[i-1])[:3]];cand=[];un=[];sflat=[]
  for i in inds:
   Z=src[i].reshape(144,32,8,3).transpose(1,0,2,3).reshape(32,-1);sflat.append(Z)
   if not ram[i,0x6ef]:cand.append(None);un.append(None);continue
   U=((Z*Z).sum(1)[:,None]+norm[None]-2*Z@FQ)/dim
   K=48;top=np.argpartition(U,K-1,axis=1)[:,:K];cand.append(top);un.append(U[np.arange(32)[:,None],top])
  # Evaluate representative tradeoff family; original outside pixels
  # locked. Each local column granted independent arbitrary selector.
  for lam in (0.,1.,4.,16.):
   back=[];prev_cost=np.zeros((32,1),np.float32)if cand[0]is None else un[0]
   for k in range(1,len(inds)):
    i,j=inds[k],inds[k-1];dS=sflat[k]-sflat[k-1];A0,B0=cand[k-1],cand[k]
    if A0 is not None and B0 is not None:
     proj=dS@FQ/dim;H=np.arange(32)[:,None];pair=DQ[A0[:,:,None],B0[:,None,:]]-2*(proj[H,B0][:,None,:]-proj[H,A0][:,:,None])
    elif A0 is None and B0 is not None:
     r0=base[j].reshape(144,32,8,3).transpose(1,0,2,3).reshape(32,-1).astype(np.float32)
     T=r0+dS;U=((T*T).sum(1)[:,None]+norm[None]-2*T@FQ)/dim;pair=U[np.arange(32)[:,None],B0][:,None,:]
    elif A0 is not None and B0 is None:
     r1=base[i].reshape(144,32,8,3).transpose(1,0,2,3).reshape(32,-1).astype(np.float32)
     T=r1-dS;U=((T*T).sum(1)[:,None]+norm[None]-2*T@FQ)/dim;pair=U[np.arange(32)[:,None],A0][:,:,None]
    else:pair=np.zeros((32,1,1),np.float32)
    e0=prev_cost[:,:,None]+lam*pair;back.append(e0.argmin(1));prev_cost=e0.min(1)+(0 if B0 is None else un[k])
   z=prev_cost.argmin(1);res={}
   for k in range(len(inds)-1,-1,-1):
    i=inds[k];c=cand[k]
    if c is not None:res[phys(t[i])]=Q[c[np.arange(32),z]].reshape(32,144,8,3).transpose(1,0,2,3).reshape(144,256,3)
    if k:z=back[k-1][np.arange(32),z]
   # Actual slow retreats can extend before approach start, those are
   # global and remain original; never synthesize an unseen oracle pose.
   def pix(i):return res.get(phys(t[i]),base[i]).astype(np.float32)
   nums=[0,0];denom=0;rd={}
   for direction in ('approach','retreat'):
    lo,hi=e[direction];b=[];c=[]
    for i in range(lo,hi):
     if near(t[i]):
      m=mask0[i];denom+=3*int(m.sum());nums[0]+=float(((base[i].astype(float)[m]-src[i][m])**2).sum());nums[1]+=float(((pix(i)[m]-src[i][m])**2).sum())
     if phys(t[i])[:3]==phys(t[i-1])[:3]or not(band(t[i])or band(t[i-1])):continue
     m=mask0[i]&mask0[i-1];ds=(src[i]-src[i-1])[m];b.append(float(np.mean(((base[i].astype(float)-base[i-1].astype(float))[m]-ds)**2)));c.append(float(np.mean(((pix(i)-pix(i-1))[m]-ds)**2)))
    rd[direction]=dict(baseline_band_MSE=float(np.mean(b)),oracle_band_MSE=float(np.mean(c)),band_regression=float(np.mean(c)/np.mean(b)-1),moves=len(b))
   z=dict(lambda_temporal=lam,oracle_near_RGB_reduction=1-nums[1]/nums[0],directions=rd,oracle_poses=len(res));allrep.setdefault(route,{}).setdefault(core,[]).append(z)
   print(route,core,'oracle',lam,'RGB',round(z['oracle_near_RGB_reduction'],3),'band',round(rd['approach']['band_regression'],3),flush=True)
(O/'codebook-relaxation.json').write_text(json.dumps(dict(palette_audit=palrep,frontier=allrep,note='Non-native diagnostic relaxation, top48 codeword dynamic program at each exact held-out source camera pose and screen column, no oracle data emitted to candidate ROM. Tests whether the material vocabulary has headroom beyond radial selection; not a rigorous infeasibility proof. All outside-local pixels locked actual baseline.'),indent=2))
