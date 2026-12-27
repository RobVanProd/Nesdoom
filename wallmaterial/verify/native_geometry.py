"""Exact physically decoded wall-art-only native qualification. Any new
art ID must resolve to its original V31G geometry parent. All actual
floor and ceiling selectors/CHR, plane masks and native bottom texture
lookup bytes preserve the original live world phase. Wall art only."""
import argparse,json,csv,sys,re,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'planematerial/src');from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('parent_rom');p.add_argument('candidate_rom');p.add_argument('worldbuild');p.add_argument('floorbuild');p.add_argument('candidate_columns');p.add_argument('old_captures');p.add_argument('new_captures');p.add_argument('out');p.add_argument('--expanded-build');p.add_argument('--selection');a=p.parse_args();B=Path(a.worldbuild);F=Path(a.floorbuild);G=Path(a.expanded_build)if a.expanded_build else B;Q=Planetables(B);oldC=np.load(F/'columns.npy');candidate=np.load(a.candidate_columns)if not a.selection else np.load(a.selection)['columns'];N=len(candidate);parent=np.load(a.selection)['parent']if a.selection else np.arange(N);R0=Path(a.parent_rom).read_bytes();R=Path(a.candidate_rom).read_bytes();oldmeta=np.fromfile(B/'free-art1.bin',np.uint8)[:len(oldC)];newmeta=np.frombuffer(R[16+5*8192:16+5*8192+N],np.uint8);assert np.array_equal(newmeta,oldmeta[parent]);K0=np.array(json.load(open(B/'exram-row-tiles.json')))&255;K=np.where((K0>=208)&(K0<216),2,np.where((K0>=216)&(K0<224),1,3));cat=K[np.arange(18)[None,:],Q.C&63];c=cat[parent];assert np.array_equal(candidate[c!=3],oldC[parent][c!=3]);pk=json.load(open(G/'world-material-packing.json'));banks=pk['actual_art_physical_banks'];C=np.zeros((N,18),np.uint8);bottom=pk['bottom_base'];fixed=16+126*8192;AP=np.load(F/'newAP.npy');assert all(R[i:i+256]==AP[k].astype(np.uint8).tobytes()for k,i in enumerate([25616,26128]));
for i in range(N):
 base=16+banks[i//512]*8192+((i//256)&1)*4096+(i&255)
 for r in range(15):C[i,r]=R[base+r*256]
 j=R[16+4*8192+i]
 for k in range(3):
  pos=fixed+0x3d00+k*256+j if a.expanded_build else 16+4*8192+bottom+k*256+j
  C[i,15+k]=R[pos]
assert np.array_equal(C,candidate),(np.argwhere(C!=candidate)[:10]);oldcats=np.load(F/'categories.npy');domains={}
for r in range(18):
 for b,k in zip(oldC[:,r]&63,cat[:,r]):domains.setdefault((r,int(b)),set()).add(int(k))
 for b,k in enumerate(oldcats[r]):
  if k in (1,2):domains.setdefault((r,b),set()).add(int(k))
ch=np.flatnonzero(np.frombuffer(R0[16+1048576:],np.uint8)!=np.frombuffer(R[16+1048576:],np.uint8));changed_patterns={(int(i%4096//16-160),int(i//4096))for i in ch};assert all(0<=r<18 and b<62 and domains.get((r,b),set())<={3}for r,b in changed_patterns)
assert all(domains.get((r,int(v&63)),set())<={3}for i,r in np.argwhere(C!=oldC[parent])for v in (C[i,r],))
res={}
for f in sorted(Path(a.new_captures).glob('*.csv')):
 rows=list(csv.DictReader(open(f)));old=list(csv.DictReader(open(Path(a.old_captures)/f.name)));x=np.fromfile(Path(a.old_captures)/(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);y=np.fromfile(f.with_name(f.stem+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(rows)==len(old)==len(x)==len(y);ii=np.array([i for i,v in enumerate(rows)if v['mode']=='1']);x=x[ii];y=y[ii];ids=y[:,0x540:0x560].astype(np.uint16)+256*y[:,0x580:0x5a0].astype(np.uint16);orig=x[:,0x540:0x560].astype(np.uint16)+256*x[:,0x580:0x5a0].astype(np.uint16);assert np.array_equal(parent[ids],orig) and np.array_equal(x[:,0x560:0x580],y[:,0x560:0x580]);
 xx=np.array([int(rows[i]['x'])&255 for i in ii])[:,None];yy=np.array([int(rows[i]['y'])&255 for i in ii])[:,None];yaw=np.array([int(rows[i]['yaw'])for i in ii])[:,None];col=np.arange(32)[None,:];prev=oldC[orig].copy();cur=C[ids].copy();origk=cat[orig].copy()
 for k in range(2):
  r=16+k;use=(oldmeta[orig]&(1<<(4+k)))!=0;u=(Q.U[k][yaw]+xx+2*Q.D[k][yaw]*(col//2))&255;v=(Q.V[k][yaw]+yy+2*Q.E[k][yaw]*(col//2))&255;t=Q.T[k][(v&240)|(u>>4)];prev[...,r]=np.where(use,AP[k][(prev[...,r]&192)|t],prev[...,r]);cur[...,r]=np.where(use,AP[k][(cur[...,r]&192)|t],cur[...,r]);origk[...,r]=np.where(use,1,origk[...,r]);
 assert np.array_equal(prev[:,:,15:].transpose(0,2,1).reshape(-1,96),x[:,0x4a0:0x500]);assert np.array_equal(cur[:,:,15:].transpose(0,2,1).reshape(-1,96),y[:,0x4a0:0x500]);assert np.array_equal(cur[origk!=3],prev[origk!=3]);res[f.stem]=dict(active=len(ii),actual_native_rays=int(ids.size),original_geometry_parent_exact=True,actual_geometry_plane_meta_exact=True,physical_parent_profile_variants=int((ids!=orig).sum()),actual_bottom_bytes=int(ii.size*96),actual_actual_floor_ceiling_selector_exact=True,changed_wall_selector_values=int((cur!=prev).sum()))
rep=dict(candidate_ROM_sha256=hashlib.sha256(R).hexdigest(),actual_ROM_profiles_decoded=N,all_original_nonwall_ROM_art_and_selectors_exact=True,changed_wall_CHR_patterns=len(changed_patterns),changed_CHR_bytes=int(len(ch)),all_actual_geometry_meta_and_bottom_plane_phase_exact=True,per_route=res,totals={k:sum(x[k]for x in res.values())for k in ('active','actual_native_rays','physical_parent_profile_variants','actual_bottom_bytes','changed_wall_selector_values')});Path(a.out).write_text(json.dumps(rep,indent=2));print(rep['totals'])
