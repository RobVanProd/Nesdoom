"""Check actual native strip identity against independent original WAD
wall texture and floor sector at unsnapped controller poses. Comparison
is geometric/material category, not source-pixel identity."""
import argparse,json,collections,csv,re
from pathlib import Path
import numpy as np
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base_rom');p.add_argument('base_build');p.add_argument('base_cap');p.add_argument('candidate_rom');p.add_argument('candidate_build');p.add_argument('candidate_cap');p.add_argument('panel');p.add_argument('--suffix',default='');a=p.parse_args();W=Wad(a.wad);G=json.load(open(Path(a.base_build)/'layout.json'));A=[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]
def decode(rom,build):
 d=Path(build);r=Path(rom).read_bytes();s=(d/'region.inc').read_text();base,outer,N=[int(re.search(r'\b'+x+r'=(\d+)',s)[1])for x in ['APPEARBASE','OUTERBASE','BOTTOMBASE']];t=json.load(open(d/'exram-row-tiles.json'));c=np.zeros((N,18),np.uint8);p=np.zeros_like(c)
 for i in range(N):
  pg,k=divmod(i,256);ix=r[16+outer*8192+i]
  for row in range(18):
   v=r[16+(base+pg//2)*8192+(pg%2)*4096+row*256+k]if row<15 else r[16+outer*8192+N+(row-15)*256+ix]
   tid=t[row][v&63]&255;c[i,row]=2 if 208<=tid<216 else 1 if 216<=tid<224 else 3;p[i,row]=v>>6
 return c,p
BC,BP=decode(a.base_rom,a.base_build);CC,CP=decode(a.candidate_rom,a.candidate_build)
def family(key):
 R,G,B=map(float,W.texture(key).mean((0,1)))
 return 2 if B>max(R,G)+10 else 1 if G>R+3 and G>B+7 else 0 if R>B+12 and R>G+3 else 3
def floor(sec):
 R,G,B=map(float,W.flat(sec[2]).mean((0,1)))
 return 2 if B>max(R,G)+12 else 1 if G>R+10 and G>B+10 else 0 if R>B+16 and R>G+5 else 3
wf=np.array([family(k)for k in W.wall_texture_names]);ff=np.array([floor(s)for s in W.secs]);details=[];agg=collections.defaultdict(collections.Counter)
panel=json.load(open(a.panel))
for route in sorted(set(x['route']for x in panel['details'])):
 u=[x['callback']for x in panel['details']if x['route']==route]
 caps=[Path(a.base_cap),Path(a.candidate_cap)];rs=[list(csv.DictReader(open(c/(route+a.suffix+'.csv'))))for c in caps];ram=[np.fromfile(c/(route+a.suffix+'-ram.bin'),np.uint8).reshape(-1,2048)for c in caps]
 for i in u:
  t=rs[0][i];v=rs[1][i];assert all(t[k]==v[k]for k in ['x','y','yaw','doors','mode'])
  x=G['origin'][0]+int(t['x'])/8;y=G['origin'][1]-int(t['y'])/8
  _,m,_=W.view(x,y,int(t['yaw']),int(t['doors']),width=32,height=144,angles=A);m=m[4::8]
  wt=W.last_wall_textures[4::8];pt=W.last_plane_sectors[4::8];walltruth=wf[np.maximum(0,wt)];floortruth=ff[np.maximum(0,pt)]
  ids=[R[i,0x540:0x560].astype(int)+256*R[i,0x580:0x5a0].astype(int)for R in ram]
  c0=BC[ids[0]].T;c1=CC[ids[1]].T;p0=BP[ids[0]].T;p1=CP[ids[1]].T
  common=(m==3)&(c0==3)&(c1==3)&(wt>=0);flo=(m==1)&(c0==1)&(c1==1)
  z=collections.Counter(poses=1,geometry=m.size,old_geometry=int((c0==m).sum()),new_geometry=int((c1==m).sum()),old_false_open=int(((c0!=3)&(m==3)).sum()),new_false_open=int(((c1!=3)&(m==3)).sum()),old_false_wall=int(((c0==3)&(m!=3)).sum()),new_false_wall=int(((c1==3)&(m!=3)).sum()),common_wall=int(common.sum()),old_family=int((common&(p0==walltruth)).sum()),new_family=int((common&(p1==walltruth)).sum()),common_floor=int(flo.sum()),old_floor=int((flo&(p0==floortruth)).sum()),new_floor=int((flo&(p1==floortruth)).sum()))
  for k,name in enumerate(('warm','green','blue','gray')):
   a0=common&(walltruth==k);z[name+'_wall_samples']=int(a0.sum());z[name+'_old']=int((a0&(p0==k)).sum());z[name+'_new']=int((a0&(p1==k)).sum());z[name+'_old_false_positive']=int((common&(walltruth!=k)&(p0==k)).sum());z[name+'_new_false_positive']=int((common&(walltruth!=k)&(p1==k)).sum())
  agg['all'].update(z);agg[route].update(z);details.append({'route':route,'callback':i,**z})
 print(route,len(u),'matched source family poses',flush=True,file=__import__('sys').stderr)
print(json.dumps({'aggregate':agg,'details':details,'note':'Actual native selected geometry IDs and palette selectors at exact matched unsnapped player positions. Source actual wall texture names resolved by independent original linedef portal cast, actual mean RGB family. Common walls compare material identity only; actual RGB audit separate.'},indent=2))
