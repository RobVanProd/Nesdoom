"""Native paired RGB/temporal audit across whole independent slow
approach and retreat. Every genuine camera move is compared to the same
source-linedef reference; stationary controller pulses and blocked
attempts do not count as a visual hold. All renderer/position-row/
dictionary/delta transitions identified from actual read-only NES RAM.
Gate opening/disocclusion is labeled separately from representation pop.
"""
import argparse,csv,sys,json,subprocess,math,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from fast_source import FastWad
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('baseline');p.add_argument('feather');p.add_argument('candidate');p.add_argument('inputs');p.add_argument('captures');p.add_argument('out');p.add_argument('--cache',default='');a=p.parse_args();C=Path(a.captures);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);P=Path(a.inputs)
cache=Path(a.cache)if a.cache else None
if cache:cache.mkdir(exist_ok=True,parents=True)
W=FastWad(a.wad);S=Wad(a.wad);spec=json.load(open(P/'slow-route-spec.json'));refs={};allreport={};events=[]
def source(r):
 k=(int(r['x']),int(r['y']),int(r['yaw']),int(r['doors']))
 if k not in refs:
  x=k[0]/8-800;y=-2016-k[1]/8;q,*_=W.view_fast(x,y,k[2],k[3],256,144)
  if not refs or len(refs)%113==0:
   z,*_=S.view(x,y,k[2],k[3],256,144);assert ((z.astype(float)-q)**2).mean()<2
  refs[k]=q.astype(np.float32)
 return refs[k]
def physical(r):return (int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']))
def scene_state(m,variant):
 if variant=='baseline':return ('global',None,None,None,None,0,0)
 if not m[0x6ef]:return ('global',None,None,None,None,0,0)
 row=tuple(map(int,m[0x6f2:0x6f5]))
 fine=int(m[0x6f5])if variant=='candidate'else 0
 delta=int(m[0x6f6])if variant=='candidate'else 0
 group=int(m[0x6fc])if variant=='candidate'else 0
 return ('local',row,fine,delta,group,int(m[0x6fd]),int(m[0x6fe]))
def near(r):
 x,y,*_=physical(r);return 1420<x<1700 and -2570<y<-2420
def band(r):
 x,y,*_=physical(r)
 return -2570<y<-2420 and (1448<=x<=1490 or 1630<=x<=1672)
def rect(r):
 x,y,*_=physical(r);return 1456<=x<1664 and -2560<y<=-2432
def outer(r):
 x,y,*_=physical(r);return rect(r)and (x<1460 or x>=1660)
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  low=max(0,yy+1-24);hi=min(144,yy+9-24)
  if low<hi:q[low:hi,xx:min(256,xx+8)]=False
 return q
def mse(x):return float(np.mean(x*x))
keys=['mode','x','y','yaw','doors','hp','ammo','frags','shots','blocks','target','visible','nmi','sim','pub','late']
variants=['baseline','feather','candidate'];roms=[a.baseline,a.feather,a.candidate]
def stat(vs):
 if not vs:return {'moves':0}
 z=np.asarray(vs);worst=int(np.argmax(z[:,1]));bad=int(np.argmax(z[:,0]));return dict(moves=len(vs),source_temporal_MSE=float(z[:,0].mean()),max_source_temporal_MSE=float(z[bad,0]),max_native_RGB_jump_RMS=float(z[worst,1]),source_RMS_at_max_native_jump=float(z[worst,2]),max_excess_native_jump_RMS=float(np.maximum(0,z[:,1]-z[:,2]).max()),avg_native_RGB_jump_RMS=float(z[:,1].mean()))
for e in spec:
 route=e['route'];allreport[route]={};pad=P/(route+'.pad');N=pad.stat().st_size
 for core,suffix,tool in [('nestopia','','tools/headless-fullram'),('fceumm','-fce','tools/fce-headless-fullram')]:
  trace=[list(csv.DictReader(open(C/v/(route+suffix+'.csv'))))for v in variants];ram=[np.fromfile(C/v/(route+suffix+'-ram.bin'),np.uint8).reshape(-1,2048)for v in variants]
  assert all(len(t)==N for t in trace)and all(len(m)==N for m in ram)
  assert all(all(t[i][k]==trace[0][i][k]for k in keys)for t in trace[1:]for i in range(N)),(route,core,'world parity')
  # Exact same physics state and OAM before comparing background RGB.
  assert all(np.array_equal(ram[0][:,0x200:0x300],m[:,0x200:0x300])for m in ram[1:])
  base=trace[0]
  # Capture contiguous approach & retreat, including any real initial
  # gate opening before test window (for separate disocclusion metric).
  ti=list(range(max(1,e['approach'][0]-20),min(N-1,e['retreat'][1]+3)));wanted=set(ti)
  frames=[]
  for v,rom in zip(variants,roms):
   key=hashlib.sha256(Path(rom).read_bytes()+pad.read_bytes()+core.encode()+np.asarray(ti,np.uint32).tobytes()).hexdigest()
   target=cache/(key+'.npz')if cache else None
   if target and target.exists():
    z=np.load(target);assert np.array_equal(z['callbacks'],ti);F={int(i):u for i,u in zip(z['callbacks'],z['pixels'])}
   else:
    q=subprocess.Popen([tool,rom,str(pad),str(O/f'{route}-{core}-{v}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);F={}
    for i in range(N):
     z=q.stdout.read(240*256*3);assert len(z)==240*256*3
     if i-1 in wanted:F[i-1]=np.frombuffer(z,np.uint8).reshape(240,256,3)[24:168].copy()
    assert q.wait()==0
    if target:np.savez_compressed(target,callbacks=np.asarray(ti),pixels=np.stack([F[i]for i in ti]))
   frames.append(F)
  state=[[scene_state(m[i],v)for i in range(N)]for m,v in zip(ram,variants)]
  masks={i:mask(ram[0][i])for i in ti};sources={i:source(base[i])for i in ti}
  result={v:{'directions':{},'rgb_N':0,'rgb_MSE_sum':0.,'transfer_events':0,'position_row_events':0,'dictionary_group_events':0,'delta_mode_events':0,'sentinel_mode_events':0,'sentinel_count_events':0,'stationary_background_changes':0,'outer_exact_global_callbacks':0,'outer_exact_global_hash_mismatches':0,'held_gate_source_crossings':0}for v in variants}
  # Measure each whole direction, plus fixed world band and original
  # ±2 outer-transition callback windows, including potential inward pop.
  for vj,v in enumerate(variants):
   rr=result[v];F=frames[vj];st=state[vj];trans=[i for i in ti if i-1 in wanted and st[i][0]!=st[i-1][0]]
   for dirn,lim in [('approach',e['approach']),('retreat',e['retreat'])]:
    q=range(max(lim[0],ti[0]+1),min(lim[1],ti[-1]+1));allv=[];bandv=[];outerv=[];rowv=[];holds=[];run=0;local_moving=0;dist_local=0
    for i in q:
     r,t=base[i],base[i-1];x,y,yaw,door=physical(r);old=physical(t)
     assert bool(door&1)==bool(e['door_held']), (route,dirn,i,door)
     if near(r):
      occ=masks[i];rr['rgb_MSE_sum']+=float(((F[i].astype(np.float32)[occ]-sources[i][occ])**2).sum());rr['rgb_N']+=int(occ.sum()*3)
     if outer(r)and st[i][0]=='global':
      rr['outer_exact_global_callbacks']+=1;rr['outer_exact_global_hash_mismatches']+=int(trace[vj][i+1]['scenery_hash']!=base[i+1]['scenery_hash'])
     mm=masks[i]&masks[i-1]
     if not mm.any():continue
     delta=(F[i].astype(np.float32)-F[i-1].astype(np.float32))[mm];sd=(sources[i]-sources[i-1])[mm]
     changed=bool(np.any(delta));moving=old[:3]!=physical(r)[:3];gate_changed=old[3]!=door
     if not moving and not gate_changed:
      rr['stationary_background_changes']+=int(changed);continue
     if gate_changed:continue
     if moving:
      val=(mse(delta-sd),math.sqrt(mse(delta)),math.sqrt(mse(sd)))
      allv.append(val)
      if band(r)or band(t):bandv.append(val)
      if any(abs(i-j)<=2 for j in trans):outerv.append(val)
      mode_change=st[i][0]!=st[i-1][0];position_change=st[i][1]!=st[i-1][1] and st[i][0]==st[i-1][0]=='local'
      fine_change=st[i][2]!=st[i-1][2]
      delta_change=st[i][3]!=st[i-1][3] and st[i][0]==st[i-1][0]=='local'
      group_change=st[i][4]!=st[i-1][4] and st[i][0]==st[i-1][0]=='local'
      sentinel_change=st[i][5:]!=st[i-1][5:];rr['sentinel_mode_events']+=int(st[i][5]!=st[i-1][5]);rr['sentinel_count_events']+=int(st[i][6]!=st[i-1][6]);rr['transfer_events']+=int(mode_change);rr['position_row_events']+=int(position_change);rr['delta_mode_events']+=int(delta_change);rr['dictionary_group_events']+=int(group_change)
      if mode_change or position_change or group_change or delta_change or sentinel_change:
       rowv.append(val);events.append(dict(route=route,core=core,variant=v,direction=dirn,callback=i,from_camera=old,to_camera=physical(r),from_representation=st[i-1],to_representation=st[i],old_outer_transfer=mode_change,position_row_transition=position_change,subcell_transition=fine_change,delta_mode_transition=delta_change,dictionary_group_transition=group_change,sentinel_transition=sentinel_change,exact_edge_global_transition=outer(r)or outer(t),source_temporal_MSE=val[0],native_RGB_jump_RMS=val[1],source_RGB_jump_RMS=val[2],gate_disocclusion=False))
      if st[i][0]==st[i-1][0]=='local':
       local_moving+=1;dist_local+=changed
       if changed:holds.append(run+1);run=0
       else:run+=1
      else:
       if run:holds.append(run+1);run=0
    if run:holds.append(run+1)
    rr['directions'][dirn]=dict(whole=stat(allv),fixed_spatial_band=stat(bandv),original_outer_plusminus2=stat(outerv),all_position_or_representation_changes=stat(rowv),local_moving_intervals=local_moving,local_distinct_RGB=dist_local,local_hold_p95=float(np.percentile(holds,95))if holds else None,local_hold_max=int(max(holds))if holds else None)
   rr['near_RGB_MSE']=rr['rgb_MSE_sum']/max(1,rr['rgb_N'])
  # compare same fixed spatial and temporal sets, never different event
  # counts; original ±2 candidate windows use *same baseline frames*.
  # Recompute baseline score on candidate-specific outer windows.
  for vj,v in enumerate(variants[1:],1):
   r=result[v];trans=[i for i in ti if i-1 in wanted and state[vj][i][0]!=state[vj][i-1][0]]
   for dirn,lim in [('approach',e['approach']),('retreat',e['retreat'])]:
    vals=[]
    for i in range(max(lim[0],ti[0]+1),min(lim[1],ti[-1]+1)):
     if not any(abs(i-j)<=2 for j in trans)or physical(base[i])[:3]==physical(base[i-1])[:3]:continue
     mm=masks[i]&masks[i-1];sd=(sources[i]-sources[i-1])[mm];delta=(frames[0][i].astype(np.float32)-frames[0][i-1].astype(np.float32))[mm];vals.append((mse(delta-sd),math.sqrt(mse(delta)),math.sqrt(mse(sd))))
    z=r['directions'][dirn];z['baseline_same_outer_windows']=stat(vals)
    for label in ('whole','fixed_spatial_band'):
     b=result['baseline']['directions'][dirn][label];c=z[label]
     assert b['moves']==c['moves']
     for key in ('source_temporal_MSE','max_native_RGB_jump_RMS','max_source_temporal_MSE','max_excess_native_jump_RMS'):
      z[label][key+'_regression']=c[key]/max(1e-9,b[key])-1
    b=z['baseline_same_outer_windows'];c=z['original_outer_plusminus2']
    if b['moves']:
     assert b['moves']==c['moves'];c['source_temporal_MSE_regression']=c['source_temporal_MSE']/b['source_temporal_MSE']-1
   r['near_RGB_MSE_reduction']=1-r['near_RGB_MSE']/result['baseline']['near_RGB_MSE']
  allreport[route][core]=result
  print(route,core,'near',[(v,round(result[v].get('near_RGB_MSE_reduction',0),3))for v in variants],'candidate directional band',[(d,round(result['candidate']['directions'][d]['fixed_spatial_band']['source_temporal_MSE_regression'],3))for d in ('approach','retreat')],flush=True)
(O/'slow-audit.json').write_text(json.dumps(allreport,indent=2));(O/'transition-events.json').write_text(json.dumps(events,indent=2))
