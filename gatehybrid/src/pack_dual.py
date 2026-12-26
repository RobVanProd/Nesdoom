"""Deduplicate byte-identical rows exactly, dedicate one real freed PRG
bank to a second material dictionary. 9-bit indices, physical 96..104
index banks + 94/105 art banks + 95 code/metadata; same mapper capacity."""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('compact');p.add_argument('radial');p.add_argument('out');a=p.parse_args();C=Path(a.compact);B=Path(a.radial);O=Path(a.out);O.mkdir(exist_ok=True)
for f in C.iterdir():
 if f.is_file() and f.suffix not in ('.o','.map','.lbl'):(O/f.name).write_bytes(f.read_bytes())
G=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);P=np.load(B/'profile-selectors.npy');R=np.load(B/'ray-ids.npy');E=np.load(B/'edge-ids.npy');groups=np.fromfile(B/'groups.bin',np.uint8);assert P.shape==(2,512,18)
for group,b in enumerate([80,91]):
 art=np.full((2,16,256),255,np.uint8)
 for i in range(2):art[i,:15]=P[group,i*256:(i+1)*256,:15].T
 (O/f'raw{b}.bin').write_bytes(art.tobytes())
 for j in range(3):(O/f'local-bottom{j}{"g1"if group else ""}.bin').write_bytes(P[group,:,15+j].tobytes())
(O/'local-edge-meta.bin').write_bytes((B/'edge-meta.bin').read_bytes())
bank=np.full((2,16,32),255,np.uint8);lo=np.zeros_like(bank);hi=np.zeros_like(bank)
raw=[bytearray(b'\xff'*8192)for _ in range(9)];rec={};pos=0;alloc={}
edges=np.flatnonzero(E[:,0]!=65535);norm=np.flatnonzero(E[:,0]==65535)
for row in list(edges)+list(norm):
 edge=E[row,0]!=65535;ids=E[row]if edge else R[row];N=len(ids)
 v=(ids&255).astype(np.uint8).tobytes()+np.packbits(ids>>8,bitorder='little').tobytes();assert len(v)==N*9//8
 if v in rec:p0=rec[v]
 else:
  n=len(v)//144
  if pos%56+n>56:pos=(pos//56+1)*56
  p0=pos;rec[v]=p0;pos+=n
  assert pos<=9*56,(pos,len(rec))
  b=p0//56;off=(p0%56)*144;raw[b][off:off+len(v)]=v
 alloc[int(row)]=p0
 assert np.array_equal(np.frombuffer(v[:N],np.uint8).astype(np.uint16)+256*np.unpackbits(np.frombuffer(v[N:],np.uint8),bitorder='little').astype(np.uint16),ids)
for d,y,x in np.argwhere(G!=65535):
 row=int(G[d,y,x]);p0=alloc[row];b=p0//56;off=(p0%56)*144
 edge=E[row,0]!=65535
 bank[d,y,x]=(0 if edge else 128)+96+b;lo[d,y,x]=off&255;hi[d,y,x]=(128+(off>>8))|(32*groups[row])
for i,v in enumerate(raw):(O/f'raw{82+i}.bin').write_bytes(v)
for k,v in [('bank',bank),('lo',lo),('hi',hi)]:(O/f'local-{k}.bin').write_bytes(v.tobytes())
s=(O/'region.inc').read_text().replace('.segment "ROW81"\n.incbin "raw81.bin"','.segment "ROW81"\n.include "local-render.inc"');(O/'region.inc').write_text(s)
m=json.load(open(B/'layout.json'));m['physical_usage']={'art_banks':[94,105],'routine_bottom_lookup_bank':95,'index_banks':list(range(96,96+(pos+55)//56)),'packed_144byte_row_slots':pos,'edge_256heading_rows':len(edges),'original_state_rows':len(R),'unique_row_records':len(rec),'byte_identical_shared_rows':len(R)-len(rec),'ray_index_bytes':144*pos}
(O/'local-layout.json').write_text(json.dumps(m,indent=2));print(m['physical_usage'])
