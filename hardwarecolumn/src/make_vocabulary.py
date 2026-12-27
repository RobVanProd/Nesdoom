"""Factor full native tile columns by geometric visibility program and
live primary source wall U/depth. Primary wall rows always use the
actual requested profile where covered by the stored physical depth
range. Unobserved phase fills retain exact primary art and use nearest
observed secondary physical tuple. No screen/view or input cache.
"""
import argparse,struct,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('study');p.add_argument('paths');p.add_argument('data');p.add_argument('out');p.add_argument('--depth-pad',type=int,default=0);p.add_argument('--phase-bits',type=int,default=4);p.add_argument('--sparse',action='store_true');a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);S=Path(a.study);D=Path(a.data);V=json.load(open(D/'layout.json'));K=np.load(S/'physical-sample-keys.npy');C=np.load(S/'physical-sample-columns.npy');M=np.load(S/'primary-meta.npy');f=open(a.paths+'-spans.bin','rb');n=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(n):q=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(q*2),'<u2').astype(int).tolist())
selected=M[:,0];fc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if 0<x<32768}))};pc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if x>=32768}))};faced=V['faces'];amap={int(k):v for k,v in V['artmap'].items()};W=np.stack([np.fromfile(D/f'bank-{amap[w["cls"]]:03}.bin',np.uint8).reshape(32,256)[:18]for w in faced]);
ids={};seen={};meta={int(si):list(map(int,[primary,second,nf,nr,mask]))for si,primary,second,nf,nr,mask in M};dictcols={};cols=[];recipe=[];data=[];stats=collections.Counter();dst={}
def addcol(c,mask):
 key=bytes(c)+bytes([mask]);i=dictcols.get(key)
 if i is None:i=len(cols);dictcols[key]=i;cols.append(list(key))
 return i
# Native program IDs are exactly the actual previous physical path
# RLE IDs; full opaque face IDs occupy 0..48. Mixed start at $100.
for si in selected:
 q=P[si];r=[]
 for k,e in zip(q[::2],q[1::2]):r.extend((e,fc[k] if k in fc else 128+pc[k]if k in pc else 255))
 if len(q)==2 and r[-1]<128 and r[0]==18:ids[int(si)]=r[-1]
 else:ids[int(si)]=seen.setdefault(bytes(r),len(seen)+256)
# All complete opaque face strips can share the same full-column
# vocabulary, with source primary profile from actual player pose.
for k in range(len(faced)):
 vals=[addcol(W[k,:,j],0)for j in range(256)];recipe.append((k,k,0,15,len(data),len(vals)));data.extend(vals)
starts=np.searchsorted(K[:,0],np.arange(n+1));nSamples=len(K)
for si in selected:
 si=int(si);nativeID=ids[si]
 if nativeID<256:continue
 primary,secondary,nf,nr,mask=meta[si];i,j=starts[si],starts[si+1];q=K[i:j];c=C[i:j];assert len(q)>0
 # Most frequent actual composed native column conditioned on one
 # physical primary source profile; deterministic ties.
 key=q[:,1].astype(np.uint16);a0=np.column_stack([key,c.astype(np.uint16)]);u,ct=np.unique(a0,axis=0,return_counts=True);group=u[:,0].astype(int);profiles=np.unique(group);sel0=np.empty(len(profiles),int)
 for pidx,p0 in enumerate(profiles):
  zz=np.flatnonzero(group==p0);sel0[pidx]=zz[np.argmax(ct[zz])]
 reps=u[sel0,1:].astype(np.uint8);rkeys=profiles
 stats['primary_key_observed']+=len(profiles);stats['primary_exact_sample_count']+=int(ct[sel0].sum());stats['exact_tuple_outputs_per_geometry']+=len(u)
 # Secondly measure primary+secondary and a coarse secondary cue for
 # the actual physical source samples (no RGB training).
 for title,kk in [('p+s',q[:,1]*256+q[:,2]),('p+coarse-s',q[:,1]*32+((q[:,2]>>4)//2)*4+((q[:,2]&15)//4))]:
  z,counts=np.unique(np.column_stack([kk,c.astype(np.uint16)]),axis=0,return_counts=True);_,ix=np.unique(z[:,0],return_inverse=True);m=np.zeros(ix.max()+1,int);np.maximum.at(m,ix,counts);stats[title+'_keys']+=len(m);stats[title+'_exact_sample_count']+=int(m.sum())
 if primary==255:lo=hi=0;vals=[addcol(reps[0],mask)];mapc=np.tile(reps[0],(256,1))
 else:
  lo=max(0,int(rkeys.min()//16)-a.depth_pad);hi=min(15,int(rkeys.max()//16)+a.depth_pad);q0=P[si];rr=[];prev=0
  for k,e in zip(q0[::2],q0[1::2]):
   if k in fc and fc[k]==primary:rr.extend(range(prev,e))
   prev=e
  rr=np.array(rr,int);vals=[];mapc=np.zeros((256,18),np.uint8)
  # Only physically observed depth bands + explicit margin; compress
  # primary phase lattice by optional lower bit count. Source primary
  # selector exact for all represented phases and depth bands.
  phases=np.arange(0,16,1<<(4-a.phase_bits));want=np.array([z*16+h for z in range(lo,hi+1)for h in phases]);dp=(want[:,None]//16-rkeys[None,:]//16);ph=np.abs(want[:,None]%16-rkeys[None,:]%16);ph=np.minimum(ph,16-ph);nearest=(dp*dp*16+ph*ph).argmin(1);out=reps[nearest].copy();
  if not a.sparse:out[:,rr]=W[primary,rr[None,:],want[:,None]]
  for v0 in out:vals.append(addcol(v0,mask))
  for k in range(256):
   kd=min(hi,max(lo,k//16));kp=(k%16)>>(4-a.phase_bits);mapc[k]=out[(kd-lo)*len(phases)+kp]
 pred=mapc[key];stats['mixed_sample_columns']+=len(q);stats['exact_mixed_columns']+=int(np.all(pred==c,1).sum());stats['total_selector_tiles']+=pred.size;stats['exact_selector_tiles']+=int((pred==c).sum());stats['primary_depth_clamp_samples']+=int(((key//16<lo)|(key//16>hi)).sum())
 recipe.append((nativeID,primary,lo,hi,len(data),len(vals)));data.extend(vals)
C0=np.array(cols,np.uint8);R=np.array(recipe,np.int32);mp=np.array(data,np.uint32)
assert len(C0)<65536,(len(C0),'needs wider codebook')
np.save(O/'columns.npy',C0);np.save(O/'recipes.npy',R);np.save(O/'recipe-map.npy',mp.astype(np.uint16));bottom=np.unique(C0[:,15:18],axis=0);top=np.unique(C0[:,:15],axis=0);report=dict(cols=len(C0),physical_column_bytes=19*len(C0),unique_top15_strips=len(top),unique_bottom_triples=len(bottom),recipe_count=len(R),map_entries=len(mp),map_bytes=2*len(mp),recipe_descriptor_bytes=5*len(R),depth_pad=a.depth_pad,primary_phase_bits=a.phase_bits,sparse_observed_material_profiles=a.sparse,primary_depth_band_range_hist=dict((str(k),int(v))for k,v in zip(*np.unique(R[:,3]-R[:,2]+1,return_counts=True))),**dict((k,int(v))for k,v in stats.items()));report['primary_observed_exact_sample_fraction']=report['primary_exact_sample_count']/nSamples;report['primary_plus_secondary_exact_sample_fraction']=report['p+s_exact_sample_count']/nSamples;report['adaptive_coarse_secondary_exact_sample_fraction']=report['p+coarse-s_exact_sample_count']/nSamples;report['direct_vocabulary_exact_sample_tile_fraction']=report['exact_selector_tiles']/report['total_selector_tiles'];(O/'vocabulary.json').write_text(json.dumps(report,indent=2));print(report)
