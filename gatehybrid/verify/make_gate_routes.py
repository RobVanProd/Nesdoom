"""Two independently specified native-controller continuations from the
verified existing Hangar tour. The common prefix merely reaches the first
gate; no screenshot, memory injection or path baked into either ROM."""
import argparse,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('tour');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True);base=Path(a.tour).read_bytes();assert hashlib.sha256(base).hexdigest()=='9c8653b558095374a413d1f8019b25298ec3a1d87f23d7b54a6fe629320ab23c'
q=bytearray(base[:2376]);q+=bytes([8])*85;q+=bytes([0])*5;q+=bytes([4])*12;q+=bytes([1])*16;q+=bytes([8])*5;q+=bytes([2])*16;q+=bytes([8])*25;q+=bytes([64,0])*2;q+=bytes([8])*80;q+=bytes([4])*55;q+=bytes([1])*32;q+=bytes([2])*64;q+=bytes([1])*32;q+=bytes([4])*40;q+=bytes([0])*10
(O/'gate-route.pad').write_bytes(q)
d=bytearray(base[:2376])+bytearray([8]*26+[2]*64+[8]*11+[1]*64+[8]*50+[0]*6+[4]*7+[1]*18+[8]*8+[2]*18+[8]*18+[64,0]*2+[8]*64+[4]*50+[1]*48+[2]*96+[1]*48+[4]*30+[0]*10)
(O/'gate-heldout.pad').write_bytes(d)
assert hashlib.sha256(q).hexdigest()=='588814f86e5d3b5406d6bd6967a5b2a732a83ccd3945f31d21727dd545a651be'
assert hashlib.sha256(d).hexdigest()=='85f7d120759192aed0ccadd931c12b2dc62181532b7fd1e2e2594b240765b945'
print('Two exact controller files:',len(q),len(d))
