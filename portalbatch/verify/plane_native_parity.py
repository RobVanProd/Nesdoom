"""Whole bounded native panel: exact selected wall tiles unchanged,
common V31G floor/ceiling tile values preserved by factored overlay.
Compare actual completed same simulated states, never wall-clock alignment.
"""
import argparse,json,csv,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('fast');p.add_argument('overlay');p.add_argument('fastrom');p.add_argument('overlayrom');p.add_argument('parentbuild');p.add_argument('out');a=p.parse_args();F=Path(a.fast);O=Path(a.overlay);rom=[Path(a.fastrom).read_bytes(),Path(a.overlayrom).read_bytes()];C=np.load(Path(a.parentbuild)/'columns.npy');cat=np.load(Path(a.parentbuild)/'categories.npy');rows=np.arange(18)[:,None];report={}
def completed(path,name):
 z=list(csv.DictReader(open(path/f'long-{name}.csv')));d={};last=-1
 for i,v in enumerate(z):
  if v['mode']=='1' and v['sim']==v['pub'] and v['pub']!=last:d[int(v['sim'])]=i
  last=v['pub']
 return z,d,np.fromfile(path/f'long-{name}-ram.bin',np.uint8).reshape(-1,2048)
def candidate(r,rom):
 z=np.zeros((18,32),np.uint8)
 for c in range(32):
  if r[0x5c0+c]:
   b=int(r[0x540+c])&127;v=int(r[0x580+c]);z[:15,c]=[rom[16+b*8192+rr*256+v]for rr in range(15)]
  else:
   for rr in range(15):z[rr,c]=r[(0x700+rr*32 if rr<8 else 0x300+(rr-8)*32)+c]
 z[15:]=r[0x4a0:0x500].reshape(3,32);return z
def original(r):
 ids=r[0x540:0x560].astype(np.uint16)+256*r[0x580:0x5a0].astype(np.uint16);z=C[ids].T.copy();z[15:]=r[0x4a0:0x500].reshape(3,32);return z
for name in ('pilot','fce'):
 f,fd,fr=completed(F,name);o,od,orr=completed(O,name);g=list(csv.DictReader(open(O/f'matched-{name}-control.csv')));gr=np.fromfile(O/f'matched-{name}-control-ram.bin',np.uint8).reshape(-1,2048);gd={};last=-1
 for i,v in enumerate(g):
  if v['mode']=='1'and v['pub']==v['sim']and v['pub']!=last:gd[int(v['sim'])]=i
  last=v['pub']
 count=collections.Counter();bad=[]
 for tick in sorted(fd.keys()&od.keys()&gd.keys()):
  i,j,k=fd[tick],od[tick],gd[tick];assert all(f[i][n]==o[j][n]==g[k][n]for n in ('x','y','yaw','doors','hp','ammo','shots','frags','mode'))
  x=candidate(fr[i],rom[0]);y=candidate(orr[j],rom[1]);z=original(gr[k]);xc=cat[rows,x&63];yc=cat[rows,y&63];zc=cat[rows,z&63];count['actual_matched_views']+=1;count['total_tile_selectors']+=x.size;count['candidate_category_changes']+=int((xc!=yc).sum());mask=xc==3;count['physical_wall_tiles']+=int(mask.sum());count['wall_tiles_changed']+=int(((x!=y)&mask).sum())
  for catid,tag in [(1,'floor'),(2,'ceiling')]:
   m=(xc==catid)&(zc==catid);count['shared_'+tag+'_tiles']+=int(m.sum());count['fast_'+tag+'_differences']+=int(((x!=z)&m).sum());count['overlay_'+tag+'_differences']+=int(((y!=z)&m).sum());count['overlay_'+tag+'_nonshared_changed']+=int(((x!=y)&(xc==catid)&~m).sum())
   if ((y!=z)&m).any() and len(bad)<4:bad.append([int(tick),tag,np.argwhere((y!=z)&m).tolist()])
 report[name]=dict(count,examples=bad)
Path(a.out).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
