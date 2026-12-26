"""Export owner WAD's actual source linedefs/sector portals for offline
geometry-conditioned NES strip generation. No audio/music lumps used."""
import sys,json,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
w=Wad(sys.argv[1]);d=Path(sys.argv[2]);g=json.load(open(d/'layout.json'));S=g['stride'];raw=(d/'physics.bin').read_bytes()
assert w.doors==g['door_ids'],(w.doors,g['door_ids'])
def name(t):return t.rstrip(b'\0').decode()
def mat(t):
 return 0 if t.startswith(('STARTAN','STARG','STARB','GRAY')) else 1 if t.startswith(('BROWN','STONE','BRICK','SLAD')) else 2 if t.startswith(('COMP','TEK','METAL')) else 3
# Fit source flat color classes to the four existing hardware palettes,
# separating actual warm earth/wood from actual green nukage.
from functools import lru_cache
@lru_cache(None)
def surf(n):
 R,G,B=map(float,w.flat(n.encode()).mean((0,1)))
 return 1 if B>max(R,G)+12 else 2 if G>R+10 and G>B+10 else 3 if R>B+16 and R>G+5 else 0
q=[]
for i,s in enumerate(w.secs):
 floor,ceil,ft,ct,*_=s
 door=w.doors.index(i) if i in w.doors else -1
 q.append((floor,ceil,w.doorceil.get(i,ceil),surf(name(ft)),door))
(d/'source-sectors.txt').write_text(''.join(' '.join(map(str,r))+'\n' for r in q))
q=[]
for a,b,flags,sp,tag,s1,s2 in w.lines:
 row=[*w.vertices[a],*w.vertices[b],flags]
 for sd in (s1,s2):
  if sd==65535:row.extend([-1,0,0,0,0,0]);continue
  xo,yo,up,lo,mid,sec=w.sides[sd]
  tex=name(mid)
  if tex=='-':tex=name(up) if name(up)!='-' else name(lo)
  row.extend([sec,xo,yo,mat(tex),mat(name(up)),mat(name(lo))])
 q.append(row)
(d/'source-lines.txt').write_text(''.join(' '.join(map(str,r))+'\n' for r in q))
sectors=[]
for i,v in enumerate(raw):
 if v<128 or v>=192:
  x=g['origin'][0]+(i%S+.5)*32;y=g['origin'][1]-(i//S+.5)*32
  sectors.append(w.sector(x,y))
 else:sectors.append(65535)
(d/'source-grid-sector.bin').write_bytes(struct.pack('<'+'H'*len(sectors),*sectors))
print(json.dumps({'source_lines':len(w.lines),'source_sectors':len(w.secs),'door_ids':w.doors,'grid_cells':len(sectors),'origin':g['origin']},indent=2))

# Exact source BSP sector ownership for arbitrary subcell origins.
with (d/'source-nodes.txt').open('w') as f:
 for n in w.nodes:f.write(' '.join(map(str,(*n[:4],*n[-2:])))+'\n')
with (d/'source-subs.txt').open('w') as f:
 for cnt,seg in w.subs:
  _,_,_,lid,side,_=w.segs[seg];f.write(str(w.sides[w.lines[lid][5+side]][-1])+'\n')
