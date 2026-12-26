"""Independent geometry-only software reference from supplied DOOM1.WAD.
Not console output. Render actual source-linedef portals and sample owner
textures on matched source-space positions. Never loads audio/music lumps.
"""
import struct,math,zipfile,csv,json,argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import numpy as np
class Wad:
 def __init__(self,p):
  b=Path(p).read_bytes()
  if b.startswith(b'PK'):
   with zipfile.ZipFile(p) as z:b=z.read(next(n for n in z.namelist() if n.upper().endswith('DOOM1.WAD')))
  _,n,o=struct.unpack_from('<4sII',b);d=[struct.unpack_from('<II8s',b,o+i*16) for i in range(n)];self.lumps={k.rstrip(b'\0').decode().upper():b[o:o+n] for o,n,k in d}
  i=next(i for i,a in enumerate(d) if a[2].startswith(b'E1M1'));self.map={k.rstrip(b'\0').decode():b[o:o+n] for o,n,k in d[i+1:i+11]}
  def rec(k,f):return list(struct.iter_unpack(f,self.map[k]))
  self.vertices=rec('VERTEXES','<hh');self.lines=rec('LINEDEFS','<7H');self.sides=rec('SIDEDEFS','<hh8s8s8sH');self.secs=rec('SECTORS','<hh8s8shhh');self.nodes=rec('NODES','<hhhhhhhhhhhhHH');self.subs=rec('SSECTORS','<HH');self.segs=rec('SEGS','<6H')
  self.texdir={}
  t=self.lumps['TEXTURE1']
  for i in range(struct.unpack_from('<I',t)[0]):
   o=struct.unpack_from('<I',t,4+i*4)[0];k,_,w,h,_,n=struct.unpack_from('<8sIhhIh',t,o);self.texdir[k.rstrip(b'\0')]=(w,h,[struct.unpack_from('<hhhhh',t,o+22+10*j) for j in range(n)])
  self.wall_texture_names=sorted(self.texdir);self.wall_texture_ids={k:i for i,k in enumerate(self.wall_texture_names)}
  self.palette=np.frombuffer(self.lumps['PLAYPAL'][:768],dtype=np.uint8).reshape(256,3)
  self.doors=[]
  for a,b,flags,sp,tag,s1,s2 in self.lines:
   if sp!=1 or s2==65535:continue
   k=next((self.sides[s][-1] for s in (s1,s2) if self.secs[self.sides[s][-1]][0]==self.secs[self.sides[s][-1]][1]),None)
   if k is not None and k not in self.doors:self.doors.append(k)
  self.doorceil={}
  for k in self.doors:
   adjacent=[self.secs[self.sides[j][-1]][1] for a,b,fl,sp,tag,s1,s2 in self.lines if s2!=65535 for i,j in ((s1,s2),(s2,s1)) if self.sides[i][-1]==k and self.sides[j][-1]!=k and self.secs[self.sides[j][-1]][1]>self.secs[self.sides[j][-1]][0]]
   self.doorceil[k]=min(adjacent)-4
 def sector(self,x,y):
  q=len(self.nodes)-1
  while not(q&32768):
   nx,ny,dx,dy,*bb,a,b=self.nodes[q];q=a if (x-nx)*dy>(y-ny)*dx else b
  _,seg=self.subs[q&32767];_,_,_,lid,side,_=self.segs[seg];return self.sides[self.lines[lid][5+side]][-1]
 def heights(self,s,doors):
  a,b,*_=self.secs[s]
  if s in self.doors and doors&(1<<self.doors.index(s)):b=self.doorceil[s]
  return a,b
 @lru_cache(None)
 def flat(self,k):
  data=self.lumps[k.rstrip(b'\0').decode()]
  if len(data)!=4096:return np.zeros((64,64,3),dtype=np.uint8)
  return self.palette[np.frombuffer(data,dtype=np.uint8)].reshape(64,64,3)
 @lru_cache(None)
 def texture(self,k):
  k=k.rstrip(b'\0')
  if k not in self.texdir:k=b'BROWNGRN'
  w,h,patches=self.texdir[k];im=np.zeros((h,w,3),dtype=np.uint8);pn=self.lumps['PNAMES']
  for ox,oy,idx,_,_ in patches:
   p=self.lumps[pn[4+idx*8:12+idx*8].rstrip(b'\0').decode().upper()];pw,ph,_,_=struct.unpack_from('<hhhh',p)
   for x in range(pw):
    if not 0<=x+ox<w:continue
    off=struct.unpack_from('<I',p,8+4*x)[0]
    while p[off]!=255:
     y0,len_=p[off:off+2];off+=3
     for j,z in enumerate(p[off:off+len_]):
      y=oy+y0+j
      if 0<=y<h:im[y,x+ox]=self.palette[z]
     off+=len_+1
  return im
 def view(self,x,y,yaw,doors,width=256,height=128,angles=None,center_sample=False):
  start=self.sector(x,y);eye=self.heights(start,doors)[0]+40;focal=192.0;horizon=height/2
  pix=np.zeros((height,width,3),dtype=np.uint8); mask=np.zeros((height,width),np.uint8); depth=np.full((height,width),np.inf); plane_sectors=np.full((height,width),-1,np.int16);wall_tex=np.full((height,width),-1,np.int16)
  ang=-yaw*2*math.pi/256
  def cross(ax,ay,bx,by):return ax*by-ay*bx
  for col in range(width):
   if angles is None:
    u=(col+.5-width/2)/focal;rx=math.cos(ang)+math.sin(ang)*u;ry=math.sin(ang)-math.cos(ang)*u
   else:
    t=-((yaw+angles[col])%256)*2*math.pi/256;rx=math.cos(t);ry=math.sin(t)
   events=[]
   # Pixel at row r has source z=eye + (horizon-r-.5)*distance/focal.
   # In the supplied ray-angle mode distance is along the ray, matching
   # the NES's normal-distance projection. Standard perspective otherwise.
   for no,(a,b,flags,sp,tag,s1,s2) in enumerate(self.lines):
    ax,ay=self.vertices[a];bx,by=self.vertices[b];vx,vy=bx-ax,by-ay;den=cross(rx,ry,vx,vy)
    if abs(den)<1e-12:continue
    t=cross(ax-x,ay-y,vx,vy)/den;v=cross(ax-x,ay-y,rx,ry)/den
    if t>.001 and 0<=v<=1:events.append((t,v,no))
   events.sort();sec=start;low=0;high=height;prev=0.0
   def light(s,d):return max(.22,min(1.0,(.35+.65*self.secs[s][4]/255)/(1+d/2200)))
   def put_plane(r,s,plane):
    h=self.heights(s,doors)[0 if plane==1 else 1]
    den=horizon-r-.5
    dist=(h-eye)*focal/den if abs(den)>1e-9 else 1e7
    dist=max(0,dist);xx=int(math.floor(x+rx*dist))&63;yy=int(math.floor(y+ry*dist))&63
    key=self.secs[s][2 if plane==1 else 3]
    if key.startswith(b'F_SKY'):
     tex=self.texture(b'SKY1');color=tex[int(2*r)%tex.shape[0],int((-ang%(2*math.pi))*tex.shape[1]/(2*math.pi)+col)%tex.shape[1]];fac=1
    else:color=self.flat(key)[yy,xx];fac=light(s,dist)
    pix[r,col]=(color*fac).astype(np.uint8);mask[r,col]=plane;depth[r,col]=dist;plane_sectors[r,col]=s
   def put_wall(r,t,v,l,sid,name,topz):
    a,b,*_=l;tex=self.texture(name);sx,sy,*_=self.sides[sid];length=math.dist(self.vertices[a],self.vertices[b]);u=int(v*length+sx)%tex.shape[1]
    z=eye+(horizon-r-.5)*t/focal;vv=int(topz-z+sy)%tex.shape[0];pix[r,col]=(tex[vv,u]*light(sec,t)).astype(np.uint8);mask[r,col]=3;depth[r,col]=t;plane_sectors[r,col]=-1;wall_tex[r,col]=self.wall_texture_ids.get(name.rstrip(b'\0'),self.wall_texture_ids.get(b'BROWNGRN',-1))
   for t,v,no in events:
    if low>=high:break
    l=self.lines[no];a,b,flags,sp,tag,s1,s2=l
    if self.sides[s1][-1]==sec:sid=s1;other=s2
    elif s2!=65535 and self.sides[s2][-1]==sec:sid=s2;other=s1;v=1-v
    else:continue
    fl,ce=self.heights(sec,doors)
    top=int(math.ceil(horizon-(ce-eye)*focal/t-.5));bot=int(math.ceil(horizon-(fl-eye)*focal/t-.5))
    lt=max(low,min(high,top));hb=max(lt,min(high,bot))
    for r in range(low,lt):put_plane(r,sec,2)
    for r in range(hb,high):put_plane(r,sec,1)
    low,high=lt,hb
    if other==65535 or flags&1:
     for r in range(low,high):put_wall(r,t,v,l,sid,self.sides[sid][4],ce)
     low=high;break
    nxt=self.sides[other][-1];nf,nc=self.heights(nxt,doors)
    # Actual upper and lower portal walls. Solid door spans the opening.
    nt=int(math.ceil(horizon-(nc-eye)*focal/t-.5));nb=int(math.ceil(horizon-(nf-eye)*focal/t-.5))
    l2=max(low,min(high,nt));h2=max(l2,min(high,nb))
    if nc<=nf:
     name=self.sides[sid][2]
     if name.startswith(b'-'):name=self.sides[sid][4]
     for r in range(low,high):put_wall(r,t,v,l,sid,name,ce)
     low=high;break
    for r in range(low,l2):put_wall(r,t,v,l,sid,self.sides[sid][2],ce)
    for r in range(h2,high):put_wall(r,t,v,l,sid,self.sides[sid][3],nf)
    low,high=l2,h2;sec=nxt;prev=t
   for r in range(low,high):put_plane(r,sec,1 if r>=horizon else 2)
  self.last_plane_sectors=plane_sectors;self.last_wall_textures=wall_tex
  return pix,mask,depth
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('trace');p.add_argument('out');p.add_argument('--frames',nargs='+',type=int,required=True);a=p.parse_args();o=Path(a.out);o.mkdir(exist_ok=True,parents=True);w=Wad(a.wad);g=json.load(open(a.layout));rows=list(csv.DictReader(open(a.trace)))
 for i in a.frames:
  r=rows[i];x=g['origin'][0]+int(r['x'])/256*g['cell'];y=g['origin'][1]-int(r['y'])/256*g['cell'];yaw=int(r['yaw']);doors=int(r['doors'])
  im,mask,depth=w.view(x,y,yaw,doors);Image.fromarray(im).save(o/f'{i}-source.png')
  # Actual wall/plane category mask, not an emulator screenshot.
  colors=np.array([[0,0,0],[81,130,94],[62,98,140],[194,141,78]],dtype=np.uint8)
  Image.fromarray(colors[mask]).save(o/f'{i}-mask.png')
