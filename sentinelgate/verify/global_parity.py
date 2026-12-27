"""Actual native raster parity outside the local renderer, accounting
for the measured one-callback pixel publication lag."""
import csv,json,sys,numpy as np
from pathlib import Path
B,C,O=map(Path,sys.argv[1:])
out={};fail=[]
for f in sorted(C.glob('*.csv')):
 a=list(csv.DictReader(open(B/f.name)));t=list(csv.DictReader(open(f)));r=np.fromfile(C/(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048)
 assert len(a)==len(t)==len(r)
 g=[i for i in range(1,len(t))if t[i-1]['mode']=='1' and not r[i-1,0x6ef]]
 local=[i for i in range(1,len(t))if t[i-1]['mode']=='1' and r[i-1,0x6ef]]
 mismatch=[i for i in g if a[i]['scenery_hash']!=t[i]['scenery_hash']]
 if mismatch:fail.extend([(f.name,i)for i in mismatch[:10]])
 out[f.stem]=dict(callbacks=len(t),global_scenery_samples=len(g),local_scenery_samples=len(local),global_scenery_mismatches=len(mismatch))
z=dict(per_route=out,totals={k:sum(q[k]for q in out.values())for k in next(iter(out.values()))},first_mismatches=fail)
O.write_text(json.dumps(z,indent=2));print(z['totals']);assert not fail
