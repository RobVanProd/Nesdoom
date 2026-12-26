"""Independent mixed-trajectory pose/error check, no trajectory in encoder.
Sample actual native callbacks, compare exact WAD source pose. Split
anchor boundary transitions from anchor interior and baseline-only."""
import argparse,csv,json,math,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('--workers',type=int,default=7);a=p.parse_args()
B=Path(a.captures);G=json.load(open(Path(a.build)/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];L=np.array([.2126,.7152,.0722],np.float32)
m=np.ones((36,56),bool);m[18:20,27:29]=False
def pose(t):return X0+int(t['x'])*S,Y0-int(t['y'])*S,int(t['yaw'])
def init():
 global W
 W=Wad(a.wad)
def ref(q):
 x,y,yaw=q;rgb,_,_=W.view(x,y,yaw,0,width=256,height=144);return q,low(255*np.power(rgb[:,16:240].astype(np.float32)/255,.78))
def low(x):return x.reshape(36,4,56,4,3).mean((1,3))
def read(d,r,s):
 t=list(csv.DictReader(open(d/(r+s+'.csv'))));im=np.memmap(d/(r+s+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3);ram=np.memmap(d/(r+s+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048);return t,im,ram
old=B.resolve().parent/'scrollroom-final'/'lateral-final';new=B/'captures'
selected={};refs=set()
# Preselect stride-based active moving samples and every second anchor
# selection boundary on real mixed turn/movement. No arbitrary mutation
# of player coordinates or forced intermediate publication states.
for r in ('room','spin','wallface','approach-offset'):
 t,_,ram=read(new,r,'');eligible=[i for i in range(3,len(t)-2)if t[i]['mode']=='1'and t[i-1]['mode']=='1'and pose(t[i])!=pose(t[i-1]) and not int(t[i]['pad'])&16]
 cat={'switch':[],'inside':[],'fallback':[]}
 for i in eligible:
  f=int(ram[i,0x9c])and int(ram[i,0x92])*14+int(ram[i,0x93])>=1440
  f0=int(ram[i-1,0x9c])and int(ram[i-1,0x92])*14+int(ram[i-1,0x93])>=1440
  cat['switch' if f!=f0 else 'inside' if f else 'fallback'].append(i)
 selected[r]={}
 for k,ii in cat.items():
  cap=36
  keep=[ii[j]for j in np.linspace(0,len(ii)-1,min(cap,len(ii)),dtype=int)] if ii else []
  selected[r][k]=keep
  refs.update(pose(t[j])for i in keep for j in (i-1,i))
with Pool(a.workers,initializer=init)as pool:Q=dict(pool.imap(ref,sorted(refs),chunksize=3))
out={}
for s,c in [('','nestopia'),('-fce','fceumm')]:
 out[c]={}
 for r,cs in selected.items():
  d0=old if (old/(r+s+'.rgb')).exists()else B/'v23-controls';T,A0,_=read(d0,r,s);U,A1,_=read(new,r,s)
  assert all(pose(t)==pose(u) for t,u in zip(T,U))
  out[c][r]={}
  for k,ii in cs.items():
   if not ii:continue
   err=[];track=[];base=[];jump=[];dot=np.zeros(2);en=np.zeros(2);sr=0.
   for i in ii:
    ref0=Q[pose(T[i-1])];ref1=Q[pose(T[i])];q=(ref1-ref0)@L;sr+=float((q[m]**2).sum())
    f=[low(A[i+1,24:168,16:240].astype(np.float32))for A in (A0,A1)]
    f0=[low(A[i,24:168,16:240].astype(np.float32))for A in (A0,A1)]
    err.append([float(((a-ref1)**2)[m].mean())for a in f])
    d=[(a-b)@L for a,b in zip(f,f0)]
    track.append([float(abs(u-q)[m].mean())for u in d]);jump.append([float(abs(u)[m].mean())for u in d])
    for j,v in enumerate(d):dot[j]+=float((q*v)[m].sum());en[j]+=float((v[m]**2).sum())
   e=np.array(err)
   out[c][r][k]=dict(samples=len(ii),native_graded_RGB_MSE=e.mean(0).tolist(),native_MSE_improved=int(sum(e[:,1]<e[:,0])),native_source_delta_MAE=np.mean(track,axis=0).tolist(),native_source_delta_corr=(dot/np.maximum(1,np.sqrt(sr*en))).tolist(),native_luma_delta_magnitude=np.mean(jump,axis=0).tolist())
print(json.dumps(dict(versions=['v23','v24'],independent_exact_source_poses=len(refs),selected_callbacks=selected,metrics=out,note='Native mixed-input control paths, equally spaced deterministic sample within each category. Source renderer reruns at exact actual physical camera. Anchor switch requires extra state entering/leaving; inside means both callbacks select extra depth state; fallback includes original free anchors. Compare RGB and ground-truth temporal source deltas; no promotion based on screen novelty alone.'),indent=2))
