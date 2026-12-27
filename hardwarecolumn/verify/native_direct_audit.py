"""Independent direct column decoder and live physical MMC5 arithmetic
validation. Recompute each actual native physical source primary key,
resolved column ID, floor mask and upper selector bytes from source
geometry. Cache hits must be exactly equal to an uncached projection.
"""
import argparse,csv,json,struct,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('proof');p.add_argument('rom');p.add_argument('data');p.add_argument('study');p.add_argument('vocab');p.add_argument('paths');p.add_argument('v35data');p.add_argument('out');a=p.parse_args();Q=Path(a.proof);D=json.load(open(Path(a.data)/'layout.json'));R=Path(a.rom).read_bytes();S=Path(a.study);V=Path(a.vocab);L=json.load(open(Path(a.v35data)/'layout.json'));M=np.load(S/'primary-meta.npy');meta={int(si):int(pr)for si,pr,*_ in M};FC=L['faces'];C=np.load(V/'columns.npy');recipes={int(q[0]):q for q in np.load(V/'recipes.npy')};mp=np.load(V/'recipe-map.npy');T=np.load(S/'math-tables.npz');tan=T['tan'].astype(int);nl=T['normal_log'].astype(int);sl=T['sec_log'].astype(int);dl=T['depth_band'].astype(int);phaseBits=json.load(open(V/'vocabulary.json'))['primary_phase_bits'];sp=np.fromfile(a.paths+'-span-index.bin',np.uint16).reshape(384,2,512,4)[:,:,:,2];f=open(a.paths+'-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(2*k),'<u2').astype(int).tolist())
selected=sorted(set(sp.ravel()));fc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if 0<x<32768}))};pc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if x>=32768}))};ids={};unique={}
for i in selected:
 q=P[i];z=[]
 for k,e in zip(q[::2],q[1::2]):z.extend((e,fc[k] if k in fc else 128+pc[k]if k in pc else 255))
 if len(q)==2 and z[-1]<128 and z[0]==18:ids[i]=z[-1]
 else:ids[i]=unique.setdefault(bytes(z),len(unique)+256)
h=np.rint(np.arctan((np.arange(32)*8+4.5-128)/192)*512/(2*np.pi)).astype(int);cos=np.rint(16*np.log2(np.cos(np.arctan((np.arange(32)*8+4.5-128)/192)))).astype(int)
def expect(v):
 x=int(v['x']);y=int(v['y']);head=int(v['yaw']);door=int(v['doors'])&1;wx=x/8-800;wy=-2016-y/8;pos=int((-2432-wy)//8)*24+int((wx-1472)//8);xc=(x>>8)*32-800+16;yc=-2016-(y>>8)*32-16;sx=((x&255)>>3)-16;sy=((y&255)>>3)-16;arr=[];mm=[];nClamps=0;mult=0;profiles=[]
 for col,ang in enumerate((head*2+h)%512):
  shape=int(sp[pos,door,ang]);rid=ids[shape];recipe=recipes[rid];fi,lo,hi,o,n=map(int,recipe[1:]);profile=0
  if fi!=255:
   w=FC[fi];n0=np.array(w['n']);t0=np.array(w['t']);d=np.array([xc-w['ax'],-(yc-w['ay'])]);n1=int(round(d@n0))+int(round(sx*n0[0]))+int(round(sy*n0[1]));t1=int(round(d@t0))+w['offset']+int(round(sx*t0[0]))+int(round(sy*t0[1]));n1=max(1,n1);nc=max(1,min(255,n1//2 if n1<256 else 128+(n1-256)//4 if n1<640 else 224+(n1-640)//16));r=(int(ang)-w['angle'])&255;u=t1+((n1*int(tan[r])+128)>>8);phase=(u&(w['width']-1))*16//w['width'];rad=min(255,int(nl[nc]+sl[r]));lg=max(0,min(255,rad+int(cos[col])));profile=int(dl[lg])|phase;mult+=1
   dep=profile>>4;nClamps+=int(dep<lo or dep>hi);dep=max(lo,min(hi,dep));shift=0 if rid<256 else 4-phaseBits;ii=((dep-lo)*16+(profile&15))>>shift
  else:ii=0
  assert 0<=ii<n
  cid=int(mp[o+ii]);arr.append(cid);mm.append(int(C[cid,18]));profiles.append(profile)
 return np.array(arr),np.array(mm),nClamps,mult,profiles
report={}
for name in ['pilot','fce']:
 z=list(csv.DictReader(open(Q/f'long-{name}.csv')));ram=np.fromfile(Q/f'long-{name}-ram.bin',np.uint8).reshape(-1,2048);last=-1;count=collections.Counter();errors=[];stats=collections.defaultdict(list);prior=None;predPrev=None
 for i,v in enumerate(z):
  sim=int(v['sim']);pub=int(v['pub']);
  if v['mode']!='1'or sim!=pub or pub==last:continue
  last=pub;r=ram[i];expected,mask,cl,mult,prof=expect(v);actual=r[0x540:0x560].astype(np.uint16)+256*r[0x580:0x5a0].astype(np.uint16);count['actual_columns']+=32;count['exact_physical_column_IDs']+=int((expected==actual).sum());count['actual_wall_primary_columns']+=mult;count['actual_floor_masks_exact']+=int((mask==r[0x560:0x580]).sum());count['predicted_depth_clamp_columns']+=cl
  if not np.array_equal(actual,expected) and len(errors)<5:errors.append(dict(frame=i,pose=[v[k]for k in ('x','y','yaw','doors')],computed=expected.tolist(),actual=actual.tolist(),profiles=prof))
  # Independently check bit/byte ROM publication source, actual bottom
  # row15 base and exact dirty-ID coherence. Bottom16/17 are phase-updated.
  for c,cid in enumerate(actual):
   if cid>=len(C):count['invalid_column_ID']+=1;continue
   g,cidx=divmod(int(cid),256);b=D['topBank'][g];base=16+b*8192+(g&1)*4096;upper=np.array([R[base+256*rr+cidx]for rr in range(15)]);count['actual_upper_selector_dictionary_bytes']+=15;count['exact_upper_ROM_dictionary_bytes']+=int((upper==C[cid,:15]).sum());count['bottom_row15_exact']+=int(r[0x4a0+c]==C[cid,15])
  pose=tuple(int(v[k])for k in ('x','y','doors','yaw'));stage='start'if prior is None else 'cold'if pose[:3]!=prior[:3]else 'turn'if pose!=prior else 'reuse'
  if stage!='reuse':
   hits=int(r[0x65c]);miss=int(r[0x65d]);stats[stage].append((hits,miss,int(v['dirty_cols'])));count['cache_hit_columns']+=hits;count['cache_miss_columns']+=miss
   if predPrev is not None:
    changed=(actual!=predPrev);count['dirty_ID_checks']+=32;count['exact_dirty_ID_flags']+=int(np.sum(changed==(r[0xa0:0xc0]!=0)))
  prior=pose;predPrev=actual.copy()
 report[name]=dict(count,cache_stats={k:dict(count=len(v),median=np.median(v,axis=0).tolist(),p95=np.quantile(v,.95,axis=0).tolist(),max=np.max(v,axis=0).tolist())for k,v in stats.items()},mismatch_examples=errors)
Path(a.out).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
