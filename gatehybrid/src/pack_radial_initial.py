"""Pack the 512 material-strip dictionary, 9-bit per-ray row indices and
actual two-state spatial grid into exactly the 12 reclaimed MMC5 banks.
All other binary data including original CHR is byte-identical."""
import argparse,json,shutil
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('compact');p.add_argument('radial');p.add_argument('out');a=p.parse_args();C=Path(a.compact);B=Path(a.radial);O=Path(a.out);O.mkdir(exist_ok=True)
for f in C.iterdir():
 if f.is_file() and f.suffix not in ('.o','.map','.lbl'):(O/f.name).write_bytes(f.read_bytes())
G=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);P=np.load(B/'profile-selectors.npy');R=np.load(B/'ray-ids.npy');assert P.shape==(512,18)
# 94 is transposed same standard native row appearance format.
art=np.full((2,16,256),255,np.uint8)
for i in range(2):art[i,:15]=P[i*256:(i+1)*256,:15].T
(O/'raw80.bin').write_bytes(art.tobytes())
# 95 contains code + bottom rows and spatial pointer lookup.
for j in range(3):(O/f'local-bottom{j}.bin').write_bytes(P[:,15+j].tobytes())
bank=np.full((2,16,32),255,np.uint8);lo=np.zeros_like(bank);hi=np.zeros_like(bank)
raw=[bytearray(b'\xff'*8192)for _ in range(10)]
for d,y,x in np.argwhere(G!=65535):
 row=int(G[d,y,x]);b=row//56;off=(row%56)*144
 ids=R[row];v=(ids&255).astype(np.uint8).tobytes()+np.packbits(ids>>8,bitorder='little').tobytes();assert len(v)==144 and off+144<=8192
 raw[b][off:off+144]=v
 bank[d,y,x]=128+96+b;lo[d,y,x]=off&255;hi[d,y,x]=128+(off>>8)
 assert np.array_equal(np.frombuffer(v[:128],np.uint8).astype(np.uint16)+256*np.unpackbits(np.frombuffer(v[128:],np.uint8),bitorder='little').astype(np.uint16),ids)
for i,v in enumerate(raw):(O/f'raw{82+i}.bin').write_bytes(v)
for k,v in [('bank',bank),('lo',lo),('hi',hi)]:(O/f'local-{k}.bin').write_bytes(v.tobytes())
# row 81 maps into high switchable window for the local routine;
# compilation happens from source, no hidden host rendering.
s=(O/'region.inc').read_text().replace('.segment "ROW81"\n.incbin "raw81.bin"','.segment "ROW81"\n.include "local-render.inc"')
(O/'region.inc').write_text(s)
m=json.load(open(B/'layout.json'));m['physical_usage']={'art_bank':94,'routine_bottom_lookup_bank':95,'index_banks':list(range(96,96+(len(R)+55)//56)),'unused_reclaimed_bank_count':10-(len(R)+55)//56}
(O/'local-layout.json').write_text(json.dumps(m,indent=2));print(m['physical_usage'])
