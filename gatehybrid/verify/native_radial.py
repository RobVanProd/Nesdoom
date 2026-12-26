"""Native closed/open gate and transfer audit. Matched real controller
states on two stock cores. Source RGB reference excludes all sprite pixels.
One callback display lag is observed by prior native raster verification.
No regenerated images represented as emulator footage."""
import argparse,csv,json,sys,subprocess,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from fast_source import FastWad
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base_rom');p.add_argument('cand_rom');p.add_argument('pad');p.add_argument('capt');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True)
W=FastWad(a.wad);S=Wad(a.wad);N=Path(a.pad).stat().st_size
# Native timing/collision/gameplay states compare only matching core.
stats={};gallery=[];chosen=set();refcache={}
def source(r):
 key=(int(r['x']),int(r['y']),int(r['yaw']),int(r['doors']))
 if key not in refcache:
  x=key[0]/8-800;y=-2016-key[1]/8
  ref,mask,dep=W.view_fast(x,y,key[2],key[3],256,144)
  if not refcache or len(refcache)%127==0:
   q,*_=S.view(x,y,key[2],key[3],256,144)
   # Allow isolated pixel float round-off at exact texture boundaries,
   # no genuine geometry mismatch silently accepted.
   assert ((q.astype(float)-ref)**2).mean()<2
  refcache[key]=ref.astype(np.float32)
 return refcache[key]
for name,core in [('nestopia','tools/headless-fullram'),('fceumm','tools/fce-headless-fullram')]:
 suff=''if name=='nestopia'else '-fce'
 trace=list(csv.DictReader(open(Path(a.capt)/('gate'+suff+'.csv'))));m=np.fromfile(Path(a.capt)/('gate'+suff+'-ram.bin'),np.uint8).reshape(-1,2048)
 active=m[:,0x6ef]==1;region=[]
 for i,r in enumerate(trace):
  if r['mode']=='1' and 1420<int(r['x'])/8-800<1700 and -2570<-2016-int(r['y'])/8<-2420 and i<N-1:region.append(i)
 # Include ±2 actual callbacks around every renderer transfer, not just
 # selected best-looking views or source poses used by representation.
 enter=np.flatnonzero(active[1:]!=active[:-1])+1
 sample=sorted(set(region)|{int(i+d)for i in enter for d in (-2,-1,0,1,2)if 1<=i+d<N-1})
 wanted=set(sample)
 captures=[];rc=[]
 for j,rom in enumerate([a.base_rom,a.cand_rom]):
  f=O/f'{name}-{j}.csv';q=subprocess.Popen([core,rom,a.pad,str(f),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);frames={}
  for i in range(N):
   z=q.stdout.read(240*256*3);assert len(z)==240*256*3
   if i-1 in wanted:frames[i-1]=np.frombuffer(z,np.uint8).reshape(240,256,3).copy()
  assert q.wait()==0;rc.append(list(csv.DictReader(open(f))));captures.append(frames)
 keys=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','target','visible','nmi','sim','pub','late']
 assert all(all(x[k]==y[k]for k in keys) for x,y in zip(*rc))
 # Real published R/G/B data evaluated on fixed uncontaminated tile pixels.
 ar=np.zeros((len(sample),2),np.float64);cnt=np.zeros(len(sample),np.int32);errors=[];clock=[];reg=set(region)
 masks={};sourceframes={};hold=[[],[]];run=[0,0];temporal=[[],[]];transfer=[[],[]];motioncat=[[],[]];aligned=[[],[]]
 for j,i in enumerate(sample):
  r=trace[i];ref=source(r);occ=np.ones((144,256),bool)
  for yy,tileid,attr,xx in m[i,0x200:0x300].reshape(-1,4).astype(int):
   if yy>=239:continue
   lo=max(0,yy+1-24);hi=min(144,yy+9-24)
   if lo<hi:occ[lo:hi,xx:min(256,xx+8)]=False
  masks[i]=occ;sourceframes[i]=ref;cnt[j]=occ.sum()*3
  for k in (0,1):
   img=captures[k][i][24:168].astype(np.float32);ar[j,k]=((img[occ]-ref[occ])**2).sum()
  if i-1 not in wanted:continue
  # Exclude unchanged physical states and actual blocked-wall attempts.
  if all(trace[i-1][k]==r[k]for k in ('x','y','yaw','doors')):continue
  mm=occ&masks[i-1];sd=(ref-sourceframes[i-1])[mm]
  xc=active[i]!=active[i-1]
  for k in (0,1):
   dd=(captures[k][i][24:168].astype(np.float32)-captures[k][i-1][24:168].astype(np.float32))[mm]
   mse=float(np.mean((dd-sd)**2));temporal[k].append(mse)
   if any(abs(i-z)<=2 for z in enter):transfer[k].append(mse)
   if active[i] and active[i-1]:
    changed=bool(np.any(dd));run[k]=run[k]+1 if not changed else 0
    if changed:hold[k].append(int(motioncat[k][-1]+1)if motioncat[k]else 1)
    motioncat[k].append(run[k])
    v=dd.ravel();u=sd.ravel();v-=v.mean();u-=u.mean()
    aligned[k].append(float(v@u/max(1,np.linalg.norm(v)*np.linalg.norm(u))))
 stat={}
 for label,ind in [('all_near',[j for j,i in enumerate(sample)if i in reg]),('local',[j for j,i in enumerate(sample)if active[i]]),('closed_local',[j for j,i in enumerate(sample)if active[i]and trace[i]['doors']=='0']),('open_local',[j for j,i in enumerate(sample)if active[i]and trace[i]['doors']=='1'])]:
  if not ind:continue
  s=ar[ind].sum(0)/cnt[ind].sum();stat[label]={'poses':len(ind),'pixels':int(cnt[ind].sum()/3),'baseline_MSE':float(s[0]),'candidate_MSE':float(s[1]),'reduction':float(1-s[1]/s[0])}
 stat.update(local_callbacks=int(active.sum()),transfer_callbacks=enter.tolist(),source_temporal_MSE=[float(np.mean(z))for z in temporal],transfer_window_temporal_MSE=[float(np.mean(z))for z in transfer],native_distinct_local_intervals=[len(z)for z in hold],native_hold_p95_ticks=[float(np.percentile(z,95))if z else None for z in hold],native_hold_max_ticks=[max(z,default=0)for z in hold],native_source_delta_correlation=[float(np.mean(z))for z in aligned])
 stats[name]=stat
 if name=='nestopia':
  # Pose selection fixed by source gate states, not gain.
  ii=[j for j,i in enumerate(sample)if active[i]and trace[i]['doors']=='0']
  jj=[j for j,i in enumerate(sample)if active[i]and trace[i]['doors']=='1']
  for c in [ii[0],ii[len(ii)//2],jj[0],jj[len(jj)//4],jj[len(jj)//2],jj[-1]]:
   i=sample[c];gallery.append((i,trace[i],sourceframes[i].astype(np.uint8),captures[0][i][24:168],captures[1][i][24:168]))
 print(name,json.dumps(stat,indent=2),flush=True)
G=Image.new('RGB',(1556,320*len(gallery)+40),'#13171d');d=ImageDraw.Draw(G);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for j,s in enumerate(('Exact source WAD reference','V21 actual NES','V27 radial candidate actual NES')):d.text((8+518*j,8),s,font=font,fill='white')
for j,(i,r,*ims)in enumerate(gallery):
 for k,z in enumerate(ims):G.paste(Image.fromarray(z).resize((512,288),Image.Resampling.NEAREST),(8+518*k,40+j*320))
 d.text((8,330+j*320),f"Callback {i} • camera {int(r['x'])/8-800:.1f}, {-2016-int(r['y'])/8:.1f} • door {r['doors']} • matched native controls",font=font,fill='white')
G.save(O/'radial-actual-compare.png')
(O/'radial-audit.json').write_text(json.dumps(stats,indent=2))
