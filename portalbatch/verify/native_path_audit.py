"""Check actual published native physical geometry program and wall
selectors against independent source line-coordinate evaluation. Actual
stock-core RAM, real accepted poses; no prerecorded views or simulation.
"""
import argparse,struct,json,csv,math,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('proof');p.add_argument('data');p.add_argument('rom');p.add_argument('pathbase');p.add_argument('v34layout');p.add_argument('out');a=p.parse_args();Q=Path(a.proof);D=Path(a.data);L=json.load(open(D/'layout.json'));V=json.load(open(a.v34layout));ROM=Path(a.rom).read_bytes();B=str(a.pathbase)
sp=np.fromfile(B+'-span-index.bin',np.uint16).reshape(384,2,512,4)[:,:,:,2];f=open(B+'-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(k*2),'<u2').astype(int).tolist())
sel=sorted(set(sp.ravel()));fc={v:i for i,v in enumerate(sorted({x for i in sel for x in P[i][::2]if 0<x<32768}))};pc={v:i for i,v in enumerate(sorted({x for i in sel for x in P[i][::2]if x>=32768}))};u={};ids={}
for i in sel:
 q=[]
 for k,e in zip(P[i][::2],P[i][1::2]):q.extend((e,fc[k] if k in fc else 128+pc[k]if k in pc else 255))
 if len(q)==2 and q[-1]<128 and q[0]==18:ids[i]=q[-1]
 else:ids[i]=u.setdefault(bytes(q),len(u)+256)
sp1=np.array([ids[int(x)]for x in sp.ravel()],np.uint16).reshape(384,2,512)
face=L['faces'];artmap={int(k):v for k,v in L['artmap'].items()};depth=np.array(V['radial_depth_quantization']);art=np.array(V['art_depth_bands']);normal=np.array(V['normal_quantization']);ad=np.abs(depth[:,None]-art[None,:]).argmin(1)*16;half=np.rint(np.arctan((np.arange(32)*8+4.5-128)/192)*512/(2*np.pi)).astype(int);cos=np.cos(np.arctan((np.arange(32)*8+4.5-128)/192));corr=np.array([ad[np.abs(depth[:,None]*v-depth[None,:]).argmin(1)]for v in cos[:16]])
def at(b,off):return ROM[16+b*8192+off]
def completion(z):
 out={};last=-1
 for i,v in enumerate(z):
  sim=int(v['sim']);pub=int(v['pub']);
  if v['mode']=='1'and sim==pub and pub!=last:out[pub]=i
  last=pub
 return out
def source_selector(R,r,c):
 if r>=15:return int(R[0x4a0+(r-15)*32+c])
 if R[0x5c0+c]:return at(int(R[0x540+c])&127,r*256+int(R[0x580+c]))
 return int(R[(0x700+r*32 if r<8 else 0x300+(r-8)*32)+c])
report={};errs=[]
for name in ['pilot','fce']:
 z=list(csv.DictReader(open(Q/f'long-{name}.csv')));ram=np.fromfile(Q/f'long-{name}-ram.bin',np.uint8).reshape(-1,2048);done=completion(z);counts=collections.Counter();perr=[];derr=[];phasebad=0
 for sim,i in done.items():
  R=ram[i];v=z[i];wx=int(v['x'])/8-800;wy=-2016-int(v['y'])/8;head=int(v['yaw']);d=int(v['doors'])&1
  xx=int((wx-1472)//8);yy=int((-2432-wy)//8);idx=yy*24+xx;angles=(head*2+half)%512;pp=sp[idx,d,angles];expected=sp1[idx,d,angles];native=R[0xa0:0xc0].astype(np.uint16)+256*R[0xc0:0xe0].astype(np.uint16);counts['native_geometric_program_columns']+=32;counts['exact_native_geometric_program_columns']+=int((native==expected).sum())
  xc=(int(v['x'])>>8)*32-800+16;yc=-2016-(int(v['y'])>>8)*32-16;sx=((int(v['x'])&255)>>3)-16;sy=((int(v['y'])&255)>>3)-16
  for c,q in enumerate(pp):
   lo=0
   for key,hi in zip(P[int(q)][::2],P[int(q)][1::2]):
    if key in fc:
     w=face[fc[key]];t=np.array(w['t']);n=np.array(w['n']);delta=np.array([xc-w['ax'],-(yc-w['ay'])]);n0=int(round(float(delta@n)))+int(round(sx*n[0]))+int(round(sy*n[1]));t0=int(round(float(delta@t)))+int(w['offset'])+int(round(sx*t[0]))+int(round(sy*t[1]));nc=max(1,min(255,n0//2 if n0<256 else 128+(n0-256)//4 if n0<640 else 224+(n0-640)//16));r=(int(angles[c])-int(w['angle']))%512;r=r-512 if r>=256 else r;valid=-127<=r<=127 and n0>0;counts['wall_source_runs']+=1;counts['native_invalid_normal_angle_runs']+=not valid
     # Native integer coefficient table, not recomputed framebuffer.
     rr=(head*2+int(half[c])-int(w['angle']))&255;rr=rr-256 if rr>=128 else rr;db=16+nc//16;off=(nc&15)*512;mag=abs(rr);ud=at(db,off+mag);rad=at(db,off+256+mag);nativeU=(t0+(ud if rr>=0 else -ud))&255;dep=(int(corr[min(c,31-c),rad]));phase=((nativeU&(w['width']-1))*16)//w['width'];profile=dep|phase;bank=artmap[w['cls']]
     for row in range(lo,hi):
      counts['native_wall_selector_tiles']+=1;ex=at(bank,row*256+profile);aa=source_selector(R,row,c);counts['exact_wall_selector_tiles']+=int(ex==aa)
      if ex!=aa and len(errs)<10:errs.append([name,sim,c,row,key,ex,aa,profile,nc])
     # Independent continuous source line intersection with true
     # fractional camera and actual perspective screen ray.
     dd=np.array([wx-w['ax'],-(wy-w['ay'])]);normal_dist=float(dd@n);tanpos=float(dd@t);theta=head*2*np.pi/256+math.atan((c*8+4.5-128)/192);rel=theta-int(w['angle'])*2*np.pi/512;co=math.cos(rel)
     if normal_dist>0 and co>1e-8:
      realU=tanpos+normal_dist*math.tan(rel);finite=-.01<=realU<=w['length']+.01;counts['true_source_finite_line_runs']+=int(finite);counts['true_source_nonfinite_line_runs']+=int(not finite)
      if finite:
       width=w['width'];realU+=w['offset'];du=abs((nativeU-realU+width/2)%width-width/2);perr.append(du);actualD=normal_dist/co*cos[c];targetDepth=art[profile>>4];derr.append(abs(actualD-targetDepth));phasebad+=int((int(math.floor((realU%width)*16/width))&15)!=phase)
     else:counts['true_source_nonfinite_line_runs']+=1
    lo=hi
 report[name]=dict(counts,actual_source_completed_views=len(done),actual_finite_U_world_units_p50_p95_max=np.quantile(perr,[.5,.95,1]).tolist(),actual_finite_art_depth_band_world_units_error_p50_p95_max=np.quantile(derr,[.5,.95,1]).tolist(),finite_source_phase_mismatches=phasebad,finite_source_phase_comparisons=len(perr))
report['mismatch_examples']=errs;Path(a.out).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
