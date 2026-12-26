"""Compare actual selected native strip floor palettes to independently
intersected original WAD source flat colors at the same unsnapped poses.
The source plane reference is not taken from candidate generated tables."""
import argparse,collections,csv,json,re
from pathlib import Path
import numpy as np
from source_view import Wad
A=[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('base_rom');p.add_argument('base_build');p.add_argument('base_captures');p.add_argument('cand_rom');p.add_argument('cand_build');p.add_argument('cand_captures');p.add_argument('--stride',type=int,default=43);p.add_argument('--routes',nargs='+',default=['tour','stress','zig','ammo-hit','health-hit','random-17','random-51','random-93','combat-type1-9','combat-type1-11']);a=p.parse_args();w=Wad(a.wad);g=json.load(open(a.layout))
def decode(rom,build):
 d=Path(build);r=Path(rom).read_bytes();s=(d/'region.inc').read_text();k={n:int(re.search(r'\b'+n+r'=(\d+)',s)[1])for n in('APPEARBASE','OUTERBASE','BOTTOMBASE')};base,outer,bottom=(k[n]for n in('APPEARBASE','OUTERBASE','BOTTOMBASE'));tiles=json.load(open(d/'exram-row-tiles.json'));category=np.zeros((bottom,18),np.uint8);pal=np.zeros_like(category)
 for i in range(bottom):
  pg,j=divmod(i,256);ix=r[16+outer*8192+i]
  for row in range(18):
   v=r[16+(base+pg//2)*8192+pg%2*4096+row*256+j]if row<15 else r[16+outer*8192+bottom+(row-15)*256+ix];tid=tiles[row][v&63]&255;category[i,row]=2 if 208<=tid<216 else 1 if 216<=tid<224 else 3;pal[i,row]=v>>6
 return category,pal
B=decode(a.base_rom,a.base_build);C=decode(a.cand_rom,a.cand_build)
# Independent expected color of each source sector's original flat, computed
# from actual WAD RGB (not source-sectors.txt or a generated profile).
def pal_for(s):
 R,G,B=map(float,w.flat(s[2]).mean((0,1)))
 return 2 if B>max(R,G)+12 else 1 if G>R+10 and G>B+10 else 0 if R>B+16 and R>G+5 else 3
expected=np.array([pal_for(s)for s in w.secs],dtype=np.uint8);names=['warm','green','blue','gray']
gates=[];walls=[];portals=[]
for j,k,fl,sp,tag,s1,s2 in w.lines:
 v=(w.vertices[j],w.vertices[k]);
 if s2==65535 or fl&1:walls.append(v)
 else:
  ss=[w.sides[s][-1]for s in(s1,s2)]
  if any(s in w.doors for s in ss):gates.append(v)
  if w.secs[ss[0]][:2]!=w.secs[ss[1]][:2]:portals.append(v)
def dists(p,lines):
 u=np.asarray([a for a,b in lines]);v=np.asarray([b for a,b in lines]);e=v-u;t=np.clip(((p-u)*e).sum(axis=1)/(e*e).sum(axis=1),0,1);return np.linalg.norm(p-u-t[:,None]*e,axis=1).min()
def sample(t):return (g['origin'][0]+int(t['x'])/8,g['origin'][1]-int(t['y'])/8,int(t['yaw']),int(t['doors']))
def ids(r):return r[:,0x540:0x560].astype(int)+256*r[:,0x580:0x5a0].astype(int)
aggregate=collections.defaultdict(collections.Counter);details=[]
for route in a.routes:
 b=Path(a.base_captures);c=Path(a.cand_captures);br=list(csv.DictReader(open(b/(route+'.csv'))));cr=list(csv.DictReader(open(c/(route+'.csv'))));bram=np.fromfile(b/(route+'-ram.bin'),np.uint8).reshape(-1,2048);cram=np.fromfile(c/(route+'-ram.bin'),np.uint8).reshape(-1,2048);bm=ids(bram);cm=ids(cram);assert len(br)==len(cr)==len(bm)==len(cm)
 # Same declared sample stride and gate-dense bins independent of outcome.
 inds=set(range(134,len(br)-2,a.stride));near=set()
 for i in range(131,len(br)-2,3):
  t=br[i]
  if t['mode']!='1':continue
  x,y,yaw,ds=sample(t);key=(int(t['x'])//32,int(t['y'])//32,yaw//4,ds)
  if dists(np.array([x,y]),gates)<96 and key not in near:inds.add(i);near.add(key)
 seen=set()
 for i in sorted(inds):
  if br[i]['mode']!='1'or cr[i]['mode']!='1':continue
  pose=sample(br[i]);assert pose==sample(cr[i]),(route,i,'real world pose mismatch')
  if pose in seen:continue
  seen.add(pose);x,y,yaw,doors=pose;_,mask,_=w.view(x,y,yaw,doors,width=32,height=144,angles=A);ref=mask[4::8];sector=w.last_plane_sectors[4::8];source_floor=ref==1;assert (sector[source_floor]>=0).all()
  truth=expected[np.maximum(0,sector)];bcat=B[0][bm[i]].T;ccat=C[0][cm[i]].T;bpal=B[1][bm[i]].T;cpal=C[1][cm[i]].T;common=source_floor&(bcat==1)&(ccat==1)
  tags=['all']
  gatecols=(bram[i,0xc0:0xe0]&0x80)!=0
  if gatecols.any():tags.append('actual_gate_conditioned_columns')
  if dists(np.array([x,y]),gates)<96:tags.append('near_gate_96')
  if dists(np.array([x,y]),portals)<32:tags.append('near_height_portal_32')
  bl=source_floor&(bcat==1)&(bpal==truth);cl=source_floor&(ccat==1)&(cpal==truth)
  for tag in tags:
   t=aggregate[tag];M=np.broadcast_to(gatecols,(18,32)) if tag=='actual_gate_conditioned_columns'else np.ones((18,32),bool);com=common&M;t['poses']+=1;t['geometry_samples']+=int(M.sum());t['baseline_geometry_correct']+=int((M&(bcat==ref)).sum());t['candidate_geometry_correct']+=int((M&(ccat==ref)).sum());t['floor_samples']+=int((M&source_floor).sum());t['common_floor_samples']+=int(com.sum());t['baseline_correct_palette_and_geometry']+=int((M&bl).sum());t['candidate_correct_palette_and_geometry']+=int((M&cl).sum());t['baseline_common_floor_palette_correct']+=int((com&(bpal==truth)).sum());t['candidate_common_floor_palette_correct']+=int((com&(cpal==truth)).sum())
   for p,name in enumerate(names):
    mm=com&(truth==p);t[name+'_samples']+=int(mm.sum());t[name+'_baseline_correct']+=int((mm&(bpal==p)).sum());t[name+'_candidate_correct']+=int((mm&(cpal==p)).sum())
  details.append({'route':route,'callback':i,'x':x,'y':y,'yaw':yaw,'doors':doors,'tags':tags,'source_floor_rows':int(source_floor.sum()),'common_floor_rows':int(common.sum()),'baseline_floor_correct':int(bl.sum()),'candidate_floor_correct':int(cl.sum()),'geometry_baseline_correct':int((bcat==ref).sum()),'geometry_candidate_correct':int((ccat==ref).sum()),'actual_gate_columns':int(gatecols.sum()),'gate_floor_material_gain':int((cl&np.broadcast_to(gatecols,(18,32))).sum())-int((bl&np.broadcast_to(gatecols,(18,32))).sum()),'warm_source_rows':int((common&(truth==0)).sum()),'green_source_rows':int((common&(truth==1)).sum()),'blue_source_rows':int((common&(truth==2)).sum())})
print(json.dumps({'note':'Actual same unsnapped player poses, exact original source plane intersections and WAD flat mean colors. Native color class comparison only at actual 32 ray/18 tile row centers, not whole-image pixel MSE. Geometry acceptance independently counted. Gate/portal subsets overlap. Source classification uses four available NES palettes, not original RGB exactness.','palette_names':names,'source_sector_expected_palette':expected.tolist(),'aggregate':aggregate,'details':details},indent=2))
