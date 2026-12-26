"""Offline WAD -> NES map and sprite conversion. No WAD/track copied into code."""
import sys,math,struct,zipfile,pathlib,collections,hashlib,json,tempfile
from PIL import Image,ImageFont,ImageDraw
out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
p=pathlib.Path(sys.argv[1]);data=p.read_bytes()
if data.startswith(b'PK'):
 with zipfile.ZipFile(p) as z: data=z.read(next(x for x in z.namelist() if x.upper().endswith('/DOOM1.WAD') or x.upper()=='DOOM1.WAD'))
hdr,n,off=struct.unpack_from('<4sII',data); assert hdr==b'IWAD'
directory=[struct.unpack_from('<II8s',data,off+16*i) for i in range(n)]
def name(i):return directory[i][2].rstrip(b'\0').decode('ascii')
def lump(i):o,l,_=directory[i];return data[o:o+l]
names=[name(i) for i in range(n)]
start=names.index('E1M1');assert names[start+1]=='THINGS'
def records(key,fmt):return list(struct.iter_unpack(fmt,lump(names.index(key,start,start+11))))
vertices=records('VERTEXES','<hh'); lines=records('LINEDEFS','<7H'); things=records('THINGS','<5h'); sides=records('SIDEDEFS','<hh8s8s8sH'); secs=records('SECTORS','<hh8s8shhh')
# Analyze actual Doom BSP sectors, interior blockers and one-sided boundaries.
# Fine rasterization at 32 source units. Original room topology remains the
# authority. Hardware cartridge loads the dense map in one passive UxROM bank.
cell=32; x0=min(x for x,y in vertices)//cell*cell-cell
ytop=math.ceil(max(y for x,y in vertices)/cell)*cell+cell
W=math.ceil((max(x for x,y in vertices)-x0)/cell)+2
H=math.ceil((ytop-min(y for x,y in vertices))/cell)+2
STRIDE=160;assert W<STRIDE and H*STRIDE<16384
walls=[];wallOffsets=[];doornodes={};exitpos=None;sectormats={}
def mat(tex):
 return 0 if tex.startswith(('STARTAN','STARG','STARB','GRAY')) else 1 if tex.startswith(('BROWN','STONE','BRICK','SLAD')) else 2 if tex.startswith(('COMP','TEK','METAL')) else 3
def texname(t):return t.rstrip(b'\0').decode('ascii')
for v,w,flags,special,tag,sd1,sd2 in lines:
 a,b=vertices[v],vertices[w]
 if sd2==65535 or flags&1:
  tex=texname(sides[sd1][4]);tex=tex if tex!='-' else texname(sides[sd1][3]);walls.append((a,b,tex,bool(sd2!=65535)));wallOffsets.append(sides[sd1][0])
 if special==1 and sd2!=65535:
  k=next(i for i in (sides[sd1][-1],sides[sd2][-1]) if secs[i][0]==secs[i][1])
  doornodes.setdefault(k,[]).append((a,b))
 if special==11: exitpos=((a[0]+b[0])*.5,(a[1]+b[1])*.5)
# Doom uses the plane and child side in its BSP to locate the containing sector.
nodes=records('NODES','<hhhhhhhhhhhhHH')
subsectors=records('SSECTORS','<HH')
segments=records('SEGS','<6H')
def sector(x,y):
 q=len(nodes)-1
 while not(q&32768):
  nx,ny,dx,dy,*bb,a,b=nodes[q]
  q=a if (x-nx)*dy>(y-ny)*dx else b
 _,seg=subsectors[q&32767]
 _,_,_,lid,side,_=segments[seg]
 return sides[lines[lid][5+side]][-1]
def distseg(px,py,a,b):
 ax,ay=a;u=b[0]-ax;v=b[1]-ay;t=max(0,min(1,((px-ax)*u+(py-ay)*v)/max(1,u*u+v*v)))
 return (px-ax-t*u)**2+(py-ay-t*v)**2
def intersects_cell(a,b,x,y):
 # Test the segment against the OPEN 32-unit cell, leaving a tiny epsilon
 # for exact grid-aligned walls; those are handled by the inside test.
 eps=1e-5;lo=[x-cell/2+eps,y-cell/2+eps];hi=[x+cell/2-eps,y+cell/2-eps]
 t0,t1=0.0,1.0
 for k in (0,1):
  dd=b[k]-a[k]
  if dd==0:
   if not lo[k]<=a[k]<=hi[k]:return False
  else:
   u=(lo[k]-a[k])/dd;v=(hi[k]-a[k])/dd
   t0=max(t0,min(u,v));t1=min(t1,max(u,v))
   if t0>t1:return False
 return True
def inside(x,y):
 hit=False
 for a,b,t,inner in walls:
  if inner:continue
  if ((a[1]>y)!=(b[1]>y)) and x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]):hit=not hit
 return hit
def getcell(x,y):return int((x-x0)//cell),int((ytop-y)//cell)
def center(i,j):return x0+(i+.5)*cell,ytop-(j+.5)*cell
def pos(x,y):
 u=(x-x0)/cell;v=(ytop-y)/cell;return (int(u),int(u*256)%256,int(v),int(v*256)%256)
# Encode empty height classes in low six bits; bit 6 says at least four
# Manhattan crossings cannot hit a solid/door or a different height class.
# Sector floor values are exactly represented in the lookup, not baked away.
heightclasses=sorted(set((c[0],c[1]) for c in secs if c[1]>c[0]))
assert len(heightclasses)<64
grid=bytearray([128]*(STRIDE*H));smap={};doors=list(doornodes);wallCells=[65535]*len(grid)
for j in range(H):
 for i in range(W):
  x,y=center(i,j)
  k=sector(x,y);c=secs[k]
  smap[i,j]=k
  if inside(x,y):
   # Mark source interior impassables even when there is floor on both sides.
   near=[(distseg(x,y,a,b),t,k) for k,(a,b,t,inner) in enumerate(walls) if (intersects_cell(a,b,x,y) or (inner and distseg(x,y,a,b)<(cell*.5+1)**2))]
   if near:
    d,t,lineid=min(near);grid[j*STRIDE+i]=128+mat(t);wallCells[j*STRIDE+i]=lineid;continue
   if k in doors:grid[j*STRIDE+i]=192+doors.index(k);continue
   if c[1]>c[0]:
    grid[j*STRIDE+i]=heightclasses.index(c[:2]);continue
  lineid=min(range(len(walls)),key=lambda k:distseg(x,y,*walls[k][:2]));t=walls[lineid][2]
  grid[j*STRIDE+i]=128+mat(t);wallCells[j*STRIDE+i]=lineid
# Some doors are 16 units thick: stamp a straight strip through their
# original paired linedefs with at most 16 unit quantization each side.
for di,k in enumerate(doors):
 for a,b in doornodes[k]:
  for ly in range(1,16):
   for off in (-8,0,8):
    x=a[0]+ly*(b[0]-a[0])/16;y=a[1]+ly*(b[1]-a[1])/16
    if a[0]==b[0]:x+=off
    else:y+=off
    i,j=getcell(x,y)
    if grid[j*STRIDE+i]<128:grid[j*STRIDE+i]=192+di
raw=bytes(grid)
# Private source geometry for offline texture-coordinate projection.
# The collision map is identical; only the selected nearest source
# sidedef and its offset enter texture selection.
(out/'walluv.bin').write_bytes(struct.pack('<'+'H'*len(wallCells),*wallCells))
(out/'walls-uv.txt').write_text(''.join(f'{a[0]} {a[1]} {b[0]} {b[1]} {wallOffsets[i]}\n' for i,(a,b,t,k) in enumerate(walls)))
(out/'texture-origin.txt').write_text(f'{x0} {ytop}\n')
# Offline source floor palette classes: blue basin vs earthy/green
# surfaces vs neutral metal/stone. Collision height classes are unchanged.
surface=bytearray(len(raw))
for (i,j),secid in smap.items():
 n=texname(secs[secid][2])
 surface[j*STRIDE+i]=(1 if n in ('FLAT14','FLOOR1_1') else
                     2 if n in ('NUKAGE1','NUKAGE2','NUKAGE3','FLOOR5_1','FLOOR5_2','FLOOR7_1','FLAT5_5') else 0)
(out/'surface.bin').write_bytes(surface)
floors=sorted({a for a,b in heightclasses})
# Same exact-height class and clear next four Manhattan crossings:
# per-cell bit 6 allows the prior small safe jump. The directional atlas
# separately provides a longer direction-conditioned certificate.
for j in range(4,H-4):
 for i in range(4,W-4):
  p=j*STRIDE+i;v=raw[p]
  if v<128 and all(raw[(j+dy)*STRIDE+i+dx]==v for dy in range(-4,5) for dx in range(-4,5) if abs(dx)+abs(dy)<=4):grid[p]=v|64
(out/'physics.bin').write_bytes(raw)
p0=next(t for t in things if t[3]==1);px,fx,py,fy=pos(*p0[:2]);yaw=round((-p0[2])%360/360*256)%256
ex,ey=getcell(*exitpos)
enemies=sorted([t for t in things if t[3] in (9,3004,3001) and t[4]&4],key=lambda t:(t[0]-p0[0])**2+(t[1]-p0[1])**2)[:12]
enemypos=[pos(*t[:2]) for t in enemies]
def walkable(i,j):return raw[j*STRIDE+i]<128 or raw[j*STRIDE+i]>=192
def floorval(i,j):
 v=raw[j*STRIDE+i]
 return heightclasses[v][0] if v<128 else secs[doors[v-192]][0] if v>=192 else None
q=[(px,py)];seen=set(q)
for i,j in q:
 for u,v in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
  if 0<=u<W and 0<=v<H and walkable(u,v) and floorval(u,v)-floorval(i,j)<=24 and (u,v) not in seen:seen.add((u,v));q.append((u,v))
reachable=min(abs(i-ex)+abs(j-ey) for i,j in seen)
assert reachable<=2,(reachable,len(seen))
(out/'map.bin').write_bytes(grid)
(out/'layout.json').write_text(json.dumps({'origin':[x0,ytop],'cell':cell,'stride':STRIDE,'width':W,'height':H,'heights':heightclasses,'door_floors':[secs[k][0] for k in doors],'player':[px,fx,py,fy,yaw],'exit':[ex,ey],'reachable':len(seen),'door_ids':doors}))
(out/'floor.txt').write_text('\n'.join(' '.join(str(floorval(i,j) if walkable(i,j) else 1000) for i in range(W)) for j in range(H)))
# Generate two 4K pattern tables. UI glyphs are tiny hand-authored bitmaps.
glyph={
'A':['01110','10001','10001','11111','10001','10001','10001'],'B':['11110','10001','10001','11110','10001','10001','11110'],'C':['01111','10000','10000','10000','10000','10000','01111'],'D':['11110','10001','10001','10001','10001','10001','11110'],'E':['11111','10000','10000','11110','10000','10000','11111'],'F':['11111','10000','10000','11110','10000','10000','10000'],'G':['01111','10000','10000','10111','10001','10001','01111'],'H':['10001','10001','10001','11111','10001','10001','10001'],'I':['11111','00100','00100','00100','00100','00100','11111'],'J':['00111','00010','00010','00010','00010','10010','01100'],'K':['10001','10010','10100','11000','10100','10010','10001'],'L':['10000','10000','10000','10000','10000','10000','11111'],'M':['10001','11011','10101','10101','10001','10001','10001'],'N':['10001','11001','11001','10101','10011','10011','10001'],'O':['01110','10001','10001','10001','10001','10001','01110'],'P':['11110','10001','10001','11110','10000','10000','10000'],'Q':['01110','10001','10001','10001','10101','10010','01101'],'R':['11110','10001','10001','11110','10100','10010','10001'],'S':['01111','10000','10000','01110','00001','00001','11110'],'T':['11111','00100','00100','00100','00100','00100','00100'],'U':['10001','10001','10001','10001','10001','10001','01110'],'V':['10001','10001','10001','10001','10001','01010','00100'],'W':['10001','10001','10001','10101','10101','11011','10001'],'X':['10001','10001','01010','00100','01010','10001','10001'],'Y':['10001','10001','01010','00100','00100','00100','00100'],'Z':['11111','00001','00010','00100','01000','10000','11111'],
'0':['01110','10001','10011','10101','11001','10001','01110'],'1':['00100','01100','00100','00100','00100','00100','01110'],'2':['01110','10001','00001','00010','00100','01000','11111'],'3':['11110','00001','00001','01110','00001','00001','11110'],'4':['00010','00110','01010','10010','11111','00010','00010'],'5':['11111','10000','10000','11110','00001','00001','11110'],'6':['01110','10000','10000','11110','10001','10001','01110'],'7':['11111','00001','00010','00100','01000','01000','01000'],'8':['01110','10001','10001','01110','10001','10001','01110'],'9':['01110','10001','10001','01111','00001','00001','01110'],'-':['00000','00000','00000','01110','00000','00000','00000'],':':['00000','00100','00100','00000','00100','00100','00000'],'/':['00001','00001','00010','00100','01000','10000','10000'],'+':['00000','00100','00100','11111','00100','00100','00000']}
bg=[[[0]*8 for _ in range(8)] for i in range(256)]
for c,rows in glyph.items():
 tid=ord(c)-32
 for y,line in enumerate(rows):
  for x,pix in enumerate(line):bg[tid][y][x+1]=int(pix)*3
# use 8 patterned walls (4 materials x face lighting), 5 inside positions + 6 partial edges.
def surface(m,d,x,y):
 bright=1+(m%2);typ=m//2
 if typ==0: # long riveted steel
  return (1 if x==0 else 3 if x==1 and m%2 else bright) if d not in(0,3) else (1 if y in(1,6) else 3 if y==2 and m%2 else bright)
 if typ==1:return 1 if ((x+(4 if d%2 else 0))%8==0 or y==7) else (3 if m%2 and y==0 else bright)
 if typ==2:return 3 if d==2 and ((x+y)//3)%2 else 1 if x in(0,4) else bright
 return 3 if (x+y+(d*3))%9<2 else 1 if y in(0,7) else bright
for m in range(8):
 for d in range(11):
  tile=64+11*m+d
  for y in range(8):
   for x in range(8):
    if d<5:c=surface(m,d,x,y)
    elif d<8:c=surface(m,0,x,y) if y>=2*(d-4) else 0
    else:c=surface(m,4,x,y) if y<2*(d-7) else 0
    bg[tile][y][x]=c
for i in range(8):
 for y in range(8):
  for x in range(8):
   bg[152+i][y][x]=1 if (x*9+y*7+i*11)%35<(i//2) else 0
   bg[160+i][y][x]=1 if (x+y*5+i)%19==0 and i>4 else 0
bg[255]=[[3]*8 for _ in range(8)]
# Can use only checked-in sprite names from the supplied WAD. No music lumps are read.
pal=lump(names.index('PLAYPAL'))[:768]
def patch(k):
 b=lump(names.index(k));w,h,xo,yo=struct.unpack_from('<hhhh',b);img=Image.new('RGBA',(w,h));pix=img.load()
 for x in range(w):
  off=struct.unpack_from('<I',b,8+4*x)[0]
  while b[off]!=255:
   y0,length=b[off:off+2]; off+=3
   for j,idx in enumerate(b[off:off+length]):
    if y0+j<h:pix[x,y0+j]=tuple(pal[idx*3:idx*3+3])+(255,)
   off+=length+1
 return img
# Actual user-supplied WAD texture composites, reduced to the NES four-colour tile basis.
def compositetexture(want):
 td=lump(names.index('TEXTURE1'));pd=lump(names.index('PNAMES'));ct=struct.unpack_from('<I',td)[0]
 for i in range(ct):
  off=struct.unpack_from('<I',td,4+i*4)[0];name_,_,w,h,_,pc=struct.unpack_from('<8sIhhIh',td,off)
  if name_.rstrip(b'\0').decode()!=want:continue
  im=Image.new('RGBA',(w,h))
  for j in range(pc):
   x,y,idx,_,_=struct.unpack_from('<hhhhh',td,off+22+10*j)
   pk=pd[4+idx*8:12+idx*8].rstrip(b'\0').decode()
   im.alpha_composite(patch(pk),(x,y))
  return im.convert('RGB')
 raise ValueError(want)
# Representative textures selected by measured original E1M1 wall lengths,
# rather than arbitrary generic steel/brick/computer textures. Preserve
# the WAD's shadows and midtones rather than forcing every texel bright.
for m in range(4):
 im=compositetexture(('STARTAN3','BROWNGRN','COMPTILE','STARGR1')[m]).resize((16,48),Image.Resampling.LANCZOS).convert('L')
 values=sorted(im.getdata())
 levels=[values[len(values)*p//100] for p in (12,49,86)]
 for phase in range(2):
  for band in range(6):
   for y in range(8):
    for x in range(8):
     vv=im.getpixel((8*phase+x,8*band+y))
     bg[64+m*16+phase*8+2+band][y][x]=sum(vv>q for q in levels)
# Shared perspective-distance ceiling/floor samples from original WAD flats.
def flatimg(n):
 raw=lump(names.index(n)); assert len(raw)==4096
 z=Image.new('RGB',(64,64));z.putdata([tuple(pal[i*3:i*3+3]) for i in raw]);return z.convert('L')
for begin,name_,ceiling in ((128,'CEIL3_5',True),(136,'FLOOR4_8',False)):
 im=flatimg(name_)
 v=sorted(im.getdata());low=v[len(v)//5];high=v[len(v)*4//5]
 for band,span in enumerate((64,56,48,40,32,24,16,12)):
  # Each row farther from horizon sees a smaller source footprint.
  off=(band*7)%(65-span);sample=im.crop((off,off,off+span,off+span)).resize((8,8),Image.Resampling.LANCZOS)
  for y in range(8):
   for x in range(8):
    vv=sample.getpixel((x,y))
    # Common dim neutral shade, with restrained material high bits.
    q=1 if vv>low else 0
    if not ceiling and vv>low:q=2 if vv>(low+high)//2 else 1
    if ceiling and band>=5 and vv>high and ((x+y)&1)==0:q=2
    if band<2 and ((x+2*y)&3)==0:q=0
    bg[begin+band][y][x]=q
# Thin front-facing step/riser upholstery, sampled from actual STEP2 flat.
step=flatimg('STEP2').resize((16,8),Image.Resampling.LANCZOS);sv=sorted(step.getdata())
for k in range(8):
 for y in range(8):
  for x in range(8):
   vv=step.getpixel(((x+(k&1)*8)%16,y))
   bg[144+k][y][x]=sum(vv>sv[len(sv)*p//100] for p in (10,50,88))
# Door lintels/supports have their own darker front-facing pattern from
# E1M1's prominent SUPPORT2 material, not the distant wall's texture.
lintel=compositetexture('SUPPORT2').resize((16,8),Image.Resampling.LANCZOS).convert('L')
lv=sorted(lintel.getdata())
for k in range(8):
 for y in range(8):
  for x in range(8):
   vv=lintel.getpixel((x+8*(k&1),y))
   bg[152+k][y][x]=sum(vv>lv[len(lv)*p//100] for p in (12,53,90))
# Menu artwork, not the WAD soundtrack. Converted to eighty 8x8 tiles.
logo=patch('M_DOOM').resize((128,40),Image.Resampling.LANCZOS)
lum=sorted(p[0]*.3+p[1]*.59+p[2]*.11 for p in logo.getdata() if p[3]>128)
for y in range(40):
 for x in range(128):
  r,g,b,a=logo.getpixel((x,y));l=.3*r+.59*g+.11*b
  bg[168+(y//8)*16+x//8][y%8][x%8]=0 if a<100 else 1+int(l>lum[len(lum)*27//100])+int(l>lum[len(lum)*68//100])
# Floor is sampled in world-space at runtime. 16 microtiles represent luminance/
# seam classes from an actual WAD flat, not a screen-space cycling background.
floor_keys=list(range(248,255))+list(range(1,10))
flatname='FLOOR4_8' if 'FLOOR4_8' in names else 'FLOOR0_1'
flat=lump(names.index(flatname));assert len(flat)==4096
floor_img=Image.new('RGB',(64,64));floor_img.putdata([tuple(pal[i*3:i*3+3]) for i in flat]);floor_small=floor_img.convert('L').resize((16,16),Image.Resampling.LANCZOS)
vmin,vmax=floor_small.getextrema()
floor_lut=[floor_keys[min(15,(int(v)-vmin)*15//max(1,vmax-vmin))] for v in floor_small.getdata()]
for k,tid in enumerate(floor_keys):
 span=8+(15-k)*2;off=(k*5)%(65-span)
 patch8=flatimg(flatname).crop((off,off,off+span,off+span)).resize((8,8),Image.Resampling.LANCZOS)
 z=sorted(patch8.getdata());lo=z[10];hi=z[46]
 for y in range(8):
  for x in range(8):
   vv=patch8.getpixel((x,y))
   q=1 if vv>lo else 0
   if vv>(lo+hi)//2:q=2
   if k<=2 and ((x+y)&3)==0:q=0
   bg[tid][y][x]=q
sp=[[[0]*8 for _ in range(8)] for i in range(256)]
sp[0]=[[1]*8 for y in range(8)]
def metasprite(k,base,w,h):
 im=patch(k).resize((w,h),Image.Resampling.LANCZOS)
 lum=sorted([.299*r+.587*g+.114*b for r,g,b,a in im.getdata() if a>=96]);lo=lum[len(lum)*30//100];hi=lum[len(lum)*70//100]
 for y in range(h):
  for x in range(w):
   r,g,b,a=im.getpixel((x,y));l=.299*r+.587*g+.114*b;c=0 if a<96 else (1 if l<lo else 2 if l<hi else 3)
   sp[base+(y//8)*(w//8)+x//8][y%8][x%8]=c
metasprite('PISGA0',1,32,32);metasprite('PISGB0',17,32,32);metasprite('PISFA0',33,16,16)
metasprite('PISGA0',128,48,40);metasprite('PISGB0',158,48,40)
# Original supplied-WAD pickup billboards, bounded four-sprite allocation
# at native 16x16 or single 8x8 distance LOD. Unused actor CHR slots.
for k,name_ in enumerate(('BON1A0','STIMA0','MEDIA0','CLIPA0','AMMOA0')):
 metasprite(name_,192+4*k,16,16)
 metasprite(name_,212+k,8,8)
# Source actors with a wider upper-body LOD. Narrower alternatives
# retain real projected feet when scanline or OAM capacity is limited.
for name_,bases in [('SPOSA1',(40,58,70,78,81)),('POSSA1',(85,103,115,123,0))]:
 for base,(ww,hh) in zip(bases,((24,48),(16,48),(16,32),(8,24),(8,32))):
  if base:metasprite(name_,base,ww,hh)
# Original final death art in four otherwise unused sprite patterns.
metasprite('SPOSL0',188,16,8);metasprite('POSSL0',190,16,8)
for name_,base in [('SPOSB1',217),('POSSB1',235)]:
 metasprite(name_,base,24,48)
# Source pistol/crosshair never shares those actor tile slots.
sp[37]=[[0]*8 for _ in range(8)]
for a,b in ((3,0),(3,1),(0,3),(3,5),(3,6),(5,3),(6,3)):sp[37][b][a]=2
# A separate ordinary 8KiB CHR-ROM bank for the live view allows
# title logo tiles to be reused for more actual texture samples.
# Same sprite pattern table in both banks.
import copy
game=copy.deepcopy(bg)
# Rehome all plane/step/lintel tiles before replacing the wall area.
for i in range(32):game[208+i]=copy.deepcopy(bg[128+i])
for m,name_ in enumerate(('STARTAN3','BROWNGRN','COMPTILE','STARGR1')):
 tex=compositetexture(name_).convert('L');tw,th=tex.size
 values=sorted(tex.getdata());levels=[values[len(values)*p//100] for p in (12,49,86)]
 # Far texture tiles preserve larger coverage; near tiles sample small
 # source neighborhoods, preserving close-up texel magnification
 # rather than repeating the entire compressed material strip.
 far=tex.resize((16,48),Image.Resampling.LANCZOS)
 for phase in range(2):
  for band in range(6):
   t=64+m*12+phase*6+band
   for y in range(8):
    for x in range(8):game[t][y][x]=sum(far.getpixel((phase*8+x,band*8+y))>q for q in levels)
 for phase in range(4):
  for band in range(6):
   sw=max(8,tw//8);sh=max(8,th//12)
   sx=round((phase+.5)*tw/4-sw/2);sy=round((band+.5)*th/6-sh/2)
   sample=Image.new('L',(sw,sh));sample.putdata([tex.getpixel(((sx+x)%tw,(sy+y)%th)) for y in range(sh) for x in range(sw)])
   sample=sample.resize((8,8),Image.Resampling.LANCZOS);t=112+m*24+phase*6+band
   for y in range(8):
    for x in range(8):game[t][y][x]=sum(sample.getpixel((x,y))>q for q in levels)
def planar(tile):
 return bytes(sum(((tile[y][x]>>bit)&1)<<(7-x) for x in range(8)) for bit in (0,1) for y in range(8))
(out/'tiles.chr').write_bytes(b''.join(map(planar,bg+sp)))
(out/'tiles.chr16').write_bytes(b''.join(map(planar,bg+sp+game+sp)))
# Projection: for each column, 5-bit half-height, 3-bit material/light -> sixteen tile IDs.
profiles=bytearray()
for row in range(16):
 for key in range(256):
  top=key>>4;bot=(key&15)+1
  if row<top:shape=0
  elif row>=bot:shape=1
  elif bot<=top:shape=0
  else:shape=2+min(5,(6*(2*(row-top)+1))//(2*(bot-top)))
  profiles.append(shape)
(out/'profiles.bin').write_bytes(profiles)
def emitarr(f,label,arr):
 f.write(label+':\n');arr=list(arr)
 for k in range(0,len(arr),16):f.write('  .byte '+','.join(str(x%256) for x in arr[k:k+16])+'\n')
angles=[t*2*math.pi/256 for t in range(256)]
with (out/'tables.inc').open('w') as f:
 f.write('SPAWNX=%d\nSPAWNFX=%d\nSPAWNY=%d\nSPAWNFY=%d\nSPAWNYAW=%d\nEXITX=%d\nEXITY=%d\nENCOUNT=%d\n'%(px,fx,py,fy,yaw,ex,ey,len(enemies)))
 f.write('.segment "MAPBANK"\n.align 256\nworld: .incbin "map.bin"\n')
 f.write('.segment "PHYSBANK"\nphysics: .incbin "physics.bin"\n')
 f.write('.segment "RODATA"\nrowl: .repeat %d,I\n.byte <(world+I*160)\n.endrepeat\nrowh: .repeat %d,I\n.byte >(world+I*160)\n.endrepeat\n'%(H,H))
 f.write('.segment "PHYSBANK"\n')
 for axis,func in [('x',math.cos),('y',math.sin)]:
  emitarr(f,'mv'+axis,[round(34*func(a)) for a in angles]);emitarr(f,'sg'+axis,[-1 if round(34*func(a))<0 else 0 for a in angles])
 f.write('.segment "RODATA"\n')

 f.write('.align 256\n')
 emitarr(f,'floorH',[int((a+136)//8) for a,b in heightclasses]+[0]*(64-len(heightclasses)))
 emitarr(f,'ceilH',[int((b+136)//8) for a,b in heightclasses]+[0]*(64-len(heightclasses)))
 emitarr(f,'doorH',[(secs[k][0]+136)//8 for k in doors])
 f.write('.segment "GFXBANK"\n')
 for ri,row in enumerate((15,16,17)):
  # Normalized screen-space y to floor intersection with eye height=1 grid unit.
  # Pixel focal length ~192, one 64-WAD-unit repeat per grid cell.
  depth=104.0/((row+.5)*8-72)
  ft='floor'+str(ri)
  for nm,vals in (
    ('U',[128*depth*(math.cos(a)+(31/32)*0.67*math.sin(a)) for a in angles]),
    ('V',[128*depth*(math.sin(a)-(31/32)*0.67*math.cos(a)) for a in angles]),
    ('D',[128*depth*(-2*.67/16)*math.sin(a) for a in angles]),
    ('E',[128*depth*(2*.67/16)*math.cos(a) for a in angles])):
   emitarr(f,ft+nm,[round(v) for v in vals])
 f.write('.align 256\nprojection:\n')
 for sc in range(32):emitarr(f,'project'+str(sc),[max(0,min(16,round(8+(v if v<64 else v-128)*sc/4))) for v in range(128)])
 emitarr(f,'projLo',[(i*128)%256 for i in range(32)])
 f.write('projHi: .repeat 32,I\n.byte >(projection+I*128)\n.endrepeat\n')
 emitarr(f,'floorlut',floor_lut)
 emitarr(f,'shiftr4',[v>>4 for v in range(256)])
 f.write('.segment "RODATA"\n')
 emitarr(f,'rayoff',[round(math.atan((i+.5-16)/24)*256/(2*math.pi)) for i in range(32)])
 emitarr(f,'enSpawnHP',[{9:30,3004:20,3001:60}[t[3]] for t in enemies])
 f.write('.segment "GFXBANK"\n')
 emitarr(f,'enX',[x[0] for x in enemypos]);emitarr(f,'enY',[x[2] for x in enemypos]);emitarr(f,'enQX',[(x[0]*2+x[1]//128)%256 for x in enemypos]);emitarr(f,'enQY',[(x[2]*2+x[3]//128)%256 for x in enemypos]);emitarr(f,'enType',[0 if t[3]==9 else 1 if t[3]==3004 else 2 for t in enemies])
 f.write('.align 256\npolar:\n')
 for y in range(32):emitarr(f,'at'+str(y),[round(math.atan2(y,x)*128/math.pi) for x in range(32)])
 # V1 ray profile tiles are no longer referenced by the native renderer.
(out/'map.txt').write_text('\n'.join(''.join('S' if (i,j)==(px,py) else 'X' if (i,j)==(ex,ey) else 'M' if (i,j) in [(x[0],x[2]) for x in enemypos] else '.' if raw[j*STRIDE+i]<128 else '+' if grid[j*STRIDE+i]>=192 else '#' for i in range(W)) for j in range(H)))
print(json.dumps(dict(stage='E1M1',map_records=dict(vertices=len(vertices),lines=len(lines),things=len(things),sectors=len(secs)),gx=W,gy=H,open=len(seen),exit_nearest=reachable,monsters=len(enemies),doors=len(doors),spawn=[px,fx,py,fy,yaw],exit=[ex,ey],wad_sha256=hashlib.sha256(data).hexdigest())))
