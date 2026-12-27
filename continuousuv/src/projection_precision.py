"""True world-plane U/V/depth projection precision independent of ROM art.
Axis/signed plane intersection, radial quantization, fixed point and span
interpolation tested on sealed original source cells and actual viewport
rays. No image or view atlas. No source color fitting.
"""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('plane');p.add_argument('world');p.add_argument('oracle');p.add_argument('out');a=p.parse_args();P=Path(a.plane);W=Path(a.world);O=Path(a.oracle)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);dd=np.dtype([('line','<u2'),('side','<u2'),('tex','<u2'),('ztop','<i2'),('eye','<i2'),('u','<f4'),('v','<f4'),('depth','<f4'),('part','u1'),('lo','u1'),('hi','u1')])
A=np.fromfile(P/'tasks.bin',dt);held=np.load(P/'held.npy');D=np.memmap(O/'view-lines.bin',dd,mode='r',shape=(len(A),18));M=np.argmin(np.where(D['line']!=65535,abs(np.arange(18)-8.5),100),axis=1);V=D[np.arange(len(A)),M];valid=V['line']!=65535
f=open(P/'source.txt');nt,nl,ns,nsec,nn,nsub,nwall,sky=map(int,f.readline().split());dims=np.array([list(map(int,f.readline().split()))[:2]for _ in range(nt)]);L=np.array([list(map(int,f.readline().split())) for _ in range(nl)]);S=np.array([list(map(int,f.readline().split())) for _ in range(ns)])
li=np.minimum(V['line'],nl-1);si=np.minimum(V['side'],ns-1);tex=np.minimum(V['tex'],nt-1);width=dims[tex,0];lv=L[li,2:4]-L[li,:2];length=np.linalg.norm(lv,axis=1);tan=lv/length[:,None];flip=L[li,5]!=si;tan=np.where(flip[:,None],-tan,tan);anchor=np.where(flip[:,None],L[li,2:4],L[li,:2]);normal=np.stack([-tan[:,1],tan[:,0]],1)
y=-A['yaw'].astype(float)*2*np.pi/256;offset=(A['phase']*8+4.5-128)/192.;theta=y-np.arctan(offset);ray=np.stack([np.cos(y)+np.sin(y)*offset,np.sin(y)-np.cos(y)*offset],1);pos=np.stack([A['x'],A['y']],1).astype(float);normalD=((anchor-pos)*normal).sum(1);tanD=((pos-anchor)*tan).sum(1)+S[si,0]
def div(a,b):
 return np.divide(a,b,out=np.full_like(a,np.inf),where=abs(b)>1e-10)
slope=div((ray*tan).sum(1),(ray*normal).sum(1));exact=tanD+normalD*slope
axis=np.any(lv==0,axis=1);depth=V['depth'];base=held&valid
def metrics(z):
 z=np.asarray(z);return dict(count=len(z),p50=float(np.median(z)) if len(z) else None,p95=float(np.quantile(z,.95))if len(z)else None,max=float(np.max(z))if len(z)else None,mean=float(np.mean(z))if len(z)else None)
def err(P,Q):
 return abs((P-Q+width/2)%width-width/2)
def ray_at(k):
 # Table angles have fractional bits, not stored source view samples.
 ang=np.round(theta*256/(2*np.pi)*k)*(2*np.pi)/(256*k);return np.stack([np.cos(ang),np.sin(ang)],1)
def evaluate(label,s,dp):
 Q=tanD+dp*s
 z=base&axis&np.isfinite(s)&(depth<640)
 q=base&axis&(depth<320)
 res={}
 for k,m in [('axis_to_640',z),('axis_near_mid',q),('all_near_mid',base&(depth<320))]:
  m0=m&np.isfinite(Q)&axis
  e=err(Q,V['u'])[m0];res[k]=dict(available_count=int(m0.sum()),total_count=int(m.sum()),within_2=int((e<=2).sum()),within_4=int((e<=4).sum()),within_8=int((e<=8).sum()),U_error=metrics(e))
 return res
r={'source_coverage':{'held_wall_rays':int(base.sum()),'axis_aligned':int((base&axis).sum()),'axis_near_mid':int((base&axis&(depth<320)).sum()),'near_mid':int((base&(depth<320)).sum()),'axis_modulo_U_exact_error':metrics(err(exact,V['u'])[base&axis]),'normal_distance_near_mid':metrics(abs(normalD)[base&axis&(depth<320)]),'slope_abs_near_mid':metrics(abs(slope)[base&axis&(depth<320)])},'methods':{}}
offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
ia=(A['yaw'].astype(int)+offs[A['phase']])&255;a0=-ia*2*np.pi/256;rv=np.stack([np.cos(a0),np.sin(a0)],1);s0=div((rv*tan).sum(1),(rv*normal).sum(1))
r['methods']['native_radial_angle_exact_product']=evaluate('r',s0,normalD)
for k in (1,2,4,8):
 rv=ray_at(k);s=div((rv*tan).sum(1),(rv*normal).sum(1));r['methods'][f'angular_{k}_fractions_exact_product']=evaluate('r',s,normalD)
 for qbits in (5,6,7,8,10):
  # Signed slope byte q5/6/7 or signed word q8/10. Reject grazing
  # angles rather than pretend clamp produces the correct world U.
  lim=127 if qbits<=7 else 32767
  fixed=np.round(s*(1<<qbits));safe=(abs(fixed)<=lim)&np.isfinite(fixed)
  sq=np.where(safe,fixed/(1<<qbits),np.nan)
  r['methods'][f'angular_{k}_fractions_Q{qbits}']=evaluate('r',sq,normalD)
# Very cheap lookup table alternative: source angle bins and small
# reprojected normal-distance bins, output phase only. Holdout quantifies
# perceptual-coordinate error; not any prerecorded image or art.
for ares in (64,128,256):
 rv=ray_at(ares/256);s=div((rv*tan).sum(1),(rv*normal).sum(1))
 for step in (2,4,8):
  dp=np.round(normalD/step)*step;ok=(abs(dp)<=320)&np.isfinite(s)&(abs(s)<=2)
  sq=np.where(ok,s,np.nan)
  name=f'phase_LUT_{ares}_angles_{step}u_distance'
  r['methods'][name]=evaluate('r',sq,dp)
  r['methods'][name]['table_bytes_for_0_to_320_abs_distance']=int(ares*(320//step+1))
# Error vs true continuous reference at center *unchanged* world rect.
Path(a.out).write_text(json.dumps(r,indent=2));print(json.dumps(r['source_coverage'],indent=2))
for k,m in r['methods'].items():
 z=m['all_near_mid'];print(k,z['available_count'],z['total_count'],z['U_error']['p95'],z['within_2'],flush=True)
