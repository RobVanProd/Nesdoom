"""Independent stock cores, equal accepted simulation input and true
actual host refresh cadence. FCEuMM cold boot starts one frame later;
exclude its known power-on uninitialized RAM frames. Compare gameplay
and OAM at equal active simulation tick, not false equal video index."""
import argparse,csv,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('proof');p.add_argument('out');a=p.parse_args();Q=Path(a.proof)
keys=['mode','x','y','yaw','keys','doors','hp','ammo','shots','blocks','frags','target','visible']
def rows(f):return list(csv.DictReader(open(f)))
def states(z):return {int(v['sim']):v for v in z if 0<int(v['sim'])<10000 and v['mode']!='255'}
def complete(z):
 d={};last=-1
 for i,v in enumerate(z):
  if v['mode'] not in ('0','1','2','3'):continue
  pub=int(v['pub']);sim=int(v['sim'])
  if pub!=last and pub==sim and v['mode']=='1':d[pub]=i
  last=pub
 return d
def hist(q):
 q=np.array(q);return dict(count=len(q),p50=float(np.median(q))if len(q)else None,p95=float(np.quantile(q,.95))if len(q)else None,max=int(q.max())if len(q)else None)
res={};active={}
for name,core in [('pilot','nestopia'),('fce','fceumm')]:
 z=rows(Q/f'long-{name}.csv');b=rows(Q/f'matched-{name}-control.csv');S=states(z);B=states(b);common=sorted(S.keys()&B.keys());bad=[i for i in common if any(S[i][k]!=B[i][k]for k in keys)]
 CR=np.fromfile(Q/f'long-{name}-ram.bin',np.uint8).reshape(-1,2048);BR=np.fromfile(Q/f'matched-{name}-control-ram.bin',np.uint8).reshape(-1,2048);cm=complete(z);bm=complete(b);both=sorted(cm.keys()&bm.keys());oam=sum(np.array_equal(CR[cm[i],0x200:0x300],BR[bm[i],0x200:0x300])for i in both)
 A=[v for v in S.values()if v['mode']=='1'];active[core]=A
 # Real cadence: use physical callback indices. Actual source pose
 # changes on a new simulation tick; raster hash sampled display
 # callback after its completed native publication.
 first=next(i for i,v in enumerate(z)if v['mode']=='1');active_cb=len(z)-first;pub=int(z[-1]['pub'])-int(z[first-1]['pub']);H=[];moving=0;distinct=0;pp=None;pi=None;ph=None
 for i,j in sorted(cm.items()):
  if j+1>=len(z):continue
  v=S[i];pose=(v['x'],v['y'],v['yaw'],v['doors']);h=z[j+1]['scenery_hash']
  if pp is not None and pose!=pp:
   moving+=1;distinct+=int(h!=ph);H.append(j-pi)
  pp=pose;pi=j;ph=h
 res[core]=dict(callbacks=len(z),active_callbacks=active_cb,active_publications=pub,actual_active_publication_hz=pub/(active_cb/60.0988139),matching_original_simulation_ticks=len(common)-len(bad),compared_original_simulation_ticks=len(common),original_state_mismatched_ticks=bad,active_completed_OAM_frames=len(both),exact_OAM_frames=oam,actual_completed_moving_transitions=moving,actual_distinct_moving_scene_transitions=distinct,published_moving_refresh_interval=hist(H),closed_yaws=len(set(v['yaw']for v in A if v['doors']=='0')),open_yaws=len(set(v['yaw']for v in A if v['doors']!='0')),actual_x_extent=[min(int(v['x'])/8-800 for v in A),max(int(v['x'])/8-800 for v in A)],actual_y_extent=[min(-2016-int(v['y'])/8 for v in A),max(-2016-int(v['y'])/8 for v in A)],unsupported_completed_frames=sum(int(CR[cm[i],0x493])>0 for i in cm))
N=active['nestopia'];F=active['fceumm'];n=min(len(N),len(F));bad=[i for i in range(n)if any(N[i][k]!=F[i][k]for k in keys)]
res['dual_core_active_simulation_alignment']=dict(compared_active_ticks=n,exact_active_ticks=n-len(bad),mismatch=bad,note='Cold boot title sim offsets differ by one. Equal active simulation sequence, not same-refresh proof.')
Path(a.out).write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
