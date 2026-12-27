"""Check actual same-pose native pixels for every selected original
geometry sentinel column, not merely telemetry. Cache is exact capture
keyed by ROM/pad/core/frame range; OAM locations masked."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
P=Path('sentinelgate-final/inputs');C=Path('adaptivegate-rgb-cache')
roms={'baseline':('phase-deliverables/Nesdoom-v21-local.nes','adaptivegate-final/baseline'),'sentinel':('sentinelgate-final/sentinel.nes','sentinelgate-final/candidate'),'boundary':('sentinelgate-final/boundary.nes','sentinelgate-boundary-captures/candidate')}
OUT={}
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:q[lo:hi,xx:min(256,xx+8)]=False
 return q
for e in json.load(open(P/'slow-route-spec.json')):
 name=e['route'];pad=P/(name+'.pad');N=pad.stat().st_size;ti=list(range(max(1,e['approach'][0]-20),min(N-1,e['retreat'][1]+3)))
 for core,suf in [('nestopia',''),('fceumm','-fce')]:
  z={};M={}
  for v,(rom,cap) in roms.items():
   key=hashlib.sha256(Path(rom).read_bytes()+pad.read_bytes()+core.encode()+np.asarray(ti,np.uint32).tobytes()).hexdigest();a=np.load(C/(key+'.npz'));assert np.array_equal(a['callbacks'],ti)
   z[v]=a['pixels'];M[v]=np.fromfile(Path(cap)/(name+suf+'-ram.bin'),np.uint8).reshape(-1,2048)
  for v in ('sentinel','boundary'):
   n=bad=cols=0
   for j,i in enumerate(ti):
    if not M[v][i,0x6fd]:continue
    m=M[v][i];sent=m[0x580:0x5a0]<32;cols+=int(sent.sum())
    mm=mask(m)&np.broadcast_to(np.repeat(sent,8)[None,:],(144,256))
    n+=int(mm.sum());bad+=int(np.any((z[v][j]!=z['baseline'][j])[mm],axis=1).sum())
   OUT[name+'/'+core+'/'+v]=dict(sentinel_columns=cols,unoccluded_pixels=n,pixel_mismatches=bad)
print(json.dumps(OUT,indent=2));assert all(x['pixel_mismatches']==0 for x in OUT.values())
Path('sentinelgate-final/sentinel-rgb.json').write_text(json.dumps(OUT,indent=2))
