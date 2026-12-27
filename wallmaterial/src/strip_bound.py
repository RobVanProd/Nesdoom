"""Information/representation diagnostic: source-world texture strip codes
separate from geometry, fit to independent source viewport train cells.
Compare center-ray descriptor available without subcell ray tracing with
true unsnapped source descriptor (unrealizable free oracle). Learned
shared 2bpp wall codebook only; not a new native ROM. This establishes the
cost/fidelity limit of separate live wall art versus profile-ID art."""
import argparse,collections,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('worldsource');p.add_argument('parent_rom');p.add_argument('worldbuild');p.add_argument('floorbuild');p.add_argument('out');p.add_argument('--rows',nargs='+',type=int,default=list(range(18)));p.add_argument('--mode',choices=('center','true'),required=True);p.add_argument('--max-a',type=int,default=4);p.add_argument('--max-b',type=int,default=3);p.add_argument('--max-c',type=int,default=3);p.add_argument('--continuity',type=float,default=.16);a=p.parse_args()
P=Path(a.source);W=Path(a.worldsource);B=Path(a.worldbuild);F=Path(a.floorbuild);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);rom=Path(a.parent_rom).read_bytes();C=np.load(F/'columns.npy');originalC=np.load(B/'appearance-training.npz')['columns'];cat0=np.load(F/'categories.npy');N=len(C);assert N==7424
M0=np.fromfile(B/'free-art1.bin',np.uint8);oldcat=np.array(json.load(open(B/'exram-row-tiles.json')))&255;cat=np.where((oldcat>=208)&(oldcat<216),2,np.where((oldcat>=216)&(oldcat<224),1,3));CAT=cat[np.arange(18)[None,:],originalC&63];assert np.all(CAT[:,:15]==cat0[np.arange(15)[None,:],C[:,:15]&63]);packmeta=json.load(open(B/'world-material-packing.json'));banks=packmeta['actual_art_physical_banks'];bottom=packmeta['bottom_base'];bi=np.frombuffer(rom[16+4*8192:16+4*8192+N],np.uint8).astype(np.int32)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);T=np.fromfile(P/'tasks.bin',dt);nt=len(T);Y=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(nt,144,8,3));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(nt,18,3));dd=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);D=np.memmap(P/'source-meta.bin',dd,mode='r',shape=(nt,18));S=np.load(P/'native-selectors.npy');nativecat=np.load(P/'native-categories.npy');held=np.load(P/'held.npy');app=T['app'].astype(np.int32);assert app.max()<N
worldT=np.fromfile(W/'tasks.bin',dt);nw=len(worldT);D0=np.memmap(W/'source-meta.bin',dd,mode='r',shape=(nw,15));center=np.load(W/'center-index.npy');heldcells=np.load(W/'held-cells.npy');R=np.load(B/'raw-state-rows.npy');nativeR=np.where((R&0xc000)==0,R,worldT['app'][center]).astype(np.int32);dims=np.array(json.load(open(P/'materials.json'))['texture_dims']);freq=np.bincount(nativeR.ravel(),minlength=N)
# Palette entries are the independently sampled real core RGB values.
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PAL=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.float32).reshape(2,4,4,3);PA=PAL.mean(0);L=np.array([.2126,.7152,.0722],np.float32);BAYER=(np.tile(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32),(2,2))+.5)/16.

def unpack(r,b):
 z=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(z[y]>>(7-x)&1)|((z[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def pack(z):return bytes(sum(((int(z[y,x])>>i)&1)<<(7-x)for x in range(8))for i in (0,1)for y in range(8))
def features(X,grad=.30):
 y=X@L;return np.concatenate([X.reshape(len(X),192)/np.sqrt(192),np.diff(y,axis=1).reshape(len(X),56)*math.sqrt(grad/112),np.diff(y,axis=2).reshape(len(X),56)*math.sqrt(grad/112)],axis=1).astype(np.float32)
def edge(Y):
 y=Y@L;return np.mean(np.abs(np.diff(y,axis=-2)),axis=(-2,-1))+np.mean(np.abs(np.diff(y,axis=-1)),axis=(-2,-1))
def graycorr(X,Y):
 x=X@L;y=Y@L;x=x-x.mean((1,2),keepdims=True);y=y-y.mean((1,2),keepdims=True);return (x*y).mean((1,2))/np.maximum(1,x.std((1,2))*y.std((1,2)))
def quant(X,p):return np.argmin(((X[:,:,None,:]-PA[p][None,None,:])**2).sum(3),2).astype(np.uint8)
def source_dither(X,p,u,v):
 pal=PA[p];d=((X[:,:,None,:]-pal[None,None])**2).sum(3);o=np.argsort(d,axis=2);i=o[:,:,0];j=o[:,:,1];q=pal[j]-pal[i];f=np.clip(((X-pal[i])*q).sum(2)/np.maximum(1,(q*q).sum(2)),0,1);dith=np.roll(BAYER,(int(v)%4,int(u)%4),axis=(0,1));return np.where(f>dith,j,i).astype(np.uint8)
def add_arrays(ids,X,weights,n):
 order=np.argsort(ids,kind='stable');i=ids[order];ss=np.r_[0,np.flatnonzero(i[1:]!=i[:-1])+1];U=i[ss];q=np.zeros((n,8,8,3),np.float64);cnt=np.zeros(n,np.float64);en=np.zeros(n,np.float64)
 q[U]=np.add.reduceat(X[order]*weights[order,None,None,None],ss,axis=0);cnt[U]=np.add.reduceat(weights[order],ss);en[U]=np.add.reduceat(edge(X[order])*weights[order],ss);return q,cnt,en

def adjacency(r,grp,nn):
 # Source-world true U coherence of adjacent angular rays in each
 # training cell. Same original source wall tex, similar depth, small
 # wrapped source U step. No held-out cell is accessed for learning.
 if r>=15:return None,dict(edges=0,source_pairs=0)
 src=D0[center[~heldcells],r];ii=grp[nativeR[~heldcells]];jj=np.roll(ii,-1,axis=1);dst=np.roll(src,-1,axis=1);tex=src['tex'].astype(int);dep=src['depth'].astype(int);d1=dst['depth'].astype(int);u=src['u'].astype(int);v=dst['u'].astype(int);w=dims[np.minimum(tex,len(dims)-1),0];du=np.abs(u-v);du=np.minimum(du,np.abs(w-du));good=(src['mask']==3)&(dst['mask']==3)&(tex==dst['tex'])&(np.abs(dep-d1)<=np.maximum(8,dep*.25))&(du<=np.maximum(4,w*.16))&(ii!=jj)&(ii>=0)&(jj>=0)&(dep<512)
 q=ii[good].astype(np.int64);z=jj[good].astype(np.int64);n0=len(q);codes=np.concatenate([q*nn+z,z*nn+q]);k,c=np.unique(codes,return_counts=True);i=k//nn;j=k%nn
 return (i,j,c.astype(np.float32)),dict(edges=len(k),source_pairs=n0)

def assign(Pat,mu,E,cnt,oldsel,options,grad,energy,adj=None,prev=None,cont=0):
 # Palette × shared native pattern space. A source-world continuity
 # term compares predicted adjacent real-source residuals, not flicker.
 rows=np.array([PA[p,Pat[b]]for p,b in options],np.float32);mf=features(mu,grad);tf=features(rows,grad);en=edge(rows);norm=(tf*tf).sum(1)
 target=mf.copy();weights=np.ones(len(mu),np.float32)
 if adj is not None and prev is not None and cont:
  i,j,w=adj;pred=features(np.array([PA[int(v>>6),Pat[int(v&63)]]for v in prev]),grad);res=pred-mf;agg=np.zeros_like(mf);c=np.zeros(len(mu),np.float32);np.add.at(agg,i,res[j]*w[:,None]);np.add.at(c,i,w);target+=np.float32(cont/(1+cont))*agg/np.maximum(1,c[:,None]);weights[:]=1+cont
 op=np.array([p*64+b for p,b in options],np.uint8);selected=oldsel.copy();err=np.zeros(len(mu),np.float32)
 for l in range(0,len(mu),2048):
  ix=np.arange(l,min(len(mu),l+2048));z=target[ix];d=(z*z).sum(1)[:,None]+norm[None,:]-2*z@tf.T
  d+=energy*(np.maximum(0,.65*E[ix,None]-en[None,:])**2+.24*np.maximum(0,en[None,:]-1.75*E[ix,None])**2)
  k=np.argmin(d,1);selected[ix]=op[k];err[ix]=np.maximum(0,d[np.arange(len(ix)),k]);
 # Source-empty groups carry their immutable old selected pattern;
 # their prototype itself is protected by weighted previous-art guards.
 selected[cnt<=0]=oldsel[cnt<=0];return selected,err

def optimize_bank(Pat,oldpat,sel,b,mu,cnt,E,med,uv,grad,energy,structured,adjmu=None):
 ids=np.flatnonzero((sel&63)==b);pi=sel[ids]>>6
 if not len(ids):return None
 c=cnt[ids].astype(np.float64);W=np.bincount(pi,weights=c,minlength=4);total=W.sum()
 if total<=0:return oldpat[b].copy()
 w=(W/total).astype(np.float32);M=np.zeros((4,8,8,3),np.float32);SE=np.zeros(4,np.float32)
 for p in range(4):
  z=ids[pi==p];cc=cnt[z];s=cc.sum()
  if s:M[p]=(mu[z]*cc[:,None,None,None]).sum(0)/s;SE[p]=(E[z]*cc).sum()/s
 cost=np.sum(w[:,None,None,None,None]*(M[:,:,:,None,:]-PA[:,None,None,:,:])**2,axis=(0,4))/3;rgb=cost.argmin(2).astype(np.uint8)
 if not structured:return rgb
 target=float(w@SE);opts=[rgb,Pat[b],oldpat[b]]
 # Real source profile medoids and phase-anchored projected dither.
 # Select representative source patches using complete source RGB and
 # gradient feature, weighted by support in the current bank/palette.
 for p in range(4):
  q=ids[pi==p]
  if not len(q):continue
  # Nearest useful source features and stronger source seam/contrast
  # representatives. No source-holdout samples enter these options.
  d=((mu[q]-M[p])**2).mean((1,2,3))+.8*(E[q]-SE[p])**2;order=np.argsort(d,kind='stable')[:4]
  for i in q[order]:
   for z in (mu[i],med[i]):
    opts.append(quant(z,p));opts.append(source_dither(z,p,*uv[i]))
  # Keep original texture-oriented shape but permit material color
  # gradients to be learned. All possible palette-level pair dithers.
  for i in range(4):
   for j in range(i+1,4):
    q0=PA[p,j]-PA[p,i];v=np.clip(((M[p]-PA[p,i])*q0).sum(2)/max(1,float((q0*q0).sum())),0,1)
    for phase in (uv[q[order[0]]],(0,0)):
     dith=np.roll(BAYER,(int(phase[1])%4,int(phase[0])%4),(0,1));opts.append(np.where(v>dith,j,i).astype(np.uint8))
 # Optimize shared pattern in all observed real palette contexts.
 MF=features(M,grad);seen=set();best=None
 for z in opts:
  k=z.tobytes()
  if k in seen:continue
  seen.add(k);im=PA[:,z];val=float((w*((features(im,grad)-MF)**2).sum(1)).sum());en=float(w@edge(im));val+=energy*(max(0,.65*target-en)**2+.24*max(0,en-1.75*target)**2)
  if best is None or val<best[0]:best=(val,z.copy())
 return best[1]

def evaluate(X,ix,gi,pat,sel):
 rows=np.array([PA[int(z>>6),pat[int(z&63)]]for z in sel],np.float32);pred=rows[gi];y=X@L;v=pred@L;err=((X-pred)**2).mean((1,2,3));g=.5*(((np.diff(y,axis=1)-np.diff(v,axis=1))**2).mean((1,2))+((np.diff(y,axis=2)-np.diff(v,axis=2))**2).mean((1,2)));return err,g,edge(X),edge(pred),graycorr(X,pred)


# Wall strip at real view ray: nearest vertical source wall sample to
# horizon anchors its true world tex U and V origin (relative to eye).
# A single continuous material strip predicts all wall rows where that
# wall is visible; portals/mixed walls retain original profile. Source
# horizontal UV phase and depth are quantized in WORLD coordinates.
def key_of(meta):
 sel=np.argmin(np.where(meta['mask']==3,np.abs(np.arange(meta.shape[1])-8.5),100),axis=1);q=meta[np.arange(len(meta)),sel];tex=q['tex'].astype(int);dep=q['depth'].astype(int);u=q['u'].astype(int);v=q['v'].astype(int);w=dims[np.minimum(tex,len(dims)-1),0];h=dims[np.minimum(tex,len(dims)-1),1];ok=(q['mask']==3)&(tex<len(dims));u0=np.minimum(15,u*16//np.maximum(1,w));origin=np.mod(v-((sel*8+4.0-72)*dep/192.),h);v0=np.minimum(7,(origin*8/np.maximum(1,h)).astype(int));# Actual perspective depth buckets.
 db=np.searchsorted([32,64,96,128,192,256,384,640],dep,side='right');u0=np.where(dep<128,u0,np.where(dep<320,(u0//2)*2,(u0//4)*4));v0=np.where(dep<128,v0,(v0//2)*2);keys=tex.astype(np.int64)*2048+u0*128+v0*16+db;coarse=tex.astype(np.int64)*128+(u0//4)*32+(v0//4)*16+db;return np.where(ok,keys,-1),np.where(ok,coarse,-1),tex,dep
if a.mode=='center':
 offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);ang=(T['yaw'].astype(int)+offs[T['phase']])&255;meta=D0[center[T['cell'],ang]]
else:meta=D
key,coarse,texture,depth=key_of(meta);del meta
# Train-only key support. Use hierarchical coarse fallback instead of
# peeking at the held-out texture image for an unseen exact fine key.
fine,counts=np.unique(key[(key>=0)&~held],return_counts=True);fine=fine[counts>=4];c0,cnt0=np.unique(coarse[(coarse>=0)&~held],return_counts=True);c0=c0[cnt0>=6];pos=np.searchsorted(fine,key);fi=np.where((key>=0)&(pos<len(fine))&(fine[np.minimum(len(fine)-1,pos)]==key),pos,-1);p0=np.searchsorted(c0,coarse);ci=np.where((coarse>=0)&(p0<len(c0))&(c0[np.minimum(len(c0)-1,p0)]==coarse),len(fine)+p0,-1);group=np.where(fi>=0,fi,ci).astype(int);ng=len(fine)+len(c0)
print('descriptor',a.mode,'fine keys',len(fine),'coarse fallback',len(c0),'train groups',int((group[~held]>=0).sum()),'held groups',int((group[held]>=0).sum()),'native ray groups',len(np.unique(group[group>=0])),flush=True)
report=[];Sums={v:collections.defaultdict(lambda:np.zeros(7,np.float64))for v in ('V31G','RGB','structured','free_pattern_bound')};coverage=collections.Counter()
for r in a.rows:
 started=time.time();valid=(nativecat[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56);train=np.flatnonzero(valid&~held&(group>=0)&(D[:,r]['tex']==texture));test=np.flatnonzero(valid&held);tracked=(group[test]>=0)&(D[test,r]['tex']==texture[test]);coverage['actual_matched_wall_tiles']+=len(test);coverage['descriptor_same_source_wall_texture_tiles']+=int(tracked.sum());
 if not len(train):continue
 ids=np.unique(group[train]);mp=np.full(ng,-1,np.int32);mp[ids]=np.arange(len(ids));gi=mp[group[train]];n=len(ids);X=Y[train,r*8:r*8+8].astype(np.float32);dep=D[train,r]['depth'];weight=np.where(dep<128,1.3,np.where(dep<320,1.1,1.)).astype(np.float32);s,c,e=add_arrays(gi,X,weight,n);mu=(s/np.maximum(c[:,None,None,None],1e-9)).astype(np.float32);E=(e/np.maximum(c,1e-9)).astype(np.float32);c=c.astype(np.float32);oldpat=np.stack([unpack(r,b)for b in range(64)]);oldsel=np.zeros(n,np.uint8);sv=C[T['app'][train],r];# most frequently selected original wall pattern per source key
 pair=gi*256+sv;u0,n0=np.unique(pair,return_counts=True);i0=u0//256;z=u0&255;order=np.lexsort((z,-n0,i0));pick=order[np.r_[0,np.flatnonzero(i0[order][1:]!=i0[order][:-1])+1]];oldsel[i0[pick]]=z[pick]
 dom=collections.defaultdict(set)
 for b,k in zip(C[:,r]&63,CAT[:,r]):dom[int(b)].add(int(k))
 if r>=16:
  for b in np.where(cat0[r]==1)[0]:dom[int(b)].add(1)
 wall=[b for b in range(62)if dom.get(b)=={3} or b not in dom and cat0[r,b] not in (1,2)];opt=[(p,b)for p in range(4)for b in wall]
 # A source medoid from the training source wall key, not profile.
 d=((X-mu[gi])**2).mean((1,2,3))+.55*(edge(X)-E[gi])**2;order=np.lexsort((train,d,gi));j=order[np.r_[0,np.flatnonzero(gi[order][1:]!=gi[order][:-1])+1]];med=mu.copy();uv=np.zeros((n,2),np.int32);med[gi[j]]=X[j];uv[gi[j]]=np.stack([D[train[j],r]['u'],D[train[j],r]['v']],1)
 dc=((mu[:,None,:,:,None,:]-PA[None,:,None,None,:,:])**2).sum(5);bp=dc.argmin(4).astype(np.uint8);pi=dc.min(4).sum((2,3)).argmin(1);bound=np.array([PA[int(p),bp[i,p]]for i,p in enumerate(pi)],np.float32)
 pat=oldpat.copy();sel=oldsel.copy()
 for it in range(a.max_a):
  sel,err=assign(pat,mu,E,c,oldsel,opt,0.,0.);highest=np.argsort(-err,kind='stable');j=0
  for b in wall:
   v=optimize_bank(pat,oldpat,sel,b,mu,c,E,med,uv,0.,0.,False)
   if v is None:k=int(highest[j%len(highest)]);v=bp[k,pi[k]];j+=1
   pat[b]=v
 APat=pat.copy();ASel=assign(pat,mu,E,c,oldsel,opt,0.,0.)[0]
 for it in range(a.max_b):
  sel,err=assign(pat,mu,E,c,oldsel,opt,.45,1.25)
  for b in wall:
   v=optimize_bank(pat,oldpat,sel,b,mu,c,E,med,uv,.45,1.25,True)
   if v is not None:pat[b]=v
 BSel=assign(pat,mu,E,c,oldsel,opt,.45,1.25)[0];BPat=pat.copy();gt=np.where(group[test]>=0,mp[np.maximum(0,group[test])],-1);ok=tracked&(gt>=0);coverage['actual_held_tiles_with_train_key']=coverage.get('actual_held_tiles_with_train_key',0)+int(ok.sum());Y0=Y[test,r*8:r*8+8].astype(np.float32);old=PA[(C[T['app'][test],r]>>6)[:,None,None],oldpat[C[T['app'][test],r]&63]];preds={'V31G':old.copy()}
 for name,pat,sel in [('RGB',APat,ASel),('structured',BPat,BSel)]:
  p=old.copy();s=sel[gt[ok]];p[ok]=PA[(s>>6)[:,None,None],pat[s&63]];preds[name]=p
 p=old.copy();p[ok]=bound[gt[ok]];preds['free_pattern_bound']=p;score={};dep=D[test,r]['depth'];labels={'all':np.ones(len(test),bool),'near':dep<128,'mid':(dep>=128)&(dep<320),'far':dep>=320,'mapped':ok}
 for name,p in preds.items():
  err=((Y0-p)**2).mean((1,2,3));y=Y0@L;v=p@L;g=.5*(((np.diff(y,axis=1)-np.diff(v,axis=1))**2).mean((1,2))+((np.diff(y,axis=2)-np.diff(v,axis=2))**2).mean((1,2)));se=edge(Y0);ne=edge(p);corr=graycorr(Y0,p)
  score[name]={}
  for k,z in labels.items():
   vv=np.array([z.sum(),err[z].sum(),g[z].sum(),se[z].sum(),ne[z].sum(),corr[z].sum(),0]);Sums[name][k]+=vv;score[name][k]=dict(tiles=int(vv[0]),RGB_MSE=vv[1]/max(1,vv[0]),gradient_MSE=vv[2]/max(1,vv[0]),luma_corr=vv[5]/max(1,vv[0]))
 report.append(dict(row=r,train_keys=n,wall_patterns=len(wall),train_source_tiles=len(train),test_tiles=len(test),test_mapped=int(ok.sum()),source_coverage=int(tracked.sum()),score=score));print('row',r,'time',round(time.time()-started,1),'keys',n,'mapped',int(ok.sum()),'/',len(test), [(k,round(v['all']['RGB_MSE'],1),round(v['all']['luma_corr'],3))for k,v in score.items()],flush=True)
 (O/'progress.json').write_text(json.dumps(report,indent=2))
res=dict(mode=a.mode,fine_train_keys=len(fine),coarse_train_keys=len(c0),actual_source_metadata_potential_only=True,coverage=dict(coverage),aggregate={k:{q:dict(tiles=int(v[0]),RGB_MSE=v[1]/max(1,v[0]),gradient_MSE=v[2]/max(1,v[0]),source_edge=v[3]/max(1,v[0]),native_edge=v[4]/max(1,v[0]),luma_corr=v[5]/max(1,v[0]))for q,v in s.items()}for k,s in Sums.items()},rows=report,note='No native implementation. Source texture/U/V-at-horizon/depth key learned independently of native geometry ID. True key uses exact source material at unsnapped pose (oracle), center key uses source ray-cell lookup only. Same native color palettes and 8x8 shared pattern capacity. Held-out source cells excluded from fitting. Mixed source surfaces and unobserved keys fall back to V31G.')
(O/'strip-bound.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items()if k!='rows'},indent=2))
