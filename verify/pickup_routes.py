"""Controller waypoint plan to original source item cells and matched miss.
Uses same source grid and legal step rise; no runtime memory writes."""
import json,sys
from pathlib import Path
from collections import deque
d=Path(sys.argv[1]);g=d.joinpath('map.txt').read_text().splitlines();h=[list(map(int,r.split())) for r in d.joinpath('floor.txt').read_text().splitlines()]
items=json.loads((d/'pickup-layout.json').read_text())['items'];layout=json.loads((d/'layout.json').read_text());sx,fx,sy,fy,yaw=layout['player']
def path(s,e,avoid=set()):
 Q=deque([s]);prev={s:None}
 while Q:
  x,y=Q.popleft()
  if (x,y)==e:break
  for a,b in ((x,y-1),(x+1,y),(x,y+1),(x-1,y)):
   if not(0<=b<len(g) and 0<=a<len(g[0])) or (a,b) in prev or (a,b) in avoid or g[b][a]=='#' or h[b][a]-h[y][x]>24:continue
   Q.append((a,b));prev[(a,b)]=(x,y)
 if e not in prev:raise RuntimeError((s,e,avoid))
 out=[]
 while prev[e] is not None:out.append(e);e=prev[e]
 return out[::-1]
def make(name,targets,avoid=set()):
 p=(sx,sy);out=[(sx*256+128,sy*256+128)]
 for dest in targets:
  seq=path(p,dest,avoid);i=0
  while i<len(seq):
   dx,dy=seq[i][0]-p[0],seq[i][1]-p[1]
   while i+1<len(seq) and (seq[i+1][0]-seq[i][0],seq[i+1][1]-seq[i][1])==(dx,dy):i+=1
   p=seq[i];out.append((p[0]*256+128,p[1]*256+128));i+=1
 (d/(name+'.txt')).write_text(''.join(f'{a} {b}\n' for a,b in out))
 print(name,len(out),targets)
# Initial west loop is a normal playable combat route. Continue to original
# bonus after getting hit on return; the miss stops beside it without entering.
prefix=[(58,38),(35,38),(20,38),(35,38),(35,35)]
target=(items[3]['px'],items[3]['py'])

# The source ammo box near sector13 is target 21; stop one cell away for
# the untouched control, then physically enter the original cell.
target=(items[21]['px'],items[21]['py'])
# Follow the real already-tested independent route to the item.
# Find the segment in the alternate route crossing target; use same
# prefix waypoints to before/after and stop at actual item.
plan=[tuple(map(int,x.split())) for x in Path(sys.argv[2]).read_text().splitlines()]
cells=[(x//256,y//256) for x,y in plan]
q=[]
for a,b in zip(cells,cells[1:]):
 dx=0 if a[0]==b[0] else 1 if b[0]>a[0] else -1;dy=0 if a[1]==b[1] else 1 if b[1]>a[1] else -1
 p=a
 while p!=b:
  nxt=(p[0]+dx,p[1]+dy)
  if nxt==target:
   q.append((p,nxt));break
  p=nxt
 if q:break
assert q
prev,target=q[0];idx=cells.index(a);pre=cells[1:idx+1]+([prev] if prev!=a else [])
make('ammo-hit',pre+[target])
make('ammo-miss',pre,{target})

# The same eastern combat approach really lowers HP.
med=(items[17]['px'],items[17]['py'])
make('health-hit',pre+[target,med])
make('health-miss',pre+[target,(med[0]+1,med[1])],{med})
