"""Audit actual native geometry and plane/floor bytes on matched cores.
Native art ID may change, but its exact original geometry parent must
match V21 on every live ray, including source gate/phase cases."""
import sys,csv,json
from pathlib import Path
import numpy as np
B,C,G,O=map(Path,sys.argv[1:])
parent=np.load(G/'geometry-parent.npy');rows=np.load(G/'raw-state-rows.npy');p0=np.load('worldmaterial-source/states.npy');D=np.load(G/'appearance-training.npz');old=np.load('nearphase-local-build/appearance-training.npz');meta=np.fromfile(G/'free-art1.bin',np.uint8);oldmeta=np.fromfile('nearphase-local-build/free-art1.bin',np.uint8);cols=D['columns'];base=old['columns']
assert np.array_equal(meta[:len(parent)],oldmeta[parent])
assert np.array_equal(cols[:,15:],base[parent,15:])
out={};bad=[]
for f in sorted(C.glob('*.csv')):
 a=list(csv.DictReader(open(B/f.name)));t=list(csv.DictReader(open(f)));r=np.fromfile(C/(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);s=np.fromfile(B/(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(t)==len(a)==len(r)==len(s)
 ix=np.array([i for i,v in enumerate(t)if v['mode']=='1']);v=r[ix];u=s[ix]
 new=v[:,0x540:0x560].astype(np.uint16)+256*v[:,0x580:0x5a0].astype(np.uint16);orig=u[:,0x540:0x560].astype(np.uint16)+256*u[:,0x580:0x5a0].astype(np.uint16)
 assert new.max()<len(parent)
 err=parent[new]!=orig;mismatch=int(err.sum());mm=int(np.count_nonzero(v[:,0x560:0x580]!=u[:,0x560:0x580]));bot=int(np.count_nonzero(v[:,0x4a0:0x500]!=u[:,0x4a0:0x500]))
 if mismatch or mm or bot:
  j=np.flatnonzero(err.any(1));print(f.name,'mismatch',mismatch,mm,bot, 'first',ix[j[:5]],flush=True);bad.append(f.name)
 out[f.stem]=dict(callbacks=len(t),active=len(ix),native_rays=int(new.size),original_geometry_parent_mismatches=mismatch,actual_plane_meta_mismatches=mm,actual_bottom_selector_byte_mismatches=bot,material_variant_rays=int((new>=len(base)).sum()),variant_callbacks=int(np.any(new>=len(base),1).sum()),unique_variant_profiles=len(np.unique(new[new>=len(base)])))
rep=dict(per_route=out,totals={k:sum(x[k]for x in out.values())for k in next(iter(out.values()))if k!='unique_variant_profiles'},failed=bad)
O.write_text(json.dumps(rep,indent=2));print(rep['totals']);assert not bad,bad
