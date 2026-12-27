"""Replay the actual controller keys sampled by each native simulation
tick on original matched-spawn V31G. Equal simulated pose for image
accuracy comparison only, not a claim of equal wall-clock speed."""
import argparse,csv
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('trace');p.add_argument('out');a=p.parse_args();z=list(csv.DictReader(open(a.trace)));states={}
for v in z:
 sim=int(v['sim'])
 if 0<sim<10000 and v['mode']!='255':states[sim]=v
n=max(states);assert set(states)==set(range(1,n+1));start=next(i for i,v in enumerate(z)if v['sim']=='1')
Path(a.out).write_bytes(bytes([0]*start+[int(states[i]['keys'])for i in range(1,n+1)]+[0]*2));print(start,n)
