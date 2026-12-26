"""Independently check physical source lines, conservative swept
clearance, live input and directly selected view IDs on real NES cores.
The control is bounded static E1M1 room, not a whole game."""
import argparse,csv,json,math,hashlib,collections
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('rom');p.add_argument('--lateral',action='store_true');a=p.parse_args()
B=Path(a.build);C=Path(a.captures);G=json.load(open(B/'layout.json'));W=Wad(a.wad);nx,ny=G['grid'];X0,Y0,_,_=G['source_bounds'];S=G['step'];legal=np.load(B/'legal.npy');secmap=np.load(B/'sector.npy');H=G['headings'];m=np.where(legal,0,255).astype(np.uint8)
wall=[];outer=[]
for aa,bb,fl,sp,t,s1,s2 in W.lines:
 solid=s2==65535 or bool(fl&1)
 if s2!=65535:
  a0,b0=W.heights(W.sides[s1][-1],0);a1,b1=W.heights(W.sides[s2][-1],0)
  solid|=abs(a0-a1)>24 or min(b0,b1)-max(a0,a1)<56
 if solid:wall.append((W.vertices[aa],W.vertices[bb]))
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
Amap=json.load(open(B/'atlas-map.json'));axisMap=np.load(B/'axis-map.npy');medMap=np.load(B/'medoid-map.npy');Scoords=Amap['states'];gainMap=np.load(B/'gain.npy');encoded=np.load(B/'shared-attrs.npy');mcoord=Amap['medoids'];NSTATE=Amap['state_count']
# Independently decode every shared source state from ROM bank index and
# ordinary native dictionary planes. Compare actual native RAM at runtime.
rom=Path(a.rom).read_bytes();lay=json.load(open(B/'blocks.json'))['all_blocks'];prove=np.zeros_like(encoded)
for r in lay:
 b=r['bank'];q=np.frombuffer(rom[16+b*8192:16+(b+1)*8192],np.uint8);indices=q[:NSTATE]
 db=r['dict_bank'];do=r['dict_offset'];d=np.frombuffer(rom[16+db*8192+do:16+db*8192+do+r['dict_bytes']],np.uint8)
 for i,tile in enumerate(r['tiles']):prove[:,tile]=d[i*256+indices.astype(int)]
assert np.array_equal(prove,encoded)
out={};kernels=[];world_total=collections.Counter()
V25=Path(a.captures).parent/'v25-controls'
for route in ('portal','far-turn','corridor-diagonal','legacy-turn','legacy-cardinal','legacy-diagonal','legacy-offaxis','legacy-wall','stress'):
 out[route]={};states=[]
 for suffix in ('','-fce'):
  csvfile=C/(route+suffix+'.csv');T=list(csv.DictReader(open(csvfile)));ram=np.memmap(C/(route+suffix+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048);assert len(T)==len(ram)
  D0=np.array([[int(t[k])for k in ('x','y','yaw','mode','pad')]for t in T]);active=D0[:,3]==1
  if route.startswith('legacy'):
   old=V25/(route+suffix+'.csv');T0=list(csv.DictReader(open(old)));assert len(T0)==len(T)
   for t,t0 in zip(T,T0):
    if t['mode']=='1':assert all(t[k]==t0[k]for k in ('x','yaw','mode','pad')) and int(t['y'])-112==int(t0['y']),(route,suffix,t,t0)
  st=[];R=collections.Counter();R['callbacks']=len(T);R['active']=int(active.sum());minclear=1e9;maxSnap=0.;last=None
  for i,r in enumerate(T):
   if not active[i]:continue
   x,y,yaw,mode,pad=D0[i];assert 0<=x<nx and 0<=y<ny
   assert r['nmi']==r['sim']==r['pub']and r['late']=='0',(route,suffix,i,r)
   pos=int(ram[i,0x90]);vYaw=int(ram[i,0x91]);vBank=int(ram[i,0x92]);vSlot=int(ram[i,0x93]);expect=round(int(yaw)*H/256)%H
   assert legal[y,x] and vYaw==expect
   ori=expect//5 if expect%5==0 else None
   if ori is not None:
    rank=int(axisMap[ori%4,y,x]);state=Amap['axis_offsets'][ori][1]+rank
    cx,cy,k=Amap['axis_positions'][ori%4][rank];assert int(ram[i,0x9c])==1
    assert int(ram[i,0xac])==255
    dx,dy=[(1,0),(1,1),(0,1),(-1,1)][ori%4]
    assert (x-cx)*dx+(y-cy)*dy==0
    assert k==secmap[y,x]
    R['exact_longitudinal_axis_callbacks']+=1
    if x==cx and y==cy:R['exact_position_axis_callbacks']+=1
   else:
    j=int(medMap[y,x]);state=j*32+Amap['nonaxis_keys'].index(expect)
    cx,cy,k=mcoord[j];assert int(ram[i,0x9c])==0 and ram[i,0xac]==j
    assert k==secmap[y,x]
    R['refined_nonaxis_callbacks']+=1
   gain0=int(gainMap[state]);assert Scoords[state]==[cx,cy,k,expect]
   assert vBank+256*vSlot==state and int(ram[i,0x9d])==cx and int(ram[i,0x9e])==cy and int(ram[i,0x9f])==gain0
   assert np.array_equal(ram[i,0x300:0x540],encoded[state]),(route,suffix,i,'native selector RAM')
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
   assert W.sector(*pt)==secmap[y,x] and secmap[y,x] in (37,38,40)
   R['sector_'+str(int(secmap[y,x]))+'_callbacks']+=1
   delta=float(np.linalg.norm(pt-np.array([X0+S*cx,Y0-S*cy])));maxSnap=max(delta,maxSnap)
   st.append((i,int(x),int(y),int(yaw),pos,state,actual,int(ram[i,0x15]),int(ram[i,0x16])))
   if last is not None and last[0]+1==i:
    ix,p0,y0,v0,slot0,pan0,wall0,bound0=last
    reset=bool((pad&16)and not int(T[ix]['pad'])&16)
    travel=bool(np.any(pt!=p0));turn=yaw!=y0
    if reset:
     assert (x,y,yaw)==(28,128,192);R['controller_resets']+=1
    else:
     R['movement_segments']+=int(travel)
     if travel:
      assert np.linalg.norm(pt-p0)<=math.sqrt(8)+1e-7 and not intersects(p0,pt)
      z=stepdist(p0,pt);assert z>=12.99,(route,i,z);minclear=min(minclear,z)
      prevsec=W.sector(*p0);currsec=W.sector(*pt)
      if prevsec!=currsec:
       R['source_sector_transfers']+=1;R['sector_transfer_'+str(prevsec)+'_to_'+str(currsec)]+=1
       f0,c0=W.heights(prevsec,0);f1,c1=W.heights(currsec,0);assert abs(f0-f1)<=24 and min(c0,c1)-max(f0,f1)>=56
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
       if clearance(candidate)<14.5+1e-7:R['source_linedef_clearance_blocks']+=1
       elif (cy<112 and not 14<=cx<42)or W.sector(*candidate)not in (37,38,40):R['declared_corridor_scope_blocks']+=1
       else:assert not inside(candidate),(route,suffix,i,candidate)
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
assert world_total['wall_block_events']>0 and world_total['sector_37_callbacks']>0 and world_total['sector_transfer_38_to_37']>0
print(json.dumps(dict(sha256=hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),total=world_total,routes=out,zero_missed_publications=True,zero_source_crossings=True,actual_dual_core_world_states_exact=True,legacy_physical_path_parity=True,note='Fixed actual native controller streams cold boot on both production cores. Check every active camera state against true source physical positions and selected shared source state ID, exact reconstructed native CPU selector RAM, and decoded ordinary PRG dictionaries; source walls/clearance independently decoded. Boundaries and declared corridor-scope stops separate from source wall; true sector37 traversal verified. Distinct scene hash at next callback; 60Hz publication does not mean unique visual scenes every motion tick.'),indent=2))
