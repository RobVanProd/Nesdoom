"""Plan cardinal waypoint centers through imported E1M1 geometry.
The emulator pilot turns those waypoints into ordinary controller input."""
import json,sys
from pathlib import Path
from collections import deque
d=Path(sys.argv[1]);g=d.joinpath('map.txt').read_text().splitlines();h=[list(map(int,r.split())) for r in d.joinpath('floor.txt').read_text().splitlines()]
layout=json.loads((d/'layout.json').read_text());sx,fx,sy,fy,yaw=layout['player'];ex,ey=layout['exit']
def path(s,e):
 q=deque([s]);prev={s:None}
 while q:
  u=q.popleft()
  if u==e:break
  x,y=u
  for k in ((x,y-1),(x+1,y),(x,y+1),(x-1,y)):
   a,b=k
   if not(0<=b<len(g) and 0<=a<len(g[0])) or k in prev or g[b][a]=='#' or h[b][a]-h[y][x]>24:continue
   q.append(k);prev[k]=u
 if e not in prev:raise ValueError((s,e))
 r=[]
 while prev[e] is not None:r.append(e);e=prev[e]
 return r[::-1]
# Start at the actual spawn, centre it, then move to the first room,
# visit the alternate route if it is traversable and complete the exit.
pos=(sx,sy);targets=[(sx,sy-6)];safe_exit=next((x,ey) for x in range(ex+2,ex+4) if g[ey][x]!='#')
# (optional longer loop) nearest route to the west-side room, avoiding
# source impassables and rise>24.
if '--tour' in sys.argv:
 for v in [(35,38),(20,39),(55,38)]:
  try:path(pos,v);targets.append(v)
  except ValueError:pass
targets.append(safe_exit)
out=[(sx*256+128,sy*256+128)]
for v in targets:
 s=path(pos,v);p=pos;i=0
 while i<len(s):
  dx,dy=s[i][0]-p[0],s[i][1]-p[1]
  while i+1<len(s) and (s[i+1][0]-s[i][0],s[i+1][1]-s[i][1])==(dx,dy):i+=1
  p=s[i];out.append((p[0]*256+128,p[1]*256+128));i+=1
 pos=v
(d/'way.txt').write_text(''.join(f'{a} {b}\n' for a,b in out))
print(len(out),targets)
