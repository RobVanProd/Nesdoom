"""How much source UV is recoverable without expanding the live strip ID?
Read actual optimized V20 open-state codeword and independent exact
source ray texture coordinates generated offline for the same 805,376
directions. Separate texture identity, texture U phase, V base, depth;
whole-cell disjoint holdout. This is a best-possible classifier bound,
not a rendered result or claim of usable native texture.
"""
import argparse,json,collections,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('uv');p.add_argument('v20');p.add_argument('out');a=p.parse_args()
U=Path(a.uv);V=Path(a.v20);D=np.load(V/'appearance-training.npz');C,app=[D[k]for k in ('cells','angle_apps')];P=np.loadtxt(U/'profiles.txt',dtype=np.int32)
ptr=np.loadtxt(U/'profile-ptr.txt',dtype=np.int32);rle=(U/'profile-rle.bin').read_bytes();states=np.array([int(s.split()[0])for s in (U/'states.txt').read_text().splitlines()]);dims=np.loadtxt(U/'source-texture-dims.txt',dtype=np.int32);raw=np.empty(app.shape,np.int32)
for i,c in enumerate(C):
 off=ptr[c];j=0
 while j<256:
  e=rle[off];s=rle[off+1]+256*rle[off+2]+65536*rle[off+3];off+=4;raw[i,j:e+1]=states[s];j=e+1
R=P[raw];tex,u,v,dep,sl,sg,light=[R[:,:,k]for k in range(14,21)]
valid=(tex>=0)
train_cells=np.array([hashlib.sha256(f'uv-id:{int(c)}'.encode()).digest()[0]%5!=0 for c in C])
train=valid&train_cells[:,None];test=valid&~train_cells[:,None]
T=tex.clip(0);w=dims[T,0].clip(1);h=dims[T,1].clip(1)
classes={'tex':tex,'tex_U4':tex*4+(u*4//w),'tex_U8':tex*8+(u*8//w),'tex_U8_V8':tex*64+(u*8//w)*8+(v*8//h),'tex_U4_depth4':tex*16+(u*4//w)*4+(dep-1).clip(0)//16}
rec=np.zeros((len(D['columns']),7),np.int32);modecount=np.zeros(len(rec),np.int32);count=np.zeros(len(rec),np.int32);tc=np.zeros(len(rec),np.int32);records={}
for label,Y in classes.items():
  # Per ID modal source label trained independently, unseen not correct.
  tab=collections.Counter(zip(app[train].tolist(),Y[train].tolist()));best={}
  for (k,c),n in tab.items():
   if k not in best or n>best[k][1]:best[k]=(c,n)
  lookup=np.full(len(rec),-999,np.int32)
  for k,(c,n)in best.items():lookup[k]=c
  ix=app[test];y=Y[test];hits=int(np.sum(lookup[ix]==y));upper=collections.Counter(zip(ix.tolist(),y.tolist()));ub={}
  for (k,c),n in upper.items():ub[k]=max(ub.get(k,0),n)
  records[label]={'holdout':len(y),'train_mode_correct':hits,'heldout_oracle_upper_bound':sum(ub.values()),'known_ID':int(np.sum(lookup[ix]>=0))}
# Full source UV representative mode in coarse 8-U/4-V and depth 8-bin.
# Use selected close source IDs to produce real projected native tiles.
for k in np.unique(app[train]):
 x=P[raw[train&(app==k)]];count[k]=len(x)
 t=collections.Counter((int(z[14]),int(z[15])//8,int(z[16])//8,int(z[17])//8,int(z[18])//4,int(z[19]))for z in x)
 winner,n=t.most_common(1)[0];modecount[k]=n
 m=[z for z in x if (int(z[14]),int(z[15])//8,int(z[16])//8,int(z[17])//8,int(z[18])//4,int(z[19]))==winner]
 rec[k]=m[len(m)//2][14:21];tc[k]=sum(1 for z in x if z[14]==winner[0])
# More efficient by-ID supported counts for exact texture identity, phase,
# near distance. Choose only groups whose true source UV is predictable.
N=int(test.sum())
good=((modecount>=8)&(modecount/np.maximum(1,count)>=.65))
print(json.dumps(dict(source_directions=int(valid.size),near_uv_directions=int(valid.sum()),train=int(train.sum()),holdout=N,classes=records,coherent_near_IDs=int(good.sum()),coherent_train_rays=int(count[good].sum()),coherent_holdout_rays=int((test&good[app]).sum()),note='Threshold 65% coherent six-field source signature, ≥8 train rays; far geometry never receives a fabricated source UV.'),indent=2))
np.savez_compressed(a.out,representative=rec,count=count,modecount=modecount,texture_count=tc,raw=raw,valid=valid,train_cells=train_cells,apps=app)
