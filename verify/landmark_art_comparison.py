"""Source geometry reference vs actual RGB at matched native controller
poses. Compare unchanged geometry and CHR-only art variants on source-wall
patches; exclude sprite positions. Real core frame i displays previous
callback i-1's published scene. No training route used in the materials fit.
"""
import argparse,csv,json,subprocess,collections,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('fit');p.add_argument('baseline_rom');p.add_argument('baseline_trace');p.add_argument('baseline_pad');p.add_argument('baseline_rays');p.add_argument('test_rom');p.add_argument('test_trace');p.add_argument('test_pad');p.add_argument('row_tiles');p.add_argument('--base',type=int,required=True);p.add_argument('--outer',type=int,required=True);p.add_argument('--out',required=True);p.add_argument('--alternate',action='store_true');a=p.parse_args()
g=json.load(open(a.layout));w=Wad(a.wad);fit=json.load(open(a.fit));reserved=set(fit['train_cells'])|set(fit['heldout_cells']);H=18;Y=24
rs=[list(csv.DictReader(open(f))) for f in (a.baseline_trace,a.test_trace)];dumps=np.fromfile(a.baseline_rays,np.uint8).reshape(-1,144)
rom=Path(a.baseline_rom).read_bytes();tileMap=json.load(open(a.row_tiles))
def tileclass(app,r):
 page,off=divmod(app,256)
 addr=16+(a.base+page//2)*8192+(page%2)*4096+r*256+off if r<16 else 16+a.outer*8192+page*512+(r-16)*256+off
 t=rom[addr];tid=tileMap[r][t&63];return 64<=tid<208
def pose(i):
 r=rs[0][i-1]
 return g['origin'][0]+int(r['x'])/256*g['cell'],g['origin'][1]-int(r['y'])/256*g['cell'],int(r['yaw']),int(r['doors'])
# Preserve explicit named landmarks and select fresh route poses independently
# of training or heldout geometry cells. Do not optimize the fit to these.
landmarks=[122,801,1101,1401,1875,2201,3501,3769] if a.alternate else [122,801,1101,1401,1875,2201,3501,3831]
fresh=[]
for i in range(135,min(len(rs[0]),len(rs[1]))-2,19):
 r=rs[0][i-1];cell=(int(r['y'])//256)*g['stride']+(int(r['x'])//256)
 if cell in reserved or r['mode']!='1' or r['visible']!='0' or rs[0][i]['visible']!='0':continue
 fresh.append(i)
fresh.sort(key=lambda i:hashlib.sha256(f'fresh-art-eval:{i}'.encode()).digest())
chosen=sorted(set(landmarks)|set(fresh[:48]));isLand=set(landmarks)
K=['mode','x','y','yaw','doors','hp','ammo','frags']
for i in chosen:assert tuple(rs[0][i-1][k] for k in K)==tuple(rs[1][i-1][k] for k in K)
frames=[{},{}]
for z,(romfn,pad) in enumerate(((a.baseline_rom,a.baseline_pad),(a.test_rom,a.test_pad))):
 pr=subprocess.Popen(['region/build/verifycap',romfn,pad,f'/tmp/texture-art-{z}.csv','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 for i in range(max(chosen)+1):
  b=pr.stdout.read(256*240*3)
  if len(b)!=256*240*3:raise RuntimeError(i)
  if i in chosen:frames[z][i]=np.frombuffer(b,np.uint8).reshape(240,256,3)[Y:Y+H*8].copy()
 pr.terminate();pr.communicate()
luma=np.array([.2126,.7152,.0722],np.float32)
metrics={};rows=[];refs={}
for i in chosen:
 ref,cat,dep=w.view(*pose(i),width=256,height=144);refs[i]=ref
 ids=dumps[i-1,:32].astype(int)+256*dumps[i-1,32:64].astype(int)
 # Restrict to wall tiles whose selected native geometry and source
 # agree on a wall patch. Exclude all potential gun/muzzle/crosshair.
 ok=np.zeros((144,256),bool)
 for r in range(18):
  for x in range(32):
   if r*8+Y+7>=88 and 11<=x<21:continue
   sl=np.s_[r*8:r*8+8,x*8:x*8+8]
   if tileclass(ids[x],r) and np.sum(cat[sl]==3)>=60:ok[sl]=cat[sl]==3
 # Visible enemy frames may still be shown as named gallery landmarks,
 # but their numerical measurements are omitted for sprite independence.
 label='landmark' if i in isLand else 'fresh'
 if rs[0][i-1]['visible']!='0' or rs[0][i]['visible']!='0' or not ok.any():continue
 m=metrics.setdefault(label,[collections.Counter(),collections.Counter()])
 ref=ref.astype(np.float32);tone=255*(ref/255)**.88;rl=tone@luma;gxmask=ok[:,:-1]&ok[:,1:];gymask=ok[:-1]&ok[1:]
 row={'callback':i,'set':label,'wall_pixels':int(ok.sum())}
 for z in range(2):
  pix=frames[z][i].astype(np.float32);L=pix@luma
  raw=np.mean((pix-ref)**2,axis=2);toneerr=np.mean((pix-tone)**2,axis=2)
  dx=L[:,1:]-L[:,:-1];dy=L[1:]-L[:-1];rx=rl[:,1:]-rl[:,:-1];ry=rl[1:]-rl[:-1]
  gerr=((dx-rx)**2)[gxmask].sum()+((dy-ry)**2)[gymask].sum()
  C=m[z];C['wall_pixels']+=int(ok.sum());C['rgb_sq_error']+=float(raw[ok].sum());C['tone_sq_error']+=float(toneerr[ok].sum())
  C['edge_samples']+=int(gxmask.sum()+gymask.sum());C['gradient_sq_error']+=float(gerr);C['edge_abs']+=float(np.abs(dx[gxmask]).sum()+np.abs(dy[gymask]).sum());C['source_edge_abs']+=float(np.abs(rx[gxmask]).sum()+np.abs(ry[gymask]).sum())
  row[str(z)]={'raw_rgb_mse':float(raw[ok].mean()),'tone_rgb_mse':float(toneerr[ok].mean()),'gradient_mse':float(gerr/(gxmask.sum()+gymask.sum()))}
 rows.append(row)
for label,zz in metrics.items():
 for j,C in enumerate(zz):
  C['raw_rgb_mse']=C['rgb_sq_error']/C['wall_pixels'];C['tone_rgb_mse']=C['tone_sq_error']/C['wall_pixels'];C['gradient_mse']=C['gradient_sq_error']/C['edge_samples'];C['edge_abs_mean']=C['edge_abs']/C['edge_samples'];C['source_edge_abs_mean']=C['source_edge_abs']/C['edge_samples']
# Gallery: full actual 144px images at same pixel scale.
out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
m=Image.new('RGB',(1576,len(landmarks)*312+50),(20,24,30));dr=ImageDraw.Draw(m)
for z,t in enumerate(('Source-linedef software reference','V9 actual NES visual baseline','Exact source-linedef candidate: fitted tiles')):dr.text((10+z*522,10),t,font=font,fill='white')
for j,i in enumerate(landmarks):
 for z,img in enumerate([refs[i],frames[0][i],frames[1][i]]):m.paste(Image.fromarray(img).resize((512,288),Image.Resampling.NEAREST),(10+z*522,36+312*j))
 dr.text((10,326+312*j),f'Actual callback {i}, same controller pose, source reference based on preceding published tick.',font=font,fill='#c5ceda')
m.save(out/'landmarks-matched.png')
(out/'native-art-metrics.json').write_text(json.dumps({'panels':metrics,'detail':rows,'fresh_independent_of_fit_cells':len(fresh[:48]),'named_landmarks':landmarks,'method':'Actual authentic core RGB; source-linedef geometric reference, same prior published controller pose. Compare source-normal-wall overlap with actual ROM class, exclude sprite regions and enemy-visible frames. Fresh poses not in fitting or geometric holdout cells.'},indent=2))
print(json.dumps(metrics,indent=2))
