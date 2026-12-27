"""Center-cell exact screen ray + real door state, from sealed source tasks.
No input trace or pixel lookup. Only world position moves to its cell center."""
import argparse,numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('plane');p.add_argument('world');p.add_argument('out');a=p.parse_args();P=Path(a.plane);W=Path(a.world);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','u2'),('phase','u1'),('kind','u1')])
A=np.fromfile(P/'tasks.bin',dt);C=np.load(W/'cells.npy')[A['cell']].astype(int)
A['x']=-800+C%160*32+16;A['y']=-2016-C//160*32-16;A.tofile(O/'tasks.bin');(O/'source.txt').write_bytes((P/'source.txt').read_bytes())
print(len(A))
