"""Read-only dual-core proof of native dynamic local pursuit. The graph
is generated from the owner's supplied WAD/physics field, not a path replay.
Verify every observed monster transition and player movement against
independent source impassable and closed-gate lines."""
import argparse,csv,json,hashlib,collections
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('rom');a=p.parse_args()
w=Wad(a.wad);build=Path(a.build);g=json.loads((build/'layout.json').read_text());graph=json.loads((build/'enemygraph-preview.json').read_text());ctl=json.loads((build/'pursuit-control.json').read_text());d=Path(a.captures)
W=[];G=[]
for j,k,fl,sp,tag,s1,s2 in w.lines:
 if s2==65535 or fl&1:W.append((0,w.vertices[j],w.vertices[k]))
 elif any(w.sides[s][-1] in w.doors for s in (s1,s2)):
  for s in (s1,s2):
   if w.sides[s][-1] in w.doors:G.append((w.doors.index(w.sides[s][-1]),w.vertices[j],w.vertices[k]))
c=np.asarray([v[1] for v in W]);e=np.asarray([v[2] for v in W])
gc=np.asarray([v[1] for v in G]);ge=np.asarray([v[2] for v in G])
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def intersects(a,b,c,e):return (cross(b-a,c-a)*cross(b-a,e-a)<0)&(cross(e-c,a-c)*cross(e-c,b-c)<0)
def src(q):return np.array([g['origin'][0]+q[0]*16,g['origin'][1]-q[1]*16])
def player(r):return np.array([g['origin'][0]+int(r['x'])/8,g['origin'][1]-int(r['y'])/8])
def node(i):return graph['nodes'][int(i)]
def checked(path,ram):
 moves=0;events=[];blocked=0;raybad=0;edgeBad=0;distBad=0;playerBad=0;gateBad=0;playerMove=0;deadMoves=0
 for i in range(1,len(path)):
  if path[i]['mode']!='1' or path[i-1]['mode']!='1':continue
  P=player(path[i]);Q=player(path[i-1])
  if not np.array_equal(P,Q):
   playerMove+=1;playerBad+=int(intersects(Q,P,c,e).sum())
   gateBad+=sum(not (int(path[i-1]['doors'])&(1<<x[0])) for x,k in zip(G,intersects(Q,P,gc,ge)) if k)
  for j in np.flatnonzero(ram[i,0x690:0x69c]!=ram[i-1,0x690:0x69c]):
   a,b=int(ram[i-1,0x690+j]),int(ram[i,0x690+j]);U=np.array(node(a));V=np.array(node(b))
   moves+=1;edgeBad+=int(b not in graph['edges'][a] or graph['groups'][a]!=j or graph['groups'][b]!=j)
   blocked+=int(intersects(src(U),src(V),c,e).any() or intersects(src(U),src(V),gc,ge).any())
   raybad+=int(intersects(P,src(V),c,e).any() or any(not (int(path[i]['doors'])&(1<<x[0])) for x,k in zip(G,intersects(P,src(V),gc,ge)) if k))
   Q=np.array([int(path[i]['x'])//128,int(path[i]['y'])//128]);gain=int(np.abs(Q-U).sum()-np.abs(Q-V).sum());distBad+=int(gain!=1)
   deadMoves+=int(not ram[i,0x5e8+j])
   events.append(dict(callback=i,enemy=int(j),from_node=a,to_node=b,improvement_half_cells=gain,stationary_camera=path[i]['x']==path[i-1]['x'] and path[i]['y']==path[i-1]['y'] and path[i]['yaw']==path[i-1]['yaw']))
 return dict(player_segments=playerMove,player_wall_crossings=playerBad,player_closed_gate_crossings=gateBad,enemy_steps=moves,illegal_graph_edges=edgeBad,enemy_wall_or_gate_crossings=blocked,enemy_move_despite_source_occlusion=raybad,nonapproaching_moves=distBad,dead_enemy_moves=deadMoves,events=events)
def items(path,m):
 return [{'callback':i,'ids':np.flatnonzero(m[i-1,0x500:0x517]>m[i,0x500:0x517]).tolist(),'hp':[int(path[i-1]['hp']),int(path[i]['hp'])],'ammo':[int(path[i-1]['ammo']),int(path[i]['ammo'])]} for i in range(130,len(m)) if m[i,0x518]>m[i-1,0x518]]
routes=['tour','stress','zig','ammo-hit','ammo-miss','health-hit','health-miss','reenter-ammo','reset-pickup','random-17','random-51','random-93','wait-visible','wait-visible-away','occluded','revealed','stationary-peek']
K=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','visible','target'];report={}
for r in routes:
 seq=[list(csv.DictReader(open(d/(r+s+'.csv')))) for s in ('','-fce')];ram=[np.fromfile(d/(r+s+'-ram.bin'),np.uint8).reshape(-1,2048) for s in ('','-fce')]
 assert len(seq[0])==len(seq[1])==len(ram[0])==len(ram[1])
 active=[i for i in range(len(seq[0])) if all(x[i]['mode']=='1' for x in seq)]
 mm=sum(any(seq[0][i][k]!=seq[1][i][k] for k in K) for i in active);nm=int(np.count_nonzero(np.any(ram[0][active,0x690:0x69c]!=ram[1][active,0x690:0x69c],axis=1)));im=int(np.count_nonzero(np.any(ram[0][active,0x500:0x519]!=ram[1][active,0x500:0x519],axis=1)))
 assert not mm and not nm and not im,(r,mm,nm,im)
 cads=[]
 for z in seq:
  bad=sum(x['nmi']!=x['sim'] or x['pub']!=x['sim'] or x['late']!='0' for x in z if x['mode']=='1')
  assert not bad,(r,bad)
  cads.append({k:int(z[-1][k]) for k in ['nmi','sim','pub','late']})
 geo=checked(seq[0],ram[0])
 for k in ['player_wall_crossings','player_closed_gate_crossings','illegal_graph_edges','enemy_wall_or_gate_crossings','enemy_move_despite_source_occlusion','nonapproaching_moves','dead_enemy_moves']:
  assert not geo[k],(r,k,geo[k],geo['events'])
 I=items(seq[0],ram[0]);assert I==items(seq[1],ram[1]),r
 report[r]=dict(callbacks=len(seq[0]),active_state_mismatches=mm,node_mismatches=nm,item_mismatches=im,cadence=cads,geometry=geo,item_events=I,endpoint={k:seq[0][-1][k] for k in K})
# Actual player health can differ from the fixed-monster V12, but item
# identity, amount and persistence remain independently observed.
assert report['ammo-hit']['item_events'][0]['ammo']==[37,87] and not report['ammo-miss']['item_events']
assert report['health-hit']['item_events'][-1]['hp']==[67,92] and report['health-miss']['item_events'][-1]['ids']!=[17]
assert len(report['reenter-ammo']['item_events'])==1 and report['reenter-ammo']['endpoint']['ammo']=='86'
assert [e['ids'] for e in report['reset-pickup']['item_events'][:3]]==[e['ids'] for e in report['reset-pickup']['item_events'][3:]]
j=ctl['enemy'];blocked=[x for x in report['occluded']['geometry']['events'] if x['enemy']==j];revealed=[x for x in report['revealed']['geometry']['events'] if x['enemy']==j]
assert not blocked and len(revealed)==2
assert report['occluded']['endpoint']['hp']=='99' and report['revealed']['endpoint']['hp']=='91'
P=player(report['occluded']['endpoint']);Q=player(report['revealed']['endpoint']);E=src(node(ctl['origin_node']))
assert intersects(P,E,c,e).any() and not intersects(Q,E,c,e).any()
R=np.fromfile(d/'wait-visible-ram.bin',np.uint8).reshape(-1,2048);T=np.fromfile(d/'wait-visible-away-ram.bin',np.uint8).reshape(-1,2048)
# The two controls share actual player position from this frame. Enemy
# motion is independent of camera yaw. The background remains identical
# throughout the stationary-view control.
a0=2493;assert np.array_equal(R[a0:,0x690:0x69c],T[a0:,0x690:0x69c])
assert np.all(R[a0:,0x540:0x5a0]==R[a0,0x540:0x5a0])
P2=np.fromfile(d/'stationary-peek-ram.bin',np.uint8).reshape(-1,2048);assert np.all(P2[1511:,0x540:0x5a0]==P2[1511,0x540:0x5a0]);assert len([v for v in report['stationary-peek']['geometry']['events'] if v['callback']>=1511 and v['enemy']==j and v['stationary_camera']])==2
changes=int(np.count_nonzero(np.any(R[a0+1:,0x204:0x264]!=R[a0:-1,0x204:0x264],axis=1)))
assert changes>0
print(json.dumps({'rom_sha256':hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),'core_callbacks':2*sum(r['callbacks'] for r in report.values()),'enemy_steps_two_cores':2*sum(r['geometry']['enemy_steps'] for r in report.values()),'player_segments_two_cores':2*sum(r['geometry']['player_segments'] for r in report.values()),'stationary_view_actor_OAM_changes':changes,'stationary_view_motion_same_when_turning_away':True,'occluded_actual_distance':float(np.linalg.norm(P-E)),'revealed_actual_distance':float(np.linalg.norm(Q-E)),'routes':report},indent=2,default=lambda x:int(x)))
