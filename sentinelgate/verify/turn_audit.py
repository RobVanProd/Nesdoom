"""Stationary one-heading/tick full turns, no input injection. Compare
original exact-edge angular sampling, rounded interior, and live
geometric sentinels at equal actual physical poses. Per column parity
of true world angle, not even/odd screen column. RGB excludes OAM."""
import csv,json,sys,subprocess,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from fast_source import FastWad
from source_view import Wad
C=Path('sentinelgate-final/turn');P=Path('sentinelgate-final/inputs');O=Path('sentinelgate-final/turn-audit');O.mkdir(exist_ok=True)
W=FastWad('doom-box.zip');S=Wad('doom-box.zip')
variants={'baseline':'phase-deliverables/Nesdoom-v21-local.nes','exact':'gatehybrid-final/radial-exact.nes','adaptive':'adaptivegate-final/adaptive.nes','sentinel':'sentinelgate-final/sentinel.nes'}
offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:q[lo:hi,xx:min(256,xx+8)]=False
 return q
def pose(r):return (int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']))
def loadframes(tool,rom,pad,route,core,var,indices,N):
 wanted=set(indices);F=[]
 q=subprocess.Popen([tool,rom,str(pad),str(O/f'{route}-{core}-{var}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 for i in range(N):
  b=q.stdout.read(240*256*3);assert len(b)==240*256*3
  if i-1 in wanted:F.append(np.frombuffer(b,np.uint8).reshape(240,256,3)[24:168].copy())
 assert q.wait()==0 and len(F)==len(indices)
 return np.asarray(F)
def stats(q):
 z=np.array(q,float)
 return dict(samples=len(q),source_temporal_MSE=float(z[:,0].mean()),native_RGB_jump_RMS_mean=float(z[:,1].mean()),source_RGB_jump_RMS_mean=float(z[:,2].mean()),native_unchanged_fraction=float(np.mean(z[:,1]==0)),max_temporal_MSE=float(z[:,0].max()))
out={}
for spec in json.load(open(P/'turn-spec.json')):
 route=spec['route'];pad=P/(route+'.pad');N=pad.stat().st_size;out[route]={};sources={}
 for core,suffix,tool in [('nestopia','','tools/headless-fullram'),('fceumm','-fce','tools/fce-headless-fullram')]:
  B=list(csv.DictReader(open(C/'baseline'/(route+suffix+'.csv'))));R=np.fromfile(C/'baseline'/(route+suffix+'-ram.bin'),np.uint8).reshape(-1,2048)
  indices=[i for e in spec['turns']for i in range(e['start']-1,e['end'])];lut={i:j for j,i in enumerate(indices)}
  for i in indices:
   p=pose(B[i]);assert B[i]['mode']=='1' and bool(p[3]&1)==spec['door_held']
   if p not in sources:
    f,*_=W.view_fast(*p,256,144)
    if len(sources)%113==0:
     z,*_=S.view(*p,256,144);assert np.mean((z.astype(float)-f)**2)<2
    sources[p]=f
  REF=np.stack([sources[pose(B[i])]for i in indices])
  masks=np.stack([mask(R[i])for i in indices])
  out[route][core]={}
  for v,rom in variants.items():
   T=list(csv.DictReader(open(C/v/(route+suffix+'.csv'))));M=np.fromfile(C/v/(route+suffix+'-ram.bin'),np.uint8).reshape(-1,2048)
   assert len(T)==len(B)==len(M)==len(R)
   assert all(pose(T[i])==pose(B[i]) and T[i]['mode']==B[i]['mode'] for i in indices),(route,core,v,'pose')
   assert np.array_equal(R[indices,0x200:0x300],M[indices,0x200:0x300]),(route,core,v,'OAM')
   F=loadframes(tool,rom,pad,route,core,v,indices,N)
   r={}
   for e in spec['turns']:
    z={g:[]for g in ['all','absolute_angle_even','absolute_angle_odd']};changes=[];hold=0;scene=[];angles=[];counts=[]
    for i in range(e['start'],e['end']):
     p=pose(B[i]);o=pose(B[i-1]);assert p[:2]==o[:2] and (p[2]-o[2])%256==1 and p[3]==o[3]
     j,k=lut[i],lut[i-1];mm=masks[j]&masks[k];D=F[j].astype(np.float32)-F[k].astype(np.float32);E=REF[j].astype(np.float32)-REF[k].astype(np.float32)
     d=D[mm];s=E[mm];changed=np.any(d);hold+=1
     if changed:changes.append(hold);hold=0
     scene.append((int(M[i,0x6ef]),int(M[i,0x6f5]),int(M[i,0x6fd]),int(M[i,0x6fe])))
     z['all'].append((np.mean((d-s)**2),np.sqrt(np.mean(d*d)),np.sqrt(np.mean(s*s))))
     for g in (0,1):
      for c in np.flatnonzero(((p[2]+offs)&1)==g):
       mc=mm[:,c*8:c*8+8];d=D[:,c*8:c*8+8][mc];s=E[:,c*8:c*8+8][mc]
       if len(d):z['absolute_angle_'+('odd'if g else'even')].append((np.mean((d-s)**2),np.sqrt(np.mean(d*d)),np.sqrt(np.mean(s*s))))
    if hold:changes.append(hold)
    st=int(e['start']);en=int(e['end']);r[e['label']]=dict(camera=pose(B[st])[:2],gate=pose(B[st])[3],actual_unique_updates_lower_bound=sum(x for x in [len(changes)] if x)-int(hold>0),p95_hold_ticks=float(np.percentile(changes,95)),max_hold_ticks=max(changes),grouped={g:stats(q)for g,q in z.items()},representation_states={str(s):scene.count(s)for s in set(scene)},active_misses=sum(T[i]['nmi']!=T[i]['pub'] or T[i]['nmi']!=T[i]['sim'] for i in range(st,en)))
   out[route][core][v]=r
   print(route,core,v,[(k,round(g['grouped']['absolute_angle_even']['native_unchanged_fraction'],3),round(g['grouped']['absolute_angle_odd']['native_unchanged_fraction'],3),round(g['grouped']['all']['source_temporal_MSE'],1))for k,g in r.items()],flush=True)
   (O/'turn-audit.json').write_text(json.dumps(out,indent=2))
