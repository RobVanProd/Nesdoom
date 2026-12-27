"""Joint source-world wall dictionary and selector factorization for V32.
The existing lossless geometry/UV-profile row cache remains unchanged.
Learn actual shared 8x8 native two-bit patterns and profile selector
values from source-only true camera/viewport projections. Existing
phase/material profile identities and all non-wall bytes are immutable.
A = RGB factorization. B = projected texture/gradient medoids + edge
energy. C = source-world adjacent yaw phase continuity, no screen pan.
All held-out cells are sealed until independent scoring."""
import argparse,collections,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('worldsource');p.add_argument('parent_rom');p.add_argument('worldbuild');p.add_argument('floorbuild');p.add_argument('out');p.add_argument('--rows',nargs='+',type=int,default=list(range(18)));p.add_argument('--max-a',type=int,default=4);p.add_argument('--max-b',type=int,default=3);p.add_argument('--max-c',type=int,default=3);p.add_argument('--continuity',type=float,default=.16);p.add_argument('--texture-medoid',type=float,default=0.);p.add_argument('--edge-weight',type=float,default=1.25);p.add_argument('--edge-min',type=float,default=.65);p.add_argument('--structure-gradient',type=float,default=.45);a=p.parse_args()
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
  d+=energy*(np.maximum(0,a.edge_min*E[ix,None]-en[None,:])**2+.24*np.maximum(0,en[None,:]-1.75*E[ix,None])**2)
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
  seen.add(k);im=PA[:,z];val=float((w*((features(im,grad)-MF)**2).sum(1)).sum());en=float(w@edge(im));val+=energy*(max(0,a.edge_min*target-en)**2+.24*max(0,en-1.75*target)**2)
  if best is None or val<best[0]:best=(val,z.copy())
 return best[1]

def evaluate(X,ix,gi,pat,sel):
 rows=np.array([PA[int(z>>6),pat[int(z&63)]]for z in sel],np.float32);pred=rows[gi];y=X@L;v=pred@L;err=((X-pred)**2).mean((1,2,3));g=.5*(((np.diff(y,axis=1)-np.diff(v,axis=1))**2).mean((1,2))+((np.diff(y,axis=2)-np.diff(v,axis=2))**2).mean((1,2)));return err,g,edge(X),edge(pred),graycorr(X,pred)

outputs={n:C.copy()for n in ('A','B','C')};patterns={n:{}for n in outputs};reports=[];overall={n:collections.defaultdict(lambda:np.zeros(7,np.float64))for n in ('old','bound','A','B','C')}
for r in a.rows:
 started=time.time();domain=collections.defaultdict(set)
 for b,k in zip(C[:,r]&63,CAT[:,r]):domain[int(b)].add(int(k))
 if r>=16:
  for b in np.where(cat0[r]==1)[0]:domain[int(b)].add(1)
 wallbanks=sorted(b for b in range(62)if domain.get(b)=={3} or b not in domain and cat0[r,b] not in (1,2));assert all(cat0[r,b] not in (1,2)for b in wallbanks)
 # G has new floor bank slots not present in original row tile dictionary;
 # derive wall group from actual C and safe geometry category.
 wallbanks=[b for b in wallbanks if domain.get(b,set())<= {3}];assert len(wallbanks)>0
 grp=np.arange(N,dtype=np.int32)if r<15 else bi.copy();n0=int(grp.max())+1;oldg=np.zeros(n0,np.uint8);kind=np.zeros(n0,np.uint8);oldg[grp]=C[:,r];kind[grp]=CAT[:,r]
 assert np.array_equal(oldg[grp],C[:,r]);assert np.array_equal(kind[grp],CAT[:,r]);activeg=np.flatnonzero(kind==3);rem=np.full(n0,-1,np.int32);rem[activeg]=np.arange(len(activeg));g0=rem[grp];oldsel=oldg[activeg];n=len(activeg);oldpat=np.stack([unpack(r,b)for b in range(64)]);options=[(p,b)for p in range(4)for b in wallbanks]
 valid=(nativecat[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56)&(g0[app]>=0)
 train=np.flatnonzero(valid&~held);test=np.flatnonzero(valid&held);assert len(train)>0 and len(test)>0
 gi=g0[app[train]];S0=Y[train,r*8:r*8+8].astype(np.float32);depth=D[train,r]['depth'];weight=np.where(depth<128,1.35,np.where(depth<320,1.15,1.)).astype(np.float32)
 sums,cnt,es=add_arrays(gi,S0,weight,n);oldRGB=np.array([PA[int(z>>6),oldpat[int(z&63)]]for z in oldsel],np.float32);mu=np.where(cnt[:,None,None,None]>0,sums/np.maximum(cnt[:,None,None,None],1e-9),oldRGB).astype(np.float32);E=np.where(cnt>0,es/np.maximum(cnt,1e-9),edge(oldRGB)).astype(np.float32)
 # Protect original unseen group art with pseudo-counts derived from
 # actual source direction support. Does not read held-out source RGB.
 groupfreq=np.bincount(g0[g0>=0],weights=freq[g0>=0],minlength=n);guard=np.where(cnt<2,np.minimum(8,np.maximum(1,groupfreq*.02)),0).astype(np.float32);Cw=(cnt+guard).astype(np.float32)
 # Source medoid for each group: closest real training patch to its
 # projected mean with actual source high-frequency structure retained.
 me=mu[gi];d=((S0-me)**2).mean((1,2,3))+.55*(edge(S0)-E[gi])**2;order=np.lexsort((train,d,gi));ix0=np.r_[0,np.flatnonzero(gi[order][1:]!=gi[order][:-1])+1];med=mu.copy();uv=np.zeros((n,2),np.int32);j=order[ix0];med[gi[j]]=S0[j];uv[gi[j]]=np.stack([D[train[j],r]['u'],D[train[j],r]['v']],1)
 # Independent per-group unrestricted palette/texel oracle. This is an
 # upper-bound diagnostic on fixed profile IDs, not a runtime design.
 dc=((mu[:,None,:,:,None,:]-PA[None,:,None,None,:,:])**2).sum(5);Bpat=dc.argmin(4).astype(np.uint8);pi=dc.min(4).sum((2,3)).argmin(1);bound=np.array([PA[int(p),Bpat[i,p]]for i,p in enumerate(pi)],np.float32)
 # A: joint tile/art and selector factorization.
 # Option H preserves actual source medoid texture differences while
 # retaining the source group's exact RGB intensity mean.
 rawmu=mu.copy();mean=mu.mean((1,2),keepdims=True);mm=med-med.mean((1,2),keepdims=True);muH=mean+(1-a.texture_medoid)*(mu-mean)+a.texture_medoid*mm;muH=np.clip(muH,0,255).astype(np.float32)if a.texture_medoid else mu
 pat=oldpat.copy();sel=oldsel.copy();history=[]
 for it in range(a.max_a):
  sel,err=assign(pat,mu,E,cnt,oldsel,options,0.,0.);gain=float((err*cnt).sum()/max(1,cnt.sum()));history.append(('A',it,gain,int(len(np.unique(sel&63)))))
  used=set((sel&63).tolist());highest=np.argsort(-err,kind='stable');idx=0
  for b in wallbanks:
   z=optimize_bank(pat,oldpat,sel,b,mu,Cw,E,med,uv,0.,0.,False)
   if z is None:
    j=int(highest[idx%len(highest)]);idx+=1;z=Bpat[j,pi[j]]
   pat[b]=z
 sel,err=assign(pat,mu,E,cnt,oldsel,options,0.,0.);Apat=pat.copy();Asel=sel.copy()
 # B: source-derived actual texture/gradient structure.
 # Keep candidate patterns from real projected medoids and ordered world
 # texture phase. The source artifact A is retained as a control.
 for it in range(a.max_b):
  sel,err=assign(pat,muH,E,cnt,oldsel,options,a.structure_gradient,a.edge_weight);history.append(('B',it,float((err*cnt).sum()/max(1,cnt.sum())),int(len(np.unique(sel&63)))))
  for b in wallbanks:
   z=optimize_bank(pat,oldpat,sel,b,muH,Cw,E,med,uv,a.structure_gradient,a.edge_weight,True)
   if z is not None:pat[b]=z
 sel,err=assign(pat,muH,E,cnt,oldsel,options,a.structure_gradient,a.edge_weight);Bpat1=pat.copy();Bsel=sel.copy()
 # C: true source adjacent world-angle residuals. Same source texture,
 # nearby source U, similar depth. The candidate follows the source
 # differential rather than changing arbitrary neighboring tiles.
 adj,adjrep=adjacency(r,g0,n)
 for it in range(a.max_c):
  prev=sel.copy();sel,err=assign(pat,muH,E,cnt,oldsel,options,a.structure_gradient,a.edge_weight,adj,prev,a.continuity);history.append(('C',it,float((err*cnt).sum()/max(1,cnt.sum())),int(len(np.unique(sel&63)))))
  for b in wallbanks:
   z=optimize_bank(pat,oldpat,sel,b,muH,Cw,E,med,uv,a.structure_gradient,a.edge_weight,True)
   if z is not None:pat[b]=z
 sel,err=assign(pat,muH,E,cnt,oldsel,options,a.structure_gradient,a.edge_weight,adj,sel,a.continuity);Cpat=pat.copy();Csel=sel.copy();cands={'old':(oldpat,oldsel),'A':(Apat,Asel),'B':(Bpat1,Bsel),'C':(Cpat,Csel)}
 for name,(p0,z)in cands.items():
  if name=='old':continue
  for b in wallbanks:patterns[name][(r,b)]=p0[b].copy()
  outputs[name][:,r]=np.where(g0>=0,z[np.maximum(0,g0)],C[:,r])
 # Real source heldout patches; the complete heldout data were excluded
 # from source fitting and world-phase neighbor graph. Report native
 # pattern warning if near texture energy or source gradient regresses.
 Y0=Y[test,r*8:r*8+8].astype(np.float32);gt=g0[app[test]];dep=D[test,r]['depth'];near=dep<128;mid=(dep>=128)&(dep<320);far=dep>=320
 allres={}
 for name,(pat,sel)in cands.items():
  ee,gg,se,ne,corr=evaluate(Y0,test,gt,pat,sel);allres[name]={}
  for label,z in [('all',np.ones(len(test),bool)),('near',near),('mid',mid),('far',far)]:
   n1=int(z.sum());allres[name][label]=dict(tiles=n1,RGB_MSE=float(ee[z].mean())if n1 else 0,gradient_MSE=float(gg[z].mean())if n1 else 0,source_edge=float(se[z].mean())if n1 else 0,native_edge=float(ne[z].mean())if n1 else 0,luma_corr=float(corr[z].mean())if n1 else 0);overall[name][label]+=np.array([n1,ee[z].sum(),gg[z].sum(),se[z].sum(),ne[z].sum(),corr[z].sum(),0])
  # Training-independent continuity metric on evaluated adjacent actual
  # source ray pairs is deferred to native held-out controller footage.
 bp=bound[gt];be=((Y0-bp)**2).mean((1,2,3));yy=Y0@L;zz=bp@L;bg=.5*(((np.diff(yy,axis=1)-np.diff(zz,axis=1))**2).mean((1,2))+((np.diff(yy,axis=2)-np.diff(zz,axis=2))**2).mean((1,2)));se=edge(Y0);ne=edge(bp);cc=graycorr(Y0,bp)
 for label,z in [('all',np.ones(len(test),bool)),('near',near),('mid',mid),('far',far)]:overall['bound'][label]+=np.array([z.sum(),be[z].sum(),bg[z].sum(),se[z].sum(),ne[z].sum(),cc[z].sum(),0])
 rr=dict(row=r,safe_wall_patterns=len(wallbanks),groups=n,source_training_tiles=len(train),source_held_tiles=len(test),source_unsupported_groups=int((cnt<2).sum()),source_adjacency=adjrep,history=history,heldout=allres,elapsed_s=time.time()-started);reports.append(rr);print('row',r,'elapsed',round(rr['elapsed_s'],1),'groups',n,'wall banks',len(wallbanks),'held src',len(test),[(k,round(v['all']['RGB_MSE'],1),round(v['all']['luma_corr'],3),round(v['all']['native_edge'],1))for k,v in allres.items()],flush=True)
 # Write progress without large source arrays. Candidate ROMs below.
 (O/'progress.json').write_text(json.dumps(reports,indent=2))

def build(name,Q):
 out=bytearray(rom);changed=set();P0=patterns[name];patches={}
 assert np.array_equal(Q[CAT!=3],C[CAT!=3]);
 for i,r in np.argwhere(Q!=C):
  i=int(i);r=int(r);v=int(Q[i,r]);old=int(C[i,r]);assert CAT[i,r]==3
  off=16+banks[i//512]*8192+((i//256)&1)*4096+(i&255)+r*256 if r<15 else 16+4*8192+bottom+(r-15)*256+int(bi[i]);assert rom[off]==old and (off not in patches or patches[off]==v);patches[off]=v
 for off,v in patches.items():out[off]=v
 for (r,b),z in P0.items():
  pos=16+1048576+b*4096+(160+r)*16;out[pos:pos+16]=pack(z)
  if bytes(out[pos:pos+16])!=rom[pos:pos+16]:changed.add((r,b))
 (O/(name+'.nes')).write_bytes(out);np.save(O/(name+'-columns.npy'),Q)
 return dict(sha256=hashlib.sha256(out).hexdigest(),changed_wall_CHR_patterns=len(changed),changed_ROM_wall_selector_bytes=len(patches),changed_logical_wall_selectors=int(np.count_nonzero(Q!=C)),all_floor_ceiling_selectors_exact=True,all_runtime_code_unchanged=True)
rep={n:{k:dict(tiles=int(v[0]),RGB_MSE=v[1]/max(1,v[0]),gradient_MSE=v[2]/max(1,v[0]),source_edge=v[3]/max(1,v[0]),native_edge=v[4]/max(1,v[0]),luma_corr=v[5]/max(1,v[0]))for k,v in q.items()}for n,q in overall.items()};result=dict(texture_medoid_weight=a.texture_medoid,edge_weight=a.edge_weight,edge_min=a.edge_min,structure_gradient=a.structure_gradient,heldout=rep,per_row=reports,ROMs={n:build(n,z)for n,z in outputs.items()},note='Actual source-only whole-cell heldout true 8x144 projection; native hardware has only shared 2bpp pattern/palette per tile. Fixed native map geometry and native phase/material profile identities. Source per-profile free texel diagnostic not runtime; A/B/C dictionary candidates keep existing MMC5 cartridge.')
(O/'fit-wall.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='per_row'},indent=2),flush=True)
