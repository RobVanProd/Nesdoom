"""Generate actual source type-3004 route waypoints. The native pilot emits ordinary pad bytes."""
from pathlib import Path
import json,collections,math,sys
b=Path(sys.argv[1]);g=json.load(open(b/'layout.json'));q=json.load(open(b/'enemygraph-preview.json'));S=g['stride'];raw=(b/'physics.bin').read_bytes();ptr=list(map(int,(b/'profile-ptr.txt').read_text().split()));ids={i:j for j,i in enumerate(k for k,v in enumerate(ptr)if v>=0)};masks=[q['masks'][k]for k in q['row_ids']];floor=lambda i:g['heights'][raw[i]][0]if raw[i]<128 else g['door_floors'][raw[i]-192]if raw[i]>=192 else 10000
start=g['player'][2]*S+g['player'][0];que=collections.deque([start]);prev={start:None};dist={start:0}
while que:
 i=que.popleft()
 for j in(i-S,i+1,i+S,i-1):
  if j not in ids or j in prev or abs(i%S-j%S)+abs(i//S-j//S)!=1 or floor(j)-floor(i)>24:continue
  prev[j]=i;dist[j]=dist[i]+1;que.append(j)
for k in (9,11):
 n=q['orig'][k];ex,ey=q['nodes'][n];opts=[]
 for i,ds in dist.items():
  if not (masks[ids[i]]&(1<<n)) or raw[i]>=128:continue
  x,y=i%S,i//S;d=math.hypot((x+.5)*2-ex,(y+.5)*2-ey)
  if 3.8<d<8:opts.append((ds+abs(d-5),i,d))
 if not opts:print('no reachable',k);continue
 _,v,d=min(opts);path=[];i=v
 while i is not None:path.append(i);i=prev[i]
 path.reverse();out=[path[0]];last=None
 for a,c in zip(path,path[1:]):
  z=c-a
  if last is not None and z!=last:out.append(a)
  last=z
 out.append(path[-1]);(b/f'type1-{k}.txt').write_text(''.join(f'{i%S*256+128} {i//S*256+128}\n'for i in out));yaw=round(math.atan2(ey-(v//S+.5)*2,ex-(v%S+.5)*2)*128/math.pi)%256
 print(k,'cell',v%S,v//S,'yaw',yaw,'route length',len(path),'dist',d);(b/f'type1-{k}.yaw').write_text(str(yaw))
