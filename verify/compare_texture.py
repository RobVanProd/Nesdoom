"""Match actual hardware-core ray strip IDs to source linedef reference.
Read-only emulator RAM dump, actual ROM tile bytes, source WAD geometry;
does not infer a score from color similarity or compare host frame timings.
"""
import argparse,csv,json,collections
from pathlib import Path
import numpy as np
from source_view import Wad
A=[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]
parser=argparse.ArgumentParser()
parser.add_argument('wad');parser.add_argument('layout')
parser.add_argument('rom4');parser.add_argument('trace4');parser.add_argument('dump4')
parser.add_argument('rom5');parser.add_argument('trace5');parser.add_argument('dump5')
parser.add_argument('--stride',type=int,default=29);parser.add_argument('--candidate-base',type=int,required=True)
a=parser.parse_args();g=json.load(open(a.layout));w=Wad(a.wad)
rs=[list(csv.DictReader(open(p))) for p in (a.trace4,a.trace5)]
roms=[Path(p).read_bytes() for p in (a.rom4,a.rom5)]
dumps=[np.fromfile(p,dtype=np.uint8).reshape(-1,144) for p in (a.dump4,a.dump5)]
K=['mode','x','y','yaw','doors']
def pose(r):return tuple(r[k] for k in K)
def valid(r):return r['mode']=='1' and r['busy']=='0' and r['pub']==r['sim']
ix=collections.defaultdict(list)
for i,r in enumerate(rs[1]):
 if valid(r):ix[pose(r)].append(i)
chosen=[]
for i in sorted(set(range(121,len(rs[0]),a.stride))|{121,800,1100,1400,1874,2200,2700,3100,3500,3830,3990}):
 r=rs[0][i]
 if not valid(r) or not ix[pose(r)]:continue
 j=min(ix[pose(r)],key=lambda j:abs(j-i));chosen.append((i,j))
def tile(rom,app,r,base):
 page=app>>8;k=app&255
 assert page<8,(app,page)
 return rom[16+(base+page//2)*8192+(page%2)*4096+r*256+k]
def decode(z,i):
 d=dumps[z][i];m=np.zeros((16,32),np.uint8);pal=np.zeros_like(m);tiles=np.zeros_like(m)
 for x in range(32):
  app=int(d[x])+256*int(d[32+x])
  for r in range(16):
   k=tile(roms[z],app,r,120 if z==0 else a.candidate_base);tiles[r,x]=k
   if z==0:c=2 if 128<=k<136 else 1 if 136<=k<144 else 3
   else:c=2 if 208<=k<216 else 1 if 216<=k<224 else 3
   y=r+5;attr=int(d[96+8*(y//4-1)+x//4])
   y=r+5;shift=4*((y%4)//2)+2*((x%4)//2)
   m[r,x]=c;pal[r,x]=(attr>>shift)&3
 return m,pal,tiles
patterns=[set(),set()];nearPatterns=[set(),set()]
metrics=[collections.Counter(),collections.Counter()];details=[]
for i,j in chosen:
 r=rs[0][i];x=g['origin'][0]+int(r['x'])/256*g['cell'];y=g['origin'][1]-int(r['y'])/256*g['cell'];yaw=int(r['yaw']);doors=int(r['doors'])
 im,mask,depth=w.view(x,y,yaw,doors,width=32,height=128,angles=A)
 ref=mask[4::8,:];rgb=im[4::8,:,:].astype(int);blue=(ref==1)&(rgb[:,:,2]>np.maximum(rgb[:,:,0],rgb[:,:,1])*1.5)&(rgb[:,:,2]>20)
 detail={'frame_v4':i,'frame_v5':j,'reference_blue_floor':int(np.sum(blue))}
 for z,k in enumerate((i,j)):
  m,p,t=decode(z,k);c=metrics[z];bp=(m==1)&(p==2)
  base=16+4*8192 if z==0 else 16+1048576+8192
  atlas=[roms[z][base+16*i:base+16*(i+1)] for i in range(256)]
  for r in range(16):
   for x in range(32):
    if m[r,x]!=3:continue
    pats=atlas[int(t[r,x])];patterns[z].add(pats)
    if np.sum(m[:,x]==3)>=10:nearPatterns[z].add(pats)
    if x+1<32 and m[r,x+1]==3:
     c['adjacent_wall_pairs']+=1;c['repeated_wall_pairs']+=int(pats==atlas[int(t[r,x+1])])
     if np.sum(m[:,x]==3)>=10 and np.sum(m[:,x+1]==3)>=10:
      c['adjacent_near_wall_pairs']+=1;c['repeated_near_wall_pairs']+=int(pats==atlas[int(t[r,x+1])])
    if z==1 and 112<=t[r,x]<208:c['near_texture_tile_samples']+=1
  c['samples']+=m.size;c['correct_category']+=int(np.sum(m==ref))
  c['true_wall']+=int(np.sum((m==3)&(ref==3)));c['false_wall']+=int(np.sum((m==3)&(ref!=3)));c['missed_wall']+=int(np.sum((m!=3)&(ref==3)))
  c['true_blue_floor']+=int(np.sum(bp&blue));c['false_blue_floor']+=int(np.sum(bp&~blue));c['missed_blue_floor']+=int(np.sum(~bp&blue))
  detail[f'v{z+4}_correct']=int(np.sum(m==ref));detail[f'v{z+4}_blue_true']=int(np.sum(bp&blue))
 details.append(detail)
for z in range(2):metrics[z]['distinct_visible_wall_patterns']=len(patterns[z]);metrics[z]['distinct_visible_near_wall_patterns']=len(nearPatterns[z])
result={'matched_poses':len(chosen),'method':'Exact source-space origin, 32 live angular samples, center of 8px tile rows. Reference category wall/floor/ceiling from source-linedef ray portal clipping. Actual strip IDs from read-only core RAM, actual tile bytes from mapper5 ROM, actual attribute palettes from core RAM. Excludes sprites/HUD. Conservative grid, finite reach and quantization mean exact equality is not expected. Wall reference treats source impassables as blocks.','v6':dict(metrics[0]),'candidate':dict(metrics[1]),'details':details}
print(json.dumps(result,indent=2))
