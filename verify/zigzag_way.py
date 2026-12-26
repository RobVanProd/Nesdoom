"""Select a reachable source geometry view of E1M1's toxic bridge.
The objective is genuine player view of nukage from legal grid cells.
No camera teleport or precomputed animation goes into the ROM.
"""
import sys,json
from collections import deque
from pathlib import Path
import numpy as np
from source_view import Wad
d=Path(sys.argv[2]);w=Wad(sys.argv[1]);layout=json.loads((d/'layout.json').read_text());g=(d/'map.txt').read_text().splitlines();h=[list(map(int,r.split())) for r in (d/'floor.txt').read_text().splitlines()]
sx,fx,sy,fy,yaw=layout['player'];s=(sx,sy);q=deque([s]);prev={s:None}
while q:
 x,y=q.popleft()
 for a,b in ((x,y-1),(x+1,y),(x,y+1),(x-1,y)):
  if not(0<=b<len(g) and 0<=a<len(g[0])) or (a,b) in prev or g[b][a]=='#' or h[b][a]-h[y][x]>24:continue
  q.append((a,b));prev[(a,b)]=(x,y)
pool=[i for i,r in enumerate(w.secs) if i==13 and r[2].startswith(b'NUKAGE')]
print('nukage sectors',pool)
pts=[]
for a,b,l,sp,t,s1,s2 in w.lines:
 if any(w.sides[i][-1] in pool for i in (s1,s2) if i!=65535):pts.extend([w.vertices[a],w.vertices[b]])
print(min(x for x,y in pts),max(x for x,y in pts),min(y for x,y in pts),max(y for x,y in pts))
mx=sum(x for x,y in pts)/len(pts);my=sum(y for x,y in pts)/len(pts)
# Candidates on the walkway or its approach. Choose by source view of green floor,
# while preferring high ground that does not enter toxic water.
c=[]
for x,y in prev:
 wx=layout['origin'][0]+(x+.5)*32;wy=layout['origin'][1]-(y+.5)*32
 if not min(x for x,y in pts)-100<=wx<=max(x for x,y in pts)+100 or not min(y for x,y in pts)-100<=wy<=max(y for x,y in pts)+100 or w.sector(wx,wy) in pool:continue
 c.append((x,y,wx,wy))
print(len(c),'reachable approach cells')
out=[]
for x,y,wx,wy in c[::max(1,len(c)//40)]:
 for yaw in range(0,256,32):
  im,mask,depth=w.view(wx,wy,yaw,15,width=16,height=48)
  a=im.astype(int)
  green=(mask==1)&(a[:,:,1]>1.3*np.maximum(a[:,:,0],a[:,:,2]))&(a[:,:,1]>20)
  score=int(green.sum())
  if score:out.append((score,x,y,yaw))
out.sort(reverse=True);print(out[:20])
if not out:raise SystemExit('no valid source view')
_,x,y,yaw=out[0];pt=(x,y);path=[]
while prev[pt] is not None:path.append(pt);pt=prev[pt]
path.reverse();i=0;p=s;way=[(sx*256+128,sy*256+128)]
while i<len(path):
 dx,dy=path[i][0]-p[0],path[i][1]-p[1]
 while i+1<len(path) and (path[i+1][0]-path[i][0],path[i+1][1]-path[i][1])==(dx,dy):i+=1
 p=path[i];way.append((p[0]*256+128,p[1]*256+128));i+=1
Path(sys.argv[3]).write_text(''.join(f'{x} {y}\n' for x,y in way))
print('PARK_YAW',yaw,'way',len(way),'chosen cell',x,y)
