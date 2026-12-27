"""Actual native marker cost, including work spilling across callbacks.
Within one host callback marker differences are exact CPU cycles; for
multi-callback jobs use NTSC 29780.5 cycles per refresh (±one clock per
crossing). Never silently subtract a later frame marker as if same
simulation tick, nor use zero late flag as proof of 60 Hz.
"""
import argparse,csv,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('timing');p.add_argument('qualification');p.add_argument('out');a=p.parse_args();D=Path(a.timing);Q=Path(a.qualification)
def hist(z):
 z=np.array(z);return dict(count=len(z),min=float(z.min())if len(z)else None,p50=float(np.median(z))if len(z)else None,p95=float(np.quantile(z,.95))if len(z)else None,max=float(z.max())if len(z)else None)
def summary(log,csvfile):
 rows=list(csv.DictReader(open(csvfile)));ticks=[];job={};frame=-1
 for line in open(log):
  s=line.split()
  if not s:continue
  if s[0]=='HOSTFRAME':frame=int(s[1])
  if s[0]=='MARK':
   k=int(s[1]);clock=int(s[2])
   if k==1:
    if job:ticks.append(job)
    job={1:(frame,clock)}
   elif job:job[k]=(frame,clock)
 if job:ticks.append(job)
 active=[m for m in ticks if all(k in m for k in (1,2,7,8,9,3,4,5,6))and rows[m[1][0]]['mode']=='1']
 def delta(m,k0,k1):
  f0,t0=m[k0];f1,t1=m[k1];return (f1-f0)*29780.5+t1-t0
 render=[delta(m,2,7)for m in active];expand=[delta(m,7,8)for m in active];floor=[delta(m,8,9)for m in active];logic=[delta(m,1,4)for m in active];pub=[delta(m,5,6)for m in active]
 changed=[m for m in active if delta(m,2,7)>500];reuse=[m for m in active if delta(m,2,7)<=500];miss=[m for m in active if m[6][0]!=m[1][0]]
 x=dict(deadline_margin_cpu_cycles=hist([29780.5-delta(m,1,6)for m in active]),changed_deadline_margin_cpu_cycles=hist([29780.5-delta(m,1,6)for m in changed]),actual_same_refresh_changed_count=sum(m[1][0]==m[6][0]for m in changed),iterations=len(active),actual_same_refresh_completion=len(active)-len(miss),spilled_refresh_iterations=len(miss),replacement_render=hist(render),replacement_expand=hist(expand),actual_floor=hist(floor),logic=hist(logic),actual_publication=hist(pub),changed_view_render=hist([delta(m,2,7)for m in changed]),changed_render_plus_expand=hist([delta(m,2,8)for m in changed]),exact_reused_pose_render=hist([delta(m,2,7)for m in reuse]),fresh_publication_same_callback_count=int(sum(m[6][0]==m[1][0]for m in active)),max_refresh_spill=max(m[6][0]-m[1][0]for m in active),hard_comparison_prior_full_Hangar_budget=11453,render_expand_under_hard_budget=int(sum(delta(m,2,8)<=11453 for m in changed)),first_active_tick=None,open_door_tick=None)
 for m in active:
  r=rows[m[1][0]]
  z=dict(callback=m[1][0],mode=r['mode'],doors=r['doors'],yaw=r['yaw'],source_render_cycles=delta(m,2,7),expand_cycles=delta(m,7,8),publication_cycles=delta(m,5,6),elapsed_refreshes=m[6][0]-m[1][0]+1,logic_cycles=delta(m,1,4),start=m[1],finish=m[6])
  if x['first_active_tick'] is None:x['first_active_tick']=z
  if x['open_door_tick'] is None and r['doors']!='0':x['open_door_tick']=z
 return x
out={}
for f in D.glob('*.log'):
 if f.with_suffix('.csv').is_file()and 'MARK 7 ' in f.read_text():out[f.stem]=summary(f,f.with_suffix('.csv'))
out['long-native']=summary(Q/'long-cycle.log',Q/'long-cycle.csv')
Path(a.out).write_text(json.dumps(out,indent=2))
for k,z in out.items():print(k,'first',z['first_active_tick'],'changed',z['changed_render_plus_expand'],'spill',z['spilled_refresh_iterations'], 'open',z['open_door_tick'])
