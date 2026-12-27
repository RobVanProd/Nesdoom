"""The former portal band is no longer a renderer transfer. Reevaluate
the same independent source held-closed/open slow directional controls
and actual physical cell boundaries across V21, V28A and unified V30B.
Compare real pixels at identical controller poses, matched source
reference, OAM mask, previous callback. Gate-state changes excluded."""
import csv,json,sys,subprocess,hashlib,math
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from fast_source import FastWad
from source_view import Wad
P=Path('worldmaterial-final/inputs');B=Path('adaptivegate-final/baseline');C=Path('worldmaterial-final/quick');CACHE=Path('adaptivegate-rgb-cache');O=Path('worldmaterial-final/slow-global');O.mkdir(exist_ok=True,parents=True)
W=FastWad('doom-box.zip');S=Wad('doom-box.zip');roms={'V21':'phase-deliverables/Nesdoom-v21-local.nes','V28':'adaptivegate-final/adaptive.nes','V30':'worldmaterial-final/candidate.nes'}
def pose(r):return (int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']))
def cell(q):return (int((q[0]+800)//32),int((-2016-q[1])//32))
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:q[lo:hi,xx:min(256,xx+8)]=False
 return q
def near(q):return 1420<q[0]<1700 and -2570<q[1]<-2420
def band(q):return -2570<q[1]<-2420 and (1448<=q[0]<=1490 or 1630<=q[0]<=1672)
def stat(v):
 if not v:return {'moves':0}
 z=np.array(v);return dict(moves=len(z),source_temporal_MSE=float(z[:,0].mean()),maximum_source_temporal_MSE=float(z[:,0].max()),max_native_jump=float(z[:,1].max()),max_excess_jump=float(np.maximum(0,z[:,1]-z[:,2]).max()),actual_distinct_intervals=int(z[:,3].sum()))
rep={};refs={}
for e in json.load(open('adaptivegate-final/inputs/slow-route-spec.json')):
 route=e['route'];pad=P/(route+'.pad');N=pad.stat().st_size;ti=list(range(max(1,e['approach'][0]-20),min(N-1,e['retreat'][1]+3)));want=set(ti)
 rep[route]={}
 for core,suff,tool in [('nestopia','','tools/headless-fullram'),('fceumm','-fce','tools/fce-headless-fullram')]:
  t=list(csv.DictReader(open(B/(route+suff+'.csv'))));m=np.fromfile(B/(route+suff+'-ram.bin'),np.uint8).reshape(-1,2048)
  t1=list(csv.DictReader(open(C/(route+suff+'.csv'))));m1=np.fromfile(C/(route+suff+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(t)==len(t1)==len(m)==len(m1)==N
  assert all(pose(x)==pose(y)and x['mode']==y['mode']and x['pub']==y['pub']for x,y in zip(t,t1));assert np.array_equal(m[:,0x200:0x300],m1[:,0x200:0x300])
  F={}
  for v,rom in roms.items():
   key=hashlib.sha256(Path(rom).read_bytes()+pad.read_bytes()+core.encode()+np.asarray(ti,np.uint32).tobytes()).hexdigest();p=CACHE/(key+'.npz')
   if p.exists():
    z=np.load(p);assert np.array_equal(z['callbacks'],ti);F[v]={int(i):f for i,f in zip(ti,z['pixels'])}
   else:
    q=subprocess.Popen([tool,rom,str(pad),str(O/f'{route}-{core}-{v}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);f={}
    for i in range(N):
     b=q.stdout.read(240*256*3);assert len(b)==240*256*3
     if i-1 in want:f[i-1]=np.frombuffer(b,np.uint8).reshape(240,256,3)[24:168].copy()
    assert q.wait()==0;np.savez_compressed(p,callbacks=np.asarray(ti),pixels=np.stack([f[i]for i in ti]));F[v]=f
  R={};ms={i:mask(m[i])for i in ti};src={}
  for i in ti:
   q=pose(t[i]);assert t[i]['mode']=='1'
   if q not in refs:
    f,*_=W.view_fast(*q,256,144)
    if len(refs)%113==0:
     f0,*_=S.view(*q,256,144);assert ((f0.astype(float)-f)**2).mean()<2
    refs[q]=f.astype(np.float32)
   src[i]=refs[q]
  for v,f in F.items():
   vv={};sp=[];stationary=0
   for d,lim in [('approach',e['approach']),('retreat',e['retreat'])]:
    Z={k:[]for k in ('whole','fixed_band','cell_boundary','within_cell')};holds=[];run=0
    for i in range(lim[0],lim[1]):
     q=pose(t[i]);r=pose(t[i-1]);assert bool(q[3]&1)==bool(e['door_held'])
     if near(q):z=ms[i];sp.append((float(np.sum((f[i].astype(np.float32)[z]-src[i][z])**2)),int(z.sum()*3)))
     mm=ms[i]&ms[i-1];a=(f[i].astype(np.float32)-f[i-1].astype(np.float32))[mm];b=(src[i]-src[i-1])[mm];changed=bool(np.any(a))
     if q==r:
      stationary+=int(changed);continue
     if q[3]!=r[3]:continue
     x=(float(np.mean((a-b)**2)),float(np.sqrt(np.mean(a*a))),float(np.sqrt(np.mean(b*b))),int(changed));Z['whole'].append(x)
     if band(q)or band(r):Z['fixed_band'].append(x)
     Z['cell_boundary'if cell(q)!=cell(r)else'within_cell'].append(x)
     if near(q)and near(r):
      run+=1
      if changed:holds.append(run);run=0
     elif run:holds.append(run);run=0
    if run:holds.append(run)
    vv[d]={k:stat(z)for k,z in Z.items()};vv[d]['near_hold_p95_ticks']=float(np.percentile(holds,95))if holds else None;vv[d]['near_hold_max_ticks']=max(holds,default=0)
   R[v]=dict(near_RGB_MSE=sum(x[0]for x in sp)/sum(x[1]for x in sp),stationary_background_changes=stationary,directions=vv)
  for v in ('V28','V30'):
   R[v]['near_RGB_gain']=1-R[v]['near_RGB_MSE']/R['V21']['near_RGB_MSE']
   for d in ('approach','retreat'):
    for g in ('whole','fixed_band','cell_boundary','within_cell'):
     z=R[v]['directions'][d][g];b=R['V21']['directions'][d][g];assert z['moves']==b['moves']
     if z['moves']:z['MSE_regression']=z['source_temporal_MSE']/b['source_temporal_MSE']-1
  rep[route][core]=R
  print(route,core,[(v,round(R[v].get('near_RGB_gain',0)*100,2),round(R[v]['directions']['approach']['fixed_band'].get('MSE_regression',0)*100,2),R[v]['directions']['approach']['near_hold_p95_ticks'])for v in roms],flush=True)
  (O/'slow-global.json').write_text(json.dumps(rep,indent=2))
