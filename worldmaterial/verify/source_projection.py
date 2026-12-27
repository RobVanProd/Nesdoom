"""Independent Python original WAD scalar projector vs C++ material
compiler at disjoint source task indices, explicit gates and phase.
No native screen is treated as reference."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify')
from source_view import Wad
P=Path('worldmaterial-source');W=Wad('doom-box.zip');dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);T=np.fromfile(P/'tasks.bin',dt);A=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(len(T),120,8,3));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(len(T),15,3));dd=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);D=np.memmap(P/'source-meta.bin',dd,mode='r',shape=(len(T),15))
rng=np.random.default_rng(2026122702);indices=[]
for kind,n in [(0,64),(1,32),(2,48)]:indices.extend(rng.choice(np.flatnonzero(T['kind']==kind),n,replace=False))
# Explicit close, far, mixed portal condition not only random poses.
w=(D['mask']==3);med=np.min(np.where(w,D['depth'],65535),axis=1);good=np.flatnonzero(med<30);indices.extend(rng.choice(good,16,replace=False));good=np.flatnonzero((med>400)&(med<65535));indices.extend(rng.choice(good,16,replace=False))
rep=[]
for i in indices:
 t=T[i];q,m,d=W.view(*[int(t[k])for k in ('x','y','yaw','door')],width=8,height=144);q=q[:120];m=m[:120];e=(q.astype(np.float32)-A[i])**2;mc=np.stack([(m.reshape(15,8,8)==k).sum((1,2))for k in (1,2,3)],1)
 r=dict(task=int(i),kind=int(t['kind']),pose=[int(t[k])for k in ('x','y','yaw','door')],RGB_MSE=float(e.mean()),exact_pixels=int(np.all(q==A[i],axis=2).sum()),categorical_patch_counts_equal=bool(np.array_equal(mc,M[i])),source_center_categories_equal=bool(np.array_equal(m[4::8,4],D[i]['mask'])))
 rep.append(r)
out=dict(tasks=len(rep),RGB_MSE_mean=float(np.mean([x['RGB_MSE']for x in rep])),RGB_MSE_max=max(x['RGB_MSE']for x in rep),exact_pixels=sum(x['exact_pixels']for x in rep),pixels=len(rep)*120*8,category_count_exact=sum(x['categorical_patch_counts_equal']for x in rep),central_category_exact=sum(x['source_center_categories_equal']for x in rep),cases=rep)
Path('worldmaterial-final/source-projection-oracle.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='cases'});print('worst',max(rep,key=lambda q:q['RGB_MSE']))
assert out['RGB_MSE_mean']<2 and out['central_category_exact']>=len(rep)-2
