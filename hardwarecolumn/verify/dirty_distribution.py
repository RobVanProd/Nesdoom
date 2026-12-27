"""Hardware-first exact tile/column dirty and uniform-scroll bounds.
Use actual completed native raster selectors, not input guesses, from
previous qualified/experimental builds. Count exact reuse only.
"""
import argparse,csv,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('proof');p.add_argument('rom');p.add_argument('parentbuild');p.add_argument('out');a=p.parse_args();Q=Path(a.proof);R=Path(a.rom).read_bytes();GC=np.load(Path(a.parentbuild)/'columns.npy');cat=np.load(Path(a.parentbuild)/'categories.npy');report={}
def selector(r,parent):
 if parent:
  ids=r[0x540:0x560].astype(np.uint16)+256*r[0x580:0x5a0].astype(np.uint16);s=GC[ids].T.copy()
 else:
  s=np.zeros((18,32),np.uint8)
  for c in range(32):
   if r[0x5c0+c]:
    b=int(r[0x540+c])&127;k=int(r[0x580+c]);s[:15,c]=[R[16+b*8192+r*256+k]for r in range(15)]
   else:
    for rr in range(15):s[rr,c]=r[(0x700+rr*32 if rr<8 else 0x300+(rr-8)*32)+c]
 s[15:]=r[0x4a0:0x500].reshape(3,32);return s
def hist(v):
 q=np.asarray(v);return dict(count=len(q),median=float(np.median(q)),p95=float(np.quantile(q,.95)),maximum=int(q.max()),mean=float(q.mean()))if len(q)else dict(count=0)
for name in ('pilot','fce'):
 for parent in (False,True):
  q=f'matched-{name}-control'if parent else f'long-{name}';z=list(csv.DictReader(open(Q/f'{q}.csv')));ram=np.fromfile(Q/f'{q}-ram.bin',np.uint8).reshape(-1,2048);last=-1;prev=None;pr=None;m=collections.defaultdict(lambda:collections.defaultdict(list));
  for i,v in enumerate(z):
   if v['mode']!='1'or v['sim']!=v['pub']or v['pub']==last:continue
   last=v['pub'];pose=tuple(int(v[k])for k in ('x','y','yaw','doors'));s=selector(ram[i],parent)
   if prev is not None and pose!=pr:
    stage='door'if pose[3]!=pr[3]else 'translation'if pose[:2]!=pr[:2]else 'turn';same=s==prev;u=same[:15];n=int(np.any(~u,axis=0).sum());tiles=int((~u).sum());b=int((~same[15:]).sum());best=tiles;shift=0
    # Entire-screen integer scroll can only recycle overlapping columns;
    # vacated columns need new tiles. No free unseen nametable data.
    for delta in range(-3,4):
     if not delta:continue
     if delta>0:k=int((s[:15,delta:]!=prev[:15,:-delta]).sum())+15*delta
     else:k=int((s[:15,:delta]!=prev[:15,-delta:]).sum())+15*(-delta)
     if k<best:best=k;shift=delta
    for key in ('all',stage):
     d=m[key];d['dirty_upper_columns'].append(n);d['dirty_upper_tiles'].append(tiles);d['dirty_bottom_tiles'].append(b);d['optimistic_best_whole_tile_scroll_dirty_upper_tiles'].append(best);d['optimal_scroll_nonzero'].append(int(shift!=0));d['static_upper_exact_columns_saved'].append(32-n)
   prev=s;pr=pose
  report[name+('_G'if parent else '_V35')]={k:{n:hist(v)for n,v in d.items()}for k,d in m.items()}
Path(a.out).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
