"""Audit actual source-world near-wall visibility and RGB at unsnapped
native poses. Variant coverage is measured from actual V21 RAM read-only
IDs, not offline claims. Same pad input across real NES core frames;
exclude sprite overlay and actual pure wall masks. Gallery poses selected
on source content and maximum number of *native variant strips*, not
color error. Native current frame i+1 corresponds state callback i."""
import argparse,collections,csv,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('captures');p.add_argument('base_ram');p.add_argument('variant_ram');p.add_argument('out');p.add_argument('--versions',nargs='+',default=['v18','v20','v21','local']);p.add_argument('--stride',type=int,default=9);p.add_argument('--ram-suffix',default='');a=p.parse_args()
B=Path(a.captures);G=json.load(open(a.layout));W=Wad(a.wad);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);L=np.array([.2126,.7152,.0722],np.float32)
stats={v:collections.Counter()for v in a.versions};best=[];count=0
def cover(r):
 occ=np.zeros((144,256),bool)
 for yy,t,attr,x in r[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:occ[lo:hi,x:min(256,x+8)]=True
 return occ
for route,full,start in [('near-wall','tour',1780),('near-blue','ammo-miss',840)]:
 T=list(csv.DictReader(open(B/f'{route}-v20.csv')));N=len(T);n=N-start
 A={v:np.memmap(B/f'{route}-{v}.rgb',np.uint8,mode='r',shape=(n,240,256,3))for v in a.versions}
 r0=np.memmap(Path(a.base_ram)/(full+a.ram_suffix+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048);r1=np.memmap(Path(a.variant_ram)/(full+a.ram_suffix+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048)
 for i in range(start,N-1,a.stride):
  if T[i]['mode']!='1':continue
  t=T[i];x=G['origin'][0]+int(t['x'])/8;y=G['origin'][1]-int(t['y'])/8;ref,m,dep=W.view(x,y,int(t['yaw']),int(t['doors']),width=256,height=144)
  ids=r1[i,0x540:0x560].astype(int)+256*r1[i,0x580:0x5a0].astype(int);var=ids>=6144
  M=(m==3)&~cover(r0[i]);M[-24:]=False
  pm=np.repeat(var,8)[None,:]&M
  # Restrict to complete original wall tiles, preserving no mixed floor.
  pure=(M.reshape(18,8,32,8).sum((1,3))>=60).repeat(8,0).repeat(8,1);M&=pure;pm&=pure
  rg=ref.astype(np.float32);l0=rg@L;tex=W.last_wall_textures.copy();count+=1
  for v,z in A.items():
   img=z[i+1-start][24:168].astype(np.float32);l1=img@L;d=((img-rg)**2).mean(2);r=stats[v]
   for name,mask in [('all',M),('variant',pm)]:
    r[name+'_pixels']+=int(mask.sum());r[name+'_rgb_sq_sum']+=float(d[mask].sum())
    gd=np.diff(l0,axis=1)-np.diff(l1,axis=1);gv=np.diff(l0,axis=0)-np.diff(l1,axis=0)
    ok=mask[:,:-1]&mask[:,1:]&(tex[:,:-1]==tex[:,1:]);ov=mask[:-1]&mask[1:]&(tex[:-1]==tex[1:])
    r[name+'_gradient_sq_sum']+=float((gd[ok]**2).sum()+(gv[ov]**2).sum());r[name+'_gradient_edges']+=int(ok.sum()+ov.sum())
    border=(np.arange(255)+1)%8==0;z0=ok&border[None,:]
    r[name+'_seam_sq_sum']+=float((gd[z0]**2).sum());r[name+'_seams']+=int(z0.sum())
  score=int(pm.sum());q=dict(route=route,frame=i,score=score,ref=ref,im={v:np.asarray(z[i+1-start][24:168]).copy()for v,z in A.items()})
  best.append(q)
for k,r in stats.items():
 for s in ('all','variant'):
  r[s+'_RGB_MSE']=r[s+'_rgb_sq_sum']/max(1,r[s+'_pixels'])
  r[s+'_gradient_MSE']=r[s+'_gradient_sq_sum']/max(1,r[s+'_gradient_edges'])
  r[s+'_seam_MSE']=r[s+'_seam_sq_sum']/max(1,r[s+'_seams'])
multi=[]
for route in ('near-wall','near-blue'):
 z=sorted([x for x in best if x['route']==route],key=lambda x:-x['score'])
 for q in z:
  if q['score'] and all(q['route']!=k['route']or abs(q['frame']-k['frame'])>=60 for k in multi):multi.append(q)
  if sum(k['route']==route for k in multi)>=2:break
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
S=520;gallery=Image.new('RGB',(S*(1+len(a.versions)),36+326*len(multi)),'#13171d');dr=ImageDraw.Draw(gallery)
for k,v in enumerate(['Source reference, not NES',*a.versions]):dr.text((S*k+5,7),v,font=font,fill='white')
for j,q in enumerate(multi):
 for k,z in enumerate([q['ref'],*[q['im'][v]for v in a.versions]]):gallery.paste(Image.fromarray(z).resize((512,288),Image.Resampling.NEAREST),(k*S+4,30+j*326))
 dr.text((5,321+j*326),f"{q['route']} actual native callback {q['frame']} • {q['score']} unobscured source wall pixels in native variant columns",font=font,fill='white')
gallery.save(O/'native-source-near-wall.png')
print(json.dumps(dict(actual_unsnapped_poses=count,stats=stats,landmarks=[{k:v for k,v in q.items()if k not in ('im','ref')}for q in multi],note='Actual matched pad-native 256×144 pixels. OAM masked, pure source wall, top 120 rows. Variant identified by actual read-only V21 geometry ID >=6144. Source reference is independent WAD linedef projection, not original game executable.'),indent=2))
