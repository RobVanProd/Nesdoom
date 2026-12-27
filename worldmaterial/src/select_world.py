"""Choose global source material variants by held-out-free training
gain / exact physical cache pressure; then test true packed bank use.
All new source material profiles duplicate their original geometry
parent, not new geometry. Direct source ray records select the proper
source texture/U bucket from the whole-map offline geometry projection;
gate and subcell variant records remain original. Refit base profiles
on remaining source occurrences only. Source-heldout metrics never
choose the representation."""
import argparse,json,sys,math,collections,hashlib
from pathlib import Path
import numpy as np
from pack_world import measure
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('fit');p.add_argument('rom');p.add_argument('build');p.add_argument('out');p.add_argument('--gradient',type=float,default=.18);p.add_argument('--limit',type=int,default=1256);a=p.parse_args()
P=Path(a.source);F=Path(a.fit);B=Path(a.build);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);D=np.load(F/'groups.npz');keys=D['keys'];G0=D['g0'];G1=D['g1'];C=np.load(B/'appearance-training.npz')['columns'];N=len(C);R0=np.load(P/'states.npy');cen=np.load(P/'center-index.npy');g0=G0[cen];g1=G1[cen];desc=np.fromfile(B/'desc-bank.bin',np.uint8);direct=desc>=128;gain=np.load(F/'gain.npy');V=np.load(F/'var-fit.npy');Bfit=np.load(F/'base-fit.npy');S,SC,SQ,VS,VC,VQ=[np.load(F/n)for n in ['base-sum.npy','base-count.npy','base-q.npy','variant-sum.npy','variant-count.npy','variant-q.npy']]
assert np.all(g0[(R0&0xc000)!=0]==-1)and np.all(g1[(R0&0xc000)!=0]==-1)
# Source physical 4-ray block and affected mask. Actual compressed map
# tuple identities, not estimated article-sized metadata.
blocks,inv=np.unique(R0.reshape(-1,4),axis=0,return_inverse=True);inv=inv.reshape(-1,64)
def positions(g):
 q=g.ravel();order=np.argsort(q,kind='stable');ids=q[order];lo=np.searchsorted(ids,np.arange(len(keys)+1));return [order[lo[j]:lo[j+1]]for j in range(len(keys))]
P0=positions(g0);P1=positions(g1);choices=[]
for j,k in enumerate(keys):
 if gain[j]<=0:continue
 base=int(k)//1024;tex=(int(k)%1024)//5;phase=(int(k)%1024)%5
 q=P0[j]if phase==4 else P1[j];ii=q//256;aa=q&255
 if not len(q):continue
 block=ii*64+(aa//4);u,inv2=np.unique(block,return_inverse=True);mask=np.zeros(len(u),np.uint8);np.bitwise_or.at(mask,inv2,1<<(aa&3))
 comp=~direct[u//64];cost=len(np.unique(inv.ravel()[u[comp]].astype(np.int64)*16+mask[comp]));dense_count=len(np.unique(ii[direct[ii]]))
 # Add 16 bytes for the new shared strip and approximate physical
 # run word growth; exact memory accounting follows.
 score=float(gain[j])/(16+5*cost+2*dense_count)
 choices.append((score,float(gain[j]),int(j),base,tex,phase,q,int(cost),int(dense_count)))
choices.sort(key=lambda z:(-z[0],-z[1],z[2]))
chosen=[];texUsed=set();phaseUsed=set();Q=R0.copy();records=[];flat=Q.ravel();ids=[]
prefix=set([64,128,192,256,384,512,640,768,896,1024,1152,a.limit])
for score,ga,j,base,tex,phase,q,cost,dc in choices:
 if (base,tex)in texUsed or (phase==4 and (base,tex)in phaseUsed):continue
 if phase==4:texUsed.add((base,tex))
 else:phaseUsed.add((base,tex))
 assert np.all(flat[q]==base),(base,q[:5],flat[q[:5]])
 k=len(chosen);flat[q]=N+k;chosen.append((j,q));ids.append(dict(group=int(j),parent=base,texture=tex,phase=phase,train_gain=ga,priority=score,source_rays=len(q),affected_compressed_block_tuples=cost,affected_dense_rows=dc))
 n=len(chosen)
 if n in prefix or n>=a.limit:
  r=measure(Q,direct,N+n);r.update(added_profiles=n,source_rays=int(np.count_nonzero(Q!=R0)),cells=int(np.count_nonzero(np.any(Q!=R0,1))),training_gain=float(sum(x['train_gain']for x in ids)))
  records.append(r);print('exact candidate prefix',r,flush=True)
 if n>=a.limit:break
if len(chosen) not in prefix:
 n=len(chosen);r=measure(Q,direct,N+n);r.update(added_profiles=n,source_rays=int(np.count_nonzero(Q!=R0)),cells=int(np.count_nonzero(np.any(Q!=R0,1))),training_gain=float(sum(x['train_gain']for x in ids)));records.append(r);print(r,flush=True)
feasible=[r for r in records if r.get('feasible',False)]
assert feasible,'no feasible variant prefix'
n=max(r['added_profiles']for r in feasible);chosen=chosen[:n];ids=ids[:n];R=R0.copy();q=R.ravel()
for j,(g,pos)in enumerate(chosen):q[pos]=N+j
assert measure(R,direct,N+n)['feasible']
J=np.array([j for j,_ in chosen]);parents=keys[J]//1024;parent=np.r_[np.arange(N,dtype=np.uint16),parents.astype(np.uint16)]
# Subtract disjoint selected group sufficient statistics from original
# base profile source-color training distribution. All gate/phase
# observations remain in these exact geometry-parent fits.
S0=S.copy();C0=SC.copy();Q0=SQ.copy()
for j,pp in zip(J,parents):
 S0[:,pp]-=VS[:,j];C0[:,pp]-=VC[:,j];Q0[:,pp]-=VQ[:,j]
assert C0.min()>=0
# Float addition order may create tiny negative squared errors; count
# identity is exact and zero-support rows retain original values.
T=np.array(json.load(open(B/'exram-row-tiles.json')))&255;KAT=np.where((T>=208)&(T<216),2,np.where((T>=216)&(T<224),1,3));CAT=KAT[np.arange(18)[None,:],C&63]
rom=Path(a.rom).read_bytes()[16+1048576:];P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
PA=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0);OPT=np.empty((15,256,192),np.float32)
for r in range(15):
 pat=[]
 for b in range(64):
  v=rom[b*4096+(160+r)*16:b*4096+(161+r)*16];pat.append([[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)])
 OPT[r]=PA[:,np.array(pat,np.uint8)].reshape(256,192)
def feature(X):
 Y=X.reshape(-1,8,8,3)@np.array([.2126,.7152,.0722],np.float32);return np.concatenate([X,np.sqrt(a.gradient)*np.diff(Y,axis=1).reshape(len(X),-1),np.sqrt(a.gradient)*np.diff(Y,axis=2).reshape(len(X),-1)],1)
def fit(S,N,initial):
 Q=initial.copy();I=np.arange(len(Q))
 for r in range(15):
  A=S[:,r]/np.maximum(1,N[:,r,None]);Z=feature(A);old=Q[:,r]
  for k in (2,3):
   g=np.flatnonzero((CAT[:,r]==k)&(N[:,r]>=4))
   if not len(g):continue
   opt=(np.arange(4)[:,None]*64+np.flatnonzero(KAT[r]==k)[None,:]).ravel();X=feature(OPT[r,opt]);norm=(X*X).sum(1)
   for l in range(0,len(g),4096):
    j=g[l:l+4096];s=Z[j];d=(s*s).sum(1)[:,None]+norm[None,:]-2*s@X.T;i=d.argmin(1);base=np.sum((feature(OPT[r,old[j]])-s)**2,1);take=(base-d[np.arange(len(j)),i])>5.;Q[j[take],r]=opt[i[take]]
 return Q
Cbase=fit(S0[0],C0[0],C);Cnew=np.concatenate([Cbase,V[J]])
assert np.array_equal(Cnew[:,15:],C[parent,15:]) and np.array_equal(CAT[parent],KAT[np.arange(18)[None,:],Cnew&63])
# Numeric source residual on entire independently held-out whole-cell
# source distribution. Compute true squared error from sufficient stats.
def scores():
 out={}
 for split in range(2):
  rep={k:np.zeros(3,np.float64)for k in ('all','wall','ceiling','floor')}
  for ss,cc,qq,pa,new in [(S0,C0,Q0,np.arange(N),Cbase),(VS[:,J],VC[:,J],VQ[:,J],parents,V[J])]:
   for r in range(15):
    for k,label in [(1,'floor'),(2,'ceiling'),(3,'wall')]:
     z=CAT[pa,r]==k;U=ss[split,z,r].astype(np.float64);n0=cc[split,z,r].astype(np.float64);sq=qq[split,z,r]
     if not len(n0):continue
     def err(A):
      y=OPT[r,A[z,r]].astype(np.float64);return float((sq+(y*y).sum(1)*n0-2*(y*U).sum(1)).sum()/192.)
     v=np.array([n0.sum(),err(C[pa]),err(new)]);rep[label]+=v;rep['all']+=v
  out['heldout'if split else'train']={k:dict(tiles=int(n),original_MSE=b/max(1,n),new_MSE=c/max(1,n),reduction=1-c/max(b,1))for k,(n,b,c)in rep.items()}
 return out
np.savez_compressed(O/'selection.npz',original_states=R0,states=R,columns=Cnew,parent=parent,variant_groups=J)
np.savez_compressed(O/'base-control.npz',original_states=R0,states=R0,columns=Bfit,parent=np.arange(N,dtype=np.uint16))
report=dict(frontier=records,selected=measure(R,direct,len(Cnew)),selected_profiles=n,source_material_variants=ids,changed_direct_rays=int((R!=R0).sum()),affected_world_cells=int(np.any(R!=R0,1).sum()),source_sufficient_statistic_scores=scores(),unchanged_native_geometry_parent=True,gate_phase_states_unchanged=True)
(O/'selection-summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items()if k not in ('frontier','source_material_variants')},flush=True)
