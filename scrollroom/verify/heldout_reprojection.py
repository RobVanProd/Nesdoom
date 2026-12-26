"""Independent source-world held-out interpolation audit before any native
art. True source camera versus nearest real sampled source view, correctly
signed angular pan, wrong-sign pan, optional bounded lateral correction.
No sample chosen from recorded controller route."""
import argparse,sys,json,math,hashlib,collections
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('--workers',type=int,default=7);p.add_argument('--samples',type=int,default=400);a=p.parse_args();B=Path(a.build);G=json.load(open(B/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];P=np.array(G['positions']);m=np.fromfile(B/'pose-map.bin',np.uint8).reshape(G['grid'][1],G['grid'][0]);D=np.load(B/'source-depth-stats.npy');views=G['view_count'];H=G['headings'];L=np.array([.2126,.7152,.0722],np.float32)
gain=np.where((D[:,1]>=80)&(D[:,0]>0)&(D[:,2]<=1.8*D[:,0])&(D[:,3]>=.35),np.round(384/np.maximum(1,D[:,1])),0).clip(0,5).astype(np.uint8)
def key(yaw):return round(yaw*H/256)%H
def pan(yaw,k):return round(192*math.tan(((yaw-k*256/H+128)%256-128)*2*math.pi/256))
def correction(x,y,yaw,p,k):
 dx=x-(P[p,0]-X0)//S;dy=y-(Y0-P[p,1])//S;z=round(yaw/32)*2*math.pi/8;mx,my=round(math.cos(z)),round(math.sin(z));lat=-dx*my+dy*mx
 sign=-1 if lat<0 else 1;lat=abs(lat)
 if mx and my:lat-=lat//4
 return sign*lat*int(gain[p*H+k])
rng=np.random.default_rng(74219);tasks=[]
# A: exact camera-center, intermediate yaw not in stored atlas.
for i in range(160):
 p=int(rng.integers(len(P)));x=(P[p,0]-X0)//S;y=(Y0-P[p,1])//S
 yaw=int(rng.integers(256))
 if not pan(yaw,key(yaw)):yaw=(yaw+2)%256
 tasks.append(('yaw',int(x),int(y),yaw,p))
# B/C: physically off-center legal moves, stratified source gain guard,
# independent whole-grid/random yaw. Neither is selected for image win.
legal=np.argwhere(m<255);enabled=disabled=0
while enabled<a.samples//2 or disabled<a.samples//2:
 y,x=map(int,legal[int(rng.integers(len(legal)))]);p=int(m[y,x]);yaw=int(rng.integers(256));k=key(yaw)
 if (X0+x*S,Y0-y*S)==tuple(P[p]):continue
 on=bool(gain[p*H+k])
 if on and enabled<a.samples//2:enabled+=1;tasks.append(('lateral-enabled',x,y,yaw,p))
 elif not on and disabled<a.samples//2:disabled+=1;tasks.append(('lateral-disabled',x,y,yaw,p))
def init():
 global W,source
 W=Wad(a.wad);source=np.load(B/'source-views.npy',mmap_mode='r')
def metrics(A,B):
 A=A.astype(np.float32);B=B.astype(np.float32);u=A@L;v=B@L;z=(u-u.mean())*(v-v.mean())
 return [float(((A-B)**2).mean()),float(z.mean()/max(1,u.std()*v.std())),float((((np.diff(u,axis=0)-np.diff(v,axis=0))**2).mean()+((np.diff(u,axis=1)-np.diff(v,axis=1))**2).mean())*.5)]
def one(q):
 kind,x,y,yaw,p=q;k=key(yaw);s=pan(yaw,k);lat=correction(x,y,yaw,p,k);combined=max(-15,min(15,s+lat))
 im,m0,dep=W.view(X0+S*x,Y0-S*y,yaw,0,width=256,height=144);A=im[:,16:240];V=source[p*H+k]
 # Reference key pose geometry separately to detect projected wall/floor
 # category swapping before visual compression.
 _,mask,dep0=W.view(int(P[p,0]),int(P[p,1]),k*256/H,0,width=256,height=144)
 d={}
 for name,dx in [('snap',0),('yaw',s),('wrong_sign',-s),('lateral',combined)]:
  mm=metrics(A,V[:,16+dx:240+dx]);mm.append(float((m0[:,16:240]!=mask[:,16+dx:240+dx]).mean()));d[name]=mm
 return kind,d,s,combined
res={};counts=collections.Counter()
with Pool(a.workers,initializer=init)as pool:
 for q,d,s,c in pool.imap(one,tasks,chunksize=4):
  counts[q]+=1;counts[q+'_lat_changes']+=int(s!=c)
  for k,v in d.items():
   z=res.setdefault(q,{}).setdefault(k,np.zeros(4,np.float64));z+=v
for q,m in res.items():
 for k,v in m.items():m[k]=dict(zip(('raw_RGB_MSE','luma_corr','gradient_MSE','geometry_category_mismatch_fraction'),(v/counts[q]).tolist()))
print(json.dumps(dict(samples=dict(counts),results=res,note='Independent actual full source-linedef projections (not native output). Source true intermediate yaw/current legal off-center physical pose compared against sampled source key plus native geometric pan. Wrong sign control. Lateral enabled/disabled balanced intentionally and not weighted to whole room prevalence.'),indent=2))
