"""Actual isolated full stationary turn and fixed-yaw approach/reverse.
Native crop RGB holds count only real moving/turning state, blocked
input excluded. Compare source-derived actual horizontal edge progression
and native temporal source-change agreement, not merely changing pixels."""
import argparse,collections,csv,sys,json,math,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('captures');p.add_argument('--workers',type=int,default=6);a=p.parse_args()
B=Path(a.captures);G=json.load(open(Path(a.build)/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];L=np.array([.2126,.7152,.0722],np.float32);V=['v24','v25']
mask=np.ones((144,224),bool);mask[72:80,108:116]=False;m4=mask.reshape(36,4,56,4).all((1,3))
def read(v,r,s):
 d=B/'captures' if v=='v25' else B.resolve().parents[0]/'depthrow-final'/'captures'
 if not (d/(r+s+'.rgb')).exists():d=B/'v24-controls'
 t=list(csv.DictReader(open(d/(r+s+'.csv'))));im=np.memmap(d/(r+s+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3);ram=np.memmap(d/(r+s+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048)
 assert len(im)==len(t)==len(ram)
 return t,im,ram
def pose(t):return X0+int(t['x'])*S,Y0-int(t['y'])*S,int(t['yaw'])
def init():
 global W
 W=Wad(a.wad)
def ref(q):
 x,y,yaw=q;rgb,m,dep=W.view(x,y,yaw,0,width=256,height=144);return q,(rgb[:,16:240],m[:,16:240])
def low(x,n=4):
 return x.reshape(144//n,n,224//n,n,3).mean((1,3))
def grade(x):return 255*np.power(np.clip(x.astype(np.float32)/255,0,1),.78)
def crop(img):return img[24:168,16:240]
def scenehash(img):return hashlib.sha256(img[mask].tobytes()).digest()
def shift_est(A,B):
 # Genuine horizontal edges of both images, smoothed spatially at
 # 3 pixels to suppress phase-dither flicker. Search physical shifts,
 # not arbitrary temporal alignment. Positive samples old image to
 # the right, as actual clockwise camera turn should.
 A=A.astype(np.float32)@L;B=B.astype(np.float32)@L
 def grad(z):
  z=(z[:,1:-1]+z[:,:-2]+z[:,2:])/3;z=(z[1:-1]+z[:-2]+z[2:])/3
  return np.diff(z,axis=1)
 a=grad(A);b=grad(B);scores=[]
 # Exclude crosshair vertical range, left/right padded regions.
 yy=np.r_[10:56,86:128];b0=b[yy,24:196].reshape(-1);b0=b0-b0.mean()
 for dx in range(-12,13):
  q=a[yy,24+dx:196+dx].reshape(-1);q=q-q.mean();c=float((q*b0).mean()/max(1,q.std()*b0.std()));scores.append((c,dx))
 c,dx=max(scores,key=lambda t:(t[0],-abs(t[1])));return dx,c
def boundary(img,smask):
 # Actual source geometry wall->floor transitions in center bands,
 # find native vertical image gradient near the independent source
 # edge. Report track progress only if source boundary visible.
 edges=[]
 for x in np.r_[65:106,118:159]:
  y=np.flatnonzero((smask[:-1,x]==3)&(smask[1:,x]==1))+1
  y=y[(y>75)&(y<136)]
  if len(y):edges.append((x,int(y[-1])))
 if len(edges)<40:return None
 q=img.astype(np.float32)@L;q=(q[:,1:-1]+q[:,:-2]+q[:,2:])/3
 q=(q[1:-1]+q[:-2]+q[2:])/3;d=np.abs(np.diff(q,axis=0))
 candidates=[]
 for shift in range(-8,9):
  z=[d[y-2+shift,x-1]for x,y in edges if 0<=y-2+shift<d.shape[0]]
  candidates.append((np.mean(z),shift))
 strength,off=max(candidates,key=lambda k:(k[0],-abs(k[1])));return float(np.median([y for x,y in edges])),int(off),float(strength)
def hold_lengths(frames,ids):
 starts=[];holds=[];last=None;run=0;prev_i=None
 # Include baseline state immediately preceding each contiguous motion
 # segment; do not concatenate over real wall/area blocked intervals.
 for i in ids:
  if prev_i is None or i!=prev_i+1:
   if run:holds.append(run)
   last=scenehash(crop(frames[i]));run=1
  z=scenehash(crop(frames[i+1]))
  if z==last:run+=1
  else:
   holds.append(run);run=1;last=z
  prev_i=i
 if run:holds.append(run)
 return holds
out={}
for route in ('approach','approach-north','approach-east','approach-west','approach-offset','approach-odd','diag-ne','diag-se','diag-nw','diag-sw','diag-offset','approach-oblique','fullturn'):
 caps={core:[read(v,route,s)for v in V]for core,s in [('nestopia',''),('fceumm','-fce')]};t=caps['nestopia'][0][0];N=len(t)
 ids=[];blocked=0;forward=[];reverse=[]
 for i in range(2,N-2):
  p0=pose(t[i-1]);p1=pose(t[i]);pad=int(t[i]['pad'])
  if route=='fullturn':
   if pad&1 and p0[:2]==p1[:2]and p0[2]!=p1[2]:ids.append(i)
  else:
   if pad&12 and p0[2]==p1[2]:
    if p0[:2]!=p1[:2]:
     ids.append(i)
     (reverse if pad&4 else forward).append(i)
    else:blocked+=1
 assert len(ids)>0
 keys=sorted(set(pose(t[j])for i in ids for j in (i-1,i)))
 with Pool(a.workers,initializer=init)as pool:refs=dict(pool.imap(ref,keys,chunksize=3))
 out[route]={}
 # Native source actual edge source shift once per physical motion pair.
 source_shift={}
 if route=='fullturn':
  for i in ids:
   a0=refs[pose(t[i-1])][0];a1=refs[pose(t[i])][0];source_shift[i]=shift_est(a0,a1)
 for core,allv in caps.items():
  out[route][core]={}
  for v,(trace,A,ram)in zip(V,allv):
   assert all(pose(trace[i])==pose(t[i])for i in ids), (route,v,'pose mismatch')
   act=np.array([trace[i]['mode']=='1'for i in ids]);assert act.all()
   assert all(trace[i]['nmi']==trace[i]['sim']==trace[i]['pub']and trace[i]['late']=='0'for i in ids)
   hashes=[scenehash(crop(A[i]))!=scenehash(crop(A[i+1]))for i in ids];holds=hold_lengths(A,ids)
   r=dict(actual_motion_ticks=len(ids),native_distinct_rgb_ticks=int(sum(hashes)),native_distinct_fraction=float(np.mean(hashes)),held_image_run_count=len(holds),held_image_ticks_p95=float(np.percentile(holds,95)),held_image_ticks_max=max(holds),held_image_ms_p95=float(np.percentile(holds,95)*1000/60.098814),held_image_ms_max=float(max(holds)*1000/60.098814),excluded_blocked_input_ticks=blocked)
   if route!='fullturn':
    r['forward_motion_ticks']=len(forward);r['reverse_motion_ticks']=len(reverse)
    r['forward_distinct_rgb_ticks']=int(sum(scenehash(crop(A[i]))!=scenehash(crop(A[i+1]))for i in forward))
    r['reverse_distinct_rgb_ticks']=int(sum(scenehash(crop(A[i]))!=scenehash(crop(A[i+1]))for i in reverse))
   delta_dot=sourceE=actualE=err=0.;n=0;shifts=[];tracks=[]
   for i in ids:
    s0,m0=refs[pose(t[i-1])];s1,m1=refs[pose(t[i])];a0=crop(A[i]);a1=crop(A[i+1])
    U=(low(grade(s1))@L-low(grade(s0))@L)[m4];D=(low(a1.astype(np.float32))@L-low(a0.astype(np.float32))@L)[m4]
    delta_dot+=float(U@D);sourceE+=float(U@U);actualE+=float(D@D);err+=float(np.abs(U-D).sum());n+=len(U)
    if route=='fullturn':
     dx,c=shift_est(a0,a1);target,sc=source_shift[i];shifts.append((target,dx,c,sc))
    else:
     b0=boundary(a0,m0);b1=boundary(a1,m1)
     if b0 and b1 and abs(b1[0]-b0[0])>=.25:
      sd=b1[0]-b0[0];nd=(b1[0]+b1[1])-(b0[0]+b0[1]);tracks.append((sd,nd,abs(b1[1]),b1[2]))
   r['source_temporal_delta_MAE']=err/n;
   # Absolute graded source frame comparison, measured actual real native raster.
   errs=[];sr=[]
   for i in ids:
    src=low(grade(refs[pose(t[i])][0]));dst=low(crop(A[i+1]).astype(np.float32))
    errs.append(float(((src-dst)**2)[m4].mean()))
   r['mean_graded_4x4_RGB_MSE']=float(np.mean(errs))
   r['exact_native_depth_anchor_motion_ticks']=int(sum(ram[i,0x9c]==1 and ram[i,0x9d]==int(trace[i]['x']) and ram[i,0x9e]==int(trace[i]['y']) for i in ids)) if v=='v25'else 0
   r['source_temporal_delta_corr']=delta_dot/max(1,math.sqrt(sourceE*actualE))
   if shifts:
    z=np.asarray(shifts);r['actual_horizontal_edge_shift_median_pixels']=float(np.median(z[:,1]));r['source_horizontal_edge_shift_median_pixels']=float(np.median(z[:,0]));r['horizontal_shift_abs_error']=float(np.abs(z[:,0]-z[:,1]).mean());r['reliable_correct_shift_within_2px']=int(((np.abs(z[:,0]-z[:,1])<=2)&(z[:,2]>=.40)).sum());r['horizontal_edge_shift_correlation_median']=float(np.median(z[:,2]))
   if tracks:
    z=np.array(tracks);r['source_boundary_track_samples']=len(z);r['boundary_displacement_abs_error_pixels']=float(np.abs(z[:,0]-z[:,1]).mean());r['boundary_visible_offset_MAE_pixels']=float(z[:,2].mean());r['boundary_progress_same_direction']=int(((z[:,0]*z[:,1])>0).sum())
   out[route][core][v]=r
 print(route,flush=True,file=sys.stderr)
print(json.dumps(dict(metrics=out,note='Actual isolated full 256 held yaw ticks at same native physical spawn; fixed-yaw approach/reverse only physically moving ticks, exclude blocked input. Cropped224×144 actual framebuffer, exclude common crosshair; fixed actual preceding callback. Hold runs include pre-motion state, split at blocked/idle intervals. Native and source edge motion estimated by horizontal spatial-gradient correlation, confidence>=0.40; forward source wall/floor transition tracked through native vertical gradients near source edge only when visible. True source temporal delta vs actual 4×4 lowpass luma, no screenshot postprocess used in delivered video.'),indent=2))
