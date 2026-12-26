"""Compare actual V7/extension ROM strip IDs and source geometry at matched poses.
Tile categories decoded from generated CHR row dictionary; actual bytes are
read from captured core RAM and each ROM, not a host-only simulation.
"""
import argparse,csv,json,collections
from pathlib import Path
import numpy as np
from source_view import Wad
A=[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout')
p.add_argument('baseline_rom');p.add_argument('baseline_trace');p.add_argument('baseline_rays')
p.add_argument('ext_rom');p.add_argument('ext_trace');p.add_argument('ext_rays');p.add_argument('row_tiles');p.add_argument('--base',type=int,required=True);p.add_argument('--baseline-base',type=int,default=115);p.add_argument('--outer',type=int);p.add_argument('--bottom-base',type=int);p.add_argument('--stride',type=int,default=29)
a=p.parse_args();g=json.load(open(a.layout));w=Wad(a.wad)
roms=[Path(q).read_bytes() for q in (a.baseline_rom,a.ext_rom)];rs=[list(csv.DictReader(open(q))) for q in (a.baseline_trace,a.ext_trace)]
dumps=[np.fromfile(q,dtype=np.uint8).reshape(-1,144) for q in (a.baseline_rays,a.ext_rays)]
tileMap=json.load(open(a.row_tiles));H=len(tileMap);assert H in (16,18)
K=['mode','x','y','yaw','doors']
def pose(r):return tuple(r[k] for k in K)
def valid(r):return r['mode']=='1' and r['busy']=='0' and r['pub']==r['sim']
ix=collections.defaultdict(list)
for j,r in enumerate(rs[1]):
 if valid(r):ix[pose(r)].append(j)
chosen=[]
for i in sorted(set(range(121,len(rs[0]),a.stride))|{121,800,1100,1400,1874,2200,2700,3100,3500,3830,3990}):
 if valid(rs[0][i]) and ix[pose(rs[0][i])]:chosen.append((i,min(ix[pose(rs[0][i])],key=lambda j:abs(j-i))))
def byte(rom,app,row,base,outer=None):
 page=app>>8;k=app&255
 if outer is not None and a.bottom_base is not None and row>=15:
  j=rom[16+outer*8192+app]
  return rom[16+outer*8192+a.bottom_base+(row-15)*256+j]
 if row>=16:return rom[16+outer*8192+page*512+(row-16)*256+k]
 return rom[16+(base+page//2)*8192+(page%2)*4096+row*256+k]
def decode(z,i):
 h=16 if z==0 else H;d=dumps[z][i];m=np.zeros((h,32),np.uint8);pa=np.zeros_like(m);pt={}
 for x in range(32):
  app=int(d[x])+256*int(d[32+x])
  for r in range(h):
   t=byte(roms[z],app,r,a.baseline_base if z==0 else a.base,a.outer)
   if z:
    bank=t&63;k=tileMap[r][bank];pa[r,x]=t>>6
    off=16+1048576+bank*4096+(160+r)*16
   else:
    k=t;y=r+5;att=int(d[96+8*(y//4-1)+x//4]);pa[r,x]=(att>>(4*((y%4)//2)+2*((x%4)//2)))&3
    off=16+1048576+8192+k*16
   m[r,x]=2 if 208<=k<216 else 1 if 216<=k<224 else 3
   if m[r,x]==3:pt[r,x]=roms[z][off:off+16]
 return m,pa,pt
metrics=[collections.Counter(),collections.Counter()];patterns=[set(),set()];detail=[]
for i,j in chosen:
 r=rs[0][i];x=g['origin'][0]+int(r['x'])/256*g['cell'];y=g['origin'][1]-int(r['y'])/256*g['cell'];yaw=int(r['yaw']);doors=int(r['doors'])
 im,mask,_=w.view(x,y,yaw,doors,width=32,height=H*8,angles=A)
 ref=mask[4::8,:];rgb=im[4::8,:,:].astype(int);blue=(ref==1)&(rgb[:,:,2]>np.maximum(rgb[:,:,0],rgb[:,:,1])*1.5)&(rgb[:,:,2]>20)
 green=(ref==1)&(rgb[:,:,1]>np.maximum(rgb[:,:,0],rgb[:,:,2])*1.3)&(rgb[:,:,1]>20)
 a0=(H-16)//2
 one={'baseline_frame':i,'ext_frame':j,'reference_blue_floor':int(blue[a0:a0+16].sum())}
 for z,k in enumerate((i,j)):
  m,pal,pt=decode(z,k);cnt=metrics[z];dm=m if z==0 else m[a0:a0+16];dp=pal if z==0 else pal[a0:a0+16];rr=ref[a0:a0+16];bb=blue[a0:a0+16];gg=green[a0:a0+16]
  bp=(dm==1)&(dp==2);gp=(dm==1)&(dp==1)
  cnt['common_samples']+=dm.size;cnt['correct_category']+=int((dm==rr).sum());cnt['true_blue']+=int((bp&bb).sum());cnt['false_blue']+=int((bp&~bb).sum());cnt['missed_blue']+=int((~bp&bb).sum())
  cnt['true_green']+=int((gp&gg).sum());cnt['false_green']+=int((gp&~gg).sum())
  one['correct_'+str(z)]=int((dm==rr).sum());one['blue_'+str(z)]=int((bp&bb).sum())
  for (r,x),pat in pt.items():
   patterns[z].add(pat)
   if (r,x+1) in pt:cnt['adjacent_wall_pairs']+=1;cnt['repeated_wall_pairs']+=int(pat==pt[r,x+1])
  if z:
   cnt['full_samples']+=m.size;cnt['full_category_correct']+=int((m==ref).sum())
 detail.append(one)
for i in range(2):metrics[i]['actual_visible_wall_pattern_count']=len(patterns[i])
print(json.dumps({'matched_poses':len(chosen),'extended_height':H*8,'baseline':dict(metrics[0]),'extension':dict(metrics[1]),'details':detail,'notes':'For 18-row extension compare central common 16 rows plus full new 18-row category score. CHR bank and palette decoded from actual ROM bytes selected by read-only core live strip telemetry. Source is independent WAD linedef reference, not a DOS render. Green palette also used by earth, so green counts are not exact material IDs.'},indent=2))
