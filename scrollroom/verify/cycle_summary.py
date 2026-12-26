"""Cycle observer proof markers: marker5 is deliberately safe forced
blank after the sprite-zero wait, not sprite-zero hit itself."""
import csv,json,sys
from pathlib import Path
B=Path(sys.argv[1]);out={}
for v in ('yaw','lateral'):
 p=B/(v+'-final');t=list(csv.DictReader(open(p/'stress-cycle.csv')));M={};i=None
 for l in (p/'stress-cycle.log').read_text().splitlines():
  z=l.split()
  if len(z)==2 and z[0]=='HOSTFRAME':i=int(z[1]);M[i]={}
  elif len(z)==3 and z[0]=='MARK'and i is not None:M[i][int(z[1])]=int(z[2])
 q=[r for i,r in M.items()if all(k in r for k in (1,4,5,6))and t[i]['mode']=='1']
 out[v]=dict(callbacks=len(q),max_logic_cycles=max(r[4]-r[1]for r in q),min_logic_to_safe_blank_cycles=min(r[5]-r[4]for r in q),min_safe_blank_cycle=min(r[5]for r in q),max_safe_blank_cycle=max(r[5]for r in q),min_attr_upload_cycles=min(r[6]-r[5]for r in q),max_attr_upload_cycles=max(r[6]-r[5]for r in q),max_completion_cycle=max(r[6]for r in q),late=sum(int(r['late'])!=0 for r in t if r['mode']=='1'))
print(json.dumps(out,indent=2))
