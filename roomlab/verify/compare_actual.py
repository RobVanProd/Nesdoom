"""Actual old full-Hangar and new static room codec at identical living
player position and yaw. Also arbitrary moving room poses, actual
state-selected source view vs exact unsnapped world reference. Native
sprite mask common to all variants, fixed preceding callback offset."""
import argparse,csv,json,collections,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('room_build');p.add_argument('full_layout');p.add_argument('captures');p.add_argument('out');p.add_argument('--stride',type=int,default=5);a=p.parse_args()
B=Path(a.captures);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);G=json.load(open(Path(a.room_build)/'layout.json'));F=json.load(open(a.full_layout));W=Wad(a.wad);L=np.array([.2126,.7152,.0722],np.float32);source=np.load(Path(a.room_build)/'source-views.npy',mmap_mode='r')
versions=['v18','v21','raw','tone','dither'];colors=['raw','tone','dither']
X0,Y0,_,_=G['source_bounds'];step=G['step']
def capture(version,route,s):
 if version in ('v18','v21'):
  d=B/'baselines';name=version+s
 elif version=='raw':d=B;name=route+s
 else:d=B/version;name=route+s
 t=list(csv.DictReader(open(d/(name+'.csv'))));r=np.memmap(d/(name+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048)
 im=np.memmap(d/(name+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3)
 assert len(t)==len(r)==len(im)
 return t,r,im
def world(t,version):
 if version in ('v18','v21'):return F['origin'][0]+int(t['x'])/8,F['origin'][1]-int(t['y'])/8,int(t['yaw'])
 return X0+step*int(t['x']),Y0-step*int(t['y']),int(t['yaw'])
def occ(m):
 o=np.zeros((144,256),bool)
 for y,t,a,x in m[0x200:0x300].reshape(-1,4).astype(int):
  if y>=239:continue
  y0=max(0,y+1-24);y1=min(144,y+9-24)
  if y0<y1:o[y0:y1,x:min(256,x+8)]=True
 return o
def grade(x):return 255*np.power(np.clip(x.astype(np.float32)/255,0,1),.78)
def measure(r,ref,im,mask,sourceblue):
 x=ref.astype(np.float32);y=im.astype(np.float32);l0=x@L;l1=y@L;m=mask
 r['pixels']+=int(m.sum());r['raw_RGB_sq_sum']+=float(((x-y)**2).mean(2)[m].sum())
 t=grade(x);r['graded_RGB_sq_sum']+=float(((t-y)**2).mean(2)[m].sum())
 # Smooth 2x2 perceptual color agreement, independent of dither phase.
 m2=m.reshape(72,2,128,2).all((1,3));a0=x.reshape(72,2,128,2,3).mean((1,3));b0=y.reshape(72,2,128,2,3).mean((1,3))
 r['perceptual_pixels']+=int(m2.sum());r['raw_2x2_RGB_sq_sum']+=float(((a0-b0)**2).mean(2)[m2].sum())
 r['graded_2x2_RGB_sq_sum']+=float(((grade(a0)-b0)**2).mean(2)[m2].sum())
 # Normalized luma feature correspondence independent of brightness.
 u=(l0[m]-l0[m].mean());v=(l1[m]-l1[m].mean())
 r['luma_correlation_sum']+=float((u*v).mean()/max(1,u.std()*v.std()));r['poses']+=1
 # Source edge slopes and actual 2x2 edge direction.
 a1=a0@L;b1=b0@L
 for axis,m0 in [(0,m2[:-1]&m2[1:]),(1,m2[:,:-1]&m2[:,1:])]:
  g0=np.diff(a1,axis=axis)[m0];g1=np.diff(b1,axis=axis)[m0]
  r['gradient_dot']+=float((g0*g1).sum());r['source_gradient_energy']+=float((g0**2).sum());r['actual_gradient_energy']+=float((g1**2).sum())
 blue=(y[:,:,2]>np.maximum(y[:,:,0],y[:,:,1])+12)
 r['source_blue_pixels']+=int((sourceblue&m).sum());r['source_blue_recovered']+=int((sourceblue&m&blue).sum());r['other_source_false_blue']+=int((~sourceblue&m&blue).sum())
out={};land=[]
for route in ('spin','room'):
 vs=versions if route=='spin'else colors;out[route]={};caps={}
 for s,core in [('','nestopia'),('-fce','fceumm')]:
  caps[core]=[capture(v,route,s)for v in vs];out[route][core]={v:collections.Counter()for v in vs}
 N=len(caps['nestopia'][0][0]);ids=list(range(138 if route=='spin'else 121,N-2,a.stride))
 for i in ids:
  t=caps['nestopia'][-1][0][i];x,y,yaw=world(t,vs[-1]);rgb,m,dep=W.view(x,y,yaw,0,width=256,height=144)
  sourceblue=(rgb[:,:,2].astype(int)>np.maximum(rgb[:,:,0],rgb[:,:,1]).astype(int)+6)
  for core,allv in caps.items():
   assert all(world(q[0][i],v)==(x,y,yaw)for q,v in zip(allv,vs)),(route,i,[(v,world(q[0][i],v))for v,q in zip(vs,allv)])
   mask=np.ones((144,256),bool)
   for (_,m0,im)in allv:mask&=~occ(m0[i])
   for v,(tt,m0,im)in zip(vs,allv):measure(out[route][core][v],rgb,im[i+1,24:168],mask,sourceblue)
  # Select distinct source yaw/landmark features by actual source content,
  # not by model improvement. Select fixed cardinal view nearest in spin.
  if route=='spin':
   land.append(dict(i=i,yaw=yaw,x=x,y=y,ref=rgb,ims=[np.asarray(q[2][i+1,24:168]).copy()for q in caps['nestopia']]))
 for core,c in out[route].items():
  for v,r in c.items():
   r['raw_RGB_MSE']=r['raw_RGB_sq_sum']/r['pixels'];r['graded_RGB_MSE']=r['graded_RGB_sq_sum']/r['pixels']
   r['raw_2x2_RGB_MSE']=r['raw_2x2_RGB_sq_sum']/r['perceptual_pixels'];r['graded_2x2_RGB_MSE']=r['graded_2x2_RGB_sq_sum']/r['perceptual_pixels']
   r['luma_correlation']=r['luma_correlation_sum']/r['poses'];r['gradient_direction_corr']=r['gradient_dot']/max(1,math.sqrt(r['source_gradient_energy']*r['actual_gradient_energy']))
 print(route,len(ids),'matched native source pose samples',file=sys.stderr,flush=True) if False else None
# Fixed cardinal headings; source views and real core captures separate.
chosen=[]
for yaw in (192,0,64,128):
 q=min(land,key=lambda z:abs((z['yaw']-yaw+128)%256-128));chosen.append(q)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);width=522*(len(versions)+1);gal=Image.new('RGB',(width,32+324*len(chosen)),'#13171d');d=ImageDraw.Draw(gal)
for k,n in enumerate(['Source WAD projection',*versions]):d.text((k*522+5,5),n,font=font,fill='white')
for j,q in enumerate(chosen):
 for k,v in enumerate([q['ref'],*q['ims']]):gal.paste(Image.fromarray(v).resize((512,288),Image.Resampling.NEAREST),(k*522+4,30+j*324))
 d.text((5,320+j*324),f"Same actual player x{q['x']} y{q['y']} yaw{q['yaw']} at callback{q['i']}",font=font,fill='white')
gal.save(O/'actual-cardinal-comparison.png')
print(json.dumps(dict(metrics=out,matched_spin_locations=[{k:v for k,v in q.items()if k not in ('ref','ims')}for q in chosen],note='Same actual physical source position/yaw across all native ROMs on stationary spin. Source-linedef projection is independent reference, not native or original executable. Arbitrary physical room motion compared among three display encoding variants; excludes common OAM, uses actual previous callback offset. Graded target explicitly gamma0.78; raw target retained.'),indent=2))
