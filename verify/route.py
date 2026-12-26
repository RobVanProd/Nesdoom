"""Generate controller-only NTSC input. No RAM writes, state edits or save states."""
from pathlib import Path
from argparse import ArgumentParser
from collections import deque
p=ArgumentParser();p.add_argument('grid',type=Path);p.add_argument('out',type=Path);p.add_argument('--tour',action='store_true');p.add_argument('--spin',action='store_true');a=p.parse_args()
g=a.grid.read_text().splitlines()
px,py=next((x,y) for y,row in enumerate(g) for x,c in enumerate(row) if c=='S');ex,ey=next((x,y) for y,row in enumerate(g) for x,c in enumerate(row) if c=='X')
def path(s,e):
 d={s:None};q=deque([s])
 while q:
  b=q.popleft()
  if b==e:break
  for dx,dy in ((0,-1),(1,0),(0,1),(-1,0)):
   k=(b[0]+dx,b[1]+dy)
   if k not in d and 0<=k[1]<len(g) and 0<=k[0]<len(g[0]) and (g[k[1]][k[0]]!='#'):q.append(k);d[k]=b
 assert e in d,(s,e)
 seq=[]
 while d[e]!=None:seq.append(e);e=d[e]
 return seq[::-1]
out=bytearray([0]*90+[16]+[0]*15);hx=px*256+128;hy=py*256+128;yaw=192
def turn(t):
 global yaw
 delta=(t-yaw+128)%256-128;out.extend([1 if delta>0 else 2]*abs(delta));yaw=t
def travel(e):
 global px,py,hx,hy
 prev=px,py
 seq=path(prev,e)
 i=0
 while i<len(seq):
  nx,ny=seq[i];dx=nx-prev[0];dy=ny-prev[1];t={(0,-1):192,(1,0):0,(0,1):64,(-1,0):128}[dx,dy]
  while i+1<len(seq) and (seq[i+1][0]-seq[i][0],seq[i+1][1]-seq[i][1])==(dx,dy):i+=1
  tx,ty=seq[i];turn(t)
  delta=abs(tx*256+128-hx) if dx else abs(ty*256+128-hy);frames=round(delta/17)
  for j in range(frames):out.append(8|(64 if j%4==0 else 0)|(128 if j%24<12 else 0))
  hx+=17*frames*dx;hy+=17*frames*dy;prev=tx,ty;i+=1
 px,py=e
if a.spin:
 for target in [(29,19),(8,21),(27,17),(48,21),(43,4),(61,23),(57,37)]:
  travel(target);out.extend([1]*256)
elif a.tour:
 for target in [(29,19),(18,19),(10,19),(10,15),(10,19),(29,19)]: travel(target)
else: travel((29,19))
travel((ex,ey));out.extend([0,64]+[0]*100);a.out.write_bytes(out);print(len(out))
