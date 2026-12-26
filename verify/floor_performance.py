"""Paired native cycle observer comparison of exact floor lookup unrolling."""
import csv,statistics,json,sys
A=list(csv.DictReader(open(sys.argv[1])));B=list(csv.DictReader(open(sys.argv[3])))
def read(path):
 m={};f=-1
 for l in open(path):
  sp=l.split()
  if sp[0]=='HOSTFRAME':f=int(sp[1]);m[f]={}
  elif sp[0]=='MARK':m[f][int(sp[1])]=int(sp[2])
 return m
x=read(sys.argv[2]);y=read(sys.argv[4]);rows=[i for i in range(min(len(A),len(B)))if A[i]['mode']=='1' and all(k in x.get(i,{}) and k in y.get(i,{}) for k in (1,4,5,6,8,9))];keys=['x','y','yaw','hp','ammo','doors','frags','shots','target','visible','display_hash'];assert all(all(A[i][k]==B[i][k]for k in keys)for i in rows);old=[x[i][9]-x[i][8]for i in rows];new=[y[i][9]-y[i][8]for i in rows];print(json.dumps(dict(samples=len(rows),display_state_mismatches=0,old_floor_median_cycles=statistics.median(old),new_floor_median_cycles=statistics.median(new),median_paired_saved_cycles=statistics.median(u-v for u,v in zip(old,new)),old_floor_max_cycles=max(old),new_floor_max_cycles=max(new),all_floor_spans_improved=sum(u>v for u,v in zip(old,new)),old_min_margin_cycles=min(x[i][5]-x[i][4]for i in rows),new_min_margin_cycles=min(y[i][5]-y[i][4]for i in rows)),indent=2))
