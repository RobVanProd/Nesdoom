"""Generalized source-space codec lattice, all eight movement axes.
Geometry only: no recorded controller path inputs. Every legal source
cell uses exact longitudinal depth for an axis key, chooses nearest
same-sector legal lateral lane; other key headings use globally
refined same-sector representative positions. Reuse exact old visual
source samples by world pose; render new poses with independently
validated fast source compiler."""
import argparse,collections,json,sys,math,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from fast_source import FastWad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base');p.add_argument('depth');p.add_argument('out');p.add_argument('--workers',type=int,default=7);a=p.parse_args()
B=Path(a.base);D=Path(a.depth);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
G=json.load(open(B/'layout.json'));W,H=G['grid'];X0,Y0,_,_=G['source_bounds'];S=G['step'];HKEY=G['headings'];spx,spy=G['spawn_index'];assert HKEY==40
M=np.fromfile(B/'pose-map.bin',np.uint8).reshape(H,W);sec0=np.array(G['position_sectors']);sec=np.where(M<255,sec0[np.minimum(M,len(sec0)-1)],-1)
legal=[(int(x),int(y),int(sec[y,x]))for y,x in np.argwhere(M<255)]
V=np.asarray(legal);P=[(int((x-X0)//S),int((Y0-y)//S),int(k))for (x,y),k in zip(G['positions'],G['position_sectors'])]
assert len(V)==1700
directions=[(1,0),(1,1),(0,1),(-1,1)]
# Regular source-coordinate phase centered on the source spawn axis.
# Cross-section runs use exact true sector and contiguous geometry.
# Each cardinal lane interval = 3 lattice cells, diagonal interval
# = 4 diagonal cells; choose midpoint for thin disconnected runs.
spacing=[3,4,3,4];axpos=[];axmap=[];coverage=[]
for j,(dx,dy)in enumerate(directions):
 groups=collections.defaultdict(list);nat=-spx*dy+spy*dx;stride=dx*dx+dy*dy
 for x,y,k in legal:groups[(x*dx+y*dy,k)].append((-x*dy+y*dx,x,y))
 targets={};Pj=set()
 for (ll,k),rr in sorted(groups.items()):
  rr=sorted(rr);ts=np.array([q[0]for q in rr]);cuts=np.where(np.diff(ts)!=stride)[0]+1
  for run in np.split(np.array(rr),cuts):
   first=int(run[0,0]);phase=nat+(first-nat)%stride
   chosen=[q for q in run if (int(q[0])-phase)%(stride*spacing[j])==0]
   if not chosen:chosen=[run[len(run)//2]]
   for q in chosen:Pj.add((int(q[1]),int(q[2]),k))
   for tt,x,y in run:
    z=min(chosen,key=lambda q:(abs(int(q[0])-int(tt)),int(q[0])))
    targets[int(x),int(y)]=(int(z[1]),int(z[2]),k)
 pts=sorted(Pj,key=lambda q:(q[1],q[0],q[2]));ids={q:i for i,q in enumerate(pts)};mm=np.full((H,W),65535,np.uint16)
 errs=[];errlong=[]
 for (x,y),q in targets.items():
  mm[y,x]=ids[q];ex,ey,k=q;errs.append(math.hypot(x-ex,y-ey)*S);errlong.append(abs((x-ex)*dx+(y-ey)*dy)*S/math.hypot(dx,dy))
 assert max(errlong)==0
 axpos.append(pts);axmap.append(mm)
 coverage.append(dict(axis=j,orientation_yaw=[j*32,(j+4)*32],position_count=len(pts),legal=1700,exact_source_position_count=int(sum(z==0 for z in errs)),mean_lateral_world_error=float(np.mean(errs)),max_lateral_world_error=float(max(errs)),max_longitudinal_error=0,regular_lattice_spacing=spacing[j]))
# Preserve all previous medoid coordinates; greedily refine global
# spatial coverage with no input trajectories or source rendered images.
nonkeys=[i for i in range(40)if i%5]
Nmax=6144;target=(Nmax-2*sum(map(len,axpos)))//len(nonkeys)
assert target>=len(P)
same=V[:,2,None]==V[:,2][None,:];dist=((V[:,None,:2]-V[None,:,:2])**2).sum(2);dist=np.where(same,dist,100000)
vi={tuple(x):i for i,x in enumerate(V)};selected=[vi[q]for q in P];best=dist[:,selected].min(1)
while len(selected)<target:
 benefit=np.maximum(best[:,None]-dist,0).sum(0);benefit[selected]=-1;i=int(benefit.argmax());selected.append(i);best=np.minimum(best,dist[:,i])
Pnew=[tuple(map(int,V[i]))for i in selected]
closest=np.argmin(dist[:,selected],axis=1);medmap=np.full((H,W),255,np.uint8)
for (x,y,k),i in zip(legal,closest):medmap[y,x]=i
# State indices: all ordinary yaw keys, then paired dense axes.
states=[];baseCount=len(Pnew)*len(nonkeys)
for x,y,k in Pnew:
 for yaw in nonkeys:states.append((x,y,k,yaw))
offset=[]
for j,pts in enumerate(axpos):
 o=len(states)
 for ori in (j,j+4):
  offset.append((ori,len(states),len(pts)))
  for x,y,k in pts:states.append((x,y,k,ori*5))
assert len(states)<=Nmax,len(states)
offset=sorted(offset)
meta=dict(state_count=len(states),base_state_count=baseCount,base_medoid_count=len(Pnew),medoids=[list(q)for q in Pnew],nonaxis_keys=nonkeys,axis_offsets=[list(q)for q in offset],axis_positions=[[list(q)for q in p]for p in axpos],states=[list(q)for q in states],coverage=coverage,base_mean_error_old=float(np.sqrt(dist[:,selected[:36]].min(1)).mean()*S),base_mean_error_new=float(np.sqrt(best).mean()*S),base_max_error_old=float(np.sqrt(dist[:,selected[:36]].min(1)).max()*S),base_max_error_new=float(np.sqrt(best).max()*S),note='Every legal lattice cell chooses true same-sector source longitudinal depth for eight key movement axes. Regular lateral lane phase from true source spawn and independent geometric runs; no route-specific inputs. Original collision/physical map and all original medoid locations preserved.')
(O/'atlas-map.json').write_text(json.dumps(meta,indent=2))
np.save(O/'axis-map.npy',np.stack(axmap));np.save(O/'medoid-map.npy',medmap)
oldviews=np.load(B/'source-views.npy',mmap_mode='r');olddep=np.load(B/'source-depth-stats.npy');oldattrs=np.load(B/'attrs.npy')
depviews=np.load(D/'anchor-views.npy',mmap_mode='r');depdep=np.load(D/'anchor-depth.npy');depattrs=np.load(D/'attrs.npy')
A=json.load(open(D/'anchor-map.json'))
old={}
for i,(x,y,k)in enumerate(P):
 for key in range(40):old[x,y,key]=i*40+key
for i,(ori,x,y)in enumerate(A['extra_positions']):old[x,y,ori*10]=1440+i
def init():
 global ref
 ref=FastWad(a.wad)
def source(q):
 i,x,y,k,key=q;pix,mask,dep=ref.view_fast(X0+S*x,Y0-S*y,key*256/40,0)
 crop=(mask==3)[:,16:240];d=dep[:,16:240][crop];ds=np.percentile(d,[25,50,75]).tolist()if len(d)else [0.,0.,0.]
 return i,pix,[*ds,float(crop.mean())]
if __name__=='__main__':
 n=len(states);pix=np.lib.format.open_memmap(O/'source-views.npy',mode='w+',dtype=np.uint8,shape=(n,144,256,3));depth=np.zeros((n,4),np.float32);attrs=np.zeros((n,576),np.uint8);fresh=[];reused=[]
 for i,(x,y,k,key)in enumerate(states):
  q=old.get((x,y,key))
  if q is None:fresh.append((i,x,y,k,key));continue
  reused.append(i)
  if q<1440:pix[i]=oldviews[q];depth[i]=olddep[q];attrs[i]=oldattrs[q]
  else:pix[i]=depviews[q-1440];depth[i]=depdep[q-1440];attrs[i]=depattrs[q]
 with Pool(a.workers,initializer=init)as pool:
  for j,(i,r,d)in enumerate(pool.imap_unordered(source,fresh,chunksize=8),1):
   pix[i]=r;depth[i]=d
   if j%250==0:print(j,'/',len(fresh),'new source views',file=sys.stderr,flush=True)
 pix.flush();np.save(O/'source-depth.npy',depth);np.save(O/'direct-attrs.npy',attrs);np.save(O/'fresh-ids.npy',np.array([q[0]for q in fresh],np.int32))
 gain=np.where((depth[:,1]>=80)&(depth[:,0]>0)&(depth[:,2]<=1.8*depth[:,0])&(depth[:,3]>=.35),np.round(384/np.maximum(1,depth[:,1])),0).clip(0,5).astype(np.uint8)
 np.save(O/'gain.npy',gain)
 print(json.dumps({k:v for k,v in meta.items()if k not in ('medoids','axis_positions','states')}|dict(newly_projected_views=len(fresh),reused_exact_old_source_views=len(reused),frame_RGB_bytes=int(pix.nbytes),source_geometry_depths_preserved=True),indent=2))
