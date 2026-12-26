"""Independent expanded connected E1M1 corridor geometry, no game input.
Preserve the previous complete bounded room footprint, add northern
connector to actual open sector37 (8u lower floor), fixed 2u lattice."""
import argparse,json,sys,math,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('previous');p.add_argument('out');a=p.parse_args();B=Path(a.previous);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
W=Wad(a.wad);X0,Y0,NX,NY,S=1000,-3360,56,160,2;spawn=(28,128)
A=[];B0=[];outer=[]
for aa,bb,flags,sp,tag,s1,s2 in W.lines:
 solid=(s2==65535 or flags&1)
 if s2!=65535:
  k=W.sides[s1][-1];j=W.sides[s2][-1];f0,c0=W.heights(k,0);f1,c1=W.heights(j,0)
  if abs(f0-f1)>24 or min(c0,c1)-max(f0,f1)<56:solid=True
 if solid:A.append(W.vertices[aa]);B0.append(W.vertices[bb])
 if s2==65535:outer.append((W.vertices[aa],W.vertices[bb]))
A=np.array(A,float);B0=np.array(B0,float);D=B0-A;den=np.maximum(1,(D*D).sum(1))
def inside(x,y):
 hit=False
 for (ax,ay),(bx,by)in outer:
  if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:hit=not hit
 return hit
valid=np.zeros((NY,NX),bool);sec=np.full((NY,NX),-1,np.int16)
for y in range(NY):
 for x in range(NX):
  # Explicit added narrow corridor north of old laboratory. Preserve
  # every old full-width physical cell and source walls.
  if y<112 and not (14<=x<42):continue
  u,v=X0+S*x,Y0-S*y;pos=np.array([u,v]);t=np.clip(((pos-A)*D).sum(1)/den,0,1);d=np.linalg.norm(pos-(A+t[:,None]*D),axis=1).min()
  k=W.sector(u,v)
  if d>=14.5 and inside(u,v) and k in (37,38,40):valid[y,x]=True;sec[y,x]=k
reach=np.zeros_like(valid);reach[spawn[1],spawn[0]]=True;q=collections.deque([spawn])
assert valid[spawn[1],spawn[0]]
while q:
 x,y=q.popleft()
 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
  xx,yy=x+dx,y+dy
  if 0<=xx<NX and 0<=yy<NY and valid[yy,xx]and not reach[yy,xx]:reach[yy,xx]=True;q.append((xx,yy))
sec[~reach]=-1;old=np.fromfile(B/'pose-map.bin',np.uint8).reshape(48,56)<255
assert np.array_equal(old,reach[112:160]),(old.sum(),reach[112:].sum())
np.save(O/'legal.npy',reach);np.save(O/'sector.npy',sec)
V=np.array([(int(x),int(y),int(sec[y,x]))for y,x in np.argwhere(reach)])
def lt(axis,x,y):
 if axis==0:return x,y
 if axis==1:return x+y,y-x+NX-1
 if axis==2:return y,NX-1-x
 return y-x+NX-1,NX+NY-2-x-y
def groups(axis):
 by=collections.defaultdict(list);stride=1 if axis%2==0 else 2
 for x,y,k in V:
  l,t=lt(axis,int(x),int(y));by[(l,int(k))].append((t,int(x),int(y)))
 out=[]
 for (l,k),rr in sorted(by.items()):
  rr=sorted(rr);split=np.where(np.diff([q[0]for q in rr])!=stride)[0]+1
  for run in np.split(np.array(rr),split):out.append((l,k,run))
 return out
def panel(sp):
 n=[];errs=[];ng=[]
 for axis in range(4):
  gs=groups(axis);stride=1 if axis%2==0 else 2;nat=lt(axis,*spawn)[1];e=[];count=0
  for l,k,run in gs:
   first=int(run[0,0]);phase=nat+(first-nat)%stride;z=[q for q in run if (int(q[0])-phase)%(stride*sp[axis])==0]
   if not z:z=[run[len(run)//2]]
   count+=len(z)
   for tt,x,y in run:
    a0=min(z,key=lambda u:(abs(int(u[0])-int(tt)),int(u[0])));e.append(math.hypot(int(x-a0[1]),int(y-a0[2]))*S)
  n.append(count);errs.append(dict(mean=float(np.mean(e)),max=float(max(e))));ng.append(len(gs))
 return dict(spacing=sp,axis_positions=n,total_axis_states=2*sum(n),ordinary_medoids_remaining=(6144-2*sum(n))//32,axis_lateral_error=errs,run_count=ng,compact_map_bytes=[512+6*k+(NX+NY)*1+4*c for k,c in zip(ng,n)])
r=dict(source_bounds=[X0,Y0,NX*S,NY*S],step=S,grid=[NX,NY],spawn_index=list(spawn),legal_count=len(V),old_legal_count=int(old.sum()),ratio=len(V)/old.sum(),old_footprint_identical=True,sector_counts={str(k):int(sum(V[:,2]==k))for k in np.unique(V[:,2])},pad_geometry_panels=[panel(x)for x in ([3,4,3,4],[5,6,5,6],[6,8,6,8],[8,9,8,9],[8,10,8,10],[10,12,10,12],[12,14,12,14])],note='Same complete old room grid plus narrow connected north corridor ending inside original source sector37 via open portal. Exact source linedef and vertical passability clearance. Source data map only, not runtime proof.')
(O/'geometry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
