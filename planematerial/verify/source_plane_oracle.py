"""Independent exact full-screen source geometry projection at
source-only selected training/holdout camera poses; compare cropped
actual 8x144 viewport column. No emulator or controller input here."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from source_view import Wad
from fast_source import FastWad
P=Path('plane-source');dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);T=np.fromfile(P/'tasks.bin',dt);A=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(len(T),144,8,3));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(len(T),18,3));dd=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);D=np.memmap(P/'source-meta.bin',dd,mode='r',shape=(len(T),18));H=np.load(P/'held.npy');rng=np.random.default_rng(2026122703);idx=np.r_[rng.choice(np.flatnonzero(H),96,replace=False),rng.choice(np.flatnonzero(~H),48,replace=False)]
W=FastWad('doom-box.zip');S=Wad('doom-box.zip');cases=[]
for j,i in enumerate(idx):
 t=T[i];z=[int(t[k])for k in ('x','y','yaw','door')];c=int(t['phase']);f,m,d=W.view_fast(*z,width=256,height=144)
 if j%7==0:
  q,*_=S.view(*z,width=256,height=144);assert np.mean((q.astype(np.float32)-f)**2)<2.5
 f=f[:,c*8:c*8+8];m=m[:,c*8:c*8+8];e=np.mean((f.astype(np.float32)-A[i])**2);mc=np.stack([(m.reshape(18,8,8)==k).sum((1,2))for k in (1,2,3)],1)
 cases.append(dict(index=int(i),held=bool(H[i]),source_pose=z,actual_viewport_column=c,RGB_MSE=float(e),exact_pixels=int(np.all(f==A[i],axis=2).sum()),category_counts_equal=bool(np.array_equal(mc,M[i])),center_category_equal=bool(np.array_equal(m[4::8,4],D[i]['mask']))))
rep=dict(tests=len(cases),exact_pixels=sum(x['exact_pixels']for x in cases),tested_pixels=len(cases)*8*144,mean_RGB_MSE=float(np.mean([x['RGB_MSE']for x in cases])),worst_RGB_MSE=max(x['RGB_MSE']for x in cases),category_counts_exact=sum(x['category_counts_equal']for x in cases),center_categories_exact=sum(x['center_category_equal']for x in cases),cases=cases)
Path('planematerial-final/source-plane-oracle.json').write_text(json.dumps(rep,indent=2));print({k:v for k,v in rep.items()if k!='cases'})
assert rep['mean_RGB_MSE']<2.5 and rep['center_categories_exact']>=len(cases)-2
