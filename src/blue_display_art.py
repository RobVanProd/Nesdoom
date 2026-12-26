"""Bounded source-conditioned display lift. Original COMPTILE screen
pixels are deep blue and raw RGB nearest-palette fitting crushes them to
black. Preserve their actual source blue occupancy and local texture
structure in the native NES blue palette. No geometry, selector, CPU or
floor/HUD/sprite changes; only existing blue-wall 8x8 prototype bytes.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('art');p.add_argument('samples');p.add_argument('output');p.add_argument('report');a=p.parse_args()
R=Path(a.input).read_bytes();Z=bytearray(R);S=16+1048576
D=np.load(Path(a.art)/'appearance-training.npz');C=D['columns'];q=np.load(a.samples);cat=q['category'];tr,te,tm,em,freq=[q[k]for k in ['training','heldout','train_mask','held_mask','occurrences']]
def blue(p):
 z=p.astype(np.int16);return (z[...,2]>np.maximum(z[...,0],z[...,1])+6)&(z[...,2]>=12)
def unpack(row,bank):
 o=S+bank*4096+(160+row)*16;b=R[o:o+16]
 return np.array([[((b[y]>>(7-x))&1)|(((b[y+8]>>(7-x))&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def pack(t):
 return bytes(sum(((int(t[y,x])>>b)&1)<<(7-x)for x in range(8))for b in (0,1)for y in range(8))
report=[];held_stats=np.zeros((2,5),np.int64);stats0=np.zeros((2,5),np.int64)
for row in range(15):
 for bank in range(62):
  ids=np.flatnonzero((C[:,row]&63)==bank)
  if not len(ids):continue
  if not np.all(cat[ids,row]==3)or not np.all((C[ids,row]>>6)==2):continue
  i,j=np.where(tm[ids,:,row].astype(bool));ss=ids[i];X=tr[ss,j,row]
  if len(X)<8:continue
  mask=blue(X);count=np.bincount(ss,minlength=len(C))[ss]
  f=np.sqrt(np.maximum(1,freq[ss]))/np.maximum(1,count);prob=np.average(mask,axis=0,weights=f);target=float(prob.mean())
  # Only intrinsically blue original source texture material, not
  # dark-gray casing or arbitrary pixels: require >35% blue content.
  if target<.35:continue
  old=unpack(row,bank)
  # The actual original local screen mask of a source patch nearest
  # the regional consensus, preserving visible source details.
  g=mask.mean((1,2));eligible=np.flatnonzero(np.abs(g-target)<=.12)
  if not len(eligible):eligible=np.argsort(np.abs(g-target))[:min(10,len(g))]
  err=np.mean((mask[eligible]-prob)**2,axis=(1,2))+2*(g[eligible]-target)**2
  j0=int(eligible[np.argmin(err)]);M=mask[j0];B=X[j0,:,:,2]
  if not M.any():continue
  # Original blue screen luminance order, rendered with the darkest
  # available real blue where the source is blue. Brighter source
  # feature pixels receive the next level, preserving local contrast.
  cuts=np.quantile(B[M],[.72,.95]);candidate=(M*(1+(B>cuts[0])+(B>cuts[1]))).astype(np.uint8)
  if np.array_equal(old,candidate):continue
  off=S+bank*4096+(160+row)*16;Z[off:off+16]=pack(candidate)
  def metric(raw,proto):
   a=blue(raw);b=(proto!=0)[None]
   return np.asarray([int(np.count_nonzero(a&b)),int(np.count_nonzero(~a&b)),int(np.count_nonzero(a&~b)),int(np.count_nonzero(~a&~b)),a.size],np.int64)
  for k,p0 in enumerate((old,candidate)):stats0[k]+=metric(X,p0)
  u,v=np.where(em[ids,:,row].astype(bool));Y=te[ids[u],v,row]
  if len(Y):
   for k,p0 in enumerate((old,candidate)):held_stats[k]+=metric(Y,p0)
  report.append({'row':row,'bank':bank,'training_patches':len(X),'heldout_patches':len(Y),'source_training_blue_fraction':target,'old_visible_blue_fraction':float((old!=0).mean()),'candidate_visible_blue_fraction':float((candidate!=0).mean())})
Path(a.output).write_bytes(Z)
def metrics(M):
 d=[]
 for tp,fp,fn,tn,N in M:
  d.append({'true_blue_pixels':int(tp),'false_blue_pixels':int(fp),'missed_blue_pixels':int(fn),'true_nondisplay_pixels':int(tn),'pixels':int(N),'blue_recall':float(tp)/max(1,tp+fn),'nonblue_specificity':float(tn)/max(1,tn+fp),'balanced_accuracy':.5*(float(tp)/max(1,tp+fn)+float(tn)/max(1,tn+fp))})
 return d
out={'baseline_sha256':hashlib.sha256(R).hexdigest(),'candidate_sha256':hashlib.sha256(Z).hexdigest(),'changed_patterns':len(report),'changed_bytes':sum(a!=b for a,b in zip(R,Z)),'prg_identical':R[:S]==Z[:S],'train':metrics(stats0),'heldout':metrics(held_stats),'patterns':report,'note':'Source blue occupancy display lift. Existing actual blue-family wall banks only, exact source blue mask medoid, no changes to gray/green/warm/floor/HUD/sprite/geometry/CPU. Dark blue is intentionally lifted to native NES palette, not raw RGB matching.'}
Path(a.report).write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items()if k!='patterns'},indent=2))
