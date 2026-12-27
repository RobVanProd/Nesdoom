"""Aggregate held-out actual native wall metrics without masking
individual route regressions or comparing different camera inputs."""
import argparse,json,collections,numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('reports',nargs='+');a=p.parse_args();R={}
for f in a.reports:
 q=json.load(open(f));assert not(set(q)&set(R));R.update(q)
out={};detail=[]
for core in ('nestopia','fceumm'):
 C={}
 for name in ('G','C'):
  m=collections.defaultdict(lambda:np.zeros(2));t=collections.defaultdict(lambda:np.zeros(6));p=collections.defaultdict(lambda:np.zeros(5));s=collections.defaultdict(lambda:np.zeros(4));par=collections.Counter();temp=cnt=distinct=st=0
  for route,rr in R.items():
   a0=rr[core][name]
   for k,v in a0['metrics'].items():m[k]+=np.array([v['pixels'],v['pixels']*v['MSE']]);
   for k,v in a0['plane_tiles'].items():n=v['tiles'];t[k]+=np.array([n,n*v['source_edge_energy'],n*v['native_edge_energy'],n*v['luma_corr'],n*v['gradient_MSE'],v['source_hue_agreement']]);
   for k,v in a0['plane_temporal'].items():n=v['pixels'];p[k]+=np.array([n,n*v['source_temporal_MSE'],n*v['native_delta_MSE'],n*v['source_delta_MSE'],v['distinct_intervals']]);
   for k,v in a0['wall_adjacent_seam'].items():n=v['pixels'];s[k]+=np.array([n,n*v['source_gradient_MSE'],n*v['native_abs_gradient'],n*v['source_abs_gradient']]);
   par.update(a0['native_category_pixel_parity']);n=a0['moving_intervals'];cnt+=n;temp+=n*a0['source_temporal_MSE'];distinct+=a0['actual_distinct_moving_intervals'];st+=a0['stationary_background_changes']
  C[name]=dict(RGB={k:dict(pixels=int(n),MSE=e/max(1,n))for k,(n,e)in m.items()},wall_structure={k:dict(tiles=int(n),source_edge=a/max(1,n),native_edge=b/max(1,n),luma_corr=c/max(1,n),gradient_MSE=d/max(1,n),hue=e/max(1,n))for k,(n,a,b,c,d,e)in t.items()},wall_motion={k:dict(pixels=int(n),source_temporal_MSE=a/max(1,n),native_motion_MSE=b/max(1,n),source_motion_MSE=c/max(1,n),distinct_intervals=int(d))for k,(n,a,b,c,d)in p.items()},seams={k:dict(pixels=int(n),source_gradient_MSE=e/max(1,n),native_abs_gradient=b/max(1,n),source_abs_gradient=c/max(1,n))for k,(n,e,b,c)in s.items()},parity=dict(par),actual_moving_intervals=cnt,actual_distinct_intervals=distinct,source_temporal_MSE=temp/max(1,cnt),stationary_background_changes=st)
 out[core]=C
 for r,v in R.items():
  a0,b=v[core]['G'],v[core]['C'];q=a0['metrics']['matched_wall']['MSE'];w=b['metrics']['matched_wall']['MSE'];detail.append(dict(route=r,core=core,matched_wall_RGB_reduction=1-w/q,source_temporal_base=a0['source_temporal_MSE'],source_temporal_candidate=b['source_temporal_MSE'],native_floor_changed=b['native_category_pixel_parity']['native_floor_changed_pixels'],native_ceiling_changed=b['native_category_pixel_parity']['native_ceiling_changed_pixels'],p95_holds_base=a0['hold_p95_ticks'],p95_holds_candidate=b['hold_p95_ticks']))
p=Path(a.out);p.mkdir(exist_ok=True,parents=True);(p/'aggregate.json').write_text(json.dumps(out,indent=2));(p/'native-rgb.json').write_text(json.dumps(R,indent=2));(p/'route-comparison.json').write_text(json.dumps(detail,indent=2));print(out)
