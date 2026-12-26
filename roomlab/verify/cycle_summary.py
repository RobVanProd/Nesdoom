import sys,csv,json
from pathlib import Path
root=Path(sys.argv[1]);out={}
for v in ('raw','tone','dither'):
 p=root/(v if v!='raw'else '')
 trace=list(csv.DictReader(open(p/'stress-cycle.csv')));M={};i=None
 for l in (p/'stress-cycle.log').read_text().splitlines():
  z=l.split()
  if len(z)==2 and z[0]=='HOSTFRAME':i=int(z[1]);M[i]={}
  elif len(z)==3 and z[0]=='MARK'and i is not None:M[i][int(z[1])]=int(z[2])
 q=[v for i,v in M.items()if all(k in v for k in [1,4,5,6])and trace[i]['mode']=='1']
 out[v]=dict(callbacks_with_native_markers=len(q),max_logic_cycles=max(x[4]-x[1]for x in q),min_to_sprite_zero_cycles=min(x[5]-x[4]for x in q),max_native_publication_cycles=max(x[6]-x[5]for x in q),min_native_publication_cycles=min(x[6]-x[5]for x in q),late_flags=sum(int(r['late'])!=0 for r in trace if r['mode']=='1'))
print(json.dumps(out,indent=2))
