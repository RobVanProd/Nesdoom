"""Measure factoring angular wall-plane identity by *world geometry* rather
than complete view states. Exact center-ray streams are calibration labels,
not runtime view images. Count cyclic surface order dictionaries, possible
sector-local visibility lists and joint profile/plane palette pressure."""
import argparse,json,collections,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('oracle');p.add_argument('world');p.add_argument('source');p.add_argument('out');a=p.parse_args();O=Path(a.oracle);W=Path(a.world);P=Path(a.source);D=np.load(O/'canonical-keys.npz');Q=D['center_keys'];K=D['keys'];ids=D['center_ids'];cells=np.load(W/'cells.npy').astype(int)
f=open(P/'source.txt');nt,nl,ns,nsec,nn,nsub,nwall,sky=map(int,f.readline().split());tex=np.array([list(map(int,f.readline().split())) for _ in range(nt)]);L=np.array([list(map(int,f.readline().split())) for _ in range(nl)]);S=np.array([list(map(int,f.readline().split())) for _ in range(ns)]);sec=np.array([list(map(int,f.readline().split())) for _ in range(nsec)]);N=np.array([list(map(int,f.readline().split())) for _ in range(nn)]);sub=np.array([int(f.readline())for _ in range(nsub)])
def getsector(x,y):
 q=nn-1
 while not q&32768:
  X,Y,dx,dy,A,B=N[q];q=A if (x-X)*dy>(y-Y)*dx else B
 return sub[q&32767]
sectors=np.array([getsector(-800+c%160*32+16,-2016-c//160*32-16)for c in cells])
def hist(x):x=np.asarray(x);return dict(min=float(x.min()),median=float(np.median(x)),p95=float(np.quantile(x,.95)),max=float(x.max()),mean=float(x.mean()))
def runs(q):
 st=np.r_[0,np.flatnonzero(q[1:]!=q[:-1])+1];return q[st],np.r_[st[1:]-1,255].astype(np.uint8)
def angle_orders(q):
 seq=[];lengths=[];offsets=[];ends=[];n=0
 for row in q:
  v,e=runs(row);ends.append(e);s=tuple(map(int,v))
  if len(s)>1 and s[0]==s[-1]:s=s[:-1]
  # Circular canonicalization; known absolute heading could be restored
  # by storing rotation index + first event. Boundary angles NOT free.
  s=min(tuple(s[i:]+s[:i])for i in range(len(s)));seq.append(s);lengths.append(len(s))
 cnt=collections.Counter(seq);tot=sum(len(v) for v in cnt);print('order unique',len(cnt),'runs total',sum(lengths),flush=True)
 return dict(unique_cyclic_orders=len(cnt),sequence_value_count=tot,sequence_value_bytes_2=tot*2,row_ref_bytes=2*len(q),independent_boundary_angles_bytes=sum(len(e)for e in ends),mean_run_count=float(np.mean(lengths)),most_common_orders=cnt.most_common(3),angle_order_dictionary_bytes_with_lengths=(tot*2)+len(cnt),unique_sector_candidate_lists=None)
r={'source_world_canonical':angle_orders(Q),'sector_visibility':{},'joint_existing_profile_and_plane':{},'plane_factorization':{}}
per_sector=[set(Q[sectors==s].ravel()) for s in np.unique(sectors)];r['sector_visibility']=dict(used_sectors=len(per_sector),descriptor_lists=hist([len(x)for x in per_sector]),total_distinct_entries=sum(len(x)for x in per_sector),total_entry_bytes_2=2*sum(len(x)for x in per_sector),note='Sector PVS union from all source legal center directions; runtime still must find correct nearest visible section and clipping/portal/material.')
# Adjacent grid cells with equal cyclic visible order, or highly coherent
# visible plane sets regardless of heading. This estimates the possible
# compression from world-space visibility neighborhoods, not a decoder.
ordered=[]
for row in Q:
 v,e=runs(row);s=tuple(map(int,v));s=s[:-1]if len(s)>1 and s[0]==s[-1]else s;s=min(tuple(s[i:]+s[:i])for i in range(len(s)));ordered.append(s)
I={c:i for i,c in enumerate(cells)};adj=[];delta=[];shared=[];same_order=[]
for c,i in I.items():
 for d in (1,160):
  if c+d not in I:continue
  j=I[c+d];aa,bb=set(Q[i]),set(Q[j]);adj.append((i,j));delta.append(len(aa^bb));shared.append(len(aa&bb)/max(1,len(aa|bb)));same_order.append(ordered[i]==ordered[j])
r['neighbor_coherence']=dict(pairs=len(adj),same_exact_cyclic_order=int(sum(same_order)),set_symmetric_difference=hist(delta),intersection_over_union=hist(shared))
# Source orientation and material metadata key sizes. No depth/plane
# intercept means physical world offset cannot be reconstructed exactly.
for name,columns in [('material',[0]),('signed_tangent_material',[0,1,2]),('material_tangent_U_origin',[0,1,2,4]),('material_tangent_UV_origin',[0,1,2,4,5]),('full_plane',[0,1,2,3,4,5])]:
 u,ix=np.unique(K[:,columns],axis=0,return_inverse=True);q=ix[Q];z=dict(unique_keys=len(u),bits=int(np.ceil(np.log2(len(u)))));g=ids.ravel().astype(np.int64);j=q.ravel().astype(np.int64);U=np.unique(g*len(u)+j)
 z['joint_profiles']=len(U);z['joint_profile_index_bits']=int(np.ceil(np.log2(len(U))));z['raw_joint_16bit_fit']=len(U)<=65536
 # Train split per whole source cell.
 H=np.load(W/'held-cells.npy');tr=np.broadcast_to(~H[:,None],q.shape).ravel();te=~tr;G=int(g.max())+1;key=g*len(u)+j;k,n=np.unique(key[tr],return_counts=True);x=k//len(u);v=k%len(u);o=np.lexsort((v,-n,x));pick=o[np.r_[0,np.flatnonzero(x[o][1:]!=x[o][:-1])+1]];mp=np.full(G,-1);mp[x[pick]]=v[pick];z['held_profile_majority_accuracy']=float((mp[g[te]]==j[te]).mean());r['plane_factorization'][name]=z
# Joint dictionary cardinality; cell-specific palette compression, no
# assumption on current mapper's 13-bit per-mask run ordinal limit.
code=ids.astype(np.int64)*len(K)+Q;u,x=np.unique(code,return_inverse=True);x=x.reshape(code.shape);c0=np.array([len(np.unique(row))for row in ids]);c1=np.array([len(np.unique(row))for row in x])
run0=1+(ids[:,1:]!=ids[:,:-1]).sum(1);run1=1+(x[:,1:]!=x[:,:-1]).sum(1)
r['joint_existing_profile_and_plane']=dict(unique_pairs=len(u),ids_before=int(ids.max())+1,palette_entries_old=hist(c0),palette_entries_joint=hist(c1),run_counts_before=hist(run0),run_counts_joint=hist(run1),run_count_added=int((run1-run0).sum()),max_joint_palette_entries=int(c1.max()),codebook_bytes_min_3_per=int(len(u)*3),minimum_index_bits=int(np.ceil(np.log2(len(u)))),note='Primary source wall plane only, not all portal surfaces or actual unsnapped correction.')
Path(a.out).write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2),flush=True)
