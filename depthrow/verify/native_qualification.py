"""Independently check physical source lines, conservative swept
clearance, live input and directly selected view IDs on real NES cores.
The control is bounded static E1M1 room, not a whole game."""
import argparse,csv,json,math,hashlib,collections
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('rom');p.add_argument('--lateral',action='store_true');a=p.parse_args()
B=Path(a.build);C=Path(a.captures);G=json.load(open(B/'layout.json'));W=Wad(a.wad);nx,ny=G['grid'];X0,Y0,_,_=G['source_bounds'];S=G['step'];m=np.fromfile(B/'pose-map.bin',np.uint8).reshape(ny,nx);centers=np.array(G['positions']);H=G['headings'];D0=np.load(Path(a.build)/'source-depth-stats.npy');panGain=np.where((D0[:,1]>=80)&(D0[:,0]>0)&(D0[:,2]<=1.8*D0[:,0])&(D0[:,3]>=.35),np.round(384/np.maximum(1,D0[:,1])),0).clip(0,5).astype(np.uint8)
wall=[];outer=[]
for aa,bb,fl,sp,t,s1,s2 in W.lines:
 if s2==65535 or fl&1:wall.append((W.vertices[aa],W.vertices[bb]))
 if s2==65535:outer.append((W.vertices[aa],W.vertices[bb]))
A=np.array([x[0]for x in wall],float);B0=np.array([x[1]for x in wall],float);D=B0-A;Q=np.maximum(1,(D*D).sum(1))
def clearance(p):
 f=np.clip(((p-A)*D).sum(1)/Q,0,1);return float(np.linalg.norm(p-(A+f[:,None]*D),axis=1).min())
def inside(p):
 x,y=p;hit=False
 for (ax,ay),(bx,by)in outer:
  if (ay>y)!=(by>y)and x<(bx-ax)*(y-ay)/(by-ay)+ax:hit=not hit
 return hit
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def intersects(p,q):
 d=q-p
 return ((cross(d,A-p)*cross(d,B0-p)<0)&(cross(D,p-A)*cross(D,q-A)<0)).any()
def stepdist(p,q):
 # Exact segment-to-segment closest distance in 2D: intersections + all
 # endpoint-to-segment minima; robust finite segments.
 v=q-p;qq=float(v@v)
 if qq<=0:return clearance(p)
 u=np.clip(((A-p)*v).sum(1)/qq,0,1);u1=np.clip(((B0-p)*v).sum(1)/qq,0,1)
 return min(clearance(p),clearance(q),float(np.linalg.norm(A-(p+u[:,None]*v),axis=1).min()),float(np.linalg.norm(B0-(p+u1[:,None]*v),axis=1).min()))
Amap=json.load(open(B/'anchor-map.json'))['groups']
out={};kernels=[];world_total=collections.Counter()
V23=Path(a.captures).parent/'v23-controls'
OLD=Path(a.captures).resolve().parents[1]/'scrollroom-final'/'lateral-final'
for route in ('room','alternate','stress','spin','wallface','fullturn','approach','approach-north','approach-east','approach-west','approach-offset'):
 out[route]={};states=[]
 for suffix in ('','-fce'):
  csvfile=C/(route+suffix+'.csv');T=list(csv.DictReader(open(csvfile)));ram=np.memmap(C/(route+suffix+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048);assert len(T)==len(ram)
  D0=np.array([[int(t[k])for k in ('x','y','yaw','mode','pad')]for t in T]);active=D0[:,3]==1
  old=OLD/(route+suffix+'.csv')
  if not old.exists():old=V23/(route+suffix+'.csv')
  T0=list(csv.DictReader(open(old)));assert len(T0)==len(T)
  keys=['x','y','yaw','mode','pad'];assert all(all(t[k]==t0[k]for k in keys)for t,t0 in zip(T,T0)),(route,suffix,'V23 physics parity')
  st=[];R=collections.Counter();R['callbacks']=len(T);R['active']=int(active.sum());minclear=1e9;maxSnap=0.;last=None
  for i,r in enumerate(T):
   if not active[i]:continue
   x,y,yaw,mode,pad=D0[i];assert 0<=x<nx and 0<=y<ny
   assert r['nmi']==r['sim']==r['pub']and r['late']=='0',(route,suffix,i,r)
   pos=int(ram[i,0x90]);vYaw=int(ram[i,0x91]);vBank=int(ram[i,0x92]);vSlot=int(ram[i,0x93]);expect=round(int(yaw)*H/256)%H
   state=pos*H+expect
   assert m[y,x]!=255 and pos==m[y,x] and vYaw==expect
   cx=int((centers[pos,0]-X0)//S);cy=int((Y0-centers[pos,1])//S);gain0=int(panGain[state])
   chosen=None
   if expect%10==0:
    ori=expect//10;long=int(x if ori%2==0 else y);lat=int(y if ori%2==0 else x)
    mx=max(abs(int(x)-cx),abs(int(y)-cy))
    for q in Amap[ori*56+long]:
     diff=abs(q['lateral']-lat)
     if q['source_sector']==G['position_sectors'][pos] and diff<=min(mx,q['tolerance']) and (chosen is None or diff<abs(chosen['lateral']-lat)):chosen=q
   assert int(ram[i,0x9c])==int(chosen is not None),(route,suffix,i,'flag')
   if chosen:
    state=chosen['state'];cx=chosen['physical_x'];cy=chosen['physical_y'];gain0=chosen['gain']
    R['selected_anchor_callbacks']+=1
    if state>=1440:R['new_depth_anchor_callbacks']+=1
    if int(x)==cx and int(y)==cy:R['exact_position_anchor_callbacks']+=1
   assert vBank==state//14 and vSlot==state%14 and int(ram[i,0x9d])==cx and int(ram[i,0x9e])==cy and int(ram[i,0x9f])==gain0,(route,suffix,i,state,vBank,vSlot,cx,cy,gain0)
   base_pan=round(192*math.tan(((int(yaw)-expect*256/H+128)%256-128)*2*math.pi/256))
   correction=0
   if a.lateral:
    dx=int(x)-cx;dy=int(y)-cy
    th=round(int(yaw)/32)*2*math.pi/8;mx,my=round(math.cos(th)),round(math.sin(th));lat=-dx*my+dy*mx;sign=-1 if lat<0 else 1;lat=abs(lat)
    if mx and my:lat-=lat//4
    correction=sign*lat*gain0
   expected=max(-15,min(15,base_pan+correction))
   actual=int(ram[i,0x94]);actual=actual if actual<128 else actual-256
   lat0=int(ram[i,0x95]);lat0=lat0 if lat0<128 else lat0-256
   assert actual==expected and lat0==expected-base_pan,(route,suffix,i,base_pan,correction,actual,expected,lat0)
   if lat0:R['lateral_synthesis_callbacks']+=1
   pt=np.array([X0+S*x,Y0-S*y]);cl=clearance(pt);minclear=min(minclear,cl)
   assert inside(pt) and cl>=14.5-1e-7
   assert W.sector(*pt)==G['position_sectors'][pos]
   delta=float(np.linalg.norm(pt-np.array([X0+S*cx,Y0-S*cy])));maxSnap=max(delta,maxSnap)
   st.append((i,int(x),int(y),int(yaw),pos,state,actual,int(ram[i,0x15]),int(ram[i,0x16])))
   if last is not None and last[0]+1==i:
    ix,p0,y0,v0,slot0,pan0,wall0,bound0=last
    reset=bool((pad&16)and not int(T[ix]['pad'])&16)
    travel=bool(np.any(pt!=p0));turn=yaw!=y0
    if reset:
     assert (x,y,yaw)==(28,16,192);R['controller_resets']+=1
    else:
     R['movement_segments']+=int(travel)
     if travel:
      assert np.linalg.norm(pt-p0)<=math.sqrt(8)+1e-7 and not intersects(p0,pt)
      z=stepdist(p0,pt);assert z>=12.99,(route,i,z);minclear=min(minclear,z)
     wall_delta=(int(ram[i,0x15])-wall0)%256
     bound_delta=(int(ram[i,0x16])-bound0)%256
     if pad&12:
      ang=round(int(yaw)/32)*2*math.pi/8;dx=int(round(math.cos(ang)));dy=int(round(math.sin(ang)))
      if pad&4:dx=-dx;dy=-dy
      candidate=p0+np.array([dx*S,-dy*S]);cx=int((candidate[0]-X0)//S);cy=int((Y0-candidate[1])//S)
      expected_bound=not(0<=cx<nx and 0<=cy<ny)
      expected_wall=not expected_bound and m[cy,cx]==255
      if expected_bound:assert bound_delta==1 and wall_delta==0 and not travel
      elif expected_wall:
       assert wall_delta==1 and bound_delta==0 and not travel
       assert clearance(candidate)<14.5+1e-7 or not inside(candidate) or W.sector(*candidate)not in (38,40)
       if clearance(candidate)<14.5+1e-7:R['source_linedef_clearance_blocks']+=1
      else:assert wall_delta==bound_delta==0 and np.array_equal(pt,candidate)
     else:assert not travel and wall_delta==bound_delta==0
     R['wall_block_events']+=wall_delta
     R['bounded_edge_events']+=bound_delta
     if travel or turn:
      R['moving_or_turning_callbacks']+=1
      cat='both' if travel and turn else 'translation' if travel else 'turn'
      R[cat+'_callbacks']+=1
      R['distinct_key_camera_state']+=int((pos,state)!=(v0,slot0))
      R['distinct_synthesized_camera_state']+=int((pos,state,actual)!=(v0,slot0,pan0))
      if i+1<len(T):
       diff=int(T[i+1]['view_hash']!=T[i]['view_hash'])
       R['distinct_native_scene_hash']+=diff;R[cat+'_distinct_native_scene_hash']+=diff
   last=(i,pt,int(yaw),pos,state,actual,int(ram[i,0x15]),int(ram[i,0x16]))
   assert ram[i,0x200]==167 and ram[i,0x201]==2 and ram[i,0x203]==248
   # Full actual OAM sprite count per visible scanline.
   ys=ram[i,0x200:0x300:4].astype(int)
   mxs=int(max(np.sum((ys<j)&(j<=ys+8))for j in range(240)))
   assert mxs<=8,(route,i,mxs)
   R['max_OAM_sprites_seen']=max(R['max_OAM_sprites_seen'],mxs)
  R['min_true_wall_clearance']=minclear;R['max_actual_camera_center_error']=maxSnap
  out[route]['fceumm'if suffix else 'nestopia']=dict(R);states.append({r[0]:r[1:]for r in st})
  for k,v in R.items():
   if k=='max_OAM_sprites_seen':world_total[k]=max(world_total[k],v)
   elif k not in ('min_true_wall_clearance','max_actual_camera_center_error'):world_total[k]+=v
 # Initial cores differ by one boot callback only; compare all both
 # active states by original recorded pad callback, after boot.
 common=set(states[0])&set(states[1])
 bad=sum(states[0][i]!=states[1][i]for i in common);assert bad==0,(route,bad)
 out[route]['cross_core_matched_state_callbacks']=len(common)
assert world_total['wall_block_events']>0 and world_total['bounded_edge_events']>0
print(json.dumps(dict(sha256=hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),total=world_total,routes=out,zero_missed_publications=True,zero_source_crossings=True,actual_dual_core_world_states_exact=True,note='Fixed actual native controller streams cold boot on both production cores. Check every active camera state against true source physical positions and selected native PRG bank/slot; source walls/clearance independently decoded. Boundary events separate from source wall. Distinct scene hash at next callback; 60Hz publication does not mean unique visual scenes every motion tick.'),indent=2))
