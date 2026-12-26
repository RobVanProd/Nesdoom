"""Validate the quality profile from clean ROM using normal controller bytes."""
import csv,json,sys,subprocess,statistics,collections,os
from pathlib import Path
d=Path(sys.argv[1]);first=Path(sys.argv[2]).absolute();second=Path(sys.argv[3]).absolute() if len(sys.argv)>3 else None
r=d/'Nesdoom-v2-quality.nes';unused=d/'unused.pad';unused.write_bytes(b'')
def read(p):
 with p.open() as f:return list(csv.DictReader(f))
def run(name,movie,core=first,pilot=False,env=None):
 trace=d/(name+'.csv');cmd=[core,r,movie,trace,'no']
 if pilot:cmd += [d/'way.txt',d/(name+'.pad')]
 subprocess.run(cmd,check=True,env=env);return read(trace)
def check(rows):
 assert rows[-1]['mode']=='2',rows[-1]
 u=[int(b['nmi']) for a,b in zip(rows,rows[1:]) if b['pub']!=a['pub'] and b['mode']=='1']
 assert rows[-1]['late']=='0'
 assert len(u)>100
 d=[b-a for a,b in zip(u,u[1:])]
 assert min(d)>=2
 return {'frames':len(rows),'rate':60.0988139/statistics.mean(d),'intervals':dict(collections.Counter(d)),
 'final_state':{k:rows[-1][k] for k in ('x','y','yaw','hp','ammo','frags','doors','shots','blocks')}}
subprocess.run([sys.executable,Path(__file__).with_name('waypoints.py'),d,'--tour'],check=True)
a=run('tour',unused,pilot=True);b=run('repeat',d/'tour.pad')
assert a==b,'same-core playback differed'
result={'first':check(a)}
assert int(a[-1]['doors']).bit_count()==3 and int(a[-1]['frags'])>=1
if second:
 c=run('second',unused,second,True);result['second']=check(c)
 assert result['first']['final_state']==result['second']['final_state']
for n,turn in [('straight',0),('oblique-right',100),('oblique-left',-100)]:
 p=d/(n+'.pad');p.write_bytes(bytes([0]*120+[16]*8+[0]*40+[1 if turn>0 else 2]*abs(turn)+[4]*950+[0]*200))
 q=run(n,p);result[n]={k:int(q[-1][k]) for k in ('x','y','yaw','blocks','late')}
 # blocks is an eight-bit count; ensure at least one actual blocked attempt.
 assert any(row['blocks']!='0' for row in q)
subprocess.run([sys.executable,Path(__file__).with_name('waypoints.py'),d],check=True)
q=run('closed-door',unused,pilot=True,env={**os.environ,'NO_USE':'1','MAX_FRAMES':'6500'})
assert q[-1]['doors']=='0' and q[-1]['mode']=='1' and any(x['blocks']!='0' for x in q)
result['closed-door']={k:int(q[-1][k]) for k in ('x','y','yaw','blocks','doors','late')}
print(json.dumps(result,indent=2))
(d/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
