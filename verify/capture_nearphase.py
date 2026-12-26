"""Cold boot actual pad streams using stock cores, capture selected native
RGB windows. No RAM writes, host interpolation or generated video."""
import argparse,subprocess,csv,json,concurrent.futures
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('tool');p.add_argument('out');p.add_argument('pads');p.add_argument('versions',nargs='+',help='name=ROM');a=p.parse_args()
O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
starts={'near-wall':1780,'near-blue':840}
def one(v):
 route,label,rom=v;pad=Path(a.pads)/(route+'.pad');start=starts[route];n=0;size=256*240*3
 with (O/f'{route}-{label}.log').open('wb')as log,(O/f'{route}-{label}.rgb').open('wb')as f:
  q=subprocess.Popen([a.tool,rom,str(pad),str(O/f'{route}-{label}.csv'),'-'],stdout=subprocess.PIPE,stderr=log)
  while True:
   z=q.stdout.read(size)
   if not z:break
   assert len(z)==size
   if n>=start:f.write(z)
   n+=1
  assert q.wait()==0 and n==pad.stat().st_size
 trace=list(csv.DictReader(open(O/f'{route}-{label}.csv')));active=[r for r in trace if r['mode']=='1']
 assert all(r['nmi']==r['sim']==r['pub']and r['late']=='0'for r in active), (route,label)
 return dict(route=route,version=label,callbacks=n,window_start=start,active_callbacks=len(active))
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:print(json.dumps(list(pool.map(one,[(r,*v.split('=',1))for r in starts for v in a.versions])),indent=2))
