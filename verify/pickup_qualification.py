"""Read-only independent qualification using the two authentic libretro
captures, source WAD, actual pad inputs and internal RAM observations.
No memory writes, scripted teleportation, soundtrack or generated frames."""
import argparse,csv,json,hashlib,collections
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('captures');p.add_argument('rom');a=p.parse_args()
w=Wad(a.wad);g=json.loads(Path(a.layout).read_text());d=Path(a.captures)
route=['tour','stress','zig','ammo-hit','ammo-miss','health-hit','health-miss','reenter-ammo','reset-pickup','random-17','random-51','random-93']
walls=[];doors=[]
for i,(j,k,fl,sp,tag,s1,s2) in enumerate(w.lines):
 if s2==65535 or fl&1:walls.append((i,w.vertices[j],w.vertices[k]))
 elif any(w.sides[s][-1] in w.doors for s in (s1,s2)):
  for s in (s1,s2):
   if w.sides[s][-1] in w.doors:doors.append((w.doors.index(w.sides[s][-1]),w.vertices[j],w.vertices[k]))
def cross(u,v):return u[...,0]*v[...,1]-u[...,1]*v[...,0]
def intersects(a,b,lines):
 if not lines:return np.zeros(0,bool)
 c=np.asarray([x[1] for x in lines]);e=np.asarray([x[2] for x in lines])
 return (cross(b-a,c-a)*cross(b-a,e-a)<0)&(cross(e-c,a-c)*cross(e-c,b-c)<0)
def geometry(r):
 pts=np.array([[g['origin'][0]+int(q['x'])*g['cell']/256,g['origin'][1]-int(q['y'])*g['cell']/256] for q in r]);count=wall=closed=0;mind=1e9
 u=np.asarray([x[1] for x in walls]);v=np.asarray([x[2] for x in walls]);de=v-u
 for i,(a,b) in enumerate(zip(pts,pts[1:])):
  if r[i]['mode']!='1' or r[i+1]['mode']!='1' or np.array_equal(a,b):continue
  count+=1
  wall+=int(intersects(a,b,walls).sum())
  closed+=sum(not (int(r[i]['doors'])&(1<<q[0])) for q,yes in zip(doors,intersects(a,b,doors)) if yes)
  f=np.clip(((b-u)*de).sum(axis=1)/(de*de).sum(axis=1),0,1);mind=min(mind,float(np.linalg.norm(b-u-f[:,None]*de,axis=1).min()))
 return {'moving_segments':count,'source_wall_crossings':wall,'closed_source_gate_crossings':closed,'minimum_source_wall_distance':mind}
def events(r,m):
 return [{'callback':i,'ids':np.flatnonzero(m[i-1,0x500:0x517]>m[i,0x500:0x517]).tolist(),'hp':[int(r[i-1]['hp']),int(r[i]['hp'])],'ammo':[int(r[i-1]['ammo']),int(r[i]['ammo'])]} for i in range(130,len(m)) if m[i,0x518]>m[i-1,0x518]]
report={}
K=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','visible']
for n in route:
 seq=[list(csv.DictReader(open(d/(n+s+'.csv')))) for s in ('','-fce')];m=[np.fromfile(d/(n+s+'-ram.bin'),np.uint8).reshape(-1,2048) for s in ('','-fce')];assert len(seq[0])==len(seq[1])==len(m[0])==len(m[1])
 ev=[events(r,mm) for r,mm in zip(seq,m)]
 active=[i for i in range(len(m[0])) if all(r[i]['mode']=='1' for r in seq)]
 activeStateMismatch=sum(any(seq[0][i][k]!=seq[1][i][k] for k in K) for i in active)
 itemMismatch=sum(np.any(m[0][i,0x500:0x519]!=m[1][i,0x500:0x519]) for i in active)
 cadence=[]
 for r in seq:
  play=[x for x in r if x['mode']=='1']
  bad=sum(int(x['nmi'])!=int(x['sim']) or int(x['sim'])!=int(x['pub']) or int(x['late'])!=0 for x in play)
  cadence.append(dict(active_frames=len(play),active_disagreement=bad,final={k:int(r[-1][k]) for k in ['nmi','sim','pub','late']}))
  assert bad==0,(n,cadence)
 assert activeStateMismatch==0,(n,activeStateMismatch)
 assert itemMismatch==0 and ev[0]==ev[1],(n,itemMismatch,ev)
 geo=geometry(seq[0]);assert not geo['source_wall_crossings'] and not geo['closed_source_gate_crossings'],(n,geo)
 q=seq[0];moving=[i for i in range(1,len(q)) if q[i]['mode']==q[i-1]['mode']=='1' and (q[i]['x'],q[i]['y'])!=(q[i-1]['x'],q[i-1]['y'])]
 turning=[i for i in range(1,len(q)) if q[i]['mode']==q[i-1]['mode']=='1' and q[i]['yaw']!=q[i-1]['yaw']]
 report[n]=dict(callbacks=len(q),cadence=cadence,active_state_mismatches=activeStateMismatch,active_item_state_mismatches=itemMismatch,geometry=geo,events=ev[0],visible_pickup_callbacks=int(sum(m[0][i,0x200+240]!=255 for i in active)),moving_ticks=len(moving),moving_scenery_changes=sum(q[i]['scenery_hash']!=q[i-1]['scenery_hash'] for i in moving),turning_ticks=len(turning),turning_scenery_changes=sum(q[i]['scenery_hash']!=q[i-1]['scenery_hash'] for i in turning),endpoint={k:q[-1][k] for k in K})
assert report['ammo-hit']['events'][0]['ammo']==[37,87] and not report['ammo-miss']['events']
assert report['health-hit']['events'][-1]['hp']==[91,99] and report['health-miss']['endpoint']['hp']=='91'
assert len(report['reenter-ammo']['events'])==1 and report['reenter-ammo']['endpoint']['ammo']=='86'
assert len(report['reset-pickup']['events'])==6 and [e['ids'] for e in report['reset-pickup']['events'][:3]]==[e['ids'] for e in report['reset-pickup']['events'][3:]]
print(json.dumps({'rom_sha256':hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),'routes':report,'core_callbacks':2*sum(r['callbacks'] for r in report.values()),'total_moving_segments_two_cores':2*sum(r['geometry']['moving_segments'] for r in report.values()),'source_map_note':'Strict crossings are tested against every one-sided or flagged impassable source linedef; closed gate crossings against actual source gate-sector boundaries. Exact build/collision remains conservative rasterized 32-source-unit field; not full Doom radius/step physics. Core state comparison uses corresponding gameplay callbacks, not boot-dependent absolute NMI offset.'},indent=2,default=lambda x:int(x)))
