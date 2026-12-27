"""V36: hardware-first column vocabulary study, not a view atlas.
A native column recipe is keyed by original source visibility program
and live physical source wall profile(s). Generate over source geometry
lattice, no controller inputs or stored screen views. Primary profile
uses documented MMC5 8x8 multiplication (16-bit product terms),
log-depth art band for compact tables. Evaluate physical descriptor
ambiguity, storage and primary-profile exactness across geometry states.
"""
import argparse,struct,json,collections,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('paths');p.add_argument('data');p.add_argument('v34layout');p.add_argument('out');p.add_argument('--step',type=int,default=4);a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);D=Path(a.data);L=json.load(open(D/'layout.json'));V=json.load(open(a.v34layout));B=a.paths
sp=np.fromfile(B+'-span-index.bin',np.uint16).reshape(16,24,2,512,4)[:,:,:,:,2];f=open(B+'-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(k*2),'<u2').astype(int).tolist())
selected=sorted(set(sp.ravel()));fc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if 0<x<32768}))};pc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if x>=32768}))};face=L['faces'];artmap={int(k):v for k,v in L['artmap'].items()};norms=np.array(V['normal_quantization']);artdepth=np.array(V['art_depth_bands']);planes=np.fromfile(D/f'bank-{L["planebank"]:03}.bin',np.uint8).reshape(32,256)
walltables=np.stack([np.fromfile(D/f'bank-{artmap[w["cls"]]:03}.bin',np.uint8).reshape(32,256)[:18]for w in face]);assert len(fc)==len(face)
# Signed fixed-point tangent table. Native two low bytes of signed Q8
# product, round to nearest (ties +inf), give source texture U modulo256.
angles=np.arange(-128,128);rad=angles*2*np.pi/512;tan=np.rint(np.clip(np.tan(rad),-127.99,127.99)*256).astype(np.int32);tan[0]=0;tan=np.roll(tan,128)
# Quantized normal log2, signed coefficient sec log2, column cos log2 at
# Q4 octaves. Exact linear depth band thresholds are encoded in log.
nlog=np.rint(16*np.log2(np.maximum(1,norms))).astype(int);sl=np.rint(16*np.log2(1/np.maximum(.01,np.abs(np.cos(rad))))).astype(int);sl=np.roll(sl,128);cosines=np.array([1,.975,.928,.863]);cl=np.rint(16*np.log2(cosines)).astype(int);dlin=2.**(np.arange(256)/16);depthBand=np.abs(dlin[:,None]-artdepth[None,:]).argmin(1)*16
np.savez(O/'math-tables.npz',tan=tan.astype(np.int16),normal_log=nlog.astype(np.uint8),sec_log=sl.astype(np.uint8),depth_band=depthBand.astype(np.uint8),cosines=cosines,normal_values=norms,artdepth=artdepth)
step=a.step;nx=192//step;ny=128//step;assert 8%step==0
pos=np.array([(1472+i*step+step//2,-2432-j*step-step//2)for j in range(ny)for i in range(nx)],np.int16);n=len(pos)
x0=pos[:,0].astype(int);y0=pos[:,1].astype(int);cellx=(x0+800)//32;celly=(-2016-y0)//32;cx=cellx*32-800+16;cy=-2016-celly*32-16;sx=x0-cx;sy=-(y0-cy)
# Native source normal/tangent integer math for every physical wall face
# and source spatial anchor. These are per-line coefficients, not pixels.
N=np.empty((len(face),n),np.int16);T=np.empty_like(N)
for i,w in enumerate(face):
 u=np.array(w['t']);v=np.array(w['n']);dd=np.stack([cx-w['ax'],-(cy-w['ay'])],1);N[i]=np.rint(dd@v).astype(int)+np.rint(sx*v[0]).astype(int)+np.rint(sy*v[1]).astype(int);T[i]=np.rint(dd@u).astype(int)+np.rint(sx*u[0]).astype(int)+np.rint(sy*u[1]).astype(int)+w['offset']
# geometry index for all 4u physical samples. 2 door states and 512
# absolute genuine rays; 4 possible forward-depth factors, independently
# conditioning the same native world-space ray.
shape=np.empty((n,2,512,4),np.uint16)
for j in range(ny):
 for i in range(nx):shape[j*nx+i]=sp[j*step//8,i*step//8,:,:,None]
flat=shape.ravel();order=np.argsort(flat,kind='stable');starts=np.searchsorted(flat[order],np.arange(nn+1));rawstat=collections.Counter();out_by_id=[];progid=[];exact_count=[];primary_meta=[];ambig=[];samples=[];totalMixed=0
# Helpers compute physical source profile at actual position and angle.
def profile(fi,pi,ang,cb):
 w=face[fi];normal=N[fi,pi].astype(np.int32);t=T[fi,pi].astype(np.int32);rr=(ang-int(w['angle']))&255;nc=np.clip(np.where(normal<256,normal//2,np.where(normal<640,128+(normal-256)//4,224+(normal-640)//16)),1,255);U=t+((normal*tan[rr]+128)>>8);ph=(U&(int(w['width'])-1))*16//int(w['width']);lg=np.clip(nlog[nc]+sl[rr]+cl[cb],0,255);return(depthBand[lg]|ph).astype(np.uint8)
# Layout of native geometric program : explicit source physical wall
# faces and plane base. Select primary/secondary by actual visible rows,
# not a camera or controller sample. Keep complete opaque path direct.
for si in selected:
 q=P[si];walls=collections.defaultdict(list);base=np.zeros(18,np.uint8);lo=0;mask=0
 for k,hi in zip(q[::2],q[1::2]):
  if k in fc:walls[fc[k]].extend(range(lo,hi))
  elif k in pc:
   pl=pc[k];base[lo:hi]=planes[np.arange(lo,hi),pl]
   if k&1:
    if lo<=16<hi:mask|=16
    if lo<=17<hi:mask|=32
  lo=hi
 fi=sorted(walls,key=lambda x:(-len(walls[x]),x));primary=fi[0]if fi else 255;secondary=fi[1]if len(fi)>1 else 255;primary_meta.append([int(si),primary,secondary,len(fi),sum(map(len,walls.values())),mask]);
 if len(q)==2 and primary!=255:continue
 inds=order[starts[si]:starts[si+1]];pi=inds//(2*512*4);ang=(inds//4)%512;cb=inds%4;nr=len(inds);totalMixed+=nr;prof=np.zeros((nr,len(fi)),np.uint8);col=np.tile(base,(nr,1))
 for j,k in enumerate(fi):
  vv=profile(k,pi,ang,cb);prof[:,j]=vv;r=walls[k];col[:,r]=walltables[k][np.array(r)[None,:],vv[:,None]]
 # Exact native material column output dictionary per physically
 # conditioned profile(s), with source primary & secondary IDs.
 primaryProf=prof[:,0]if len(fi)else np.zeros(nr,np.uint8);secondProf=prof[:,1]if len(fi)>1 else np.zeros(nr,np.uint8)
 samples.append(np.column_stack([np.full(nr,si,dtype=np.uint16),primaryProf.astype(np.uint16),secondProf.astype(np.uint16)]));out_by_id.append(col);exact_count.append(nr)
 # physical primary key mapping ambiguity; approximate code uses most
 # common actual composed value, not an extrapolated image.
 for keyname,keys in [('p',primaryProf.astype(np.uint16)),('p+s',primaryProf.astype(np.uint16)*256+secondProf),('p+coarse-s',primaryProf.astype(np.uint16)*32+((secondProf>>4)//2)*4+((secondProf&15)//4))]:
  z=np.column_stack([keys,col.astype(np.uint16)]);uq,cnt=np.unique(z,axis=0,return_counts=True);_,ix=np.unique(uq[:,0],return_inverse=True);maxes=np.zeros(ix.max()+1 if len(ix)else 0,int);np.maximum.at(maxes,ix,cnt);rawstat[keyname+'_unique_keys']+=len(maxes);rawstat[keyname+'_exact_sample_count']+=maxes.sum();rawstat[keyname+'_unique_tuple_outputs']+=len(uq)
 print('',end='')
C=np.concatenate(out_by_id);K=np.concatenate(samples);np.save(O/'physical-sample-columns.npy',C);np.save(O/'physical-sample-keys.npy',K);np.save(O/'primary-meta.npy',np.array(primary_meta,np.int16));
unique=np.unique(C,axis=0);report=dict(source_anchor_step=step,source_geometry_positions=n,total_physical_samples=len(flat),mixed_geometry_columns=totalMixed,unique_exact_mixed_columns=len(unique),raw_exact_column_bytes=int(len(unique)*18),key_statistics=dict((k,int(v))for k,v in rawstat.items()),primary_exact_fraction=rawstat['p_exact_sample_count']/totalMixed,secondary_exact_fraction=rawstat['p+s_exact_sample_count']/totalMixed,coarse_secondary_exact_fraction=rawstat['p+coarse-s_exact_sample_count']/totalMixed,actual_profile_math='MMC5 unsigned products compose signed Q8 tangent; log-depth art band with actual world range and forward factor',source_only=True)
(O/'study.json').write_text(json.dumps(report,indent=2));print(report)
