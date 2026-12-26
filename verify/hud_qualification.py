"""Read-only dual-core proof of native combat and interpolated monster motion. The graph
is generated from the owner's supplied WAD/physics field, not a path replay.
Verify every observed monster transition and player movement against
independent source impassable and closed-gate lines."""
import argparse,csv,json,hashlib,collections
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('rom');a=p.parse_args()
w=Wad(a.wad);build=Path(a.build);g=json.loads((build/'layout.json').read_text());graph=json.loads((build/'enemygraph-preview.json').read_text());ctl=json.loads((build/'pursuit-control.json').read_text());d=Path(a.captures)
raw=(build/'physics.bin').read_bytes();S=g['stride'];H=g['height'];floors=g['heights']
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
def actor_pos(m,j):
 prev=int(m[0x520+j]);dest=int(m[0x690+j]);phase=int(m[0x52c+j])
 assert 0<=phase<=12
 U=np.array(node(prev),dtype=int);V=np.array(node(dest),dtype=int)
 # Integer twelfths of a half-cell; actual physical interpolation.
 return U*(12-phase)+V*phase
def clearance(P):
 q=P/12.
 for dx in (-.5,.5):
  for dy in (-.5,.5):
   x=int((q[0]+dx)//2);y=int((q[1]+dy)//2)
   if not (0<=x<S and 0<=y<H):return False
   v=raw[y*S+x]
   if v>=128:return False
   if floors[v][1]-floors[v][0]<56:return False
 return True
def checked(path,ram):
 moves=0;events=[];blocked=0;raybad=0;edgeBad=0;distBad=0;playerBad=0;gateBad=0;playerMove=0;deadMoves=0
 substeps=0;substepWall=0;substepClearance=0;substepSpeedBad=0;substepJump=0;substepDead=0;overlap=0
 spriteOverflow=0;markerBad=0;maxSprites=0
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
  # Physical fractional centres move at most one twelfth half-cell
  # per active callback; no teleporting to the next selected node.
  now=[actor_pos(ram[i],j) for j in range(12)]
  prior=[actor_pos(ram[i-1],j) for j in range(12)]
  for j,(u,v) in enumerate(zip(prior,now)):
   delta=int(np.abs(u-v).sum())
   if not delta:continue
   substeps+=1;substepSpeedBad+=int(delta!=1);substepDead+=int(not ram[i,0x5e8+j])
   substepWall+=int(intersects(src(u/12.),src(v/12.),c,e).any() or intersects(src(u/12.),src(v/12.),gc,ge).any())
   substepClearance+=int(not clearance(v))
  alive=[j for j in range(12) if ram[i,0x5e8+j]]
  for k,j in enumerate(alive):
   for l in alive[k+1:]:
    overlap+=int(np.linalg.norm(now[j]-now[l])<12-1e-6)
  # Every real OAM sprite counts even if its visible tile is transparent.
  markerBad+=int(list(ram[i,0x200:0x204])!=[175,0,32,248])
  y=ram[i,0x200:0x300:4].astype(int)
  counts=np.bincount(np.concatenate([np.arange(v+1,min(v+9,240)) for v in y if v<239]).astype(int),minlength=240)
  peak=int(counts.max());maxSprites=max(peak,maxSprites);spriteOverflow+=int(peak>8)
 return dict(player_segments=playerMove,player_wall_crossings=playerBad,player_closed_gate_crossings=gateBad,enemy_steps=moves,illegal_graph_edges=edgeBad,enemy_wall_or_gate_crossings=blocked,enemy_move_despite_source_occlusion=raybad,nonapproaching_moves=distBad,dead_enemy_moves=deadMoves,physical_substeps=substeps,source_wall_substeps=substepWall,clearance_bad_substeps=substepClearance,nonunit_substeps=substepSpeedBad,dead_enemy_substeps=substepDead,enemy_overlap_samples=overlap,sprite_overflow_callbacks=spriteOverflow,marker_corrupt_callbacks=markerBad,max_oam_sprites_per_scanline=maxSprites,events=events)
def items(path,m):
 return [{'callback':i,'ids':np.flatnonzero(m[i-1,0x500:0x517]>m[i,0x500:0x517]).tolist(),'hp':[int(path[i-1]['hp']),int(path[i]['hp'])],'ammo':[int(path[i-1]['ammo']),int(path[i]['ammo'])]} for i in range(130,len(m)) if m[i,0x518]>m[i-1,0x518]]
def check_combat(path,ram):
 events=[];corpse=[];bad=0;reset=0;hitCount=0;occlusionBad=0;flagsBad=0
 initial=np.asarray([30]*9+[20]*3)
 for i in range(1,len(path)):
  if path[i]['mode']=='1' and path[i-1]['mode']!='1':
   assert np.array_equal(ram[i,0x5e8:0x5f4],initial),(i,ram[i,0x5e8:0x5f4].tolist())
   assert ram[i,0x6e5]==255;reset+=1
  if path[i]['mode']!='1' or path[i-1]['mode']!='1':continue
  A=ram[i-1,0x5e8:0x5f4].astype(int);B=ram[i,0x5e8:0x5f4].astype(int)
  fired=int(path[i]['shots'])-int(path[i-1]['shots']);t=int(path[i-1]['target']);expected=A.copy()
  if fired:
   assert fired==1
   hit=t<12 and A[t]>0
   if hit:
    expected[t]=max(0,A[t]-10);hitCount+=1
    P=player(path[i-1]);E=src(actor_pos(ram[i-1],t)/12.)
    occlusionBad+=int(intersects(P,E,c,e).any() or any(not(int(path[i-1]['doors'])&(1<<v[0])) for v,k in zip(G,intersects(P,E,gc,ge))if k))
    if expected[t]==0:
     assert ram[i,0x6e5]==t
    else:
     assert ram[i,0x6e3]==t and ram[i,0x6e4]==7
   events.append({'callback':i,'target':t,'hit':bool(hit),'before':int(A[t])if hit else None,'after':int(B[t])if hit else None,'frags':[int(path[i-1]['frags']),int(path[i]['frags'])],'ammo':[int(path[i-1]['ammo']),int(path[i]['ammo'])]})
   assert int(path[i]['frags'])-int(path[i-1]['frags'])==int(bool(hit and expected[t]==0))
  assert np.array_equal(B,expected),(i,A.tolist(),B.tolist(),expected.tolist())
  assert int(ram[i,0x16])-int(ram[i-1,0x16])==int(fired and t<12 and A[t]>0)
  sprites=ram[i,0x290:0x2f0].reshape(-1,4);cs=sprites[(sprites[:,0]<239)&(sprites[:,1]>=188)&(sprites[:,1]<=191)]
  if len(cs):
   j=int(ram[i,0x6e5]);assert j<12 and B[j]==0 and int(path[i]['target'])!=j and len(cs)==2
   corpse.append(i)
 assert not occlusionBad,('actual shot crosses original source wall or closed gate',occlusionBad,events)
 return dict(initializations=reset,confirmed_hits=hitCount,events=events,corpse_draw_callbacks=len(corpse),corpse_first=corpse[0]if corpse else None,corpse_last=corpse[-1]if corpse else None,actual_source_blocked_hits=occlusionBad)
routes=['tour','stress','zig','ammo-hit','ammo-miss','health-hit','health-miss','reenter-ammo','reset-pickup','random-17','random-51','random-93','wait-visible','wait-visible-away','occluded','revealed','stationary-peek','combat-hit','combat-miss','combat-reset','combat-type1-9','combat-type1-11','hud-death-reset']
K=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','visible','target'];report={}
for r in routes:
 seq=[list(csv.DictReader(open(d/(r+s+'.csv')))) for s in ('','-fce')];ram=[np.fromfile(d/(r+s+'-ram.bin'),np.uint8).reshape(-1,2048) for s in ('','-fce')]
 assert len(seq[0])==len(seq[1])==len(ram[0])==len(ram[1])
 active=[i for i in range(len(seq[0])) if all(x[i]['mode']=='1' for x in seq)]
 mm=sum(any(seq[0][i][k]!=seq[1][i][k] for k in K) for i in active);nm=int(np.count_nonzero(np.any(ram[0][active,0x690:0x69c]!=ram[1][active,0x690:0x69c],axis=1)));im=int(np.count_nonzero(np.any(ram[0][active,0x500:0x519]!=ram[1][active,0x500:0x519],axis=1)))
 ph=int(np.count_nonzero(np.any(ram[0][active,0x520:0x538]!=ram[1][active,0x520:0x538],axis=1)));oa=int(np.count_nonzero(np.any(ram[0][active,0x200:0x300]!=ram[1][active,0x200:0x300],axis=1)));al=int(np.count_nonzero(np.any(ram[0][active,0x5e8:0x5f4]!=ram[1][active,0x5e8:0x5f4],axis=1)));assert not mm and not nm and not im and not ph and not oa and not al,(r,mm,nm,im,ph,oa,al)
 cads=[]
 for z in seq:
  bad=sum(x['nmi']!=x['sim'] or x['pub']!=x['sim'] or x['late']!='0' for x in z if x['mode']=='1')
  assert not bad,(r,bad)
  cads.append({k:int(z[-1][k]) for k in ['nmi','sim','pub','late']})
 geo=checked(seq[0],ram[0])
 for k in ['player_wall_crossings','player_closed_gate_crossings','illegal_graph_edges','enemy_wall_or_gate_crossings','enemy_move_despite_source_occlusion','nonapproaching_moves','dead_enemy_moves','source_wall_substeps','clearance_bad_substeps','nonunit_substeps','dead_enemy_substeps','enemy_overlap_samples','sprite_overflow_callbacks','marker_corrupt_callbacks']:
  assert not geo[k],(r,k,geo[k],geo['events'])
 I=items(seq[0],ram[0]);assert I==items(seq[1],ram[1]),r
 report[r]=dict(callbacks=len(seq[0]),active_state_mismatches=mm,node_mismatches=nm,item_mismatches=im,phase_mismatches=ph,oam_mismatches=oa,alive_mismatches=al,cadence=cads,geometry=geo,item_events=I,combat=check_combat(seq[0],ram[0]),endpoint={k:seq[0][-1][k] for k in K})
# Actual player health can differ from the fixed-monster V12, but item
# identity, amount and persistence remain independently observed.
assert report['ammo-hit']['item_events'][0]['ammo']==[37,87] and not report['ammo-miss']['item_events']
med=report['health-hit']['item_events'][-1];assert med['ids']==[17] and med['hp'][1]==min(99,med['hp'][0]+25) and all(e['ids']!=[17] for e in report['health-miss']['item_events'])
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
a0=2493;assert np.array_equal(R[a0:,0x690:0x69c],T[a0:,0x690:0x69c]);assert np.array_equal(R[a0:,0x520:0x538],T[a0:,0x520:0x538])
assert np.all(R[a0:,0x540:0x5a0]==R[a0,0x540:0x5a0])
P2=np.fromfile(d/'stationary-peek-ram.bin',np.uint8).reshape(-1,2048);assert np.all(P2[1511:,0x540:0x5a0]==P2[1511,0x540:0x5a0]);assert len([v for v in report['stationary-peek']['geometry']['events'] if v['callback']>=1511 and v['enemy']==j and v['stationary_camera']])==2
# The wide target actually moves in display coordinates rather than
# merely changing animation tiles. Isolate stationary peek and count
# upper-left sprite positions (geometry remains constant).
pos=P2[1511:1541,0x200+36*4:0x200+36*4+4]
poschanges=int(np.count_nonzero(np.any(pos[1:,[0,3]]!=pos[:-1,[0,3]],axis=1)))
tilechanges=int(np.count_nonzero(pos[1:,1]!=pos[:-1,1]));assert poschanges>1 and tilechanges>0
H=report['combat-hit']['combat'];M=report['combat-miss']['combat'];R=report['combat-reset']['combat']
assert [(x['before'],x['after'])for x in H['events']if x['hit']]==[(30,20),(20,10),(10,0)]
assert H['events'][-1]['hit']==False and H['corpse_draw_callbacks']>0 and H['corpse_last']>H['corpse_first']+300
assert len(M['events'])==3 and not M['confirmed_hits'] and not M['corpse_draw_callbacks']
assert [(x['before'],x['after'])for x in R['events']if x['hit']]==[(30,20),(20,10),(10,0)]*2 and R['initializations']==2
for key in ('combat-type1-9','combat-type1-11'):
 assert [(x['before'],x['after'])for x in report[key]['combat']['events']if x['hit']]==[(20,10),(10,0)]
print(json.dumps({'rom_sha256':hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),'core_callbacks':2*sum(r['callbacks'] for r in report.values()),'enemy_steps_two_cores':2*sum(r['geometry']['enemy_steps'] for r in report.values()),'enemy_physical_substeps_two_cores':2*sum(r['geometry']['physical_substeps'] for r in report.values()),'player_segments_two_cores':2*sum(r['geometry']['player_segments'] for r in report.values()),'stationary_peek_actual_sprite_position_changes':poschanges,'stationary_peek_actual_source_pose_tile_changes':tilechanges,'stationary_view_motion_same_when_turning_away':True,'actual_confirmed_hits_two_cores':2*sum(r['combat']['confirmed_hits']for r in report.values()),'shot_callbacks_two_cores':2*sum(len(r['combat']['events'])for r in report.values()),'corpse_draw_callbacks_two_cores':2*sum(r['combat']['corpse_draw_callbacks']for r in report.values()),'native_scanline_max':max(r['geometry']['max_oam_sprites_per_scanline'] for r in report.values()),'occluded_actual_distance':float(np.linalg.norm(P-E)),'revealed_actual_distance':float(np.linalg.norm(Q-E)),'routes':report},indent=2,default=lambda x:int(x)))
