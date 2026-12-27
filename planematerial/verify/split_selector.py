"""Read-only candidate actual selection and ROM-code invariant proof.
No emulator code injection: native ray ID, world pose, phase selector
bytes and source physical plane categories come from genuine cores."""
import argparse,csv,json,sys,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'planematerial/src');from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('old_rom');p.add_argument('candidate_rom');p.add_argument('build');p.add_argument('split');p.add_argument('old_captures');p.add_argument('candidate_captures');p.add_argument('out');a=p.parse_args();Q=Planetables(a.build);N=len(Q.C);B=Path(a.build);S=Path(a.split);old=Path(a.old_rom).read_bytes();new=Path(a.candidate_rom).read_bytes();F=json.load(open(S/'split-fit.json'));P=json.load(open(B/'world-material-packing.json'));banks=P['actual_art_physical_banks'];bottom=P['bottom_base'];C=np.empty_like(Q.C);static_offsets=set();allowed=set();parent=np.load(B/'geometry-parent.npy');oldcats=np.array(json.load(open(B/'exram-row-tiles.json')))&255;oldcats=np.where((oldcats>=208)&(oldcats<216),2,np.where((oldcats>=216)&(oldcats<224),1,3));nc=np.load(S/'categories.npy');newAP=[]
for i in range(N):
 base=16+banks[i//512]*8192+((i//256)&1)*4096+(i&255)
 for r in range(15):
  off=base+r*256;C[i,r]=new[off];assert old[off]==Q.C[i,r];
  if old[off]!=new[off]:static_offsets.add(off)
 k=new[16+4*8192+i];assert k==old[16+4*8192+i]
 for r in range(3):
  off=16+4*8192+bottom+r*256+k;C[i,15+r]=new[off];assert old[off]==Q.C[i,15+r]
  if old[off]!=new[off]:static_offsets.add(off)
assert np.array_equal(C,np.load(S/'columns.npy'));assert np.array_equal(C>>6,Q.C>>6)
r,c=np.where(C!=Q.C);assert np.all(oldcats[c,Q.C[r,c]&63]==1)and np.all(nc[c,C[r,c]&63]==1)
allowed.update(static_offsets);assert len(static_offsets)==F['patched_physical_static_lookup_bytes']
for k,start in enumerate(F['actual_AP_offsets']):
 z=np.frombuffer(new[start:start+256],np.uint8).copy();assert np.array_equal(z,np.load(S/'newAP.npy')[k]);assert np.array_equal(np.frombuffer(old[start:start+256],np.uint8),Q.AP[k]);newAP.append(z);assert np.array_equal(z>>6,Q.AP[k]>>6);allowed.update(range(start,start+256))
 assert np.all(nc[16+k,z[np.concatenate([np.unique(Q.T[k])+p*64 for p in range(4)])]&63]==1)
actual=set(np.flatnonzero(np.frombuffer(old[:16+1048576],np.uint8)!=np.frombuffer(new[:16+1048576],np.uint8)).tolist());assert actual<=allowed
# Invariant native geometry, meta and actual plane selection at each
# authentic camera pose. Recompute independently from ROM-decoded C/AP.
out={}
for f in sorted(Path(a.candidate_captures).glob('*.csv')):
 q=list(csv.DictReader(open(f)));u=np.fromfile(Path(a.old_captures)/(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);v=np.fromfile(f.with_name(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(q)==len(u)==len(v)
 ii=np.array([i for i,j in enumerate(q)if j['mode']=='1']);v=v[ii];u=u[ii]
 ids=v[:,0x540:0x560].astype(np.uint16)+256*v[:,0x580:0x5a0].astype(np.uint16);assert np.array_equal(v[:,0x540:0x5a0],u[:,0x540:0x5a0])
 x=np.array([int(q[i]['x'])&255 for i in ii])[:,None];y=np.array([int(q[i]['y'])&255 for i in ii])[:,None];yaw=np.array([int(q[i]['yaw'])for i in ii])[:,None];col=np.arange(32)[None,:]
 prev=Q.select(ids,x,y,yaw,col);cur=C[ids].copy()
 for k in range(2):
  row=16+k;use=(Q.M[ids]&(1<<(row-12)))!=0
  uu=(Q.U[k][yaw]+x+2*Q.D[k][yaw]*(col//2))&255;vv=(Q.V[k][yaw]+y+2*Q.E[k][yaw]*(col//2))&255;t=Q.T[k][(vv&240)|(uu>>4)];cur[...,row]=np.where(use,newAP[k][(cur[...,row]&192)|t],cur[...,row])
 assert np.array_equal(prev[:,:,15:].transpose(0,2,1).reshape(-1,96),u[:,0x4a0:0x500]);bad=int(np.count_nonzero(cur[:,:,15:].transpose(0,2,1).reshape(-1,96)!=v[:,0x4a0:0x500]));assert not bad,(f.name,bad)
 assert np.array_equal(prev>>6,cur>>6)
 ch=prev!=cur;rows=np.broadcast_to(np.arange(18)[None,None,:],ch.shape)[ch];assert np.all(nc[rows,cur[ch]&63]==1)
 # Original runtime dynamic bank 2..33 is floor even though no static
 # profile references those bank slots; verify original per-ray category.
 cc=oldcats[np.arange(18)[None,None,:],Q.C[ids]&63].copy()
 for k in range(2):cc[...,16+k]=np.where(Q.M[ids]&(1<<(4+k)),1,cc[...,16+k])
 assert np.all(cc[ch]==1),(f.name,'changed non-floor category')
 out[f.stem]=dict(active=len(ii),actual_rays=int(ids.size),all_actual_geometry_meta_exact=True,actual_bottom_bytes=int(ii.size*96),computed_actual_mismatches=bad,changed_bottom_bytes=int(np.count_nonzero(ch[:,:,15:])),changed_upper_floor_bytes=int(np.count_nonzero(ch[:,:,:15])),all_original_actual_palette_indices_exact=True)
rep=dict(ROM_PRG_bytes_changed=len(actual),static_lookup_offsets=len(static_offsets),only_allowed_lookup_PRG_bytes_changed=True,actual_6502_code_unchanged=True,all_profiles_ROM_decoded=True,all_changed_profiles_floor_and_palette_exact=True,per_route=out,totals={k:sum(x[k]for x in out.values())for k in ('active','actual_rays','actual_bottom_bytes','computed_actual_mismatches','changed_bottom_bytes','changed_upper_floor_bytes')});Path(a.out).write_text(json.dumps(rep,indent=2));print(rep['totals'])
