"""Retarget existing five-position source geometry patch outputs to
source-wall-material variants of the same old geometry/plane parent.
No new phase pointer, patch records, branch or per-frame resolver work.
True source subcell phase chooses art with the already-native resolver.
Only selected existing output ID bytes change, plus shared art profiles."""
import argparse,json,hashlib,sys,re,collections,math
from pathlib import Path
import numpy as np
sys.path.insert(0,'worldmaterial/src');from pack_world import measure
p=argparse.ArgumentParser();p.add_argument('world');p.add_argument('plane');p.add_argument('build');p.add_argument('floor');p.add_argument('dictionary_rom');p.add_argument('dictionary_columns');p.add_argument('out');p.add_argument('--capacity',type=int,default=8192);a=p.parse_args();W=Path(a.world);P=Path(a.plane);B=Path(a.build);F=Path(a.floor);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);rom=Path(a.dictionary_rom).read_bytes();base=np.load(a.dictionary_columns);N=len(base);C0=np.load(F/'columns.npy');Ctg=np.load(F/'categories.npy');oldC=np.load(B/'appearance-training.npz')['columns'];rr=np.array(json.load(open(B/'exram-row-tiles.json')))&255;kk=np.where((rr>=208)&(rr<216),2,np.where((rr>=216)&(rr<224),1,3));CAT=kk[np.arange(18)[None,:],oldC&63];assert np.array_equal(base[CAT!=3],C0[CAT!=3]);legacy=np.load(B/'geometry-parent.npy');R=np.load(B/'raw-state-rows.npy');s=(B/'region.inc').read_text();banks=np.array([int(x)for x in re.search(r'^patchBank: .byte (.*)$',s,re.M)[1].split(',')]);pages=np.array([int(x)for x in re.search(r'^patchPage: .byte (.*)$',s,re.M)[1].split(',')]);groups=len(banks)*256*5;prior=np.zeros(groups,np.int32);off=np.zeros((groups,2),np.int32)
for i in range(groups):
 ptr,phase=divmod(i,5);g,lo=divmod(ptr,256);p0=16+(int(banks[g])&127)*8192+(int(pages[g])-128)*256+phase*256+lo;off[i]=(p0,p0+5*256);prior[i]=rom[p0]+256*(rom[p0+5*256]&31)
assert prior.max()<N
DT=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);DD=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);T=np.fromfile(P/'tasks.bin',DT);U=np.fromfile(W/'tasks.bin',DT);Y=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(len(T),144,8,3));D=np.memmap(P/'source-meta.bin',DD,mode='r',shape=(len(T),18));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(len(T),18,3));H=np.load(P/'held.npy');NC=np.load(P/'native-categories.npy');Y0=np.memmap(W/'source.rgb',np.uint8,mode='r',shape=(len(U),120,8,3));D0=np.memmap(W/'source-meta.bin',DD,mode='r',shape=(len(U),15));M0=np.memmap(W/'source-mask.bin',np.uint8,mode='r',shape=(len(U),15,3));H0=np.load(W/'held-cells.npy')[U['cell']];offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);angle=(T['yaw'].astype(int)+offs[T['phase']])&255;raw=R[T['cell'],angle];x=((T['x'].astype(int)+800)%32)//4;y=((-2016-T['y'].astype(int))%32)//4;phase=np.where((x>=3)&(x<5)&(y>=3)&(y<5),0,1+(y//4)*2+x//4);g=np.where((raw&0xc000)==0x4000,(raw&0x3fff).astype(int)*5+phase,-1);raw0=R[U['cell'],U['yaw']];g0=np.where((raw0&0xc000)==0x4000,(raw0&0x3fff).astype(int)*5+U['phase'],-1);assert np.all(prior[g[g>=0]]==T['app'][g>=0])and np.all(prior[g0[g0>=0]]==U['app'][g0>=0]);
# 3 actual source FOV factors from earlier projection study. The actual
# viewport samples outweigh center/quarter reference. Both sets sealed
# to identical whole-cell train/holdout split.
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PA=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0);L=np.array([.2126,.7152,.0722],np.float32)
def features(X):
 y=X@L;return np.concatenate([X.reshape(len(X),192)/np.sqrt(192),np.diff(y,axis=1).reshape(len(X),56)*math.sqrt(.4/112),np.diff(y,axis=2).reshape(len(X),56)*math.sqrt(.4/112)],axis=1).astype(np.float32)
def edge(X):
 y=X@L;return np.mean(np.abs(np.diff(y,axis=-2)),axis=(-2,-1))+np.mean(np.abs(np.diff(y,axis=-1)),axis=(-2,-1))
def unpack(r,b):
 z=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(z[y]>>(7-x)&1)|((z[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def sums(ids,X,w):
 if not len(ids):return np.zeros((groups,8,8,3),np.float64),np.zeros(groups),np.zeros(groups)
 order=np.argsort(ids,kind='stable');i=ids[order];j=np.r_[0,np.flatnonzero(i[1:]!=i[:-1])+1];u=i[j];s=np.zeros((groups,8,8,3),np.float64);c=np.zeros(groups,np.float64);e=np.zeros(groups,np.float64);s[u]=np.add.reduceat(X[order]*w[order,None,None,None],j,axis=0);c[u]=np.add.reduceat(w[order],j);e[u]=np.add.reduceat(edge(X[order])*w[order],j);return s,c,e
V=base[prior].copy();gain=np.zeros(groups);rgbgain=np.zeros(groups);actualsupport=np.zeros(groups);centerSupport=np.zeros(groups);rpt=[]
for r in range(15):
 a0=np.flatnonzero((g>=0)&~H&(NC[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56));b0=np.flatnonzero((g0>=0)&~H0&(CAT[U['app'],r]==3)&(D0[:,r]['mask']==3)&(M0[:,r,2]>=56));X=Y[a0,r*8:r*8+8].astype(np.float32);U0=Y0[b0,r*8:r*8+8].astype(np.float32);dep=D[a0,r]['depth'];dep0=D0[b0,r]['depth'];w=np.where(dep<128,1.4,np.where(dep<320,1.1,1.)).astype(np.float32);w0=np.where(dep0<128,.35,np.where(dep0<320,.28,.20)).astype(np.float32);sa,ca,ea=sums(g[a0],X,w);sb,cb,eb=sums(g0[b0],U0,w0);S=sa+sb;C=ca+cb;E=(ea+eb)/np.maximum(C,1e-9);mu=(S/np.maximum(1e-9,C[:,None,None,None])).astype(np.float32);actualsupport+=np.bincount(g[a0],minlength=groups);centerSupport+=np.bincount(g0[b0],minlength=groups)
 pat=np.stack([unpack(r,b)for b in range(64)]);rgb=PA[:,pat].reshape(256,8,8,3);old=base[prior,r];nonwall=set(base[CAT[:,r]!=3,r]&63)|set(np.where(np.isin(Ctg[r],[1,2]))[0]);wall=sorted((set(base[CAT[:,r]==3,r]&63)|set(oldC[CAT[:,r]==3,r]&63))-nonwall);opt=np.array([p*64+b for p in range(4)for b in wall if b<62],np.uint8);tf=features(rgb[opt]);fn=(tf*tf).sum(1);en=edge(rgb[opt]);mf=features(mu);orig=rgb[old];oe=edge(orig);origScore=((features(orig)-mf)**2).sum(1)+.9*(np.maximum(0,.6*E-oe)**2+.24*np.maximum(0,oe-1.8*E)**2);best=origScore.copy();ix=np.flatnonzero((CAT[prior,r]==3)&(C>=3));
 for l in range(0,len(ix),2048):
  j=ix[l:l+2048];z=mf[j];d=(z*z).sum(1)[:,None]+fn[None,:]-2*z@tf.T;d+=.9*(np.maximum(0,.6*E[j,None]-en[None,:])**2+.24*np.maximum(0,en[None,:]-1.8*E[j,None])**2);a0=d.argmin(1);good=d[np.arange(len(j)),a0]+1<origScore[j];V[j[good],r]=opt[a0[good]];best[j[good]]=d[np.arange(len(j)),a0][good]
 gain+=C*(origScore-best);rgbgain+=C*(((mu-orig)**2).mean((1,2,3))-((mu-rgb[V[:,r]])**2).mean((1,2,3)));rpt.append(dict(row=r,eligible_groups=len(ix),changed=int((V[:,r]!=old).sum()),training_phase_feature_gain=float((C*(origScore-best)).sum())))
 print('patch phase row',r,'eligible',len(ix),'changed',int((V[:,r]!=old).sum()),flush=True)
assert np.array_equal(V[CAT[prior]!=3],base[prior][CAT[prior]!=3])and np.array_equal(V[:,15:],base[prior,15:]);# Deduplicate byte-identical appearance variants of same prior parent.
choice=collections.defaultdict(list)
for j in range(groups):
 if gain[j]>0 and rgbgain[j]>0 and actualsupport[j]>=2 and not np.array_equal(V[j],base[prior[j]]):choice[(int(prior[j]),V[j].tobytes())].append(j)
rank=sorted(choice.items(),key=lambda q:-sum(gain[i]for i in q[1]));newC=[c.copy()for c in base];pp=list(range(N));patch=[];slotmap=np.full(groups,-1,np.int32);capacity=a.capacity-N;cnt=0
# Keep exact current compressed state rows; art-only profiles consume at
# most one extra reclaimed bank. All existing phase records stay in
# their original physical slots; no extra resolver or map work.
for key,ids in rank:
 parent=key[0];p0=np.frombuffer(key[1],np.uint8).copy();assert len(p0)==18
 # Reuse an existing identical exact-parent profile only if its old ID
 # itself is the geometry parent (no implicit semantic alias).
 if cnt>=capacity:break
 v=len(newC);newC.append(p0);pp.append(parent);cnt+=1
 for j in ids:
  slotmap[j]=v;patch.append(dict(slot=int(j//5),phase=int(j%5),prior=int(prior[j]),new_profile=v,physical_offsets=off[j].tolist(),training_feature_gain=float(gain[j]),training_RGB_gain=float(rgbgain[j]),actual_train_support=int(actualsupport[j]),source_quarter_train_support=int(centerSupport[j])))
newC=np.array(newC,np.uint8);pp=np.array(pp,np.uint16);assert len(newC)<=8192;physical=measure(R,np.fromfile(B/'desc-bank.bin',np.uint8)>=128,len(newC));assert physical['feasible'],physical;np.savez_compressed(O/'selection.npz',original_states=R,states=R,columns=newC,parent=pp,legacy_parent=legacy[pp]);app=T['app'].astype(np.int32);newapp=np.where((g>=0)&(slotmap[np.maximum(0,g)]>=0),slotmap[np.maximum(0,g)],app);np.save(O/'actual-app.npy',newapp)
# Independent heldout actual viewport assessment; no selected source RGB
# from heldout entering training or ranking of physical patch outputs.
score=collections.defaultdict(lambda:np.zeros(3,np.float64))
for r in range(18):
 ix=np.flatnonzero(H&(NC[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56));X=Y[ix,r*8:r*8+8].astype(np.float32);pat=np.stack([unpack(r,b)for b in range(64)]);rgb=PA[:,pat].reshape(256,8,8,3);a0=((X-rgb[base[app[ix],r]])**2).mean((1,2,3));a1=((X-rgb[newC[newapp[ix],r]])**2).mean((1,2,3));dep=D[ix,r]['depth'];chg=newapp[ix]!=app[ix];pa=g[ix]>=0
 for k,z in [('all',np.ones(len(ix),bool)),('near',dep<128),('mid',(dep>=128)&(dep<320)),('far',dep>=320),('existing_patch',pa),('changed',chg),('changed_near',chg&(dep<128))]:score[k]+=np.array([z.sum(),a0[z].sum(),a1[z].sum()])
q=dict(selected_art_profiles=len(newC)-N,retargeted_existing_patch_slots=len(patch),original_patch_phase_words_unchanged=True,original_map_state_words_unchanged=True,original_resolver_and_patch_count_unchanged=True,exact_prior_geometry_and_plane_bottom_parent=True,existing_patch_train_samples=int(((g>=0)&~H).sum()),existing_patch_held_samples=int(((g>=0)&H).sum()),actual_train_updated=int(((newapp!=app)&~H).sum()),actual_held_updated=int(((newapp!=app)&H).sum()),physical=physical,heldout={k:dict(tiles=int(v[0]),base_MSE=v[1]/max(1,v[0]),new_MSE=v[2]/max(1,v[0]),reduction=1-v[2]/max(1,v[1]))for k,v in score.items()},phase_output_retargets=patch,per_row_source_fit=rpt)
(O/'patch-material-selection.json').write_text(json.dumps(q,indent=2));print({k:v for k,v in q.items()if k not in ('phase_output_retargets','per_row_source_fit')},flush=True)
