"""Decode actual native ROM transposed view selectors and CHR tiles.
Predict real PPU RGB using independently learned palette codes from
training callbacks, compare held-out native pixels. One fixed callback
offset, no arbitrary alignment or emulator memory writes."""
import argparse,csv,json,collections,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('captures');p.add_argument('build');p.add_argument('--stride',type=int,default=4);a=p.parse_args()
B=Path(a.captures);R=Path(a.rom).read_bytes();S=16+1048576
pat=np.zeros((62,240,8,8),np.uint8)
for bank in range(62):
 for tile in range(240):
  z=R[S+bank*4096+16*tile:S+bank*4096+16*(tile+1)]
  for y in range(8):
   for x in range(8):pat[bank,tile,y,x]=((z[y]>>(7-x))&1)|(((z[y+8]>>(7-x))&1)<<1)
M=json.load(open(Path(a.build)/'blocks.json'));N=M['state_count'];attrs=np.zeros((N,576),np.uint8)
for item in M['all_blocks']:
 bank=item['bank'];z=np.frombuffer(R[16+bank*8192:16+(bank+1)*8192],np.uint8);v=z[:N].astype(int)
 db=item['dict_bank'];do=item['dict_offset'];q=np.frombuffer(R[16+db*8192+do:16+db*8192+do+item['dict_bytes']],np.uint8)
 for j,t in enumerate(item['tiles']):attrs[:,t]=q[j*256+v]
out={}
def expect(r):
 i=int(r[0x92])+256*int(r[0x93]);q=attrs[i]
 assert np.array_equal(r[0x300:0x540],q)
 z=pat[q&63,np.arange(576)%240]+4*(q>>6)[:,None,None]
 full=z.reshape(18,32,8,8).transpose(0,2,1,3).reshape(144,256)
 shift=int(r[0x94]);shift=shift if shift<128 else shift-256
 assert -15<=shift<=15
 out=np.zeros((144,256),np.uint8);out[:,16:240]=full[:,16+shift:240+shift]
 return out
for suffix,core in [('','nestopia'),('-fce','fceumm')]:
 frames=[];border_pixels=border_wrong=lower_pixels=lower_wrong=0
 for route in ('portal','far-turn','corridor-diagonal','legacy-turn','legacy-offaxis'):
  T=list(csv.DictReader(open(B/(route+suffix+'.csv'))));m=np.memmap(B/(route+suffix+'-ram.bin'),np.uint8,mode='r').reshape(-1,2048)
  im=np.memmap(B/(route+suffix+'.rgb'),np.uint8,mode='r').reshape(-1,240,256,3)
  for i in range(12,len(T)-3,a.stride):
   if T[i]['mode']!='1':continue
   v=im[i,24:168];rgb=v[:,:,0].astype(np.uint32)<<16|v[:,:,1].astype(np.uint32)<<8|v[:,:,2].astype(np.uint32)
   mask=np.zeros((144,256),bool);mask[:,16:240]=True;mask[72:80,124:132]=False
   base=np.array([0,0,0]if not suffix else [16,16,16],np.uint8)
   border_pixels+=144*32;border_wrong+=int(np.any(v[:,:16]!=base,2).sum()+np.any(v[:,240:]!=base,2).sum())
   b=im[i,168:177];lower_pixels+=b.shape[0]*b.shape[1];lower_wrong+=int(np.any(b!=base,2).sum())
   frames.append((route,i,rgb[mask],tuple(expect(m[i+k])[mask]for k in (-1,0,1))))
 res=[]
 for k,lag in enumerate((-1,0,1)):
  hist=[collections.Counter()for _ in range(16)]
  for ix,(route,i,rgb,u) in enumerate(frames):
   if ix%4==0:
    q=u[k]
    for j in range(16):
     c,n=np.unique(rgb[q==j],return_counts=True);hist[j].update({int(a):int(b)for a,b in zip(c,n)})
  lut=np.array([d.most_common(1)[0][0]if d else 0xffffffff for d in hist],np.uint32)
  match=total=0;worst=[]
  for ix,(route,i,rgb,u)in enumerate(frames):
   if ix%4==0:continue
   same=int(np.sum(lut[u[k]]==rgb));match+=same;total+=len(rgb);worst.append((same/len(rgb),route,i))
  res.append(dict(offset=lag,matching_pixels=match,compared_pixels=total,accuracy=match/total,actual_palette_RGB=[f'{v:06x}'for v in lut],worst=sorted(worst)[:3]))
 out[core]=dict(raster=res,border_pixels=border_pixels,border_wrong=border_wrong,marker_band_pixels=lower_pixels,marker_band_wrong=lower_wrong)
 assert res[0]['accuracy']==1.0,(core,res)
 assert border_wrong==0 and lower_wrong==0,(core,border_wrong,lower_wrong)
print(json.dumps(dict(rom_sha256=hashlib.sha256(R).hexdigest(),pixels_per_view=144*256-64,core=out,note='Actual stock MM5 extended attributes/CHR raster exactly predicted from native shared state ID, ordinary 6502 selector buffer and PRG dictionary bytes. Actual source key pixels shifted by signed live native PPUSCROLL; compare safe 224-wide viewport, exclude crosshair, independently audit both real opaque borders and lower marker band. Wrong offsets are controls. Native captured colors learned on disjoint quarter of frames; no external source texture data.'),indent=2))
