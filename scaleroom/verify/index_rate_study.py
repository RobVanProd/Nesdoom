"""Offline exact per-page palette upper bound on real V25 block indices.
Spatial grouping across source states, no route order. Byte costs include
2-byte page directory, one-byte mode, local literal/selector bytes."""
import argparse,json,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('previous');a=p.parse_args();B=Path(a.previous)
G=json.load(open(B/'atlas-map.json'));R=json.load(open(B/'blocks.json'))['all_blocks'];C=np.array(G['states']);N=len(C)
def lt(k,x,y):
 dx,dy=[(1,0),(1,1),(0,1),(-1,1)][(k//5)%4];return x*dx+y*dy,-x*dy+y*dx
keys={}
for i,(x,y,s,k)in enumerate(C):keys.setdefault(k,[]).append(i)
order=[]
for k,ii in sorted(keys.items()):
 if k%5==0:ii.sort(key=lambda i:(C[i,2],lt(k,*C[i,:2])[1],lt(k,*C[i,:2])[0]))
 else:ii.sort(key=lambda i:(C[i,2],C[i,1]//8,C[i,0]//8,C[i,1],C[i,0]))
 order+=ii
out=[]
for mode,ord0 in [('current',np.arange(N)),('geometry_order',np.array(order))]:
 for page in (8,16,32,64):
  costs=[]
  for r in R:
   z=np.fromfile(B/f'view{r["bank"]}.bin',np.uint8)[:N][ord0];cost=0
   for i in range(0,N,page):
    q=z[i:i+page];n=len(np.unique(q));c=1+n+math.ceil(len(q)*math.ceil(math.log2(n))/8) if n>1 else 2;cost+=2+min(1+len(q),c)
   costs.append(cost)
  out.append(dict(order=mode,page_size=page,bytes=sum(costs),raw_bytes=N*len(R),ratio=sum(costs)/(N*len(R)),max_region_bytes=max(costs)))
print(json.dumps(dict(results=out,note='Offline exact coding cost bound, no native decoder qualification. Geometry ordering captures coherent source pose groups; actual packing/reordering table and mapper overhead excluded. Even best only ~6% exact index saving, insufficient to preserve V25 density over 2.83x area.'),indent=2))
