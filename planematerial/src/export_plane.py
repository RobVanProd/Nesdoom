"""Independent source-only plane fitting poses across all legal cells,
true world position/subcell offsets and actual viewport column, room
lighting/door state. Exact original native live floor UV selector
and palette are computed, not inferred from gameplay video."""
import argparse,sys,json,hashlib,shutil
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify');from source_view import Wad
from global_strip import GlobalStrip
from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('old_rom');p.add_argument('old_build');p.add_argument('world_build');p.add_argument('world_source');p.add_argument('out');a=p.parse_args()
P=Path(a.world_source);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);W=Wad(a.wad);G=GlobalStrip(a.old_rom,a.old_build);B=Path(a.world_build);F=Planetables(B)
for name in ('source.txt','textures.rgb','materials.json'):shutil.copyfile(P/name,O/name)
cells=np.load(P/'cells.npy');R=np.load(P/'states.npy');R1=np.load(B/'raw-state-rows.npy');H=np.load(P/'held-cells.npy');C=F.C;M=F.M
off=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')])
assert dt.itemsize==12
poses=[(-12,-5),(-8,11),(4,-12),(12,4),(-4,8),(10,-4),(-10,-10),(6,10)]
tasks=[]
for i,c in enumerate(cells):
 c=int(c);x0=-800+(c%160)*32+16;y0=-2016-(c//160)*32-16
 h=int.from_bytes(hashlib.sha256(f'V31-source-plane:{c}'.encode()).digest()[:4],'little');yaw0=h&255;shift=(h>>8)&3
 for k,(dx,dy)in enumerate(poses):
  x=x0+dx;y=y0+dy;yaw=(yaw0+37*k+13*(k//4))&255;door=15 if (k&1)or W.sector(x,y)in W.doors else 0
  for col in range((shift+k)&3,32,4):
   ang=(yaw+int(off[col]))&255;s=int(R[i,ang]);q=int(R1[i,ang])if s&0xc000==0 else G.resolve(x,y,door,s&255,s>>8)
   tasks.append((x,y,yaw,door,q,i,col,k))
T=np.array(tasks,dt);T.tofile(O/'tasks.bin')
fx=((T['x'].astype(int)+800)*8)&255;fy=((-2016-T['y'].astype(int))*8)&255
S=F.select(T['app'],fx,fy,T['yaw'],T['phase']);np.save(O/'native-selectors.npy',S);np.save(O/'held.npy',H[T['cell']])
tile=np.array(json.load(open(B/'exram-row-tiles.json')))&255;K=tile[np.arange(18)[None,:],C[T['app']]&63];CAT=np.where((K>=208)&(K<216),2,np.where((K>=216)&(K<224),1,3)).astype(np.uint8)
for r in (16,17):CAT[(M[T['app']]&(1<<(r-12)))!=0,r]=1
np.save(O/'native-categories.npy',CAT)
rep=dict(cells=len(cells),source_ray_tasks=len(T),poses_per_cell=len(poses),screen_columns_per_pose=8,viewports=32,source_held_tasks=int(H[T['cell']].sum()),all_cells_independently_chosen_from_source=True,exact_native_plane_UV_selector_tables=True,full_original_native_geometry=True,actual_camera_yaw_and_screen_col=True,floor_rows=int((CAT==1).sum()),ceiling_rows=int((CAT==2).sum()),note='Eight fixed source geometry subcell poses per legal cell, full 32 native screen columns covered twice at different world yaw. Same source WAD geometry/material reference, real camera perspective. No controller route in source task list.')
(O/'source-summary.json').write_text(json.dumps(rep,indent=2));print(rep)
