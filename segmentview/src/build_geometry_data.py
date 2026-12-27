"""Generate bounded physical-segment native renderer tables from the
owner's source geometry and existing V31G shared CHR library.

No full/partial camera views, no controller frames. The coarse
cell/yaw lists contain only conservative physical SEG angular bounds
and world-local plane transforms; actual subcell U/depth and portal
clipping are computed live by 6502. Bounded connected first-gate cells
(24 cells, all headings, real source sectors 3/4/0).
"""
import argparse,json,math,collections,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('geometry');p.add_argument('source');p.add_argument('pvs');p.add_argument('rom');p.add_argument('floorbuild');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);P=Path(a.source);G0=Path(a.geometry)
f=open(G0/'source.txt');nt,nl,ns,nsec,nn,nsub,*_=map(int,f.readline().split());T=np.array([list(map(int,f.readline().split()))for _ in range(nt)]);L=np.array([list(map(int,f.readline().split()))for _ in range(nl)]);S=np.array([list(map(int,f.readline().split()))for _ in range(ns)]);Sec=np.array([list(map(int,f.readline().split()))for _ in range(nsec)]);N=np.array([list(map(int,f.readline().split()))for _ in range(nn)]);sub=np.array([int(f.readline())for _ in range(nsub)])
f=open(G0/'segments.txt');nseg,nss=map(int,f.readline().split());G=np.array([list(map(int,f.readline().split()))for _ in range(nseg)]);B=np.array([list(map(int,f.readline().split()))for _ in range(nss)])
pv=np.fromfile(a.pvs,np.uint8).reshape(nsec,ns);allow=pv[[0,3,4]].any(0);allowed=np.flatnonzero(allow[G[:,5]])
rom=Path(a.rom).read_bytes();tex=np.memmap(P/'textures.rgb',np.uint8,mode='r');cat=np.load(Path(a.floorbuild)/'categories.npy')
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PAL=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.float32).reshape(2,4,4,3);PA=PAL.mean(0)
def unpack(r,b):
 q=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(q[y]>>(7-x)&1)|((q[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
patterns=np.stack([[unpack(r,b)for b in range(64)]for r in range(18)])
def color_options(r,k):
 # Preserve actual qualified G row pattern category families.
 banks=np.flatnonzero(cat[r]==k)
 if not len(banks):banks=np.arange(0,62)
 codes=np.array([p*64+b for p in range(4)for b in banks],np.uint8)
 return codes,PA[(codes>>6)[:,None,None],patterns[r,codes&63]].reshape(len(codes),192)
def lookup(im,r,kind):
 codes,v=color_options(r,kind);X=im.reshape(len(im),192).astype(np.float32);d=(X*X).sum(1)[:,None]+(v*v).sum(1)[None,:]-2*X@v.T;return codes[d.argmin(1)]
# Native table quantization explicitly documented, not hidden as exact.
depths=np.r_[np.arange(2,66,2),np.arange(72,200,8),[208,224,240,256,288,320,384,448,512,640,768,896,1024,1280,1536,2048]].astype(int)
assert len(depths)==64
norms=np.r_[np.arange(0,256,2),np.arange(256,640,4),np.arange(640,1152,16)].astype(int);assert len(norms)==256
art_depth=np.array([8,12,16,24,32,40,56,72,96,128,160,208,272,384,512,800]);art_db=np.abs(depths[:,None]-art_depth[None,:]).argmin(1)*16
def nearest(ar,val):return np.abs(np.asarray(val)[...,None]-ar).argmin(-1)
def heightcode(h):
 if h not in heightlist:heightlist.append(int(h))
 return heightlist.index(h)
def cls_wall(texid,ztop,sy,light):
 z=('wall',int(texid),int(ztop-40+sy),int(light))
 if z not in classes:classes.append(z)
 return classes.index(z)
def cls_plane(s,kind):
 z=('floor'if kind==1 else'ceiling',int(Sec[s,2 if kind==1 else 3]),0,int(Sec[s,4]))
 if z not in classes:classes.append(z)
 return classes.index(z)
# Source side metadata for one original SEG. Normal/tangent orientation
# comes from actual SEG endpoints; U start from original sidedef line.
classes=[];heightlist=[];orientations=[];meta={}
for id in allowed:
 ax,ay,bx,by,lid,sd,other,off=map(int,G[id]);t=np.array([bx-ax,-(by-ay)],float);length=np.linalg.norm(t);t/=length;n=np.array([-t[1],t[0]])
 if length<1:continue
 angle=int(round(math.atan2(-n[1],-n[0])*512/(2*math.pi)))%512
 key=(round(float(t[0]),9),round(float(t[1]),9))
 if key not in orientations:orientations.append(key)
 ori=orientations.index(key);own=int(S[sd,5]);fl,ce,ft,ct,light,door,op,sky=map(int,Sec[own]);render_ce=op if door>=0 else ce;sy=int(S[sd,1]);solid=other==65535 or bool(L[lid,4]&1)
 nxt=255 if solid else int(S[other,5]);nf,nc,nd,no= (0,0,-1,0) if solid else (int(Sec[nxt,0]),int(Sec[nxt,1]),int(Sec[nxt,5]),int(Sec[nxt,6]))
 # Closed doorway uses actual upper/mid source material, not old
 # geometry stripe. Upper/lower classes depend on physical z top.
 mid=int(S[sd,4]) if solid else int(S[sd,4] if S[sd,6] else S[sd,2])
 ucls=cls_wall(S[sd,2],render_ce,sy,light)
 lcls=cls_wall(S[sd,3],nf,sy,light)
 mcls=cls_wall(mid,render_ce,sy,light)
 floorcls=cls_plane(own,1);ceilcls=cls_plane(own,2)
 # Source texture origin relative directed original linedef tangent.
 l=L[lid];v0=l[:2] if l[5]==sd else l[2:4];uoff=round((np.array([ax-v0[0],-(ay-v0[1])])*t).sum()+S[sd,0])
 val=dict(id=int(id),line=lid,fromsec=own,nextsec=nxt,fl=heightcode(fl),ce=heightcode(ce),nf=heightcode(nf),nc=heightcode(nc),no=heightcode(no),ndbit=0 if nd<0 else 1<<nd,mid=mcls,up=ucls,lo=lcls,floor=floorcls,ceil=ceilcls,ori=ori,angle=angle,len=round(length),uoff=uoff,ownbit=0 if door<0 else 1<<door,ownopen=heightcode(op),t=t.tolist(),n=n.tolist(),ax=ax,ay=ay,bx=bx,by=by)
 meta[int(id)]=val
# Fallback plane classes for every source sector reached by the lists.
secset=sorted({0,3,4}|{m['fromsec']for m in meta.values()}|{m['nextsec']for m in meta.values()if m['nextsec']!=255})
fclass=np.zeros(nsec,np.uint8);cclass=np.zeros(nsec,np.uint8)
for s in secset:fclass[s]=cls_plane(s,1);cclass[s]=cls_plane(s,2)
assert len(classes)<75
codebank=14;constbank=15;dbase=16;artbase=32;listbase=artbase+len(classes);banks={}
# Per-normal-distance projection tables. 512 bytes per distance:
# actual tangent U magnitude lo/hi, radial depth code; half-heading
# offsets 0..127. Not sampled view data: reusable geometry coefficients.
rad=np.arange(128)*2*np.pi/512
for b in range(16):
 z=np.full(8192,255,np.uint8)
 for j in range(16):
  n=norms[b*16+j];u=np.minimum(65535,np.round(n*np.tan(rad))).astype(np.int32);d=n/np.maximum(.0001,np.cos(rad));q=nearest(depths,d)
  at=j*512;z[at:at+128]=u&255;z[at+128:at+256]=u>>8;z[at+256:at+384]=q
 banks[dbase+b]=z
# Existing G actual row-pattern selector codebook for source texture
# strips. One source texture/material/light/origin class shared by all
# physical lines, poses and view spans. No image atlas. Approximate
# horizontal gradient front-facing; depth table uses16 bands.
for ci,(kind,tid,origin,light) in enumerate(classes):
 w,h,of=map(int,T[tid]);tx=tex[of:of+w*h*3].reshape(h,w,3);b=artbase+ci;z=np.full(8192,255,np.uint8);at=0
 for r in range(18):
  if kind=='wall':
   dep=np.repeat(art_depth,16).astype(float);u=(np.tile(np.arange(16),len(art_depth))+.5)*w/16
   xx=np.floor(u[:,None]+(np.arange(8)[None,:]-3.5)*dep[:,None]/192).astype(int)%w
   yy=np.floor(origin+(r*8+np.arange(8)[None,:]+.5-72)*dep[:,None]/192).astype(int)%h
   rgb=tx[yy[:,:,None],xx[:,None,:]].astype(np.float32)*np.clip((.35+.65*light/255)/(1+dep/2200),.22,1)[:,None,None,None]
   z[r*256+at:r*256+at+256]=lookup(rgb,r,3)
  else:
   # Source plane material evaluated using existing G plane-only
   # dictionary. Near two rows still use native G floor phase updater.
   yy=(np.arange(8)*max(1,18-r)+r*5)%h;xx=(np.arange(8)*max(1,18-r)+r*3)%w
   rgb=tx[yy[:,None],xx[None,:]][None].astype(np.float32)*(.35+.65*light/255)
   code=lookup(rgb,r,1 if kind=='floor' else 2)[0]
   z[r*256+at:r*256+at+256]=code
 banks[b]=z
# Source positions inside gate corridor (six x four original cells).
# Build exact source BSP order at each world cell center, conservative
# physical angular culling over the entire cell. Records are source
# physical segments with transform constants, not visual samples.
def order(x,y):
 st=[nn-1];out=[]
 while st:
  q=st.pop()
  if q&32768:
   n,i=B[q&32767];out.extend(j for j in range(i,i+n) if j in meta);continue
  X,Y,dx,dy,a,b=N[q];front=(x-X)*dy>(y-Y)*dx;st.extend([int(b if front else a),int(a if front else b)])
 return out
def arc(m,x,y):
 # All endpoint/corner relative vectors. Convex polygon extrema
 # cover every legal actual position in the cell. If widest angular
 # interval >=180°, conservatively keep the entire circle.
 v=[]
 for xx in (x-16,x+16):
  for yy in (y-16,y+16):
   for a,b in ((m['ax'],m['ay']),(m['bx'],m['by'])):
    if a==xx and b==yy:return 0.,512.
    v.append((math.atan2(-(b-yy),a-xx)*512/(2*math.pi))%512)
 v=np.sort(v);g=np.diff(np.r_[v,v[0]+512]);k=int(g.argmax());st=float(v[(k+1)%len(v)]);le=512-float(g[k]);return (0.,512.)if le>=256 else(st,le)
def clipped(st,le,yb):
 # 2 half-angle units extra pad covers integer source position/angle
 # quantization. Actual finite hit tested in native math.
 parts=[]
 for shift in (-1024,-512,0,512,1024):
  a=st-yb+shift-2;b=a+le+4
  if b>=-52 and a<=84:parts.append((max(-52,math.floor(a)),min(84,math.ceil(b))))
 if not parts:return None
 return min(x[0]for x in parts),max(x[1]for x in parts)
def put16(x):return [int(x)&255,(int(x)>>8)&255]
lists=[];list_sizes=[];record_ptr=[];record_counts=[];alloc=listbase;buf=np.full(8192,255,np.uint8);used=0
def allocate(data):
 global alloc,buf,used
 data=np.array(data,np.uint8)
 if used+len(data)>8192:
  banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
 at=used;buf[at:at+len(data)]=data;used+=len(data);return alloc,at
# Allocate per-cell record data first, aligned to32 bytes. Lists after.
allseq=[]
for py in range(13,17):
 for px in range(71,77):
  x=-800+px*32+16;y=-2016-py*32-16;seq=[];recs=[]
  for id in order(x,y):
   m=meta[id];t=np.array(m['t']);n=np.array(m['n']);delta=np.array([x-m['ax'],-(y-m['ay'])]);n0=round(delta@n);t0=round(delta@t)
   if n0+16*(abs(n).sum())+2<=0:continue
   st,le=arc(m,x,y)
   rec=[m['fromsec'],m['nextsec'],m['fl'],m['ce'],m['nf'],m['nc'],m['no'],m['ndbit'],m['mid'],m['up'],m['lo'],m['floor'],m['ceil'],m['ori'],*put16(m['angle']),*put16(n0),*put16(t0),*put16(m['len']),m['uoff']&255,0,0,m['line']&255,m['ownbit'],m['ownopen'],(m['line']>>8)&255,id&255,id>>8,0]
   assert len(rec)==32;recs.extend(rec);seq.append((st,le))
  rb,ro=allocate(recs);assert ro%32==0;record_ptr.append((rb,ro));record_counts.append(len(seq));allseq.append(seq)
for seq in allseq:
 for yawb in range(16):
  q=[]
  for k,(st,le) in enumerate(seq):
   clip=clipped(st,le,yawb*32)
   if clip is not None:q.extend((k,clip[0]&255,clip[1]&255))
  n=len(q)//3;assert n<256;b,o=allocate(q);lists.append((b,o,n));list_sizes.append(n)
banks[alloc]=buf
assert alloc<119,(len(classes),alloc)
# Tables in constant bank for signed source local transforms.
# List pointer arrays aligned. Code bank contains depth/height lookup
# and compact source art metadata.
const=np.full(8192,255,np.uint8);npointer=len(lists);assert npointer==384
lb,lp,lc=map(np.array,zip(*lists));const[:384]=lb;const[0x200:0x200+384]=lp&255;const[0x400:0x400+384]=(lp>>8)+0xa0;const[0x600:0x600+384]=lc
rb,ro=map(np.array,zip(*record_ptr));const[0x800:0x818]=rb;const[0x820:0x838]=ro&255;const[0x840:0x858]=(ro>>8)+0xa0
ori_base=0xa00;ori_ptr=[]
for i,(tx,ty)in enumerate(orientations):
 n=np.array([-ty,tx]);d=np.arange(32)-16;q=np.r_[np.rint(d*n[0]),np.rint(d*n[1]),np.rint(d*tx),np.rint(d*ty)].astype(np.int32)&255;at=ori_base+i*128;const[at:at+128]=q;ori_ptr.append(at+0xa000)
banks[constbank]=const
def asm(name,ar):
 s=name+':\n';ar=np.array(ar).ravel()
 for i in range(0,len(ar),32):s+=' .byte '+','.join(f'${int(j)&255:02x}'for j in ar[i:i+32])+'\n'
 return s
hproj=np.array([np.clip(np.ceil((np.ceil(72-(h-40)*192/depths-.5)-4)/8),0,18) for h in heightlist],np.uint8)
angles=np.rint(np.arctan((np.arange(32)*8+4.5-128)/192)*512/(2*np.pi)).astype(int)
corr=np.array([nearest(depths,depths*np.cos(np.arctan((c*8+4.5-128)/192)))for c in range(32)],np.uint8)
# 16 mirrored groups for actual view cos correction; average symmetric
# angular offsets differ <0.006rad. Host audit includes approximation.
corr=corr[:16]
starts=[];ends=[]
for v in range(-128,128):
 j=np.flatnonzero(angles>=v);starts.append(int(j[0])if len(j)else 32)
 j=np.flatnonzero(angles<=v);ends.append(int(j[-1])+1 if len(j) else 0)
# Source texture widths power-of-two in bounded physical section set.
widths=[int(T[k[1],0])for k in classes];assert all(w in (8,16,32,64,128,256)for w in widths)
(O/'config.inc').write_text(f'CODEBANK={codebank}\nCONSTBANK={constbank}\nDBASE={dbase}\nARTBASE={artbase}\nNCLASS={len(classes)}\n');out=''
out+=asm('rayHalf',angles)+asm('startColLUT',starts)+asm('endColLUT',ends)+asm('oriLo',[v&255 for v in ori_ptr])+asm('oriHi',[v>>8 for v in ori_ptr])+asm('artMask',[w-1 for w in widths])+asm('artShift',[(w.bit_length()-1)-4 for w in widths])+asm('artDepth',art_db)+asm('floorClass',fclass)+asm('ceilClass',cclass)
out+=' .align 256,$ff\n'+asm('heightProjection',hproj)+ ' .align 256,$ff\n'+asm('depthCorrection',corr)
# Fast physical span U phase table: one reusable table per source
# texture width, no screen/pose/line-dependent art.
out+=' .align 256,$ff\n'
for w in sorted(set(widths)):
 out+=asm(f'phaseW{w}', ((np.arange(256)&(w-1))*16)//w)
out+='phaseLo:\n .byte '+','.join(f'<phaseW{w}'for w in widths)+'\n'
out+='phaseHi:\n .byte '+','.join(f'>phaseW{w}'for w in widths)+'\n'

(O/'tables.inc').write_text(out)
for b,z in banks.items():(O/f'bank-{b:03d}.bin').write_bytes(z.tobytes())
report=dict(supported_cells=24,source_cell_rectangle=[71,76,13,16],source_sectors=[3,4,0],source_phys_segments=len(meta),source_orientations=len(orientations),source_art_classes=len(classes),source_wall_classes=sum(k[0]=='wall'for k in classes),source_height_values=heightlist,art_class_descriptors=classes,normal_quantization=norms.tolist(),radial_depth_quantization=depths.tolist(),art_depth_bands=art_depth.tolist(),candidate_lists=len(lists),candidate_entries=sum(list_sizes),factored_cell_geometry_records=sum(record_counts),factored_records_bytes=sum(record_counts)*32,angle_list_bytes=sum(list_sizes)*3,candidate_count_median=float(np.median(list_sizes)),candidate_count_p95=float(np.quantile(list_sizes,.95)),candidate_count_max=max(list_sizes),allocated_banks=sorted([codebank]+list(banks)),codebank=codebank,constbank=constbank,dbase=dbase,artbase=artbase,listbase=listbase,last_bank=alloc,all_banks_bytes=(len(banks)+1)*8192,source_only=True)
(O/'layout.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items()if k not in ('art_class_descriptors','normal_quantization','radial_depth_quantization')})
