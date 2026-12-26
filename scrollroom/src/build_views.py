"""Independent bounded source-world room camera atlas. Uses supplied WAD
visual/geometry only, all original source-linedef collisions conservative.
This is a static viewpoint codec control, not a full Doom executable."""
import argparse,sys,math,json,struct,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from collections import deque
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('out');p.add_argument('--workers',type=int,default=7);p.add_argument('--positions',type=int,default=36);p.add_argument('--yaws',type=int,default=40);a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
W=Wad(a.wad)
# Small E1M1 original spawn-room + south alcove neighborhood.
X0,Y0,DX,DY,STEP=1000,-3584,112,96,2;NX,NY=DX//STEP,DY//STEP
start=next(q[:2]for q in struct.iter_unpack('<hhhhh',W.map['THINGS'])if q[3]==1)
A=[];B=[];outer=[]
for a0,b,flags,sp,tag,s1,s2 in W.lines:
 if s2==65535 or flags&1:A.append(W.vertices[a0]);B.append(W.vertices[b])
 if s2==65535:outer.append((W.vertices[a0],W.vertices[b]))
A=np.array(A,float);B=np.array(B,float);D=B-A;den=np.maximum(1,(D*D).sum(1))
def isinside(x,y):
 hit=False
 for (ax,ay),(bx,by) in outer:
  if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:hit=not hit
 return hit
def legal(x,y):
 pos=np.array([x,y]);t=np.clip(((pos-A)*D).sum(1)/den,0,1);d=np.linalg.norm(pos-(A+t[:,None]*D),axis=1).min()
 # 14.5 endpoint clearance ensures any diagonal 2u step retains
 # >=13.086u exact source-wall clearance along entire segment.
 return d>=14.5 and isinside(x,y) and W.sector(x,y) in (38,40)
X,Y=np.meshgrid(X0+np.arange(NX)*STEP,Y0-np.arange(NY)*STEP)
valid=np.array([[legal(x,y)for x,y in zip(xs,ys)]for xs,ys in zip(X,Y)]);spawn=((start[0]-X0)//STEP,(Y0-start[1])//STEP);assert valid[spawn[1],spawn[0]]
reach=np.zeros(valid.shape,bool);reach[spawn[1],spawn[0]]=True;q=deque([spawn])
while q:
 x,y=q.popleft()
 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
  xx,yy=x+dx,y+dy
  if 0<=xx<NX and 0<=yy<NY and valid[yy,xx]and not reach[yy,xx]:reach[yy,xx]=True;q.append((xx,yy))
pts=np.column_stack([X[reach],Y[reach]]);sec=np.array([W.sector(int(x),int(y))for x,y in pts])
# Start at authentic original player start. Farthest-point medoids in
# actual valid same-region source geometry, with sector support required.
cs=[int(np.argmin(np.linalg.norm(pts-np.array(start),axis=1)))]
dist=np.full(len(pts),np.inf)
for _ in range(a.positions-1):
 j=cs[-1];d=np.linalg.norm(pts-pts[j],axis=1);d[sec!=sec[j]]+=1e5
 dist=np.minimum(d,dist);cs.append(int(np.argmax(dist)))
centers=pts[cs];csec=sec[cs]
d=np.linalg.norm(pts[:,None,:]-centers[None,:,:],axis=2);d[sec[:,None]!=csec[None,:]]=1e6
ids=np.argmin(d,axis=1);err=d[np.arange(len(ids)),ids];assert err.max()<100
m=np.full(valid.shape,255,np.uint8);m[reach]=ids;m.tofile(O/'pose-map.bin')
nyaw=a.yaws;assert len(cs)*nyaw<=126*14
meta=dict(source_bounds=[X0,Y0,DX,DY],step=STEP,grid=[NX,NY],spawn_index=list(spawn),spawn_world=list(start),positions=centers.tolist(),position_sectors=csec.tolist(),headings=nyaw,view_count=len(cs)*nyaw,reachable_physical_cells=int(reach.sum()),valid_source_grid_cells=int(valid.sum()),camera_center_error_max=float(err.max()),camera_center_error_median=float(np.median(err)),camera_center_error_p95=float(np.percentile(err,95)),yaw_quantization_max_degrees=180/nyaw,note='Physical movement allowed only connected legal 2-unit positions with source wall clearance; camera snapped to nearest legal same-sector sample. Exterior bounds are a disclosed research limit. Original doors remain closed; no combat or dynamic full map.')
(O/'layout.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta),file=sys.stderr,flush=True)
# One whole view per legal representative and sampled yaw, not a sequence
# of recorded camera trajectories. Full independent source perspective.
tasks=[(int(x),int(y),j*256/nyaw)for x,y in centers for j in range(nyaw)]
def init():
 global W
 W=Wad(a.wad)
def one(t):
 x,y,yaw=t
 pix,mask,dep=W.view(x,y,yaw,0,width=256,height=144)
 crop=(mask==3)[:,16:240];d=dep[:,16:240][crop]
 q=np.percentile(d,[25,50,75]).tolist() if len(d) else [0.,0.,0.]
 return pix,[*q,float(crop.mean())]
if __name__=='__main__':
 out=np.empty((len(tasks),144,256,3),np.uint8);depthstats=np.empty((len(tasks),4),np.float32)
 with Pool(a.workers,initializer=init)as pool:
  for i,z in enumerate(pool.imap(one,tasks,chunksize=4)):
   out[i],depthstats[i]=z
   if (i+1)%100==0:print(i+1,'/',len(tasks),'source views',file=sys.stderr,flush=True)
 np.save(O/'source-views.npy',out);np.save(O/'source-depth-stats.npy',depthstats)
 print(json.dumps(meta,indent=2))
