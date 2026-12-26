"""Static enemy sight masks from snapped camera cells, conditioned on live doors.
Matches the runtime center-to-half-cell ray with conservative corner handling.
Only fixed enemy placements from supplied WAD. No motion is prerecorded.
"""
import sys,struct,pathlib,json,zipfile,math
p=pathlib.Path(sys.argv[2]);d=pathlib.Path(sys.argv[1]).read_bytes()
if d[:2]==b'PK':
 with zipfile.ZipFile(sys.argv[1]) as z:d=z.read(next(k for k in z.namelist() if k.upper().endswith('DOOM1.WAD')))
_,n,o=struct.unpack_from('<4sII',d);L=[struct.unpack_from('<II8s',d,o+16*i) for i in range(n)]
i=next(i for i,(_,_,k) in enumerate(L) if k.startswith(b'E1M1'));o,s,k=L[i+1];things=list(struct.iter_unpack('<5h',d[o:o+s]));p0=next(t for t in things if t[3]==1)
enemies=sorted([t for t in things if t[3] in (9,3004,3001) and t[4]&4],key=lambda t:(t[0]-p0[0])**2+(t[1]-p0[1])**2)[:12]
layout=json.loads((p/'layout.json').read_text());x0,y0=layout['origin'];S=layout['stride'];H=layout['height'];raw=(p/'physics.bin').read_bytes();floors=[(a+136)//8 for a,b in layout['heights']]
doorfloor=[17,14,14,14]
def floor(v):return floors[v] if v<128 else doorfloor[v-192] if v>=192 else 999
def pos(x,y):
 u=(x-x0)/32;v=(y0-y)/32;return int(u),int(v),int(u*2),int(v*2)
ep=[pos(*e[:2]) for e in enemies];ptr=list(map(int,(p/'profile-ptr.txt').read_text().split()))
def los(x,y,t,fbase):
 tx,ty,qx,qy=t;dx=abs(qx-(2*x+1));dy=abs(qy-(2*y+1));sx=1 if qx>=2*x+1 else -1;sy=1 if qy>=2*y+1 else -1
 E=dy-dx;vx=2*dx;vy=2*dy;mask=0
 def check(a,b):
  nonlocal mask
  if not(0<=a<S and 0<=b<H):return False
  v=raw[b*S+a]
  if v>=192:mask|=1<<(v-192);return True
  if v>=128:return False
  return floor(v)-fbase<6
 while (x,y)!=(tx,ty):
  if x==tx:y+=sy;E-=vx
  elif y==ty:x+=sx;E+=vy
  elif E<0:x+=sx;E+=vy
  elif E>0:y+=sy;E-=vx
  else:
   if not check(x+sx,y) or not check(x,y+sy):return 0,True
   x+=sx;y+=sy;E+=vy-vx
  if not check(x,y):return 0,True
 return mask,False
rows=[];blocked=0;gated=0;valid=0
for i,off in enumerate(ptr):
 if off<0:continue
 x=i%S;y=i//S;data=[0]*8
 for j,t in enumerate(ep):
  # Beyond the billboard's fixed detection radius its visibility is unused.
  if abs(t[0]-x)>=17 or abs(t[1]-y)>=17:mask,b=0,True
  else:mask,b=los(x,y,t,floor(raw[i]))
  data[j//2]|=mask<<((j%2)*4)
  if b:data[6+j//8]|=1<<(j%8);blocked+=1
  else:valid+=1;gated+=bool(mask)
 rows.append(bytes(data))
B=b''.join(rows);assert len(rows)==3146
assert gated==0,'this fixed-enemy atlas requires door-independent visible LOS; extend mask format for other levels'
lo=bytes(255^r[6] for r in rows);hi=bytes((15^r[7])&15 for r in rows)
def pad(a):return a+b'\0'*((-len(a))%256)
(p/'los-visible.bin').write_bytes(pad(lo)+pad(hi))

print(json.dumps({'cells':len(rows),'enemies':len(ep),'bytes':len(B),'static_block_or_distant':blocked,'visible_if_gate_mask_clear':valid,'door_conditioned':gated},indent=2))
