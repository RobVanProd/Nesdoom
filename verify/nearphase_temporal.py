"""Actual native source-motion-compensated temporal consistency.
World points come from independently cast original linedef/depth rays.
Compare motion-warped previous NES pixel to corresponding current actual
NES pixel only when both WAD visibility/depth/texture identities agree,
exclude OAM at both times. No inter-frame interpolation in delivered
video. Pixel comparison itself uses nearest hardware raster sample."""
import argparse,collections,csv,json,math
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('captures');p.add_argument('--versions',nargs='+',default=['v18','v20','phase','invariant']);p.add_argument('--stride',type=int,default=7);a=p.parse_args()
W=Wad(a.wad);G=json.load(open(a.layout));B=Path(a.captures);L=np.array([.2126,.7152,.0722],np.float32);xx,yy=np.meshgrid(np.arange(256)+.5,np.arange(144)+.5)
res={};repro=[]
def occ(r):
 o=np.zeros((144,256),bool)
 for Y,t,attr,X in r[0x200:0x300].reshape(-1,4).astype(int):
  if Y>=239:continue
  y0=max(0,Y+1-24);y1=min(144,Y+9-24)
  if y1>y0:o[y0:y1,X:min(256,X+8)]=True
 return o
def pose(r):
 x=G['origin'][0]+int(r['x'])/8;y=G['origin'][1]-int(r['y'])/8;z=W.heights(W.sector(x,y),int(r['doors']))[0]+40;ang=-int(r['yaw'])*2*math.pi/256
 return (x,y,z,np.cos(ang),np.sin(ang))
for route,start in [('near-wall',1780),('near-blue',840)]:
 t=list(csv.DictReader(open(B/f'{route}-v20.csv')));N=len(t)
 ram=np.memmap(B/f'{route}-oam-ram.bin',np.uint8,mode='r',shape=(N,2048))
 imgs={v:np.memmap(B/f'{route}-{v}.rgb',np.uint8,mode='r',shape=(N-start,240,256,3))for v in a.versions}
 names=['source']+a.versions;res[route]={v:collections.Counter()for v in names}
 # Adjacent actual motion pairs, selected by a fixed stride without
 # inspecting any candidate pixels. Split translate/turn counter.
 pairs=[]
 for j in range(start,N-2,a.stride):
  j2=next((i for i in range(j+1,min(j+4,N-1)) if any(t[i][k]!=t[j][k]for k in ('x','y','yaw'))),None)
  if j2 is None or t[j]['doors']!=t[j2]['doors']:continue
  pairs.append((j,j2))
 cache={}
 def ref(j):
  if j not in cache:
   x,y,z,c,s=pose(t[j]);im,m,d=W.view(x,y,int(t[j]['yaw']),int(t[j]['doors']),width=256,height=144)
   cache[j]=(im,m,d,W.last_wall_textures.copy())
  return cache[j]
 for j,k in pairs:
  p0=pose(t[j]);p1=pose(t[k]);im,m,dep,tex=ref(j);im1,m1,dep1,tex1=ref(k)
  x,y,z,c,s=p0;X,Y,Z,C,S=p1
  U=(xx-128)/192.;V=(72-yy)/192.;DEP=np.where(np.isfinite(dep),dep,0)
  WX=x+DEP*(c+s*U);WY=y+DEP*(s-c*U);WZ=z+DEP*V
  DX=WX-X;DY=WY-Y;d1=DX*C+DY*S;U1=(DX*S-DY*C)/np.maximum(.01,d1);V1=(WZ-Z)/np.maximum(.01,d1)
  nx=np.floor(128+192*U1).astype(int);ny=np.floor(72-192*V1).astype(int)
  inside=(nx>=1)&(nx<255)&(ny>=1)&(ny<143)&(d1>0);nx=np.clip(nx,0,255);ny=np.clip(ny,0,143)
  v=(m==3)&(m1[ny,nx]==3)&(tex==tex1[ny,nx])&inside&(np.abs(dep1[ny,nx]-d1)<np.maximum(2,d1*.018))&~occ(ram[j])&~occ(ram[k])[ny,nx]
  # Remove depth discontinuity and source texture boundary neighbors
  # so pixel warping doesn't compare across unrelated walls.
  v[1:]&=tex[1:]==tex[:-1];v[:,1:]&=tex[:,1:]==tex[:,:-1]
  M=int(v.sum());if0=0
  if M==0:continue
  mode='turn' if t[j]['yaw']!=t[k]['yaw'] else 'translate'
  for name in names:
   if name=='source':A=im;D=im1
   else:A=imgs[name][j+1-start][24:168];D=imgs[name][k+1-start][24:168]
   a0=A.astype(np.float32)@L;b0=D[ny,nx].astype(np.float32)@L
   E=(b0-a0)[v];R=res[route][name];R['pairs']+=1;R['pixels']+=M;R['luma_abs_sum']+=float(np.abs(E).sum());R['luma_mse_sum']+=float((E**2).sum());R[mode+'_pixels']+=M;R[mode+'_luma_abs_sum']+=float(np.abs(E).sum())
  repro.append(dict(route=route,previous_callback=j,current_callback=k,source_common_wall_pixels=M,motion=mode))
  cache.clear()
for route,q in res.items():
 for n,r in q.items():
  r['motion_warp_luma_MAE']=r['luma_abs_sum']/max(1,r['pixels']);r['motion_warp_luma_MSE']=r['luma_mse_sum']/max(1,r['pixels'])
  for m in ('turn','translate'):r[m+'_luma_MAE']=r[m+'_luma_abs_sum']/max(1,r[m+'_pixels'])
print(json.dumps(dict(result=res,pairs=repro,note='Actual previous-to-current motion compensated nearest pixel, source-linedef visibility/texture match and conservative OAM exclusion. Native game state remains exact. Lower is better, but low-contrast flat rendering falsely improves temporal scores, so compare source texture gradients and independent heldout spatial results too.'),indent=2))
