"""Select matched actual reachable player cells differing in source-wall
occlusion to a live enemy. A common unobstructed navigation prefix never
sees the target's spawn node. Only last player step reveals it."""
import argparse,collections,json,math
from pathlib import Path
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('profiles');p.add_argument('graph');p.add_argument('out');a=p.parse_args()
w=Wad(a.wad);g=json.loads(Path(a.layout).read_text());d=Path(a.out);raw=Path(a.profiles).with_name('physics.bin').read_bytes()
S=g['stride'];H=g['height'];ptr=list(map(int,Path(a.profiles).read_text().split()));ids={i:j for j,i in enumerate(k for k,v in enumerate(ptr) if v>=0)};q=json.loads(Path(a.graph).read_text());mask=[q['masks'][k] for k in q['row_ids']]
fh=[x for x,y in g['heights']];ch=[y for x,y in g['heights']];df=g['door_floors']
def floor(i):return fh[raw[i]] if raw[i]<128 else df[raw[i]-192] if raw[i]>=192 else 10000
def adj(i):
 x=i%S;y=i//S
 for j in (i-S,i+1,i+S,i-1):
  if j in ids and abs(i%S-j%S)+abs(i//S-j//S)==1 and floor(j)-floor(i)<=24:yield j
def src(i):return g['origin'][0]+(i%S+.5)*32,g['origin'][1]-(i//S+.5)*32
def enSrc(n):return g['origin'][0]+n[0]*16,g['origin'][1]-n[1]*16
W=[(w.vertices[x],w.vertices[y]) for x,y,fl,sp,tag,s1,s2 in w.lines if s2==65535 or fl&1]
def c(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
def blocked(a,b):return any(c(a,b,u)*c(a,b,v)<0 and c(u,v,a)*c(u,v,b)<0 for u,v in W)
start=g['player'][2]*S+g['player'][0];candidates=[]
for ene,n in enumerate(q['orig']):
 if not q['edges'][n]:continue
 target=enSrc(q['nodes'][n]);bit=1<<n
 def visible(i):return bool(mask[ids[i]]&bit)
 if visible(start):continue
 queue=collections.deque([start]);prev={start:None};steps={start:0}
 while queue:
  i=queue.popleft()
  for j in adj(i):
   if visible(j):
    # A close, almost equidistant pair. Actual one-sided source wall must
    # occlude one ray, but not the other. Avoid closed gate controls here.
    dd=math.dist(src(i),target);ee=math.dist(src(j),target)
    if max(dd,ee)<280 and abs(dd-ee)<34 and blocked(src(i),target) and not blocked(src(j),target) and raw[i]<128 and raw[j]<128:
     value=steps[i]+(abs(dd-ee)/32)+.5*(max(dd,ee)/280)
     path=[];v=i
     while v is not None:path.append(v);v=prev[v]
     candidates.append((value,ene,n,i,j,path[::-1],dd,ee))
    continue
   if j in prev:continue
   prev[j]=i;steps[j]=steps[i]+1;queue.append(j)
assert candidates,'no matched source-wall controls'
candidates.sort();_,ene,node,blockedCell,openCell,path,bDist,uDist=candidates[0]
def emit(name,p):
 out=[p[0]];last=None
 for a,b in zip(p,p[1:]):
  dx=b-a
  if last is not None and dx!=last:out.append(a)
  last=dx
 out.append(p[-1]);(d/(name+'.txt')).write_text(''.join(f'{(i%S)*256+128} {(i//S)*256+128}\n' for i in out))
emit('occluded',path);emit('revealed',path+[openCell])
# Look towards the actual target rather than a predetermined animation.
def yaw(i):
 x,y=src(i);X,Y=enSrc(q['nodes'][node]);return int(round(-math.atan2(Y-y,X-x)*256/(2*math.pi)))%256
r={'enemy':ene,'origin_node':node,'blocked_cell':[blockedCell%S,blockedCell//S],'open_cell':[openCell%S,openCell//S],'blocked_yaw':yaw(blockedCell),'open_yaw':yaw(openCell),'ranges':[bDist,uDist],'common_grid_steps':len(path)-1}
(d/'pursuit-control.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
