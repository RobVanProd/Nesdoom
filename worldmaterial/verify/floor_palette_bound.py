"""Diagnostic only: on existing independent controller source poses,
measure remaining physically matched floor RGB error and best possible
2bpp texel with the same actual palette, source floor geometry and
live world-space selector preserved. Actual palette/CHR reconstruction
was proved byte/pixel exact separately. This does not fit ROM art."""
import sys,csv,json
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from fast_source import FastWad
W=FastWad('doom-box.zip');B=Path('worldmaterial-build');P=Path('worldmaterial-final/panel');Q=Path('worldmaterial-final/quick');D=np.load(B/'appearance-training.npz');C=D['columns'];A=np.array(json.load(open(B/'exram-row-tiles.json')))&255;K=A[np.arange(18)[None,:],C&63];CAT=np.where((K>=208)&(K<216),2,np.where((K>=216)&(K<224),1,3));raw=Path('worldmaterial-final/candidate.nes').read_bytes()[16+1048576:]
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];pal=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in h]for h in (P0,P1)],np.float32).reshape(2,4,4,3)
PAT=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  z=raw[b*4096+(160+r)*16:b*4096+(161+r)*16];PAT[r,b]=[[(z[y]>>(7-x)&1)|((z[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:q[lo:hi,xx:min(256,xx+8)]=False
 return q
out={}
for name in ('tour','zig','stress','computer','near-blue','near-wall','pool','slow-south-closed','slow-offset-open'):
 p=P if (P/(name+'.csv')).exists()else Q
 t=list(csv.DictReader(open(p/(name+'.csv'))));m=np.fromfile(p/(name+'-ram.bin'),np.uint8).reshape(-1,2048);s=np.zeros((2,2,3),np.float64)
 for i in range(131,len(t)-1,53):
  r=t[i]
  if r['mode']!='1':continue
  src,k,_=W.view_fast(int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']),256,144);v=m[i]
  ids=v[0x540:0x560].astype(np.uint16)+256*v[0x580:0x5a0].astype(np.uint16);z=C[ids].T.copy();z[15:]=v[0x4a0:0x500].reshape(3,32)
  cat=np.repeat(np.repeat(CAT[ids].T,8,axis=0),8,axis=1);occ=(cat==1)&(k==1)&mask(v)
  e=PAT[np.arange(18)[:,None],z&63].transpose(0,2,1,3).reshape(144,256);pidx=np.repeat(np.repeat(z>>6,8,axis=0),8,axis=1)
  for part in (0,1):
   g=occ.copy();g[120:]&=bool(part);g[:120]&=not bool(part)
   if not g.any():continue
   target=src[g].astype(np.float32);pp=pidx[g];ii=e[g];n=len(target)
   for j in range(2):
    choices=pal[j,pp];actual=np.mean((choices[np.arange(n),ii]-target)**2,1);ideal=np.mean((choices-target[:,None])**2,2).min(1)
    s[j,part]+=[n,float(actual.sum()),float(ideal.sum())]
 out[name]=s.tolist();print(name,s.tolist(),flush=True)
S=np.sum(np.array(list(out.values())),axis=0);r={c:{k:dict(pixels=int(n),actual_MSE=b/max(n,1),ideal_same_palette_MSE=v/max(n,1),upper_bound_reduction=1-v/max(b,1))for k,(n,b,v)in zip(('static_upper','bottom_live_phase','combined'),np.concatenate([s,s.sum(0)[None]],0))}for c,s in zip(('nestopia','fceumm'),S)}
Path('worldmaterial-final/floor-bound.json').write_text(json.dumps(dict(aggregate=r,per_route=out,note='Diagnostic bound only. Same palette identity, true floor category, actual live dynamic bottom selector, verified native raster lookup. Unconstrained individual 2bpp pixel cannot all fit fixed CHR; no candidate art generated.'),indent=2));print(r,flush=True)
