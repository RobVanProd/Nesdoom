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
# Inside/outside of original footprint via even-odd intersections with one-sided boundary.
# WAD units per cell: 64. Single-cell grid cannot resolve some thin geometry.
cell=64;x0=min(x for x,y in vertices)//cell*cell-cell;ytop=math.ceil(max(y for x,y in vertices)/cell)*cell+cell
W=math.ceil((max(x for x,y in vertices)-x0)/cell)+2;H=math.ceil((ytop-min(y for x,y in vertices))/cell)+2
walls=[];doors=[];exitpos=None
for v,w,flags,special,tag,sd1,sd2 in lines:
 a,b=vertices[v],vertices[w]
 if sd2==65535:
  tex=sides[sd1][4].rstrip(b'\0').decode('ascii');walls.append((a,b,tex))
 if special==1: doors.append((a,b))
 if special==11: exitpos=((a[0]+b[0])*.5,(a[1]+b[1])*.5)
def distseg(px,py,a,b):
 ax,ay=a;u=b[0]-ax;v=b[1]-ay;t=max(0,min(1,((px-ax)*u+(py-ay)*v)/max(1,u*u+v*v)))
 return (px-ax-t*u)**2+(py-ay-t*v)**2
def inside(x,y):
 hit=False
 for (a,b,t) in walls:
  if ((a[1]>y)!=(b[1]>y)) and x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]): hit=not hit
 return hit
def getcell(x,y):return int((x-x0)//cell), int((ytop-y)//cell)
def pos(x,y):
 u=(x-x0)/cell;v=(ytop-y)/cell;return (int(u),int(u*256)%256,int(v),int(v*256)%256)
grid=bytearray([128]*(128*H))
for j in range(H):
 for i in range(W):
  x=x0+(i+.5)*cell;y=ytop-(j+.5)*cell
  if inside(x,y):grid[j*128+i]=0
  else:
   t=min(walls,key=lambda a:distseg(x,y,*a[:2]))[2]
   mt=0 if t.startswith(('STARTAN','STARG','STARB')) else 1 if t.startswith(('BROWN','STONE','BRICK')) else 2 if t.startswith(('COMP','TEK','METAL')) else 3
   grid[j*128+i]=128+mt
# Merge opposite faces of each thin Doom door into a single grid strip.
doorcenters=[]
for a,b in doors:
 cx=(a[0]+b[0])/2;cy=(a[1]+b[1])/2
 if any(math.hypot(cx-xx,cy-yy)<48 for xx,yy in doorcenters):continue
 doorcenters.append((cx,cy)); di=len(doorcenters)-1
 for s in range(1,10):
  x=a[0]+s*(b[0]-a[0])/10;y=a[1]+s*(b[1]-a[1])/10;i,j=getcell(x,y)
  if grid[j*128+i]==0:grid[j*128+i]=0xc0+di
p0=next(t for t in things if t[3]==1);px,fx,py,fy=pos(*p0[:2]); yaw=round((-p0[2])%360/360*256)%256
# Exit use is near either side of the original type-11 line; only allowed from walkable cells.
ex,ey=getcell(*exitpos)
enemies=sorted([t for t in things if t[3] in (9,3004,3001) and t[4]&4],key=lambda t:(t[0]-p0[0])**2+(t[1]-p0[1])**2)[:12]
enemypos=[pos(*t[:2]) for t in enemies]
# Ensure the fine-grid converter did not make the start/exit unreachable.
q=[(px,py)];seen=set(q)
for i,j in q:
 for u,v in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
  if 0<=u<W and 0<=v<H and (grid[v*128+u]==0 or grid[v*128+u]>=192) and (u,v) not in seen:seen.add((u,v));q.append((u,v))
reachable=min(abs(i-ex)+abs(j-ey) for i,j in seen);assert reachable<=2
(out/'map.bin').write_bytes(grid)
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
for m in range(8):
 im=compositetexture(('STARTAN3','BROWN1','COMPSTA1','BIGDOOR2')[m//2]).resize((8,40),Image.Resampling.LANCZOS).convert('L')
 l=sorted(im.getdata()); lo,hi=l[len(l)*24//100],l[len(l)*78//100];lo,hi=min(lo,hi-2),max(lo+2,hi)
 def tex(x,y):
  vv=im.getpixel((x,y));q=round(max(0,min(2,(vv-lo)*2/(hi-lo))))
  return min(3,q+1) if m%2 else min(2,q+int((x+y)%4 in (1,2)))
 for d in range(11):
  for y in range(8):
   for x in range(8):
    if d<5: c=tex(x,8*d+y)
    elif d<8:c=tex(x,y) if y>=2*(d-4) else 0
    else:c=tex(x,32+y) if y<2*(d-7) else 0
    bg[64+11*m+d][y][x]=c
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
 for y in range(8):
  for x in range(8):
   d=(x*13+y*19+((x+y)%5)*3)%23
   c=1 if d<3+k//2 else 0
   if k>10 and d<k-10:c=2
   bg[tid][y][x]=c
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
for m,typ in enumerate(('SPOS','POSS','TROO')):
 for sz,(w,h) in enumerate(((8,16),(16,24),(24,32))):
  metasprite(typ+'A1',40+m*24+(0,2,8)[sz],w,h)
sp[120]=[[0]*8 for _ in range(8)]
for a,b in ((3,0),(3,1),(3,5),(3,6),(0,3),(1,3),(5,3),(6,3)):sp[120][b][a]=2
def planar(tile):
 return bytes(sum(((tile[y][x]>>bit)&1)<<(7-x) for x in range(8)) for bit in (0,1) for y in range(8))
(out/'tiles.chr').write_bytes(b''.join(map(planar,bg+sp)))
# Projection: for each column, 5-bit half-height, 3-bit material/light -> sixteen tile IDs.
profiles=bytearray()
for ty in range(16):
 for key in range(256):
  h=(1+(key&31))*2;m=key>>5;a=64-h;b=64+h;y=ty*8
  if y+8<=a: tile=160+(7-ty)
  elif y>=b:tile=152+min(7,ty-8)
  elif a>y:tile=64+m*11+4+(a-y)//2
  elif b<y+8:tile=64+m*11+7+(b-y)//2
  else:
   v=(y+4-a)/(2*h);d=0 if v<.13 else 4 if v>.84 else 3 if .69<v<.77 else 2 if .38<v<.49 else 1
   tile=64+11*m+d
  profiles.append(tile)
(out/'profiles.bin').write_bytes(profiles)
def emitarr(f,label,arr):
 f.write(label+':\n');arr=list(arr)
 for k in range(0,len(arr),16):f.write('  .byte '+','.join(str(x%256) for x in arr[k:k+16])+'\n')
angles=[t*2*math.pi/256 for t in range(256)]
with (out/'tables.inc').open('w') as f:
 f.write('SPAWNX=%d\nSPAWNFX=%d\nSPAWNY=%d\nSPAWNFY=%d\nSPAWNYAW=%d\nEXITX=%d\nEXITY=%d\nENCOUNT=%d\n'%(px,fx,py,fy,yaw,ex,ey,len(enemies)))
 f.write('.align 256\nworld: .incbin "map.bin"\n')
 f.write('rowl: .repeat %d,I\n.byte <(world+I*128)\n.endrepeat\nrowh: .repeat %d,I\n.byte >(world+I*128)\n.endrepeat\n'%(H,H))
 for axis,func in [('x',math.cos),('y',math.sin)]:
  emitarr(f,'mv'+axis,[round(17*func(a)) for a in angles]);emitarr(f,'sg'+axis,[-1 if round(17*func(a))<0 else 0 for a in angles])
  emitarr(f,'abs'+axis,[round(16*abs(func(a))) for a in angles])
 f.write('.align 256\n')
 emitarr(f,'slope',[min(255,round(256*abs(math.sin(a))/(abs(math.cos(a))+abs(math.sin(a))))) for a in angles])
 # initial DDA errors. Use 4 subdivisions, center sampled. Direction signs embedded.
 for axis in (0,1):
  for frac in range(4):
   def comp(a):
    s=abs(math.sin(a))/(abs(math.sin(a))+abs(math.cos(a))); v=(frac+.5)/4
    if axis==0:return int(255*s*((1-v) if math.cos(a)>=0 else v))
    return int(255*(1-s)*(v if math.sin(a)>=0 else (1-v)))
   emitarr(f,('phasex' if axis==0 else 'phasey')+str(frac),[comp(a) for a in angles])
 # 1/8-cell normal distance; index table by absolute directional component.
 f.write('.align 256\nheight:\n')
 for factor in range(17):emitarr(f,'ht'+str(factor),[max(0,min(31,round((173*(factor/16)/(max(1,d)/8))/2)-1)) for d in range(256)])
 for ri,row in enumerate((13,14,15)):
  # Normalized screen-space y to floor intersection with eye height=1 grid unit.
  # Pixel focal length ~192, one 64-WAD-unit repeat per grid cell.
  depth=104.0/((row+.5)*8-64)
  ft='floor'+str(ri)
  for nm,vals in (
    ('U',[256*depth*(math.cos(a)+(15/16)*0.67*math.sin(a)) for a in angles]),
    ('V',[256*depth*(math.sin(a)-(15/16)*0.67*math.cos(a)) for a in angles]),
    ('D',[256*depth*(-2*.67/16)*math.sin(a) for a in angles]),
    ('E',[256*depth*(2*.67/16)*math.cos(a) for a in angles])):
   emitarr(f,ft+nm,[round(v) for v in vals])
 emitarr(f,'floorlut',floor_lut)
 emitarr(f,'shiftr4',[v>>4 for v in range(256)])
 emitarr(f,'rayoff',[round(math.atan((i+.5-16)/24)*256/(2*math.pi)) for i in range(32)])
 emitarr(f,'enX',[x[0] for x in enemypos]);emitarr(f,'enY',[x[2] for x in enemypos]);emitarr(f,'enQX',[(x[0]*4+x[1]//64)%256 for x in enemypos]);emitarr(f,'enQY',[(x[2]*4+x[3]//64)%256 for x in enemypos]);emitarr(f,'enType',[0 if t[3]==9 else 1 if t[3]==3004 else 2 for t in enemies])
 f.write('.align 256\npolar:\n')
 for y in range(32):emitarr(f,'at'+str(y),[round(math.atan2(y,x)*128/math.pi) for x in range(32)])
 f.write('.align 256\nprofiles: .incbin "profiles.bin"\n')
(out/'map.txt').write_text('\n'.join(''.join('S' if (i,j)==(px,py) else 'X' if (i,j)==(ex,ey) else 'M' if (i,j) in [(x[0],x[2]) for x in enemypos] else '.' if grid[j*128+i]==0 else '+' if grid[j*128+i]>=192 else '#' for i in range(W)) for j in range(H)))
print(json.dumps(dict(stage='E1M1',map_records=dict(vertices=len(vertices),lines=len(lines),things=len(things),sectors=len(secs)),gx=W,gy=H,open=len(seen),exit_nearest=reachable,monsters=len(enemies),doors=len(doorcenters),spawn=[px,fx,py,fy,yaw],exit=[ex,ey],wad_sha256=hashlib.sha256(data).hexdigest())))
