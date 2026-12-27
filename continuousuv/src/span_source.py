"""Fresh source-only all-32-column held-out view tasks. Training cells
remain excluded. No map artwork or generated task bytes to Git."""
import argparse,hashlib,numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('world');p.add_argument('source');p.add_argument('out');a=p.parse_args();W=Path(a.world);P=Path(a.source);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);C=np.load(W/'cells.npy').astype(int);H=np.load(W/'held-cells.npy');A=[]
for k in np.flatnonzero(H):
 c=int(C[k]);x0=-800+c%160*32+16;y0=-2016-c//160*32-16;h=int.from_bytes(hashlib.sha256(f'V33-independent-span-{c}'.encode()).digest()[:4],'little')
 for j,(dx,dy) in enumerate([(11,-7),(-5,13)]):
  yaw=(h+79*j)&255;door=0 if j==0 else 15
  for col in range(32):A.append((x0+dx,y0+dy,yaw,door,0,k,col,j))
np.array(A,dt).tofile(O/'tasks.bin');(O/'source.txt').write_bytes((P/'source.txt').read_bytes());print(len(A))
