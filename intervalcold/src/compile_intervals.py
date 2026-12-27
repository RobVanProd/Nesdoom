"""Physical-source visibility interval compiler.
No camera history, full image or controller route in compiler. Every
geometry anchor is 8x8 source units; actual physical N and U are live.
Conservatively specialize source material dependency over every whole-unit
position in the anchor, every compatible screen-ray cosine and actual
absolute half-angle. When all reachable depth rows have equal selector
maps, native execution skips depth without altering the selected column.
"""
import argparse,collections,json,math,struct
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('paths');p.add_argument('v35data');p.add_argument('study');p.add_argument('vocab');p.add_argument('out')
a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);D=Path(a.v35data);S=Path(a.study);V=Path(a.vocab)
L=json.load(open(D/'layout.json'));F=L['faces'];T=np.load(S/'math-tables.npz');C=np.load(V/'columns.npy');R=np.load(V/'recipes.npy');M=np.load(V/'recipe-map.npy')
sp=np.fromfile(a.paths+'-span-index.bin',np.uint16).reshape(384,2,512,4)[:,:,:,2]
f=open(a.paths+'-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):
 k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(k*2),'<u2').astype(int).tolist())
selected=sorted(set(sp.ravel()))
fc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if 0<x<32768}))}
pc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if x>=32768}))}
ids={};unique={}
for i in selected:
 q=P[i];z=[]
 for k,e in zip(q[::2],q[1::2]):z.extend((e,fc[k] if k in fc else 128+pc[k]if k in pc else 255))
 if len(q)==2 and z[-1]<128 and z[0]==18:ids[i]=z[-1]
 else:ids[i]=unique.setdefault(bytes(z),len(unique)+256)
rid=np.zeros(nn,np.int32)
for k,v in ids.items():rid[k]=v
raw=rid[sp]
h=np.rint(np.arctan((np.arange(32)*8+4.5-128)/192)*512/(2*np.pi)).astype(int);cos=np.rint(16*np.log2(np.cos(np.arctan((np.arange(32)*8+4.5-128)/192)))).astype(int)
ang=np.arange(512);coslo=np.array([cos[h%2==i].min()for i in range(2)])[ang%2];coshi=np.array([cos[h%2==i].max()for i in range(2)])[ang%2]
# actual whole-unit camera coordinates and independent exact original
# integer normal transform. extrema over the whole 8x8 anchor.
nlo=np.empty((384,len(F)),np.int32);nhi=np.empty_like(nlo)
for j in range(384):
 x=1472+8*(j%24);y=-2432-8*(j//24);px=(x+800)//32;py=(-2016-y)//32;xc=px*32-800+16;yc=-2016-py*32-16;sx=x-xc+np.arange(8);sy=yc-y+np.arange(8)
 for i,w in enumerate(F):
  nx,ny=w['n'];n=int(round((xc-w['ax'])*nx-(yc-w['ay'])*ny));u=np.rint(sx*nx).astype(int);v=np.rint(sy*ny).astype(int)
  nlo[j,i]=max(1,n+int(u.min())+int(v.min()));nhi[j,i]=max(1,n+int(u.max())+int(v.max()))
def nc(n):return np.clip(np.where(n<256,n//2,np.where(n<640,128+(n-256)//4,224+(n-640)//16)),1,255)
al=np.array([w['angle'] for w in F]);sl=T['sec_log'].astype(int)[(ang[None,:]-al[:,None])&255];nl=T['normal_log'].astype(int);ld=T['depth_band'].astype(int)>>4
dlo=ld[np.clip(np.minimum(255,nl[nc(nlo)][:,:,None]+sl[None,:,:])+coslo,0,255)]
dhi=ld[np.clip(np.minimum(255,nl[nc(nhi)][:,:,None]+sl[None,:,:])+coshi,0,255)]
# Lookup per physical recipe; specialization is determined by physical
# bounds, never by likely controller route.
rd={int(x[0]):tuple(map(int,x[1:]))for x in R}
modes={};records=[];recids={};base={};bounds={};stats=collections.Counter()
def add(fi,lo,hi,m,mask):
 # m shape [depth,U]. Record mode flags C/U/D/UD. Collapse exact
 # invariant dimensions, high ID constant saves one map byte/read.
 if np.all(m==m[0,0]):mode=0;m=m[:1,:1];fi=255
 elif np.all(m==m[:,0:1]):mode=2;m=m[:,:1]
 elif np.all(m==m[:1]):mode=1;m=m[:1]
 else:mode=3
 if mode<2:lo=hi=0
 vals=np.asarray(m,dtype=np.uint16).ravel();hiid=np.unique(vals>>8);fixed=int(hiid[0])if len(hiid)==1 else 255
 # Native compiled record: face, lo/hi bands, dependency flags,
 # floor mask, fixed ID high or 255, count(0=256), unused.
 z=bytes((fi,lo*16,hi*16,mode,mask,fixed,len(vals)&255,0))+bytes((vals&255).astype(np.uint8))+ (bytes((vals>>8).astype(np.uint8))if fixed==255 else b'')
 if z not in recids:recids[z]=len(records);records.append(z);modes[recids[z]]=mode
 return recids[z],mode
for rid0,(fi,l,h0,o,n)in rd.items():
 m=M[o:o+n].reshape(h0-l+1,16)if fi!=255 else M[o:o+n].reshape(1,1);mask=int(C[M[o],18])
 base[rid0]=add(fi,l,h0,m,mask)
 # Precompile every conservative depth subrange that eliminates depth
 # dependence; full noninvariant records are shared without cloning.
 if fi==255:continue
 for low in range(l,h0+1):
  for high in range(low,h0+1):
   sub=m[low-l:high-l+1]
   if np.all(sub==sub[:1]):bounds[(rid0,low,high)]=add(fi,low,high,sub,mask)
# Create exact reference arrays for each world-anchored source angular interval.
compiled=np.empty(raw.shape,np.uint16);modearray=np.empty(raw.shape,np.uint8)
org=np.empty(raw.shape,np.uint16)
for j in range(384):
 for d in (0,1):
  for angle,r in enumerate(raw[j,d]):
   r=int(r);fi,l,h0,o,n=rd[r];b,mode=base[r];org[j,d,angle]=b
   if fi!=255 and mode>=2:
    low=int(np.clip(dlo[j,fi,angle],l,h0));high=int(np.clip(dhi[j,fi,angle],l,h0));assert low<=high
    new=bounds.get((r,low,high))
    if new is not None:b,mode=new;stats['physical_depth_specialized']+=1
   compiled[j,d,angle]=b;modearray[j,d,angle]=mode
# Drop unused candidate records; use exact source-tied interval dedup.
def evaluate(v,name):
 keep=np.unique(v);mapping=np.full(len(records),65535,np.uint16);mapping[keep]=np.arange(len(keep));q=mapping[v]
 uniq={x.tobytes():x for x in q.reshape(-1,128)};runs=[1+np.count_nonzero(np.diff(x))for x in uniq.values()]
 report=dict(name=name,records=len(keep),record_bytes=sum(len(records[i])for i in keep),path_unique=len(uniq),path_runs=int(sum(runs)),path_bytes=int(8*len(uniq)+4*sum(runs)),directory_bytes=q.size//128*3,maximum_runs=int(max(runs)),mode_histogram={int(i):int(n) for i,n in collections.Counter(modearray.ravel().astype(int)).items()}if name=='specialized'else dict(collections.Counter(modes[int(i)]for i in v.ravel())))
 return q,keep,report
q,k,report=evaluate(compiled,'specialized');_,_,generic=evaluate(org,'generic');assert report['maximum_runs']<62
for r in [generic,report]:print(r,flush=True)
print(stats,flush=True)
with open(O/'records.bin','wb')as f:
 f.write(struct.pack('<I',len(k)))
 for i in k:
  z=records[i];f.write(struct.pack('<H',len(z)));f.write(z)
q.tofile(O/'interval-index.bin');modearray.tofile(O/'mode-index.bin');raw.astype(np.uint16).tofile(O/'original-recipes.bin')
np.savez(O/'physical-bounds.npz',normal_min=nlo,normal_max=nhi,depth_min=dlo.astype(np.uint8),depth_max=dhi.astype(np.uint8))
(O/'compiler.json').write_text(json.dumps(dict(generic=generic,specialized=report,raw_counts=dict(stats),physical_positions=384*64,absolute_angle_count=512,door_states=2,source_only=True),indent=2,default=lambda x:int(x)))
