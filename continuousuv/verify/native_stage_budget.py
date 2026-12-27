"""Measure actual unchanged V31G logic/render/expand/plane/actors and
publication stages on the hard recorded native controller route."""
import argparse,csv,json,numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('baseline_cycles_stem');p.add_argument('out');a=p.parse_args();D=Path(a.baseline_cycles_stem);r=list(csv.DictReader(open(D.with_suffix('.csv'))));M={};i=-1
for l in open(D.with_suffix('.log')):
 t=l.split()
 if not t:continue
 if t[0]=='HOSTFRAME':i=int(t[1]);M[i]={}
 elif t[0]=='MARK':M.setdefault(i,{})[int(t[1])]=int(t[2])
n={k:[]for k in ('logic','render','expand','floor','actors','publish','margin')};hard=[]
for i,v in enumerate(r):
 if v['mode']!='1' or not all(k in M.get(i,{})for k in (1,2,3,4,5,6,7,8,9)):continue
 m=M[i];g={'logic':m[2]-m[1],'render':m[7]-m[2],'expand':m[8]-m[7],'floor':m[9]-m[8],'actors':m[4]-m[3],'publish':m[6]-m[5],'margin':m[5]-m[4]}
 for k,v in g.items():n[k].append(v)
 hard.append((g['margin'],i,g))
out={'hardest_callbacks':[dict(callback=i,**g)for _,i,g in sorted(hard)[:8]],'stages':{k:dict(median=float(np.median(v)),p95=float(np.quantile(v,.95)),max=int(max(v)),min=int(min(v)))for k,v in n.items()},'note':'Actual instrumented V31G full hard route; render includes source cache decode, expand original geometry, floor existing native plane, actors includes pursuit/OAM. Native fresh publication must retain worst-frame reserve, not merely mean budget.'}
Path(a.out).write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
