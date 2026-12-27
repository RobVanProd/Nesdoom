"""Test if the actual source wall plane can be reconstructed cheaply from
a source-sector/material PVS plus the old profile's depth proxy.

The old profile is a geometry/art key, not a true line ID. All profile
priors fit on whole training cells. The geometry lists derive from original
source wall labels, without pixel colors or controller routes. This is a
diagnostic host model, not native code or a replacement visibility solver.
"""
import argparse,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('plane');p.add_argument('world');p.add_argument('oracle');p.add_argument('out');a=p.parse_args()
P=Path(a.plane);W=Path(a.world);O=Path(a.oracle)
task=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')])
desc=np.dtype([('line','<u2'),('side','<u2'),('tex','<u2'),('ztop','<i2'),('eye','<i2'),('u','<f4'),('v','<f4'),('depth','<f4'),('part','u1'),('lo','u1'),('hi','u1')])
A=np.fromfile(P/'tasks.bin',task);T=np.fromfile(W/'tasks.bin',task);H=np.load(P/'held.npy');D=np.memmap(O/'view-lines.bin',desc,mode='r',shape=(len(A),18));C=np.memmap(O/'center-view-lines.bin',desc,mode='r',shape=(len(A),18));R=np.memmap(O/'radial-lines.bin',desc,mode='r',shape=(len(T),15));center=np.load(W/'center-index.npy')
f=open(P/'source.txt');nt,nl,ns,nsec,nn,nsub,nwall,sky=map(int,f.readline().split());dims=np.array([list(map(int,f.readline().split()))[:2] for _ in range(nt)]);L=np.array([list(map(int,f.readline().split())) for _ in range(nl)]);S=np.array([list(map(int,f.readline().split())) for _ in range(ns)]);Sec=np.array([list(map(int,f.readline().split())) for _ in range(nsec)]);N=np.array([list(map(int,f.readline().split())) for _ in range(nn)]);sub=np.array([int(f.readline())for _ in range(nsub)])
def sector(x,y):
 q=nn-1
 while not q&32768:
  X,Y,dx,dy,A,B=N[q];q=A if (x-X)*dy>(y-Y)*dx else B
 return sub[q&32767]
def dominant(M):
 s=np.argmin(np.where(M['line']!=65535,np.abs(np.arange(M.shape[-1])-8.5),100),axis=-1);return np.take_along_axis(M,s[...,None],axis=-1)[...,0],s
V,vr=dominant(D);RC,rr=dominant(R);VC,cr=dominant(C);valid=V['line']!=65535
# Correct center screen-ray and door state vs quantized angular/open prior.
M=(V['line']==VC['line'])&(V['side']==VC['side'])&(V['part']==VC['part'])&(V['tex']==VC['tex'])&(V['ztop']==VC['ztop'])
ix=np.flatnonzero(H&valid);a0=-A['yaw'].astype(float)*2*np.pi/256;u=(A['phase']*8+4.5-128)/192.;ray=np.stack([np.cos(a0)+np.sin(a0)*u,np.sin(a0)-np.cos(a0)*u],1);pos=np.stack([A['x'],A['y']],1)
start=np.array([sector(x,y)for x,y in pos],np.uint8);cells=np.load(W/'cells.npy').astype(int);SC=np.array([sector(-800+c%160*32+16,-2016-c//160*32-16)for c in cells],np.uint8);rs=SC[T['cell']]
# Source primary section tuple (line, side, tex, ztop, part); ztop includes
# door-dependent top height. Deduplicated PVS per actual source sector/tex.
key=np.stack([RC['line'],RC['side'],RC['tex'],RC['ztop'].astype(int),RC['part']],1).astype(np.int32)
k2,ki=np.unique(key,axis=0,return_inverse=True);ok=RC['line']!=65535
lists={}
for s in np.unique(rs):
 z=ki[(rs==s)&ok];u=np.unique(z)
 for tex in np.unique(k2[u,2]):
  j=u[k2[u,2]==tex];lists[(int(s),int(tex))]=j
def hist(z):
 return dict(count=len(z),mean=float(np.mean(z))if len(z)else None,p50=float(np.median(z))if len(z)else None,p95=float(np.quantile(z,.95))if len(z)else None,max=float(np.max(z))if len(z)else None)
# Fit material+depth hints from *source true actual held-cell data*.
NPROFILE=7424;tex0=np.full(NPROFILE,-1,np.int32);med=np.zeros(NPROFILE);anchor=np.zeros(NPROFILE);low=np.zeros(NPROFILE);high=np.zeros(NPROFILE)
# Old G live geometry art profile is the control, no true line info in ID.
app=A['app'];train=~H&valid
for i in range(NPROFILE):
 z=np.flatnonzero(train&(app==i))
 if not len(z):continue
 val,c=np.unique(V[z]['tex'],return_counts=True);tex0[i]=int(val[np.argmax(c)]);z=z[V[z]['tex']==tex0[i]];med[i]=np.median(V[z]['depth']);anchor[i]=np.median(vr[z]);low[i]=np.quantile(V[z]['depth'],.25);high[i]=np.quantile(V[z]['depth'],.75)
predtex=tex0[app]
# Categorical depth Q8 hint; alternatives deliberately compare exact
# source depth upper bound to learned profile median, and within-cell U.
lv=L[:,2:4]-L[:,:2];length=np.linalg.norm(lv,axis=1);normal=np.stack([lv[:,1],-lv[:,0]],1)
result={'held_exact_view_center_primary':dict(samples=len(ix),same_original_wall_section=int(M[ix].sum()),same_original_material=int((VC['tex'][ix]==V['tex'][ix]).sum()),source_visibility_change=int((~M[ix]).sum())), 'sector_material_PVS':dict(primary_sections=len(k2)-1,sector_texture_lists=len(lists),list_lengths=hist([len(z)for z in lists.values()]),entries=sum(len(z)for z in lists.values()),source_lists_two_byte_entries=2*sum(len(z)for z in lists.values()),profile_prior_bytes_dense=NPROFILE*2,sector_count=len(np.unique(rs))), 'profile_hint':dict(held_tex_match=int((predtex[ix]==V['tex'][ix]).sum()),held_samples=len(ix),seen_profiles=int((tex0[app[ix]]>=0).sum()),median_depth_error=hist(np.abs(med[app[ix]]-V['depth'][ix])),log8_depth_hint_error=None)}
# Actual texture dimensions encode source coordinates in world units.
# Quantize one byte depth to nearest 8 units to 2040u; compare ideal true
# depth hint to learned median and a 4-bit power-of-two approximation.
bins=np.array([4,8,12,16,24,32,48,64,80,96,128,160,224,320,512,768])
depq=bins[np.argmin(abs(med[:,None]-bins[None,:]),axis=1)]
result['profile_hint']['log8_depth_hint_error']=hist(abs(depq[app[ix]]-V['depth'][ix]))
# Finite sidedef orientation + projected source wall vertical section
# intervals, no candidate chosen by color. Exact source section span
# check for candidate requires true sector heights and real door bit.
res=collections.defaultdict(lambda:collections.Counter());errs=collections.defaultdict(list);nlist=[];nvalid=[]
for j in ix:
 g=V[j];true=int(g['tex']);hint=int(predtex[j]);q=float(g['depth']);rid=int(app[j]);source_sec=int(start[j]);eye=float(g['eye']);doors=int(A['door'][j]);py=pos[j];dxy=ray[j]
 def caps(s):
  v=Sec[s];return v[6] if v[5]>=0 and (doors&(1<<int(v[5]))) else v[1]
 for mode,tex,depth in [('oracle_tex_depth',true,q),('profile_tex_depth',hint,med[rid]),('oracle_tex_profile_depth',true,med[rid]),('profile_tex_quant_depth',hint,depq[rid]),('profile_tex_depth8unit',hint,round(med[rid]/8)*8)]:
  res[mode]['sample']+=1
  cand=lists.get((source_sec,tex),[])
  if mode=='profile_tex_depth':nlist.append(len(cand))
  if not len(cand):continue
  li,si,tx,zt,part=k2[cand].T;s0=S[si,5];other=np.where(L[li,5]==si,L[li,6],L[li,5]);sideflip=L[li,5]!=si
  den=normal[li]@dxy;dist=np.divide(((L[li,:2]-py)*normal[li]).sum(1),den,out=np.full_like(den,-1,dtype=float),where=abs(den)>1e-12)
  hit=py+dist[:,None]*dxy;fraction=((hit-L[li,:2])*lv[li]).sum(1)/length[li]**2
  # Front side: source sidedef1 is on right of oriented line.
  face=((py-L[li,:2])*normal[li]).sum(1)
  front=np.where(sideflip,face<=1e-8,face>=-1e-8)
  vv=(dist>.001)&(fraction>=-1e-8)&(fraction<=1+1e-8)&front
  # Source primary section clipped by its actual door/portal ceiling
  # and floor. Keep only valid section side/texture and z interval.
  for it in np.flatnonzero(vv):
   own=int(s0[it]);oth=int(other[it]);ce=caps(own);fl=Sec[own,0];p=int(part[it]);ztop=int(zt[it]);sd=S[si[it]]
   if p==1:lo,hi=fl,ce;vv[it]=oth==65535 or bool(L[li[it],4]&1)
   elif oth==65535:vv[it]=False;continue
   else:
    nxt=int(S[oth,5]);nf=Sec[nxt,0];nc=caps(nxt)
    if p==2:lo,hi=max(fl,nc),ce;vv[it]=nc>nf and nc<ce and int(sd[2])==tex
    elif p==3:lo,hi=fl,min(ce,nf);vv[it]=nc>nf and nf>fl and int(sd[3])==tex
    elif p==4:lo,hi=fl,ce;vv[it]=nc<=nf and (int(sd[4])if sd[6]else int(sd[2]))==tex
    else:vv[it]=False;continue
   if not vv[it]:continue
   # Ensure one projected visible tile-center row can intersect this
   # vertical section; nearest horizon sample is chosen by source ray.
   z=eye+(72-(np.arange(18)*8+4)-.5)*dist[it]/192.
   vv[it]=np.any((z>=lo-1e-8)&(z<=hi+1e-8))
  if mode=='profile_tex_depth':nvalid.append(int(vv.sum()))
  if not vv.any():continue
  res[mode]['valid_candidate']+=1
  exact=(li==g['line'])&(si==g['side'])&(tx==g['tex'])&(zt==g['ztop'])&(part==g['part'])
  if np.any(vv&exact):res[mode]['actual_section_in_list']+=1
  z=np.argmin(np.where(vv,np.abs(dist-depth),np.inf))
  if exact[z]:res[mode]['exact_section']+=1
  # True continuous tangent coordinate from the selected source plane.
  uw=(1-fraction[z] if sideflip[z] else fraction[z])*length[li[z]]+S[si[z],0];w=dims[true,0];err=abs((uw-float(g['u'])+w/2)%w-w/2)
  errs[mode].append(err)
  if tex==true and err<=2:res[mode]['world_U_within_2']+=1
  if tex==true and err<=8:res[mode]['world_U_within_8']+=1
result['candidate_list_actual_per_held_ray']=hist(nlist);result['candidate_intersections_actual_per_held_ray']=hist(nvalid)
result['selection']={k:{**v,'U_error_on_any_valid_selection':hist(errs[k])}for k,v in res.items()}
Path(a.out).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
