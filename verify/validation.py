"""Controller-only controls, deterministic checks and exact frame statistics.
Usage: python verify/validation.py BUILD_DIRECTORY PATH_TO_FRONTEND [PATH_TO_SECOND_CORE_FRONTEND]
The frontends are compiled from verify/headless.c. No emulated RAM is written.
"""
import csv,sys,json,subprocess,hashlib
from pathlib import Path
from itertools import groupby
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=Path(sys.argv[1]);front=Path(sys.argv[2]).absolute();other=Path(sys.argv[3]).absolute() if len(sys.argv)>3 else None
b.mkdir(exist_ok=True,parents=True);rom=b/'Nesdoom.nes';g=b/'map.txt'
def movie(n,data):p=b/(n+'.pad');p.write_bytes(bytes(data));return p
def run(n,pad,core=front):
 dest=b/(n+'.csv');subprocess.run([core,rom,pad,dest,'no'],check=True)
 with dest.open() as f:return [{k:int(v) if not k.endswith('hash') else v for k,v in r.items()} for r in csv.DictReader(f)]
route=Path(__file__).with_name('route.py')
for n,m in [('tour','--tour'),('stress','--spin')]:subprocess.run([sys.executable,route,g,b/(n+'.pad'),m],check=True)
tour=run('tour',b/'tour.pad');again=run('again',b/'tour.pad')
assert tour==again, 'replay differs'
assert tour[-1]['doors']==14 and tour[-1]['frags']>=1, 'tour no longer exercises the three expected doors and combat'
stress=run('stress',b/'stress.pad')
def summary(a):
 assert len(a)>90 and a[-1]['mode']==2
 rows=a[8:]
 for p,q in zip(rows,rows[1:]):
  assert q['nmi']==p['nmi']+1 and q['sim']==p['sim']+1 and q['pub']==p['pub']+1 and q['late']==0,(q['frame'],q)
 assert a[-1]['frags'] and a[-1]['doors'] and a[-1]['hp']<99
 st=next(r['frame'] for r in a[8:] if r['mode']==1);end=next(r['frame'] for r in a[st:] if r['mode']==2)
 nums=['x','y','yaw','hp','ammo','frags','doors','shots']
 ans={'frames':len(a),'last_counters':{k:a[-1][k] for k in ('nmi','sim','pub','late')},'start_frame':st,'exit_frame':end,
 'last_game_state':{k:a[-1][k] for k in nums},'state_hashes_match_all_frames':len(a) if a is tour else None}
 motion=[(p,q) for p,q in zip(a[st:end],a[st+1:end+1]) if p['mode']==q['mode']==1 and any(p[k]!=q[k] for k in ('x','y','yaw'))]
 ans['camera_moving_ticks']=len(motion)
 for k in ('view_hash','scenery_hash'):
  ans[k+'_changed_during_motion']=sum(p[k]!=q[k] for p,q in motion)
  delta=[p[k]!=q[k] for p,q in zip(a[st:end],a[st+1:end+1])]
  ans[k+'_longest_consecutive_changed_transitions']=max((sum(1 for _ in grp) for flag,grp in groupby(delta) if flag),default=0)
 return ans
base=movie('neutral',[0]*90+[16]+[0]*210);wall=movie('wall',[0]*90+[16]+[4]*180+[0]*30)
z=run('neutral',base);w=run('wall',wall)
assert z[-1]['y']==z[90]['y'] and z[-1]['x']==z[90]['x'] and z[-1]['blocks']==0
assert w[-1]['y']>z[-1]['y'] and w[-1]['x']==z[-1]['x'] and w[-1]['blocks']>0 and len({r['y'] for r in w[-100:]})==1
r=run('reset',movie('reset',[0]*90+[16]+[8]*22+[255]+[0]*90));assert r[110]['mode']==1 and r[-1]['mode']==0 and (r[-1]['x'],r[-1]['y'],r[-1]['hp'])==(z[-1]['x'],z[-1]['y'],99)
result={'rom_sha256':sha(rom),'tour_controller_sha256':sha(b/'tour.pad'),'tour':summary(tour),'stress':summary(stress),'headless_two_cold_boot_replays_identical':True,
 'controls':{'no_input_end':[z[-1]['x'],z[-1]['y']],'backward_wall_end':[w[-1]['x'],w[-1]['y']],'blocked_attempts':w[-1]['blocks'],'last_100_frames_motionless_against_wall':True,'console_reset_restores_title_spawn':True}}
if other:
 q=run('other',b/'tour.pad',other);result['second_core']=summary(q)
 for k in ('x','y','yaw','hp','ammo','frags','doors','shots','mode'):assert q[-1][k]==tour[-1][k],k
 result['second_core_same_final_game_state']=True
(b/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
