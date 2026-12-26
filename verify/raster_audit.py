"""Read actual authentic-core RGB output + read-only ray state and verify static
scene pixels against selected ROM CHR patterns and ExRAM palette. No emulator
memory writes. Skip sprites and two live world-floor rows. Align the observed
render callback against the adjacent published state, not arbitrary pose.
"""
import argparse,subprocess,collections,csv,json,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('core_frontend');p.add_argument('rom');p.add_argument('pad');p.add_argument('trace');p.add_argument('raydump');p.add_argument('--base',type=int,required=True);p.add_argument('--outer',type=int);p.add_argument('--bottom-base',type=int);p.add_argument('--height',type=int,choices=(16,18),default=16);p.add_argument('--pickup-ram');p.add_argument('--stride',type=int,default=5)
a=p.parse_args();r=Path(a.rom).read_bytes();trace=list(csv.DictReader(open(a.trace)));d=np.fromfile(a.raydump,np.uint8).reshape(-1,144);H=a.height;Y=40 if H==16 else 24
# Generate expected actual CHR pattern pixel index, no reference art.
pat=np.zeros((H,64,8,8),np.uint8)
for row in range(H):
 for bank in range(64):
  off=16+1048576+bank*4096+(160+row)*16;b=r[off:off+16]
  for y in range(8):
   for x in range(8):pat[row,bank,y,x]=((b[y]>>(7-x))&1)|(((b[y+8]>>(7-x))&1)<<1)
cols=np.zeros((8192,H),np.uint8)
for k in range(8192):
 page,off=divmod(k,256)
 for row in range(H):
  if a.bottom_base is not None and row>=15:
   ix=16+a.outer*8192+k
   if k>=a.bottom_base:continue
   px=16+a.outer*8192+a.bottom_base+(row-15)*256+r[ix]
  else:px=16+(a.base+page//2)*8192+(page%2)*4096+row*256+off if row<16 else 16+a.outer*8192+page*512+(row-16)*256+off
  if px<len(r):cols[k,row]=r[px]
def expected(i):
 ids=d[i,:32].astype(int)+256*d[i,32:64].astype(int)
 z=cols[ids].T
 return pat[np.arange(H)[:,None],z&63]+4*(z>>6)[:,:,None,None]
# Exclude all potential actor/crosshair pixels, including muzzle. The last
# two floor rows are sampled in 6502 world coordinates after strip selection.
mask=np.ones((H,32,8,8),bool)
mask[-2:]=False
for row in range(H):
 if Y+row*8+7>=88:mask[row,11:21]=False
# Avoid actor-visible callbacks completely (their sprites can overlap elsewhere).
want=[i for i in range(130,len(trace)-2,a.stride) if all(trace[j]['mode']=='1' and trace[j]['visible']=='0' for j in (i-1,i,i+1))]
if a.pickup_ram:
 m=np.fromfile(a.pickup_ram,np.uint8).reshape(-1,2048)
 visible=(m[:,0x200+240]!=255)
 want=[i for i in want if not visible[i-1:i+2].any()]
captures={};wanted=set(want)
cmd=[a.core_frontend,a.rom,a.pad,'/tmp/exram-raster-audit-'+str(H)+'.csv','-']
pr=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
for i in range(len(trace)):
 b=pr.stdout.read(256*240*3)
 if len(b)!=256*240*3:raise RuntimeError(('short core output',i))
 if i in wanted:
  pix=np.frombuffer(b,np.uint8).reshape(240,256,3)[Y:Y+H*8]
  rgb=pix[:,:,0].astype(np.uint32)<<16|pix[:,:,1].astype(np.uint32)<<8|pix[:,:,2].astype(np.uint32)
  captures[i]=rgb.reshape(H,8,32,8).transpose(0,2,1,3)[mask]
pr.wait()
assert pr.returncode==0
results=[]
for shift in (-1,0,1):
 hist=[collections.Counter() for _ in range(16)]
 train=want[::4];test=[i for i in want if i not in set(train)]
 for i in train:
  e=expected(i+shift)[mask];pix=captures[i]
  for k in range(16):
   vals,n=np.unique(pix[e==k],return_counts=True);hist[k].update({int(v):int(c) for v,c in zip(vals,n)})
 lut=np.array([c.most_common(1)[0][0] if c else 0xffffffff for c in hist],np.uint32)
 counts=[];rows=[]
 for i in test:
  e=expected(i+shift)[mask];actual=captures[i];matched=(lut[e]==actual)
  counts.append((int(matched.sum()),len(matched),i))
 total=sum(q[1] for q in counts);ok=sum(q[0] for q in counts)
 results.append({'callback_offset':shift,'training_frames':len(train),'test_frames':len(counts),'tested_background_pixels':total,'matching_pixels':ok,'fraction':ok/total,'worst_frames':sorted(counts,key=lambda q:q[0]/q[1])[:10],'palette_RGB': [f'{x:06x}' for x in map(int,lut)]})
print(json.dumps({'note':'Raster audit matches immutable source-selected CHR pattern bytes to actual independent core RGB, trained on every fourth sampled capture and evaluated on held-out frames. Scene mask excludes live floor rows and all gun/crosshair pixels, and skips visible enemies and, when supplied, visible pickup sprites. Only adjacent callback offsets considered. Palette map derived from core colors, not source imagery.','height':H*8,'results':results},indent=2))
