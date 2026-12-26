"""Bounded dynamic source-local enemy navigation and visibility.
No path replay or scripted player motion. Source positions are used as
node zero; legal half-cell neighbors generated from collision, clearance,
floor/step and source-linedef crossing tests."""
import argparse,collections,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('--mobile',type=int,default=4);p.add_argument('--nodes',type=int,default=7);a=p.parse_args()
d=Path(a.build);w=Wad(a.wad);g=json.loads((d/'layout.json').read_text());S=g['stride'];H=g['height'];x0,y0=g['origin'];raw=(d/'physics.bin').read_bytes()
ptr=list(map(int,(d/'profile-ptr.txt').read_text().split()));floor=[(x+136)//8 for x,y in g['heights']];ceil=[(y+136)//8 for x,y in g['heights']]
t=np.frombuffer(w.map['THINGS'],dtype='<i2').reshape(-1,5);start=t[t[:,3]==1][0];Q=[tuple(map(int,z)) for z in t if z[3] in (9,3004,3001) and z[4]&4];Q.sort(key=lambda z:(z[0]-int(start[0]))**2+(z[1]-int(start[1]))**2);Q=Q[:12]
W=[(w.vertices[x],w.vertices[y]) for x,y,fl,sp,tag,s1,s2 in w.lines if s2==65535 or fl&1]
def cross(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
def src(q):return x0+q[0]*16,y0-q[1]*16
def cell(q):return int(q[0]//2),int(q[1]//2)
def walk(q):
 x,y=cell(q)
 return 0<=x<S and 0<=y<H and raw[y*S+x]<128 and ceil[raw[y*S+x]]-floor[raw[y*S+x]]>=7
def fh(q):
 x,y=cell(q);return floor[raw[y*S+x]] if walk(q) else 999
def legal_edge(u,v):
 if abs(fh(u)-fh(v))>3:return False
 # A conservative radius of 8 source units, sampled every 4 units on
 # the axis-aligned half-cell edge. Never cross any source wall or gate.
 for n in range(5):
  x=u[0]+(v[0]-u[0])*n/4;y=u[1]+(v[1]-u[1])*n/4
  if not all(walk((x+dx,y+dy)) for dx in (-.5,.5) for dy in (-.5,.5)):return False
 A,B=src(u),src(v)
 return not any(cross(A,B,C)*cross(A,B,D)<0 and cross(C,D,A)*cross(C,D,B)<0 for C,D in W)
# Graph nodes chosen by spread and reachable local edges, not a target route.
nodes=[];orig=[];edges=[];group=[]
for j,(x,y,_,typ,flags) in enumerate(Q):
 q=(int((x-x0)/16),int((y0-y)/16));orig.append(len(nodes));local=[q];adj=[[]];ids={q:0}
 if j<a.mobile:
  for u in local:
   ii=ids[u]
   for dx,dy in [(1,0),(0,1),(-1,0),(0,-1)]:
    v=(u[0]+dx,u[1]+dy)
    if not legal_edge(u,v):continue
    if v not in ids:
     if len(local)>=a.nodes:continue
     ids[v]=len(local);local.append(v);adj.append([])
    if ids[v] not in adj[ii]:adj[ii].append(ids[v])
 for k,u in enumerate(local):
  group.append(j);nodes.append(u);edges.append([orig[-1]+v for v in adj[k]])
def los(x,y,q,fbase):
 tx,ty=cell(q);qx,qy=q;dx=abs(qx-(2*x+1));dy=abs(qy-(2*y+1));sx=1 if qx>=2*x+1 else -1;sy=1 if qy>=2*y+1 else -1
 E=dy-dx;vx=2*dx;vy=2*dy
 def check(a,b):
  if not(0<=a<S and 0<=b<H):return False
  v=raw[b*S+a]
  return v<128 and floor[v]-fbase<6
 while (x,y)!=(tx,ty):
  if x==tx:y+=sy;E-=vx
  elif y==ty:x+=sx;E+=vy
  elif E<0:x+=sx;E+=vy
  elif E>0:y+=sy;E-=vx
  else:
   if not check(x+sx,y) or not check(x,y+sy):return False
   x+=sx;y+=sy;E+=vy-vx
  if not check(x,y):return False
 return True
N=(len(nodes)+7)//8;ids={};masks=[];rows=[]
for i,o in enumerate(ptr):
 if o<0:continue
 x=i%S;y=i//S;f=fh((x*2+1,y*2+1));bits=0
 for j,q in enumerate(nodes):
  u,v=cell(q)
  if abs(x-u)<17 and abs(y-v)<17 and los(x,y,q,f):bits|=1<<j
 if bits not in ids:ids[bits]=len(masks);masks.append(bits)
 rows.append(ids[bits])
print(json.dumps({'node_count':len(nodes),'nodes_per_enemy':[group.count(j) for j in range(12)],'edges':sum(map(len,edges)),'visibility_masks':len(masks),'mask_bytes':N,'row_index_bytes':1 if len(masks)<=256 else 2,'estimated_atlas_bytes':((len(rows)+255)//256*256)*(1 if len(masks)<=256 else 2)+((len(masks)+255)//256*256)*N},indent=2))
(d/'enemygraph-preview.json').write_text(json.dumps({'nodes':nodes,'orig':orig,'edges':edges,'groups':group,'masks':masks,'row_ids':rows},separators=(',',':')))
assert len(masks)<=256 and len(nodes)<=255,(len(masks),len(nodes))
B=bytes(rows);B+=b'\0'*((-len(B))%256);base=len(B)
for b in range(N):B+=bytes((v>>(8*b))&255 for v in masks).ljust(256,b'\0')
(d/'los-visible.bin').write_bytes(B)
(d/'enemygraph-constants.inc').write_text(f'ENMASKBASE={base}\nENMASKBYTES={N}\nENNODECOUNT={len(nodes)}\n')
with (d/'enemygraph.inc').open('w') as f:
 f.write('enemyOrigin: .byte '+','.join(map(str,orig))+'\n.segment "GFXBANK"\n')
 def arr(k,v):f.write('.align 256\n'+k+': .byte '+','.join(map(str,v))+'\n')
 arr('nodeQX',[q[0] for q in nodes]);arr('nodeQY',[q[1] for q in nodes]);arr('nodeFloor',[(w.secs[w.sector(*src(q))][0]+136)//8 for q in nodes])
 arr('nodeByte',[j//8 for j in range(len(nodes))]);arr('nodeBit',[1<<(j%8) for j in range(len(nodes))])
 for name,dx,dy in [('nodeEast',1,0),('nodeSouth',0,1),('nodeWest',-1,0),('nodeNorth',0,-1)]:
  arr(name,[next((k for k in edges[j] if nodes[k]==(x+dx,y+dy)),255) for j,(x,y) in enumerate(nodes)])
 f.write('.align 256\nactorGround: \n')
 for delta in range(-16,16):
  f.write('.byte '+','.join(str(max(-72,min(72,round(delta*96/max(2,dist))))&255) for dist in range(32))+'\n')
 f.write('.segment "RODATA"\n')
