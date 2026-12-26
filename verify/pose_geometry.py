"""Geometry categories from actual ROM-selected live strips, compared to the
independent owner-WAD linedef reference at actual (not snapped) input poses.
Position samples are independent of the art/phase fitting samples."""
import argparse,collections,csv,json
from pathlib import Path
import numpy as np
from source_view import Wad
A=[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('layout');p.add_argument('baseline');p.add_argument('base_capture');p.add_argument('base_tiles');p.add_argument('candidate');p.add_argument('candidate_capture');p.add_argument('candidate_tiles');p.add_argument('--suffix',default='-atlas');p.add_argument('--stride',type=int,default=43);p.add_argument('--base-appearance',type=int,default=114);p.add_argument('--base-outer',type=int,default=121);p.add_argument('--base-bottom',type=int,default=3584);p.add_argument('--appearance',type=int,required=True);p.add_argument('--outer',type=int,required=True);p.add_argument('--bottom',type=int,required=True);a=p.parse_args()
w=Wad(a.wad);g=json.loads(Path(a.layout).read_text())
def decode_table(path,tiles,base,outer,bottom):
 rom=Path(path).read_bytes();tiles=json.loads(Path(tiles).read_text());table=np.zeros((bottom,18),np.uint8);palette=np.zeros_like(table)
 for j in range(bottom):
  pg,k=divmod(j,256);ix=rom[16+outer*8192+j]
  for r in range(18):
   b=rom[16+(base+pg//2)*8192+pg%2*4096+r*256+k] if r<15 else rom[16+outer*8192+bottom+(r-15)*256+ix]
   tid=tiles[r][b&63]&255;table[j,r]=2 if 208<=tid<216 else 1 if 216<=tid<224 else 3;palette[j,r]=b>>6
 return table,palette
B=decode_table(a.baseline,a.base_tiles,a.base_appearance,a.base_outer,a.base_bottom);C=decode_table(a.candidate,a.candidate_tiles,a.appearance,a.outer,a.bottom)
wall=[];gates=[];portals=[]
for j,k,fl,sp,tag,s1,s2 in w.lines:
 v=(w.vertices[j],w.vertices[k])
 if s2==65535 or fl&1:wall.append(v)
 else:
  ss=[w.sides[s][-1] for s in (s1,s2)]
  if any(s in w.doors for s in ss):gates.append(v)
  if w.secs[ss[0]][:2]!=w.secs[ss[1]][:2]:portals.append(v)
def dist(p,lines):
 u=np.asarray([a for a,b in lines]);v=np.asarray([b for a,b in lines]);e=v-u
 t=np.clip(((p-u)*e).sum(axis=1)/(e*e).sum(axis=1),0,1);return np.linalg.norm(p-u-t[:,None]*e,axis=1).min()
def sample(r):
 x=g['origin'][0]+int(r['x'])*g['cell']/256;y=g['origin'][1]-int(r['y'])*g['cell']/256
 return x,y,int(r['yaw']),int(r['doors'])
metrics={};detail=[]
for n in ['tour','stress','zig','random-17','random-51','random-93']:
 base=Path(a.base_capture);cand=Path(a.candidate_capture)
 br=list(csv.DictReader(open(base/(n+'.csv'))));cr=list(csv.DictReader(open(cand/(n+a.suffix+'.csv'))))
 b=np.fromfile(base/(n+'-ram.bin'),np.uint8).reshape(-1,2048);c=np.fromfile(cand/(n+a.suffix+'-rays.bin'),np.uint8).reshape(-1,144)
 assert len(br)==len(cr)==len(b)==len(c)
 ids0=b[:,0x540:0x560].astype(int)+256*b[:,0x580:0x5a0].astype(int)
 ids1=c[:,:32].astype(int)+256*c[:,32:64].astype(int)
 matched=[];seen=set();metrics[n]=collections.defaultdict(lambda:collections.Counter())
 # Deterministic sparse panel, plus previously unseen actual near-edge and
 # near-gate poses at fixed intervals; no selection on candidate score.
 gate_dense=[];gate_bins=set()
 for i in range(131,len(br)-2,3):
  r=br[i]
  if r['mode']!='1':continue
  x,y,yaw,ds=sample(r)
  if dist(np.array([x,y]),gates)>=96:continue
  k=(int(r['x'])//32,int(r['y'])//32,yaw//4,ds)
  if k not in gate_bins:gate_dense.append(i);gate_bins.add(k)
 for i in sorted(set(range(134,len(br)-2,a.stride))|set(gate_dense)|{121,800,1100,1400,1874,2200,2700,3100,3500,3830,3990}):
  if i>=len(br) or br[i]['mode']!='1' or cr[i]['mode']!='1':continue
  r=br[i];q=cr[i]
  if sample(r)!=sample(q):continue
  sp=sample(r)
  if sp in seen:continue
  seen.add(sp);x,y,yaw,ds=sp
  fx=int(r['x'])%256;fy=int(r['y'])%256
  tags=['all']
  if max(abs(fx-128),abs(fy-128))>=64:tags.append('offset_8_or_more')
  if max(abs(fx-128),abs(fy-128))>=96:tags.append('offset_12_or_more')
  if max(abs(fx-128),abs(fy-128))<=32:tags.append('center_within_4')
  if dist(np.array([x,y]),wall)<40:tags.append('source_wall_near40')
  if dist(np.array([x,y]),gates)<96:tags.append('source_gate_near96')
  if dist(np.array([x,y]),portals)<32:tags.append('source_height_portal_near32')
  rgb,mask,_=w.view(x,y,yaw,ds,width=32,height=144,angles=A)
  ref=mask[4::8,:];rgb=rgb[4::8].astype(int);blue=(ref==1)&(rgb[:,:,2]>np.maximum(rgb[:,:,0],rgb[:,:,1])*1.5)&(rgb[:,:,2]>20)
  mb=B[0][ids0[i]].T;mc=C[0][ids1[i]].T
  pp=[B[1][ids0[i]].T,C[1][ids1[i]].T]
  for tag in tags:
   t=metrics[n][tag];t['poses']+=1;t['samples']+=ref.size
   t['baseline_correct']+=int((mb==ref).sum());t['candidate_correct']+=int((mc==ref).sum())
   t['baseline_false_open']+=int(((mb!=3)&(ref==3)).sum());t['candidate_false_open']+=int(((mc!=3)&(ref==3)).sum())
   t['baseline_false_wall']+=int(((mb==3)&(ref!=3)).sum());t['candidate_false_wall']+=int(((mc==3)&(ref!=3)).sum())
   for k,m in enumerate((mb,mc)):
    bp=(m==1)&(pp[k]==2);name='baseline' if k==0 else 'candidate'
    t[name+'_blue_true']+=int((bp&blue).sum());t[name+'_blue_false']+=int((bp&~blue).sum())
  detail.append({'route':n,'frame':i,'baseline_correct':int((mb==ref).sum()),'candidate_correct':int((mc==ref).sum()),'tags':tags})
allmetrics=collections.defaultdict(collections.Counter)
for q in metrics.values():
 for t,v in q.items():allmetrics[t].update(v)
print(json.dumps({'note':'Actual matching unsnapped poses from real input traces. Categories decoded from selected strip IDs and ROM bytes. Source linedef reference independently evaluated at exact source position, actual doors and yaw. The baseline is qualified V10; pickups do not enter this background category check. Near-wall/offset/door bins overlap. 32 actual angular rays × 18 projected tile-row centers per pose. Rendering uses quantised anchors; no universal pixel-perfect claim.','aggregate':allmetrics,'per_route':metrics,'details':detail},indent=2))
