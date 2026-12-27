"""Independent source walls & actual first-gate planes on the four slow controls."""
import argparse,csv,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('captures');p.add_argument('spec');p.add_argument('out');a=p.parse_args();W=Wad(a.wad);C=Path(a.captures);S=json.load(open(a.spec));A=[];B=[]
for j,k,fl,sp,tag,s1,s2 in W.lines:
 if s2==65535 or fl&1:A.append(W.vertices[j]);B.append(W.vertices[k])
A=np.array(A,float);B=np.array(B,float);G=np.array([[W.vertices[W.lines[i][0]],W.vertices[W.lines[i][1]]]for i in (151,152)],float)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def intersects(P,Q,c,e):return (cross(Q-P,c-P)*cross(Q-P,e-P)<0)&(cross(e-c,P-c)*cross(e-c,Q-c)<0)
def pos(r):return np.array([int(r['x'])/8-800,-2016-int(r['y'])/8])
out={}
for e in S:
 for s in ('','-fce'):
  f=e['route']+s;t=list(csv.DictReader(open(C/(f+'.csv'))));d={}
  for direction in ('approach','retreat'):
   lo,hi=e[direction];n=walls=blocked=closed=0;open_cross=[]
   for i in range(lo,hi):
    p,q=t[i-1],t[i];P,Q=pos(p),pos(q)
    assert bool(int(p['doors'])&1)==bool(int(q['doors'])&1)==bool(e['door_held'])
    if int(q['blocks'])>int(p['blocks']):blocked+=int(q['blocks'])-int(p['blocks'])
    if not np.array_equal(P,Q):
     n+=1;walls+=int(intersects(P,Q,A,B).sum());cc=intersects(P,Q,G[:,0],G[:,1])
     if not e['door_held']:closed+=int(cc.sum())
     else:open_cross.extend({'callback':i,'line':151+int(j),'from':P.tolist(),'to':Q.tolist()}for j in np.flatnonzero(cc))
   assert not walls and not closed
   if e['door_held']:assert {k['line']for k in open_cross}=={151,152}
   elif direction=='approach':assert blocked
   d[direction]=dict(moving_segments=n,source_wall_crossings=walls,closed_gate_crossings=closed,blocked_attempts=blocked,open_gate_crossings=open_cross,held_gate_open=e['door_held'])
  out[f]=d
Path(a.out).write_text(json.dumps(out,indent=2));print('All source geometry and both directions verified',len(out))
