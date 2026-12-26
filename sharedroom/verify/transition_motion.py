"""Independent native old coverage-switch vs new axis-key transfer audit.
Actual standard core RGB, exact physical source scalar oracle. Categories
derived from native view state/heading only; no route is used in fit."""
import argparse,csv,json,math
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('--workers',type=int,default=7);a=p.parse_args()
B=Path(a.captures);G=json.load(open(Path(a.build)/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];L=np.array([.2126,.7152,.0722],np.float32);m=np.ones((36,56),bool);m[18:20,27:29]=False
def pose(t):return X0+int(t['x'])*S,Y0-int(t['y'])*S,int(t['yaw'])
def init():
 global W
 W=Wad(a.wad)
def ref(q):
 x,y,yaw=q;rgb,_,_=W.view(x,y,yaw,0,width=256,height=144);return q,low(255*np.power(rgb[:,16:240].astype(np.float32)/255,.78))
def low(x):return x.reshape(36,4,56,4,3).mean((1,3))
def read(d,r,s):
 t=list(csv.DictReader(open(d/(r+s+'.csv'))));im=np.memmap(d/(r+s+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3);ram=np.memmap(d/(r+s+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048);return t,im,ram
def od(r,s):
 d=B.resolve().parent/'depthrow-final'/'captures';return d if (d/(r+s+'.rgb')).exists()else B/'v24-controls'
new=B/'captures';selected={};refs=set();cats=['old_coverage_transfer','axis_key_transfer','axis_inside','axis_lane_change','ordinary_motion']
dirs=[(1,0),(1,1),(0,1),(-1,1)]
for r in ('room','spin','wallface','approach-offset','approach-odd','diag-offset','approach-oblique'):
 t,_,ram=read(new,r,'');t0,_,oldram=read(od(r,''),r,'');assert all(pose(q)==pose(z)for q,z in zip(t,t0))
 ids=[i for i in range(3,len(t)-2)if t[i]['mode']=='1' and t[i-1]['mode']=='1'and pose(t[i])!=pose(t[i-1]) and not(int(t[i]['pad'])&16)]
 cat={k:[]for k in cats}
 for i in ids:
  f=lambda j:oldram[j,0x9c]==1 and int(oldram[j,0x92])*14+int(oldram[j,0x93])>=1440
  k0=int(ram[i-1,0x91]);k1=int(ram[i,0x91]);ax0=k0%5==0;ax1=k1%5==0
  # Old coverage transfer while staying within one cardinal-key
  # family: excludes heading-family switches, measures precisely
  # the V24 source spatial branch discontinuity solved by generalization.
  if f(i)!=f(i-1) and k0==k1:cat['old_coverage_transfer'].append(i)
  if ax0!=ax1:cat['axis_key_transfer'].append(i)
  elif ax0 and ax1 and k0==k1:
   dx,dy=dirs[(k1//5)%4]
   t0=-int(ram[i-1,0x9d])*dy+int(ram[i-1,0x9e])*dx;t1=-int(ram[i,0x9d])*dy+int(ram[i,0x9e])*dx
   cat['axis_lane_change' if t0!=t1 else 'axis_inside'].append(i)
  elif not ax0 and not ax1:cat['ordinary_motion'].append(i)
 selected[r]={}
 for k,ii in cat.items():
  cap=30;keep=[ii[j]for j in np.linspace(0,len(ii)-1,min(cap,len(ii)),dtype=int)] if ii else []
  selected[r][k]=keep;refs.update(pose(t[j])for i in keep for j in (i-1,i))
with Pool(a.workers,initializer=init)as pool:Q=dict(pool.imap(ref,sorted(refs),chunksize=3))
out={}
for suffix,core in [('','nestopia'),('-fce','fceumm')]:
 out[core]={};allstats={k:[]for k in cats}
 for r,cs in selected.items():
  T,A0,_=read(od(r,suffix),r,suffix);U,A1,_=read(new,r,suffix);assert all(pose(t)==pose(u)for t,u in zip(T,U))
  out[core][r]={}
  for k,ii in cs.items():
   samples=[];dot=np.zeros(2);en=np.zeros(2);srcE=0.
   for i in ii:
    ref0=Q[pose(T[i-1])];ref1=Q[pose(T[i])];q=(ref1-ref0)@L
    F=[low(A[i+1,24:168,16:240].astype(np.float32))for A in (A0,A1)]
    F0=[low(A[i,24:168,16:240].astype(np.float32))for A in (A0,A1)]
    e=[float(((z-ref1)**2)[m].mean())for z in F];d=[(a-b)@L for a,b in zip(F,F0)];e0=[float(abs(z-q)[m].mean())for z in d]
    z0=[float((z*q)[m].sum())for z in d];ze=[float((z[m]**2).sum())for z in d];qe=float((q[m]**2).sum())
    samples.append((e,e0,z0,ze,qe));allstats[k].append(samples[-1])
   if samples:
    E=np.array([z[0]for z in samples]);D=np.array([z[1]for z in samples]);dots=np.sum([z[2]for z in samples],axis=0);ens=np.sum([z[3]for z in samples],axis=0);ss=sum(z[4]for z in samples)
    out[core][r][k]=dict(samples=len(samples),MSE=E.mean(0).tolist(),source_delta_MAE=D.mean(0).tolist(),source_delta_corr=(dots/np.maximum(1,np.sqrt(ss*ens))).tolist())
 out[core]['aggregate']={}
 for k,v in allstats.items():
  if not v:continue
  E=np.array([z[0]for z in v]);D=np.array([z[1]for z in v]);dots=np.sum([z[2]for z in v],axis=0);ens=np.sum([z[3]for z in v],axis=0);ss=sum(z[4]for z in v)
  out[core]['aggregate'][k]=dict(samples=len(v),MSE=E.mean(0).tolist(),source_delta_MAE=D.mean(0).tolist(),source_delta_corr=(dots/np.maximum(1,np.sqrt(ss*ens))).tolist(),actual_still_MSE_improved=int((E[:,1]<E[:,0]).sum()))
print(json.dumps(dict(versions=['v24','v25'],source_poses=len(refs),sampled_callbacks=selected,results=out,note='Old coverage transfers restrict extra-anchor enter/exit within the same cardinal key. Axis-key transfers test the remaining change from real depth-family to refined nonaxis. Axis lane changes separate different source lateral coordinates. Categories overlap deliberately only old transfer within axis. Independent scalar source WAD exact physical camera; known single native frame publication lag.'),indent=2))
