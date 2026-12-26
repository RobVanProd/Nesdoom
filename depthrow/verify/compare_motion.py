"""Matched actual native V22 and V23 control/pan variants at identical
physical source pose/yaw; crop center224 equally (new masks are hardware,
not fabricated cropping). Independent WAD reference at true unsnapped
pose. Also measure temporal source-change agreement on actual adjacent
native input pairs, not just display refresh or raw changed hashes."""
import argparse,csv,json,collections,math,sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('old');p.add_argument('new');p.add_argument('out');p.add_argument('--stride',type=int,default=7);p.add_argument('--workers',type=int,default=6);a=p.parse_args()
G=json.load(open(Path(a.build)/'layout.json'));X0,Y0,_,_=G['source_bounds'];S=G['step'];OLD=Path(a.old);NEW=Path(a.new);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
V=['v22','snap','yaw','lateral'];L=np.array([.2126,.7152,.0722],np.float32)
def capture(v,route,s):
 B=OLD if v=='v22' else NEW/(v+'-final')
 t=list(csv.DictReader(open(B/(route+s+'.csv'))));r=np.memmap(B/(route+s+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048);im=np.memmap(B/(route+s+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3)
 assert len(t)==len(r)==len(im)
 return t,r,im
def pos(t):return X0+S*int(t['x']),Y0-S*int(t['y']),int(t['yaw'])
def grade(z):return 255*np.power(np.clip(z.astype(np.float32)/255,0,1),.78)
def init():
 global W
 W=Wad(a.wad)
def source_task(q):
 x,y,yaw=q;rgb,m,dep=W.view(x,y,yaw,0,width=256,height=144)
 return q,rgb[:,16:240]
def crop(a):return a[24:168,16:240]
mask=np.ones((144,224),bool);mask[72:80,108:116]=False
m2=mask.reshape(72,2,112,2).all((1,3));m4=mask.reshape(36,4,56,4).all((1,3))
def low(z,n):
 h,w=z.shape[:2];return z.reshape(h//n,n,w//n,n,-1).mean((1,3))
def metrics(R,ref,im):
 ref=ref.astype(np.float32);im=im.astype(np.float32);r2=low(ref,2);i2=low(im,2);u=(r2@L)[m2];v=(i2@L)[m2]
 R['sample_poses']+=1;R['common_pixels']+=int(mask.sum())
 R['raw_RGB_MSE_sum']+=float(((ref-im)**2).mean(2)[mask].mean())
 R['raw_2x2_RGB_MSE_sum']+=float(((r2-i2)**2).mean(2)[m2].mean())
 R['graded_2x2_RGB_MSE_sum']+=float(((grade(r2)-i2)**2).mean(2)[m2].mean())
 R['luma_corr_sum']+=float(((u-u.mean())*(v-v.mean())).mean()/max(1,u.std()*v.std()))
 a0=r2@L;b0=i2@L
 for axis,m0 in [(0,m2[:-1]&m2[1:]),(1,m2[:,:-1]&m2[:,1:])]:
  du=np.diff(a0,axis=axis)[m0];dv=np.diff(b0,axis=axis)[m0]
  R['gradient_dot']+=float((du*dv).sum());R['source_gradient_energy']+=float((du**2).sum());R['native_gradient_energy']+=float((dv**2).sum())
def temporal(R,src0,src1,a0,a1,cat,switch):
 u=low(grade(src1),4)@L-low(grade(src0),4)@L
 v=low(a1.astype(np.float32),4)@L-low(a0.astype(np.float32),4)@L
 u=u[m4];v=v[m4];n=len(u)
 for k in ('all',cat, 'key_switch'if switch else 'same_key'):
  R[k+'_pairs']+=1;R[k+'_pixels']+=n;R[k+'_delta_abs_error_sum']+=float(np.abs(v-u).sum());R[k+'_delta_MSE_sum']+=float(((v-u)**2).sum());R[k+'_delta_source_abs_sum']+=float(np.abs(u).sum());R[k+'_delta_native_abs_sum']+=float(np.abs(v).sum());R[k+'_delta_dot_sum']+=float((u*v).sum());R[k+'_source_energy']+=float((u*u).sum());R[k+'_native_energy']+=float((v*v).sum())
out={};gallery=[]
for route in ('spin','room','wallface'):
 caps={c:[capture(v,route,s)for v in V]for c,s in [('nestopia',''),('fceumm','-fce')]}
 T=caps['nestopia'][0][0];N=len(T);start=138 if route=='spin'else 121 if route=='room'else 61
 ids=list(range(start,N-2,a.stride));pairs=[]
 for i in range(start,N-2):
  old=pos(T[i-1]);q=pos(T[i])
  if old!=q and (i-start)%a.stride==0:pairs.append((i-1,i))
 need=set(pos(T[i])for i in ids)|set(pos(T[i])for pair in pairs for i in pair);keys=sorted(need)
 with Pool(a.workers,initializer=init)as pool:reference=dict(pool.imap(source_task,keys,chunksize=3))
 out[route]={}
 for core,vc in caps.items():
  out[route][core]={v:collections.Counter()for v in V}
  for i in ids:
   q=pos(T[i]);assert all(pos(c[0][i])==q for c in vc),(route,core,i,q,[pos(c[0][i])for c in vc])
   ref=reference[q]
   for v,c in zip(V,vc):metrics(out[route][core][v],ref,crop(c[2][i+1]))
   if core=='nestopia' and route=='spin':gallery.append(dict(i=i,yaw=q[2],ref=ref,imgs=[crop(c[2][i+1]).copy()for c in vc]))
  for i,j in pairs:
   p0,p1=pos(T[i]),pos(T[j]);a0=reference[p0];a1=reference[p1];turn=p0[2]!=p1[2];travel=p0[:2]!=p1[:2];cat='both'if travel and turn else 'translation'if travel else 'turn'
   for v,c in zip(V,vc):
    r=c[1];sw=(int(r[i,0x90]),int(r[i,0x91]))!=(int(r[j,0x90]),int(r[j,0x91]))
    temporal(out[route][core][v],a0,a1,crop(c[2][i+1]),crop(c[2][j+1]),cat,sw)
  for v,R in out[route][core].items():
   n=R['sample_poses']
   for k in ('raw_RGB_MSE','raw_2x2_RGB_MSE','graded_2x2_RGB_MSE','luma_corr'):R[k]=R[k+'_sum']/n
   R['gradient_align']=R['gradient_dot']/max(1,math.sqrt(R['source_gradient_energy']*R['native_gradient_energy']))
   for k in ('all','turn','translation','both','same_key','key_switch'):
    if R[k+'_pixels']:
     R[k+'_delta_MAE']=R[k+'_delta_abs_error_sum']/R[k+'_pixels'];R[k+'_delta_MSE']=R[k+'_delta_MSE_sum']/R[k+'_pixels'];R[k+'_delta_corr']=R[k+'_delta_dot_sum']/max(1,math.sqrt(R[k+'_source_energy']*R[k+'_native_energy']));R[k+'_motion_amplitude_ratio']=R[k+'_delta_native_abs_sum']/max(1,R[k+'_delta_source_abs_sum'])
 print(route,len(ids),len(pairs),file=sys.stderr,flush=True)
# Cardinal matched actual source and all four native versions, same
# ground-truth camera / native pad callback.
chosen=[min(gallery,key=lambda q:abs((q['yaw']-yaw+128)%256-128))for yaw in (192,0,64,128)]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);w=458*(1+len(V));g=Image.new('RGB',(w,30+324*len(chosen)),'#17191d');d=ImageDraw.Draw(g)
for k,name in enumerate(['Source (not native)','V22 full keys','V23 snap control','V23 PPU yaw','V23 yaw+lateral']):d.text((k*458+5,5),name,font=font,fill='white')
for j,r in enumerate(chosen):
 for k,img in enumerate([r['ref'],*r['imgs']]):g.paste(Image.fromarray(img).resize((448,288),Image.Resampling.NEAREST),(k*458+5,30+j*324))
 d.text((5,320+j*324),f"Exact same physical player spawn and current yaw {r['yaw']}, actual native callback {r['i']}",font=font,fill='white')
g.save(O/'matched-cardinal.png')
print(json.dumps(dict(metrics=out,landmarks=[{'callback':r['i'],'yaw':r['yaw']}for r in chosen],note='Native exact same source-world physical pose/yaw across all variants in each route, true independent unsnapped source reference. Equal center224 comparison, exclude crosshair, nearest previous callback only. 2x2 perceptual still and 4x4 lowpass temporal deltas so intentional dither does not dominate. Temporal reference gamma.78 as view grade, actual native RGB unaltered. Delta comparison and motion cadence are distinct metrics.'),indent=2))
