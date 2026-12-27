"""Fit and allocate source U/depth-specific wall variants in the existing
native row cache. Whole-cell training source projection only for gain;
actual compression cost/prefix and capacity evaluated exactly. The new
variant duplicates its prior exact geometry, non-wall and bottom bytes.
No new per-frame work or screen-space phase."""
import argparse,collections,json,hashlib,sys,math
from pathlib import Path
import numpy as np
sys.path.insert(0,'worldmaterial/src');from pack_world import measure
p=argparse.ArgumentParser();p.add_argument('plane');p.add_argument('build');p.add_argument('floor');p.add_argument('phase');p.add_argument('dictionary_rom');p.add_argument('dictionary_columns');p.add_argument('out');p.add_argument('--capacity',type=int,default=8192);p.add_argument('--gradient',type=float,default=.25);p.add_argument('--min-tiles',type=int,default=4);a=p.parse_args()
P=Path(a.plane);B=Path(a.build);F=Path(a.floor);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);base=np.load(a.dictionary_columns);C0=np.load(F/'columns.npy');parent0=np.load(B/'geometry-parent.npy');N=len(base);R0=np.load(B/'raw-state-rows.npy');Ctg=np.load(F/'categories.npy');original=np.load(B/'appearance-training.npz')['columns'];K0=np.array(json.load(open(B/'exram-row-tiles.json')))&255;K=np.where((K0>=208)&(K0<216),2,np.where((K0>=216)&(K0<224),1,3));CAT=K[np.arange(18)[None,:],original&63];assert np.array_equal(base[CAT!=3],C0[CAT!=3]);g=np.load(Path(a.phase)/'phase-groups.npz');keys=g['keys'];group=g['center'];ag=g['actual'];parents=keys//65536;J=len(keys);assert parents.max()<N
Dtype=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);T=np.fromfile(P/'tasks.bin',Dtype);H=np.load(P/'held.npy');M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(len(T),18,3));dt=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);D=np.memmap(P/'source-meta.bin',dt,mode='r',shape=(len(T),18));Y=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(len(T),144,8,3));NC=np.load(P/'native-categories.npy');rom=Path(a.dictionary_rom).read_bytes();P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PA=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0);L=np.array([.2126,.7152,.0722],np.float32)
def features(X):
 y=X@L;return np.concatenate([X.reshape(len(X),192)/np.sqrt(192),np.diff(y,axis=1).reshape(len(X),56)*math.sqrt(a.gradient/112),np.diff(y,axis=2).reshape(len(X),56)*math.sqrt(a.gradient/112)],axis=1).astype(np.float32)
def edge(X):
 y=X@L;return np.mean(np.abs(np.diff(y,axis=-2)),axis=(-2,-1))+np.mean(np.abs(np.diff(y,axis=-1)),axis=(-2,-1))
def unpack(r,b):
 z=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(z[y]>>(7-x)&1)|((z[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def group_sums(idx,X,weight):
 order=np.argsort(idx,kind='stable');ii=idx[order];j=np.r_[0,np.flatnonzero(ii[1:]!=ii[:-1])+1];u=ii[j];s=np.zeros((J,8,8,3),np.float64);c=np.zeros(J,np.float64);en=np.zeros(J,np.float64);s[u]=np.add.reduceat(X[order]*weight[order,None,None,None],j,axis=0);c[u]=np.add.reduceat(weight[order],j);en[u]=np.add.reduceat(edge(X[order])*weight[order],j);return s,c,en
V=base[parents].copy();gain=np.zeros(J);rgain=np.zeros(J);supports=np.zeros(J,np.int32);variant_near=np.zeros(J);rpt=[]
for r in range(15):
 valid=(ag>=0)&(NC[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56)&~H;ii=np.flatnonzero(valid);idx=ag[ii];X=Y[ii,r*8:r*8+8].astype(np.float32);depth=D[ii,r]['depth'];weight=np.where(depth<128,1.25,np.where(depth<320,1.1,1.)).astype(np.float32);s,c,e=group_sums(idx,X,weight);cnt=np.bincount(idx,minlength=J);supports+=cnt;mean=(s/np.maximum(1e-9,c[:,None,None,None])).astype(np.float32);E=(e/np.maximum(1e-9,c)).astype(np.float32);old=base[parents,r];pat=np.stack([unpack(r,b)for b in range(64)]);rgb=PA[:,pat].reshape(256,8,8,3);opt=[]
 wall=set(base[CAT[:,r]==3,r]&63)|set(original[CAT[:,r]==3,r]&63);nonwall=set(base[CAT[:,r]!=3,r]&63)|set(np.flatnonzero(np.isin(Ctg[r],[1,2])));wall=sorted(int(b)for b in wall if b not in nonwall and b<62);assert len(wall)>0
 opt=np.array([p*64+b for p in range(4)for b in wall],np.uint8);tf=features(rgb[opt]);fn=(tf*tf).sum(1);en=edge(rgb[opt]);oldrgb=rgb[old];mf=features(mean);oldscore=((features(oldrgb)-mf)**2).sum(1)+.6*(np.maximum(0,.6*E-edge(oldrgb))**2+.22*np.maximum(0,edge(oldrgb)-1.8*E)**2)
 active=np.flatnonzero((CAT[parents,r]==3)&(cnt>=a.min_tiles));best=np.zeros(J,np.float32);best[:]=oldscore
 for l in range(0,len(active),2048):
  j=active[l:l+2048];z=mf[j];d=(z*z).sum(1)[:,None]+fn[None,:]-2*z@tf.T;d+=.6*(np.maximum(0,.6*E[j,None]-en[None,:])**2+.22*np.maximum(0,en[None,:]-1.8*E[j,None])**2);ix=d.argmin(1);take=d[np.arange(len(j)),ix]+1.<oldscore[j];V[j[take],r]=opt[ix[take]];best[j[take]]=d[np.arange(len(j)),ix][take]
 gain+=c*(oldscore-best);rgb_old=((mean-oldrgb)**2).mean((1,2,3));rgb_new=((mean-rgb[V[:,r]])**2).mean((1,2,3));rgain+=c*(rgb_old-rgb_new);rpt.append(dict(row=r,groups=int(len(active)),changed=int(np.sum(V[:,r]!=old)),training_feature_gain=float((c*(oldscore-best)).sum())))
 print('phase fit row',r,len(active),int(np.sum(V[:,r]!=old)),flush=True)
assert np.array_equal(base[parents][CAT[parents]!=3],V[CAT[parents]!=3])and np.array_equal(V[:,15:],base[parents,15:]);desc=np.fromfile(B/'desc-bank.bin',np.uint8);direct=desc>=128;old=R0.ravel();q=group.ravel();order=np.argsort(q,kind='stable');z=q[order];lo=np.searchsorted(z,np.arange(J+1));blocks,ii=np.unique(R0.reshape(-1,4),axis=0,return_inverse=True);ii=ii.reshape(-1,64);choices=[]
# Approximate cost includes actual affected compressed block identity and
# change mask. Rank using source train only. Exact packing after each prefix.
for j in range(J):
 if gain[j]<=0 or rgain[j]<=0 or np.array_equal(V[j],base[parents[j]]):continue
 pos=order[lo[j]:lo[j+1]];assert len(pos)>0 and np.all(old[pos]==parents[j]);c=pos//256;ang=pos&255;bl=c*64+(ang//4);u,inv=np.unique(bl,return_inverse=True);mask=np.zeros(len(u),np.uint8);np.bitwise_or.at(mask,inv,1<<(ang&3));compressed=~direct[u//64];cost=len(np.unique(ii.ravel()[u[compressed]].astype(np.int64)*16+mask[compressed]));dense=len(np.unique(c[direct[c]]));score=float(gain[j])/(16+5*cost+2*dense);choices.append((score,float(gain[j]),j,pos,cost,dense))
choices.sort(key=lambda z:(-z[0],-z[1],z[2]));R=R0.copy();s=R.ravel();records=[];ids=[];limit=min(a.capacity-N,len(choices));print('positive group candidates',len(choices),'profile capacity',limit,flush=True)
for number,(score,ga,j,pos,cost,dense) in enumerate(choices[:limit],1):
 s[pos]=N+number-1;ids.append(dict(group=int(j),parent=int(parents[j]),source_tex=int((keys[j]%65536)//128),source_U_phase=int((keys[j]%128)//8),depth_band=int(keys[j]%8),source_direct_rays=len(pos),training_feature_gain=ga,training_RGB_gain=float(rgain[j]),compression_cost=cost,dense_cells=dense))
 if number in (64,128,192,256,320,384,448,512,576,640,704,768)or number==limit:
  m=measure(R,direct,N+number);m.update(added_profiles=number,retargeted_direct=int((R!=R0).sum()),training_gain=float(sum(x['training_feature_gain']for x in ids)));records.append(m);print('exact capacity prefix',m,flush=True)
feasible=[x for x in records if x['feasible']];assert feasible,'no packed capacity';n=max(x['added_profiles']for x in feasible);R=R0.copy();s=R.ravel();chosen=[]
for i,(_,_,j,pos,_,_)in enumerate(choices[:n]):s[pos]=N+i;chosen.append(j)
newC=np.r_[base,V[chosen]];pp=np.r_[np.arange(N,dtype=np.uint16),parents[chosen].astype(np.uint16)];assert np.array_equal(pp[R[(R0&0xc000)==0]],R0[(R0&0xc000)==0]);assert np.array_equal(R[(R0&0xc000)!=0],R0[(R0&0xc000)!=0]);np.savez_compressed(O/'selection.npz',original_states=R0,states=R,columns=newC,parent=pp,legacy_parent=parent0[pp],groups=np.array(chosen,np.int32));
# Heldout actual source view patches. All original source geometry
# indexes/floor/ceiling/bottom selectors remain exact. Actual source
# phase state mapping from center world geometry, not per-view RGB.
mp=np.full(J,-1,np.int32);mp[chosen]=np.arange(N,N+n);app=T['app'].astype(np.int32);newapp=np.where((ag>=0)&(mp[np.maximum(0,ag)]>=0),mp[np.maximum(0,ag)],app);np.save(O/'actual-app.npy',newapp);stats=collections.defaultdict(lambda:np.zeros(3,np.float64))
for r in range(18):
 ix=np.flatnonzero(H&(NC[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56));X=Y[ix,r*8:r*8+8].astype(np.float32);pat=np.stack([unpack(r,b)for b in range(64)]);rgb=PA[:,pat].reshape(256,8,8,3);old=rgb[base[app[ix],r]];new=rgb[newC[newapp[ix],r]];e=((X-old)**2).mean((1,2,3));f=((X-new)**2).mean((1,2,3));dep=D[ix,r]['depth'];chg=newapp[ix]!=app[ix]
 for k,z in [('all',np.ones(len(ix),bool)),('near',dep<128),('mid',(dep>=128)&(dep<320)),('far',dep>=320),('changed',chg)]:stats[k]+=np.array([z.sum(),e[z].sum(),f[z].sum()])
rep=dict(available_positive_groups=len(choices),selected=n,physical=measure(R,direct,len(newC)),frontier=records,selected_groups=ids[:n],source_holdout={k:dict(tiles=int(v[0]),base_MSE=v[1]/max(1,v[0]),candidate_MSE=v[2]/max(1,v[0]),reduction=1-v[2]/max(1,v[1]))for k,v in stats.items()},source_fit_rows=rpt,source_actual_retargeted_train=int(np.sum((newapp!=app)&~H)),source_actual_retargeted_held=int(np.sum((newapp!=app)&H)),preserved_source_geometry_parent=True,unchanged_nonwall_and_bottom=True,unchanged_gate_phase_words=True)
(O/'phase-selection.json').write_text(json.dumps(rep,indent=2));print({k:v for k,v in rep.items()if k not in ('frontier','selected_groups','source_fit_rows')},flush=True)
