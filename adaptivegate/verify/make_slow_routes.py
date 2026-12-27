"""Independent controller-only gate approach/retreat controls.
Slow movement, no RAM injection. First two routes start at a genuine
prior tour reachability checkpoint: closed and held-open gate. Second
pair turn north before approaching, disjoint lateral poses.
"""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('tour');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
base=Path(a.tour).read_bytes();assert hashlib.sha256(base).hexdigest()=='9c8653b558095374a413d1f8019b25298ec3a1d87f23d7b54a6fe629320ab23c'
# Real button sampling: one forward/reverse pulse, two stationary ticks.
def slow(k,n):return bytes([k,0,0])*n
def route(name,offset,open_gate):
 d=bytearray(base[:2376])
 if offset:
  # At x1374.75 source corridor has room to step north, then face east.
  d+=bytes([8])*26+bytes([2])*64+bytes([8])*7+bytes([1])*64
  d+=bytes([8])*10
 else:d+=bytes([8])*36
 if open_gate:d+=bytes([64,0,64,0])+bytes([0])*6
 d+=bytes([0])*12
 start=len(d);d+=slow(8,70 if open_gate else 28);mid=len(d);d+=bytes([0])*12;back=len(d);d+=slow(4,70 if open_gate else 28);end=len(d);d+=bytes([0])*12
 (O/(name+'.pad')).write_bytes(d)
 return dict(route=name,door_held=open_gate,lateral_offset=offset,approach=[start,mid],retreat=[back,end],total_callbacks=len(d),sha256=hashlib.sha256(d).hexdigest())
q=[route(f'slow-{name}-{label}',offset,d)for name,offset in [('south',False),('offset',True)]for label,d in [('closed',False),('open',True)]]
(O/'slow-route-spec.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
