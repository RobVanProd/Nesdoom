"""Exact source linedef crossing audit at actual controller-updated poses.
Source geometry independent of native renderer; no game-world injection."""
import argparse,csv,json,sys,math
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify');from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('proof');p.add_argument('out');a=p.parse_args();Q=Path(a.proof);S=Wad(a.wad)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def intersect(a,b,c,d):return cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0
def distance(p,a,b):
 v=np.array(b)-np.array(a);d=np.array(p)-a;u=np.clip(d@v/max(1,v@v),0,1);return float(np.linalg.norm(d-u*v))
walls=[]
for i,(v0,v1,flags,sp,tag,s0,s1)in enumerate(S.lines):
 solid=s1==65535 or bool(flags&1);door=None
 if s1!=65535:
  for sid in (s0,s1):
   sec=S.sides[sid][-1]
   if sec in S.doors:door=S.doors.index(sec)
 if solid or door is not None:walls.append((i,S.vertices[v0],S.vertices[v1],solid,door))
report={}
for core in ('pilot','fce'):
 z=list(csv.DictReader(open(Q/f'long-{core}.csv')));st={int(v['sim']):v for v in z if v['mode']=='1'and 0<int(v['sim'])<10000};r=list(st.values());poses=[(int(v['x'])/8-800,-2016-int(v['y'])/8,int(v['doors']))for v in r];bad=[];op=[];mov=0;mind=1e9
 for j,(p0,p1)in enumerate(zip(poses,poses[1:])):
  if p0[:2]==p1[:2]:continue
  mov+=1
  for i,x,y,solid,door in walls:
   closed=solid or door is not None and not(p1[2]&(1<<door))
   if closed:mind=min(mind,distance(p1[:2],x,y))
   if intersect(p0[:2],p1[:2],x,y):(bad if closed else op).append(dict(tick=j,line=i))
 report[core]=dict(moving_segments=mov,closed_or_impassable_crossings=bad,legitimate_open_line_crossings=op,min_closed_or_wall_clearance=mind,actual_extent=[min(v[0]for v in poses),max(v[0]for v in poses),min(v[1]for v in poses),max(v[1]for v in poses)])
Path(a.out).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
