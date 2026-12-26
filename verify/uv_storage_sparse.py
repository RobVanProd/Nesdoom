"""Native packed-map storage audit for additional world-anchored U phase.
Decode the actual V20 raw banks, compare static state IDs, and evaluate
additional direct art IDs for (existing geometry, actual original texture,
quarter-U). No gate/patch/collision changed. We do not select a route."""
import argparse,json,re,collections,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('uv');p.add_argument('recover');p.add_argument('out');a=p.parse_args()
B=Path(a.baseline);U=Path(a.uv);D=np.load(a.recover);R=D['raw'];P=np.loadtxt(U/'profiles.txt',dtype=np.int32);dims=np.loadtxt(U/'source-texture-dims.txt',dtype=np.int32);tex=P[R,14];uu=P[R,15];valid=D['valid']
rows=np.empty(R.shape,np.uint16);descB=np.fromfile(B/'desc-bank.bin',np.uint8);descS=np.fromfile(B/'desc-slot.bin',np.uint8);dense=np.fromfile(B/'dense-group.bin',np.uint8);rb=[(B/f'raw{i}.bin').read_bytes() for i in range(112)];pack=json.load(open(B/'packing.json'))
def seq(label):return np.array([int(x)for x in re.search(rf'{label}: .byte ([0-9,]+)',(B/'region.inc').read_text())[1].split(',')])
dB=seq('denseBanks');dP=seq('densePages');bBase=int(seq('blockBank')[0])-128;direct=descB>=128
for i,(bank,slot)in enumerate(zip(descB.astype(int),descS.astype(int))):
 if bank>=128:
  k=dense[(bank-128-14)*32+slot];page=(dP[k]-160)*256;pl=rb[dB[k]-14][page:page+512]
  pal=np.frombuffer(pl[:256],np.uint8).astype(np.uint16)+256*np.frombuffer(pl[256:],np.uint8).astype(np.uint16)
  rows[i]=pal[np.frombuffer(rb[bank-128-14][slot*256:slot*256+256],np.uint8)]
 else:
  ref=np.frombuffer(rb[bank-14][slot*128:slot*128+128],'<u2')
  for j,k in enumerate(ref.astype(int)):
   rows[i,j*4:j*4+4]=np.frombuffer(rb[bBase-14+k//1024][(k%1024)*8:(k%1024)*8+8],'<u2')
base=rows.copy();static=(base&0xc000)==0
assert np.array_equal(base[static],D['apps'][static])
# Verify decoded unique compressed records count exactly.
oldBlock=len(np.unique(base[~direct].reshape(-1,4),axis=0));assert oldBlock==pack['blocks'],(oldBlock,pack['blocks'])
# Actual phase uses world U coordinate modulo actual texture size. Only
# near terminal walls in static states (patch/gate fallback explicit).
phase=uu*4//dims[np.maximum(0,tex),0];good=static&valid&~direct[:,None]
allkeys=np.stack([base[good],tex[good],phase[good]],axis=1)
keys,n=np.unique(allkeys,axis=0,return_counts=True)
from collections import defaultdict
# Each source state already has several phase classes: additional ID
# only if ≥12 rays. Cost upper bound: actual number of distinct physical
# compressed four-angle block locations affected (not just message size).
# Prioritize coverage / pressure, no recorded route data.
positions=defaultdict(list)
for k,(i,j) in zip(map(tuple,allkeys),np.argwhere(good)):positions[k].append((int(i),int(j)))
group=[]
for k,n0 in zip(map(tuple,keys),n):
 if n0<12:continue
 q=np.array(positions[k]);groupsMask=collections.defaultdict(int)
 for i,j in q:groupsMask[int(i),int(j)//4]|=1<<(int(j)%4)
 cost=len(set((tuple(base[i,4*j:4*j+4]),mask)for (i,j),mask in groupsMask.items()))
 # For coverage reward dense regions but allow general near geometry.
 group.append((int(n0)/max(1,cost),int(n0),cost,k,q))
group.sort(reverse=True,key=lambda a:(a[0],a[1],a[3]))
def encode_stats(q):
 blockCount=len(np.unique(q[~direct].reshape(-1,4),axis=0))
 # Match actual deterministic dense-region packing.
 regs=[]
 for i in sorted(np.flatnonzero(direct),key=lambda i:-len(set(q[i]))):
  s=set(q[i]);best=-1;score=257
  for j,p in enumerate(regs):
   n=len(s-p)
   if n<score and len(p)+n<=256:best=j;score=n
   if n==0:break
  if best<0:best=len(regs);regs.append(set())
  regs[best].update(s)
 return blockCount,len(regs)
assert encode_stats(base)==(oldBlock,pack['dense_palettes'])
# Max 6144+512 IDs burns exactly one spare appearance bank. Then
# at most one extra block/dense bank can fit into real PRG budget.
# Evaluate fixed prefixes not selected from screenshots.
result=[];q=base.copy();n0=len(np.load(B/'appearance-training.npz')['columns']);picked=[]
for k,g in enumerate(group[:512]):
 _,count,cost,key,ij=g;new=n0+k
 q[ij[:,0],ij[:,1]]=new;picked.append((key,ij))
 if k+1 not in (8,16,24,32,48,64,96,128,160,192,256,384,512):continue
 blocks,pals=encode_stats(q)
 banks=pack['raw_banks']+math.ceil(blocks*8/8192)-math.ceil(oldBlock*8/8192)+math.ceil(pals/16)-math.ceil(pack['dense_palettes']/16)+math.ceil((k+1)/512)
 sel=q!=base
 result.append(dict(added_IDs=k+1,near_rays=int(sel.sum()),near_fraction=float(sel.sum()/valid.sum()),known_static_near_fraction=float(sel.sum()/good.sum()),distinct_blocks=blocks,extra_blocks=blocks-oldBlock,dense_palettes=pals,required_raw_banks=banks,spare_raw_banks=112-banks,holdout_near_rays=int((sel&~D['train_cells'][:,None]).sum()),affected_cells=int(sel.any(1).sum())))
 if banks<=112:
  np.savez_compressed(a.out,base=base,rows=q,keys=np.array([x[0]for x in picked]),near_valid=valid,direct=direct)
print(json.dumps(dict(near_source_rays=int(valid.sum()),eligible_static_near_rays=int(good.sum()),baseline_blocks=oldBlock,baseline_raw_banks=pack['raw_banks'],total_variant_groups=len(group),variants=result,note="actual decoded V20 native static rows and native compressed block + dense grouping. All preexisting geometry IDs and non-static records unchanged. Prefix by native near-ray coverage/physical affected-block cost, not route. Extra appearance IDs assume exactly duplicated existing geometry/bottom/meta with UV-art-only top rows, no code additions or extra PPU writes. Timing remains untested."),indent=2))
