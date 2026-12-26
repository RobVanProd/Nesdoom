"""Read-only actual source geometry working-set and memory bound.
No source images/ROM generation. Count physical 2-unit legal positions
with native V26 clearance/step/headroom, exact WAD BSP classification.
Door masks closed/all raised are physical bounds, not game key logic."""
import argparse,json,math,struct,sys,collections
from pathlib import Path
import numpy as np
from scipy.ndimage import label
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scaleroom'/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');a=p.parse_args();W=Wad(a.wad)
P=np.array(W.vertices);xmin,ymin=map(int,P.min(0));xmax,ymax=map(int,P.max(0));S=2;nx=(xmax-xmin)//S+1;ny=(ymax-ymin)//S+1
X=xmin+S*np.arange(nx);Y=ymax-S*np.arange(ny);N=nx*ny
start=next(q[:2]for q in struct.iter_unpack('<hhhhh',W.map['THINGS'])if q[3]==1);spawn=((start[0]-xmin)//S,(ymax-start[1])//S)
# Exact signed BSP comparisons, no inferred coarse sector colors.
sec=np.empty(N,np.int16);todo=[(len(W.nodes)-1,np.arange(N,dtype=np.int32))]
while todo:
 n,ids=todo.pop()
 if not len(ids):continue
 if n&32768:
  _,sg=W.subs[n&32767];_,_,_,lid,side,_=W.segs[sg];sec[ids]=W.sides[W.lines[lid][5+side]][-1];continue
 x,y,dx,dy,*bb,c0,c1=W.nodes[n];xx=xmin+S*(ids%nx);yy=ymax-S*(ids//nx)
 k=(xx-x)*dy>(yy-y)*dx
 todo.append((c0,ids[k]));todo.append((c1,ids[~k]))
sec=sec.reshape(ny,nx)
outer=[(W.vertices[A],W.vertices[B])for A,B,flags,sp,tag,s1,s2 in W.lines if s2==65535]
inside=np.zeros((ny,nx),bool)
for i,y in enumerate(Y):
 hits=sorted((bx-ax)*(int(y)-ay)/(by-ay)+ax for (ax,ay),(bx,by)in outer if (ay>y)!=(by>y))
 inside[i]=(len(hits)-np.searchsorted(hits,X,side='right'))%2==1
def solid_and_portal(mask):
 H=[W.heights(k,mask)for k in range(len(W.secs))];walls=[];portals=[]
 for i,(aa,bb,flags,sp,tag,s1,s2)in enumerate(W.lines):
  k=W.sides[s1][-1];solid=(s2==65535 or bool(flags&1));j=None
  if s2!=65535:
   j=W.sides[s2][-1];f,c=H[k];g,d=H[j];solid|=abs(f-g)>24 or min(c,d)-max(f,g)<56
  if solid:walls.append((W.vertices[aa],W.vertices[bb]))
  elif j is not None and k!=j:portals.append((k,j,i))
 return H,walls,portals
def accessible(mask):
 H,wall,portals=solid_and_portal(mask);bad=np.zeros((ny,nx),bool)
 for (ax,ay),(bx,by)in wall:
  minx=max(0,int(math.floor((min(ax,bx)-14.5-xmin)/S)));maxx=min(nx-1,int(math.ceil((max(ax,bx)+14.5-xmin)/S)))
  miny=max(0,int(math.floor((ymax-max(ay,by)-14.5)/S)));maxy=min(ny-1,int(math.ceil((ymax-min(ay,by)+14.5)/S)))
  xx=X[minx:maxx+1][None,:].astype(float);yy=Y[miny:maxy+1][:,None].astype(float);dx=bx-ax;dy=by-ay;t=np.clip(((xx-ax)*dx+(yy-ay)*dy)/max(1,dx*dx+dy*dy),0,1)
  bad[miny:maxy+1,minx:maxx+1]|=(xx-(ax+t*dx))**2+(yy-(ay+t*dy))**2<14.5**2
 head=np.array([c-f>=56 for f,c in H]);legal=inside&~bad&head[sec]
 cc,n=label(legal,structure=np.ones((3,3),np.uint8));j=int(cc[spawn[1],spawn[0]]);assert j>0
 reach=cc==j;return reach,legal,wall,portals,n
def runs_axis(A,ax):
 if ax==0:
  for x in range(nx):yield A[:,x],0,1
 elif ax==2:
  for y in range(ny):yield A[y,::-1],0,1
 elif ax==1:
  for l in range(nx+ny-1):
   xx=np.arange(min(nx-1,l),max(0,l-(ny-1))-1,-1);yy=l-xx
   yield A[yy,xx],int(yy[0]-xx[0]+nx-1),2
 else:
  for l in range(nx+ny-1):
   d=l-(nx-1);xx=np.arange(min(nx-1,ny-1-d),max(0,-d)-1,-1);yy=xx+d
   yield A[yy,xx],int(nx+ny-2-xx[0]-yy[0]),2
def counts(A,ax,steps):
 nat=[spawn[1],spawn[1]-spawn[0]+nx-1,nx-1-spawn[0],nx+ny-2-spawn[0]-spawn[1]][ax];total=[0]*len(steps);nr=0
 for q,off,st in runs_axis(A,ax):
  cut=np.r_[0,np.flatnonzero(q[1:]!=q[:-1])+1,len(q)];starts=cut[:-1];ends=cut[1:]-1;ok=q[starts]>=0
  a0=off+st*starts[ok];b0=off+st*ends[ok];nr+=len(a0)
  phase=nat+(a0-nat)%st
  for j,step in enumerate(steps):
   gap=st*step;reg=phase+np.floor_divide(a0-phase+gap-1,gap)*gap
   total[j]+=int(np.maximum(1,np.floor_divide(b0-reg,gap)+1).sum())
 return nr,total
def assess(mask,name):
 reach,legal,wall,portal,ncomp=accessible(mask);A=np.where(reach,sec,-1);N0=int(reach.sum());counts0={str(k):int(n)for k,n in zip(*np.unique(sec[reach],return_counts=True))};reachable=set(map(int,counts0))
 adj=[q for q in portal if q[0]in reachable and q[1]in reachable];pairs=sorted(set(tuple(sorted(q[:2]))for q in adj))
 rows=int(sum(1+np.count_nonzero(row[1:]!=row[:-1])for row in A))
 physruns=int(sum(1+np.count_nonzero(row[1:]!=row[:-1])for row in reach))
 coarse=[]
 # Source-aligned samples anchored to player on actual 2-unit grid.
 for gap in (4,8,16,32,64):
  stride=gap//2;y0=spawn[1]%stride;x0=spawn[0]%stride;coarse.append({'source_spacing_u':gap,'reachable_sampled_cells':int(reach[y0::stride,x0::stride].sum())})
 axis=[counts(A,j,[3,12]if j%2==0 else [4,14])for j in range(4)]
 views=[]
 for tag,idx,density in [('V25_density',0,67/1700),('V26_new_corridor_density',1,95/4808)]:
  ac=2*sum(z[1][idx]for z in axis);med=math.ceil(N0*density);st=ac+32*med
  views.append(dict(strategy=tag,axis_states=ac,ordinary_medoids=med,ordinary_states=32*med,total_states=st,raw_selector_bytes=st*576,shared_index_bytes=st*103,shared_dictionary_bytes=147456,optimistic_shared_total=st*103+147456,multiplier_of_1MiB=(st*103+147456)/1048576))
 return dict(door_mask=mask,name=name,legal_physical_cells=int(legal.sum()),connected_from_spawn=N0,source_sectors=len(reachable),reachable_source_sector_counts=counts0,connected_components=ncomp,impassable_source_linedefs=len(wall),reachable_open_portal_linedefs=len(adj),reachable_sector_pairs=len(pairs),reachable_source_sector_pair_list=pairs,grid_bitset_bytes=math.ceil(nx/8)*ny,sector_row_run_count=rows,legal_row_run_count=physruns,optimistic_3byte_sector_run_storage=rows*3+2*ny,coarse_sample_counts=coarse,axis_runs=[z[0]for z in axis],axis_anchor_positions_by_strategy=[z[1]for z in axis],view_storage=views)
print(json.dumps(dict(source_bounds=[xmin,ymin,xmax,ymax],grid=[nx,ny],full_grid_cells=N,physical_step=S,spawn_world=list(start),source_sector_count=len(W.secs),source_linedef_count=len(W.lines),source_vertex_count=len(W.vertices),source_geometry_lump_bytes={k:len(v)for k,v in W.map.items()},cases=[assess(0,'all_original_doors_closed'),assess((1<<len(W.doors))-1,'all_original_doors_raised_physical_upper_bound')],note='Actual source BSP and one-sided map interior, exact conservative 2u clearance grid. Open doors treated physical upper bound independent of locks/game logic. 8-neighbor connected components. Axis counts are full source-sector contiguous cross-section lanes, source geometry only; memory is optimistic view/index estimate excludes map/gameplay/mapper overhead. No source art or ROM generated.'),indent=2))
