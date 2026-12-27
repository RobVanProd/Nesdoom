"""Three controller-reached stationary full-turn probes at the original
exact-angle edge, adjacent rounded interior, and inner blend band."""
import json,hashlib
from pathlib import Path
p=Path('gatehybrid-final/inputs/tour.pad').read_bytes()
O=Path('sentinelgate-final/inputs');report=[]
for opened in (False,True):
 b=bytearray(p[:2376])+bytes([8])*36
 if opened:b+=bytes([64,0,64,0])+bytes(6)
 b+=bytes([8])*10+bytes(12)
 turns=[]
 for label,num in [('outer_edge',0),('adjacent_interior',2),('inner_band',3)]:
  b+=bytes([8])*num+bytes(12)
  s=len(b);b+=bytes([1])*256;turns.append(dict(label=label,start=s,end=len(b)))
  b+=bytes(12)
 b+=bytes([4])*5+bytes(12)
 name='turn-'+('open'if opened else'closed')
 (O/(name+'.pad')).write_bytes(b);report.append(dict(route=name,door_held=opened,turns=turns,total_callbacks=len(b),steps=256,sha256=hashlib.sha256(b).hexdigest()))
(O/'turn-spec.json').write_text(json.dumps(report,indent=2))
