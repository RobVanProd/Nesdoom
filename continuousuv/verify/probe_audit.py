"""Independent native fixed-point arithmetic and deadline audit.
Stock cores provide actual RAM/control/frame hashes. Instrumented core
cycle markers independently record native publication completion. All
results compared with immutable V31G on the same complete hard route.
A zero late counter isn't sufficient: compare true nmi/sim/pub deltas.
"""
import argparse,csv,json,statistics
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('baseline_cycles');p.add_argument('probe');p.add_argument('out');a=p.parse_args();B=Path(a.baseline);O=Path(a.probe);BC=Path(a.baseline_cycles)
def read(f):return list(csv.DictReader(open(f)))
def marks(f):
 d={};i=-1
 for line in open(f):
  z=line.split()
  if not z:continue
  if z[0]=='HOSTFRAME':i=int(z[1]);d[i]={}
  elif z[0]=='MARK':d.setdefault(i,{})[int(z[1])]=int(z[2])
 return d
def hist(x):
 x=np.asarray(x);return dict(count=int(len(x)),min=int(x.min())if len(x)else None,median=float(np.median(x))if len(x)else None,p95=float(np.quantile(x,.95))if len(x)else None,max=int(x.max())if len(x)else None)
BM=marks(BC/'combat-type1-9.log');BR=read(BC/'combat-type1-9.csv');world=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','target','visible'];time=['nmi','sim','pub','late'];art=['view_hash','scenery_hash','display_hash','wall_hash','full_hash']
res={}
for method,ndir,cdir in [('quarter_square','native','cycles'),('factored_LUT','lookup-native','lookup-cycles')]:
 res[method]={};native=O/ndir;cycles=O/cdir
 for n in (1,4,8,32):
  z={};f=cycles/f'probe{n}.log';PM=marks(f);PR=read(f.with_suffix('.csv'));aa=[];margin=[];allm=[];same=[];both=[]
  for i,(x,y)in enumerate(zip(BR,PR)):
   if x['mode']!='1' or y['mode']!='1' or not all(k in BM.get(i,{}) and k in PM.get(i,{})for k in (1,4,5,6)):continue
   a0=BM[i];a1=PM[i];allm.append(a1[5]-a1[4])
   if all(x[k]==y[k]for k in world+time):
    aa.append((a1[4]-a1[1])-(a0[4]-a0[1]));margin.append(a1[5]-a1[4]);same.append(i)
  z['instrumented_cycle']=dict(fully_aligned_callbacks=len(same),extra_logic_cycles=hist(aa),aligned_margin_cycles=hist(margin),observed_any_complete_logic_margin=hist(allm),hard_callback1725={str(k):PM.get(1725,{}).get(k)for k in (1,4,5,6)},original_hard_callback1725={str(k):BM.get(1725,{}).get(k)for k in (1,4,5,6)})
  for core,suf in [('nestopia',''),('fceumm','-fce')]:
   base=read(B/f'combat-type1-9{suf}.csv');rows=read(native/f'probe{n}{suf}.csv');R=np.fromfile(native/f'probe{n}{suf}-ram.bin',np.uint8).reshape(-1,2048);assert len(R)==len(base)==len(rows)
   idx=np.array([i for i,v in enumerate(rows)if v['mode']=='1' and i>125]);X=np.array([int(rows[i]['x'])//8 for i in idx]);Y=np.array([int(rows[i]['y'])//8 for i in idx]);yaw=np.array([int(rows[i]['yaw'])for i in idx]);distance=32-Y;u0=X-2464;ang=np.rint(np.arctan((np.arange(n)*8+4.5-128)/192.)*256/(2*np.pi)*4).astype(int);ia=ang//4;fp=ang%4;h=(yaw[:,None]+ia[None,:]+fp[None,:]/4)*2*np.pi/256;v=np.divide(np.cos(h),np.sin(h),out=np.full_like(h,1000.),where=abs(np.sin(h))>1e-12);s=np.rint(64*v).astype(int);ok=abs(s)<=127
   if method=='quarter_square':u=u0[:,None]+distance[:,None]*s//64;cnt=ok.sum(1)
   else:
    d=abs(distance)%512;q=np.where(distance[:,None]<0,-s,s);u=u0[:,None]+((d[:,None]//16)*16*q)//64+(d[:,None]%16*q)//64;cnt=ok.sum(1)+128*(abs(distance)>=512)
   u=np.where(ok,u%256,128);ram=R[idx,0x626:0x630];good=(ram[:,:min(n,8)]==u[:,:min(n,8)]).all(1)&(ram[:,8]==cnt)&(ram[:,9]==np.where(ok,u,0).sum(1)%256);assert good.all(),(method,n,core,idx[~good][:5])
   a0=np.array([int(v['pub'])for v in base]);a1=np.array([int(v['pub'])for v in rows]);make=np.array([v['mode']=='1'for v in rows]);state=np.array([all(x[k]==y[k]for k in world)for x,y in zip(base,rows)]);tc=np.array([all(x[k]==y[k]for k in time)for x,y in zip(base,rows)])
   lag=a0-a1;missing=np.flatnonzero((np.diff(a1,prepend=a1[0])<np.diff(a0,prepend=a0[0]))&make);exact=np.array([all(x[k]==y[k]for k in art)for x,y in zip(base,rows)])
   pixel={k:int(sum(x[k]!=y[k] and state[i] and tc[i] and make[i]for i,(x,y)in enumerate(zip(base,rows))))for k in art}
   z[core]=dict(callbacks=len(rows),active_native=int(make.sum()),projected_telemetry_frames=len(idx),native_check_exact_matches=int(good.sum()),sampled_native_U_values=int(len(idx)*min(n,8)),actual_valid_projection_columns=int(ok.sum()),true_finite_normal_frames=int((abs(distance)<512).sum())if method=='factored_LUT'else len(idx),exact_aligned_gameplay_and_cadence_frames=int((state&tc&make).sum()),gameplay_mismatched_active_frames=int((~state&make).sum()),cadence_mismatched_active_frames=int((~tc&make).sum()),active_all_art_hash_mismatch_on_matching_gameplay_time=pixel,first_publication_miss_callback=int(missing[0])if len(missing)else None,missed_native_updates_relative_to_parent=int(len(missing)),maximum_parent_publication_deficit=int(lag.max()),late_flag_nonzero=int(sum(v['late']!='0' for v in rows if v['mode']=='1')),first_bad_frame=int(np.flatnonzero(~(state&tc)&make)[0])if np.any(~(state&tc)&make)else None)
  res[method][str(n)]=z
  print(method,n,z['instrumented_cycle']['extra_logic_cycles'],z['instrumented_cycle']['aligned_margin_cycles'],[(k,z[k]['missed_native_updates_relative_to_parent'],z[k]['gameplay_mismatched_active_frames'])for k in ('nestopia','fceumm')],flush=True)
Path(a.out).write_text(json.dumps(res,indent=2))
