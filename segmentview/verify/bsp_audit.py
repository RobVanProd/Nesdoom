"""Compare physical source BSP SEG renderer with independent scalar
source linedef ray oracle on sealed actual 32-column source poses."""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('research');p.add_argument('out');a=p.parse_args();D=Path(a.research)
dt=np.dtype([('line','<u2'),('side','<u2'),('tex','<u2'),('ztop','<i2'),('eye','<i2'),('u','<f4'),('v','<f4'),('depth','<f4'),('part','u1'),('lo','u1'),('hi','u1')]);A=np.memmap(a.source,dt,mode='r').reshape(-1,18);valid=A['line']!=65535
md=np.dtype([(k,'<u2')for k in ('start','candidates','front','screen','columns','accepted','portal','axis','diagonal','visited','firstSolid')])
def hist(v):return dict(count=len(v),mean=float(v.mean()),p50=float(np.median(v)),p95=float(np.quantile(v,.95)),max=int(v.max()))
out={}
for p in sorted(D.glob('bsp-*.bin')):
 if p.name.endswith('-metrics.bin'):continue
 B=np.memmap(p,dt,mode='r').reshape(-1,18);match=(B['line']==A['line'])&(B['side']==A['side'])&(B['tex']==A['tex'])&(B['part']==A['part']);m=np.memmap(p.with_name(p.stem+'-metrics.bin'),md,mode='r')
 z=dict(views=len(m),source_rows=int(A.size),true_wall_rows=int(valid.sum()),wall_mask_equal=int(((B['line']!=65535)==valid).sum()),actual_source_wall_section_equal=int((match&valid).sum()),matched_wall_U_error=hist(np.abs(B['u'][valid&match]-A['u'][valid&match])),work={k:hist(m[k])for k in md.names if k!='start'},sector_panel={})
 for sec in (0,2,3,4,7,38):
  k=m['start']==sec;c=valid&np.repeat(k,32)[:,None]
  if c.sum():z['sector_panel'][str(sec)]=dict(source_views=int(k.sum()),true_wall_rows=int(c.sum()),exact_wall_rows=int(match[c].sum()),candidates=hist(m['candidates'][k]),projected_columns=hist(m['columns'][k]),actual_accepted=hist(m['accepted'][k]))
 out[p.stem]=z
Path(a.out).write_text(json.dumps(out,indent=2));print({k:(v['true_wall_rows'],v['actual_source_wall_section_equal'])for k,v in out.items()})
