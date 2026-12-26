"""Real source-projected feature progression, independent of native novelty.
Geometry projects source point at exact actual camera depth to next pose.
Require matching source layer/depth and reliable source-only patch match.
Measure local native gradient correlation at those same physical image
coordinates. Unreliable native detections count against the score."""
import argparse,csv,json,math,sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import gaussian_filter
from numpy.lib.stride_tricks import sliding_window_view
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('--workers',type=int,default=7);a=p.parse_args()
B=Path(a.captures);G=json.load(open(Path(a.build)/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];L=np.array([.2126,.7152,.0722],np.float32)
R=5;SEARCH=7
def pose(t):return X0+int(t['x'])*S,Y0-int(t['y'])*S,int(t['yaw'])
def read(d,r,s):
 t=list(csv.DictReader(open(d/(r+s+'.csv'))));A=np.memmap(d/(r+s+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3);return t,A
def old(r,s):
 d=B.resolve().parent/'depthrow-final'/'captures';return d if (d/(r+s+'.rgb')).exists()else B/'v24-controls'
def init():
 global W
 W=Wad(a.wad)
def ref(q):
 x,y,yaw=q;rgb,m,d=W.view(x,y,yaw,0,width=256,height=144);eye=W.heights(W.sector(x,y),0)[0]+40
 return q,(rgb[:,16:240],m[:,16:240],d[:,16:240],eye)
def gradients(A):
 a=gaussian_filter(A.astype(np.float32)@L,1.25);gy,gx=np.gradient(a);return np.stack([gx,gy],axis=-1)
def track(A,B,x,y):
 p=A[y-R:y+R+1,x-R:x+R+1].reshape(-1);p=p-p.mean();n=float(np.linalg.norm(p))
 if n<1:return 0.,0.,0.
 r=R+SEARCH;q=B[y-r:y+r+1,x-r:x+r+1]
 # Shape (15,15,2,11,11), reordered to match xy-gradient flattened pattern.
 q=sliding_window_view(q,(2*R+1,2*R+1),axis=(0,1)).transpose(0,1,3,4,2).reshape((2*SEARCH+1)**2,-1)
 q=q-q.mean(1)[:,None];den=np.linalg.norm(q,axis=1)*n
 score=(q@p)/np.maximum(den,1e-8)
 # Prefer physical zero/smaller shift only for ties.
 xy=np.array([(dx,dy)for dy in range(-SEARCH,SEARCH+1)for dx in range(-SEARCH,SEARCH+1)])
 idx=int(np.argmax(score-1e-6*(xy**2).sum(1)));return float(xy[idx,0]),float(xy[idx,1]),float(score[idx])
def patches(q0,q1,X,Y):
 rgb,m,d,eye=X;rgb1,m1,d1,eye1=Y;A=gradients(rgb);B0=gradients(rgb1);th=-q0[2]*2*math.pi/256;mov=np.subtract(q1[:2],q0[:2]);f=float(mov@np.array([math.cos(th),math.sin(th)]));lat=float(mov@np.array([math.sin(th),-math.cos(th)]))
 out=[];cand=[]
 for y in range(16,144-16,8):
  for x in range(16,224-16,8):
   if 62<y<88 and 99<x<125:continue
   z=d[y,x];den=z-f
   if not np.isfinite(z)or den<=3 or m[y,x]not in (1,2,3):continue
   du=((x+.5-112)*z-192*lat)/den-(x+.5-112);dv=((y+.5-72)*z+192*(eye1-eye))/den-(y+.5-72)
   if not (1.0<=math.hypot(du,dv)<=6.5):continue
   xx=round(x+du);yy=round(y+dv)
   if not(13<=xx<211 and 13<=yy<131)or m1[yy,xx]!=m[y,x]or abs(float(d1[yy,xx])-den)>max(5.,.12*den):continue
   g=A[y-R:y+R+1,x-R:x+R+1].reshape(-1,2);e=float(np.linalg.eigvalsh(g.T@g/len(g))[0])
   if e<2.:continue
   cand.append((e,x,y,du,dv))
 for _,x,y,du,dv in sorted(cand,reverse=True):
  if any(math.hypot(x-q[0],y-q[1])<16 for q in out):continue
  dx,dy,c=track(A,B0,x,y)
  if c>=.45 and math.hypot(dx-du,dy-dv)<=1.75:
   out.append((x,y,du,dv,dx,dy,c))
   if len(out)>=8:break
 return out
routes=['approach','approach-north','approach-east','approach-west','approach-offset','approach-odd','diag-ne','diag-se','diag-nw','diag-sw','diag-offset','approach-oblique']
picks={};keys=set()
for r in routes:
 t,_=read(B/'captures',r,'')
 ii=[i for i in range(3,len(t)-2)if t[i]['mode']=='1'and int(t[i]['pad'])&12 and pose(t[i])[:2]!=pose(t[i-1])[:2]and pose(t[i])[2]==pose(t[i-1])[2]]
 ids=[ii[j]for j in np.linspace(0,len(ii)-1,min(16,len(ii)),dtype=int)]
 picks[r]=ids;keys.update(pose(t[j])for i in ids for j in (i-1,i))
with Pool(a.workers,initializer=init)as pool:refs=dict(pool.imap(ref,sorted(keys),chunksize=3))
out={};sourcepatch={}
for r,ids in picks.items():
 t,_=read(B/'captures',r,'')
 sourcepatch[r]={i:patches(pose(t[i-1]),pose(t[i]),refs[pose(t[i-1])],refs[pose(t[i])])for i in ids}
 for suffix,core in [('','nestopia'),('-fce','fceumm')]:
  T,A0=read(old(r,suffix),r,suffix);U,A1=read(B/'captures',r,suffix);assert all(pose(T[i])==pose(U[i])for i in ids)
  o=out.setdefault(core,{});rows=[[],[]]
  for i,pp in sourcepatch[r].items():
   if not pp:continue
   for k,A in enumerate((A0,A1)):
    a0=gradients(A[i,24:168,16:240]);a1=gradients(A[i+1,24:168,16:240])
    for x,y,du,dv,sx,sy,sc in pp:
     dx,dy,c=track(a0,a1,x,y);e=math.hypot(dx-du,dy-dv);proj=(dx*du+dy*dv)/max(1e-6,math.hypot(du,dv))
     rows[k].append((du,dv,dx,dy,c,e,proj))
  o[r]=[]
  for z in rows:
   if not z:o[r].append(dict(source_qualified_patches=0));continue
   d=np.array(z);good=(d[:,4]>=.35);mag=np.linalg.norm(d[:,:2],axis=1)
   o[r].append(dict(source_qualified_patches=len(d),source_displacement_MAE_px=float(d[:,5].mean()),source_expected_motion_mean_px=float(mag.mean()),native_projection_mean_px=float(d[:,6].mean()),native_confident=int(good.sum()),confident_within2px=int((good&(d[:,5]<=2)).sum()),confident_same_direction=int((good&(d[:,6]>.25)).sum()),native_match_corr_mean=float(d[:,4].mean())))
 print(r,sum(map(len,sourcepatch[r].values())),flush=True,file=sys.stderr)
# Detailed per-route comparisons only. Same selected geometry patches
# for both native variants; source patch validation independent of them.
print(json.dumps(dict(versions=['v24','v25'],scalar_reference_poses=len(keys),results=out,note='Actual source 3-D point displacement from depth and camera translation; source mask/depth consistency and independently correlated source-gradient patch. Real native RGB at known callback lag. Match confidence >=.35, positive projection progress and wrong/missing detections counted. Native art is low resolution and tracking may remain imperfect.'),indent=2))
