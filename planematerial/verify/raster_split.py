"""Independent decode of physically non-contiguous native MMC5 art
banks and actual published RGB for expanded geometry/material IDs.
Every original and new profile's PRG selectors decoded from ROM;
read-only real core raster, no host-rendered output substitute."""
import argparse,json,csv,collections,subprocess
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('build');p.add_argument('out');p.add_argument('--routes',nargs='+',default=['tour','zig','near-wall']);p.add_argument('--split',default='planematerial-final/split');p.add_argument('--captures',default='planematerial-final/quick');a=p.parse_args()
rom=Path(a.rom).read_bytes();B=Path(a.build);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);Z=json.load(open(B/'world-material-packing.json'));C=np.load(Path(a.split)/'columns.npy');N=len(C);banks=Z['actual_art_physical_banks'];bot=Z['bottom_base'];parent=np.load(B/'geometry-parent.npy');M0=np.fromfile('nearphase-local-build/free-art1.bin',np.uint8);assert rom[:4]==b'NES\x1a'
cols=np.empty((N,18),np.uint8);meta=np.empty(N,np.uint8)
for i in range(N):
 base=16+banks[i//512]*8192+((i//256)&1)*4096+(i&255)
 for r in range(15):cols[i,r]=rom[base+r*256]
 k=rom[16+4*8192+i]
 for r in range(3):cols[i,15+r]=rom[16+4*8192+bot+r*256+k]
 meta[i]=rom[16+5*8192+i]
assert np.array_equal(cols,C),np.argwhere(cols!=C)[:10];assert np.array_equal(meta,M0[parent])
pat=np.zeros((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  ix=16+1048576+b*4096+(160+r)*16;v=rom[ix:ix+16]
  for yy in range(8):
   for xx in range(8):pat[r,b,yy,xx]=((v[yy]>>(7-xx)&1)|((v[yy+8]>>(7-xx)&1)<<1))
def mask(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  l=max(0,yy+1-24);h=min(144,yy+9-24)
  if l<h:q[l:h,xx:min(256,xx+8)]=False
 return q
out={}
for core,suff,tool in [('nestopia','','tools/headless-fullram'),('fceumm','-fce','tools/fce-headless-fullram')]:
 hist=[collections.Counter()for _ in range(16)];held=[];train=0;variant=collections.Counter()
 for rt in a.routes:
  P=Path('worldmaterial-final/inputs')/(rt+'.pad');C0=Path(a.captures);T=list(csv.DictReader(open(C0/(rt+suff+'.csv'))));R=np.fromfile(C0/(rt+suff+'-ram.bin'),np.uint8).reshape(-1,2048)
  want=set(i for i in range(130,len(T)-1,17)if T[i]['mode']=='1')
  q=subprocess.Popen([tool,a.rom,str(P),str(O/f'{core}-{rt}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
  for i in range(len(T)):
   data=q.stdout.read(240*256*3);assert len(data)==240*256*3
   k=i-1
   if k not in want:continue
   m=R[k];ids=m[0x540:0x560].astype(np.uint16)+256*m[0x580:0x5a0].astype(np.uint16)
   assert ids.max()<N;z=cols[ids].T.copy()
   z[15:]=m[0x4a0:0x500].reshape(3,32)
   e=pat[np.arange(18)[:,None],z&63]+4*(z>>6)[:,:,None,None];e=e.transpose(0,2,1,3).reshape(144,256)
   mm=mask(m);pix=np.frombuffer(data,np.uint8).reshape(240,256,3)[24:168];v=(pix[:,:,0].astype(np.uint32)<<16)|(pix[:,:,1].astype(np.uint32)<<8)|pix[:,:,2]
   gg=np.repeat(ids>=6168,8);extra=np.repeat(ids>=6656,8);variant['variant_columns']+=int((ids>=6168).sum());variant['new_bank_columns']+=int((ids>=6656).sum())
   e=e[mm];v=v[mm];g=np.broadcast_to(gg,(144,256))[mm];h=np.broadcast_to(extra,(144,256))[mm]
   if len(held)%3==0 and train<=len(held)//3:
    for x in range(16):
     k0,n=np.unique(v[e==x],return_counts=True);hist[x].update(dict(zip(map(int,k0),map(int,n))))
    train+=1
   else:held.append((e,v,g,h,rt,k))
  assert q.wait()==0
 lut=np.array([c.most_common(1)[0][0]if c else 0xffffffff for c in hist],np.uint32);n=bad=extraN=extraBad=varN=varBad=0;worst=[]
 for e,v,g,h,rt,i in held:
  z=lut[e]!=v;n+=len(e);bad+=int(z.sum());extraN+=int(h.sum());extraBad+=int((z&h).sum());varN+=int(g.sum());varBad+=int((z&g).sum())
  if z.any():worst.append((int(z.sum()),rt,i))
 out[core]=dict(train_frames=train,test_frames=len(held),pixels=n,mismatches=bad,exact_fraction=1-bad/max(1,n),variant_pixels=varN,variant_mismatches=varBad,extra_physical_art_bank_pixels=extraN,extra_bank_mismatches=extraBad,actual_variant_columns=variant['variant_columns'],actual_extra_bank_columns=variant['new_bank_columns'],worst=sorted(worst,reverse=True)[:10],palette_RGB=[f'{x:06x}'for x in lut])
 print(core,out[core],flush=True)
(O/'raster-factor.json').write_text(json.dumps(dict(profile_PRG_bytes_exact=N*18,all_plane_meta_exact=True,per_core=out),indent=2))
assert all(q['mismatches']==0 for q in out.values()),out
