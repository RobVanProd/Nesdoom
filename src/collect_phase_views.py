"""Collect actual source 256x144 perspective views, stratified by
whole source cells, with the real V20 native geometry strip selections.
Four screen-column phases are observed explicitly, not invented.
"""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
from multiprocessing import Pool
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('out');p.add_argument('--workers',type=int,default=7);p.add_argument('--train-cells',type=int,default=960);p.add_argument('--held-cells',type=int,default=200);p.add_argument('--angles',type=int,default=2);a=p.parse_args()
B=Path(a.build);G=json.load(open(B/'layout.json'));D=np.load(B/'appearance-training.npz');cells,apps,columns=[D[k]for k in ('cells','angle_apps','columns')];T=json.load(open(B/'exram-row-tiles.json'))
A=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
cat=np.zeros_like(columns)
for r in range(18):
 z=np.array(T[r])[columns[:,r]&63]&255;cat[:,r]=np.where((208<=z)&(z<216),2,np.where((216<=z)&(z<224),1,3))
def h(c):return int.from_bytes(hashlib.sha256(f'nes-phase-source-20261226:{int(c)}'.encode()).digest()[:8],'little')
# Disjoint whole cells, neither source sample list nor yaw chosen from
# an actual controller recording or the user's reference video.
held=np.asarray([h(c)%5==0 for c in cells]);rank=sorted(range(len(cells)),key=lambda i:h(cells[i]))
tr=[i for i in rank if not held[i]][:a.train_cells];te=[i for i in rank if held[i]][:a.held_cells]
tasks=[]
for mode,ii in enumerate((tr,te)):
 for i in ii:
  yaw=h(cells[i])%256
  for j in range(a.angles):tasks.append((mode,i,(yaw+j*256//a.angles)%256))
W=None
def init():
 global W
 W=Wad(a.wad)
def one(task):
 mode,i,yaw=task;c=int(cells[i]);x=G['origin'][0]+(c%G['stride']+.5)*32;y=G['origin'][1]-(c//G['stride']+.5)*32
 img,mask,dep=W.view(x,y,yaw,15,width=256,height=144)
 ids=apps[i,(yaw+A)&255].astype(np.uint16);pix=img[:120].reshape(15,8,32,8,3).transpose(0,2,1,3,4).copy();m=mask[:120].reshape(15,8,32,8).transpose(0,2,1,3)
 cc=cat[ids,:15].T
 valid=((m[:,:,4,4]==cc)&(np.sum(m==cc[:,:,None,None],axis=(2,3))>=48))
 # Track actual source wall identity for independent continuity metrics.
 tex=W.last_wall_textures[:120].reshape(15,8,32,8).transpose(0,2,1,3)[:,:,4,4].copy()
 return mode,int(i),int(yaw),ids,pix,valid,tex
data=[[],[]]
with Pool(a.workers,initializer=init)as pool:
 for j,z in enumerate(pool.imap(one,tasks,chunksize=4),1):
  data[z[0]].append(z[1:])
  if j%100==0:print(j,'/',len(tasks),'actual source views',file=sys.stderr,flush=True)
d={}
for mode,label in enumerate(['train','held']):
 z=data[mode];d[label+'_cell']=np.array([v[0]for v in z],np.uint16);d[label+'_yaw']=np.array([v[1]for v in z],np.uint8);d[label+'_ids']=np.stack([v[2]for v in z]);d[label+'_pix']=np.stack([v[3]for v in z]);d[label+'_valid']=np.stack([v[4]for v in z]);d[label+'_tex']=np.stack([v[5]for v in z])
np.savez_compressed(a.out,**d)
print(json.dumps({'train_cells':len(tr),'held_cells':len(te),'train_views':len(data[0]),'held_views':len(data[1]),'train_valid_tiles':int(d['train_valid'].sum()),'held_valid_tiles':int(d['held_valid'].sum()),'source_tile_columns':32,'fixed_phases':4,'note':'Whole distinct source cells, real source full perspective views at disjoint random headings. Native geometry pose lookup from V20 static strip IDs.'},indent=2))
