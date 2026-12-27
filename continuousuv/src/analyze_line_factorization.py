"""Independent continuous projection and stream-size diagnosis.

A physical wall descriptor is one original source linedef/sidedef/section.
Its analytic intersection preserves continuous source-world U/V and perspective
depth as the actual player position and ray direction vary. It is not a
visibility solver: identify stale center-ray wall identity/portal changes first.
"""
import argparse, json, collections, math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('plane');p.add_argument('world');p.add_argument('build');p.add_argument('oracle');p.add_argument('out');a=p.parse_args()
P=Path(a.plane);W=Path(a.world);B=Path(a.build);O=Path(a.oracle)
task=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')])
old=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')])
desc=np.dtype([('line','<u2'),('side','<u2'),('tex','<u2'),('ztop','<i2'),('eye','<i2'),('u','<f4'),('v','<f4'),('depth','<f4'),('part','u1'),('lo','u1'),('hi','u1')])
assert desc.itemsize==25
A=np.fromfile(P/'tasks.bin',task);T=np.fromfile(W/'tasks.bin',task);held=np.load(P/'held.npy');H=np.load(W/'held-cells.npy');center=np.load(W/'center-index.npy');raw=np.load(B/'raw-state-rows.npy')
V=np.memmap(O/'view-lines.bin',desc,mode='r',shape=(len(A),18));R=np.memmap(O/'radial-lines.bin',desc,mode='r',shape=(len(T),15))
V0=np.memmap(P/'source-meta.bin',old,mode='r',shape=V.shape);R0=np.memmap(W/'source-meta.bin',old,mode='r',shape=R.shape)
f=open(P/'source.txt');nt,nl,ns,nsec,nn,nsub,nwall,sky=map(int,f.readline().split());dims=np.array([list(map(int,f.readline().split()))[:2] for _ in range(nt)]);L=np.array([list(map(int,f.readline().split())) for _ in range(nl)]);S=np.array([list(map(int,f.readline().split())) for _ in range(ns)]);Sec=np.array([list(map(int,f.readline().split())) for _ in range(nsec)])
xy0=L[:,:2].astype(float);lv=L[:,2:4]-xy0;length=np.linalg.norm(lv,axis=1);normal=np.stack([lv[:,1],-lv[:,0]],1);axis=(lv==0).any(1)
def wraperr(a,b,w):
 return np.abs((a-b+w/2)%w-w/2)
def metrics(x):
 x=np.asarray(x);return dict(count=int(len(x)),mean=float(x.mean()) if len(x) else None,p50=float(np.median(x))if len(x)else None,p95=float(np.quantile(x,.95))if len(x)else None,max=float(x.max())if len(x)else None)
def dominant(M):
 # Primary visible physical wall section, nearest horizon. Retains actual
 # line identity and orientation rather than screen color/pixels.
 sel=np.argmin(np.where(M['line']!=65535,np.abs(np.arange(M.shape[-1])-8.5),100),axis=-1)
 return np.take_along_axis(M,sel[...,None],axis=-1)[...,0],sel
def audit(M,old):
 good=M['line']!=65535;w=M['tex'][good];tw=dims[w,0];th=dims[w,1];u=wraperr(np.trunc(M['u'][good])%tw,old['u'][good],tw);v=wraperr(np.trunc(M['v'][good])%th,old['v'][good],th)
 return dict(rows=int(M.size),wall_rows=int(good.sum()),mask_disagree=int((good!=(old['mask']==3)).sum()),texture_disagree=int((w!=old['tex'][good]).sum()),u_gt_1=int((u>1).sum()),v_gt_1=int((v>1).sum()),depth_gt_1=int((np.abs(M['depth'][good]-old['depth'][good])>1.001).sum()),max_u=float(u.max()),max_v=float(v.max()))
print('audit view',audit(V,V0),flush=True);print('audit radial',audit(R,R0),flush=True)
view_audit=audit(V,V0);radial_audit=audit(R,R0)
offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
ang=(A['yaw'].astype(int)+offs[A['phase']])&255
# Actual source viewport ray at true position. The old radial angular index
# is used only to select a possible center section. Correct perspective
# directions are recomputed from exact yaw and screen column.
aa=-A['yaw'].astype(float)*2*np.pi/256;u=(A['phase']*8+4.5-128)/192.;ray=np.stack([np.cos(aa)+np.sin(aa)*u,np.sin(aa)-np.cos(aa)*u],1);pos=np.stack([A['x'],A['y']],1)
VD,vr=dominant(V);RD,rr=dominant(R);C=RD[center[A['cell'],ang]]
# Physical center-line descriptor with source wall sidedef/orientation.
def intersect(D):
 ix=np.minimum(D['line'],nl-1);N=normal[ix];d0=((xy0[ix]-pos)*N).sum(1);den=(ray*N).sum(1);d=np.divide(d0,den,out=np.full_like(d0,-1),where=np.abs(den)>1e-10);hit=pos+ray*d[:,None]
 frac=((hit-xy0[ix])*lv[ix]).sum(1)/length[ix]**2
 sid=np.minimum(D['side'],ns-1);flip=(L[ix,5]!=sid);uu=np.where(flip,1-frac,frac)*length[ix]+S[sid,0]
 valid=(D['line']!=65535)&(d>.001)&(frac>=-1e-8)&(frac<=1+1e-8)
 return d,uu,valid
def key(D):
 # Canonical collinear wall descriptor. For any plane, normalized signed
 # physical tangent/intercept + source texture coordinate phase + ztop.
 # Exact original line endpoints retained for visibility sanity tests.
 ix=np.minimum(D['line'],nl-1);sid=np.minimum(D['side'],ns-1);flip=L[ix,5]!=sid;tan=lv[ix]/length[ix,None];tan=np.where(flip[...,None],-tan,tan)
 # Integer tangent axes and 1/4096 normalised diagonals. Quantization
 # explicitly tested independently (not used in exact oracle).
 t=np.round(tan*4096).astype(np.int32)
 anchor=np.where(flip[...,None],L[ix,2:4],xy0[ix]);phase=(S[sid,0]-(anchor*tan).sum(-1))%dims[np.minimum(D['tex'],nt-1),0]
 intercept=(-tan[...,1]*anchor[...,0]+tan[...,0]*anchor[...,1])
 k=np.stack([D['tex'],t[...,0],t[...,1],np.round(intercept*16),np.round(phase*16),D['ztop'].astype(int)+S[sid,1]],-1).astype(np.int32)
 k[D['line']==65535]=-1
 return k
kd=key(RD);uniq,kidx=np.unique(kd,axis=0,return_inverse=True);kidx=kidx.astype(np.int32)
gold=key(VD);cq=key(C)
pd,pu,pv=intersect(C);trueD,trueU,truevalid=intersect(VD)
good=VD['line']!=65535;true_tex=np.minimum(VD['tex'],nt-1);width=dims[true_tex,0];height=dims[true_tex,1];directmatch=(C['line']==VD['line'])&(C['side']==VD['side'])&(C['part']==VD['part'])&(C['tex']==VD['tex'])
canonicalmatch=(cq==gold).all(1)
texmatch=(C['tex']==VD['tex'])
exactv=VD['ztop']+S[np.minimum(VD['side'],ns-1),1]-VD['eye']-(72-(vr*8+4)-.5)*trueD/192.
predv=C['ztop']+S[np.minimum(C['side'],ns-1),1]-VD['eye']-(72-(vr*8+4)-.5)*pd/192.
centerV=C['ztop']+S[np.minimum(C['side'],ns-1),1]-C['eye']-(72-(vr*8+4)-.5)*C['depth']/192.
# Compare against direct independent source view ray oracle.
report={'view_metadata_crosscheck':view_audit,'radial_metadata_crosscheck':radial_audit,'physical_linedefs':int(nl),'physical_sidedefs':int(ns),'axis_aligned_linedefs':int(axis.sum()),'source_materials':int(nt),'canonical_descriptors':len(uniq)-1,'source_center_precision_self_check':{'true_valid':int((truevalid&good).sum()),'max_depth_error':float(np.max(np.abs(trueD[good]-VD['depth'][good]))),'max_U_error':float(np.max(np.abs(trueU[good]-VD['u'][good]))),'max_V_error':float(np.max(np.abs(exactv[good]-VD['v'][good])))},'center_identity':{}}
for name,m in [('all',held&good),('near',held&good&(VD['depth']<128)),('mid',held&good&(VD['depth']>=128)&(VD['depth']<320)),('far',held&good&(VD['depth']>=320)),('door_open',held&good&(A['door']!=0)),('door_closed',held&good&(A['door']==0))]:
 n=int(m.sum());sel=m&canonicalmatch&pv;n0=int(sel.sum());t=m&directmatch&pv
 report['center_identity'][name]=dict(count=n,source_line_section_exact=int((m&directmatch).sum()),canonical_same_surface=int((m&canonicalmatch).sum()),same_tex=int((m&texmatch).sum()),valid_segment_surface=n0,center_world_U_error=metrics(wraperr(C['u'][sel],VD['u'][sel],width[sel])),analytic_world_U_error=metrics(wraperr(pu[sel],VD['u'][sel],width[sel])),center_world_V_error=metrics(wraperr(centerV[sel],VD['v'][sel],height[sel])),analytic_world_V_error=metrics(wraperr(predv[sel],VD['v'][sel],height[sel])),center_depth_error=metrics(np.abs(C['depth'][sel]-VD['depth'][sel])),analytic_depth_error=metrics(np.abs(pd[sel]-VD['depth'][sel])),source_line_section_and_in_segment=int(t.sum()))
# Sidecar: actual original 3146 cell by256 angles, exact canonical identity
# instead of UV sample indices. Per-cell angle runs, immutable rows.
Q=kidx[center];line=RD[center]['line'];kind=RD[center]['part'];bits=int(np.ceil(np.log2(len(uniq))))
def size_runs(q):
 starts=np.concatenate([np.ones((len(q),1),bool),q[:,1:]!=q[:,:-1]],axis=1);runs=starts.sum(1)
 records=[]
 for row,st in zip(q,starts):
  st=np.flatnonzero(st);end=np.r_[st[1:]-1,255].astype(np.uint8);records.append(np.column_stack((end,row[st])).astype('<u2').tobytes())
 from zlib import compress
 per=1+int(np.ceil(np.log2(max(2,int(q.max())+1))/8));unique=set(records)
 return dict(mean_runs=float(runs.mean()),p95_runs=float(np.quantile(runs,.95)),max_runs=int(runs.max()),runs_total=int(runs.sum()),fixed_endpoint_and_value_bytes=int(runs.sum()*per),deduplicated_runs_bytes=sum(len(x)//4*per for x in unique),unique_rows=len(unique),row_ref_bytes=len(q)*2,host_deflate_bytes=len(compress(q.astype('<u2').tobytes(),9)),value_bytes=per-1)
report['sidecar']={'actual_center_source_line':size_runs(line),'exact_canonical_wall_plane':size_runs(Q),'raw_bitpacked_descriptor_bytes':int(np.ceil(Q.size*bits/8)),'literal_descriptor_bits':bits,'codebook_dense_bytes_12_per':int((len(uniq)-1)*12),'space_budget_bytes':16384}
# How much exact line identity can be carried by existing native visual
# ID? Fit one majority descriptor per ID using sealed cells only. It is
# a falsifiable upper bound for per-profile metadata without per-ray stream.
ids=np.where((raw&0xc000)==0,raw,T['app'][center]).astype(np.int32);N=7424
def majority_predict(group,k,train,test):
 g=group[train];v=k[train];G=int(group.max())+1;K=int(k.max())+1;z,n=np.unique(g.astype(np.int64)*K+v,return_counts=True);x=z//K;y=z%K;o=np.lexsort((y,-n,x));select=o[np.r_[0,np.flatnonzero(x[o][1:]!=x[o][:-1])+1]];mp=np.full(G,-1,np.int32);mp[x[select]]=y[select];pred=mp[group[test]];true=k[test]
 return dict(matches=int((pred==true).sum()),count=len(pred),heldout_seen_group=int((pred>=0).sum()),fit_groups=len(select),bytes_per_two_byte_value=int(G*2))
valid=RD[center]['line']!=65535;train=(~H[:,None])&valid;test=H[:,None]&valid
report['profile_conditioned_factorization']={'canonical_plane':majority_predict(ids,Q,train,test),'primary_texture':majority_predict(ids,RD[center]['tex'].astype(int),train,test),'physical_line':majority_predict(ids,line.astype(int),train,test)}
# Real angular coherence. Count distinct true canonical wall sections
# per native 32-column camera, not approximate material-only grouping.
run=[]
for c in range(len(Q)):
 for start in range(256):
  j=(start+offs)&255;v=Q[c,j];run.append(1+int((v[1:]!=v[:-1]).sum()))
run=np.asarray(run,np.uint8)
report['native_32_column_runs']=metrics(run);report['source_tasks_with_primary_wall_fraction']=float(np.mean((VD['line']!=65535)))
(Path(a.out)).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
np.savez_compressed(O/'canonical-keys.npz',keys=uniq,kidx=kidx,center_keys=Q,center_ids=ids,view_gold=gold,view_center_key=cq)
np.savez_compressed(O/'continuous-center.npz',depth=pd,u=pu,v_at_anchor=predv,valid=pv,match=canonicalmatch,view_anchor=vr,center_anchor=rr[center[A['cell'],ang]])
