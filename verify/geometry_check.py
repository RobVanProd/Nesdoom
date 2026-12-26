"""Cross-check NES telemetry against the original WAD (not a ROM-authored map).
No WAD/derived graphics are shipped in source. This script produces data only."""
import struct,zipfile,json,math,csv,argparse
from pathlib import Path
from PIL import Image,ImageDraw
arg=argparse.ArgumentParser();arg.add_argument('wad');arg.add_argument('layout');arg.add_argument('newtrace');arg.add_argument('oldtrace');arg.add_argument('out');a=arg.parse_args()
p=Path(a.wad);d=p.read_bytes()
if d[:2]==b'PK':
 with zipfile.ZipFile(p) as z:d=z.read(next(n for n in z.namelist() if n.upper().endswith('DOOM1.WAD')))
_,n,ds=struct.unpack_from('<4sII',d);L=[struct.unpack_from('<II8s',d,ds+16*i) for i in range(n)];m=next(i for i,(_,_,k) in enumerate(L) if k.startswith(b'E1M1'));l={k.rstrip(b'\0').decode():d[o:o+s] for o,s,k in L[m+1:m+11]}
def rec(k,f):return list(struct.iter_unpack(f,l[k]))
v=rec('VERTEXES','<hh');lines=rec('LINEDEFS','<7H')
walls=[(v[x],v[y],i,0 if s2==65535 else 1) for i,(x,y,flags,special,tag,s1,s2) in enumerate(lines) if s2==65535 or flags&1]
allw=[(v[x],v[y],i,0 if s2==65535 else 1) for i,(x,y,*_) in enumerate(lines) for s2 in [lines[i][6]]]
def cross(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
def intersects(a,b,c,d):
 return cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0
def dist(p,a,b):
 x,y=p;ax,ay=a;dx=b[0]-ax;dy=b[1]-ay;u=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/max(1,dx*dx+dy*dy)));return math.hypot(x-ax-dx*u,y-ay-dy*u)
g=json.load(open(a.layout));old_origin=[-832,-1984] # 64-grid origin from previous converter.
def points(file,origin,cell):
 rows=list(csv.DictReader(open(file)));pts=[]
 for r in rows:
  if int(r['mode'])!=1:continue
  q=(origin[0]+int(r['x'])/256*cell,origin[1]-int(r['y'])/256*cell)
  if not pts or pts[-1]!=q:pts.append(q)
 return pts
def verify(pts):
 hits=[];mind=999999
 for j,(p,q) in enumerate(zip(pts,pts[1:])):
  for c,d,i,kind in walls:
   mind=min(mind,dist(q,c,d))
   if intersects(p,q,c,d):hits.append({'transition':j,'line':i,'interior_impassable':bool(kind),'position':q})
 return {'moving_segments':len(pts)-1,'strict_crossings':len(hits),'unique_impassable_lines_crossed':sorted(set(x['line'] for x in hits)),'minimum_distance_to_source_wall_units':mind,'crossings':hits}
new=points(a.newtrace,g['origin'],g['cell']);old=points(a.oldtrace,old_origin,64)
result={'old':verify(old),'new':verify(new),'source_one_sided':sum(k==0 for *_,k in walls),'source_two_sided_impassable':sum(k==1 for *_,k in walls)}
out=Path(a.out);out.mkdir(exist_ok=True,parents=True);(out/'geometry.json').write_text(json.dumps(result,indent=2))
# Compare the actual two recorded controller trajectories over source geometry.
im=Image.new('RGB',(1132,630),(19,24,31));draw=ImageDraw.Draw(im)
def screen(p,ofs):return (ofs+12+(p[0]+800)*.14,88+(-p[1]-1980)*.14)
for pts,ofs,title,col,stats in [(old,0,'V1   /   64-unit tiles',(235,157,92),result['old']),(new,566,'V2   /   32-unit collision',(107,220,194),result['new'])]:
 draw.text((ofs+14,15),title,fill=(240,240,240))
 draw.text((ofs+14,35),f"{stats['strict_crossings']} strict crossings of source walls",fill=col)
 # Scale 0.119 to fit the complete original E1M1 width in each panel.
 def sc(p):return (ofs+6+(p[0]+800)*.119,90+(-p[1]-1980)*.15)
 for c,d,i,k in allw:draw.line((sc(c),sc(d)),fill=(72,82,93),width=1)
 for c,d,i,k in walls:draw.line((sc(c),sc(d)),fill=(210,215,223) if not k else (255,167,87),width=2)
 if pts:draw.line([sc(p) for p in pts],fill=col,width=2)
 for hit in stats['crossings']:
  x,y=sc(hit['position']);draw.ellipse((x-4,y-4,x+4,y+4),outline=(255,80,80),width=2)
 draw.text((ofs+14,570),"White: outside walls; orange: impassable interior",fill=(190,196,204))
 draw.text((ofs+14,588),"Colored trace: actual controller-driven player",fill=col)
im.save(out/'layout-comparison.png');print(json.dumps({k:{kk:vv for kk,vv in z.items() if kk!='crossings'} for k,z in result.items() if isinstance(z,dict)},indent=2))
