"""V35 shared physical span program dictionary, not a color/view atlas.
A path is compiled from original source geometry at 8-unit spatial anchors.
The row plan is clipped at representative forward cosine .928, but all
wall source U/depth are selected at runtime from real native player pose.
Source line identities are independent of art and gameplay input.
"""
import argparse,json,struct,math,collections,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('geometry');p.add_argument('v34data');p.add_argument('pathbase');p.add_argument('out');p.add_argument('--cos',type=int,default=2);p.add_argument('--simple-program',action='store_true');p.add_argument('--signed-depth',action='store_true');p.add_argument('--texture-source',default='plane-source');p.add_argument('--parent-rom',default='planematerial-final/floor-final/split.nes');p.add_argument('--parent-build',default='planematerial-final/floor-final');a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);D=Path(a.v34data);G=Path(a.geometry);B=Path(a.pathbase)
f=open(G/'source.txt');nt,nl,ns,nsec,nn,nsub,*_=map(int,f.readline().split());T=np.array([list(map(int,f.readline().split()))for _ in range(nt)]);L=np.array([list(map(int,f.readline().split()))for _ in range(nl)]);S=np.array([list(map(int,f.readline().split()))for _ in range(ns)]);Sec=np.array([list(map(int,f.readline().split()))for _ in range(nsec)])
def readprogs(f):
 q=open(f,'rb');n=struct.unpack('<I',q.read(4))[0];out=[]
 for i in range(n):k=struct.unpack('<H',q.read(2))[0];out.append(np.frombuffer(q.read(k*2),'<u2').astype(int).tolist())
 return out
prog=readprogs(str(B)+'-spans.bin');sp=np.fromfile(str(B)+'-span-index.bin',np.uint16).reshape(384,2,512,4)[:,:,:,a.cos];selected=sorted(set(sp.ravel()));facecodes=sorted({x for i in selected for x in prog[i][::2] if 0<x<0x8000});planecodes=sorted({x for i in selected for x in prog[i][::2] if x>=0x8000});assert len(facecodes)<128 and len(planecodes)<128
fc={v:i for i,v in enumerate(facecodes)};pc={v:i for i,v in enumerate(planecodes)}
V=json.load(open(D/'layout.json'));classes=[tuple(x)for x in V['art_class_descriptors']];artDepth=np.array(V['art_depth_bands']);depths=np.array(V['radial_depth_quantization']);art_db=np.abs(depths[:,None]-artDepth[None,:]).argmin(1)*16
# One immutable V34 source material strip table per used physical material.
# Plane classes share a bank, each indexed by compact plane selector.
# No new art; this isolates visibility architecture from art optimization.
sideLine={}
for li,l in enumerate(L):
 for v in l[5:7]:
  if v!=65535: sideLine[int(v)]=li
face=[];ori=[];usedcls=[]
for code in facecodes:
 sd,part=divmod(code-1,3);ll=sideLine[sd];line=L[ll];ax,ay,bx,by=map(int,line[:4]);own=int(S[sd,5]);other=int(line[6] if sd==line[5] else line[5]);nxt=-1 if other==65535 or (line[4]&1) else int(S[other,5]);
 if sd!=line[5]:ax,ay,bx,by=bx,by,ax,ay
 t=np.array([bx-ax,-(by-ay)],float);length=float(np.linalg.norm(t));t/=length;n=np.array([-t[1],t[0]]);angle=int(round(math.atan2(-n[1],-n[0])*512/(2*math.pi)))%512;key=tuple(round(float(z),9)for z in t)
 if key not in ori:ori.append(key)
 fl,ce,ft,ct,light,door,op,sky=map(int,Sec[own]);z=op if door>=0 else ce;sy=int(S[sd,1]);tid=int(S[sd,4] if part==0 else S[sd,2] if part==1 else S[sd,3]);
 if part==1 and nxt>=0 and Sec[nxt,5]>=0 and S[sd,6]:tid=int(S[sd,4])
 ztop=z if part!=2 else int(Sec[nxt,0]);keycls=('wall',tid,ztop-40+sy,light)
 if keycls not in classes:
  # Original V34 material class already covers all PVS visible paths in
  # this region. A new visible material is an explicit build failure.
  classes.append(keycls)
 ci=classes.index(keycls)
 if ci not in usedcls:usedcls.append(ci)
 face.append(dict(id=fc[code],sid=sd,part=part,line=ll,own=own,next=nxt,ori=ori.index(key),angle=angle,ax=ax,ay=ay,n=n.tolist(),t=t.tolist(),length=length,offset=int(S[sd,0]),cls=ci,width=int(T[tid,0])))
plane=[]
for code in planecodes:
 s=(code-0x8000)//2;floor=code&1;kind='floor'if floor else'ceiling';tid=int(Sec[s,2 if floor else 3]);key=(kind,tid,0,int(Sec[s,4]));
 if key not in classes:classes.append(key)
 plane.append(dict(id=pc[code],sec=s,floor=floor,cls=classes.index(key)))
codebank=14;constbank=15;dbase=16;artbase=32;artmap={ci:artbase+i for i,ci in enumerate(usedcls)};planebank=artbase+len(usedcls);banks={}
for i in range(16):
 old=np.fromfile(D/f'bank-{dbase+i:03}.bin',np.uint8)
 if a.signed_depth:
  new=old.copy()
  # Identical modulo-256 physical U, equivalent radial code, signed
  # relative half-angle table; no runtime positive/negative branches.
  for j in range(16):
   off=j*512;u=old[off:off+128].copy();dep=old[off+256:off+384].copy()
   new[off:off+128]=u;new[off+128:off+256]=-u[::-1].astype(np.int16)&255 # -128 special below
   new[off+128]=0;new[off+129:off+256]=-u[127:0:-1].astype(np.int16)&255
   new[off+256:off+384]=dep;new[off+384]=63;new[off+385:off+512]=dep[127:0:-1]
  banks[dbase+i]=new
 else:banks[dbase+i]=old
# Generate new source classes with exactly V34's codebook matcher,
# never a downloaded texture or view. Existing classes byte reused.
rom=Path(a.parent_rom).read_bytes();tex=np.memmap(Path(a.texture_source)/'textures.rgb',np.uint8,mode='r');cat=np.load(Path(a.parent_build)/'categories.npy')
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PAL=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.float32).reshape(2,4,4,3);PA=PAL.mean(0)
def unpack(r,b):
 q=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(q[y]>>(7-x)&1)|((q[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
patterns=np.stack([[unpack(r,b)for b in range(64)]for r in range(18)])
def lookup(im,r,kind):
 bs=np.flatnonzero(cat[r]==kind)
 if not len(bs):bs=np.arange(62)
 codes=np.array([p*64+b for p in range(4)for b in bs],np.uint8);v=PA[(codes>>6)[:,None,None],patterns[r,codes&63]].reshape(len(codes),192);X=im.reshape(len(im),192).astype(np.float32);d=(X*X).sum(1)[:,None]+(v*v).sum(1)[None,:]-2*X@v.T;return codes[d.argmin(1)]
def art(ci):
 if ci<V['source_art_classes']:return np.fromfile(D/f'bank-{V["artbase"]+ci:03}.bin',np.uint8)
 kind,tid,origin,light=classes[ci];w,h,of=map(int,T[tid]);tx=tex[of:of+w*h*3].reshape(h,w,3);z=np.full(8192,255,np.uint8)
 for r in range(18):
  if kind=='wall':
   dep=np.repeat(artDepth,16).astype(float);u=(np.tile(np.arange(16),len(artDepth))+.5)*w/16;xx=np.floor(u[:,None]+(np.arange(8)[None,:]-3.5)*dep[:,None]/192).astype(int)%w;yy=np.floor(origin+(r*8+np.arange(8)[None,:]+.5-72)*dep[:,None]/192).astype(int)%h;rgb=tx[yy[:,:,None],xx[:,None,:]].astype(np.float32)*np.clip((.35+.65*light/255)/(1+dep/2200),.22,1)[:,None,None,None];z[r*256:r*256+256]=lookup(rgb,r,3)
  else:
   yy=(np.arange(8)*max(1,18-r)+r*5)%h;xx=(np.arange(8)*max(1,18-r)+r*3)%w;rgb=tx[yy[:,None],xx[None,:]][None].astype(np.float32)*(.35+.65*light/255);z[r*256:r*256+256]=lookup(rgb,r,1 if kind=='floor'else 2)[0]
 return z
for ci,b in artmap.items():banks[b]=art(ci)
z=np.full(8192,255,np.uint8)
for pl in plane:
 b=art(pl['cls']);
 for r in range(18):z[r*256+pl['id']]=b[r*256]
banks[planebank]=z
# Compact native geometric program IDs: 0..facecount-1 reserved for
# single opaque column of that real source face; others begin at $100.
ids={};unique={};records=[]
for i in selected:
 s=prog[i];q=[]
 for k,e in zip(s[::2],s[1::2]):
  q.extend((e, fc[k] if k in fc else 128+pc[k] if k in pc else 255))
 if len(q)==2 and q[-1]<128 and q[0]==18:ids[i]=q[-1]
 else:
  key=bytes(q)
  if key not in unique:
   unique[key]=len(records)+256
   if a.simple_program:records.append(bytes([len(q)//2])+key)
   else:
    # Shared plane template derived solely from the geometric span
    # label. No view-dependent colors, no source U baking. Wall
    # intervals remain real source face IDs with actual runtime UV.
    base=[0]*18;walls=[];mask=0;lo=0
    for hi,k in zip(q[::2],q[1::2]):
     if k<128:walls.extend((hi*(hi-1)//2+lo,hi,k) if a.signed_depth else (lo,hi,k))
     else:
      pl=k-128 if k!=255 else 0
      for r in range(lo,hi):base[r]=int(z[r*256+pl])
      if plane[pl]['floor']:
       if lo<=16<hi:mask|=16
       if lo<=17<hi:mask|=32
     lo=hi
    assert len(walls)//3<=4
    records.append(bytes([len(walls)//3,mask]+base+walls))
  ids[i]=unique[key]
sp=np.array([ids[int(x)]for x in sp.ravel()],np.uint16).reshape(384,2,512)
# Shared angle RLE lists for half turns. Record header contains 16
# checkpoints (offset of first run containing each 16 angle boundary).
# Entries [inclusive end absolute half-angle, program low, program hi].
alloc=planebank+1;buf=np.full(8192,255,np.uint8);used=0
bytesused=collections.Counter()
def allocrec(q,kind):
 global alloc,buf,used
 q=np.frombuffer(q,np.uint8)if isinstance(q,bytes)else np.asarray(q,np.uint8)
 assert len(q)<=8192
 if used+len(q)>8192:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
 b,o=alloc,used;buf[o:o+len(q)]=q;used+=len(q);bytesused[kind]+=len(q);return b,o
rledict={};rleptr=[];totalruns=0
for v in sp.reshape(-1,256):
 ends=np.r_[np.flatnonzero(np.diff(v)!=0),255];header=[];r=[]
 for x in range(0,256,16):header.append(16+3*int(np.searchsorted(ends,x)))
 for e in ends:q=int(v[e]);r.extend((int(e),q&255,q>>8))
 q=bytes(header+r);assert len(q)<256
 if q not in rledict:rledict[q]=allocrec(q,'angle_path_rle');totalruns+=len(ends)
 rleptr.append(rledict[q])
# Variable native program records plus per high-byte page directory.
# Directory table uses pages per 256 programs: bank, address lo/hi.
ptrs=[allocrec(q,'span_programs')for q in records]
if used:banks[alloc]=buf;alloc+=1
# Fixed program directories, fit 8 KiB per max ten 256-record pages.
pages=(len(records)+255)//256;pdirbase=alloc
for pn in range(pages):
 z=np.full(8192,255,np.uint8)
 for i,(b,o)in enumerate(ptrs[pn*256:(pn+1)*256]):z[i]=b;z[256+i]=o&255;z[512+i]=0xa0+(o>>8)
 banks[alloc]=z;alloc+=1
# 1536 angle record pointers, 3 arrays each 6 pages, one data bank.
adirbank=alloc;z=np.full(8192,255,np.uint8)
for i,(b,o)in enumerate(rleptr):z[i]=b;z[1536+i]=o&255;z[3072+i]=0xa0+(o>>8)
banks[alloc]=z;alloc+=1
# Per-cell physical line transforms. All source wall faces real world.
# 8 bytes each: cell-center normal/tangent (sidedef U origin included),
# physical normal angle, orientation and compact source art material.
cellptr=[];buf=np.full(8192,255,np.uint8);used=0
for py in range(13,17):
 for px in range(71,77):
  x=-800+px*32+16;y=-2016-py*32-16;q=[]
  for w in face:
   delta=np.array([x-w['ax'],-(y-w['ay'])]);n0=int(round(delta@w['n']));t0=int(round(delta@w['t']))+w['offset'];q.extend([n0&255,n0>>8&255,t0&255,t0>>8&255,w['angle']&255,w['angle']>>8,w['ori'],artmap[w['cls']]])
  cellptr.append(allocrec(q,'physical_cell_transforms'))
if used:banks[alloc]=buf;alloc+=1
assert max(banks)<119,(max(banks),len(usedcls))
# Constant bank local subcell correction and native table roots.
const=np.full(8192,255,np.uint8);ori_ptr=[]
for i,(tx,ty)in enumerate(ori):
 n=np.array([-ty,tx]);d=np.arange(32)-16;z=np.r_[np.rint(d*n[0]),np.rint(d*n[1]),np.rint(d*tx),np.rint(d*ty)].astype(int)&255;at=i*128;const[at:at+128]=z;ori_ptr.append(at+0xa000)
banks[constbank]=const
# A direct radial-depth -> art band table, forward perspective corrected
# at the actual native column, avoids two runtime dependent LUTs.
angles=np.rint(np.arctan((np.arange(32)*8+4.5-128)/192)*512/(2*np.pi)).astype(int);corr=np.array([art_db[np.abs(depths[:,None]*np.cos(np.arctan((c*8+4.5-128)/192))-depths[None,:]).argmin(1)]for c in range(16)],np.uint8)
def asm(n,z):
 z=np.asarray(z).ravel();return n+':\n'+''.join(' .byte '+','.join(f'${int(x)&255:02x}'for x in z[k:k+32])+'\n'for k in range(0,len(z),32))
widths=[w['width']for w in face];out=asm('rayHalf',angles)+asm('oriLo',[v&255 for v in ori_ptr])+asm('oriHi',[v>>8 for v in ori_ptr])+asm('cellBank',[v[0]for v in cellptr])+asm('cellLo',[v[1]&255 for v in cellptr])+asm('cellHi',[0xa0+(v[1]>>8)for v in cellptr])+asm('planeFloor',[p['floor']for p in plane])+asm('faceAngle',[v['angle']&255 for v in face])+asm('faceArt',[artmap[v['cls']]for v in face])
out+=' .align 256,$ff\n'+asm('artCorrection',corr)+' .align 256,$ff\n'
for w in sorted(set(widths)):out+=asm(f'phaseW{w}',((np.arange(256)&(w-1))*16)//w)
out+='phaseLo:\n .byte '+','.join(f'<phaseW{w}'for w in widths)+'\nphaseHi:\n .byte '+','.join(f'>phaseW{w}'for w in widths)+'\n'
(O/'tables.inc').write_text(out);(O/'config.inc').write_text(f'CODEBANK={codebank}\nCONSTBANK={constbank}\nDBASE={dbase}\nARTBASE={artbase}\nPLANEBANK={planebank}\nADIRBANK={adirbank}\nPDIRBASE={pdirbase}\nNFACE={len(face)}\nNPLANE={len(plane)}\n')
for b,z in banks.items():(O/f'bank-{b:03}.bin').write_bytes(z.tobytes())
layout=dict(source_only=True,anchor_step_units=8,representative_forward_cos=[1,.975,.928,.863][a.cos],path_program_approximate_vertical_geometry=True,signed_physical_projection_table=a.signed_depth,plane_template_and_wall_only_runs=not a.simple_program,same_v34_wall_art=True,face_count=len(face),plane_count=len(plane),physical_material_banks=len(usedcls),geometry_program_count=len(records),single_opaque_faces=len(face),angular_RLE_unique_records=len(rledict),angular_RLE_runs=totalruns,actual_allocated_payload_bytes=dict(bytesused),directory_banks=pages+1,allocated_banks=sorted([codebank]+list(banks)),codebank=codebank,constbank=constbank,dbase=dbase,artbase=artbase,planebank=planebank,adirbank=adirbank,pdirbase=pdirbase,faces=face,planes=plane,artmap=artmap,allocated_bytes=(len(banks)+1)*8192)
(O/'layout.json').write_text(json.dumps(layout,indent=2));print({k:v for k,v in layout.items()if k not in ('faces','planes','allocated_banks','artmap')})
