"""Extend original successful/missed pilot-generated routes. These are
controller bytes, not calls into game internals, and not used in ROM build."""
import random,sys
from pathlib import Path
d=Path(sys.argv[1]);p=(d/'health-hit.pad').read_bytes()
(d/'reset-pickup.pad').write_bytes(p+bytes([255])+p)
for seed in [17,51,93]:
 rng=random.Random(seed);b=bytearray(p[:132])
 for _ in range(220):
  pad=rng.choice([0,1,2,4,8,8,8,9,10,5,6,64,72,136,128,129,130])
  b.extend([pad]*rng.randint(3,27))
 (d/f'random-{seed}.pad').write_bytes(b)
p=(d/'ammo-hit.pad').read_bytes()
(d/'reenter-ammo.pad').write_bytes(p+bytes([128])*12+bytes([4])*8+bytes([8])*8+bytes([0])*90)
