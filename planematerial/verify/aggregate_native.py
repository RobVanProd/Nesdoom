"""Combine independently sampled native route panels, keep both cores
separate, measure pixel-weighted source RGB/gradients, hue, actual
moving intervals and temporal residual. No pooling hides failures."""
import argparse,collections,json,numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('reports',nargs='+');p.add_argument('--candidate',default='G');a=p.parse_args();R={}
for f in a.reports:
 q=json.load(open(f));assert not (set(R)&set(q)),f;R.update(q)
O=Path(a.out);O.mkdir(exist_ok=True,parents=True);C={};comparisons=[]
for core in ('nestopia','fceumm'):
 S={}
 for v in ('V30',a.candidate):
  m=collections.defaultdict(lambda:[0,0.]);t=collections.defaultdict(lambda:np.zeros(5,np.float64));p0=collections.defaultdict(lambda:np.zeros(6,np.float64));par=collections.Counter();tem=0.;cnt=0;dist=0;station=0;holds=[]
  for r,qs in R.items():
   z=qs[core][v];
   for k,x in z['metrics'].items():m[k][0]+=x['pixels'];m[k][1]+=x['pixels']*x['MSE']
   for k,x in z['plane_tiles'].items():n=x['tiles'];p0[k]+=np.array([n,x['source_hue_agreement'],n*x['source_edge_energy'],n*x['native_edge_energy'],n*x['luma_corr'],n*x['gradient_MSE']])
   for k,x in z['plane_temporal'].items():n=x['pixels'];t[k]+=np.array([n,n*x['source_temporal_MSE'],n*x['native_delta_MSE'],n*x['source_delta_MSE'],x['distinct_intervals']])
   par.update(z['native_category_pixel_parity']);n=z['moving_intervals'];cnt+=n;tem+=n*(z['source_temporal_MSE'] or 0);dist+=z['actual_distinct_moving_intervals'];station+=z['stationary_background_changes'];holds.append(z['hold_p95_ticks'])
  S[v]=dict(RGB={k:dict(pixels=int(n),MSE=e/max(1,n))for k,(n,e)in m.items()},plane={k:dict(tiles=int(n),hue_correct=int(h),hue_agreement=h/max(1,n),source_edge=se/max(1,n),native_edge=ne/max(1,n),luma_corr=c/max(1,n),gradient_MSE=g/max(1,n))for k,(n,h,se,ne,c,g)in p0.items()},plane_temporal={k:dict(pixels=int(n),source_temporal_MSE=e/max(1,n),native_motion_MSE=d/max(1,n),source_motion_MSE=s/max(1,n),distinct_intervals=int(i))for k,(n,e,d,s,i)in t.items()},moving_intervals=cnt,source_temporal_MSE=tem/max(1,cnt),actual_distinct_moving_intervals=dist,stationary_background_changes=station,worst_route_p95_hold=max(x for x in holds if x is not None),actual_category_pixel_parity=dict(par))
 C[core]=S
 for r,v in R.items():
  b=v[core]['V30'];q=v[core][a.candidate];f0=b['metrics']['matched_floor']['MSE'];f1=q['metrics']['matched_floor']['MSE'];z=dict(route=r,core=core,matched_floor_reduction=1-f1/max(1,f0),matched_ceiling_MSE_unchanged=b['metrics']['matched_ceiling']['MSE']==q['metrics']['matched_ceiling']['MSE'],matched_wall_MSE_unchanged=b['metrics']['matched_wall']['MSE']==q['metrics']['matched_wall']['MSE'],native_wall_changed=q['native_category_pixel_parity']['native_wall_changed_pixels'],native_ceiling_changed=q['native_category_pixel_parity']['native_ceiling_changed_pixels'],source_hue_agreement_base=b['plane_tiles']['matched_floor']['source_hue_agreement']/max(1,b['plane_tiles']['matched_floor']['tiles']),source_hue_agreement_candidate=q['plane_tiles']['matched_floor']['source_hue_agreement']/max(1,q['plane_tiles']['matched_floor']['tiles']),source_temporal_base=b['source_temporal_MSE'],source_temporal_candidate=q['source_temporal_MSE'],hold_p95_base=b['hold_p95_ticks'],hold_p95_candidate=q['hold_p95_ticks'],stationary_changes_base=b['stationary_background_changes'],stationary_changes_candidate=q['stationary_background_changes']);comparisons.append(z)
(O/'native-rgb.json').write_text(json.dumps(R,indent=2));(O/'aggregate.json').write_text(json.dumps(C,indent=2));(O/'route-comparison.json').write_text(json.dumps(comparisons,indent=2));print(json.dumps(C,indent=2));print('minimum route floor gain',min(q['matched_floor_reduction']for q in comparisons));print('all matched wall and ceiling exact',all(q['matched_wall_MSE_unchanged']and q['matched_ceiling_MSE_unchanged']and not q['native_wall_changed']and not q['native_ceiling_changed']for q in comparisons));assert all(q['matched_floor_reduction']>=.20 and q['matched_wall_MSE_unchanged'] and q['matched_ceiling_MSE_unchanged'] and not q['native_wall_changed'] and not q['native_ceiling_changed'] for q in comparisons)
