"""Real NES controller input for connected corridor and matched legacy
room controls. No camera/RAM writes or path-dependent source fitting."""
import sys
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]);P.mkdir(parents=True,exist_ok=True)
def seq(n,*r):P.joinpath(n+'.route.pad').write_bytes(bytes(v for k,v in r for _ in range(k)))
base=[(132,0),(1,16),(8,0)]
seq('portal',*base,(145,8),(8,0),(145,4),(8,0),(256,1),(8,0))
seq('far-turn',*base,(120,8),(8,0),(256,1),(8,0),(120,4),(8,0))
seq('corridor-diagonal',*base,(75,8),(8,0),(32,1),(35,8),(8,0),(35,4),(32,2),(8,0),(65,8),(8,0),(65,4),(8,0))
seq('legacy-turn',*base,(256,1),(8,0))
seq('legacy-cardinal',*base,(12,8),(8,0),(12,4),(128,1),(20,8),(8,0),(20,4),(64,2),(20,8),(8,0),(20,4),(128,1),(20,8),(8,0),(20,4),(8,0))
seq('legacy-diagonal',*base,(32,1),(10,8),(8,0),(10,4),(64,1),(10,8),(8,0),(10,4),(64,1),(10,8),(8,0),(10,4),(64,1),(10,8),(8,0),(10,4),(8,0))
seq('legacy-offaxis',*base,(64,1),(5,8),(64,2),(8,0),(12,8),(8,0),(12,4),(8,0),(256,1),(8,0))
rng=np.random.default_rng(59488);r=bytearray([0]*132+[16]+[0]*8+[8]*100+[0]*8)
for i in range(170):
 n=int(rng.integers(4,28));bit=int(rng.choice([0,1,2,4,8,5,6,9,10]));r.extend([bit]*n)
 if i in (55,109):r.extend([16,0,0,8]*1+[8]*90)
(P/'stress.route.pad').write_bytes(r)
seq('legacy-wall',*base,(128,1),(80,8),(8,0),(30,4),(8,0),(64,2),(80,8),(8,0),(20,4),(8,0))
