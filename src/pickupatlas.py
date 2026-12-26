"""Owner WAD E1M1 item placements and conservative fixed-item sight masks.
No route-specific trigger or position teleportation. Select all reachable
health bonus/stim/medkit and clip/box placements at skill>=4.
"""
import sys,struct,pathlib,json,zipfile,math,collections
p=pathlib.Path(sys.argv[2]);d=pathlib.Path(sys.argv[1]).read_bytes()
if d[:2]==b'PK':
 with zipfile.ZipFile(sys.argv[1]) as z:d=z.read(next(k for k in z.namelist() if k.upper().endswith('DOOM1.WAD')))
_,n,o=struct.unpack_from('<4sII',d);L=[struct.unpack_from('<II8s',d,o+16*i) for i in range(n)]
i=next(i for i,(_,_,k) in enumerate(L) if k.startswith(b'E1M1'));o,s,k=L[i+1];things=list(struct.iter_unpack('<5h',d[o:o+s]))
g=json.loads((p/'layout.json').read_text());x0,y0=g['origin'];S=g['stride'];H=g['height'];raw=(p/'physics.bin').read_bytes();floors=[(a+136)//8 for a,b in g['heights']];doorfloor=[(a+136)//8 for a in g['door_floors']]
ptr=list(map(int,(p/'profile-ptr.txt').read_text().split()))
def floor(v):return floors[v] if v<128 else doorfloor[v-192] if v>=192 else 999
def pos(x,y):
 u=(x-x0)/32;v=(y0-y)/32;return int(u),int(v),int(u*2),int(v*2)
# IDs 0..4 choose actual sprite types. Preserve source health/ammo amount
# except max 99 simplified HUD cap; pickups remain when already at cap.
types={2014:(0,1),2011:(1,10),2012:(2,25),2007:(3,10),2048:(4,50)}
items=[]
for x,y,a,t,flags in things:
 if t not in types or not flags&4:continue
 px,py,qx,qy=pos(x,y)
 if not(0<=px<S and 0<=py<H) or ptr[py*S+px]<0:continue
 kind,amount=types[t];items.append((px,py,qx%256,qy%256,kind,amount,t,x,y))
assert len(items)<=24,len(items)
assert len({a[:2] for a in items})==len(items),'multiple same-cell pickups need a linked list'
here={a[:2]:j for j,a in enumerate(items)}
def los(sx,sy,t,base):
 tx,ty=t[:2];qx=int((t[7]-x0)/16);qy=int((y0-t[8])/16);x,y=sx,sy;dx=abs(qx-(2*x+1));dy=abs(qy-(2*y+1));ix=1 if qx>=2*x+1 else -1;iy=1 if qy>=2*y+1 else -1
 E=dy-dx;vx=2*dx;vy=2*dy
 def check(a,b):
  if not(0<=a<S and 0<=b<H):return False
  v=raw[b*S+a]
  # Conservative door-independent sight; nothing visible across a closed
  # gate by construction. Source items behind opened gates become visible
  # when entering their local room, no X-ray item markers.
  return v<128 and floor(v)-base<5
 while (x,y)!=(tx,ty):
  if x==tx:y+=iy;E-=vx
  elif y==ty:x+=ix;E+=vy
  elif E<0:x+=ix;E+=vy
  elif E>0:y+=iy;E-=vx
  else:
   if not check(x+ix,y) or not check(x,y+iy):return False
   x+=ix;y+=iy;E+=vy-vx
  if not check(x,y):return False
 return True
masks=[];maskIds={};rowMask=[];rowHere=[];counts=collections.Counter();visiblePairs=0
for i,off in enumerate(ptr):
 if off<0:continue
 x=i%S;y=i//S;base=floor(raw[i]);q=[]
 for j,t in enumerate(items):
  dx,dy=t[0]-x,t[1]-y
  if max(abs(dx),abs(dy))>=10:continue
  if abs(floor(raw[t[1]*S+t[0]])-base)>3:continue
  if los(x,y,t,base):q.append((dx*dx+dy*dy,j))
 # At most four nearest source-visible items in any current cell. This
 # bounded artwork billboard selection is independent of yaw/controller.
 # Collection always checks every original reachable placement.
 q.sort();q=q[:4];mask=sum(1<<j for _,j in q);visiblePairs+=len(q);counts[len(q)]+=1
 if mask not in maskIds:maskIds[mask]=len(masks);masks.append(mask)
 rowMask.append(maskIds[mask]);rowHere.append(here.get((x,y),255))
assert len(masks)<=256,len(masks)
def pad(a):return bytes(a)+b'\0'*((-len(a))%256)
atlas=pad(rowMask)+pad(rowHere)
lists=[sorted(j for j in range(len(items)) if v>>j&1) for v in masks]
for k in range(4):atlas+=pad([q[k] if k<len(q) else 255 for q in lists])
assert len(atlas)<=8192,len(atlas)
(p/'pickup-atlas.bin').write_bytes(atlas)
with (p/'pickup.inc').open('w') as f:
 f.write(f'PICKCOUNT={len(items)}\nPICKSTRIDE={(len(rowMask)+255)//256*256}\nPICKTABLEBASE={2*((len(rowMask)+255)//256*256)}\n')
 for k,name in enumerate(('pickX','pickY','pickQX','pickQY','pickKind','pickAmount')):
  f.write(name+': .byte '+','.join(str(t[k]) for t in items)+'\n')

(p/'pickup-layout.json').write_text(json.dumps({'items':[dict(px=x,py=y,kind=k,amount=am,source_type=t,source_x=sx,source_y=sy) for x,y,qx,qy,k,am,t,sx,sy in items],'count':len(items),'visibility_masks':len(masks),'atlas_bytes':len(atlas),'cells_by_visible_item_count':dict(counts),'visible_pairs_after_bound':visiblePairs},indent=2))
print((p/'pickup-layout.json').read_text())
