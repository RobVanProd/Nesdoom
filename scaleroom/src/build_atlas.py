"""Expanded connected source atlas with compact geometric cross-section
run records. Keep all prior spatial medoid coordinates (translated
grid origin), regular denser old footprint and sparse new corridor.
All eight movement axes retain exact source longitudinal depth."""
import argparse,collections,json,sys,math
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from fast_source import FastWad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('previous');p.add_argument('out');p.add_argument('--workers',type=int,default=7);a=p.parse_args();B=Path(a.previous);O=Path(a.out)
Geo=json.load(open(O/'geometry.json'));M=np.load(O/'legal.npy');sec=np.load(O/'sector.npy');H,W=M.shape;X0,Y0,_,_=Geo['source_bounds'];S=Geo['step'];spx,spy=Geo['spawn_index'];V=np.array([(int(x),int(y),int(sec[y,x]))for y,x in np.argwhere(M)])
G0=json.load(open(B/'atlas-map.json'));L0=json.load(open(B/'layout.json'));yshift=(Y0-L0['source_bounds'][1])//S
P=[(x,y+yshift,k)for x,y,k in G0['medoids']]
def lt(k,x,y):return [(x,y),(x+y,y-x+W-1),(y,W-1-x),(y-x+W-1,W+H-2-x-y)][k]
oldsp=[4,6,4,6];newsp=[12,14,12,14];axpos=[];axmap=[];records=[];cover=[]
for j in range(4):
 groups=collections.defaultdict(list);nat=lt(j,spx,spy)[1];stride=1 if j%2==0 else 2
 for x,y,k in V:
  l,t=lt(j,int(x),int(y));groups[l,int(k),int(y)>=yshift].append((t,int(x),int(y)))
 pts=[];mm=np.full((H,W),65535,np.uint16);runs=[[]for _ in range(256)];errs=[[],[]]
 for (l,k,prior),rr in sorted(groups.items()):
  rr=sorted(rr);ts=np.array([z[0]for z in rr]);cuts=np.where(np.diff(ts)!=stride)[0]+1;step=(oldsp if prior else newsp)[j];nn=step*stride
  for run in np.split(np.array(rr),cuts):
   first=int(run[0,0]);phase=nat+(first-nat)%stride
   chosen=[q for q in run if (int(q[0])-phase)%nn==0]
   if not chosen:chosen=[run[len(run)//2]]
   rank=len(pts);pts.extend((int(q[1]),int(q[2]),k)for q in chosen)
   r=dict(min=int(run[0,0]),max=int(run[-1,0]),first=int(chosen[0][0]),last=len(chosen)-1,step=nn,rank=rank,source_sector=k,old_region=prior)
   runs[l].append(r)
   for t,x,y in run:
    ix=min(range(len(chosen)),key=lambda i:(abs(int(chosen[i][0]-t)),int(chosen[i][0])))
    q=chosen[ix];mm[y,x]=rank+ix;errs[int(prior)].append(math.hypot(int(x-q[1]),int(y-q[2]))*S)
    assert ix==max(0,min(len(chosen)-1,(int(t)-r['first']+(nn-1)//2)//nn)),(j,l,t,ix,r)
 for rr in runs:rr.sort(key=lambda r:r['min']);assert all(a['max']<b['min']for a,b in zip(rr,rr[1:]))
 assert np.all(mm[M]<65535)and len(set(pts))==len(pts)
 axpos.append(pts);axmap.append(mm);records.append(runs)
 cover.append(dict(axis=j,anchors=len(pts),runs=sum(map(len,runs)),mean_lateral_old=float(np.mean(errs[1])),mean_lateral_new=float(np.mean(errs[0])),max_lateral_old=float(max(errs[1])),max_lateral_new=float(max(errs[0])),exact_longitudinal=True))
nonkeys=[i for i in range(40)if i%5];target=(8192-2*sum(map(len,axpos)))//32;assert target>=len(P)
same=V[:,2,None]==V[:,2][None,:];dist=((V[:,None,:2]-V[None,:,:2])**2).sum(2);dist=np.where(same,dist,100000);vi={tuple(x):i for i,x in enumerate(V)};selected=[vi[q]for q in P];best=dist[:,selected].min(1)
while len(selected)<target:
 gain=np.maximum(best[:,None]-dist,0).sum(0);gain[selected]=-1;i=int(gain.argmax());selected.append(i);best=np.minimum(best,dist[:,i])
Pnew=[tuple(map(int,V[i]))for i in selected];closest=np.argmin(dist[:,selected],axis=1);mm=np.full((H,W),255,np.uint8)
for (x,y,k),i in zip(V,closest):mm[y,x]=i
states=[(x,y,k,key)for x,y,k in Pnew for key in nonkeys];bc=len(states);offset=[]
for j,pts in enumerate(axpos):
 for ori in (j,j+4):
  offset.append((ori,len(states),len(pts)));states.extend((x,y,k,ori*5)for x,y,k in pts)
offset=sorted(offset);N=len(states);assert N<=8192
meta=dict(state_count=N,base_state_count=bc,base_medoid_count=len(Pnew),medoids=[list(q)for q in Pnew],nonaxis_keys=nonkeys,axis_offsets=[list(q)for q in offset],axis_positions=[[list(q)for q in x]for x in axpos],axis_runs=records,states=[list(q)for q in states],coverage=cover,legal_count=len(V),old_region_cells=int((V[:,1]>=yshift).sum()),mean_camera_error_old_region=float(np.sqrt(best[V[:,1]>=yshift]).mean()*S),mean_camera_error_new_region=float(np.sqrt(best[V[:,1]<yshift]).mean()*S),max_camera_error=float(np.sqrt(best).max()*S),all_old_medoids_preserved=True)
(O/'atlas-map.json').write_text(json.dumps(meta,indent=2));np.save(O/'axis-map.npy',np.stack(axmap));np.save(O/'medoid-map.npy',mm)
layout=dict(source_bounds=Geo['source_bounds'],grid=Geo['grid'],step=S,spawn_index=Geo['spawn_index'],positions=[[X0+x*S,Y0-y*S]for x,y,k in Pnew],position_sectors=[k for x,y,k in Pnew],headings=40,view_count=N,reachable_physical_cells=len(V))
(O/'layout.json').write_text(json.dumps(layout,indent=2))
old={(x,y+yshift,key):i for i,(x,y,k,key)in enumerate(G0['states'])};oldv=np.load(B/'source-views.npy',mmap_mode='r');oldd=np.load(B/'source-depth.npy');olda=np.load(B/'direct-attrs.npy')
def init():
 global ref
 ref=FastWad(a.wad)
def source(q):
 i,x,y,k,key=q;pix,m,d=ref.view_fast(X0+x*S,Y0-y*S,key*256/40,0);z=d[:,16:240][m[:,16:240]==3];ds=np.percentile(z,[25,50,75]).tolist()if len(z)else [0.,0.,0.];return i,pix,[*ds,float((m[:,16:240]==3).mean())]
if __name__=='__main__':
 pix=np.lib.format.open_memmap(O/'source-views.npy',mode='w+',dtype=np.uint8,shape=(N,144,256,3));depth=np.empty((N,4),np.float32);attrs=np.zeros((N,576),np.uint8);fresh=[]
 for i,(x,y,k,key)in enumerate(states):
  q=old.get((x,y,key))
  if q is None:fresh.append((i,x,y,k,key));continue
  pix[i]=oldv[q];depth[i]=oldd[q];attrs[i]=olda[q]
 with Pool(a.workers,initializer=init)as pool:
  for j,(i,r,d)in enumerate(pool.imap_unordered(source,fresh,chunksize=8),1):
   pix[i]=r;depth[i]=d
   if j%250==0:print(j,'/',len(fresh),'new source views',file=sys.stderr,flush=True)
 pix.flush();np.save(O/'source-depth.npy',depth);np.save(O/'direct-attrs.npy',attrs);np.save(O/'fresh-ids.npy',np.array([q[0]for q in fresh],np.int32))
 gain=np.where((depth[:,1]>=80)&(depth[:,0]>0)&(depth[:,2]<=1.8*depth[:,0])&(depth[:,3]>=.35),np.round(384/np.maximum(1,depth[:,1])),0).clip(0,5).astype(np.uint8);np.save(O/'gain.npy',gain)
 print(json.dumps({k:v for k,v in meta.items()if k not in ('medoids','axis_positions','axis_runs','states')}|dict(new_source_views=len(fresh),reused_old_source_views=N-len(fresh)),indent=2))
