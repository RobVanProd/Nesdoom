"""Exact variable-length radial rows. A 4u sibling in the first truly
blended band may share its other sibling: sixteen heading-mask bytes,
replacement 9-bit IDs, and one physical pointer. No approximation in
decoding this additional compression. Pack within the same reclaimed
12 real MMC5 banks; one 512-profile dictionary.
"""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('compact');p.add_argument('adaptive');p.add_argument('out');a=p.parse_args();C=Path(a.compact);B=Path(a.adaptive);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
for f in C.iterdir():
 if f.is_file()and f.suffix not in ('.o','.map','.lbl'):(O/f.name).write_bytes(f.read_bytes())
G=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26,2);P=np.load(B/'profile-selectors.npy');R=np.load(B/'ray-ids.npy');J=json.load(open(B/'layout.json'));assert P.shape==(512,18)and G.max()<=65535
art=np.full((2,16,256),255,np.uint8)
for i in range(2):art[i,:15]=P[i*256:(i+1)*256,:15].T
(O/'raw80.bin').write_bytes(art.tobytes())
for j in range(3):(O/f'local-bottom{j}.bin').write_bytes(P[:,15+j].tobytes())
# A delta is exact to the compiled 4u radial target, only used when smaller.
# No mixed geometry row may require a sparse decode: its cache shares
# the existing global angular cache and both representations need it.
# Choose 9-bit exact spatial siblings without nested references instead.
# Entirely local rows need no global ray work and use the spare cache.
coords={}
for d,y,x,h in np.argwhere(G!=65535):
 coords[int(G[d,y,x,h])]=(int(d),int(y),int(x)*2+int(h))
coords=np.array([coords[j]for j in range(len(R))]);non=np.all(R!=511,axis=1)
near=(np.abs(coords[:,None,2]-coords[None,:,2])+2*np.abs(coords[:,None,1]-coords[None,:,1])<=4)&(coords[:,None,0]==coords[None,:,0]);np.fill_diagonal(near,False)
diffs=np.count_nonzero(R[:,None]!=R[None,:],axis=2);diffs[~near]=999
choices=sorted((int(diffs[j,k]),j,int(k))for j in range(len(R))if non[j]for k in np.flatnonzero(diffs[j]<60))
delta={};bases=set();used=len(np.unique(R,axis=0))*144
for n,j,k in choices:
 if j in delta or j in bases or k in delta:continue
 mask=R[j]!=R[k];size=20+n+(n+7)//8
 if size>=144:continue
 delta[j]=(k,mask,n,size);bases.add(k);used-=144-size
 if used<=81200:break
assert all(non[j]for j in delta)
def fullrow(r):return (r&255).astype(np.uint8).tobytes()+np.packbits(r>>8,bitorder='little').tobytes()
full={j:('full',fullrow(r))for j,r in enumerate(R)if j not in delta}
assert all(q in full for q,_,_,_ in delta.values())
records={k:144 for k in full.values()}
for j,(base,diff,n,size)in delta.items():records[('delta',j)]=size
banks=[];loc={}
for key,size in sorted(records.items(),key=lambda z:(-z[1],str(z[0]))):
 i=next((i for i,b in enumerate(banks)if b+size<=8192),None)
 if i is None:i=len(banks);banks.append(0)
 loc[key]=(i,banks[i]);banks[i]+=size
assert len(banks)<=10,(len(banks),banks,sum(banks))
raw=[bytearray(b'\xff'*8192)for _ in range(10)]
for key,size in records.items():
 i,o=loc[key]
 if key[0]=='full':v=key[1]
 else:
  j=key[1];base,diff,n,_=delta[j];b0,o0=loc[full[base]]
  val=R[j,diff];v=bytes([128+96+b0,o0&255,128+(o0>>8),n])+np.packbits(diff,bitorder='little').tobytes()+(val&255).astype(np.uint8).tobytes()+np.packbits(val>>8,bitorder='little').tobytes()
 assert len(v)==size;raw[i][o:o+size]=v
# All exact native physical references must decode back to intended rows.
def decode(k):
 i,o=loc[k];v=raw[i][o:o+records[k]]
 if k[0]=='full':return np.frombuffer(v[:128],np.uint8).astype(np.uint16)+256*np.unpackbits(np.frombuffer(v[128:],np.uint8),bitorder='little').astype(np.uint16)
 b,lo,hi,n=v[:4];o0=(hi-128)*256+lo;z=raw[(b&127)-96][o0:o0+144];r=np.frombuffer(z[:128],np.uint8).astype(np.uint16)+256*np.unpackbits(np.frombuffer(z[128:],np.uint8),bitorder='little').astype(np.uint16)
 mask=np.unpackbits(np.frombuffer(v[4:20],np.uint8),bitorder='little').astype(bool);assert n==mask.sum();r[mask]=np.frombuffer(v[20:20+n],np.uint8).astype(np.uint16)+256*np.unpackbits(np.frombuffer(v[20+n:],np.uint8),bitorder='little')[:n].astype(np.uint16);return r
for j,r in enumerate(R):assert np.array_equal(decode(('delta',j)if j in delta else full[j]),r),j
for i,v in enumerate(raw):(O/f'raw{82+i}.bin').write_bytes(v)
# Main grid lower half; one compact page per field for upper halves in
# the transition strips. Half index calculated from actual camera FX.
bank=np.full((2,16,32),255,np.uint8);lo=np.zeros_like(bank);hi=np.zeros_like(bank);AB=np.full((2,16,8),255,np.uint8);AL=np.zeros_like(AB);AH=np.zeros_like(AB);bands=int(J['bands']);assert bands<=4
for d,y,x,h in np.argwhere(G!=65535):
 if h and min(x,25-x)>=bands:continue
 j=int(G[d,y,x,h]);key=('delta',j)if j in delta else full[j];i,o=loc[key];b=96+i+(0 if j in delta else 128)
 if h:
  k=x if x<bands else x-(26-bands)+bands;AB[d,y,k]=b;AL[d,y,k]=o&255;AH[d,y,k]=128+(o>>8)
 else:bank[d,y,x]=b;lo[d,y,x]=o&255;hi[d,y,x]=128+(o>>8)
for k,z in [('bank',bank),('lo',lo),('hi',hi),('alt-bank',AB),('alt-lo',AL),('alt-hi',AH)]:(O/f'local-{k}.bin').write_bytes(z.tobytes())
s=(O/'region.inc').read_text().replace('.segment "ROW81"\n.incbin "raw81.bin"','.segment "ROW81"\n.include "local-render.inc"');(O/'region.inc').write_text(s)
(O/'adaptive-constants.inc').write_text(f'ADAPT_BANDS={bands}\n')
if (B/'projection-map.npy').exists():
 M=np.load(B/'projection-map.npy');assert M.shape==(3,512)and np.array_equal(M[1],np.arange(512))
 for z,name in [(0,'center'),(2,'outer')]:
  q=M[z];(O/f'local-{name}-low.bin').write_bytes((q&255).astype(np.uint8).tobytes());(O/f'local-{name}-high.bin').write_bytes(np.packbits(q>>8,bitorder='little').tobytes())
 (O/'local-proj-zones.bin').write_bytes((B/'projection-zones.bin').read_bytes())

J['packing']=dict(full_records=len(set(full.values())),delta_records=len(delta),delta_replacements=sum(q[2]for q in delta.values()),logical_record_bytes=sum(records.values()),physical_index_banks=len(banks),bank_used_bytes=banks,all_state_rows_exact=True,original_all_full_unique_bytes=len(np.unique(R,axis=0))*144,index_free_bytes=81920-sum(records.values()),delta_state_indices=sorted(delta))
(O/'adaptive-layout.json').write_text(json.dumps(J,indent=2));print({k:v for k,v in J['packing'].items()if k!='delta_state_indices'})
