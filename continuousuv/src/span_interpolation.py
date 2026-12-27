"""Continuous perspective span interpolation on independent source views.
The exact visible source surface runs and perfect endpoint coordinates
are granted for free. A feasibility bound, not a native renderer. This
isolates the minimum geometric reprojection error/cost of linearly
advancing U/V/depth across real 32-column view regions."""
import argparse,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('oracle');p.add_argument('out');a=p.parse_args();P=Path(a.directory);O=Path(a.oracle)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);dd=np.dtype([('line','<u2'),('side','<u2'),('tex','<u2'),('ztop','<i2'),('eye','<i2'),('u','<f4'),('v','<f4'),('depth','<f4'),('part','u1'),('lo','u1'),('hi','u1')])
T=np.fromfile(P/'tasks.bin',dt);D=np.memmap(O,dd,mode='r',shape=(len(T),18));r=np.argmin(np.where(D['line']!=65535,abs(np.arange(18)-8.5),100),axis=1);V=D[np.arange(len(T)),r];good=V['line']!=65535
f=open(P/'source.txt');nt,nl,ns,*_=map(int,f.readline().split());dims=np.array([list(map(int,f.readline().split()))[:2]for _ in range(nt)]);L=np.array([list(map(int,f.readline().split()))for _ in range(nl)]);S=np.array([list(map(int,f.readline().split()))for _ in range(ns)])
# Same exact source section identity, including true visible portal face.
K=np.stack([V['line'],V['side'],V['tex'],V['ztop'],V['part']],1).reshape(-1,32,5)
U=V['u'].astype(float).reshape(-1,32);Z=V['depth'].astype(float).reshape(-1,32);h=V['ztop'].astype(float)+S[np.minimum(V['side'],ns-1),1]-V['eye'];H=h.reshape(-1,32);valid=good.reshape(-1,32);width=dims[np.minimum(V['tex'],nt-1),0].reshape(-1,32)
def hist(x):
 x=np.asarray(x);return dict(count=int(len(x)),p50=float(np.median(x)),p95=float(np.quantile(x,.95)),max=float(x.max()),mean=float(x.mean()))
out={'views':len(K),'valid_primary_columns':int(valid.sum()),'methods':{}}
for max_gap in (1,2,3,4,6,8,16,32):
 pU=U.copy();pZ=Z.copy();count=[];runs=[];lengths=[];interpolated=0
 for i,k in enumerate(K):
  st=np.r_[0,np.flatnonzero(np.any(k[1:]!=k[:-1],axis=1))+1,32];cnt=0;rr=0
  for begin,end in zip(st[:-1],st[1:]):
   if not valid[i,begin]:continue
   rr+=1;length=end-begin;lengths.append(int(length));select=np.unique(np.r_[np.arange(begin,end,max_gap),end-1]);cnt+=len(select)
   pU[i,begin:end]=np.interp(np.arange(begin,end),select,U[i,select]);pZ[i,begin:end]=np.interp(np.arange(begin,end),select,Z[i,select]);interpolated+=length-len(select)
  count.append(cnt);runs.append(rr)
 e=abs((pU-U+width/2)%width-width/2);z=abs(pZ-Z);v=z*max(abs(72-4-.5),abs(72-140-.5))/192.;# upper bound V projection error over screen rows
 report={}
 for k,m in [('all',valid),('near_mid',valid&(Z<320)),('near',valid&(Z<128)),('far',valid&(Z>=320))]:
  report[k]=dict(U_error=hist(e[m]),depth_error=hist(z[m]),max_V_error_bound=hist(v[m]),within_2=int((e[m]<=2).sum()),within_4=int((e[m]<=4).sum()))
 out['methods'][f'anchor_gap_{max_gap}']=dict(exact_projection_calls_per_view=hist(count),visible_wall_runs=hist(runs),source_wall_run_length=hist(lengths),interpolated_columns=int(interpolated),errors=report)
 print(max_gap,'anchors',hist(count),'near/mid p95 U',report['near_mid']['U_error']['p95'],flush=True)
Path(a.out).write_text(json.dumps(out,indent=2))
