"""Compare every underlying active simulation state and OAM byte from the
previous qualified V15 ROM and V16 HUD using the same actual inputs.
Also check real live HUD tier and cadence on each variant/core."""
import sys,csv,json,numpy as np
from pathlib import Path
old,new=map(Path,sys.argv[1:3]);base_death=Path(sys.argv[3]);data={}
keys=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','target','visible','display_hash','nmi','sim','pub','late']
def face(h):return 3 if h==0 else 2 if h<35 else 1 if h<75 else 0
for f in sorted(new.glob('*-fce.csv')):
 r=f.name.removesuffix('-fce.csv');other=old if r!='hud-death-reset'else base_death
 rows=[list(csv.DictReader(open(new/(r+s+'.csv'))))for s in ('','-fce')];m=[np.fromfile(new/(r+s+'-ram.bin'),np.uint8).reshape(-1,2048)for s in ('','-fce')]
 act=[i for i,v in enumerate(rows[0])if v['mode']!='0'];assert len(rows[0])==len(rows[1])==len(m[0])==len(m[1])
 for s,z in zip(m,rows):
  assert all(z[i]['nmi']==z[i]['sim']==z[i]['pub'] and z[i]['late']=='0'for i in act),(r,'cadence')
  assert all(s[i,0x6eb]==face(int(z[i]['hp']))for i in act),(r,'live face')
 assert np.array_equal(m[0][act,0x6eb],m[1][act,0x6eb]),(r,'cross-core face')
 f=other/(r+'.csv');g=other/(r+'-ram.bin')
 if r=='hud-death-reset':f=base_death/'death-v15.csv';g=base_death/'death-v15-ram.bin'
 o=list(csv.DictReader(open(f)));n=np.fromfile(g,np.uint8).reshape(-1,2048);assert len(o)==len(rows[0])==len(n)
 dif=sum(any(o[i][k]!=rows[0][i][k]for k in keys)for i in act);assert not dif,(r,dif)
 exact={k:bool(np.array_equal(n[act,a:b],m[0][act,a:b]))for k,a,b in [('OAM',0x200,0x300),('display',0x300,0x500),('items',0x500,0x519),('actor_phase',0x520,0x538),('scene_rays',0x540,0x5a0),('actor_health',0x5e8,0x5f4),('actor_nodes',0x690,0x69c)]};assert all(exact.values()),(r,exact)
 data[r]={'callbacks':len(o),'active_world_callbacks':len(act),'world_mismatches':dif,'exact':exact,'face_modes':sorted(set(int(v)for v in m[0][act,0x6eb]))}
print(json.dumps({'routes':data,'corresponding_non_title_callbacks':sum(v['active_world_callbacks']for v in data.values()),'all_gameplay_state_and_OAM_exact':True},indent=2))
