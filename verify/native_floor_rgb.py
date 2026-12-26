"""Actual RGB floor hue audit at independent matched source poses. The raw
emulator RGB is used, not merely a PPU palette-selector label. Exclude any
source floor row with vertical reference boundary or native sprite overlap.
Samples selected by a fixed stride from the independent material panel."""
import argparse,collections,csv,json,re,subprocess
from pathlib import Path
import numpy as np
from source_view import Wad
A=[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]
p=argparse.ArgumentParser();p.add_argument('core');p.add_argument('wad');p.add_argument('layout');p.add_argument('base_rom');p.add_argument('base_build');p.add_argument('base_captures');p.add_argument('candidate_rom');p.add_argument('candidate_build');p.add_argument('candidate_captures');p.add_argument('pads');p.add_argument('source_panel');p.add_argument('out');p.add_argument('--suffix',default='');p.add_argument('--routes',nargs='+',default=['tour','zig','stress','combat-type1-11']);a=p.parse_args();w=Wad(a.wad);g=json.load(open(a.layout));panel=json.load(open(a.source_panel));out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
# Expected classes from original flat RGB and actual visible tile RGB mean.
def cls(v):
 R,G,B=v[...,0],v[...,1],v[...,2];return np.where(B>np.maximum(R,G)+12,2,np.where((G>R+10)&(G>B+10),1,np.where((R>B+16)&(R>G+5),0,3)))
expected=np.array([int(cls(w.flat(s[2]).mean((0,1))))for s in w.secs]);names=['warm','green','blue','gray']
def decode(rom,build):
 d=Path(build);r=Path(rom).read_bytes();s=(d/'region.inc').read_text();base,outer,bottom=(int(re.search(r'\b'+k+r'=(\d+)',s)[1])for k in ('APPEARBASE','OUTERBASE','BOTTOMBASE'));tiles=json.load(open(d/'exram-row-tiles.json'));category=np.zeros((bottom,18),np.uint8)
 for i in range(bottom):
  pg,j=divmod(i,256);ix=r[16+outer*8192+i]
  for row in range(18):
   v=r[16+(base+pg//2)*8192+pg%2*4096+row*256+j]if row<15 else r[16+outer*8192+bottom+(row-15)*256+ix];tid=tiles[row][v&63]&255;category[i,row]=2 if 208<=tid<216 else 1 if 216<=tid<224 else 3
 return category
B=decode(a.base_rom,a.base_build);C=decode(a.candidate_rom,a.candidate_build)
agg=collections.defaultdict(collections.Counter);details=[]
for route in a.routes:
 d=[v for v in panel['details']if v['route']==route][::2];inds={v['callback'] for v in d};assert inds
 src=[Path(a.base_captures),Path(a.candidate_captures)];rs=[list(csv.DictReader(open(q/(route+a.suffix+'.csv'))))for q in src];ram=[np.fromfile(q/(route+a.suffix+'-ram.bin'),np.uint8).reshape(-1,2048)for q in src];assert len(rs[0])==len(rs[1])==len(ram[0])==len(ram[1]);captures=[]
 for k,r in enumerate((a.base_rom,a.candidate_rom)):
  q=subprocess.Popen([a.core,r,str(Path(a.pads)/(route+'.pad')),str(out/(route+f'-{k}.csv')),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);frames={}
  for i in range(len(rs[k])):
   data=q.stdout.read(256*240*3);assert len(data)==256*240*3
   if i-1 in inds:frames[i-1]=np.frombuffer(data,np.uint8).reshape(240,256,3).copy()
  assert q.wait()==0;captures.append(frames)
 for i in sorted(inds):
  r=rs[0][i];t=rs[1][i];assert all(r[k]==t[k]for k in('mode','x','y','yaw','doors')),(route,i)
  x=g['origin'][0]+int(r['x'])/8;y=g['origin'][1]-int(r['y'])/8;yaw=int(r['yaw']);doors=int(r['doors']);ref_rgb,mask,_=w.view(x,y,yaw,doors,width=32,height=144,angles=A);ref=mask[4::8];sector=w.last_plane_sectors[4::8];truth=expected[np.maximum(0,sector)]
  native=[q[i,0x540:0x560].astype(int)+256*q[i,0x580:0x5a0].astype(int)for q in ram];cats=[B[native[0]].T,C[native[1]].T];pure=(mask.reshape(18,8,32)==1).all(axis=1);common=pure&(cats[0]==1)&(cats[1]==1);occ=np.zeros((144,256),bool)
  for m in ram:
   for sy,tile,attr,sx in m[i,0x200:0x300].reshape(-1,4).astype(int):
    if sy>=239:continue
    lo=max(0,sy+1-24);hi=min(144,sy+9-24)
    if lo<hi:occ[lo:hi,sx:min(256,sx+8)]=True
  unobscured=~occ.reshape(18,8,32,8).any(axis=(1,3));common &= unobscured;pix=[u[i][24:168].reshape(18,8,32,8,3).mean(axis=(1,3))for u in captures];commonwall=(mask.reshape(18,8,32)==3).all(axis=1)&(cats[0]==3)&(cats[1]==3)&unobscured;walltruth=ref_rgb.reshape(18,8,32,3).mean(axis=1);wallerr=[np.mean((u-walltruth)**2,axis=2)for u in pix];color=[cls(v)for v in pix];gate=np.broadcast_to((ram[0][i,0xc0:0xe0]&0x80)!=0,(18,32))
  for label,mm in [('all',common),('actual_gate_columns',common&gate)]:
   q=agg[label];q['poses']+=1;wm=commonwall if label=='all'else commonwall&gate;q['source_common_wall_tiles']+=int(wm.sum());q['baseline_wall_mean_rgb_sqerr']+=float(wallerr[0][wm].sum());q['candidate_wall_mean_rgb_sqerr']+=float(wallerr[1][wm].sum());q['compared_floor_tiles']+=int(mm.sum());q['baseline_hue_correct']+=int((mm&(color[0]==truth)).sum());q['candidate_hue_correct']+=int((mm&(color[1]==truth)).sum())
   for c,name in enumerate(names):
    M=mm&(truth==c);q[name+'_tiles']+=int(M.sum());q[name+'_baseline_correct']+=int((M&(color[0]==c)).sum());q[name+'_candidate_correct']+=int((M&(color[1]==c)).sum())
  details.append({'route':route,'frame':i,'tiles':int(common.sum()),'baseline_correct':int((common&(color[0]==truth)).sum()),'candidate_correct':int((common&(color[1]==truth)).sum())})
for q in agg.values():
 if q['source_common_wall_tiles']:
  q['baseline_wall_mean_rgb_mse']=q['baseline_wall_mean_rgb_sqerr']/q['source_common_wall_tiles'];q['candidate_wall_mean_rgb_mse']=q['candidate_wall_mean_rgb_sqerr']/q['source_common_wall_tiles']
print(json.dumps({'note':'Actual RGB mean hue classification of common floor tiles, not palette labels. Same original WAD floor source texture classes, source vertical interval all-floor, both actual selected geometry floor, native OAM rectangles excluded. Two-frame tuple uses actual preceding-publication state. Samples fixed every other pose of the prior independent source panel. Wall scores compare mean actual unobscured tile RGB with source ray center vertical average as a broad source color proxy, not detailed texture MSE.','aggregate':agg,'details':details},indent=2))
