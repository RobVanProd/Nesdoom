"""Material-only change: compare actual world and OAM state with V16 on
all identical controller streams. Display and strip IDs intentionally
change; physical collision, combat, HUD state and cadence must not."""
import sys,csv,json,numpy as np,collections
from pathlib import Path
old,new=map(Path,sys.argv[1:3]);data={};motion=[collections.Counter(),collections.Counter()]
keys=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','target','visible','nmi','sim','pub','late']
for f in sorted(new.glob('*-fce.csv')):
 r=f.name.removesuffix('-fce.csv');rr={}
 for n,suff in enumerate(('','-fce')):
  a=list(csv.DictReader(open(old/(r+suff+'.csv'))));b=list(csv.DictReader(open(new/(r+suff+'.csv'))));m=np.fromfile(old/(r+suff+'-ram.bin'),np.uint8).reshape(-1,2048);q=np.fromfile(new/(r+suff+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(a)==len(b)==len(m)==len(q)
  act=[i for i,v in enumerate(b)if v['mode']!='0'];bad=sum(any(a[i][k]!=b[i][k]for k in keys)for i in act);assert not bad,(r,suff,bad)
  exact={k:bool(np.array_equal(m[act,x:y],q[act,x:y]))for k,x,y in [('OAM',0x200,0x300),('items',0x500,0x519),('actor_phase',0x520,0x538),('actor_health',0x5e8,0x5f4),('actor_nodes',0x690,0x69c),('HUD_face',0x6eb,0x6ec)]};assert all(exact.values()),(r,suff,exact)
  assert all(b[i]['nmi']==b[i]['sim']==b[i]['pub'] and b[i]['late']=='0'for i in act if b[i]["mode"]=="1")
  rr['nestopia'if n==0 else 'fceumm']={'callbacks':len(b),'non_title':len(act),'world_mismatches':bad,'exact':exact}
  # Actual RGB scenery hash at callback i displays previous state i-1.
  for i in range(2,len(b)):
   if b[i-1]['mode']!='1'or b[i-2]['mode']!='1':continue
   travel=any(b[i-1][k]!=b[i-2][k]for k in('x','y'));turn=b[i-1]['yaw']!=b[i-2]['yaw'];category='both'if travel and turn else 'translation'if travel else 'turn'if turn else 'stationary'
   motion[n][category+'_callbacks']+=1;motion[n][category+'_distinct_scene_hash']+=int(b[i]['scenery_hash']!=b[i-1]['scenery_hash'])
 data[r]=rr
print(json.dumps({'per_route':data,'corresponding_non_title_callbacks_two_cores':sum(v['non_title']for q in data.values()for v in q.values()),'all_world_states_and_OAM_exact':True,'actual_motion_RGB_distinct_hash_counts':{'nestopia':motion[0],'fceumm':motion[1]},'note':'Actual native scenery RGB hashes exclude the central gun/HUD portions according to the authentic frontend. One measured callback offset, identical actual input. A changing camera can still map to the same coarse pixels; native 60Hz publication is not a claim of distinct RGB on every tick.'},indent=2))
