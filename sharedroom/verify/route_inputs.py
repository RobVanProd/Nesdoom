"""Deterministic genuine NES pad bytes; no camera or RAM injection."""
from pathlib import Path
import numpy as np,sys
P=Path(sys.argv[1]);P.mkdir(exist_ok=True,parents=True)
r=bytes([0])*120+bytes([4])*48+bytes([0])*20+bytes([8])*32+bytes([1])*64+bytes([8])*45+bytes([2])*96+bytes([8])*38+bytes([1])*32+bytes([4])*46+bytes([0])*60
(P/'room.route.pad').write_bytes(r)
r=bytes([0])*120+bytes([2])*64+bytes([8])*70+bytes([1])*96+bytes([8])*60+bytes([0])*20+bytes([16])+bytes([0])*5+bytes([4])*55+bytes([1])*128+bytes([8])*80+bytes([0])*20
(P/'alternate.route.pad').write_bytes(r)
rng=np.random.default_rng(3481);r=bytearray([0]*120)
for i in range(130):
 n=int(rng.integers(4,28));bit=int(rng.choice([0,1,2,4,8,5,6,9,10]));r.extend([bit]*n)
 if i in (37,83):r.extend([16,0,0])
(P/'stress.route.pad').write_bytes(r)
(P/'spin.route.pad').write_bytes(bytes([0])*120+bytes([16])+bytes([0])*15+bytes([2])*64+bytes([0])*12+bytes([1])*128+bytes([0])*12+bytes([2])*64+bytes([0])*12)
(P/'wallface.route.pad').write_bytes(bytes([0])*60+bytes([2])*128+bytes([8])*50+bytes([0])*22+bytes([4])*32+bytes([1])*128+bytes([8])*30+bytes([1])*64+bytes([8])*45+bytes([2])*64+bytes([0])*30)
# Independent fixed sweep / fixed-yaw physical approach controls.
(P/'fullturn.route.pad').write_bytes(bytes([0])*120+bytes([16])+bytes([0])*10+bytes([1])*256+bytes([0])*10)
(P/'approach.route.pad').write_bytes(bytes([0])*120+bytes([16])+bytes([0])*10+bytes([2])*128+bytes([0])*10+bytes([8])*50+bytes([0])*12+bytes([4])*46+bytes([0])*12)
(P/'approach-north.route.pad').write_bytes(bytes([0])*120+bytes([16])+bytes([0])*10+bytes([8])*36+bytes([0])*8+bytes([4])*62+bytes([0])*12)
def seq(name,*parts):
 P.joinpath(name+'.route.pad').write_bytes(bytes(x for n,v in parts for x in [v]*n))
seq('approach-east',(132,0),(1,16),(8,0),(64,1),(8,0),(52,8),(8,0),(52,4),(8,0))
seq('approach-west',(132,0),(1,16),(8,0),(64,2),(8,0),(52,8),(8,0),(52,4),(8,0))
seq('approach-offset',(132,0),(1,16),(8,0),(64,1),(6,8),(64,2),(8,0),(49,8),(8,0),(49,4),(8,0),(256,1),(8,0))
# New independent off-axis, oblique-heading and diagonal controls.
# Geometry compiler does not read any input streams.
seq('approach-odd',(132,0),(1,16),(8,0),(64,1),(5,8),(64,2),(8,0),(49,8),(8,0),(49,4),(8,0),(256,1),(8,0))
seq('diag-ne',(132,0),(1,16),(8,0),(32,1),(8,0),(48,8),(8,0),(48,4),(8,0))
seq('diag-se',(132,0),(1,16),(8,0),(96,1),(8,0),(48,8),(8,0),(48,4),(8,0))
seq('diag-nw',(132,0),(1,16),(8,0),(32,2),(8,0),(48,8),(8,0),(48,4),(8,0))
seq('diag-sw',(132,0),(1,16),(8,0),(96,2),(8,0),(48,8),(8,0),(48,4),(8,0))
seq('diag-offset',(132,0),(1,16),(8,0),(64,1),(5,8),(32,2),(8,0),(48,8),(8,0),(48,4),(8,0),(256,2),(8,0))
seq('approach-oblique',(132,0),(1,16),(8,0),(9,1),(8,0),(48,8),(8,0),(48,4),(8,0))
