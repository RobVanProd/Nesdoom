"""Exact scalar source projection and native motion/fidelity across
expanded corridor and physically matched old-room controls."""
import argparse,csv,json,math,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('--workers',type=int,default=7);a=p.parse_args()
B=Path(a.captures);G=json.load(open(Path(a.build)/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];L=np.array([.2126,.7152,.0722],np.float32);sec=np.load(Path(a.build)/'sector.npy');mask=np.ones((144,224),bool);mask[72:80,108:116]=False;m4=mask.reshape(36,4,56,4).all((1,3))
def pose(t):return X0+int(t['x'])*S,Y0-int(t['y'])*S,int(t['yaw'])
def init():
 global W
 W=Wad(a.wad)
def ref(q):
 x,y,yaw=q;r,m,d=W.view(x,y,yaw,0,width=256,height=144);return q,(low(255*np.power(r[:,16:240].astype(np.float32)/255,.78)),W.sector(x,y))
def low(x):return x.reshape(36,4,56,4,3).mean((1,3))
def crop(A,i):return A[i,24:168,16:240]
def hash0(A,i):return hashlib.sha256(crop(A,i)[mask].tobytes()).digest()
def read(d,r,s):
 t=list(csv.DictReader(open(d/(r+s+'.csv'))));A=np.memmap(d/(r+s+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3);return t,A
def hold(A,ii):
 out=[];prev=None;h=None;n=0
 for i in ii:
  if prev is None or i!=prev+1:
   if n:out.append(n)
   h=hash0(A,i);n=1
  h1=hash0(A,i+1)
  if h1==h:n+=1
  else:out.append(n);n=1;h=h1
  prev=i
 if n:out.append(n)
 return out
routes=['legacy-turn','legacy-cardinal','legacy-diagonal','legacy-offaxis','portal','far-turn','corridor-diagonal']
pick={};refs=set()
for r in routes:
 t,_=read(B/'captures',r,'')
 groups={}
 for i in range(3,len(t)-2):
  if t[i]['mode']!='1'or t[i-1]['mode']!='1'or pose(t[i])==pose(t[i-1])or int(t[i]['pad'])&16:continue
  y=int(t[i]['y']);x=int(t[i]['x']);k=int(sec[y,x]);trans=pose(t[i])[:2]!=pose(t[i-1])[:2];turn=pose(t[i])[2]!=pose(t[i-1])[2]
  region='old_room' if y>=112 else 'adjacent_sector37' if k==37 else 'connector'
  label=region+'_'+('both' if trans and turn else 'move'if trans else 'turn')
  groups.setdefault(label,[]).append(i)
 pick[r]={}
 for label,ii in groups.items():
  # Count actual motion cadence on ALL moving/turning callbacks,
  # independently subsample source oracle for bounded render expense.
  cap=90;keep=[ii[j]for j in np.linspace(0,len(ii)-1,min(len(ii),cap),dtype=int)]
  pick[r][label]=(ii,keep);refs.update(pose(t[j])for i in keep for j in (i-1,i))
with Pool(a.workers,initializer=init)as pool:Q=dict(pool.imap(ref,sorted(refs),chunksize=3))
out={}
for suf,core in [('','nestopia'),('-fce','fceumm')]:
 out[core]={}
 for r,groups in pick.items():
  T,A1=read(B/'captures',r,suf);caps=[('scaled',A1)]
  if r.startswith('legacy'):
   U,A0=read(B/'v25-controls',r,suf);assert all(T[i]['x']==U[i]['x'] and int(T[i]['y'])-112==int(U[i]['y'])and T[i]['yaw']==U[i]['yaw']for i in range(len(T))if T[i]['mode']=='1');caps.insert(0,('v25',A0))
  out[core][r]={}
  for label,(ii,keep)in groups.items():
   out[core][r][label]={}
   for v,A in caps:
    n=len(ii);deltaDot=sourceE=actualE=err=0.;errs=[]
    for i in keep:
     src0,k0=Q[pose(T[i-1])];src1,k1=Q[pose(T[i])];F0=low(crop(A,i).astype(np.float32));F1=low(crop(A,i+1).astype(np.float32));errs.append(float(((src1-F1)**2)[m4].mean()));D=(F1-F0)@L;U=(src1-src0)@L
     deltaDot+=float((D*U)[m4].sum());actualE+=float((D[m4]**2).sum());sourceE+=float((U[m4]**2).sum());err+=float(abs(D-U)[m4].mean())
    holds=hold(A,ii);nc=sum(hash0(A,i)!=hash0(A,i+1)for i in ii)
    out[core][r][label][v]=dict(motion_ticks=n,distinct_native_RGB=nc,held_ticks_p95=float(np.percentile(holds,95)),held_ticks_max=max(holds),exact_source_pairs=len(keep),source_graded_RGB_MSE=float(np.mean(errs)),source_temporal_delta_MAE=err/len(keep),source_temporal_delta_corr=deltaDot/max(1.,math.sqrt(actualE*sourceE)))
print(json.dumps(dict(independent_scalar_reference_poses=len(refs),results=out,note='Same native movement and source-space camera poses for legacy controls. Full motion cadence measured across actual moves/turns, blocked/idle excluded. Source independently projected for deterministic evenly spaced subset per route/region/motion category. Expanded corridor cannot be played in prior V25 due declared bound; report true source agreement separately, not a false paired comparison.'),indent=2))
