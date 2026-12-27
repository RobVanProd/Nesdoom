"""Read only owner-supplied source geometry, flats and wall textures.
Generate real world-ray material training tasks over the existing
3,146 legal source cells, all 256 headings, gate states and selected
phase anchors. No gameplay route and no audio data consumed.
Generated binary inputs are private and not included in Git."""
import argparse,sys,json,hashlib,struct
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify')
from source_view import Wad
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('rom');p.add_argument('build');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True,parents=True);W=Wad(a.wad);G=GlobalStrip(a.rom,a.build);B=Path(a.build)
# Numeric Wall IDs follow Wad's sorted directory; flats appended after
# all textures. Every sampled byte is from the owner's WAD.
names=W.wall_texture_names;fkeys=sorted(set(k.rstrip(b'\0')for s in W.secs for k in s[2:4]if not k.startswith(b'F_SKY')))
tex=[W.texture(k)for k in names]+[W.flat(k)for k in fkeys]
tid={k:i for i,k in enumerate(names)};fid={k:len(names)+i for i,k in enumerate(fkeys)}
def wall(k):return tid.get(k.rstrip(b'\0'),tid[b'BROWNGRN'])
def flat(k):return tid[b'SKY1']if k.startswith(b'F_SKY')else fid[k.rstrip(b'\0')]
with open(O/'source.txt','w')as f,open(O/'textures.rgb','wb')as raw:
 f.write(f'{len(tex)} {len(W.lines)} {len(W.sides)} {len(W.secs)} {len(W.nodes)} {len(W.subs)} {len(names)} {tid[b"SKY1"]}\n')
 off=0
 for im in tex:
  h,w,_=im.shape;f.write(f'{w} {h} {off}\n');raw.write(im.tobytes());off+=im.size
 for a,b,flags,sp,tag,s1,s2 in W.lines:
  ax,ay=W.vertices[a];bx,by=W.vertices[b];f.write(f'{ax} {ay} {bx} {by} {flags} {s1} {s2}\n')
 for sx,sy,up,lo,mid,sec in W.sides:
  f.write(f'{sx} {sy} {wall(up)} {wall(lo)} {wall(mid)} {sec} {int(up.startswith(b"-"))}\n')
 for i,(fl,ce,fk,ck,light,_,_) in enumerate(W.secs):
  d=W.doors.index(i)if i in W.doors else -1;f.write(f'{fl} {ce} {flat(fk)} {flat(ck)} {light} {d} {W.doorceil.get(i,ce)} {int(ck.startswith(b"F_SKY"))}\n')
 for z in W.nodes:f.write(' '.join(map(str,[*z[:4],*z[-2:]]))+'\n')
 for _,seg in W.subs:
  _,_,_,lid,side,_=W.segs[seg];f.write(str(W.sides[W.lines[lid][5+side]][-1])+'\n')
D=np.load(B/'appearance-training.npz');cells=D['cells'];R=np.empty((len(cells),256),np.uint16);tasks=[]
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')])
# Add center source rays for every actual native row; add every distinct
# original gate appearance and selected quarter-cell phase source pose.
# Center record always first in source task index; use direct index map.
centers=np.empty(R.shape,np.uint32);N=[0,0,0];held=[]
for i,c in enumerate(cells):
 x=-800+(int(c)%160)*32+16;y=-2016-(int(c)//160)*32-16
 row=np.array(G.row(x,y),np.uint8);R[i]=row[:,0].astype(np.uint16)+256*row[:,1].astype(np.uint16)
 held.append(hashlib.sha256(f'V30-world-material:{int(c)}'.encode()).digest()[0]%5==0)
 for yaw,(lo,hi) in enumerate(row):
  lo=int(lo);hi=int(hi);s=lo+256*hi;kind=0 if s&0xc000==0 else 2 if s&0xc000==0x4000 else 1
  Q=G.resolve(x,y,15,lo,hi);centers[i,yaw]=len(tasks);tasks.append((x,y,yaw,15,Q,i,0,kind));N[kind]+=1
  if kind==1:
   seen={Q}
   for door in (0,14,13,11,7):
    q=G.resolve(x,y,door,lo,hi)
    if q not in seen:tasks.append((x,y,yaw,door,q,i,0,kind));seen.add(q);N[kind]+=1
  if kind==2:
   for phase in range(4):
    xx=x+(8 if phase&1 else -8);yy=y-(8 if phase&2 else -8);q=G.resolve(xx,yy,15,lo,hi)
    tasks.append((xx,yy,yaw,15,q,i,phase+1,kind));N[kind]+=1
A=np.array(tasks,dt);assert dt.itemsize==12;A.tofile(O/'tasks.bin');np.save(O/'states.npy',R);np.save(O/'center-index.npy',centers);np.save(O/'held-cells.npy',np.array(held));np.save(O/'cells.npy',cells)
(O/'materials.json').write_text(json.dumps({'wall_names':[k.decode()for k in names],'texture_dims':[[v.shape[1],v.shape[0]]for v in tex]},indent=2))
rep=dict(cells=len(cells),center_directions=int(R.size),source_projection_tasks=len(A),direct=N[0],gate=N[1],phase=N[2],held_whole_cells=sum(held),texture_count=len(tex),texture_bytes=off,layout_dtype=dt.descr,uses_actual_source_material=True,note='All center directions plus original gate distinct variants and exact quarter-cell phase anchors. No controller-driven samples. Texture and source arrays not for repository distribution.')
(O/'source-summary.json').write_text(json.dumps(rep,indent=2));print(rep)
