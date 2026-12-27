"""Vectorized offline source-view compiler; independent scalar oracle
is verify/source_view.py. No soundtrack or DOS code execution."""
import numpy as np,math
from source_view import Wad
class FastWad(Wad):
 def __init__(self,p):
  super().__init__(p);a=np.asarray(self.vertices,dtype=np.float64);i=np.asarray(self.lines);self.A=a[i[:,0]];self.D=a[i[:,1]]-self.A
 def view_radial(self,x,y,doors=0,headings=128,height=144):
  width=headings*8; yaw=0
  start=self.sector(x,y);eye=self.heights(start,doors)[0]+40;focal=192.;horizon=height/2
  pix=np.zeros((height,width,3),np.uint8);mask=np.zeros((height,width),np.uint8);depth=np.full((height,width),np.inf)
  ang=-yaw*2*math.pi/256;u=(np.arange(width,dtype=np.float64)+.5-width/2)/focal
  theta=-np.repeat(np.arange(headings)*2*math.pi/headings,8);u=(np.tile(np.arange(8)+.5-4,headings))/focal
  RX=np.cos(theta)+np.sin(theta)*u;RY=np.sin(theta)-np.cos(theta)*u
  A=self.A-np.array([x,y]);D=self.D
  den=RX[:,None]*D[None,:,1]-RY[:,None]*D[None,:,0]
  valid=np.abs(den)>=1e-12;safe=np.where(valid,den,1.)
  TT=(A[:,0]*D[:,1]-A[:,1]*D[:,0])[None,:]/safe
  VV=(A[None,:,0]*RY[:,None]-A[None,:,1]*RX[:,None])/safe
  valid&=(TT>.001)&(VV>=0)&(VV<=1)
  ranges=np.arange(height,dtype=np.float64);rowDen=horizon-ranges-.5
  H=[self.heights(s,doors)for s in range(len(self.secs))]
  def light(s,d):return np.clip((.35+.65*self.secs[s][4]/255)/(1+d/2200),.22,1.)
  for col in range(width):
   rx=RX[col];ry=RY[col];ix=np.flatnonzero(valid[col]);events=sorted((float(TT[col,n]),float(VV[col,n]),int(n))for n in ix)
   sec=start;low=0;high=height
   def put_plane(r0,r1,s,plane):
    if r1<=r0:return
    r=ranges[r0:r1];h=H[s][0 if plane==1 else 1];di=np.maximum(0,(h-eye)*focal/rowDen[r0:r1]);xx=np.floor(x+rx*di).astype(np.int64)&63;yy=np.floor(y+ry*di).astype(np.int64)&63
    key=self.secs[s][2 if plane==1 else 3]
    if key.startswith(b'F_SKY'):
     tex=self.texture(b'SKY1');color=tex[(2*r).astype(int)%tex.shape[0],int((-ang%(2*math.pi))*tex.shape[1]/(2*math.pi)+col)%tex.shape[1]];fac=1.
    else:color=self.flat(key)[yy,xx];fac=light(s,di)[:,None]
    pix[r0:r1,col]=(color*fac).astype(np.uint8);mask[r0:r1,col]=plane;depth[r0:r1,col]=di
   def put_wall(r0,r1,t,v,l,sid,name,topz):
    if r1<=r0:return
    a,b,*_=l;tex=self.texture(name);sx,sy,*_=self.sides[sid];length=math.dist(self.vertices[a],self.vertices[b]);uu=int(v*length+sx)%tex.shape[1]
    zz=eye+rowDen[r0:r1]*t/focal;vv=(topz-zz+sy).astype(np.int64)%tex.shape[0]
    pix[r0:r1,col]=(tex[vv,uu]*float(light(sec,t))).astype(np.uint8);mask[r0:r1,col]=3;depth[r0:r1,col]=t
   for t,v,no in events:
    if low>=high:break
    l=self.lines[no];a,b,flags,sp,tag,s1,s2=l
    if self.sides[s1][-1]==sec:sid=s1;other=s2
    elif s2!=65535 and self.sides[s2][-1]==sec:sid=s2;other=s1;v=1-v
    else:continue
    fl,ce=H[sec];top=int(math.ceil(horizon-(ce-eye)*focal/t-.5));bot=int(math.ceil(horizon-(fl-eye)*focal/t-.5));lt=max(low,min(high,top));hb=max(lt,min(high,bot))
    put_plane(low,lt,sec,2);put_plane(hb,high,sec,1);low,high=lt,hb
    if other==65535 or flags&1:put_wall(low,high,t,v,l,sid,self.sides[sid][4],ce);low=high;break
    nxt=self.sides[other][-1];nf,nc=H[nxt];nt=int(math.ceil(horizon-(nc-eye)*focal/t-.5));nb=int(math.ceil(horizon-(nf-eye)*focal/t-.5));l2=max(low,min(high,nt));h2=max(l2,min(high,nb))
    if nc<=nf:
     name=self.sides[sid][2]
     if name.startswith(b'-'):name=self.sides[sid][4]
     put_wall(low,high,t,v,l,sid,name,ce);low=high;break
    put_wall(low,l2,t,v,l,sid,self.sides[sid][2],ce);put_wall(h2,high,t,v,l,sid,self.sides[sid][3],nf)
    low,high=l2,h2;sec=nxt
   mid=max(low,min(high,int(math.ceil(horizon))))
   put_plane(low,mid,sec,2);put_plane(mid,high,sec,1)
  return pix,mask,depth
